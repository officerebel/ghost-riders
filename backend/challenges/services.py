"""Trick of the month rules (Requirement 11, phase A)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from accounts.models import User
from challenges.models import (
    Challenge,
    ChallengeEntry,
    ChallengeStatus,
    Landing,
    LevelGroup,
)
from notifications.services import notify
from riders.models import Level, TrickGoal, TrickGoalStatus
from riders.services import add_trick_goal, set_trick_goal_status
from sessions_app.models import RideRequest, RideRequestStatus
from sessions_app.services import blocked_either_way, session_has_ended

SAFETY_NOTE = "Only try tricks within your level and follow the venue's park rules."


def level_group_for(level: int | None) -> str:
    """Level 1 is beginner, 2 intermediate, 3 and 4 advanced. No level: beginner."""
    if level == Level.INTERMEDIATE:
        return LevelGroup.INTERMEDIATE
    if level in (Level.ADVANCED, Level.EXPERT):
        return LevelGroup.ADVANCED
    return LevelGroup.BEGINNER


def this_month(today: date | None = None) -> date:
    return (today or timezone.localdate()).replace(day=1)


def current_challenge() -> Challenge | None:
    """The active challenge for this month, if there is one (11.2)."""
    return (
        Challenge.objects.filter(month=this_month(), status=ChallengeStatus.ACTIVE)
        .prefetch_related("tricks__trick")
        .first()
    )


def require_current_challenge() -> Challenge:
    challenge = current_challenge()
    if challenge is None:
        raise NotFound("There's no trick of the month right now.")
    return challenge


def confirmed_landings(challenge: Challenge) -> QuerySet[Landing]:
    return Landing.objects.filter(
        entry__challenge=challenge,
        confirmed_at__isnull=False,
        rider__is_active=True,
        rider__deleted_at__isnull=True,
    )


@dataclass(frozen=True)
class Counts:
    joined: int
    landed: int


def counts(challenge: Challenge) -> Counts:
    """Riders who joined, and riders with at least one confirmed landing (11.8)."""
    active = Q(rider__is_active=True, rider__deleted_at__isnull=True)
    joined = challenge.entries.filter(active).count()
    landed = confirmed_landings(challenge).values("rider").distinct().count()
    return Counts(joined=joined, landed=landed)


def entry_for(user: User, challenge: Challenge) -> ChallengeEntry | None:
    if not user.is_authenticated:
        return None
    return (
        ChallengeEntry.objects.filter(challenge=challenge, rider=user)
        .select_related("challenge_trick__trick")
        .first()
    )


def has_confirmed_landing(entry: ChallengeEntry) -> bool:
    return entry.landings.filter(confirmed_at__isnull=False).exists()


@transaction.atomic
def join(user: User, challenge: Challenge, level_group: str) -> ChallengeEntry:
    """Join with any level group's trick (11.4) and add it as a goal (11.3).

    Joining again with another group switches the trick, as long as nothing is confirmed.
    """
    challenge_trick = challenge.tricks.filter(level_group=level_group).first()
    if challenge_trick is None:
        raise ValidationError({"level_group": ["There's no trick for this level this month."]})
    entry = entry_for(user, challenge)
    if entry and entry.challenge_trick_id == challenge_trick.pk:
        return entry
    if entry and has_confirmed_landing(entry):
        raise ValidationError({"detail": "You already landed this month's trick."})
    if not TrickGoal.objects.filter(rider=user, trick=challenge_trick.trick).exists():
        # Reuses the rider rules, including the limit of 10 "working on" goals.
        add_trick_goal(user, trick=challenge_trick.trick, custom_name=None)
    if entry:
        entry.challenge_trick = challenge_trick
        entry.save(update_fields=["challenge_trick"])
        entry.landings.all().delete()
        return entry
    return ChallengeEntry.objects.create(
        challenge=challenge, rider=user, challenge_trick=challenge_trick
    )


def _other_rider_id(request: RideRequest, user_id: int) -> int:
    return request.receiver_id if request.sender_id == user_id else request.sender_id


@transaction.atomic
def claim_landing(user: User, ride_request: RideRequest, *, clip_url: str = "") -> Landing:
    """Claim the challenge trick in an ended crew session (11.5, 11.7)."""
    challenge = require_current_challenge()
    if user.pk not in (ride_request.sender_id, ride_request.receiver_id):
        raise ValidationError({"detail": "This isn't one of your sessions."})
    if ride_request.status != RideRequestStatus.ACCEPTED or not session_has_ended(ride_request):
        raise ValidationError({"detail": "You can claim a landing once the session has ended."})
    other_id = _other_rider_id(ride_request, user.pk)
    if blocked_either_way(user.pk, other_id):
        raise ValidationError({"detail": "This rider can't confirm your landing."})
    entry = entry_for(user, challenge)
    if entry is None:
        raise ValidationError({"detail": "Join the trick of the month first."})
    if has_confirmed_landing(entry):
        raise ValidationError({"detail": "You already landed this month's trick."})
    landing, created = Landing.objects.get_or_create(
        entry=entry, ride_request=ride_request, defaults={"rider": user, "clip_url": clip_url}
    )
    if not created and clip_url != landing.clip_url:
        landing.clip_url = clip_url
        landing.save(update_fields=["clip_url"])
    if created:
        notify(
            User.objects.get(pk=other_id),
            "landing_claimed",
            {"landing_id": landing.pk, "checkin_id": _checkin_of(ride_request, other_id)},
        )
    return landing


def _checkin_of(request: RideRequest, user_id: int) -> int:
    return (
        request.sender_checkin_id if request.sender_id == user_id else request.receiver_checkin_id
    )


@transaction.atomic
def confirm_landing(user: User, landing: Landing) -> Landing:
    """The other rider of the session confirms with a heart (11.6, 11.9)."""
    landing = (
        Landing.objects.select_for_update()
        .select_related("ride_request", "entry")
        .get(pk=landing.pk)
    )
    request = landing.ride_request
    if landing.rider_id == user.pk:
        raise ValidationError({"detail": "Your crew confirms your landing, not you."})
    if user.pk not in (request.sender_id, request.receiver_id):
        raise ValidationError({"detail": "Only your crew from that session can confirm."})
    if request.status != RideRequestStatus.ACCEPTED:
        raise ValidationError({"detail": "Only your crew from that session can confirm."})
    if blocked_either_way(user.pk, landing.rider_id):
        raise ValidationError({"detail": "Only your crew from that session can confirm."})
    if landing.confirmed_at is not None:
        return landing
    landing.confirmed_by = user
    landing.confirmed_at = timezone.now()
    landing.save(update_fields=["confirmed_by", "confirmed_at"])
    trick = landing.entry.challenge_trick.trick
    goal = TrickGoal.objects.filter(rider_id=landing.rider_id, trick=trick).first()
    if goal is None:
        goal = add_trick_goal(
            landing.rider, trick=trick, custom_name=None, status=TrickGoalStatus.LANDED
        )
    else:
        set_trick_goal_status(goal, TrickGoalStatus.LANDED)
    notify(
        landing.rider,
        "landing_confirmed",
        {"landing_id": landing.pk, "checkin_id": _checkin_of(request, landing.rider_id)},
    )
    return landing


def my_landings(user: User, challenge: Challenge) -> QuerySet[Landing]:
    """Landings in the current challenge that the user claimed, or can confirm."""
    return (
        Landing.objects.filter(entry__challenge=challenge)
        .filter(
            Q(rider=user)
            | Q(ride_request__sender=user, ride_request__status=RideRequestStatus.ACCEPTED)
            | Q(ride_request__receiver=user, ride_request__status=RideRequestStatus.ACCEPTED)
        )
        .select_related("rider", "entry__challenge_trick__trick")
    )


def badge_label(month: date) -> str:
    return f"Trick of the month · {month:%b %Y}"


def badge_labels(user_ids: list[int]) -> dict[int, list[str]]:
    """Badge labels per rider, newest first, in one query. Shown on match and crew cards."""
    rows = (
        Landing.objects.filter(rider_id__in=user_ids, confirmed_at__isnull=False)
        .values_list("rider_id", "entry__challenge__month")
        .distinct()
        .order_by("rider_id", "-entry__challenge__month")
    )
    labels: dict[int, list[str]] = {}
    for rider_id, month in rows:
        labels.setdefault(rider_id, []).append(badge_label(month))
    return labels


def badges_for(user: User) -> QuerySet[Challenge]:
    """Months in which the rider has a confirmed landing (11.9)."""
    return (
        Challenge.objects.filter(entries__rider=user, entries__landings__confirmed_at__isnull=False)
        .distinct()
        .order_by("-month")
    )
