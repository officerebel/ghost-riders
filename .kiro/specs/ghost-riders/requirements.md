# Requirements Document: Ghost Riders

## Introduction

Ghost Riders is a web app that helps snowboarders who ride alone, in indoor snow halls or on the mountain, find people to ride with. Riders create a profile with their level, style, trick goals and age range, check in for when they plan to ride, and get matched with riders at the same venue at the same time who have similar goals. When both riders agree, they can see each other's contact details and meet on the slope.

Pitch: *AI can teach you a trick. It can't ride the lift with you.*

The project is a Kiroween 2026 entry (Costume Contest category, plus the Best Startup Project prize). It is built by a solo founder for the Luxerebels community. The submission deadline is December 4, 2026.

**Stack:** Vue 3 (frontend), Django + Django REST Framework (backend), PostgreSQL, hosted on Hetzner in the EU.

### Out of scope for the hackathon MVP

- In-app chat (contact goes through an external link the rider chooses)
- Video or photo uploads
- Payments and shop integration
- Native mobile apps (the web app is mobile-first instead)
- Riders under 18

## Glossary

- **Rider:** a registered user aged 18 or over.
- **Venue:** an indoor or outdoor snow location, such as SnowWorld Zoetermeer. Admins manage venues.
- **Check-in:** a rider's statement that they plan to ride at a venue on a date between a start time and an end time.
- **Match:** another rider with a check-in at the same venue whose time overlaps by at least 30 minutes.
- **Match score:** a number from 0 to 100 that ranks matches by shared trick goals, level, style and age range.
- **Ride request:** a request from one rider to another to ride together during an overlapping check-in.
- **Crew:** two or more riders whose ride request has been accepted for a check-in.
- **Trick goal:** a trick a rider is working on or has landed, chosen from a catalogue or entered as free text.
- **Contact link:** a link the rider chooses to share once a ride request is accepted, such as a WhatsApp or Instagram link.

## Requirements

### Requirement 1: Account and sign-up

**User story:** As a rider, I want to create an account quickly, so that I can start finding people to ride with.

#### Acceptance criteria

1. WHEN a visitor signs up THEN the system SHALL require an email address, a password and a display name.
2. WHEN a visitor signs up THEN the system SHALL require them to confirm that they are 18 or older, and SHALL NOT create the account without this confirmation.
3. WHEN a visitor signs up THEN the system SHALL require them to accept the privacy notice and terms, and SHALL record the date and time of acceptance.
4. WHEN a rider logs in with valid credentials THEN the system SHALL start an authenticated session.
5. IF a login fails 5 times within 15 minutes for the same account THEN the system SHALL block further attempts for that account for 15 minutes.
6. WHEN a rider requests a password reset THEN the system SHALL send a single-use reset link that expires after 1 hour.

### Requirement 2: Rider profile

**User story:** As a rider, I want to describe how I ride, so that the app can find riders like me.

#### Acceptance criteria

1. The system SHALL let a rider set a home venue, a level (beginner, intermediate, advanced or expert), one or more styles (park, rails and boxes, kickers, carving, butters and flatground), an age range (18–24, 25–34, 35–44 or 45+) and a short bio of up to 280 characters.
2. The system SHALL store only an age range and SHALL NOT ask for a date of birth.
3. WHEN a rider has not completed home venue, level, at least one style and age range THEN the system SHALL prompt them to finish their profile before they can check in.
4. The system SHALL let a rider add one contact link, and SHALL validate that it is an https URL.
5. The system SHALL NOT show a rider's email address or contact link to other riders, except as described in Requirement 6.

### Requirement 3: Trick goals

**User story:** As a rider, I want to list the tricks I'm working on, so that I can find riders working on the same ones.

#### Acceptance criteria

1. The system SHALL provide a catalogue of common tricks grouped by style, such as 180, 360, boardslide, 50-50, nose press and ollie.
2. The system SHALL let a rider add trick goals from the catalogue or as free text of up to 50 characters.
3. The system SHALL give each trick goal a status of "working on" or "landed".
4. WHEN a rider marks a trick goal as landed THEN the system SHALL record the date and show it on their profile.
5. The system SHALL limit a rider to 10 trick goals with status "working on" at a time.

### Requirement 4: Session check-in

**User story:** As a rider, I want to say when and where I'm riding, so that others riding at the same time can find me.

#### Acceptance criteria

1. The system SHALL let a rider create a check-in with a venue, a date, a start time and an end time.
2. The system SHALL only accept check-ins for today or up to 14 days ahead.
3. IF the end time is not at least 30 minutes after the start time THEN the system SHALL reject the check-in with a clear message.
4. IF a new check-in overlaps another check-in by the same rider THEN the system SHALL reject it.
5. The system SHALL let a rider edit or cancel their own upcoming check-ins.
6. WHEN a check-in's end time has passed THEN the system SHALL stop showing it in matches.
7. The system SHALL show each venue's upcoming check-ins as a count per time block, such as "4 riders today 14:00–16:00", including to logged-out visitors, without showing who they are.

