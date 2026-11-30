# Implementation Plan: Ghost Riders

Each task builds on the ones before it and refers to the requirements it covers. Tasks marked with `*` are optional tests; skip them if time runs short, except where noted.

Target: submit before **December 4, 2026**.

## Week 1: Foundation, accounts and profiles

- [x] 1. Set up the project and Kiro steering
  - Create the folder structure from the design (`backend/`, `frontend/`, `deploy/`)
  - Add `.kiro/steering/product.md`, `tech.md` and `structure.md`
  - Add `README.md`, `.gitignore` (without ignoring `.kiro/`) and `.env.example`
  - _Requirements: 10.3, 10.4_

- [x] 2. Set up the Django backend
  - [x] 2.1 Create the Django project with split settings (base, dev, prod) read from environment variables
    - Add Django REST Framework, django-axes, psycopg, Gunicorn; pin versions
    - Configure the PostgreSQL connection, `Europe/Amsterdam` time zone and the `btree_gist` extension migration
    - Configure secure cookies, CSRF, HSTS and the configurable admin path for production
    - _Requirements: 8.1, 10.1_
  - [x] 2.2 Add the logging filter that removes `password`, `token` and `contact_link` values
    - _Requirements: 8.6_
  - [x] 2.3 Add the shared API error format and exception handler
    - _Requirements: design "Error handling"_
  - [x] 2.4 Add a local `docker-compose.dev.yml` with PostgreSQL for development

- [x] 3. Build accounts
  - [x] 3.1 Create the custom `User` model with email login, `display_name`, `adult_confirmed_at`, `terms_accepted_at`, `terms_version`, `is_demo` and `deleted_at`
    - _Requirements: 1.1, 1.2, 1.3_
  - [x] 3.2 Build the `auth/csrf`, `auth/signup`, `auth/login` and `auth/logout` endpoints
    - Reject sign-up without the 18+ confirmation or terms acceptance
    - Configure django-axes: 5 failures in 15 minutes locks the account for 15 minutes
    - _Requirements: 1.1–1.5_
  - [x] 3.3 Build password reset with single-use links that expire after 1 hour (console email in development)
    - _Requirements: 1.6_
  - [ ]* 3.4 Write API tests for sign-up validation, lockout and reset expiry
    - _Requirements: 1.2, 1.5, 1.6_

- [x] 4. Build venues, profiles and trick goals
  - [x] 4.1 Create the `Venue` model with a data migration for SnowWorld Zoetermeer and SnowWorld Landgraaf, plus `GET venues`
  - [x] 4.2 Create `RiderProfile` with level, styles, age range, bio, contact link (https only), `hidden_pending_review`, `safety_tips_seen_at` and `is_complete`; build `GET/PATCH profile`
    - Make sure `contact_link` is never returned by profile endpoints for other riders
    - _Requirements: 2.1–2.5_
  - [x] 4.3 Create `Trick` with a data migration for the catalogue grouped by style; build `GET tricks`
    - _Requirements: 3.1_
  - [x] 4.4 Create `TrickGoal` with the "catalogue or free text" constraint and the 10 "working on" limit; build the trick-goal endpoints with `landed_at` set when status becomes landed
    - _Requirements: 3.2–3.5_
  - [x] 4.5 Register venues, tricks and profiles in the Django admin
    - _Requirements: 7.4_
  - [ ]* 4.6 Write tests for the trick-goal limit and the https-only contact link
    - _Requirements: 2.4, 3.5_

- [x] 5. Set up the Vue frontend
  - [x] 5.1 Create the Vue 3 + Vite + TypeScript app with Vue Router and Pinia; set up the Vite dev proxy to Django
  - [x] 5.2 Build the typed API client with the CSRF header, the shared error format and redirect to login on 401
  - [x] 5.3 Add the design tokens (day colours, type scale, spacing) and the base layout with footer and disclaimer, checking contrast against WCAG AA
    - _Requirements: 9.3, 9.4, 9.6_
  - [x] 5.4 Build the sign-up, log-in and reset-password pages, including the 18+ and terms checkboxes and the privacy notice page
    - _Requirements: 1.1–1.3, 1.6, 8.4_
  - [x] 5.5 Build the step-by-step onboarding (venue → level → styles → age range → trick goals → contact link) and the profile page
    - _Requirements: 2.1–2.4, 3.2–3.4_

- [x] 6. Checkpoint: a new rider can sign up, finish onboarding and edit their profile locally

## Week 2: Check-ins, matching, ride requests and the day theme

- [x] 7. Build check-ins
  - [x] 7.1 Create the `CheckIn` model with the 30-minute check constraint and the exclusion constraint against overlapping active check-ins
    - _Requirements: 4.1, 4.3, 4.4_
  - [x] 7.2 Build the check-in endpoints: create from venue + date + local times, edit, cancel; allow only today to 14 days ahead; require a complete profile; return 409 on overlap
    - _Requirements: 2.3, 4.1–4.6_
  - [x] 7.3 Build the public `venues/{slug}/timeline?date=` endpoint with counts per 1-hour block and no identities
    - _Requirements: 4.7_
  - [x]* 7.4 Write tests for the date window, the 30-minute rule, the overlap 409 and that the timeline leaks no identities
    - _Requirements: 4.2–4.4, 4.7_

