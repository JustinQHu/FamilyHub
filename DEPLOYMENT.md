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

These steps target a **new Ubuntu 24.04 LTS x86-64 Vultr VPS**. Replace
`YOUR_VPS_IP` throughout; `deploy` is the deployment username used below.
Keep the Vultr console available and your initial SSH session open until the
deployment-user login works. On an existing VPS, review installed packages,
services, and firewall rules before changing them.

#### 1.1 Connect and install prerequisites

**On your Mac**, connect using the administrator account supplied by Vultr
(shown here as `root`). Verify the SSH host fingerprint through the Vultr
console before accepting it:

```bash
ssh root@YOUR_VPS_IP
```

**On the VPS**, check the OS and architecture, then install prerequisites:

```bash
cat /etc/os-release
dpkg --print-architecture
sudo apt-get update
sudo apt-get install -y ca-certificates curl openssl nginx certbot python3-certbot-nginx ufw
```

The architecture must be `amd64` for the image built by the workflow.

#### 1.2 Install Docker Engine and Compose

**On the VPS**, configure Docker's official package repository:

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker nginx
sudo docker run --rm hello-world
sudo docker compose version
```

If conflicting Docker/containerd packages are already installed, follow
[Docker's Ubuntu installation guide](https://docs.docker.com/engine/install/ubuntu/)
rather than removing packages blindly from a working server.

#### 1.3 Create the deployment user and directory

**On the VPS**, run:

```bash
sudo adduser deploy
sudo usermod -aG docker deploy
sudo install -d -m 700 -o deploy -g deploy /opt/familyhub
```

`adduser` prompts for the new account's password; optional account details can
be left blank. The workflow uses SSH keys, not this password. Do not grant
this account general `sudo` access. **Docker access is effectively root
access**: restrict the account and its keys.

#### 1.4 Create and authorize the deployment SSH key

**On your Mac**, generate a dedicated, unencrypted key for GitHub Actions:

```bash
ssh-keygen -t ed25519 -C "familyhub-github-actions" \
  -f ~/.ssh/familyhub_deploy -N ""
```

Do not overwrite an existing key. Keep the private key secure; only the
`.pub` file is uploaded to the VPS:

```bash
scp ~/.ssh/familyhub_deploy.pub root@YOUR_VPS_IP:/tmp/familyhub_deploy.pub
```

**In your administrator session on the VPS**, authorize the public key:

```bash
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo sh -c 'cat /tmp/familyhub_deploy.pub >> /home/deploy/.ssh/authorized_keys'
sudo chown deploy:deploy /home/deploy/.ssh/authorized_keys
sudo chmod 600 /home/deploy/.ssh/authorized_keys
rm /tmp/familyhub_deploy.pub
```

**From a new terminal on your Mac**, verify the new login:

```bash
ssh -i ~/.ssh/familyhub_deploy -o IdentitiesOnly=yes deploy@YOUR_VPS_IP
```

**In that deployment-user session on the VPS**, verify permissions:

```bash
id
docker info
docker compose version
test -w /opt/familyhub && echo "Deployment directory is writable"
```

The new login activates Docker group membership; Docker commands should not
need `sudo`. Keep this session for step 2.

#### 1.5 Configure the firewall and check ports

**In your administrator session on the VPS**, allow SSH before enabling UFW:

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
sudo ss -ltnp 'sport = :8000'
```

On a new VPS, the last command should show no listener. If port 8000 is
occupied, identify the service before proceeding; do not run a separate
systemd backend alongside Compose.

If you attach a **Vultr Firewall** group, also allow inbound TCP 22, 80, and
443 there. SSH rules must permit the GitHub-hosted runner as well as your
administrator connection; restricting port 22 only to your home IP prevents
the workflow from deploying. Leave 8000 and 5432 closed publicly. Docker
published ports can bypass UFW, so retain the production Compose loopback
binding for the backend and do not publish PostgreSQL.

#### 1.6 Obtain the verified host-key entry

**Through the Vultr console**, obtain the SSH host key fingerprint:

```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

**On your Mac**, collect an entry and compare its fingerprint with the console:

```bash
ssh-keyscan -t ed25519 YOUR_VPS_IP > ~/.ssh/familyhub_known_hosts
ssh-keygen -lf ~/.ssh/familyhub_known_hosts
```

Only use the entry if the fingerprints match. Save the contents of
`~/.ssh/familyhub_known_hosts` as `VPS_KNOWN_HOSTS`, the private
`~/.ssh/familyhub_deploy` key as `VPS_SSH_KEY`, `YOUR_VPS_IP` as `VPS_HOST`,
and `deploy` as `VPS_USER` in step 3. Do not commit either key file.

### 2. Configure backend secrets

On the VPS, create `/opt/familyhub/.env.production`, owned by the deployment
user, and restrict it with `chmod 600`. For example:

**In the deployment-user session on the VPS**, create and edit the file:

```bash
cd /opt/familyhub
umask 077
touch .env.production
chmod 600 .env.production
vi .env.production
```

Enter the following configuration and replace every placeholder:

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

Point an `api` DNS A record at the VPS IP (and only add an AAAA record if IPv6
is configured). For initial certificate issuance, use DNS-only mode if the
record is managed by Cloudflare.

**In your administrator session on the VPS**, replace `api.yourdomain.com`
with your actual backend hostname and create the Nginx site:

```bash
sudo tee /etc/nginx/sites-available/familyhub > /dev/null <<'EOF'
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
EOF
sudo ln -s /etc/nginx/sites-available/familyhub /etc/nginx/sites-enabled/familyhub
sudo nginx -t && sudo systemctl reload nginx
```

If the site or symlink already exists, inspect and update it instead of
overwriting another site's configuration. Once DNS resolves, port 80 is
reachable, and the backend deployment is healthy, run:

```bash
curl --fail http://api.yourdomain.com/api/health
sudo certbot --nginx -d api.yourdomain.com --redirect
sudo certbot renew --dry-run
curl --fail https://api.yourdomain.com/api/health
```

Certbot prompts for a contact email and acceptance of its terms.
Set the Cloudflare Worker's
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
