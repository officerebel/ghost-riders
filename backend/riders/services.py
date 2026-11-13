"""Rider profile and trick goal rules (Requirements 2 and 3)."""

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import User
from riders.models import RiderProfile, Trick, TrickGoal, TrickGoalStatus

LIMIT_MESSAGE = (
    f"You can work on up to {TrickGoal.MAX_WORKING_ON} tricks at a time. "
    "Mark one as landed or remove it first."
)
DUPLICATE_MESSAGE = "This trick is already in your goals."


def get_profile(user: User) -> RiderProfile:
    profile, _ = RiderProfile.objects.get_or_create(user=user)
    return profile


def _lock_rider(user: User) -> None:
    # Serialises goal changes per rider so two requests can't both pass the limit.
    RiderProfile.objects.get_or_create(user=user)
    RiderProfile.objects.select_for_update().get(user=user)


def _working_on_count(user: User, exclude_id: int | None = None) -> int:
    qs = TrickGoal.objects.filter(rider=user, status=TrickGoalStatus.WORKING_ON)
    if exclude_id is not None:
        qs = qs.exclude(pk=exclude_id)
    return qs.count()


def _check_duplicate(user: User, trick: Trick | None, custom_name: str | None) -> None:
    qs = TrickGoal.objects.filter(rider=user)
    if trick is not None:
        exists = qs.filter(trick=trick).exists()
    else:
        exists = qs.filter(custom_name__iexact=custom_name).exists()
    if exists:
        raise ValidationError({"detail": DUPLICATE_MESSAGE})


@transaction.atomic
def add_trick_goal(
    user: User,
    *,
    trick: Trick | None,
    custom_name: str | None,
    status: str = TrickGoalStatus.WORKING_ON,
) -> TrickGoal:
    _lock_rider(user)
    _check_duplicate(user, trick, custom_name)
    if status == TrickGoalStatus.WORKING_ON and _working_on_count(user) >= TrickGoal.MAX_WORKING_ON:
        raise ValidationError({"detail": LIMIT_MESSAGE})
    return TrickGoal.objects.create(
        rider=user,
        trick=trick,
        custom_name=custom_name,
        status=status,
        landed_at=timezone.localdate() if status == TrickGoalStatus.LANDED else None,
    )


@transaction.atomic
def set_trick_goal_status(goal: TrickGoal, status: str) -> TrickGoal:
    """Changing to landed records today's date (3.4); changing back clears it."""
    if goal.status == status:
        return goal
    _lock_rider(goal.rider)
    if (
        status == TrickGoalStatus.WORKING_ON
        and _working_on_count(goal.rider, exclude_id=goal.pk) >= TrickGoal.MAX_WORKING_ON
    ):
        raise ValidationError({"detail": LIMIT_MESSAGE})
    goal.status = status
    goal.landed_at = timezone.localdate() if status == TrickGoalStatus.LANDED else None
    goal.save(update_fields=["status", "landed_at"])
    return goal
