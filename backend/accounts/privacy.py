"""Data export and account deletion (Requirement 8.2, 8.3)."""

from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import User

PURGE_AFTER = timedelta(days=30)
DELETED_NAME = "Deleted rider"


def _iso(value) -> str | None:
    return value.isoformat() if value is not None else None


def export_data(user: User) -> dict[str, Any]:
    """Everything stored about the rider, as plain JSON (Requirement 8.2)."""
    from notifications.models import Notification
    from riders.serializers import OwnProfileSerializer
    from riders.services import get_profile
    from safety.models import Block, Report
    from sessions_app.models import CheckIn, RideRequest, SessionFeedback

    requests = RideRequest.objects.filter(Q(sender=user) | Q(receiver=user)).select_related(
        "sender", "receiver"
    )
    return {
        "exported_at": timezone.now().isoformat(),
        "account": {
            "email": user.email,
            "display_name": user.display_name,
            "date_joined": _iso(user.date_joined),
            "adult_confirmed_at": _iso(user.adult_confirmed_at),
            "terms_accepted_at": _iso(user.terms_accepted_at),
            "terms_version": user.terms_version,
        },
        # The rider's own profile, including their own contact link.
        "profile": OwnProfileSerializer(get_profile(user)).data,
        "trick_goals": [
            {
                "name": goal.display_name,
                "status": goal.status,
                "landed_at": _iso(goal.landed_at),
                "created_at": _iso(goal.created_at),
            }
            for goal in user.trick_goals.select_related("trick")
        ],
        "checkins": [
            {
                "id": c.pk,
                "venue": c.venue.slug,
                "start_at": _iso(c.start_at),
                "end_at": _iso(c.end_at),
                "status": c.status,
            }
            for c in CheckIn.objects.filter(rider=user).select_related("venue")
        ],
        # Other riders appear by display name only.
        "ride_requests": [
            {
                "id": r.pk,
                "direction": "sent" if r.sender_id == user.pk else "received",
                "other_rider": (r.receiver if r.sender_id == user.pk else r.sender).display_name,
                "message": r.message,
                "status": r.status,
                "created_at": _iso(r.created_at),
                "responded_at": _iso(r.responded_at),
            }
            for r in requests
        ],
        "session_feedback": [
            {"ride_request_id": f.ride_request_id, "happened": f.happened}
            for f in SessionFeedback.objects.filter(rider=user)
        ],
        "blocks": [
            {"display_name": b.blocked.display_name, "created_at": _iso(b.created_at)}
            for b in Block.objects.filter(blocker=user).select_related("blocked")
        ],
        "reports_made": [
            {
                "reason": rep.reason,
                "note": rep.note,
                "status": rep.status,
                "created_at": _iso(rep.created_at),
            }
            for rep in Report.objects.filter(reporter=user)
        ],
        "notifications": [
            {
                "kind": n.kind,
                "payload": n.payload,
                "created_at": _iso(n.created_at),
                "read_at": _iso(n.read_at),
            }
            for n in Notification.objects.filter(user=user)
        ],
    }


@transaction.atomic
def delete_account(user: User) -> None:
    """Requirement 8.3: delete the rider's data now and anonymise the account row.

    The anonymised row stays only so that open reports against the rider can still be
    reviewed; ``purge_deleted_accounts`` removes it after 30 days.
    """
    from notifications.models import Notification
    from riders.models import RiderProfile, TrickGoal
    from safety.models import Block
    from sessions_app.models import CheckIn, CheckInStatus, RideRequest
    from sessions_app.services import cancel_checkin, is_editable

    # Tell crews about upcoming sessions before the check-ins disappear.
    for checkin in CheckIn.objects.filter(rider=user, status=CheckInStatus.ACTIVE):
        if is_editable(checkin):
            cancel_checkin(checkin)

    RideRequest.objects.filter(Q(sender=user) | Q(receiver=user)).delete()
    CheckIn.objects.filter(rider=user).delete()
    TrickGoal.objects.filter(rider=user).delete()
    RiderProfile.objects.filter(user=user).delete()
    Block.objects.filter(Q(blocker=user) | Q(blocked=user)).delete()
    Notification.objects.filter(user=user).delete()
    # Reports the rider made stay for moderation, without the reporter.
    user.reports_made.update(reporter=None)

    user.email = f"deleted-{user.pk}@deleted.invalid"
    user.display_name = DELETED_NAME
    user.is_active = False
    user.is_demo = False
    user.deleted_at = timezone.now()
    # Also ends every other session of this user: Django checks the password hash.
    user.set_unusable_password()
    user.save()


def purge_deleted_accounts() -> int:
    """Remove anonymised accounts after 30 days, unless open reports still need them."""
    from safety.models import ReportStatus

    cutoff = timezone.now() - PURGE_AFTER
    qs = (
        get_user_model()
        .objects.filter(deleted_at__isnull=False, deleted_at__lte=cutoff)
        .exclude(reports_received__status=ReportStatus.OPEN)
    )
    count = qs.count()
    qs.delete()
    return count
