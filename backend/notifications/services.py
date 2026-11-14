from datetime import timedelta

from django.utils import timezone

from accounts.models import User
from notifications.models import Notification, NotificationKind

NEW_MATCH_GROUP_WINDOW = timedelta(hours=1)


def notify(user: User, kind: str, **ids: int) -> Notification:
    """Create a notification. Only integer IDs are accepted, so no personal data leaks in."""
    for key, value in ids.items():
        if not isinstance(value, int):
            raise TypeError(f"Notification payload {key} must be an integer ID")
    return Notification.objects.create(user=user, kind=kind, payload=ids)


def notify_new_match(user: User, *, checkin_id: int) -> Notification | None:
    """At most one new_match notification per check-in per hour (Requirement 5.6)."""
    recent = Notification.objects.filter(
        user=user,
        kind=NotificationKind.NEW_MATCH,
        payload__checkin_id=checkin_id,
        created_at__gte=timezone.now() - NEW_MATCH_GROUP_WINDOW,
    ).exists()
    if recent:
        return None
    return notify(user, NotificationKind.NEW_MATCH, checkin_id=checkin_id)
