from django.conf import settings
from django.db import models


class NotificationKind(models.TextChoices):
    NEW_MATCH = "new_match", "New match"
    RIDE_REQUEST = "ride_request", "Ride request"
    REQUEST_ACCEPTED = "request_accepted", "Request accepted"
    CHECKIN_CANCELLED = "checkin_cancelled", "Check-in cancelled"
    SESSION_FEEDBACK = "session_feedback", "Session feedback"
    LANDING_CLAIMED = "landing_claimed", "Landing to confirm"
    LANDING_CONFIRMED = "landing_confirmed", "Landing confirmed"


class Notification(models.Model):
    """An in-app notification. The payload holds IDs only, never contact links."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    kind = models.CharField(max_length=30, choices=NotificationKind.choices)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "-created_at"], name="notif_user_created_idx")]

    def __str__(self) -> str:
        return f"{self.kind} for {self.user_id}"
