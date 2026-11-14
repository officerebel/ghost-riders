---
inclusion: always
---

# Tech stack and conventions

## Stack

- **Backend:** Python 3.12, Django 5, Django REST Framework, django-axes, PostgreSQL 16 (psycopg 3), Gunicorn.
- **Frontend:** Vue 3 with the Composition API and `<script setup lang="ts">`, Vite, TypeScript, Vue Router, Pinia. No UI component library; styling uses plain CSS with design tokens in CSS custom properties.
- **Hosting:** the shared officerebels staging server on Hetzner (65.21.53.225, EU) for now. Docker Compose with Caddy, Django and PostgreSQL behind the host's nginx, which terminates TLS. Domain `snowboardrebels.com`.
- **Source control and CI:** GitLab (`officerebels/ghost-riders`), GitLab CI.

## Backend conventions

- Put business rules in each app's `services.py`. Views and serializers stay thin and call services.
- Pure logic (such as `score_match` and `overlap`) has no database access, so it is easy to test.
- Settings are split into `base`, `dev` and `prod`, and read secrets from environment variables. Never commit secrets; document new variables in `.env.example`.
- Use timezone-aware datetimes. The API accepts a date plus local times and converts them using the venue's timezone.
- Errors use the shared format `{"detail": "...", "fields": {"field": ["message"]}}`.
- Format and lint with ruff. Test with pytest and pytest-django; use Hypothesis for property tests of pure functions.

## Frontend conventions

- All API calls go through the typed client in `src/api/`, which adds the CSRF header and handles errors.
- Components are small and named in PascalCase (`GhostAvatar.vue`, `DayTimeline.vue`).
- Mobile-first, usable from 360 px wide. Text and controls meet WCAG 2.1 AA contrast.
- Wrap animations in `@media (prefers-reduced-motion: no-preference)`.
- Lint with eslint and type check with `vue-tsc`. Test with Vitest.

## Security and privacy rules (always apply)

- `contact_link` is only serialized by `OwnProfileSerializer` (the rider's own profile) and `CrewMemberSerializer` (accepted crews). Never add it to any other serializer, notification payload or log line.
- Never log passwords, tokens, contact links or request bodies.
- Filter every queryset for private data by `request.user`, and check ownership of check-ins before returning matches or crews.
- Session authentication with HttpOnly, Secure, `SameSite=Lax` cookies and CSRF protection. No tokens in browser storage.
- No third-party scripts, analytics or tracking cookies.
- Pin dependency versions.

## Git and GitLab

- Work on a branch per task (for example `task/7-checkins`). When the task is finished and verified, Kiro merges it into `main` with `git merge --no-ff` and pushes `main`. The owner approved this on November 13, 2026, because the GitLab token can't create merge requests. Never force-push.
- Exception: changes to `.gitlab-ci.yml` always go through a merge request that the owner merges.
- Commit messages: short imperative summary, for example "Add check-in overlap constraint".
