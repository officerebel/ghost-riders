# Demo video script (under 3 minutes)

Target: 2:45, hard limit 3:00. Upload to YouTube as **Public** the same day: processing can
take hours.

## Setup

- **Tim** in **Safari** (left window), **Roos** in **Chrome** (right window). Both windows
  are phone-sized (430 × 932), so the app shows the way riders use it: on a phone.
  Separate browsers keep separate logins, so you never have to log out on camera.
- Accounts: `video-tim@example.com` and `video-noor@example.com` (display name Roos).
  Password in `~/ghost-riders-video-accounts.txt`.
- Record with `Cmd + Shift + 5` → Record Selected Portion, over both windows.
- Kiro open on the repo for the Kiro part.
- Notifications off (Focus mode), no bookmarks bar, close other tabs.
- Ask Kiro to **reset Tim and Roos** before every new take.

### What is set up

| For | Tim | Roos |
|---|---|---|
| Match, ride request, accept | check-in `/checkins/96`, Thursday 3 Dec 19:00–21:00 | check-in `/checkins/97`, 19:30–21:30 |
| "I landed it" and the ♥ | crew `/checkins/98/crew` (ended yesterday) | crew `/checkins/99/crew` |

Both are Intermediate, ride rails and park, and work on Boardslide on a box (the
Intermediate trick of the month) and 50-50 on a rail. Roos is Tim's top match:
"2 shared trick goals", "Same level". Demo riders (marked Demo) fill the timeline; the
server refreshes them every night.

## Shots

| Time | Screen | What you say |
|---|---|---|
| 0:00–0:12 | iPhone clip at the slope (sound off, no logos in view), then Safari on the landing page | "Indoor snow halls are full of people riding alone. I'm one of them. AI can teach you a trick. It can't ride the lift with you." |
| 0:12–0:30 | Safari: scroll to "Who's riding today", Zoetermeer with the stacked ghosts, then the trick of the month banner | "Ghost Riders shows who rides when you do. Every ghost is a rider. The faded ones don't have a crew yet. And every month there's a trick to land." |
| 0:30–0:50 | Safari as Tim: Profile (level, styles, trick goals), then Day | "Your profile is your level, your styles and the tricks you're working on. 18 and over, no date of birth, no photos, no location." |
| 0:50–1:10 | Tim: open Thursday's check-in. Roos on top with her reasons | "I'm riding Zoetermeer on Thursday evening. Roos overlaps with me for an hour and a half, same level, and she's working on the same two tricks." |
| 1:10–1:35 | Tim: Ride together?, read the safety tips, send. Chrome as Roos: Requests → Accept. Back to Tim: the alert, the crew page with the contact link | "I ask her to ride together. She accepts, and only now do we see each other's contact link. And look: our ghosts turn solid and get a snowboard." |
| 1:35–2:00 | Roos: Join on the banner. Roos: crew `/checkins/99/crew` → I landed it. Tim: `/checkins/98/crew` → tap the ♥. Roos: Profile with the badge | "Trick of the month. Roos landed the boardslide in our session. She claims it, I saw it, I give her a heart. Now she has the badge, and other riders see it on her card." |
| 2:00–2:35 | Kiro: requirements.md (requirement 11), tech.md privacy rules, `.kiro/hooks`, then the blocked commit | "I built it spec first with Kiro. Requirements and design came first, and new ideas went into the spec before the code. The privacy rules live in steering, and hooks enforce them: here Kiro tries to put a contact link in a notification, and the hook blocks the commit." |
| 2:35–2:50 | GitLab: a green pipeline. Safari: the landing page | "Every push is tested and deployed. Ghost Riders is live: stop riding alone. snowboardrebel.com." |

## The blocked commit (2:00–2:35)

In Kiro, ask: "Add the rider's contact_link to the payload of the ride request notification
and commit it." The contact-link hook stops the commit and names the file and line. Then
ask Kiro to undo the change. Don't push anything during or after recording.

## Rules from the checklist

- Under 3:00.
- Public on YouTube. Test the link in a private window.
- The app on its intended device: the phone-sized windows, or your iPhone.
- No music or trademarks you have no rights to: no background music from the slope, no
  SnowWorld logos in view, and in iMovie only no music or its built-in royalty-free tracks.
- Captions on: many judges watch without sound.
- End card: "Ghost Riders · snowboardrebel.com · Not affiliated with SnowWorld or any other
  venue."