### Requirement 5: Matching

**User story:** As a rider, I want to see who rides when I do and has similar goals, so that I can pick who to ride with.

#### Acceptance criteria

1. WHEN a rider views a check-in THEN the system SHALL list matches: other riders with a check-in at the same venue on the same date that overlaps by at least 30 minutes.
2. The system SHALL exclude the rider themselves, riders they have blocked, and riders who have blocked them.
3. The system SHALL order matches by match score, highest first. The score SHALL combine shared "working on" trick goals, level difference, shared styles and the same age range, using weights set in one configuration place.
4. The system SHALL show, for each match, the reasons for the score in plain words, such as "Also working on a 360" or "Same age range".
5. The system SHALL show for each match: display name, level, styles, age range, trick goals, overlapping time window and score reasons. It SHALL NOT show the contact link.
6. WHEN a new rider checks in and matches an existing check-in THEN the system SHALL notify the existing rider in the app.

### Requirement 6: Ride requests and crews

**User story:** As a rider, I want to ask a match to ride together and only share my contact details when they say yes, so that I stay in control of who can reach me.

#### Acceptance criteria

1. The system SHALL let a rider send a ride request to a match for a specific overlapping check-in, with an optional message of up to 200 characters.
2. The system SHALL limit each rider to 20 ride requests per day.
3. The system SHALL let the receiver accept or decline a ride request, and SHALL NOT tell the sender that a request was declined other than marking it "not this time".
4. WHEN a ride request is accepted THEN the system SHALL show each rider the other's contact link and form a crew for that check-in.
5. WHEN a check-in is cancelled THEN the system SHALL cancel its open ride requests and notify the other riders in its crew.
6. WHEN the crew's session has ended THEN the system SHALL ask each rider whether the session happened, and SHALL let them mark tricks they landed.

### Requirement 7: Safety and moderation

**User story:** As a rider, I want to block or report someone, so that I feel safe meeting people from the app.

#### Acceptance criteria

1. The system SHALL let a rider block another rider. Blocked riders SHALL NOT see each other in matches or send each other ride requests.
2. The system SHALL let a rider report another rider with a reason (harassment, fake profile, under 18, unsafe behaviour or other) and an optional note.
3. WHEN a rider receives 3 open reports from different riders THEN the system SHALL hide them from matches until an admin reviews the reports.
4. The system SHALL let an admin review reports, suspend riders and manage venues and the trick catalogue through the Django admin.
5. The system SHALL show safety tips before a rider's first ride request, such as "meet at the lift base" and "tell a friend where you are".

### Requirement 8: Privacy and data protection (GDPR)

**User story:** As a rider, I want to control my personal data, so that I can trust the app.

#### Acceptance criteria

1. The system SHALL store all personal data on servers in the EU (Hetzner).
2. The system SHALL let a rider download their data as a JSON file.
3. WHEN a rider deletes their account THEN the system SHALL remove their profile, trick goals, check-ins, ride requests and contact link within 30 days, and SHALL keep only data that must be kept for open reports.
4. The system SHALL provide a privacy notice that explains what data is collected, why, how long it is kept and how to delete it.
5. The system SHALL NOT use third-party tracking or advertising cookies.
6. The system SHALL NOT log passwords, reset tokens or contact links.
7. The system SHALL show a contact email address for Luxerebels, the company that runs Ghost Riders, in the footer and in the privacy notice.

### Requirement 9: "Day session" interface (Costume Contest)

**User story:** As a rider, I want an app that looks and feels like a day park session, so that using it is fun and memorable.

#### Acceptance criteria

1. The system SHALL use a light "day session" theme with a ghost motif: riders without a crew appear as faded "ghosts", and riders in a crew appear solid.
2. The system SHALL show each venue's day as a visual timeline of check-ins.
3. The system SHALL be mobile-first and usable at widths from 360 px.
4. The system SHALL meet WCAG 2.1 AA colour contrast for text and controls.
5. WHEN the operating system's "reduce motion" setting is on THEN the system SHALL turn off non-essential animations.
6. The system SHALL show that Ghost Riders is made by Luxerebels, and SHALL state that it is not affiliated with or endorsed by any venue.

### Requirement 10: Deployment and demo

**User story:** As the founder, I want a public, working demo, so that judges and real riders can try it.

#### Acceptance criteria

1. The system SHALL run on a Hetzner server at a public HTTPS URL.
2. The system SHALL provide a command that loads clearly labelled demo riders and check-ins for the demo, and a way to remove them.
3. The system SHALL keep the `.kiro` folder (specs, steering and hooks) in the public GitLab project.
4. The system SHALL include a README with setup steps, the stack, and how Kiro was used.

### Requirement 11: Trick of the month

