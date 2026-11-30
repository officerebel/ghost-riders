# Design Document: Ghost Riders

## Overview

Ghost Riders is a single web application: a Vue 3 frontend served by the same host as a Django REST API, backed by PostgreSQL, deployed with Docker Compose on one Hetzner cloud server in the EU.

The design aims for the smallest system that meets the requirements and can be built by one person in three weeks:

- **One server, one domain.** The frontend and API share an origin (`snowboardrebel.com`), so Django's session cookies and CSRF protection work without CORS or tokens in the browser.
- **Django does the heavy lifting.** Built-in auth, the ORM, the admin panel (for moderation, venues and tricks) and migrations.
- **No real-time infrastructure.** In-app notifications are fetched by the frontend every 60 seconds. This is enough for planning sessions hours or days ahead.
- **Business rules live in a service layer**, not in views or serializers, so they are easy to test and reuse.

## Architecture

```mermaid
flowchart LR
    Browser["Browser (Vue 3 SPA)"] -->|HTTPS| Caddy
    subgraph Hetzner server (EU)
        Caddy["Caddy\nTLS, static files, security headers"]
        Caddy -->|/api, /admin| Gunicorn["Django + DRF\n(Gunicorn)"]
        Caddy -->|/*| Static["Vue build (static files)"]
        Gunicorn --> Postgres[(PostgreSQL 16)]
        Cron["Scheduled jobs\n(systemd timers)"] --> Gunicorn
    end
    Gunicorn -->|password reset email| SMTP["SMTP provider (EU)"]
    Cron -->|nightly pg_dump| Backup["Hetzner Storage Box"]
```

### Components

