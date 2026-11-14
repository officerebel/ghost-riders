"""Check-in rules (Requirement 4)."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q, QuerySet
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError

from accounts.models import User
from notifications.models import NotificationKind
from notifications.services import notify, notify_new_match
from riders.models import RiderProfile, TrickGoal, TrickGoalStatus
from riders.services import get_profile, set_trick_goal_status
from safety.models import Block
from sessions_app.matching import (
    DEFAULT_WEIGHTS,
    MIN_OVERLAP,
    MatchWeights,
    RiderSnapshot,
    score_match,
    trick_key_catalogue,
    trick_key_custom,
)
from sessions_app.models import (
    MIN_DURATION,
    CheckIn,
    CheckInStatus,
    RideRequest,
    RideRequestStatus,
    SessionFeedback,
)
from venues.models import Venue

MAX_DAYS_AHEAD = 14
OVERLAP_CONSTRAINT = "checkin_no_overlap_per_rider"


class CheckInConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "You already have a check-in at this time."
    default_code = "checkin_overlap"


class ProfileIncomplete(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = (
        "Finish your profile first: home venue, level, at least one style and age range."
    )
    default_code = "profile_incomplete"


def venue_zone(venue: Venue) -> ZoneInfo:
    return ZoneInfo(venue.timezone)


def venue_today(venue: Venue) -> date:
    return timezone.now().astimezone(venue_zone(venue)).date()


def check_date_window(venue: Venue, day: date) -> None:
    """Requirement 4.2: today up to 14 days ahead, in the venue's own time zone."""
    today = venue_today(venue)
    if day < today:
        raise ValidationError({"date": ["Pick today or a day in the next two weeks."]})
    if day > today + timedelta(days=MAX_DAYS_AHEAD):
        raise ValidationError({"date": [f"You can check in up to {MAX_DAYS_AHEAD} days ahead."]})


@dataclass(frozen=True)
class Slot:
    venue: Venue
    start_at: datetime
    end_at: datetime


def build_slot(venue: Venue, day: date, start: time, end: time) -> Slot:
    if not venue.is_active:
        raise ValidationError({"venue": ["This venue is not available."]})
    check_date_window(venue, day)
    zone = venue_zone(venue)
    start_at = datetime.combine(day, start, tzinfo=zone)
    end_at = datetime.combine(day, end, tzinfo=zone)
    # Requirement 4.3
    if end_at < start_at + MIN_DURATION:
        raise ValidationError(
            {"end_time": ["End time must be at least 30 minutes after the start time."]}
        )
    if end_at <= timezone.now():
        raise ValidationError({"end_time": ["This time has already passed."]})
    return Slot(venue=venue, start_at=start_at, end_at=end_at)


def _save(checkin: CheckIn) -> CheckIn:
    try:
        with transaction.atomic():
            checkin.save()
    except IntegrityError as exc:
        if OVERLAP_CONSTRAINT in str(exc):
            raise CheckInConflict() from exc
        raise
    return checkin


def create_checkin(user: User, *, venue: Venue, day: date, start: time, end: time) -> CheckIn:
    # Requirement 2.3
    if not get_profile(user).is_complete:
        raise ProfileIncomplete()
    slot = build_slot(venue, day, start, end)
    checkin = _save(
        CheckIn(rider=user, venue=slot.venue, start_at=slot.start_at, end_at=slot.end_at)
    )
    notify_matching_riders(checkin)
    return checkin


def is_editable(checkin: CheckIn) -> bool:
    return checkin.status == CheckInStatus.ACTIVE and checkin.end_at > timezone.now()


def update_checkin(checkin: CheckIn, *, venue: Venue, day: date, start: time, end: time) -> CheckIn:
    """Requirement 4.5: riders can change their own upcoming check-ins."""
    if not is_editable(checkin):
        raise ValidationError({"detail": "Only upcoming check-ins can be changed."})
    slot = build_slot(venue, day, start, end)
    with transaction.atomic():
        checkin.venue = slot.venue
        checkin.start_at = slot.start_at
        checkin.end_at = slot.end_at
        _save(checkin)
        # A changed time or venue can break existing requests: drop the ones that no
        # longer share 30 minutes at the same venue, and tell the other rider.
        for request in open_requests_for(checkin).select_related(
            "sender_checkin", "receiver_checkin"
        ):
            mine, theirs = _sides(request, checkin)
            if not _still_overlaps(mine, theirs):
                _cancel_request(request, notify_other_of=checkin)
    return checkin


