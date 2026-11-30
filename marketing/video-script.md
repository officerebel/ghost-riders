# Demo video script (under 3 minutes)

Target: 2:45. Record on a phone-sized browser window (about 400 px wide) for the app parts,
full width for the Kiro parts. Speak slowly; cut pauses afterwards.

## Before recording

- [ ] An active challenge for the current month in the admin (three tricks).
- [ ] Demo data on the server: `seed_demo` (15 demo riders, check-ins, demo landings).
- [ ] Two real accounts for the crew flow (for example your own and a second one), with an
      accepted ride request in a session that has ended. Kiro can set this up.
- [ ] The rider numbers from `python manage.py pitch_stats`.
- [ ] Kiro open on the repo, with `requirements.md`, `tech.md` and `.kiro/hooks/` at hand.
- [ ] Notifications off, a clean browser profile, no bookmarks bar.

## Shots

| Time | Screen | What you say |
|---|---|---|
| 0:00–0:15 | Phone video or photo at SnowWorld, then the landing page | "Indoor snow halls are full of people who ride alone. I'm one of them. AI can teach you a trick. It can't ride the lift with you." |
| 0:15–0:30 | Landing page: the day timeline with ghosts, the trick of the month banner | "Ghost Riders shows who else rides when you do, at your level, working on the same tricks. The faded ghosts are riders without a crew." |
| 0:30–0:50 | Sign-up, profile: level, styles, trick goals | "You sign up, 18 and over only. Level, styles, the tricks you're working on. No date of birth, no photos, no location." |
| 0:50–1:10 | Check in, then the matches with their reasons | "Check in for tonight. These riders overlap with you, ranked with plain reasons: same level, also working on a boardslide." |
| 1:10–1:30 | Send "Ride together?", accept on the second account, crew page | "Both say yes, and only then do you see each other's contact link. Watch the ghosts: they turn solid and get a snowboard." |
| 1:30–1:55 | Crew page after the session: "I landed it", the ♥ on the other account, the badge | "Trick of the month. I landed the boardslide, my crew confirms it with a heart, and I get the badge. Other riders see it on my card." |
| 1:55–2:30 | Kiro: requirements.md, tech.md, the hooks, a blocked commit | "I built it spec first with Kiro. The requirements and design came first. The privacy rules live in steering, and these hooks enforce them: this commit is blocked because the contact link leaks into a notification." |
| 2:30–2:45 | GitLab pipeline, then the `pitch_stats` numbers | "Every push is tested and deployed. In [N] days, [N] riders signed up and [N] crews rode together. Stop riding alone. snowboardrebel.com." |

## The blocked commit (1:55–2:30)

Ask Kiro to add the contact link to a notification payload, then to commit. The
contact-link hook stops the commit and names the file and line. Afterwards, ask Kiro to
undo the change.

## After recording

- Captions on (many judges watch without sound).
- Upload to YouTube or Vimeo as public or unlisted, and test the link logged out.
- End card: "Ghost Riders · snowboardrebel.com · Not affiliated with SnowWorld or any other venue."
