# Deployment (Hetzner staging server)

Everything here is safe to commit. Secrets live only in `/opt/ghost-riders/.env` and `/etc/ghost-riders/backup.env` on the server.

For now Ghost Riders runs on the shared officerebels staging server (`65.21.53.225`, SSH alias `staging`, user `deploy`), next to other projects. The host's nginx owns ports 80 and 443 for every site and gets certificates with certbot. Ghost Riders only listens on `127.0.0.1:9030`.

```
internet ─▶ nginx (host, TLS) ─▶ 127.0.0.1:9030 Caddy ─┬─▶ web (Django + Gunicorn) ─▶ db (PostgreSQL 16)
                                                       ├─▶ /static (Django admin files)
                                                       └─▶ the Vue app
```

| File | Purpose |
|---|---|
| `docker-compose.yml` | `caddy`, `web` and `db`. Only Caddy publishes a port, on 127.0.0.1. |
| `Caddyfile` | Security headers, CSP, `/api` and the admin to Django, `/static`, the Vue app |
| `nginx/snowboardrebel.com.conf` | The host's nginx site: forwards the domain to Caddy, `www` redirects |
| `systemd/` | Timers: `notify_ended_sessions` every 15 min, `purge_deleted_accounts` daily, database backup nightly |
| `backup.sh` | `pg_dump` to the Storage Box, 14 rotating slots |

## How a deploy works

Every push to `main` runs the pipeline in `.gitlab-ci.yml`. After lint, tests and audits pass, the officerebels group runner `hetzner-runner` (tag `self-hosted`) builds the `web` and `caddy` images, pushes them to the GitLab registry and connects to the server over SSH as `deploy`. It copies `docker-compose.yml` and the `Caddyfile` to `/opt/ghost-riders/deploy/`, sets `IMAGE_TAG` in `.env` to the commit SHA, pulls and restarts. The web container runs migrations and `collectstatic` on start. The job fails if `/api/health/` doesn't answer within 90 seconds, and prints the last web logs.

## First-time setup (once, needs sudo)

Run these yourself: the `deploy` user needs a password for sudo.

1. **DNS** (GoDaddy): A records for `@` and `www` pointing to `65.21.53.225`. Remove the parking records and domain forwarding. Check with `dig +short snowboardrebel.com`.

2. **App folder:**

   ```bash
   ssh staging
   sudo mkdir -p /opt/ghost-riders/deploy
   sudo chown -R deploy:deploy /opt/ghost-riders
   ```

3. **`.env`** in `/opt/ghost-riders/.env`, with `chmod 600`. Don't copy `.env.example` as is: its development values for `DJANGO_ALLOWED_HOSTS` and `DJANGO_ADMIN_PATH` would break or weaken the server.

   ```bash
   DJANGO_SECRET_KEY=        # python3 -c 'import secrets; print(secrets.token_urlsafe(64))'
   DJANGO_ADMIN_PATH=        # not admin/, e.g. beheer-<random>/ (ends with /)
   SITE_DOMAIN=snowboardrebel.com
   POSTGRES_DB=ghostriders
   POSTGRES_USER=ghostriders
   POSTGRES_PASSWORD=        # python3 -c 'import secrets; print(secrets.token_urlsafe(32))'
   EMAIL_HOST=               # SMTP for password reset mails
   EMAIL_PORT=587
   EMAIL_HOST_USER=
   EMAIL_HOST_PASSWORD=
   DEFAULT_FROM_EMAIL=Ghost Riders <no-reply@snowboardrebel.com>
   IMAGE_TAG=latest
   CADDY_PORT=9030
   ```

   Compose sets `DJANGO_SETTINGS_MODULE` and `POSTGRES_HOST` itself. Without SMTP values the app works, but password reset mails fail.

4. **nginx site and certificate** (after DNS points to the server):

   ```bash
   # from your Mac, in the repo
   scp deploy/nginx/snowboardrebel.com.conf staging:/tmp/
   # on the server
   sudo cp /tmp/snowboardrebel.com.conf /etc/nginx/sites-available/snowboardrebel.com
   sudo ln -s /etc/nginx/sites-available/snowboardrebel.com /etc/nginx/sites-enabled/
   sudo nginx -t && sudo systemctl reload nginx
   sudo certbot --nginx -d snowboardrebel.com -d www.snowboardrebel.com --redirect
   ```

5. **First deploy:** push to `main` (or retry the `deploy-staging` job). Then create the admin account:

   ```bash
   ssh staging
   cd /opt/ghost-riders/deploy
   docker compose --env-file ../.env exec web python manage.py createsuperuser
   ```

   The admin is at `https://snowboardrebel.com/<DJANGO_ADMIN_PATH>`.

6. **Timers** (optional on staging):

   ```bash
   sudo cp /opt/ghost-riders/deploy/systemd/ghost-riders-* /etc/systemd/system/  # copy systemd/ there first
   sudo systemctl daemon-reload
   sudo systemctl enable --now ghost-riders-notify-ended-sessions.timer ghost-riders-purge-deleted-accounts.timer
   systemctl list-timers 'ghost-riders-*'
   ```

   The backup timer also needs `backup.sh` and `/etc/ghost-riders/backup.env` with the Storage Box location.

## Useful commands

```bash
ssh staging "cd /opt/ghost-riders/deploy && docker compose --env-file ../.env ps"
ssh staging "cd /opt/ghost-riders/deploy && docker compose --env-file ../.env logs --tail 100 web"
ssh staging "curl -s -H 'Host: snowboardrebel.com' http://127.0.0.1:9030/api/health/"
```

## Restore a backup

Copy the slot you need from the Storage Box (port 23), then:

```bash
docker compose --env-file ../.env exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < ghostriders-slot-07.dump
```
