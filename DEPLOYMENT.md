# FamilyHub Deployment

FamilyHub uses a Cloudflare Worker to serve the Vue SPA and proxy `/api/*`
requests to FastAPI on a Vultr VPS. The backend and PostgreSQL run in Docker
Compose; Nginx provides HTTPS in front of the backend.

```text
Browser → Cloudflare Worker → /api/* → VPS Nginx → FastAPI → PostgreSQL
                    └─────── static SPA assets
```

## Backend: GitHub Actions → Vultr

The [backend workflow](.github/workflows/deploy-backend.yml) can be started
manually or called by the automatic production workflow. It checks out the
selected revision, runs the backend tests, builds an image tagged with the
commit SHA, backs up the running PostgreSQL database on the VPS, verifies the
backup archive, transfers the image over SSH, runs Alembic migrations in a
one-off container, and then starts the backend with
[production Compose](src/backend/docker-compose.production.yml). Compose waits
for PostgreSQL and `/api/health`. Tests must pass before deployment begins; a
failed migration prevents replacement of the backend container.

## Automatic production deployment

The [production workflow](.github/workflows/deploy-production.yml) runs on a
push to `main` and proceeds only when the pushed commit is the merge commit of
a pull request merged into `main`. It retries the GitHub pull-request lookup
for 25 seconds to allow the merge association to appear; other pushes are
skipped. If a merged PR is not recognized in that window, run it manually.
It can also be started manually from the `main` branch via **Actions → Deploy
merged changes to production → Run workflow** or
`gh workflow run deploy-production.yml --ref main`. Both triggers compare the
trusted `main` revision against the last successful production-workflow run and
deploy the changed backend,
SPA/Worker, or both. Renames are considered on both sides. Unknown changes
are treated as affecting both components; normally documentation-only changes
do not deploy. The first run, a previous failed or cancelled run, a manual deployment
since the last automatic run, or an unreliable baseline triggers both
deployments. An active or queued manual deployment blocks the automatic run:
wait for it to finish and re-run the automatic workflow. Avoid starting manual
deployments while an automatic run is in progress.

Automatic runs queue rather than canceling earlier runs (up to 100 pending
runs). If `main` advances
before a run selects its revision, that run fails rather than deploying with
outdated workflow logic; the newer merged PR's run deploys the latest revision.
If the newer push was not a PR merge, start the workflow manually on `main`.
When both components change, the backend deploys and passes verification before
the SPA deploys. Migrations must remain compatible with the existing SPA.

Set these **repository variables** before running either manual or automatic
deployment:

| Variable | Value |
|---|---|
| `BACKEND_PIV_URL` | Public HTTPS backend origin, for example `https://api.familyhub.justinhu.org` |
| `SPA_PIV_URL` | Public HTTPS Worker origin, for example `https://YOUR_WORKER.workers.dev` |

Use origins without credentials, paths, query strings, or trailing route
segments. A missing or invalid variable stops deployment before changes are
made. Also configure the existing backend environment secrets and Cloudflare
repository credentials described below. The automatic workflow needs Actions
read access, and its release job needs `contents: write`; repository Actions
settings and any `production` environment approvals must allow these. Push
trigger verification also requires pull requests read access.

After deployment, backend PIV checks the running image SHA, PostgreSQL
readiness, public health response and API-key enforcement. SPA PIV checks the
deployed SHA, HTML routes, JavaScript asset, health proxy and anonymous
account response through the Worker. These are non-mutating smoke checks, not
full login, email, database restore, or application end-to-end tests.

[`APP_VERSION`](APP_VERSION) is the manually maintained release version.
Update it to a new `major.minor.patch` value when a new release is wanted.
After every required deployment and PIV succeeds, the workflow creates a tag
and GitHub release for that version at the deployed commit. An existing
release is skipped, as before; an existing tag without a release must point to
that commit or the release job fails. No release is created when no component
requires deployment or when deployment/PIV fails. Manually running the
production workflow follows the same release rules; running an individual
backend or SPA workflow manually does not create a release.

