# Ghost Riders

**AI can teach you a trick. It can't ride the lift with you.**

Ghost Riders helps snowboarders who ride alone, in indoor snow halls or on the mountain, find people to ride with. You make a profile with your level, styles, trick goals and age range. Then you check in for when you plan to ride, and the app shows who else rides at the same time with similar goals. When you both say yes, you see each other's contact link and meet on the slope.

Made by [Luxerebels](https://luxerebels.com) for [Kiroween 2026](https://kiroween.devpost.com/). Live at [snowboardrebel.com](https://snowboardrebel.com) (coming soon).

Not affiliated with or endorsed by SnowWorld or any other venue.

## How it works

1. **Sign up** (18+ only) and fill in your profile: home venue, level, styles, age range, the tricks you're working on and a contact link (WhatsApp, Instagram, ...).
2. **Check in**: pick a venue, a day in the next two weeks and a start and end time.
3. **See your matches**: riders at the same venue with at least 30 minutes of shared time, ranked by a score with plain reasons such as "Also working on a backside 360" or "Same level".
4. **Ask "Ride together?"** If the other rider accepts, you form a crew and both see each other's contact link. Until then, nobody sees it.
5. **After the session** the app asks whether it happened and which tricks you landed.

Riders without a crew show up as faded ghosts. Once they're in a crew they turn solid and get a snowboard.

## Stack

| Part | Technology |
|---|---|
| Frontend | Vue 3, Vite, TypeScript, Vue Router, Pinia |
| Backend | Python 3.12, Django 5, Django REST Framework, django-axes |
| Database | PostgreSQL 16 |
| Hosting | One Hetzner Cloud server in the EU, Docker Compose, Caddy |
| CI | GitLab CI |

## Architecture

```mermaid
flowchart LR
    Browser["Browser (Vue 3 app)"] -->|HTTPS| Caddy
    subgraph Hetzner server (EU)
        Caddy["Caddy: TLS, security headers, Vue build"]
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

| Django app | What it owns |
|---|---|
| `accounts` | Users, sign-up, login lockout, password reset, data export, account deletion |
| `riders` | Profiles, the trick catalogue, trick goals |
| `venues` | Venues |
| `sessions_app` | Check-ins, the public timeline, matching, ride requests, crews, session feedback |
| `safety` | Blocks, reports and the auto-hide rule |
| `notifications` | In-app notifications |
| `demo` | `seed_demo` and `clear_demo` |

The full design, including the data model and every endpoint, is in [design.md](.kiro/specs/ghost-riders/design.md).

## Privacy and safety

- Contact links are only shown to the rider and to their accepted crew. One serializer (`CrewMemberSerializer`) is allowed to return them, and tests check every other response.
- Only an age range is stored, never a date of birth. No location tracking and no photos.
- All data stays on EU servers. No analytics, ads or third-party scripts; the Content Security Policy blocks them.
- Riders can block and report. Three riders with open reports hide someone until an admin reviews them.
- Riders can download all their data as JSON and delete their account. Deleted accounts are removed after 30 days, unless an open report still needs them.
- Passwords, tokens and contact links never reach the logs.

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
python manage.py seed_demo          # 15 demo riders with check-ins for the next 7 days
python manage.py runserver
```

| Command | What it does |
|---|---|
| `pytest` | Runs the backend tests, including Hypothesis property tests for the match score |
| `ruff check . && ruff format --check .` | Lint and format check |
| `python manage.py seed_demo` / `clear_demo` | Add or remove demo riders (marked with a "Demo" badge) |
| `python manage.py notify_ended_sessions` | Ask crews whether their session happened (every 15 minutes in production) |
| `python manage.py purge_deleted_accounts` | Remove deleted accounts after 30 days (daily in production) |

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

For now Ghost Riders runs on a shared Hetzner staging server with Docker Compose: Caddy, Django with Gunicorn, and PostgreSQL, behind the server's nginx, which handles HTTPS. The files and the server steps are in [deploy/README.md](deploy/README.md). GitLab CI runs lint, tests, `pip-audit` and `npm audit`, builds the images and deploys every push to `main`.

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

### Two Kiro agents in parallel

Week 2 was built by two Kiro agents at the same time. One built the backend (matching, ride requests, safety, privacy, demo data, deployment files). The other built the frontend. Each worked on its own git branch and in its own folder, so they never edited the same files. The backend agent wrote the API contract down in a handoff file and reviewed the frontend's typed API client against the real serializers.
