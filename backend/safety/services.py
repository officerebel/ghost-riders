"""Blocks, reports and the auto-hide rule (Requirement 7)."""

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import User
from riders.models import RiderProfile
from safety.models import Block, Report, ReportStatus

AUTO_HIDE_REPORTERS = 3


def _check_target(user: User, other: User) -> None:
    if other.pk == user.pk:
        raise ValidationError({"rider": ["You can't do this to yourself."]})


@transaction.atomic
def block(user: User, other: User) -> Block:
    """Requirement 7.1. Blocking also cancels pending ride requests between the two."""
    from sessions_app.services import cancel_requests_between

    _check_target(user, other)
    try:
        with transaction.atomic():
            created = Block.objects.create(blocker=user, blocked=other)
    except IntegrityError:
        created = Block.objects.get(blocker=user, blocked=other)
    cancel_requests_between(user, other)
    return created


def unblock(user: User, block_obj: Block) -> None:
    if block_obj.blocker_id != user.pk:
        raise ValidationError({"detail": "This isn't your block."})
    block_obj.delete()


def open_reporter_count(rider: User) -> int:
    return (
        Report.objects.filter(reported=rider, status=ReportStatus.OPEN, reporter__isnull=False)
        .values("reporter")
        .distinct()
        .count()
    )


@transaction.atomic
def report(user: User, other: User, *, reason: str, note: str = "") -> Report:
    """Requirement 7.2 and 7.3: 3 distinct reporters with open reports hide the rider."""
    _check_target(user, other)
    created = Report.objects.create(reporter=user, reported=other, reason=reason, note=note.strip())
    if open_reporter_count(other) >= AUTO_HIDE_REPORTERS:
        RiderProfile.objects.filter(user=other).update(hidden_pending_review=True)
    return created


def resolve_reports(reports) -> int:
    return reports.filter(status=ReportStatus.OPEN).update(
        status=ReportStatus.RESOLVED, resolved_at=timezone.now()
    )