@transaction.atomic
def cancel_checkin(checkin: CheckIn) -> None:
    """Requirement 4.5 and 6.5: cancelling also cancels its open ride requests."""
    if not is_editable(checkin):
        raise ValidationError({"detail": "Only upcoming check-ins can be cancelled."})
    checkin.status = CheckInStatus.CANCELLED
    checkin.save(update_fields=["status", "updated_at"])
    for request in open_requests_for(checkin).select_related("sender_checkin", "receiver_checkin"):
        _cancel_request(request, notify_other_of=checkin)


def visible_checkins():
    """Active check-ins of riders who may appear to others (not hidden, suspended or deleted)."""
    return CheckIn.objects.filter(
        status=CheckInStatus.ACTIVE,
        rider__is_active=True,
        rider__deleted_at__isnull=True,
        rider__profile__hidden_pending_review=False,
    )


def venue_timeline(venue: Venue, day: date) -> dict:
    """Requirement 4.7: rider counts per 1-hour block. Never identities."""
    check_date_window(venue, day)
    zone = venue_zone(venue)
    first_hour, last_hour = settings.TIMELINE_HOURS
    day_start = datetime.combine(day, time(first_hour), tzinfo=zone)
    day_end = datetime.combine(day, time(0), tzinfo=zone) + timedelta(hours=last_hour)

    rows = list(
        visible_checkins()
        .filter(venue=venue, start_at__lt=day_end, end_at__gt=day_start)
        .values_list("rider_id", "start_at", "end_at")
    )
    blocks = []
    for hour in range(first_hour, last_hour):
        block_start = datetime.combine(day, time(0), tzinfo=zone) + timedelta(hours=hour)
        block_end = block_start + timedelta(hours=1)
        riders = {
            rid for rid, start_at, end_at in rows if start_at < block_end and end_at > block_start
        }
        blocks.append(
            {
                "start": block_start.strftime("%H:%M"),
                "end": "24:00" if hour == 23 else block_end.strftime("%H:%M"),
                "riders": len(riders),
            }
        )
    return {
        "venue": venue.slug,
        "date": day.isoformat(),
        "total_riders": len({rid for rid, _, _ in rows}),
        "blocks": blocks,
    }


# --- Matching (Requirement 5) -------------------------------------------------------


def get_weights() -> MatchWeights:
    """Weights from the MATCH_WEIGHTS setting, falling back to the defaults."""
    configured = getattr(settings, "MATCH_WEIGHTS", None)
    if not configured:
        return DEFAULT_WEIGHTS
    return MatchWeights(**{**DEFAULT_WEIGHTS.__dict__, **configured})


def candidate_checkins(checkin: CheckIn) -> QuerySet[CheckIn]:
    """Other riders' check-ins that match this one (Requirement 5.1, 5.2).

    Same venue, still running, at least 30 minutes of shared time, no block in either
    direction, and the other rider is active, not deleted and not hidden pending review.
    """
    return (
        visible_checkins()
        .filter(
            venue_id=checkin.venue_id,
            end_at__gt=timezone.now(),
            # Shared time >= 30 minutes. Each check-in is already >= 30 minutes long, so
            # it is enough to compare each start with the other's end.
            start_at__lte=checkin.end_at - MIN_OVERLAP,
            end_at__gte=checkin.start_at + MIN_OVERLAP,
        )
        .exclude(rider_id=checkin.rider_id)
        .exclude(rider__in=Block.objects.filter(blocker_id=checkin.rider_id).values("blocked"))
        .exclude(rider__in=Block.objects.filter(blocked_id=checkin.rider_id).values("blocker"))
    )


def working_on_goals(user: User) -> list[TrickGoal]:
    return list(
        TrickGoal.objects.filter(rider=user, status=TrickGoalStatus.WORKING_ON).select_related(
            "trick"
        )
    )


def snapshot_for(user: User, goals: list[TrickGoal] | None = None) -> RiderSnapshot:
    profile = get_profile(user)
    goals = working_on_goals(user) if goals is None else goals
    tricks = tuple(
        (
            trick_key_catalogue(goal.trick_id)
            if goal.trick_id
            else trick_key_custom(goal.custom_name or ""),
            goal.display_name,
        )
        for goal in goals
    )
    return RiderSnapshot(
        level=profile.level,
        styles=tuple(profile.styles),
        age_band=profile.age_band,
        tricks=tricks,
    )


