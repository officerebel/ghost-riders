# Ghost Riders

**AI can teach you a trick. It can't ride the lift with you.**

Ghost Riders helps snowboarders who ride indoor snow venues alone find people to ride with. Create a profile with your level, style, trick goals and age range, check in for when you plan to ride, and see who else is riding at the same time with similar goals. When you both agree to ride together, you see each other's contact link and meet on the slope.

Made by [Luxerebels](https://luxerebels.nl) for [Kiroween 2026](https://kiroween.devpost.com/). Live at [snowrebels.com](https://snowrebels.com) (coming soon).

Not affiliated with or endorsed by SnowWorld or any other venue.

## Status

Work in progress. See the [task list](.kiro/specs/ghost-riders/tasks.md) for progress.

## Stack

| Part | Technology |
|---|---|
| Frontend | Vue 3, Vite, TypeScript, Vue Router, Pinia |
| Backend | Django 5, Django REST Framework, django-axes |
| Database | PostgreSQL 16 |
| Hosting | Hetzner Cloud (EU), Docker Compose, Caddy |
| CI | GitLab CI |

## Project layout

```
backend/    Django project and apps
frontend/   Vue 3 app
deploy/     Docker Compose, Caddy and scheduled jobs for Hetzner
.kiro/      Kiro specs, steering and hooks
```

## Local development

Configuration is read from environment variables. Copy `.env.example` to `.env` and fill in the values. Never commit `.env`.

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
python manage.py runserver
```

- API health check: http://localhost:8000/api/health/
- Django admin: http://localhost:8000/admin/ (the path is set by `DJANGO_ADMIN_PATH`)
- Lint and format: `ruff check . && ruff format --check .`
- Production settings check: `DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py check --deploy`

### Frontend

Requires Node.js 22. Run the backend first; Vite forwards `/api` and `/admin` to it, so both share one origin like in production.

```bash
cd frontend
npm ci
npm run dev          # http://localhost:5173
npm run typecheck && npm run lint && npm run build
```

## How Kiro was used

This project is built with [Kiro](https://kiro.dev) using spec-driven development.

- **Specs:** [requirements](.kiro/specs/ghost-riders/requirements.md), [design](.kiro/specs/ghost-riders/design.md) and [tasks](.kiro/specs/ghost-riders/tasks.md) were written first and drive every change. Each task refers to the requirements it covers.
- **Steering:** [product](.kiro/steering/product.md), [tech](.kiro/steering/tech.md) and [structure](.kiro/steering/structure.md) files give Kiro the product rules, stack, conventions and privacy rules, such as "contact links are only serialized for accepted crews".
- **Hooks:** added during the build (see `.kiro/hooks/`).

A fuller write-up follows before submission.

## Privacy

Ghost Riders stores the minimum data needed for matching, keeps it on EU servers, and lets riders export or delete their data at any time. There is no tracking or advertising.
