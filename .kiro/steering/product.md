---
inclusion: always
---

# Product: Ghost Riders

Ghost Riders helps snowboarders who ride alone, in indoor snow halls or on the mountain, find people to ride with. Riders share their level, style, trick goals and age range, check in for when they plan to ride, and get matched with riders at the same venue at the same time. Contact details are only shared after both riders agree.

**Pitch:** AI can teach you a trick. It can't ride the lift with you.

## Context

- Kiroween 2026 entry: Costume Contest category, plus the Best Startup Project prize. Deadline: December 4, 2026.
- Built by a solo founder. Made by Luxerebels, hosted at `snowboardrebel.com`.
- Venues: the SnowWorld locations (Netherlands, Belgium, France, Germany) plus the first mountains, Kitzsteinhorn Kaprun and LAAX. The app is not affiliated with or endorsed by any venue, and must say so.

## Users

- Riders aged 18+ who ride alone and want riding partners with similar goals.
- One admin (the founder) who moderates through the Django admin.

## Product rules

- 18+ only. Store an age range, never a date of birth.
- A rider's contact link is only visible to riders in an accepted ride request.
- No in-app chat, photo or video uploads, payments or native apps in the MVP.
- Keep data to the minimum needed for matching. No tracking or advertising.
- The spec in `.kiro/specs/ghost-riders/` is the source of truth for scope. Don't add features outside it without asking.

## Tone

- Short, friendly, plain English. Snowboard slang is fine in moderation ("session", "park", "landed it").
- The interface uses a light "day session" theme with a ghost motif: riders without a crew are faded ghosts, riders in a crew are solid.