| Component | Responsibility |
|---|---|
| **Caddy** | Automatic HTTPS (Let's Encrypt), serves the Vue build, proxies `/api/` and the admin path to Gunicorn, sets security headers (CSP, HSTS, Referrer-Policy, Permissions-Policy). |
| **Django + DRF** | REST API, authentication, business rules, Django admin for moderation. |
| **PostgreSQL 16** | All data. Only reachable on the internal Docker network. |
| **Scheduled jobs** | Run Django management commands: purge deleted accounts, notify about ended sessions, back up the database. |
| **SMTP provider** | Sends password reset emails only. Configured via environment variables. In development, Django's console email backend is used. |

### Why these choices

- **Session auth instead of JWT:** with one origin, HttpOnly session cookies are simpler and safer than tokens stored in JavaScript.
- **Caddy instead of Nginx + Certbot:** one small config file and automatic certificates.
- **Polling instead of WebSockets:** avoids Django Channels and Redis. Polling can be swapped for server-sent events later.
- **django-axes** for login lockout (Requirement 1.5) instead of custom code.

## Project structure

```
ghost-riders/
├── .kiro/
│   ├── specs/ghost-riders/        # requirements, design, tasks
│   ├── steering/                  # product.md, tech.md, structure.md
│   └── hooks/                     # automation used during the build
├── backend/
│   ├── config/                    # settings (base, dev, prod), urls, wsgi
│   ├── accounts/                  # custom User, signup, login, password reset, export, delete
│   ├── riders/                    # RiderProfile, Trick, TrickGoal
│   ├── venues/                    # Venue, public timeline
│   ├── sessions_app/              # CheckIn, matching, RideRequest, crews, SessionFeedback
│   ├── safety/                    # Block, Report, auto-hide rule
│   ├── notifications/             # Notification model and API
│   ├── demo/                      # seed_demo and clear_demo commands
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── api/                   # typed API client
│   │   ├── stores/                # Pinia stores (auth, profile, notifications)
│   │   ├── views/                 # pages
│   │   ├── components/            # GhostAvatar, DayTimeline, MatchCard, ...
│   │   ├── styles/                # design tokens and theme
│   │   └── router.ts
│   └── vite.config.ts
├── deploy/
│   ├── docker-compose.yml
│   ├── Caddyfile
│   └── systemd/                   # timers for scheduled jobs
├── .gitlab-ci.yml
└── README.md
```

`sessions_app` is used instead of `sessions` to avoid clashing with `django.contrib.sessions`.

## Data model

```mermaid
erDiagram
    User ||--|| RiderProfile : has
    User ||--o{ TrickGoal : has
    User ||--o{ CheckIn : creates
    Venue ||--o{ CheckIn : at
    Venue ||--o{ RiderProfile : "home venue"
    Trick ||--o{ TrickGoal : "catalogue item"
    CheckIn ||--o{ RideRequest : "sender check-in"
    CheckIn ||--o{ RideRequest : "receiver check-in"
    RideRequest ||--o{ SessionFeedback : has
    User ||--o{ Block : blocks
    User ||--o{ Report : reports
    User ||--o{ Notification : receives
```

### Models

**User** (custom, `accounts`, email used as login)
- `email` (unique), `display_name` (max 30), `password`
- `adult_confirmed_at` (datetime, required)
- `terms_accepted_at` (datetime, required), `terms_version` (string)
- `is_demo` (bool, default false)
- `deleted_at` (datetime, nullable): set when the account is deleted and anonymised

**Venue** (`venues`)
- `name`, `slug` (unique), `city`, `country`, `timezone` (default `Europe/Amsterdam`), `is_active`
- Seeded with SnowWorld Zoetermeer and SnowWorld Landgraaf. More can be added in the admin.

**RiderProfile** (`riders`, one per user)
- `home_venue` (FK Venue, nullable until onboarding is done)
- `level`: integer choice, 1 beginner, 2 intermediate, 3 advanced, 4 expert
- `styles`: Postgres `ArrayField` of choices `park`, `rails`, `kickers`, `carving`, `butters`
- `age_band`: choice `18-24`, `25-34`, `35-44`, `45+`
- `bio` (max 280), `contact_link` (URL, https only, nullable)
- `hidden_pending_review` (bool): set by the report rule (Requirement 7.3)
- Property `is_complete`: home venue, level, at least one style and age band are set

**Trick** (`riders`, catalogue)
- `name`, `style`, `is_active`

**TrickGoal** (`riders`)
- `rider` (FK User), `trick` (FK Trick, nullable), `custom_name` (max 50, nullable)
- `status`: `working_on` or `landed`; `landed_at` (date, nullable)
- Check constraint: exactly one of `trick` and `custom_name` is set
- Max 10 with status `working_on` per rider, enforced in the service layer

**CheckIn** (`sessions_app`)
- `rider` (FK User), `venue` (FK Venue)
- `start_at`, `end_at` (timezone-aware datetimes; the API accepts a date plus local times and converts using the venue's timezone)
- `status`: `active` or `cancelled`
- Check constraint: `end_at >= start_at + 30 minutes`
- **Exclusion constraint** (Postgres `btree_gist`): no two `active` check-ins for the same rider may have overlapping time ranges. This enforces Requirement 4.4 in the database, even under concurrent requests.
- Index on `(venue, start_at)`

**RideRequest** (`sessions_app`)
- `sender`, `receiver` (FK User)
- `sender_checkin`, `receiver_checkin` (FK CheckIn)
- `message` (max 200, optional)
- `status`: `pending`, `accepted`, `declined`, `cancelled`
- `created_at`, `responded_at`
- Unique constraint on `(sender_checkin, receiver_checkin)` so a rider can't send the same request twice

**A crew** is not a separate table. A check-in's crew is its rider plus every rider linked to it through an `accepted` ride request. This keeps the data simple and avoids keeping two sources of truth in sync.

**SessionFeedback** (`sessions_app`)
- `ride_request` (FK), `rider` (FK User), `happened` (bool), `created_at`
- Unique on `(ride_request, rider)`

**Block** (`safety`)
- `blocker`, `blocked` (FK User), unique pair

**Report** (`safety`)
- `reporter` (FK User, `SET_NULL`), `reported` (FK User)
- `reason`: `harassment`, `fake_profile`, `under_18`, `unsafe`, `other`; `note` (max 500)
- `status`: `open` or `resolved`; `created_at`, `resolved_at`

**Notification** (`notifications`)
- `user` (FK), `kind` (`new_match`, `ride_request`, `request_accepted`, `checkin_cancelled`, `session_feedback`)
- `payload` (JSON with IDs only, no contact links), `created_at`, `read_at`

## Matching

### Finding candidates (Requirement 5.1, 5.2)

For a check-in `c`, candidates are active check-ins `o` where:

- `o.venue = c.venue` and `o.rider != c.rider`
- `o.end_at > now`
- overlap `min(c.end_at, o.end_at) - max(c.start_at, o.start_at) >= 30 minutes`
- neither rider has blocked the other
- `o.rider` is active, not deleted, and their profile is not `hidden_pending_review`

This is one database query with an overlap filter and `NOT EXISTS` subqueries for blocks.

### Score (Requirement 5.3, 5.4)

The score is a pure function of two profiles, so it is easy to test and has no database access. The weights live in one `MATCH_WEIGHTS` setting and add up to 100.

| Part | Max points | Rule | Reason shown |
|---|---|---|---|
| Shared trick goals | 40 | 20 per shared "working on" trick, up to 2 | "Also working on a 360" or "2 shared trick goals" |
| Level | 25 | difference 0 → 25, 1 → 15, 2 → 5, 3 → 0 | "Same level" or "Close in level" |
| Styles | 20 | 20 × (shared styles ÷ all styles of both riders) | "Both into park and rails" |
| Age range | 15 | same → 15, neighbouring → 7, otherwise 0 | "Same age range" |

Catalogue tricks are compared by ID. Free-text tricks are compared case-insensitively after trimming spaces.

```python
@dataclass(frozen=True)
class MatchResult:
    score: int           # 0..100
    reasons: list[str]   # plain-language reasons, strongest first

def score_match(a: RiderSnapshot, b: RiderSnapshot,
                weights: MatchWeights = DEFAULT_WEIGHTS) -> MatchResult: ...
```

Properties the function must keep:
- The score is always between 0 and 100.
- `score_match(a, b).score == score_match(b, a).score` (it's symmetric).
- The same inputs always give the same result.

Results are sorted by score, highest first, then by longest overlap.

### New-match notification (Requirement 5.6)

When a check-in is created, the service finds its candidates and creates a `new_match` notification for each candidate's rider. Notifications are grouped so a rider gets at most one `new_match` notification per check-in per hour.

## Ride requests and crews

State machine:

```mermaid
stateDiagram-v2
    [*] --> pending: sender sends
    pending --> accepted: receiver accepts
    pending --> declined: receiver declines
    pending --> cancelled: either check-in cancelled or sender withdraws
    accepted --> cancelled: either check-in cancelled
```

Rules enforced in `sessions_app/services.py`:

- A request is only allowed if the two check-ins are a valid match at the time of sending (same checks as matching, including blocks).
- Daily limit: at most 20 requests created by the sender in the last 24 hours (Requirement 6.2). A DRF throttle adds a general rate limit on top.
- A declined request is shown to the sender as "not this time" (Requirement 6.3).
- The contact link is only included in API responses for a crew member of an `accepted` request (Requirement 6.4). This is done in one serializer, `CrewMemberSerializer`. The only other serializer with `contact_link` is `OwnProfileSerializer`, which riders use to see and edit their own link.
- Cancelling a check-in cancels its `pending` and `accepted` requests in one transaction and notifies the other riders (Requirement 6.5).
- A scheduled job runs every 15 minutes. For accepted requests whose overlap has ended, it creates a `session_feedback` notification for both riders (Requirement 6.6).

## Safety

- Blocking removes the pair from matches in both directions and cancels pending requests between them.
- **Auto-hide rule (Requirement 7.3):** after each new report, count distinct reporters with `open` reports against that rider. At 3 or more, set `hidden_pending_review = true`. Only an admin can clear it.
- **Django admin:** list and filter reports, a "suspend rider" action (sets `is_active = false`), a "resolve" action, and management of venues and the trick catalogue. The admin URL uses a non-default path set by environment variable and is limited to staff users.
- **Safety tips (Requirement 7.5):** the frontend shows a modal before the rider's first ride request. The server stores `safety_tips_seen_at` on the profile.

## Privacy and data protection

| Requirement | Design |
|---|---|
| 8.1 EU storage | Hetzner server and Storage Box in Germany or Finland. The SMTP provider must also process data in the EU. |
| 8.2 Export | `GET /api/me/export` returns a JSON file with account, profile, trick goals, check-ins, ride requests, blocks, reports made and notifications. |
| 8.3 Deletion | `DELETE /api/me` (requires password) immediately deletes the profile, trick goals, check-ins, ride requests, feedback, blocks and notifications. It anonymises the User row (email replaced, display name "Deleted rider", `is_active=false`, `deleted_at` set). A daily `purge_deleted_accounts` job removes anonymised users without open reports after 30 days. |
| 8.4 Privacy notice | A static page in the frontend, versioned with `terms_version`. |
| 8.5 No tracking | No analytics or advertising scripts. Only essential cookies (session, CSRF). The CSP blocks third-party scripts. |
| 8.6 No sensitive logs | A logging filter removes `password`, `token` and `contact_link` fields. Request bodies are not logged. |

Data minimisation: no date of birth, no location tracking, no photos.

## API

All endpoints are under `/api/`. They return JSON and need a session cookie and CSRF token, unless marked public.

| Method and path | Purpose | Req. |
|---|---|---|
| `POST auth/signup` | Create account (email, password, display name, adult confirmation, terms) | 1.1–1.3 |
| `POST auth/login`, `POST auth/logout` | Session login and logout (django-axes lockout) | 1.4–1.5 |
| `POST auth/password-reset`, `POST auth/password-reset/confirm` | Reset flow | 1.6 |
| `GET auth/csrf` (public) | Sets the CSRF cookie for the SPA | — |
| `GET me`, `GET me/export`, `DELETE me` | Current user, export, delete | 8.2–8.3 |
| `GET/PATCH profile` | Own profile | 2 |
| `GET tricks` (public) | Trick catalogue | 3.1 |
| `GET/POST trick-goals`, `PATCH/DELETE trick-goals/{id}` | Own trick goals | 3.2–3.5 |
| `GET venues` (public) | Active venues | — |
| `GET venues/{slug}/timeline?date=` (public) | Rider counts per time block, no identities | 4.7, 9.2 |
| `GET/POST checkins`, `PATCH/DELETE checkins/{id}` | Own check-ins (DELETE cancels) | 4.1–4.6 |
| `GET checkins/{id}/matches` | Ranked matches with reasons | 5 |
| `GET checkins/{id}/crew` | Crew members, including contact links | 6.4 |
| `GET/POST ride-requests` | List incoming/outgoing, send | 6.1–6.3 |
| `POST ride-requests/{id}/accept`, `/decline`, `/withdraw` | Respond or withdraw | 6.3–6.4 |
| `POST ride-requests/{id}/feedback` | Did the session happen | 6.6 |
| `GET/POST blocks`, `DELETE blocks/{id}` | Block list | 7.1 |
| `POST reports` | Report a rider | 7.2 |
| `GET notifications`, `POST notifications/read` | In-app notifications | 5.6 |

The public timeline groups check-ins into 1-hour blocks and returns only counts. It shows counts of 1 as "1 rider" but never names, levels or IDs.

## Frontend

- **Vue 3 + Vite + TypeScript**, Vue Router, Pinia. No UI component library, so the custom theme is not fighting defaults.
- A small typed API client in `src/api/` handles the CSRF header and redirects to login on 401/403.

### Pages

| Page | Content |
|---|---|
| Landing (public) | "Today at SnowWorld Zoetermeer" day timeline with rider counts, pitch, sign-up button |
| Sign up / Log in / Reset password | Forms with the 18+ and terms checkboxes |
| Onboarding | Step-by-step: venue → level → styles → age range → trick goals → contact link |
| Day view (home) | Your upcoming check-ins on a day timeline, with match counts |
| Check-in | Create or edit: venue, date, start and end time |
| Check-in detail | Matches as cards: ghost avatar, level, styles, tricks, overlap and reasons, "Ride together?" button |
| Requests | Incoming and outgoing requests |
| Crew | Crew members, solid avatars, contact links, post-session "landed it?" |
| Profile | Edit profile and trick goals; landed tricks with dates |
| Settings | Blocked riders, export data, delete account, privacy notice |

### "Day session" theme (Requirement 9)

- **Design tokens** in CSS custom properties: snow white background, near-black blue text, ice blue and Halloween orange accents. Every text/background pair is checked for WCAG AA contrast (4.5:1 for text, 3:1 for large text and controls).
- **GhostAvatar** component: an SVG ghost built from the rider's initials and a colour based on their ID. It is drawn at about 40% opacity with a slow float when the rider has no crew for that check-in, and solid with a snowboard under it when they do.
- **DayTimeline** component: a horizontal timeline from 10:00 to 23:00, with "lift lights" for each hour and ghosts placed at check-in times. The public version shows counts only.
- **Motion:** CSS animations are wrapped in `@media (prefers-reduced-motion: no-preference)`. With reduced motion, avatars are static.
- Mobile-first layout tested from 360 px wide. Focus states are visible, and every icon button has a text label.
- Footer: "Made by Luxerebels. Not affiliated with or endorsed by SnowWorld or any venue."

## Error handling

- DRF returns errors as `{ "detail": "...", "fields": { "field": ["message"] } }` with standard status codes (400 validation, 401 not logged in, 403 not allowed, 404, 409 conflict, 429 rate limited).
- The check-in overlap exclusion constraint is caught and turned into a 409 with the message "You already have a check-in at this time."
- Users never see stack traces. In production `DEBUG=False` and errors are logged to stdout (collected by Docker), with the redaction filter applied.
- The frontend shows field errors next to inputs and other errors as short toasts in plain language.

## Security

- HTTPS only. HSTS, secure HttpOnly session cookie with `SameSite=Lax`, CSRF on all unsafe methods.
- Django password validators (minimum 10 characters, common-password check).
- All secrets (`SECRET_KEY`, database password, SMTP credentials, admin path) live in an `.env` file on the server, never in the GitLab project. `.env.example` documents them.
- Object-level permissions: every queryset for private data is filtered by `request.user`. Matches and crews check that the check-in belongs to the requester.
- Server: SSH key login only, Hetzner firewall allowing only ports 22, 80 and 443, automatic security updates, PostgreSQL not exposed outside Docker.
- Dependencies pinned. CI runs `pip-audit` and `npm audit`.

## Deployment (Hetzner)

- **Server:** for now, the shared officerebels staging server on Hetzner (65.21.53.225, Helsinki, 4 GB RAM), next to other projects. A server of its own can come later.
- **Domain:** `snowboardrebel.com` (and `www.snowboardrebel.com` redirecting to it), with A records pointing to the server. The host's nginx terminates TLS (certbot certificates) and forwards the domain to Caddy on `127.0.0.1:9030`; Caddy serves the app, routes to Django and sets the security headers.
- **Docker Compose services:** `caddy`, `web` (Django + Gunicorn, runs migrations on deploy), `db` (PostgreSQL 16 with a named volume).
- **Scheduled jobs** (systemd timers on the host running `docker compose exec web python manage.py ...`):
  - every 15 min: `notify_ended_sessions`
  - daily: `purge_deleted_accounts`
  - nightly: `pg_dump` to a Hetzner Storage Box, keeping 14 days
- **Deploy:** GitLab CI builds the frontend and backend images on the officerebels group runner `hetzner-runner` (tag `self-hosted`). Every push to `main` deploys to the staging server: the job connects over SSH with the runner's key, copies `docker-compose.yml` and the `Caddyfile`, sets `IMAGE_TAG` and runs `docker compose pull && docker compose up -d`, then waits for `/api/health/`.
- **Demo data:** `python manage.py seed_demo` creates about 15 riders marked `is_demo`, each with a "Demo" badge in the UI, plus check-ins for the next 7 days. `python manage.py clear_demo` removes them.

## Testing strategy

- **Backend:** pytest + pytest-django.
  - Unit tests for `score_match` and the overlap function, including property-based tests with Hypothesis (score always 0–100, symmetric, deterministic).
  - Service tests for check-in rules, ride request rules, the daily limit, the auto-hide rule and account deletion.
  - API tests focused on permissions, especially that `contact_link` never appears in match, profile or notification responses unless the request is accepted.
- **Frontend:** Vitest for the API client and key components (GhostAvatar states, DayTimeline).
- **End-to-end:** one manual smoke checklist run against the Hetzner deployment before recording the demo.
- **CI:** lint (ruff, eslint), type check (mypy optional, `vue-tsc`), tests, audits.

## How Kiro is used (for the submission write-up)

- **Specs:** this requirements, design and tasks set drives the build. Each task refers to requirement numbers.
- **Steering:** `product.md` (pitch, users, scope), `tech.md` (stack, conventions, security rules such as "never serialize contact_link outside CrewMemberSerializer") and `structure.md` (folder layout).
- **Hooks:** run backend tests when files in `backend/` are saved, and check for `contact_link` appearing in new serializers or log calls.
- **Build log:** short notes on which Kiro features helped, gathered during the build for the write-up and demo video.

## Trick of the month (Requirement 11)

A new Django app, `challenges`, keeps this feature separate from matching and sessions.

### Models

- **Challenge:** `month` (date, first day of the month, unique), `description`, `prize_text`, `status` (`draft`, `voting`, `active`, `closed`), optional `sponsor_name`, `sponsor_logo` (static file), `sponsor_url` (https).
- **ChallengeTrick:** `challenge` (FK), `level_group` (`beginner`, `intermediate`, `advanced`), `trick` (FK Trick), `is_shortlist` (bool, Phase B). Unique on `(challenge, level_group)` where `is_shortlist = false`.
- **ChallengeEntry:** `challenge`, `rider`, `challenge_trick`, `joined_at`. Unique on `(challenge, rider)`.
- **Landing:** `entry` (FK), `ride_request` (FK, the crew session), `clip_url` (https, optional), `claimed_at`, `confirmed_by` (FK User, nullable), `confirmed_at`. A check constraint makes sure `confirmed_by` is not the rider.
- **Vote** (Phase B): `challenge`, `rider`, `level_group`, `challenge_trick`. Unique on `(challenge, rider, level_group)`.
- **Draw** (Phase B): `challenge`, `seed`, `winner` (FK User), `drawn_at`, `drawn_by`.

### Rules (in `challenges/services.py`)

- Level groups: level 1 = beginner, level 2 = intermediate, levels 3–4 = advanced. A rider may join any group (11.4).
- Joining reuses `riders.services.add_trick_goal`, so the 10-goal limit and duplicate checks stay in one place (11.3).
- A landing can only be claimed for a ride request that is `accepted`, whose session has ended, and that includes the rider (11.5). It links to the existing post-session feedback step.
- Only the other rider in that ride request can confirm (11.6). Confirming marks the goal as landed through `riders.services.set_trick_goal_status` (11.9).
- The draw (Phase B) uses `random.Random(seed)` over confirmed landings sorted by ID, so anyone with the seed can repeat it (11.13).

### API

| Method and path | Purpose | Req. |
|---|---|---|
| `GET challenges/current` (public) | The current challenge with tricks per level group, counts and the safety note | 11.2, 11.8, 11.10 |
| `POST challenges/current/join` | Join with a `level_group` | 11.3, 11.4 |
| `GET challenges/current/landings` (public) | Display names with confirmed landings and clip links | 11.8 |
| `POST landings` | Claim a landing for a ride request | 11.5, 11.7 |
| `POST landings/{id}/confirm` | A crew member confirms | 11.6 |
| `POST challenges/current/vote` (Phase B) | Vote on the shortlist | 11.11 |

Public responses are built field by field, like matches, and never include `contact_link`, email or age range.

### Frontend

- A **ChallengeBanner** on the home view and the landing page: the trick for your level, joined and landed counts, a "Join" button and the safety note.
- The **crew page** gets a trick-of-the-month block per crew member once the session has ended: "Landed {trick}? Ask {name} for a heart", with an optional clip link. The other rider sees "{name} says they landed {trick}" with a heart button (label "Confirm {name} landed {trick}"); tapping it confirms the landing. The challenge trick is left out of the regular "landed it?" checkboxes, because it only counts once the crew confirms it.
- `GET landings` lists the landings in the rider's own crew sessions (their claims and the ones they can confirm), so the crew page needs one call.
- A **badge** on the rider's own profile: "♥ Trick of the month · Dec 2026" (`GET challenges/badges`).
- The same badges show on **match and crew cards** for other riders: matches and crew members get a `badges` list of labels, built in one query by `challenges.services.badge_labels`. Badges only, never which session or with whom.

### Privacy and legal notes

- Landings show only display names and optional clip links that the rider adds themselves.
- No video hosting, no uploads.
- Phase B draw: publish short conditions (who can join, the prize, how and when the winner is drawn, no purchase needed), in line with the Dutch code of conduct for promotional games of chance (Gedragscode Promotionele Kansspelen). Check the current rules before the first sponsored prize.

## Progression and badges (Requirement 12, after the hackathon)

Built in the `challenges` app from Requirement 11, because it reuses the same confirmed landings.

### Models

- **Ladder:** `style`, `name`, `is_active`. **LadderStep:** `ladder` (FK), `trick` (FK Trick), `position`. Unique on `(ladder, position)` and `(ladder, trick)`.
- **Badge:** `code` (unique, such as `first_crew`), `name`, `description`, `is_monthly`.
- **RiderBadge:** `rider`, `badge`, `period` (first day of the month for monthly badges, otherwise null), `awarded_at`. Unique on `(rider, badge, period)`.
- **Nomination:** `week` (Monday's date), `category` (`progress`, `helpful`, `clip`), `nominator`, `nominee`, `ride_request` (FK, the shared session). Unique on `(week, category, nominator)`. Check constraint: `nominator != nominee`.
- **WeeklyWinner:** `week`, `category`, `rider`, `picked_by`. Unique on `(week, category)`.
- **RiderProfile:** new field `show_progress_publicly` (bool, default false).

### Rules (in `challenges/progress.py`)

- **Ladder progress** = the number of steps whose trick has a confirmed landing for the rider. It's worked out on request, not stored, so it can't drift.
- **A crew session counts** when the ride request is accepted and both riders answered `happened = true` in `SessionFeedback`.
- **Badges** are awarded by one function, `award_badges(rider)`, called after a landing is confirmed and after session feedback. The unique constraint makes repeat calls harmless.
- **Streak:** weeks run Monday to Sunday in the venue's time zone. Walk back from the current week. One empty week pauses, two empty weeks in a row end the streak.
- **Nominations:** the nominee must be the other rider in an accepted ride request whose session ended in that week.

### API

| Method and path | Purpose | Req. |
|---|---|---|
| `GET progress` | Own ladders, badges and streak | 12.2, 12.5, 12.9 |
| `PATCH profile` (`show_progress_publicly`) | Opt in or out | 12.13 |
| `POST nominations` | Nominate a crew member | 12.11 |
| `GET crew-of-the-week` (public) | Winners who opted in, display names and badges only | 12.12, 12.14 |

### Frontend

- A **Progress** section on the profile: one bar per ladder with the next trick, the badges and the streak.
- After a crew session, the post-session step offers "Nominate {name} for crew of the week".
- A public **Crew of the week** page.
- The public timeline stays unchanged: counts only.