**Existing deployments upgrading to backend API-key protection:** configure
the same new key in the VPS and Cloudflare first. Deploy the updated Worker
before the updated backend, following [the rollout steps](#backend-api-key-rollout).
The older backend accepts the extra header, but the newer backend rejects
requests until the Worker sends the key.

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
443 there. For public deployment, SSH rules must permit the GitHub-hosted
runner as well as your administrator connection; restricting port 22 only to
your home IP prevents the workflow from deploying. Private deployment is
described in [Private deployment over Tailscale](#private-deployment-over-tailscale).
Leave 8000 and 5432 closed publicly. Docker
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
BACKEND_API_KEY=replace_with_separate_random_hex_key
FRONTEND_URL=https://familyhub.example.com
CORS_ORIGINS=["https://familyhub.example.com"]
EMAIL_PROVIDER=smtp
EMAILS_FROM_EMAIL=verified-sender@example.com
# Platform admins for the /admin metrics dashboard (comma-separated account
# emails, case-insensitive). Leave empty to disable admin access entirely.
ADMIN_EMAILS=admin@example.com
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USE_TLS=True
SMTP_USER=replace_with_brevo_smtp_login
SMTP_PASSWORD=replace_with_brevo_smtp_key
```

Replace every placeholder. Generate independent secrets with `openssl rand
-hex 32`; the PostgreSQL password must be the same in `POSTGRES_PASSWORD` and
`DATABASE_URL`. If using a password containing URL-special characters, encode
it in the URL. The `BACKEND_API_KEY` must be a separate random secret, also
configured as a Cloudflare Worker secret below. Do not commit the file or
place its contents in the workflow.
Compose forces `DEBUG=False` and does not publish PostgreSQL's port.

#### Configure Brevo transactional email

1. Create a Brevo account and enable transactional email sending. Add and
   authenticate your sending domain, then create a verified sender in Brevo.
   Set `EMAILS_FROM_EMAIL` to that sender's address.
2. Open Brevo's [SMTP settings](https://app.brevo.com/settings/keys/smtp).
   Copy the **SMTP login** to `SMTP_USER` and create an **SMTP key** for
   `SMTP_PASSWORD`. The SMTP login may differ from your Brevo account email;
   the SMTP key is not your account password or an API key.
3. Use the host and port shown above with `SMTP_USE_TLS=True` (STARTTLS).
   Brevo also supports port `2525` if port `587` is blocked. Port `465` uses
   implicit TLS and is not supported by this SMTP configuration.
4. Save `.env.production` with mode `600`. Deploy or redeploy with the
   workflow so the backend container picks up the changes. Never put the SMTP
   key in GitHub, source files, screenshots, or shared logs.
5. After deployment, request a registration or sign-in verification code at
   the app and confirm it arrives in your inbox. Check spam and Brevo's
   transactional logs if needed; a successful health check does not verify
   email delivery.

See [Brevo's SMTP instructions](https://help.brevo.com/hc/en-us/articles/7924908994450-Send-transactional-emails-using-Brevo-SMTP)
for account and sender requirements. The existing generic SMTP and SendGrid
providers remain available for other deployments.

#### Platform admin access (metrics dashboard)

The `/admin` page shows platform-wide metrics aggregated across all families
(overview totals, recent users/families, top planner items, recent activity).
Access is controlled solely by `ADMIN_EMAILS` in `.env.production` — the
backend loads it via the Compose `env_file`, so no GitHub secret or Worker
secret is involved. The allowlist is a comma-separated list of registered
account emails, matched case-insensitively; family ownership does **not**
grant access.

- Leave `ADMIN_EMAILS` empty (or unset) and the dashboard is fail-closed:
  signed-in users see "You do not have platform admin access." and their
  `/api/admin/metrics/*` requests return `403`.
- To grant access, add the user's registered email, save the file with mode
  `600`, and redeploy the backend (or recreate the container) so the new
  allowlist is loaded. Removing an email takes effect the same way.
- Verify after deploying: sign in as an allowlisted account and open `/admin`
  through the Worker; a non-admin account should see the access-denied
  message. In the browser's network panel, check the overview request: an
  allowlisted session returns `200` and a non-admin session returns `403`.
  A request without a session returns `401`. See
  [API_ENDPOINTS.md](API_ENDPOINTS.md#platform-admin-metrics) for the full
  endpoint list.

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

#### Private deployment over Tailscale

The backend workflow defaults to public SSH when the Actions variable
`DEPLOY_TRANSPORT` is unset or `public`. To use private SSH through the
Headscale setup in VPNServices:

1. Enroll the VPS host in Headscale separately from its Headscale container.
   Verify a new ordinary SSH session to its Tailscale IPv4 address and keep
   the provider console and existing sessions available for recovery.
2. Configure Headscale policy to allow the CI runner to reach the VPS on TCP
   22. Create a reusable, ephemeral preauthorization key with the appropriate
   CI tag, and save it as the `production` environment secret
   `HEADSCALE_AUTH_KEY`. Restrict access and rotate it before expiration.
3. Collect the SSH host key for the Tailscale address with
   `ssh-keyscan -t ed25519 VPS_TAILSCALE_IP`, and verify its fingerprint
   against the VPS console before replacing `VPS_KNOWN_HOSTS`. Set `VPS_HOST`
   to that Tailscale IPv4 address; retain `VPS_USER` and `VPS_SSH_KEY`.
4. Set these Actions variables at repository or `production` environment
   scope (environment variables take precedence):

   | Variable | Value |
   |---|---|
   | `DEPLOY_TRANSPORT` | `tailscale` |
   | `HEADSCALE_URL` | Headscale HTTPS origin, without a path, e.g. `https://headscale.example.com` |
   | `TAILSCALE_VERSION` | Pinned stable version, e.g. `1.106.6` (at least `1.80.0`) |

   Set `DEPLOY_TRANSPORT` as a variable, not a secret. Private mode requires a
   `100.64.0.0/10` IPv4 target and fails rather than falling back to public
   SSH. The runner joins Headscale temporarily, disables DNS and subnet-route
   acceptance, and still authenticates with the deployment SSH key and verified
   host key. It uses ordinary OpenSSH, not Tailscale SSH.
5. Run a backend deployment and confirm the entire run and a fresh private SSH
   session succeed before restricting public port 22. Permit SSH on
   `tailscale0`, retain recovery access, and check both the host and provider
   firewalls. Keep ports 80 and 443 open as needed for HTTPS and certificate
   renewal. A successful Headscale join alone does not establish SSH access.

If enrollment or SSH fails, check the key's expiry and tags, Headscale policy,
the runner's route output, the VPS Tailscale service and firewall, and the SSH
host key. Avoid deploying while changing transport settings. To return to
public mode, restore the verified public `VPS_HOST` and matching
`VPS_KNOWN_HOSTS`, then unset `DEPLOY_TRANSPORT` or set it to `public`.

### 4. Deploy and verify

In GitHub, open **Actions → Deploy backend to Vultr → Run workflow**, select a
branch, and start the workflow. A tag can also be selected with
`gh workflow run deploy-backend.yml --ref <tag>`. Review the run and record the
deployed commit SHA for maintenance and rollback. Merged PRs also deploy
automatically as described above; ordinary direct pushes do not trigger this
workflow.

For a genuinely new installation only, verify there is no existing production
database, Compose file, or database volume and select the `bootstrap` input
when manually starting the workflow. This explicitly skips the pre-deployment
backup; automatic runs never use it. If an existing database or Compose
configuration is present, do not use bootstrap.

On the VPS, check the services using that SHA:

```bash
cd /opt/familyhub
IMAGE_TAG=<deployed-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml ps
curl --fail http://127.0.0.1:8000/api/health
```

The health endpoint checks that the backend responds; it does not verify email
delivery. If `ADMIN_EMAILS` is set, also confirm `/admin` loads metrics for an
allowlisted account and shows the access-denied message for a non-admin (see
[Platform admin access](#platform-admin-access-metrics-dashboard)). If the run
fails, inspect the GitHub Actions log and Compose logs:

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

Before each non-bootstrap backend deployment the workflow saves a custom-format
PostgreSQL dump under `/opt/familyhub/backups/`, checks that its archive table
of contents is readable, and stops before migration if the backup fails. Files
are private to the deployment user and retained until an operator removes them.
Monitor disk space, copy backups to secure offsite storage, and test restores
separately; archive inspection is not a restore test. The dump is a snapshot
and does not include writes made after it starts. Production disables migration on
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

The [Cloudflare workflow](.github/workflows/deploy-cloudflare-workers.yml)
deploys the **live production Worker** manually or when called after a merged
PR. It does not create previews. The automatic parent workflow creates releases.
It installs the SPA dependencies, tests the backend proxy, builds the SPA and
Functions, and deploys the Worker. It does not currently run the entire
frontend suite: several older tests need their imports updated after the
repository reorganization.

The root `wrangler.jsonc` names the Worker `familyhub`. The workflow builds
the Pages-style Functions into a Worker entry and serves the SPA through its
`ASSETS` binding; this is a **Worker deployment**, not a Pages project.
The configured SPA fallback supports refreshing client-side routes.

### 1. Prepare the backend and Cloudflare account

1. Complete the backend deployment and HTTPS setup above. From your Mac,
   verify the public endpoint:

   ```bash
   curl --fail https://api.familyhub.justinhu.org/api/health
   ```

   Replace the hostname if yours differs. Fix DNS, firewall or certificate
   errors before proceeding.
2. Sign in to the intended Cloudflare account, enable Workers and choose a
   `workers.dev` subdomain if prompted. Note the **Account ID** on the
   Workers & Pages overview page.
3. Create an [API token](https://dash.cloudflare.com/profile/api-tokens) using
   the **Edit Cloudflare Workers** template, scoped to the intended account.
   Save it securely. See Cloudflare's
   [CI/CD token guidance](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/).

### 2. Configure GitHub Actions

In the GitHub repository, open **Settings → Secrets and variables → Actions**:

1. Under **Secrets**, add a repository secret named `CLOUDFLARE_API_TOKEN`
   containing the Cloudflare API token.
2. Under **Variables**, add a repository variable named
   `CLOUDFLARE_ACCOUNT_ID` containing the account ID.
3. Add the `BACKEND_PIV_URL` and `SPA_PIV_URL` repository variables described
   in [Automatic production deployment](#automatic-production-deployment).

The workflow reads repository-level values; the backend's `production`
environment secrets are separate. Do not paste the token into logs, source
files, or the GitHub variable field. If these entries already exist, verify
they correspond to the intended account; replace the token if necessary.

### 3. Run the production deployment

1. Commit and push the updated workflow and configuration. GitHub requires the
   workflow file on the default branch for manual dispatch.
2. In GitHub, open **Actions → Deploy to Cloudflare Workers → Run workflow**.
   Select the trusted branch or tag to deploy, then select **Run workflow**.
   This immediately targets the live `familyhub` Worker after the build
   and tests pass.
3. Open the run and confirm all steps succeed. Record the selected commit SHA
   and Worker URL from the deployment output. To deploy again, repeat these
   steps. For rollback, select a previous deployment in the Cloudflare dashboard
   and follow its rollback controls. Confirm the selected version is
   compatible with the current backend.

Alternatively, run from a machine authenticated to GitHub:

```bash
gh workflow run deploy-cloudflare-workers.yml --ref main
```

### 4. Set the backend URL

In Cloudflare, open **Workers & Pages → familyhub → Settings → Variables
and Secrets**:

1. Add the plaintext variable `BACKEND_URL` with the HTTPS backend origin,
   for example `https://api.familyhub.justinhu.org`.
2. Add `BACKEND_API_KEY` as an **encrypted secret**, using exactly the same
   key as in the VPS `.env.production`. Save/deploy the configuration as
   prompted. Never use a `VITE_` variable for this key or expose it in the SPA.

On the first deployment, configure these immediately after the Worker
appears; API requests will fail until both are set. The Worker's
`keep_vars: true` preserves dashboard-managed variables on later deployments;
secrets are also retained. Leave `VITE_API_URL` unset so browser requests stay
same-origin.

### 5. Verify the Worker

1. Open the deployed `workers.dev` URL, or add a custom domain under the
   Worker's **Settings → Domains & Routes**.
2. Visit `/`, `/login`, and `/planner/` and refresh each page.
3. Request `/api/health` through the Worker, replacing the example URL:

   ```bash
   curl --fail https://YOUR_WORKER_URL/api/health
   ```

4. Test sign-in and email delivery. A `401` from `/api/account` is normal
   when signed out; a `502` means the proxy could not reach the backend. If
   API calls fail, check `BACKEND_URL`, backend HTTPS, and the workflow and
   Worker logs.

### Backend API-key rollout

The Worker overwrites any browser-supplied `X-FamilyHub-API-Key` header with
its own secret before forwarding. FastAPI checks this header on every HTTP
path except `/api/health`; missing or incorrect keys return `401`, and missing
server configuration returns `503`. The key authenticates the proxy, not the
user: account sessions and permissions remain required.

For an existing deployment, avoid a mismatched-key outage:

1. Generate a new random key with `openssl rand -hex 32` in a private terminal.
   Add it as `BACKEND_API_KEY` in `/opt/familyhub/.env.production` on the VPS.
   Keep the file mode `600`; do not commit, paste into logs, or share the key.
2. Add the **same** value as an encrypted `BACKEND_API_KEY` secret to the
   existing `familyhub` Worker in Cloudflare. Do not add it as a GitHub Actions
   variable or a `VITE_` value.
3. Commit and push these application changes, then run **Deploy to Cloudflare
   Workers** first. Confirm the Worker can still reach `/api/health`.
4. Run **Deploy backend to Vultr**. Verify that direct access to
   `https://api.yourdomain.com/api/account` without the key returns `401`
   with `Invalid backend credentials.`, then test sign-in through the Worker.
   Health remains available without the key.

For a new installation, configure the same secret on both sides before
relying on API calls; the backend may be deployed before the Worker exists.
The deployment uses a single key, so rotating it later requires a brief
maintenance window: update the secret on both sides and redeploy the backend.
Never deploy an older unprotected backend image as a rollback without
understanding that it removes this protection.
