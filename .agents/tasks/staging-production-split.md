# Plan: separate staging and production

Status: plan for 16 November 2026, nothing done yet.

## Today

| | Now |
|---|---|
| Branch | `main` deploys on every push |
| Server | shared staging server `65.21.53.225` (alias `staging`, user `deploy`) |
| URL | `https://snowboardrebel.com`, the URL production should keep |
| Data | real sign-ups land on the staging server |

## Goal

| Branch | Server | URL |
|---|---|---|
| `staging` | staging server `65.21.53.225` | `https://staging.snowboardrebel.com` |
| `main` | production server | `https://snowboardrebel.com` (unchanged) |

Flow: work on a task branch, merge into `staging`, check on the staging URL, then merge `staging` into `main` for production. Same pattern as luxerebel (`deployment-workflow.md`).

## Decisions for Tim

1. **Production server.** Options:
   - the luxerebel production server `95.217.215.198` (alias `prod`, user `root`), next to the shop: no extra cost, but Ghost Riders shares memory and a blast radius with the shop;
   - a new small Hetzner server only for Ghost Riders (about EUR 4-5 a month): clean separation, needs a new SSH key setup for the runner.
2. **Production deploy:** automatic on `main`, or a manual button in GitLab (the earlier `ci/15-pipeline` design).
3. **Data move:** is anything on staging worth keeping (real riders, admin account), or does production start empty? If kept: `pg_dump` from staging and restore on production before DNS moves.
4. **Staging access:** keep `staging.snowboardrebel.com` public, or block it for others (for example basic auth in nginx) so riders don't sign up there by mistake.

## Steps

### 1. Repo (one MR, because `.gitlab-ci.yml` changes)

- Create the `staging` branch from `main` and protect it in GitLab (no force push).
- `.gitlab-ci.yml`:
  - `build-images` runs on `main` and `staging`, tags images with the commit SHA (already done) and no longer pushes `latest` from `staging`.
  - Split the deploy job into `deploy-staging` (branch `staging`, `DEPLOY_HOST=65.21.53.225`, `SITE_DOMAIN=staging.snowboardrebel.com`) and `deploy-production` (branch `main`, production host, `SITE_DOMAIN=snowboardrebel.com`), with GitLab environments `staging` and `production`.
  - Keep the health check and `resource_group` per environment.
- `deploy/nginx/`: add `staging.snowboardrebel.com.conf` (same as now, other `server_name`).
- `deploy/README.md`, `design.md` and `tech.md`: describe both environments.
- Staging sends no real email: leave the SMTP values empty in its `.env`, or use a test mailbox.

### 2. DNS (GoDaddy)

- Add `A staging -> 65.21.53.225`.
- Lower the TTL of `@` and `www` to 600 s a day before the switch, so the move to the production server is quick.

### 3. Production server (once, needs sudo or root)

- SSH access for the runner's deploy key (`gitlab-runner@ubuntu-4gb-fsn1-1`) to the deploy user.
- `/opt/ghost-riders/.env` with **new** secrets (not copied from staging): `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `DJANGO_ADMIN_PATH`, real SMTP values.
- nginx site `snowboardrebel.com` pointing at `127.0.0.1:9030` (port is free on a new server; check `ss -ltn` on `95.217.215.198` first).
- Systemd timers: `notify_ended_sessions`, `purge_deleted_accounts`, and the nightly backup with `/etc/ghost-riders/backup.env`. Production needs the backup; staging doesn't.
- Firewall: only 22, 80, 443 open.

### 4. Switch-over (in this order)

1. Merge the MR. Push to `staging` and check `https://staging.snowboardrebel.com` (certbot for the staging name first).
2. Deploy `main` to the production server while DNS still points at staging; check it with `curl --resolve snowboardrebel.com:443:<prod-ip> https://snowboardrebel.com/api/health/` (needs a certificate, so run certbot with the DNS challenge or briefly accept HTTP on the new server).
3. If data moves: put staging in maintenance (stop `web`), `pg_dump`, restore on production.
4. Change the `@` A record to the production IP. `www` follows through its CNAME.
5. Run certbot on production for `snowboardrebel.com` and `www`.
6. On staging: change the nginx site from `snowboardrebel.com` to `staging.snowboardrebel.com`, set `SITE_DOMAIN=staging.snowboardrebel.com` in its `.env`, and remove the old certificate.
7. `createsuperuser` on production. Smoke test (task 15.5): sign up, profile, check-in, match, ride request, accept, contact link, delete account.

### 5. Afterwards

- Update the luxerebel `servers.md` steering with the Ghost Riders entries, and fix the runner tag there (`self-hosted`, not `hetzner-runner`).
- Zero-downtime deploys: see the section below. Build and test it on staging first, then use it for production.

