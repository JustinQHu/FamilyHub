# FamilyHub Deployment

FamilyHub uses a Cloudflare Worker to serve the Vue SPA and proxy `/api/*`
requests to FastAPI on a Vultr VPS. The backend and PostgreSQL run in Docker
Compose; Nginx provides HTTPS in front of the backend.

```text
Browser → Cloudflare Worker → /api/* → VPS Nginx → FastAPI → PostgreSQL
                    └─────── static SPA assets
```

## Backend: GitHub Actions → Vultr

The [backend workflow](.github/workflows/deploy-backend.yml) runs only when
manually started. It checks out the selected revision, runs the full backend
test suite, builds an image tagged with the commit SHA, transfers it to the VPS
over SSH, waits for PostgreSQL, runs Alembic migrations in a one-off container,
and then starts the backend with
[production Compose](src/backend/docker-compose.production.yml). Compose waits
for PostgreSQL and `/api/health`. Tests must pass before deployment begins; a
failed migration prevents replacement of the backend container.

### 1. Prepare the VPS

1. Provision an x86-64 VPS and install Docker Engine, the Docker Compose v2
   plugin, Nginx, and Certbot. See Docker's
   [Ubuntu installation instructions](https://docs.docker.com/engine/install/ubuntu/)
   and [Compose plugin instructions](https://docs.docker.com/compose/install/linux/).
2. Create a dedicated deployment user and an SSH key. Authorize the public key
   for that user and allow the user to run Docker commands without `sudo`.
   **Docker access is effectively root access**: restrict the account and key.
   The workflow requires an unencrypted private key and connects on port 22.
   Ensure the VPS firewall permits SSH from the GitHub-hosted runner and HTTP
   and HTTPS traffic for Nginx.
3. Create `/opt/familyhub` owned by the deployment user. The workflow uploads
   the Compose file there; the user must be able to write to the directory.
4. Ensure no existing service uses `127.0.0.1:8000`. Do not run a separate
   systemd backend alongside Compose.

For example, on Ubuntu as an administrator, replace `deploy` with your chosen
username:

```bash
sudo adduser deploy
sudo usermod -aG docker deploy
sudo install -d -m 700 -o deploy -g deploy /opt/familyhub
```

Reconnect as the deployment user so the Docker group takes effect, and verify
`docker info` and `docker compose version`. Install the deployment public key in
that user's `~/.ssh/authorized_keys`; keep the private key secure and use it for
the GitHub secret below.

### 2. Configure backend secrets

On the VPS, create `/opt/familyhub/.env.production`, owned by the deployment
user, and restrict it with `chmod 600`. For example:

```dotenv
POSTGRES_PASSWORD=replace_with_random_hex_password
DATABASE_URL=postgresql+psycopg://familyhub:replace_with_random_hex_password@postgres:5432/familyhub
SECRET_KEY=replace_with_long_random_secret
FRONTEND_URL=https://familyhub.example.com
CORS_ORIGINS=["https://familyhub.example.com"]
EMAIL_PROVIDER=smtp
EMAILS_FROM_EMAIL=noreply@example.com
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USE_TLS=True
SMTP_USER=replace_with_smtp_username
SMTP_PASSWORD=replace_with_smtp_password
```

Replace every placeholder. Generate independent secrets with `openssl rand
-hex 32`; the PostgreSQL password must be the same in `POSTGRES_PASSWORD` and
`DATABASE_URL`. If using a password containing URL-special characters, encode
it in the URL. Configure a real SMTP provider or use `EMAIL_PROVIDER=sendgrid`
with `SENDGRID_API_KEY`. Verify actual delivery before relying on registration
or invitations. Do not commit the file or place its contents in the workflow.
Compose forces `DEBUG=False` and does not publish PostgreSQL's port.

### 3. Configure GitHub

Create a GitHub Actions environment named `production` and add these
environment secrets:

| Secret | Value |
|---|---|
| `VPS_HOST` | VPS hostname or IP |
| `VPS_USER` | Dedicated deployment username |
| `VPS_SSH_KEY` | Corresponding unencrypted private deployment key |
| `VPS_KNOWN_HOSTS` | VPS SSH host public-key entry in `known_hosts` format |

Verify the host key fingerprint through the Vultr console or another trusted
channel before saving its `known_hosts` entry. Do not blindly trust a key
obtained over the network. Restrict access to the production environment and
configure required reviewers if approval is desired.

The workflow file must be present on the default branch for manual dispatch.
Only deploy trusted branches or tags: their code runs on the VPS.

### 4. Deploy and verify

In GitHub, open **Actions → Deploy backend to Vultr → Run workflow**, select a
branch, and start the workflow. A tag can also be selected with
`gh workflow run deploy-backend.yml --ref <tag>`. Review the run and record the
deployed commit SHA for maintenance and rollback. Pushes do not automatically
deploy.

On the VPS, check the services using that SHA:

```bash
cd /opt/familyhub
IMAGE_TAG=<deployed-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml ps
curl --fail http://127.0.0.1:8000/api/health
```

The health endpoint checks that the backend responds; it does not verify email
delivery. If the run fails, inspect the GitHub Actions log and Compose logs:

```bash
cd /opt/familyhub
IMAGE_TAG=<deployed-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml logs --tail=100
```

### 5. Configure DNS, Nginx, and HTTPS

Point an `api` DNS record at the VPS. Install Nginx and Certbot, and configure
an HTTP Nginx site for `api.yourdomain.com` that forwards to the Compose
backend:

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the site, run `sudo nginx -t`, and reload Nginx. Once DNS resolves and
port 80 is reachable, run `sudo certbot --nginx -d api.yourdomain.com` and
enable HTTP-to-HTTPS redirection when prompted. Verify certificate renewal and
check `https://api.yourdomain.com/api/health`. Set the Cloudflare Worker's
`BACKEND_URL` to `https://api.yourdomain.com` as described below.

### Updates, backups, and rollback

Back up the database before each deployment and test restores separately. Run
the workflow again for each backend update. Production disables migration on
application startup: the workflow runs `alembic upgrade head` once before
replacing the backend. A PostgreSQL advisory lock serializes migration runners.
The old backend can continue serving requests during migration, so revisions
must be compatible with both old and new application versions during rollout.
Use staged expand/contract changes when necessary.

The initial revision creates the schema on an empty database. It adopts an
unversioned database only if its tables, columns, indexes and constraints
match the baseline; partial or incompatible schemas stop the deployment
without stamping the revision. In particular, older databases missing
`users.password_hash` or `users.name` require investigation. Back up first,
compare the reported differences with the baseline, and reconcile them
manually before retrying. Do not blindly stamp an unknown schema. The migration
does not transfer data from another database or volume.

The workflow does not automatically roll back the schema or application if
migration, startup, or a health check fails. For a rollback, first confirm
database schema compatibility and restore a backup if necessary; then use an
image from a previously deployed commit that is still present on the VPS:

```bash
cd /opt/familyhub
IMAGE_TAG=<previous-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml up -d --wait --wait-timeout 120
```

PostgreSQL data lives in a named Docker volume and persists when its container
is replaced on the same VPS. The first deployment creates a new, empty
database; existing SQLite or PostgreSQL data elsewhere is **not** imported
automatically. Changing `POSTGRES_PASSWORD` in the environment does not change
the password in an initialized database.

Back up before upgrades and store backups securely. For example, on the VPS:

```bash
cd /opt/familyhub
umask 077
IMAGE_TAG=<deployed-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml exec -T postgres \
  pg_dump -U familyhub -d familyhub -Fc > familyhub-backup.dump
```

Keep the backup only if the command succeeds, and protect and verify backups
separately. Never use `docker compose down -v` on production data.

## Frontend: Cloudflare Workers

**Prerequisites**: Node.js and npm compatible with the SPA, Wrangler
authenticated to the target Cloudflare account (`wrangler login`), and a
running HTTPS FastAPI backend reachable from Cloudflare.

The root `wrangler.jsonc` names the Worker `familyplanner`, points its entry to
`.wrangler/functions/index.js`, and serves the root `dist/` directory through
the `ASSETS` binding. `run_worker_first` routes requests through the Functions
middleware before serving assets. The Functions use Pages-style routing, but
are compiled and deployed as a **Worker**, not as a Pages project.

For direct navigation to SPA routes such as `/login`, add
`"not_found_handling": "single-page-application"` inside the `assets` object
in `wrangler.jsonc`. The checked-in configuration does not currently set this
option; without an SPA fallback, refreshing a client-side route can return 404.
Keep `binding`, `directory`, and `run_worker_first` in that object.

From the repository root, build both the SPA assets and the Worker entry:

```bash
npm ci --prefix src/spa
# This clears and rebuilds the root dist/ output directory.
npm run build --prefix src/spa -- --outDir ../../dist --emptyOutDir
cp -R public/. dist/
wrangler pages functions build functions --outdir .wrangler/functions
wrangler deploy
```

`pages functions build` **only compiles** the Functions into a Worker entry.
`wrangler deploy` deploys that entry and `dist/` using the root configuration;
do not use `wrangler pages deploy`. The ordinary `npm run build` instead writes
to `src/spa/dist/`, which is not the configured Worker assets directory. Rebuild
both outputs before every deployment so stale generated files are not deployed.

Set `BACKEND_URL` (for example `https://api.yourdomain.com`) in the Worker's
**Settings → Variables and Secrets** for each deployed Worker environment.
The middleware forwards `/api/*`, including cookies, to this backend. Leave
`VITE_API_URL` unset so browser API requests remain same-origin. The
configuration's `keep_vars: true` preserves dashboard-managed variables when
deploying.

After deployment, open the assigned `workers.dev` address or add a custom
domain under the Worker's **Settings → Domains & Routes**. Verify that `/`,
`/login`, and `/planner/` load, and that `/api/account` reaches FastAPI. A
`401` from the account endpoint can be normal when signed out; a `502` indicates
the proxy could not reach the backend. If `/api/account` does not return the
FastAPI response, check `BACKEND_URL`.

The repository includes `.github/workflows/deploy-cloudflare-workers.yml`, which
intends to deploy pushes to `main` and upload manually requested previews. It
currently needs updating before it can reliably deploy this SPA: its root
`npm ci` has no root lockfile, and it does not generate the Worker entry or root
asset output described above. Do not rely on it until its build steps are fixed.
Preview Workers must use the intended backend; otherwise previews can affect
production data.