- [x] 8. Build matching
  - [x] 8.1 Write the pure `overlap()` and `score_match()` functions with `MATCH_WEIGHTS` in settings, returning a score and plain-language reasons
    - _Requirements: 5.3, 5.4_
  - [x]* 8.2 Write Hypothesis property tests: score always 0–100, symmetric and deterministic
    - _Requirements: 5.3_
  - [x] 8.3 Write the candidate query (same venue, 30+ minutes overlap, not ended, no blocks either way, not hidden or deleted) and the `checkins/{id}/matches` endpoint sorted by score then overlap
    - _Requirements: 5.1, 5.2, 5.5_
  - [x] 8.4 Create the `Notification` model and endpoints; create grouped `new_match` notifications when a check-in is created
    - _Requirements: 5.6_

- [x] 9. Build ride requests and crews
  - [x] 9.1 Create `RideRequest` and the service with the state machine: send (must be a valid match, 20 per day limit), accept, decline (shown as "not this time"), withdraw
    - _Requirements: 6.1–6.3_
  - [x] 9.2 Build `CrewMemberSerializer` (the only serializer with `contact_link`) and `checkins/{id}/crew`
    - _Requirements: 6.4_
  - [x] 9.3 Cancel pending and accepted requests in one transaction when a check-in is cancelled, and notify the other riders
    - _Requirements: 6.5_
  - [x] 9.4 Create `SessionFeedback`, the feedback endpoint and the `notify_ended_sessions` management command
    - _Requirements: 6.6_
  - [x] 9.5 Write API tests that `contact_link` never appears in matches, profiles, notifications or non-accepted requests (do not skip: this protects riders' privacy)
    - _Requirements: 2.5, 6.4_

- [x] 10. Build safety features
  - [x] 10.1 Create `Block` and its endpoints; blocking cancels pending requests between the two riders
    - _Requirements: 7.1_
  - [x] 10.2 Create `Report`, the report endpoint and the auto-hide rule (3 distinct reporters with open reports)
    - _Requirements: 7.2, 7.3_
  - [x] 10.3 Add admin views for reports with "resolve" and "suspend rider" actions, and for clearing `hidden_pending_review`
    - _Requirements: 7.4_
  - [x]* 10.4 Write tests for the auto-hide rule and block effects on matching
    - _Requirements: 7.1, 7.3_

- [x] 11. Build the day-session interface
  - [x] 11.1 Build the `GhostAvatar` component: faded floating ghost without a crew, solid on a snowboard with a crew, static when reduced motion is on
    - _Requirements: 9.1, 9.5_
  - [x] 11.2 Build the `DayTimeline` component (10:00–23:00, lift lights, ghosts at check-in times) in public and logged-in versions
    - _Requirements: 4.7, 9.2_
  - [x] 11.3 Build the landing page with today's timeline for each venue and the pitch
    - _Requirements: 4.7, 9.2_
  - [x] 11.4 Build the day view (home) and the check-in create/edit page
    - _Requirements: 4.1–4.5_
  - [x] 11.5 Build the check-in detail page with match cards, reasons and the "Ride together?" button, plus the safety tips modal before the first request
    - _Requirements: 5.4, 5.5, 6.1, 7.5_
  - [x] 11.6 Build the requests page, the crew page with contact links and the post-session "landed it?" step
    - _Requirements: 6.1–6.6, 3.4_
  - [x] 11.7 Add notification polling every 60 seconds with an unread badge
    - _Requirements: 5.6_
  - [x] 11.8 Add block and report actions on match and crew cards
    - _Requirements: 7.1, 7.2_

- [x] 12. Checkpoint: two riders can check in, see each other as matches, send and accept a request, and see each other's contact links

## Week 3: Privacy, deployment, real riders and submission

- [x] 13. Build privacy features
  - [x] 13.1 Build `GET me/export` returning the rider's data as a JSON file
    - _Requirements: 8.2_
  - [x] 13.2 Build `DELETE me` (password required) that deletes related data and anonymises the user, and the `purge_deleted_accounts` command
    - _Requirements: 8.3_
  - [x] 13.3 Build the settings page with blocked riders, export, delete account and the privacy notice
    - _Requirements: 7.1, 8.2–8.4_
  - [x]* 13.4 Write tests for deletion and the 30-day purge, including the open-report exception
    - _Requirements: 8.3_

- [x] 14. Add demo data
  - Build `seed_demo` (about 15 riders marked `is_demo`, check-ins for the next 7 days) and `clear_demo`
  - Show a "Demo" badge on demo riders
  - _Requirements: 10.2_

- [ ] 15. Deploy to Hetzner
  - [x] 15.1 Write the production Dockerfiles, `deploy/docker-compose.yml` and the `Caddyfile` with security headers and a CSP that blocks third-party scripts
    - _Requirements: 8.5, 10.1_
  - [x] 15.2 Add systemd timers for `notify_ended_sessions`, `purge_deleted_accounts` and the nightly `pg_dump` to a Storage Box
    - _Requirements: 6.6, 8.3_
  - [x] 15.3 Write `.gitlab-ci.yml` with lint, tests, `pip-audit`, `npm audit`, image build on the Hetzner runner and an SSH deploy to the staging server on every push to `main` (merged through a merge request)
  - [x] 15.4 Set up the shared staging server (65.21.53.225): DNS for `snowboardrebel.com`, the nginx site and certificate, `/opt/ghost-riders/.env`
    - _Requirements: 8.1, 10.1_
  - [x] 15.5 Run the manual smoke checklist against the live URL (`deploy/smoke_test.py`)

- [ ] 16. Test with real riders
  - Invite riders at SnowWorld and through Luxerebels Instagram
  - Record sign-ups, check-ins, accepted requests and sessions that happened, for the Best Startup Project pitch

- [x] 18. Build trick of the month, phase A (for the hackathon demo)
  - [x] 18.1 Create the `challenges` app with `Challenge`, `ChallengeTrick`, `ChallengeEntry` and `Landing`, including the "can't confirm your own landing" constraint, and register them in the Django admin
    - _Requirements: 11.1, 11.2, 11.6_
  - [x] 18.2 Build `GET challenges/current` and `POST challenges/current/join`, reusing `add_trick_goal` for the 10-goal limit
    - _Requirements: 11.2, 11.3, 11.4, 11.10_
  - [x] 18.3 Build landing claims and crew confirmation, linked to accepted ride requests whose session has ended; mark the goal as landed and award the monthly badge
    - _Requirements: 11.5, 11.6, 11.7, 11.9_
  - [x] 18.4 Build the public landings list and counts, with no contact links, emails or ages
    - _Requirements: 11.8_
  - [x] 18.5 Build the `ChallengeBanner`, the "Did you land it?" option in the post-session step, the confirm button on the crew page and the profile badge
    - _Requirements: 11.2, 11.5, 11.6, 11.9, 11.10_
  - [x] 18.6 Add a December 2026 challenge to `seed_demo`, with demo landings, for the demo video
    - _Requirements: 10.2, 11.1_
  - [x] 18.7 Write verification checks: one challenge per month, the join limit, self-confirmation blocked, only crew members can confirm, no private data in public responses (do not skip)
    - _Requirements: 11.3, 11.6, 11.8_

- [ ] 17. Prepare the submission
  - [ ] 17.1 Finish the README: setup, stack, architecture and a "How Kiro was used" section (specs, steering, hooks)
    - _Requirements: 10.4_
  - [ ] 17.2 Record the demo video (under 3 minutes): problem, live demo of the day view and crew flow, real rider numbers, Kiro usage
  - [ ] 17.3 Check the 2026 Devpost rules, make the GitLab project public with `.kiro/` included, and submit to Costume Contest and Best Startup Project before December 4
    - _Requirements: 10.3_

- [ ] 19. Build trick of the month, phase B (after the hackathon)
  - [ ] 19.1 Add the shortlist and voting (one vote per level group per rider) with the admin tie-break
    - _Requirements: 11.11, 11.12_
  - [ ] 19.2 Add the draw with a recorded seed and a page with the published conditions
    - _Requirements: 11.13_
  - [ ] 19.3 Add the sponsor fields and a static sponsor block with no third-party scripts
    - _Requirements: 11.14, 8.5_

- [ ] 20. Build progression and badges (after the hackathon, needs task 18)
  - [ ] 20.1 Add `Ladder` and `LadderStep` with an admin screen and seed ladders for rails, kickers and butters; compute ladder progress from confirmed landings
    - _Requirements: 12.1, 12.2, 12.3, 12.4_
  - [ ] 20.2 Add `Badge` and `RiderBadge`, the `award_badges` function called after confirmed landings and session feedback, and in-app badge notifications
    - _Requirements: 12.5, 12.6, 12.7, 12.8_
  - [ ] 20.3 Add the weekly streak that pauses after one missed week and resets after two
    - _Requirements: 12.9, 12.10_
  - [ ] 20.4 Add nominations, admin winner picks and the public crew of the week page
    - _Requirements: 12.11, 12.12, 12.14_
  - [ ] 20.5 Add the `show_progress_publicly` opt-in and the Progress section on the profile
    - _Requirements: 12.2, 12.13_
  - [ ] 20.6 Write verification checks: no self-nomination, badges awarded once, streak pause and reset, no private data in public lists, the timeline still shows counts only (do not skip)
    - _Requirements: 12.7, 12.10, 12.11, 12.14, 12.15_
