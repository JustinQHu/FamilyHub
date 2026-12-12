# FamilyHub Deployment

> Moved from the README.

## 🏭 Production Build & Deployment

### Build Frontend

```bash
cd src/spa
npm run build
```

The compiled SPA will be in `src/spa/dist/`.

### Production Deployment

FamilyHub uses a **split deployment architecture** for optimal performance and cost:

#### **Frontend (Vue SPA) → Cloudflare Pages**

The Vue SPA is deployed to **Cloudflare Pages** (free tier):

```bash
# Build Vue app
cd src/spa
npm run build

# Install Wrangler CLI
npm install -g wrangler

# Deploy to Cloudflare Pages
wrangler pages deploy dist
```

**Benefits**:
- ✅ **Free hosting** (Cloudflare Pages free tier)
- ✅ **Global CDN** (served from edge locations worldwide)
- ✅ **Automatic SSL** (HTTPS included)
- ✅ **Fast static serving** (optimized for SPA)
- ✅ **No database needed** (stateless frontend)

**Result**: Frontend available at `https://your-domain.pages.dev` or custom domain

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

**Deployment Steps**:

1. Create Vultr account and deploy Ubuntu 24.04 LTS instance
2. Follow the **[VULTR_DEPLOYMENT_GUIDE.md](./VULTR_DEPLOYMENT_GUIDE.md)** for complete setup:
   - Adjust paths from `backend/` to `src/backend/` in the guide
   - System configuration
   - PostgreSQL installation
   - FastAPI application setup
   - Nginx configuration
   - SSL/HTTPS with Let's Encrypt

3. Run production server:
```bash
# Via Systemd service (recommended)
sudo systemctl start familyhub-api.service

# Or manually with gunicorn
cd src/backend
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app
```

**Result**: Backend API available at `https://api.your-domain.com`

---

#### **Architecture Diagram**

```
┌────────────────────────────────────────────────────────────┐
│                     Cloudflare Pages                        │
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

#### **Deployment via Docker (Vultr)**

Alternatively, deploy using Docker:

```bash
# Build Docker image
docker build -t familyhub-backend ./src/backend

# Run container
docker run -d \
  --name familyhub-api \
  -p 8000:8000 \
  --env-file .env \
  familyhub-backend

# Start/stop
docker stop familyhub-api
docker start familyhub-api
```

---

#### **Cost Summary**

| Component | Monthly Cost | Annual Cost |
|-----------|--------------|-------------|
| Vultr VPS (Backend + DB) | $6 | $72 |
| Cloudflare Pages (Frontend) | $0 | $0 |
| Domain (optional) | ~$1 | ~$12 |
| SSL Certificate | $0 (Let's Encrypt) | $0 |
| **Total** | **~$7/month** | **~$84/year** |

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
- **Frontend**: Served from Cloudflare Pages (free global CDN)
- **Backend**: Vultr VPS ($6/month) with PostgreSQL and Nginx
- **Total Cost**: ~$7/month

### Technology Stack

| Component | Service | Cost | Details |
|-----------|---------|------|---------|
| **Frontend (SPA)** | Cloudflare Pages | Free | Vue.js built app, automatic deployments from git |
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
    Cloudflare Pages       Cloudflare Nameserver      Let's Encrypt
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

### Frontend Deployment (Cloudflare Pages)

**Prerequisites**:
- GitHub repository connected to Cloudflare
- Repository contains `src/spa/` folder

**Steps**:

1. **Connect Repository**
   - Go to [Cloudflare Pages](https://pages.cloudflare.com)
   - Click "Create a project"
   - Select your GitHub repository
   - Authorize Cloudflare to access your repo

2. **Configure Build Settings**
   - **Framework**: Vue.js
   - **Build command**: `npm run build`
   - **Build output directory**: `src/spa/dist`
   - **Environment variables**: set `BACKEND_URL` (e.g. `https://api.yourdomain.com`) in Pages → Settings → Variables.
     `functions/_middleware.js` then proxies every `/api/*` request (cookies included) to FastAPI:
     `Browser → Cloudflare Pages Function proxy → FastAPI`. Don't set `VITE_API_URL`; the SPA stays same-origin.
     Run the backend with `DEBUG=False` so the session cookie is `Secure`.

3. **Custom Domain**
   - Add custom domain in Pages settings
   - Update DNS nameservers to Cloudflare
   - SSL/TLS automatically provisioned

4. **Automatic Deployments**
   - Every push to main/specified branch auto-deploys
   - Preview deployments for pull requests
   - Easy rollback to previous deployments

**Alternative**: Manual deployment using `wrangler` CLI
```bash
npm install -g wrangler
wrangler pages deploy src/spa/dist
```

### Backend Deployment (Vultr VPS)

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
