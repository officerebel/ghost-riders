from datetime import timedelta

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models
from django.db.models import F, Func, Q

MIN_DURATION = timedelta(minutes=30)


class TsTzRange(Func):
    """PostgreSQL tstzrange(start, end), used by the overlap exclusion constraint."""

    function = "TSTZRANGE"
    output_field = DateTimeRangeField()


class CheckInStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    CANCELLED = "cancelled", "Cancelled"


class CheckIn(models.Model):
    """A rider's plan to ride at a venue between two times (Requirement 4)."""

    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="checkins"
    )
    venue = models.ForeignKey("venues.Venue", on_delete=models.PROTECT, related_name="checkins")
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    status = models.CharField(
        max_length=20, choices=CheckInStatus.choices, default=CheckInStatus.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_at"]
        indexes = [models.Index(fields=["venue", "start_at"], name="checkin_venue_start_idx")]
        constraints = [
            # Requirement 4.3: at least 30 minutes.
            models.CheckConstraint(
                condition=Q(end_at__gte=F("start_at") + MIN_DURATION),
                name="checkin_min_30_minutes",
            ),
            # Requirement 4.4: a rider's active check-ins never overlap. Enforced by the
            # database, so two simultaneous requests can't both succeed.
            ExclusionConstraint(
                name="checkin_no_overlap_per_rider",
                expressions=[
                    ("rider", RangeOperators.EQUAL),
                    (TsTzRange("start_at", "end_at"), RangeOperators.OVERLAPS),
                ],
                condition=Q(status=CheckInStatus.ACTIVE),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.rider.display_name} at {self.venue.name} {self.start_at:%Y-%m-%d %H:%M}"


class RideRequestStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    ACCEPTED = "accepted", "Accepted"
    DECLINED = "declined", "Not this time"
    CANCELLED = "cancelled", "Cancelled"


class RideRequest(models.Model):
    """A request to ride together during two overlapping check-ins (Requirement 6).

    A crew is not stored separately: it is a check-in's rider plus everyone linked to it
    through an accepted ride request.
    """

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ride_requests_sent"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ride_requests_received"
    )
    sender_checkin = models.ForeignKey(
        CheckIn, on_delete=models.CASCADE, related_name="requests_sent"
    )
    receiver_checkin = models.ForeignKey(
        CheckIn, on_delete=models.CASCADE, related_name="requests_received"
    )
    message = models.CharField(max_length=200, blank=True)
    status = models.CharField(
        max_length=20, choices=RideRequestStatus.choices, default=RideRequestStatus.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    # Set by notify_ended_sessions once both riders were asked how the session went.
    feedback_requested_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["sender_checkin", "receiver_checkin"], name="riderequest_unique_pair"
            ),
            models.CheckConstraint(condition=~Q(sender=F("receiver")), name="riderequest_not_self"),
        ]
        indexes = [
            models.Index(fields=["sender", "created_at"], name="riderequest_sender_idx"),
            models.Index(fields=["status", "feedback_requested_at"], name="riderequest_fb_idx"),
        ]

    def __str__(self) -> str:
        return f"Ride request {self.sender_id} -> {self.receiver_id} ({self.status})"


class SessionFeedback(models.Model):
    """Whether a crew session actually happened, per rider (Requirement 6.6)."""

    ride_request = models.ForeignKey(RideRequest, on_delete=models.CASCADE, related_name="feedback")
    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="session_feedback"
    )
    happened = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["ride_request", "rider"], name="sessionfeedback_unique_rider"
            ),
        ]

    def __str__(self) -> str:
        return f"Feedback {self.rider_id} on {self.ride_request_id}: {self.happened}"
