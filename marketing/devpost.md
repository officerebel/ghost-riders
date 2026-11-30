# Devpost submission: Ghost Riders

Draft for the Kiroween 2026 form. Categories: **Costume Contest** and **Best Startup Project**.
Fill in the `[brackets]` before submitting. Get the rider numbers with
`python manage.py pitch_stats` on the server.

---

## Tagline

AI can teach you a trick. It can't ride the lift with you.

## Inspiration

Most indoor snow halls are full of people who ride alone. You queue for the lift by
yourself, you try the same box twenty times by yourself, and you go home without anyone
having seen you land it. Riding with someone at your level makes you braver, safer and
more likely to come back, but there is no way to find those people. Group chats are for
friends you already have, and venue apps sell tickets.

I ride at SnowWorld myself and I'm usually the faded ghost in the corner of the park.
Ghost Riders is the app I wanted.

## What it does

- **Profile:** level, styles (park, rails, kickers, carving, butters), the tricks you're
  working on and an age range. 18+ only, and no date of birth, photos or location.
- **Check in** for when you plan to ride, at one of the nine SnowWorld halls or the first
  mountains (Kitzsteinhorn Kaprun, LAAX).
- **Matches:** riders at the same venue with at least 30 minutes of shared time, ranked by
  a score with plain reasons: "Same level", "Also working on a boardslide".
- **Ride together?** Only when both riders say yes do they see each other's contact link
  (WhatsApp or Instagram). Until then, nobody does.
- **Trick of the month:** one trick per level. Land it in a crew session and your crew
  confirms it with a ♥. Confirmed landings earn a badge that other riders see on your card.
- **Safety:** block, report, and an auto-hide rule. Public timelines show counts only.

**The costume:** a light "day session" theme with a ghost motif. Riders without a crew are
faded, floating ghosts. The moment a ride request is accepted, both ghosts turn solid and
get a snowboard. The day view is a slope with lift lights where the ghosts show up at the
times people ride. Every animation respects "reduce motion".

## How we built it

Spec first, with Kiro.

- **Specs:** requirements, design and tasks were written in Kiro before any code. Every
  task names the requirements it covers. New ideas, like trick of the month, became a
  requirement and tasks before they became code.
- **Steering:** three steering files (product, tech, structure) hold the rules every
  session follows, including the privacy rule that a contact link is only ever serialized
  for the rider and their accepted crew.
- **Hooks:** two hooks turn those rules into checks. One blocks any commit where
  `contact_link` shows up outside the two serializers that may return it. The other blocks
  force-pushes, and pushes to `main` that change the CI file without a merge request.
- **Task runs:** Kiro ran the tasks from the task list: 88 runs over 20 tasks in 15 sessions.
- **Two agents in parallel:** in week 2 one Kiro agent built the backend and another the
  frontend, on separate branches, with an API contract between them.
- **Kiro as release engineer:** in week 3 Kiro took the app from localhost to a live URL,
  wrote the GitLab pipeline, fitted the app behind an existing nginx on a shared Hetzner
  server, and fixed every failing pipeline from the job logs.

**Stack:** Vue 3 + TypeScript, Django 5 + Django REST Framework, PostgreSQL 16, Docker
Compose with Caddy behind nginx on Hetzner (EU), GitLab CI with a self-hosted runner.
No UI library, no third-party scripts, no tracking.

## Challenges we ran into

- **Privacy by construction.** The contact link is the most sensitive field, so it is only
  built in two serializers, a hook blocks it anywhere else, and tests check every response.
- **Time zones.** Check-ins are local times at the venue. The app now spans six countries,
  so every venue carries its own time zone.
- **Trust without moderation.** A landing only counts when the other rider from that
  session confirms it. The database itself refuses a landing confirmed by its own rider.
- **Tests that depended on the clock.** A few tests built check-ins from "now plus an
  hour", which crosses midnight late in the evening. Kiro found them from the CI logs and
  pinned them to fixed times.

## Accomplishments that we're proud of

- A live app at [snowboardrebel.com](https://snowboardrebel.com), deployed on every push.
- [61] backend tests and [95] frontend tests, including property tests for the match score.
- The ghost that turns solid when you find your crew.
- Real riders: [N] sign-ups, [N] check-ins, [N] crews formed, [N] sessions that happened,
  [N] confirmed trick-of-the-month landings (from `pitch_stats`, demo riders excluded).

## What we learned

Writing the spec first made the agents faster, not slower: every session started from the
same rules. And rules that matter belong in a hook, not only in a document.

## What's next for Ghost Riders

- A separate production server and deploys without downtime.
- Trick of the month phase B: voting on next month's trick, a fair draw with a published
  seed, and sponsor prizes from snowboard brands.
- Progression ladders and badges per style.
- More mountains for the winter holidays: ride the park, meet at the café.

## Built with

kiro, vue.js, typescript, vite, pinia, django, django-rest-framework, python, postgresql,
docker, caddy, nginx, hetzner, gitlab-ci

## Links

- Live: https://snowboardrebel.com
- Code: https://gitlab.com/officerebels/ghost-riders (make it public, with `.kiro/`)
- Video: [YouTube or Vimeo link]

Ghost Riders is made by Luxerebels and is not affiliated with or endorsed by SnowWorld or
any other venue.
