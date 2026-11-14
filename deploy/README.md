# Deployment (Hetzner)

Everything here is safe to commit. Secrets live only in `/opt/ghost-riders/.env` and `/etc/ghost-riders/backup.env` on the server.

| File | Purpose |
|---|---|
| `docker-compose.yml` | `caddy`, `web` (Django + Gunicorn) and `db` (PostgreSQL 16). Only Caddy publishes ports. |
| `Caddyfile` | HTTPS, security headers, CSP, `/api` and the admin to Django, `/static`, the Vue app |
| `systemd/` | Timers: `notify_ended_sessions` every 15 min, `purge_deleted_accounts` daily, database backup nightly |
| `backup.sh` | `pg_dump` to the Storage Box, 14 rotating slots |

## Server layout

```
/opt/ghost-riders/
├── .env            # copy of .env.example with real values (chmod 600)
└── deploy/         # this folder
/etc/ghost-riders/backup.env   # Storage Box location (chmod 600)
```

In `.env` on the server set at least `DJANGO_SECRET_KEY`, `DJANGO_ADMIN_PATH` (not `admin/`), `POSTGRES_PASSWORD`, `SITE_DOMAIN=snowrebels.com`, the SMTP values and `IMAGE_TAG`. Compose sets `POSTGRES_HOST` to `db`.

## First start

```bash
cd /opt/ghost-riders/deploy
docker login registry.gitlab.com          # deploy token with read_registry only
docker compose --env-file ../.env pull && docker compose --env-file ../.env up -d
docker compose --env-file ../.env exec web python manage.py createsuperuser

sudo cp systemd/ghost-riders-* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ghost-riders-notify-ended-sessions.timer \
  ghost-riders-purge-deleted-accounts.timer ghost-riders-backup.timer
systemctl list-timers 'ghost-riders-*'
```

## Restore a backup

Copy the slot you need from the Storage Box (port 23), then:

```bash
docker compose --env-file ../.env exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < ghostriders-slot-07.dump
```
