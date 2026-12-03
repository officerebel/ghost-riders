"""Real-rider numbers for the Best Startup Project pitch (task 16).

Demo riders, staff accounts and deleted accounts are left out. Counts only: no names,
emails or contact links.
"""

from datetime import date, datetime, time

from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import User
from challenges.models import ChallengeEntry, Landing
from riders.models import TrickGoal, TrickGoalStatus
from sessions_app.models import CheckIn, CheckInStatus, RideRequest, SessionFeedback

# Accounts for the jury and the demo video, not real riders.
TEST_ACCOUNTS = r"^(judge|video)-[a-z0-9-]*@example\.com$"


def real_riders():
    return User.objects.filter(is_demo=False, is_staff=False, deleted_at__isnull=True).exclude(
        email__iregex=TEST_ACCOUNTS
    )


def pitch_stats(since: date | None = None) -> dict:
    start = timezone.make_aware(datetime.combine(since, time.min)) if since else None
    riders = real_riders()
    joined = riders.filter(date_joined__gte=start) if start else riders
    checkins = CheckIn.objects.filter(rider__in=riders, status=CheckInStatus.ACTIVE)
    requests = RideRequest.objects.filter(sender__in=riders, receiver__in=riders)
    landed = TrickGoal.objects.filter(rider__in=riders, status=TrickGoalStatus.LANDED)
    if start:
        checkins = checkins.filter(created_at__gte=start)
        requests = requests.filter(created_at__gte=start)
        landed = landed.filter(landed_at__gte=since)
    accepted = requests.filter(status="accepted")
    happened = (
        SessionFeedback.objects.filter(ride_request__in=accepted, happened=True)
        .values("ride_request")
        .distinct()
    )
    top_venues = (
        checkins.values("venue__name").annotate(n=Count("pk")).order_by("-n", "venue__name")[:3]
    )
    return {
        "riders_signed_up": joined.count(),
        "profiles_complete": riders.filter(
            ~Q(profile__home_venue=None), ~Q(profile__level=None), ~Q(profile__age_band="")
        ).count(),
        "check_ins": checkins.count(),
        "riders_who_checked_in": checkins.values("rider").distinct().count(),
        "ride_requests": requests.count(),
        "ride_requests_accepted": accepted.count(),
        "sessions_that_happened": happened.count(),
        "tricks_landed": landed.count(),
        "trick_of_the_month_joined": ChallengeEntry.objects.filter(rider__in=riders).count(),
        "trick_of_the_month_confirmed": Landing.objects.filter(
            rider__in=riders, confirmed_at__isnull=False
        ).count(),
        "top_venues": [(row["venue__name"], row["n"]) for row in top_venues],
    }
