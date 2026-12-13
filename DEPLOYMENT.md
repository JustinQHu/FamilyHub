# FamilyHub Deployment

## Production deployment

FamilyHub uses a Cloudflare Worker for the Vue SPA and API proxy, with FastAPI
and its database hosted separately. The Worker serves the static assets and
forwards `/api/*` requests to the backend.

---

#### **Backend (FastAPI) → VPS (Vultr)**

The FastAPI backend is deployed to a **Vultr VPS** ($6/month Compute plan):

**Server Specs**:
- 1 vCPU (AMD)
- 2 GB RAM
- 55 GB SSD
- 2 TB bandwidth

**What runs on Vultr**:
- FastAPI backend application
- PostgreSQL database
- Nginx reverse proxy
- SSL/TLS (Let's Encrypt)
- Optional WireGuard VPN

Provision a VPS and follow either the Docker Compose deployment instructions
below or the alternative native systemd setup. Both require Nginx and HTTPS.

**Result**: Backend API available at `https://api.your-domain.com`

---

#### **Architecture Diagram**

```
┌────────────────────────────────────────────────────────────┐
│                     Cloudflare Worker                       │
│              Vue SPA (Static Assets)                        │
│         https://familyhub.yourdomain.com                   │
└──────────────────────┬─────────────────────────────────────┘
                       │ HTTPS
                       ↓ API Requests
┌────────────────────────────────────────────────────────────┐
│                   Vultr VPS ($6/mo)                         │
│         ┌─────────────────────────────────────┐             │
│         │  Nginx (Reverse Proxy + SSL)        │             │
│         ├─────────────────────────────────────┤             │
│         │  FastAPI Backend (Uvicorn/Gunicorn)│             │
│         ├─────────────────────────────────────┤             │
│         │  PostgreSQL Database                │             │
│         └─────────────────────────────────────┘             │
│         https://api.yourdomain.com:8000/api/*              │
└────────────────────────────────────────────────────────────┘
```

---

### Manual GitHub Actions deployment (Docker Compose)

`.github/workflows/deploy-backend.yml` deploys the selected revision **only
when manually started**. It runs the full backend test suite, builds an image
tagged with the commit SHA, transfers it over SSH, and starts the backend and
PostgreSQL with `src/backend/docker-compose.production.yml`. Compose waits for
PostgreSQL and the backend `/api/health` check. The backend listens only on
`127.0.0.1:8000`; use the Nginx HTTPS reverse proxy described below.

The workflow stops before deployment if the test suite fails. Configure and
verify delivery with your real email provider before relying on registration
or invitations in production.

#### Prepare the VPS

1. Use an x86-64 VPS compatible with the GitHub-hosted runner's image. Install
   Docker Engine and the Docker Compose v2 plugin. Create a dedicated
   SSH deployment user and key, give that user access to Docker and ownership
   of `/opt/familyhub`, and authorize the public key. Docker access is
   effectively root access; restrict the account and key accordingly. Ensure
   the firewall permits SSH from the GitHub-hosted runner and HTTPS to Nginx.
2. Create `/opt/familyhub/.env.production`, owned by the deployment user and
   readable only by that user (`chmod 600`). For example, replace the
   placeholders below with real values; use the **same** randomly generated
   URL-safe PostgreSQL password in both places:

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

   Use `openssl rand -hex 32` on the VPS to generate independent passwords and
   secrets. Configure real email settings for your provider. Never commit this
   file or put its contents into the workflow. Compose forces
   `DEBUG=False`; the PostgreSQL service has no published host port.
3. Configure Nginx, TLS, and DNS as described below, but **do not** also start
   the native systemd backend or another service on port 8000.

Compose stores PostgreSQL data in a named Docker volume. It initializes a new,
empty database on first use; it does not migrate data from an existing SQLite or
PostgreSQL database. Back up and migrate existing data separately before
switching. Changing `POSTGRES_PASSWORD` in the environment does not change an
already-initialized database password; update the database credentials first.
The application creates missing tables on startup but does not provide general
schema migrations. Back up the database before upgrades; never use
`docker compose down -v` on production data.

#### Configure GitHub and deploy

Create a GitHub Actions environment named `production`; add these environment
secrets:

| Secret | Value |
|---|---|
| `VPS_HOST` | VPS hostname or IP (SSH port 22) |
| `VPS_USER` | Dedicated deployment username |
| `VPS_SSH_KEY` | Corresponding unencrypted private deployment key |
| `VPS_KNOWN_HOSTS` | VPS SSH host public-key entry in `known_hosts` format |

Verify the host key fingerprint through a trusted channel before saving the
entry; do not blindly trust a key obtained from the network. Restrict access to
the production environment and configure required reviewers if approval is
desired. In **Actions → Deploy backend to Vultr → Run workflow**, select the
revision to deploy. Only trusted revisions should be selected: the workflow
executes their code on the VPS.

If a health check fails, the workflow fails; it does not automatically roll
back. To roll back, first confirm database compatibility and restore a backup
if needed, then use an image from a previously deployed commit that is still
present on the VPS:

```bash
cd /opt/familyhub
IMAGE_TAG=<previous-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml up -d --wait --wait-timeout 120
```

Review Compose logs on the VPS if needed:

```bash
cd /opt/familyhub
IMAGE_TAG=<deployed-commit-sha> docker compose --env-file .env.production \
  -f docker-compose.production.yml logs --tail=100
```

The native systemd instructions below are an alternative to this Compose
deployment, not an additional service to run alongside it.

---

#### **Cost Summary**

| Component | Monthly Cost | Annual Cost |
|-----------|--------------|-------------|
| Vultr VPS (Backend + DB) | $6 | $72 |
| Cloudflare Workers (Frontend) | Depends on plan and usage | Depends on plan and usage |
| Domain (optional) | ~$1 | ~$12 |
| SSL Certificate | $0 (Let's Encrypt) | $0 |
| **Total** | **Varies** | **Varies** |

---

### Run Production Server Locally

For testing before deploying to Vultr:

```bash
cd src/backend
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app --bind 0.0.0.0:8000
```

## 🚀 Production Deployment

### Overview

For production, we use a **frontend-backend separation** approach:
- **Frontend**: Cloudflare Worker with static assets and bundled Functions
- **Backend**: Vultr VPS ($6/month) with PostgreSQL and Nginx
- **Total Cost**: Depends on usage and hosting plans

### Technology Stack

| Component | Service | Cost | Details |
|-----------|---------|------|---------|
| **Frontend (SPA)** | Cloudflare Workers | Varies | Vue.js assets and Functions-based proxy |
| **Backend API** | Vultr VPS (CX21) | $6/month | FastAPI + Nginx + PostgreSQL |
| **Domain** | Namecheap/Cloudflare | ~$1/month | Custom domain with DNS |
| **SSL/TLS** | Cloudflare (Free) + Let's Encrypt | Free | Auto-renewing certificates |
| **VPN** | Tailscale (Optional) | Free/Paid | Secure VPS access, optional add-on |

### Vultr VPS Recommendation

**Recommended Plan**: CX21 or CX22
- **CPU**: 2 cores
- **RAM**: 4GB (CX21) or 8GB (CX22)
- **SSD**: 60GB (CX21) or 120GB (CX22)
- **Cost**: $6/month (CX21) or $12/month (CX22)

**Why CX21/CX22**:
- Enough resources for FastAPI + PostgreSQL + Nginx
- Room for future growth (mobile apps, webhooks, background jobs)
- Simple vertical scaling to CX31 if needed
- Good price-to-performance ratio

**Location**: Frankfurt or Singapore (closest to your users)

### Deployment Architecture

```
                              Internet
                                 |
        ┌────────────────────────┼────────────────────────┐
        |                        |                        |
    Cloudflare Worker      Cloudflare Nameserver      Let's Encrypt
   (Frontend SPA)          (DNS Resolution)           (SSL Certificates)
        |                        |                        |
        └────────────────────────┼────────────────────────┘
                                 |
                          Vultr VPS (CX21)
                                 |
        ┌────────────────────────┼────────────────────────┐
        |                        |                        |
      Nginx              FastAPI Backend            PostgreSQL DB
   (Reverse Proxy)      (Python + SQLAlchemy)       (Production DB)
   - Certs (LE)         - API endpoints              - User data
   - Static redirect    - Auth (JWT/Cookie)         - Families
   - Rate limit         - Business logic             - Planner data
                        - CORS config
```

### Frontend Deployment (Cloudflare Workers)

**Prerequisites**: Node.js and npm compatible with the SPA, Wrangler authenticated
to the target Cloudflare account (`wrangler login`), and a running HTTPS FastAPI
backend reachable from Cloudflare.

The root `wrangler.jsonc` names the Worker `familyplanner`, points its entry to
`.wrangler/functions/index.js`, and serves the root `dist/` directory through
the `ASSETS` binding. `run_worker_first` routes requests through the Functions
middleware before serving assets. The Functions use Pages-style routing, but are
compiled and deployed as a **Worker**, not as a Pages project.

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
**Settings → Variables and Secrets**. Configure it for each deployed Worker
environment as appropriate. The middleware forwards `/api/*`, including
cookies, to this backend; other requests go to the SPA assets. Leave
`VITE_API_URL` unset so browser API requests remain same-origin, and run FastAPI
with `DEBUG=False` to use secure session cookies. The configuration's
`keep_vars: true` preserves dashboard-managed variables when deploying.

After deployment, open the assigned `workers.dev` address or add a custom
domain under the Worker's **Settings → Domains & Routes**. Verify that `/`,
`/login`, and `/planner/` load, and that `/api/account` reaches FastAPI. A
`401` from the account endpoint can be normal when signed out; a `502` indicates
the proxy could not reach the backend. If `/api/account` does not return the
FastAPI response, check that `BACKEND_URL` is set on the deployed Worker.

The repository includes `.github/workflows/deploy-cloudflare-workers.yml`, which
intends to deploy pushes to `main` and upload manually requested previews. It
currently needs updating before it can reliably deploy this SPA: its root
`npm ci` has no root lockfile, and it does not generate the Worker entry or root
asset output described above. Do not rely on it until its build steps are fixed.
Preview Workers must use the intended backend; otherwise previews can affect
production data.

### Alternative Backend Deployment (native systemd on Vultr VPS)

**Prerequisites**:
- Vultr account with VPS provisioned
- SSH access to VPS
- Domain pointing to VPS IP via Cloudflare DNS

**Step 1: Initial VPS Setup**

```bash
# SSH into VPS
ssh root@<VPS_IP>

# Update system packages
apt update && apt upgrade -y

# Install required packages
apt install -y python3.11 python3.11-venv python3-pip \
              postgresql postgresql-contrib \
              nginx curl wget git supervisor

# Create app user
useradd -m -s /bin/bash familyhub
su - familyhub
```

**Step 2: Clone Repository**

```bash
# As familyhub user
cd /home/familyhub
git clone https://github.com/JustinQHu/FamilyHub.git
cd FamilyHub/src/backend
```

**Step 3: Setup Python Environment**

```bash
# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Step 4: Configure PostgreSQL**

```bash
# As root, switch to postgres user
sudo -u postgres psql

# Create database and user
CREATE DATABASE familyhub;
CREATE USER familyhub_user WITH PASSWORD 'strong_password_here';
ALTER ROLE familyhub_user SET client_encoding TO 'utf8';
ALTER ROLE familyhub_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE familyhub_user SET default_transaction_deferrable TO on;
ALTER ROLE familyhub_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE familyhub TO familyhub_user;
\q
```

**Step 5: Configure Application**

```bash
# As familyhub user, create .env
cd /home/familyhub/FamilyHub/src/backend
cp .env.example .env

# Edit .env with production values:
# DATABASE_URL=postgresql://familyhub_user:password@localhost:5432/familyhub
# ENVIRONMENT=production
# SECRET_KEY=<generate-secure-key>
# CORS_ORIGINS=["https://yourdomain.com"]

# Initialize database
source venv/bin/activate
python -c "from app.database import init_db; from app import models; init_db()"
```

**Step 6: Create Systemd Service**

```bash
# As root, create service file
sudo nano /etc/systemd/system/familyhub.service

# Paste the following:
[Unit]
Description=FamilyHub FastAPI Application
After=network.target postgresql.service

[Service]
Type=notify
User=familyhub
WorkingDirectory=/home/familyhub/FamilyHub/src/backend
Environment="PATH=/home/familyhub/FamilyHub/src/backend/venv/bin"
ExecStart=/home/familyhub/FamilyHub/src/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable familyhub
sudo systemctl start familyhub
sudo systemctl status familyhub
```

**Step 7: Configure Nginx Reverse Proxy**

```bash
# As root, create Nginx config
sudo nano /etc/nginx/sites-available/familyhub

# Paste the following:
server {
    listen 80;
    server_name api.yourdomain.com;

    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;

    # SSL certificates (use Certbot with Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;

    # Reverse proxy to FastAPI
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Enable the site
sudo ln -s /etc/nginx/sites-available/familyhub /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

**Step 8: Setup SSL with Let's Encrypt**

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot certonly --standalone -d api.yourdomain.com

# Auto-renew (cron job, usually installed automatically)
sudo systemctl enable certbot.timer
```

**Step 9: Configure Cloudflare DNS**

1. Go to Cloudflare Dashboard
2. Add DNS record:
   - **Type**: A
   - **Name**: api
   - **IPv4 address**: <VPS_IP>
   - **Proxy status**: DNS only (or Proxied for Cloudflare protection)

### Monitoring & Maintenance

**Check Application Status**:
```bash
# View service logs
sudo journalctl -u familyhub -f

# Check Nginx status
sudo systemctl status nginx

# Monitor resources
top
df -h
```

**Update Application**:
```bash
cd /home/familyhub/FamilyHub
git pull origin main
cd src/backend

# Activate venv and install updates
source venv/bin/activate
pip install -r requirements.txt

# Restart service
sudo systemctl restart familyhub
```

**Database Backups**:
```bash
# Backup PostgreSQL
pg_dump -U familyhub_user familyhub > familyhub_$(date +%Y%m%d).sql

# Store backup securely (e.g., upload to S3)
```

### Optional: VPN Access to VPS

For secure admin access, set up Tailscale:

```bash
# On VPS
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# On your local machine
# Install Tailscale and authenticate
# Access VPS at its Tailscale IP
```

---
