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
- Optional: deploys without downtime. Today each deploy gives about a minute of 502 while the web container starts.

## Risks

- Certificates: Let's Encrypt only issues once DNS points at the server, so plan the order above (or use the DNS challenge).
- Real data on staging today: anyone who signs up before the switch is on the staging database. Decide (3) before announcing the URL.
- Shared production server: if Ghost Riders goes on `95.217.215.198`, a mistake there can affect the shop. Separate Compose project, `127.0.0.1` port and nginx site keep it apart, but memory is shared.