@dataclass(frozen=True)
class Match:
    checkin: CheckIn
    overlap_start: datetime
    overlap_end: datetime
    score: int
    reasons: list[str]
    goals: list[TrickGoal]


def matches_for(checkin: CheckIn) -> list[Match]:
    """Ranked matches for a check-in: best score first, then longest shared time."""
    if checkin.status != CheckInStatus.ACTIVE or checkin.end_at <= timezone.now():
        return []
    candidates = list(
        candidate_checkins(checkin)
        .select_related("rider__profile", "venue")
        .prefetch_related(
            Prefetch(
                "rider__trick_goals",
                queryset=TrickGoal.objects.select_related("trick"),
                to_attr="all_goals",
            )
        )
    )
    mine = snapshot_for(checkin.rider)
    weights = get_weights()
    matches = []
    for other in candidates:
        goals = other.rider.all_goals
        working = [g for g in goals if g.status == TrickGoalStatus.WORKING_ON]
        result = score_match(mine, snapshot_for(other.rider, working), weights)
        start = max(checkin.start_at, other.start_at)
        end = min(checkin.end_at, other.end_at)
        matches.append(Match(other, start, end, result.score, result.reasons, goals))
    matches.sort(key=lambda m: (-m.score, -(m.overlap_end - m.overlap_start), m.checkin.pk))
    return matches


def notify_matching_riders(checkin: CheckIn) -> None:
    """Requirement 5.6: tell riders with a matching check-in that someone new arrived."""
    for other in candidate_checkins(checkin).select_related("rider", "venue"):
        notify_new_match(other.rider, checkin_id=other.pk, venue_slug=other.venue.slug)


# --- Ride requests and crews (Requirement 6) ----------------------------------------

DAILY_REQUEST_LIMIT = 20
DAILY_WINDOW = timedelta(hours=24)


class RideRequestConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "You already have a ride request with this rider for this session."
    default_code = "ride_request_exists"


