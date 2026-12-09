#!/usr/bin/env bash
set -euo pipefail

# One-command setup for Royal Seventeen on a Google Cloud Always Free e2-micro Ubuntu VM
# Adds 2GB swap (for smooth Docker builds on 1GB RAM), installs Docker, generates secrets,
# and starts Royal Seventeen + Caddy automatic HTTPS with persistent storage.

REPO_URL="https://github.com/KING1ADB/Achta-Birthday-Invitation-ROYAL-SEVENTEEN-.git"
APP_DIR="$HOME/royal-seventeen"

echo "=== 1/5 Ensuring 2GB swap file (for smooth Docker builds on e2-micro) ==="
if [ ! -f /swapfile ] && [ "$(free -m | awk '/^Mem:/{print $2}')" -lt 2000 ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  echo "2GB swap enabled."
fi

echo "=== 2/5 Installing Docker ==="
if ! command -v docker >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y ca-certificates curl git openssl
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER"
fi

echo "=== 3/5 Cloning / Updating Royal Seventeen ==="
if [ -d "$APP_DIR/.git" ]; then
  git -C "$APP_DIR" pull origin main
else
  git clone "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"

echo "=== 4/5 Configuring .env ==="
if [ ! -f .env ]; then
  PUBLIC_IP="$(curl -fsS https://api.ipify.org)"
  DEFAULT_DOMAIN="royal-seventeen.${PUBLIC_IP}.sslip.io"
  read -r -p "Domain name [Enter for free HTTPS: ${DEFAULT_DOMAIN}]: " SITE_DOMAIN
  SITE_DOMAIN="${SITE_DOMAIN:-$DEFAULT_DOMAIN}"

  read -r -s -p "Choose Admin Password (12+ chars, upper+lower+digit+symbol): " ADMIN_PASS
  echo ""

  TOKEN_PEPPER="$(openssl rand -base64 48 | tr -d '\n' | tr '+/' '-_' | tr -d '=')"
  LINK_ENCRYPTION_KEY="$(openssl rand 32 | base64 | tr -d '\n' | tr '+/' '-_')"

  cat > .env <<EOF
APP_ENV=production
SITE_DOMAIN=${SITE_DOMAIN}
PUBLIC_BASE_URL=https://${SITE_DOMAIN}
STORAGE_DIR=/data
WORKBOOK_TIMEZONE=Africa/Douala
COOKIE_SECURE=true
SEED_SAMPLE_DATA=true
ADMIN_USERNAME=admin
ADMIN_DISPLAY_NAME=Achta
ADMIN_PASSWORD=${ADMIN_PASS}
TOKEN_PEPPER=${TOKEN_PEPPER}
LINK_ENCRYPTION_KEY=${LINK_ENCRYPTION_KEY}
SESSION_TTL_MINUTES=480
SESSION_IDLE_MINUTES=120
RATE_LIMIT_ENABLED=true
API_DOCS_ENABLED=false
BACKUP_RETENTION=200
BACKUP_INTERVAL_HOURS=6
EOF
  chmod 600 .env
  echo "Created .env for https://${SITE_DOMAIN}"
fi

echo "=== 5/5 Building and starting Royal Seventeen + Caddy HTTPS ==="
sudo docker compose -f docker-compose.prod.yml up -d --build

echo ""
echo "================================================================"
echo "Royal Seventeen is LIVE on Google Cloud!"
grep -E '^PUBLIC_BASE_URL=' .env | sed 's/PUBLIC_BASE_URL=/Website: /'
grep -E '^PUBLIC_BASE_URL=' .env | sed 's/PUBLIC_BASE_URL=/Admin:   /;s/$/\/admin/'
echo "================================================================"