## Zero-downtime deploys (option 3)

### Why there is a 502 today

Each deploy gives about a minute of `502 Bad Gateway` (seen on 15 November):

1. `docker compose up -d` stops the old `web` container before the new one is ready.
2. The new container runs `migrate` and `collectstatic` before Gunicorn starts.
3. The healthcheck runs every 30 s, so Docker can take 30 s to see that `web` is healthy.
4. The `caddy` image changes on every deploy (the Vue build is baked into it), so Caddy is recreated too, and it waits for `web` to be healthy (`depends_on: service_healthy`).

### Target setup

```
nginx (host) ─▶ edge: Caddy, official image, stays running ─┬─▶ web  (Django, 1-2 containers during a deploy)
                                                            └─▶ app  (Vue build, 1-2 containers during a deploy)
```

- **`edge`**: the official `caddy:2-alpine` image with `deploy/Caddyfile` mounted. It is not recreated on a normal deploy. When the Caddyfile changes, the deploy runs `caddy reload` inside it, which doesn't drop connections.
- **`app`**: a small image with the Vue build, served by a minimal Caddy `file_server` on port 8080. It replaces the current `caddy` image.
- **`web`**: unchanged Django and Gunicorn image, without migrations in its start command.

### How a deploy works

1. `docker compose pull`
2. Migrations as a separate step while the old version keeps serving:
   `docker compose run --rm web python manage.py migrate --noinput`
3. `docker rollout web`, then `docker rollout app`, using the [docker-rollout](https://github.com/wowu/docker-rollout) CLI plugin. For each service it starts a second container next to the old one, waits until the new one is healthy, and then removes the old one.
4. If the Caddyfile changed: `docker compose exec edge caddy reload --config /etc/caddy/Caddyfile`
5. The health check through `127.0.0.1:9030`, as now.

### Changes

- **`deploy/docker-compose.yml`**: split `caddy` into `edge` and `app`. `web` and `app` keep no `container_name` and no `ports` (docker-rollout needs that). Remove Caddy's `depends_on: service_healthy`. Healthchecks with `start_period` and `start_interval: 2s`, so a new container counts as healthy within seconds.
- **`deploy/Caddyfile`**: upstreams found through Docker DNS, so Caddy sees both containers during a rollout: `dynamic a web 8000` and `dynamic a app 8080`, with `refresh 1s`. Add `lb_try_duration 15s` so requests wait for a healthy container instead of failing, and active health checks on `/api/health/` (with the `Host` header set to `SITE_DOMAIN`).
- **`backend/Dockerfile`**: the start command only runs `collectstatic` and Gunicorn. Migrations move to step 2. Keep Gunicorn's graceful shutdown on `SIGTERM`, so open requests finish when the old container stops. Give the service a `stop_grace_period` of 30 s.
- **`frontend/Dockerfile`**: build the `app` image (Vue build plus a minimal static server) instead of the edge Caddy.
- **`.gitlab-ci.yml`**: the deploy job runs the steps above instead of `docker compose up -d`. Build the `app` image instead of `caddy`.
- **Server, once (needs sudo)**: install docker-rollout at a pinned release version in `/usr/local/lib/docker/cli-plugins/`. The deploy uses `DOCKER_CONFIG=/opt/ghost-riders/.docker`, which hides plugins in `~/.docker/cli-plugins`.
- **systemd timers**: `docker compose exec web ...` still works with two containers during a rollout. Check that it uses `--index 1` or the newest container.

### Rule for migrations

During a rollout, the old code runs against the new database schema for a few seconds. Every migration must work with the previous version of the code:

- Adding a table or a nullable column: fine in one deploy.
- Renaming or removing a column: two deploys. First stop using it in the code, then remove it in the next deploy.
- Write this rule in `tech.md`.

### How to test it (on staging)

1. While deploying, run a loop from the Mac: a request every 0.2 s to `/`, `/api/health/` and `/api/venues/`, logging every status code that isn't 200.
2. Pass: no 502 or 504 during the deploy, and no failed login or check-in.
3. Repeat with a deploy that includes a migration and one that changes the Caddyfile.

### Fallback

If docker-rollout causes problems, keep the edge and app split, and add an nginx error page ("Back in a minute") for `502` and `504` in the nginx site. That still cuts the gap to a few seconds and hides the raw error.

## Risks

- Certificates: Let's Encrypt only issues once DNS points at the server, so plan the order above (or use the DNS challenge).
- Real data on staging today: anyone who signs up before the switch is on the staging database. Decide (3) before announcing the URL.
- Shared production server: if Ghost Riders goes on `95.217.215.198`, a mistake there can affect the shop. Separate Compose project, `127.0.0.1` port and nginx site keep it apart, but memory is shared.