class DailyLimitReached(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = f"You can send up to {DAILY_REQUEST_LIMIT} ride requests per day."
    default_code = "ride_request_daily_limit"


class SafetyTipsRequired(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Read the safety tips before your first ride request."
    default_code = "safety_tips_required"


OPEN_STATUSES = [RideRequestStatus.PENDING, RideRequestStatus.ACCEPTED]


def open_requests_for(checkin: CheckIn) -> QuerySet[RideRequest]:
    return RideRequest.objects.filter(
        Q(sender_checkin=checkin) | Q(receiver_checkin=checkin), status__in=OPEN_STATUSES
    )


def _sides(request: RideRequest, checkin: CheckIn) -> tuple[CheckIn, CheckIn]:
    """(this side, other side) of a request, seen from ``checkin``."""
    if request.sender_checkin_id == checkin.pk:
        return checkin, request.receiver_checkin
    return checkin, request.sender_checkin


def _still_overlaps(a: CheckIn, b: CheckIn) -> bool:
    return (
        a.venue_id == b.venue_id
        and min(a.end_at, b.end_at) - max(a.start_at, b.start_at) >= MIN_OVERLAP
    )


def _cancel_request(request: RideRequest, *, notify_other_of: CheckIn | None = None) -> None:
    was_accepted = request.status == RideRequestStatus.ACCEPTED
    request.status = RideRequestStatus.CANCELLED
    request.responded_at = request.responded_at or timezone.now()
    request.save(update_fields=["status", "responded_at"])
    if notify_other_of is not None and was_accepted:
        _, other = _sides(request, notify_other_of)
        notify(
            other.rider,
            NotificationKind.CHECKIN_CANCELLED,
            {"checkin_id": other.pk, "ride_request_id": request.pk},
        )


def is_valid_match(mine: CheckIn, theirs: CheckIn) -> bool:
    """The same rules as matching, including blocks (design "Ride requests")."""
    if mine.status != CheckInStatus.ACTIVE or mine.end_at <= timezone.now():
        return False
    return candidate_checkins(mine).filter(pk=theirs.pk).exists()


@transaction.atomic
def send_ride_request(
    user: User,
    *,
    sender_checkin: CheckIn,
    receiver_checkin: CheckIn,
    message: str = "",
    safety_tips_accepted: bool = False,
) -> RideRequest:
    # Serialise per sender so two requests can't both slip past the daily limit.
    profile = RiderProfile.objects.select_for_update().get(user=user)
    if sender_checkin.rider_id != user.pk:
        raise ValidationError({"sender_checkin": ["Pick one of your own check-ins."]})
    if not is_valid_match(sender_checkin, receiver_checkin):
        raise ValidationError({"receiver_checkin": ["This rider is not a match for this session."]})

    # Requirement 7.5: the safety tips come before the first request.
    if profile.safety_tips_seen_at is None:
        if not safety_tips_accepted:
            raise SafetyTipsRequired()
        profile.safety_tips_seen_at = timezone.now()
        profile.save(update_fields=["safety_tips_seen_at", "updated_at"])

    # Requirement 6.2
    sent_today = RideRequest.objects.filter(
        sender=user, created_at__gte=timezone.now() - DAILY_WINDOW
    ).count()
    if sent_today >= DAILY_REQUEST_LIMIT:
        raise DailyLimitReached()

    # One open request per pair of check-ins, in either direction.
    between = RideRequest.objects.filter(
        Q(sender_checkin=sender_checkin, receiver_checkin=receiver_checkin)
        | Q(sender_checkin=receiver_checkin, receiver_checkin=sender_checkin)
    )
    if between.filter(status__in=OPEN_STATUSES).exists():
        raise RideRequestConflict()
    # A withdrawn or declined request in the same direction may be sent again.
    previous = between.filter(
        sender_checkin=sender_checkin, receiver_checkin=receiver_checkin
    ).first()
    if previous is not None:
        if previous.status == RideRequestStatus.DECLINED:
            raise RideRequestConflict("This rider said not this time for this session.")
        previous.delete()

    request = RideRequest.objects.create(
        sender=user,
        receiver=receiver_checkin.rider,
        sender_checkin=sender_checkin,
        receiver_checkin=receiver_checkin,
        message=message.strip(),
    )
    notify(
        receiver_checkin.rider,
        NotificationKind.RIDE_REQUEST,
        {"ride_request_id": request.pk, "checkin_id": receiver_checkin.pk},
    )
    return request


def _locked(request: RideRequest) -> RideRequest:
    return (
        RideRequest.objects.select_for_update()
        .select_related("sender_checkin", "receiver_checkin")
        .get(pk=request.pk)
    )


def _require_pending(request: RideRequest) -> None:
    if request.status != RideRequestStatus.PENDING:
        raise ValidationError({"detail": "This request has already been answered."})


@transaction.atomic
def accept_ride_request(user: User, request: RideRequest) -> RideRequest:
    request = _locked(request)
    if request.receiver_id != user.pk:
        raise ValidationError({"detail": "Only the rider who received this request can accept it."})
    _require_pending(request)
    if not is_valid_match(request.receiver_checkin, request.sender_checkin):
        _cancel_request(request)
        raise ValidationError({"detail": "This session is no longer available."})
    request.status = RideRequestStatus.ACCEPTED
    request.responded_at = timezone.now()
    request.save(update_fields=["status", "responded_at"])
    notify(
        request.sender,
        NotificationKind.REQUEST_ACCEPTED,
        {"ride_request_id": request.pk, "checkin_id": request.sender_checkin_id},
    )
    return request


@transaction.atomic
def decline_ride_request(user: User, request: RideRequest) -> RideRequest:
    """Requirement 6.3: the sender only ever sees "not this time", and gets no notification."""
    request = _locked(request)
    if request.receiver_id != user.pk:
        raise ValidationError(
            {"detail": "Only the rider who received this request can decline it."}
        )
    _require_pending(request)
    request.status = RideRequestStatus.DECLINED
    request.responded_at = timezone.now()
    request.save(update_fields=["status", "responded_at"])
    return request


@transaction.atomic
def withdraw_ride_request(user: User, request: RideRequest) -> RideRequest:
    request = _locked(request)
    if request.sender_id != user.pk:
        raise ValidationError({"detail": "Only the rider who sent this request can withdraw it."})
    _require_pending(request)
    _cancel_request(request)
    return request


def cancel_requests_between(a: User, b: User) -> int:
    """Used when one rider blocks the other (Requirement 7.1)."""
    pair = Q(sender=a, receiver=b) | Q(sender=b, receiver=a)
    return RideRequest.objects.filter(pair, status=RideRequestStatus.PENDING).update(
        status=RideRequestStatus.CANCELLED, responded_at=timezone.now()
    )


def blocked_either_way(a_id: int, b_id: int) -> bool:
    return Block.objects.filter(
        Q(blocker_id=a_id, blocked_id=b_id) | Q(blocker_id=b_id, blocked_id=a_id)
    ).exists()


@dataclass(frozen=True)
class CrewMember:
    user: User
    checkin: CheckIn
    ride_request: RideRequest
    session_ended: bool = False


def crew_for(checkin: CheckIn) -> list[CrewMember]:
    """The other riders in a check-in's crew: everyone linked by an accepted request.

    Riders who were blocked, suspended or deleted since are left out, so their contact
    link is not shown any more.
    """
    accepted = (
        RideRequest.objects.filter(
            Q(sender_checkin=checkin) | Q(receiver_checkin=checkin),
            status=RideRequestStatus.ACCEPTED,
        )
        .select_related(
            "sender_checkin__rider__profile",
            "receiver_checkin__rider__profile",
            "sender_checkin__venue",
            "receiver_checkin__venue",
        )
        .order_by("responded_at", "pk")
    )
    members = []
    for request in accepted:
        _, other = _sides(request, checkin)
        rider = other.rider
        if not rider.is_active or rider.deleted_at is not None:
            continue
        if other.status != CheckInStatus.ACTIVE:
            continue
        if blocked_either_way(checkin.rider_id, rider.pk):
            continue
        ended = min(checkin.end_at, other.end_at) <= timezone.now()
        members.append(
            CrewMember(user=rider, checkin=other, ride_request=request, session_ended=ended)
        )
    return members


def ended_sessions_to_ask() -> QuerySet[RideRequest]:
    """Accepted requests whose shared time is over and whose riders weren't asked yet."""
    now = timezone.now()
    return RideRequest.objects.filter(
        status=RideRequestStatus.ACCEPTED,
        feedback_requested_at__isnull=True,
        sender_checkin__status=CheckInStatus.ACTIVE,
        receiver_checkin__status=CheckInStatus.ACTIVE,
    ).filter(
        # The shared time ends when the earlier of the two check-ins ends.
        Q(sender_checkin__end_at__lte=now) | Q(receiver_checkin__end_at__lte=now)
    )


def notify_ended_sessions() -> int:
    """Requirement 6.6: ask both riders whether the session happened. Safe to rerun."""
    count = 0
    for request in ended_sessions_to_ask().select_related("sender", "receiver"):
        with transaction.atomic():
            updated = RideRequest.objects.filter(
                pk=request.pk, feedback_requested_at__isnull=True
            ).update(feedback_requested_at=timezone.now())
            if not updated:
                continue
            for rider in (request.sender, request.receiver):
                notify(rider, NotificationKind.SESSION_FEEDBACK, {"ride_request_id": request.pk})
            count += 1
    return count


def session_has_ended(request: RideRequest) -> bool:
    end = min(request.sender_checkin.end_at, request.receiver_checkin.end_at)
    return end <= timezone.now()


@transaction.atomic
def give_feedback(
    user: User, request: RideRequest, *, happened: bool, landed_goal_ids: list[int]
) -> SessionFeedback:
    """Requirement 6.6: say whether the session happened and mark landed tricks."""
    if user.pk not in (request.sender_id, request.receiver_id):
        raise ValidationError({"detail": "This isn't one of your sessions."})
    if request.status != RideRequestStatus.ACCEPTED or not session_has_ended(request):
        raise ValidationError({"detail": "You can give feedback once the session has ended."})
    feedback, _ = SessionFeedback.objects.update_or_create(
        ride_request=request, rider=user, defaults={"happened": happened}
    )
    goals = TrickGoal.objects.filter(rider=user, pk__in=landed_goal_ids)
    if len(set(landed_goal_ids)) != goals.count():
        raise ValidationError({"landed_trick_goals": ["Pick your own trick goals."]})
    for goal in goals:
        set_trick_goal_status(goal, TrickGoalStatus.LANDED)
    return feedback
