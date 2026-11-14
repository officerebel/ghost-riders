"""Check-in rules (Requirement 4)."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError

from accounts.models import User
from riders.services import get_profile
from sessions_app.models import MIN_DURATION, CheckIn, CheckInStatus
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
    return _save(CheckIn(rider=user, venue=slot.venue, start_at=slot.start_at, end_at=slot.end_at))


def is_editable(checkin: CheckIn) -> bool:
    return checkin.status == CheckInStatus.ACTIVE and checkin.end_at > timezone.now()


def update_checkin(checkin: CheckIn, *, venue: Venue, day: date, start: time, end: time) -> CheckIn:
    """Requirement 4.5: riders can change their own upcoming check-ins."""
    if not is_editable(checkin):
        raise ValidationError({"detail": "Only upcoming check-ins can be changed."})
    slot = build_slot(venue, day, start, end)
    checkin.venue = slot.venue
    checkin.start_at = slot.start_at
    checkin.end_at = slot.end_at
    return _save(checkin)


@transaction.atomic
def cancel_checkin(checkin: CheckIn) -> None:
    """Requirement 4.5. Ride requests for the check-in are cancelled here in task 9."""
    if not is_editable(checkin):
        raise ValidationError({"detail": "Only upcoming check-ins can be cancelled."})
    checkin.status = CheckInStatus.CANCELLED
    checkin.save(update_fields=["status", "updated_at"])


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
