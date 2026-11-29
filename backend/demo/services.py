"""Demo riders for the hackathon demo (Requirement 10.2).

Every demo rider has ``is_demo=True`` so the UI shows a "Demo" badge, an email on the
reserved ``.invalid`` domain and no usable password, so nobody can log in as one.
"""

import random
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from accounts.models import User
from riders.models import RiderProfile, Trick, TrickGoal, TrickGoalStatus
from sessions_app.models import CheckIn, RideRequest, RideRequestStatus
from venues.models import Venue

DEMO_DOMAIN = "demo.ghostriders.invalid"
DEMO_NAMES = [
    "Sanne", "Daan", "Lotte", "Milan", "Noor", "Jesse", "Fleur", "Thijs",
    "Eva", "Sem", "Iris", "Lucas", "Mila", "Bram", "Zoë",
]  # fmt: skip
STYLES = ["park", "rails", "kickers", "carving", "butters"]
AGES = ["18-24", "25-34", "35-44", "45+"]
DAYS = 7
SLOTS = [
    (time(10), 2),
    (time(13), 2),
    (time(16), 3),
    (time(18), 3),
    (time(19, 30), 2),
    (time(20), 3),
]


def demo_users():
    return User.objects.filter(is_demo=True)


@transaction.atomic
def clear_demo() -> int:
    """Remove all demo riders and everything that belongs to them."""
    users = demo_users()
    count = users.count()
    CheckIn.objects.filter(rider__in=users).delete()
    users.delete()
    return count


@transaction.atomic
def seed_demo(count: int = 15, seed: int = 2026) -> int:
    """Create ``count`` demo riders with check-ins over the next 7 days. Replaces old ones."""
    clear_demo()
    rng = random.Random(seed)  # noqa: S311 (demo data, not security)
    venues = list(Venue.objects.filter(is_active=True).order_by("pk"))
    tricks = list(Trick.objects.filter(is_active=True))
    if not venues:
        return 0
    now = timezone.now()
    created = 0
    for index in range(count):
        name = DEMO_NAMES[index % len(DEMO_NAMES)]
        user = User.objects.create_user(
            email=f"demo-{index + 1}@{DEMO_DOMAIN}",
            password=None,
            display_name=name if index < len(DEMO_NAMES) else f"{name} {index + 1}",
            adult_confirmed_at=now,
            terms_accepted_at=now,
            terms_version="demo",
            is_demo=True,
        )
        # Most demo riders ride at the first venue so the demo shows plenty of matches.
        home = venues[0] if rng.random() < 0.75 or len(venues) == 1 else rng.choice(venues[1:])
        RiderProfile.objects.create(
            user=user,
            home_venue=home,
            level=rng.randint(1, 4),
            styles=rng.sample(STYLES, rng.randint(1, 3)),
            age_band=rng.choice(AGES),
            bio="Demo rider for the Ghost Riders demo.",
        )
        for trick in rng.sample(tricks, min(len(tricks), rng.randint(1, 3))):
            TrickGoal.objects.create(rider=user, trick=trick, status=TrickGoalStatus.WORKING_ON)

        zone = ZoneInfo(home.timezone)
        today = now.astimezone(zone).date()
        for offset in sorted(rng.sample(range(DAYS), rng.randint(2, 4))):
            start, hours = rng.choice(SLOTS)
            start_at = datetime.combine(today + timedelta(days=offset), start, tzinfo=zone)
            end_at = start_at + timedelta(hours=hours)
            if end_at <= now:
                continue
            CheckIn.objects.create(rider=user, venue=home, start_at=start_at, end_at=end_at)
        created += 1
    seed_demo_challenge(venues[0])
    return created


CHALLENGE_TRICKS = {
    "beginner": "Nose press",
    "intermediate": "Boardslide on a box",
    "advanced": "Backside 360",
}


def seed_demo_challenge(venue: Venue, crews: int = 3) -> None:
    """This month's trick of the month, plus a few demo crews with confirmed landings
    (task 18.6). An existing challenge for the month is kept as the admin made it."""
    from challenges import services as challenges
    from challenges.models import Challenge, ChallengeStatus, ChallengeTrick, Landing

    challenge, made = Challenge.objects.get_or_create(
        month=challenges.this_month(),
        defaults={
            "description": "Land it in a crew session. Your crew confirms it with a heart.",
            "status": ChallengeStatus.ACTIVE,
        },
    )
    if made:
        for group, name in CHALLENGE_TRICKS.items():
            trick = Trick.objects.filter(name=name).first()
            if trick:
                ChallengeTrick.objects.create(challenge=challenge, level_group=group, trick=trick)
    if challenge.status != ChallengeStatus.ACTIVE or not challenge.tricks.exists():
        return
    zone = ZoneInfo(venue.timezone)
    yesterday = timezone.now().astimezone(zone).date() - timedelta(days=1)
    start_at = datetime.combine(yesterday, time(18), tzinfo=zone)
    riders = list(demo_users().select_related("profile").order_by("pk")[: crews * 2])
    for lander, friend in zip(riders[::2], riders[1::2], strict=False):
        lander_in = CheckIn.objects.create(
            rider=lander, venue=venue, start_at=start_at, end_at=start_at + timedelta(hours=2)
        )
        friend_in = CheckIn.objects.create(
            rider=friend, venue=venue, start_at=start_at, end_at=start_at + timedelta(hours=2)
        )
        request = RideRequest.objects.create(
            sender=lander,
            receiver=friend,
            sender_checkin=lander_in,
            receiver_checkin=friend_in,
            status=RideRequestStatus.ACCEPTED,
            responded_at=start_at - timedelta(hours=3),
        )
        group = challenges.level_group_for(lander.profile.level)
        if not challenge.tricks.filter(level_group=group).exists():
            group = challenge.tricks.first().level_group
        entry = challenges.join(lander, challenge, group)
        landing = Landing.objects.create(entry=entry, rider=lander, ride_request=request)
        challenges.confirm_landing(friend, landing)
