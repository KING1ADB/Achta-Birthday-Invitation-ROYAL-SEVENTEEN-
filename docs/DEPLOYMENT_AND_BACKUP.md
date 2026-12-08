# Deployment, HTTPS, Backups & Data Retention

## 1. Architecture Requirements

- **Persistent filesystem required**: Deploy on a VPS, cloud VM, or container host with a persistent volume (e.g. Hetzner, DigitalOcean, Railway Volume, Fly.io Volume, Render Disk). Do **not** deploy to ephemeral serverless functions.
- **Single application instance**: Run Uvicorn with `--workers 1` so all reads and writes to `Birthday_Management.xlsx` are serialised safely with file locking and atomic replacement.

---

## 2. Production Deployment with Docker

1. Clone the repository on your server.
2. Generate cryptographic secrets:
   ```bash
   docker run --rm python:3.12-slim python -c "import secrets; from cryptography.fernet import Fernet; print('TOKEN_PEPPER=' + secrets.token_urlsafe(48)); print('LINK_ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
   ```
   Or locally from `backend/`:
   ```bash
   python -m app.cli generate-secrets
   ```
3. Copy `.env.example` to `.env` and fill in:
   - `PUBLIC_BASE_URL=https://your-domain.com`
   - `TOKEN_PEPPER` and `LINK_ENCRYPTION_KEY`
   - `ADMIN_USERNAME`, `ADMIN_DISPLAY_NAME`, and a strong `ADMIN_PASSWORD` (12+ chars, 3+ character classes)
   - `SEED_SAMPLE_DATA=false` (or `true` only if you want `Miss Sophia Example` auto-seeded on first start)
4. Build and start the container:
   ```bash
   docker compose up -d --build
   ```
5. Verify health:
   ```bash
   curl -fsS http://127.0.0.1:8000/api/health
   ```

---

## 3. HTTPS & Domain Setup (Caddy Example)

Point your domain's `A` / `AAAA` DNS records to your server IP, then install Caddy and configure `/etc/caddy/Caddyfile`:

```caddy
your-domain.com {
    reverse_proxy 127.0.0.1:8000
}
```

Caddy automatically provisions and renews Let's Encrypt TLS certificates and redirects HTTP to HTTPS.

---

## 4. Automated Backups & Recovery

- **In-app scheduled backups**: Every `BACKUP_INTERVAL_HOURS` (default 6 hours) and on every startup, the server writes a verified timestamped backup into `/data/backups/Birthday_Management_YYYYMMDD-HHMMSS-mmm_<reason>.xlsx`.
- **Manual backups & restores**: Available in the Admin Dashboard under **Reports & Backups**, or via CLI:
  ```bash
  docker compose exec royal-seventeen python -m app.cli verify-workbook
  docker compose exec royal-seventeen python -m app.cli backup --reason before-update
  docker compose exec royal-seventeen python -m app.cli restore --name Birthday_Management_20261215-120000-000_manual.xlsx
  ```
- **Off-site copy**: Schedule a daily cron job on the host to sync `/var/lib/docker/volumes/royal_seventeen_data/_data/backups/` to encrypted cloud storage (e.g. `rclone` or `rsync`).
- **Automatic crash recovery**: Writes go to `Birthday_Management.tmp.xlsx`, are `fsync`'d, re-parsed by OpenPyXL to verify integrity, and atomically swapped via `os.replace`. If the main file is ever damaged externally, startup quarantines the corrupt file and restores the latest valid backup automatically.

---

## 5. Post-Event Data Retention & Deletion

After the birthday celebration concludes:

1. Download a final archival copy of `Birthday_Management.xlsx` from `/admin`.
2. Permanently purge all guest data, RSVP history, backups, and uploaded portraits from the server:
   ```bash
   docker compose exec royal-seventeen python -m app.cli purge-data --confirm
   ```
3. Shut down the container and remove the volume if no longer needed:
   ```bash
   docker compose down -v
   ```