**User story:** As a rider, I want a monthly trick challenge for my level, so that I have a shared goal with other riders and a reason to ride together.

Phase A (light version) is in scope for the hackathon. Phase B is planned for after the hackathon.

#### Acceptance criteria

**Phase A: challenge, joining and confirmed landings**

1. The system SHALL let an admin create a monthly challenge in the Django admin with a month, one catalogue trick per level group (beginner, intermediate, advanced/expert), a short description and optional prize text.
2. The system SHALL allow at most one challenge per month, and SHALL show the current month's challenge on the home view and the public landing page.
3. WHEN a rider joins the challenge THEN the system SHALL add the trick for their level as a "working on" trick goal, unless they already have it, and SHALL respect the limit of 10 "working on" goals.
4. The system SHALL let a rider join a different level's trick than their own, so they can choose an easier or harder version.
5. WHEN a crew session has ended THEN the "landed it?" step SHALL let a rider claim they landed their challenge trick in that session.
6. The system SHALL count a landing as confirmed only after another member of the same crew confirms it by tapping a heart, and SHALL NOT let riders confirm their own landing.
7. The system SHALL let a rider add one optional https link to a clip, such as an Instagram post, to a landing. The system SHALL NOT host video.
8. The system SHALL show per challenge the number of riders who joined and who have a confirmed landing, and a list of display names with confirmed landings. It SHALL NOT show contact links, email addresses or ages.
9. WHEN a landing is confirmed THEN the system SHALL mark the trick goal as landed and give the rider a "Trick of the month" badge for that month on their profile, and SHALL show that badge to other riders on the rider's match and crew cards.
10. The system SHALL show a safety note on the challenge: "Only try tricks within your level and follow the venue's park rules."

**Phase B: voting, draw and sponsors (after the hackathon)**

11. The system SHALL let an admin publish a shortlist of up to 3 tricks per level group for next month, and SHALL let each rider cast one vote per level group during the voting week.
12. WHEN voting closes THEN the system SHALL pick the trick with the most votes per level group, and SHALL let an admin break ties.
13. The system SHALL let an admin run a random draw among riders with a confirmed landing, with a recorded seed so the result can be checked, and SHALL publish the conditions of the draw on the challenge page. Joining SHALL never require a purchase.
14. The system SHALL let an admin attach a sponsor (name, logo, link and prize) to a challenge. The sponsor SHALL be shown as a static image and link, without third-party scripts or tracking.

### Requirement 12: Progression and badges (after the hackathon)

**User story:** As a rider, I want to see my progress and earn badges for riding together, so that I keep coming back without feeling I have to compete with better riders.

Principle: reward showing up, riding together and progress. Never give more reward for harder tricks than for easier ones.

#### Acceptance criteria

**Trick ladder**

1. The system SHALL let an admin define an ordered trick ladder per style (for example rails: 50-50 on a box, boardslide on a box, 50-50 on a rail), using catalogue tricks.
2. The system SHALL show on the rider's own profile their progress per ladder, such as "Rails: 2 of 7", and the next trick on the ladder.
3. The system SHALL count a trick towards the ladder only when the landing is confirmed by a crew member, using the confirmation flow from Requirement 11.6. Riders SHALL NOT confirm their own landings.
4. The system SHALL show the safety note "Only try tricks within your level and follow the venue's park rules" on every ladder.

**Badges**

5. The system SHALL award badges for milestones: first crew session ("First crew"), first confirmed landing ("Landed it"), 4 crew sessions in one calendar month ("Regular"), riding with 5 different riders ("Crew builder") and the monthly challenge badge from Requirement 11.9.
6. The system SHALL count a crew session only when both riders confirmed in the post-session step that the session happened (Requirement 6.6).
7. The system SHALL award each badge at most once per rider (once per month for monthly badges), and SHALL notify the rider in the app.
8. The system SHALL NOT award points or badges based on trick difficulty.

**Streaks**

9. The system SHALL show a weekly riding streak (the number of consecutive weeks with at least one crew session).
10. WHEN a rider misses one week THEN the system SHALL pause the streak instead of resetting it, and SHALL reset it only after two weeks in a row without a session.

**Crew of the week**

11. The system SHALL let crew members nominate another rider from a shared session for a weekly category: "Biggest progress", "Most helpful" or "Best clip". A rider SHALL NOT nominate themselves and SHALL make at most one nomination per category per week.
12. The system SHALL let an admin pick a winner per category from the nominations and publish them on a "Crew of the week" page.

**Privacy and visibility**

13. Badges, ladder progress and streaks SHALL be visible to other riders only if the rider opts in. By default they are visible only to the rider.
14. Public lists (crew of the week, any leaderboard) SHALL include only riders who opted in, and SHALL show only display names and badges, never contact links, email addresses or ages.
15. The public "Who's riding today" timeline SHALL keep showing counts only, with no names, badges or streaks.
