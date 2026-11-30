# Ghost Riders

**AI can teach you a trick. It can't ride the lift with you.**

Ghost Riders helps snowboarders who ride alone, in indoor snow halls or on the mountain, find people to ride with. You make a profile with your level, styles, trick goals and age range. Then you check in for when you plan to ride, and the app shows who else rides at the same time with similar goals. When you both say yes, you see each other's contact link and meet on the slope.

Made by [Luxerebels](https://luxerebels.com) for [Kiroween 2026](https://kiroween.devpost.com/). Live at [snowboardrebel.com](https://snowboardrebel.com).

Not affiliated with or endorsed by SnowWorld or any other venue.

## How it works

1. **Sign up** (18+ only) and fill in your profile: home venue, level, styles, age range, the tricks you're working on and a contact link (WhatsApp, Instagram, ...).
2. **Check in**: pick a venue, a day in the next two weeks and a start and end time.
3. **See your matches**: riders at the same venue with at least 30 minutes of shared time, ranked by a score with plain reasons such as "Also working on a backside 360" or "Same level".
4. **Ask "Ride together?"** If the other rider accepts, you form a crew and both see each other's contact link. Until then, nobody sees it.
5. **After the session** the app asks whether it happened and which tricks you landed.
6. **Trick of the month**: join this month's trick for your level, or an easier or harder one. Land it in a crew session and your crew confirms it with a ♥. Confirmed landings earn a badge that other riders see on your card.

Riders without a crew show up as faded ghosts. Once they're in a crew they turn solid and get a snowboard.

Venues: the nine SnowWorld locations (Zoetermeer, Landgraaf, Amsterdam, Rucphen-Breda, Terneuzen, Antwerpen, Amnéville, Bispingen and Neuss) plus the first mountains, Kitzsteinhorn Kaprun and LAAX. Each venue has its own time zone, so check-in times are always local.

## Stack

| Part | Technology |
|---|---|
| Frontend | Vue 3, Vite, TypeScript, Vue Router, Pinia |
| Backend | Python 3.12, Django 5, Django REST Framework, django-axes |
| Database | PostgreSQL 16 |
| Hosting | Hetzner Cloud in the EU: Docker Compose with Caddy, behind the server's nginx |
| CI/CD | GitLab CI with a self-hosted Hetzner runner for builds and deploys |

## Architecture

```mermaid
flowchart LR
    Browser["Browser (Vue 3 app)"] -->|HTTPS| Nginx
    subgraph Hetzner server (EU)
        Nginx["nginx on the host: TLS (Let's Encrypt)"] -->|127.0.0.1:9030| Caddy
        Caddy["Caddy: security headers, CSP, Vue build"]
        Caddy -->|/api, admin| Django["Django + DRF (Gunicorn)"]
        Django --> Postgres[(PostgreSQL 16)]
        Timers["systemd timers"] --> Django
    end
    Timers -->|nightly pg_dump| Backup["Hetzner Storage Box"]
```

- **One origin.** The app and the API share `snowboardrebel.com`, so Django's session cookies and CSRF protection work without tokens in the browser.
- **Business rules in services.** Each Django app keeps its rules in `services.py`. Views and serializers stay thin.
- **Matching is a pure function.** `sessions_app/matching.py` has no database access. The weights live in one setting, `MATCH_WEIGHTS`.
- **The database enforces the hard rules.** A PostgreSQL exclusion constraint stops a rider from having two check-ins at the same time, even under parallel requests.
- **No real-time stack.** The app polls for notifications every 60 seconds, which is enough for planning a session.
- **Trust comes from the crew.** A trick-of-the-month landing only counts once the other rider from that session confirms it. The database refuses a landing confirmed by the rider who claimed it.

| Django app | What it owns |
|---|---|
| `accounts` | Users, sign-up, login lockout, password reset, data export, account deletion |
| `riders` | Profiles, the trick catalogue, trick goals |
| `venues` | Venues |
| `sessions_app` | Check-ins, the public timeline, matching, ride requests, crews, session feedback |
| `safety` | Blocks, reports and the auto-hide rule |
| `notifications` | In-app notifications |
| `challenges` | Trick of the month: monthly challenges, entries, landings, crew confirmation and badges |
| `demo` | `seed_demo` and `clear_demo` |

The full design, including the data model and every endpoint, is in [design.md](.kiro/specs/ghost-riders/design.md).

## Privacy and safety

- Contact links are only shown to the rider and to their accepted crew. One serializer (`CrewMemberSerializer`) is allowed to return them, and tests check every other response.
- Only an age range is stored, never a date of birth. No location tracking and no photos.
- All data stays on EU servers. No analytics, ads or third-party scripts; the Content Security Policy blocks them.
- Riders can block and report. Three riders with open reports hide someone until an admin reviews them.
- Riders can download all their data as JSON and delete their account. Deleted accounts are removed after 30 days, unless an open report still needs them.
- Passwords, tokens and contact links never reach the logs.
- Public trick-of-the-month lists show display names, tricks and optional clip links only. Clips are links the rider adds; the app hosts no video.

## Local development

Configuration comes from environment variables. Copy `.env.example` to `.env` and fill it in. Never commit `.env`.

### Backend

Requires Python 3.12 and Docker.

```bash
cp .env.example .env
docker compose -f docker-compose.dev.yml --env-file .env up -d   # PostgreSQL 16 on localhost:5432

cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo          # 15 demo riders, check-ins for 7 days, a trick of the month
python manage.py runserver
```

| Command | What it does |
|---|---|
| `pytest` | Runs the backend tests, including Hypothesis property tests for the match score |
| `ruff check . && ruff format --check .` | Lint and format check |
| `python manage.py seed_demo` / `clear_demo` | Add or remove demo riders (marked with a "Demo" badge), and seed this month's trick of the month with demo landings |
| `python manage.py notify_ended_sessions` | Ask crews whether their session happened (every 15 minutes in production) |
| `python manage.py purge_deleted_accounts` | Remove deleted accounts after 30 days (daily in production) |
| `python manage.py pitch_stats [--since YYYY-MM-DD]` | Real-rider numbers for the pitch: sign-ups, check-ins, crews, sessions that happened and landings. Demo and staff accounts don't count |

- API health check: http://localhost:8000/api/health/
- Django admin: http://localhost:8000/admin/ (the path is set by `DJANGO_ADMIN_PATH`)

### Frontend

Requires Node.js 22. Start the backend first. Vite forwards `/api` and `/admin` to it, so both share one origin like in production.

```bash
cd frontend
npm ci
npm run dev          # http://localhost:5173
npm run typecheck && npm run lint && npm run build
```

## Deployment

For now Ghost Riders runs on a shared Hetzner server with Docker Compose: Caddy, Django with Gunicorn, and PostgreSQL, behind the server's nginx, which handles HTTPS. Every push to `main` runs the pipeline in [.gitlab-ci.yml](.gitlab-ci.yml):

| Stage | Where | What |
|---|---|---|
| lint, test, audit | GitLab hosted runners | ruff, eslint, `vue-tsc`, pytest with PostgreSQL, Vitest, `manage.py check --deploy`, `pip-audit`, `npm audit` |
| build | self-hosted Hetzner runner | The `web` and `caddy` images, tagged with the commit SHA, pushed to the GitLab registry |
| deploy | self-hosted Hetzner runner | Over SSH: copy the Compose file and Caddyfile, pull, restart, then wait for `/api/health/` |

After a deploy, `python deploy/smoke_test.py https://snowboardrebel.com` runs the rider flow against the live site with two throwaway accounts and deletes them again. The server setup is in [deploy/README.md](deploy/README.md).

Next steps after the hackathon: a separate production server with `staging` and `main` branches, and deploys without the short gap while the web container restarts.

## How Kiro was used

Ghost Riders was built with [Kiro](https://kiro.dev), spec first.

### Specs

The [requirements](.kiro/specs/ghost-riders/requirements.md), [design](.kiro/specs/ghost-riders/design.md) and [tasks](.kiro/specs/ghost-riders/tasks.md) were written before any code. Every task names the requirements it covers, and every change starts from a task. When the theme changed from night to day, the requirements, design and steering were updated in the same commit as the code, so the spec never fell behind.

### Steering

Three steering files are loaded into every Kiro session:

| File | What it gives Kiro |
|---|---|
| [product.md](.kiro/steering/product.md) | The pitch, the users and what is out of scope |
| [tech.md](.kiro/steering/tech.md) | The stack, conventions and privacy rules, such as "never serialize `contact_link` outside `CrewMemberSerializer`" |
| [structure.md](.kiro/steering/structure.md) | Where each kind of file goes |

Because the privacy rules live in steering, every session follows them without being reminded. The contact-link tests in `sessions_app/tests/test_contact_link_privacy.py` came straight from one of those rules.

### Hooks

Two hooks in [.kiro/hooks](.kiro/hooks) turn the most important steering rules into checks that run before Kiro's shell commands:

| Hook | Before | What it does |
|---|---|---|
| [contact-link-guard](.kiro/hooks/contact-link-guard.json) | every `git commit` | Runs [ci/check_contact_link.py](ci/check_contact_link.py), which parses the backend code and blocks the commit when `contact_link` appears anywhere except the model, the log redaction, `OwnProfileSerializer` and `CrewMemberSerializer` |
| [git-rules](.kiro/hooks/git-rules.json) | every `git push` | Blocks force-pushes, and pushes to `main` that change `.gitlab-ci.yml`, which must go through a merge request |

The git hook caught Kiro on its first run: a test command contained the words of a force-push, and the hook stopped it. The guard now ignores quoted text, so commit messages don't trigger it.

### Tasks run by Kiro

Tasks were run from the task list in Kiro. The run history in [tasks.meta.json](.kiro/specs/ghost-riders/tasks.meta.json) records 88 runs over 20 tasks, in 15 sessions. Optional tests are marked with `*`; verification checks that may not be skipped say "(do not skip)".

### Two Kiro agents in parallel

Week 2 was built by two Kiro agents at the same time. One built the backend (matching, ride requests, safety, privacy, demo data, deployment files). The other built the frontend. Each worked on its own git branch and in its own folder, so they never edited the same files. The backend agent wrote the API contract down in a handoff file and reviewed the frontend's typed API client against the real serializers.

### Kiro as the release engineer

In week 3 Kiro took the app from localhost to a live URL. It reused the deploy pattern of an existing Luxerebels project, kept every secret out of the repo, and fitted Ghost Riders onto a shared server behind the existing nginx. It ran the whole stack in Docker on the laptop, with nginx in front, before the first real deploy. That run caught a health check that would have failed every deploy. When the first pipelines failed, Kiro read the job logs and fixed each cause: a security advisory in Django REST framework, a test that broke after 23:00, and jobs that landed on the wrong runner. Changes to `.gitlab-ci.yml` always went through a merge request that the founder merged, as the steering requires.

### Spec changes stay in the spec

New ideas went into the spec before any code. Trick of the month started as requirement 11 with its own tasks (18–20). When the founder asked for a heart to confirm landings, and for badges on rider cards, the requirement and the design were updated in the same branch as the code.

## License

[MIT](LICENSE), © 2026 Luxerebels.
