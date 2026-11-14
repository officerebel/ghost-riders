"""Creating and reading in-app notifications (Requirement 5.6)."""

from datetime import timedelta
from typing import Any

from django.db.models import QuerySet
from django.utils import timezone

from accounts.models import User
from notifications.models import Notification, NotificationKind

NEW_MATCH_GROUP_WINDOW = timedelta(hours=1)


def notify(user: User, kind: str, payload: dict[str, Any] | None = None) -> Notification:
    """Create a notification. The payload may only hold IDs and short labels, never contact
    links or other private values."""
    return Notification.objects.create(user=user, kind=kind, payload=payload or {})


def notify_new_match(user: User, *, checkin_id: int, venue_slug: str) -> Notification | None:
    """Tell a rider that someone new matches their check-in.

    Grouped: a rider gets at most one ``new_match`` notification per check-in per hour.
    """
    since = timezone.now() - NEW_MATCH_GROUP_WINDOW
    already = Notification.objects.filter(
        user=user,
        kind=NotificationKind.NEW_MATCH,
        payload__checkin_id=checkin_id,
        created_at__gte=since,
    ).exists()
    if already:
        return None
    return notify(user, NotificationKind.NEW_MATCH, {"checkin_id": checkin_id, "venue": venue_slug})


def for_user(user: User) -> QuerySet[Notification]:
    return Notification.objects.filter(user=user)


def mark_read(user: User, ids: list[int] | None = None) -> int:
    """Mark the rider's own notifications as read: the given ones, or all when ``ids`` is None."""
    qs = for_user(user).filter(read_at__isnull=True)
    if ids is not None:
        qs = qs.filter(pk__in=ids)
    return qs.update(read_at=timezone.now())
