from django.conf import settings
from django.db import models
from django.db.models import F, Q

from riders.models import Trick
from riders.validators import validate_https_url


class LevelGroup(models.TextChoices):
    """Level 1 is beginner, level 2 intermediate, levels 3 and 4 advanced."""

    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced and expert"


class ChallengeStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    CLOSED = "closed", "Closed"


class Challenge(models.Model):
    """One trick challenge per month (Requirement 11.1, 11.2)."""

    month = models.DateField(unique=True, help_text="The first day of the month.")
    description = models.CharField(max_length=280)
    prize_text = models.CharField(max_length=200, blank=True)
    status = models.CharField(
        max_length=10, choices=ChallengeStatus.choices, default=ChallengeStatus.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-month"]
        constraints = [
            models.CheckConstraint(
                condition=Q(month__day=1), name="challenge_month_starts_on_day_1"
            ),
        ]

    def __str__(self) -> str:
        return f"Trick of the month {self.month:%B %Y}"


class ChallengeTrick(models.Model):
    """The trick for one level group in a challenge."""

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="tricks")
    level_group = models.CharField(max_length=20, choices=LevelGroup.choices)
    trick = models.ForeignKey(Trick, on_delete=models.PROTECT, related_name="challenges")

    class Meta:
        ordering = ["challenge", "level_group"]
        constraints = [
            models.UniqueConstraint(
                fields=["challenge", "level_group"], name="challengetrick_one_per_group"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.get_level_group_display()}: {self.trick.name}"


class ChallengeEntry(models.Model):
    """A rider taking part in a challenge, with the trick they picked (11.3, 11.4)."""

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="entries")
    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="challenge_entries"
    )
    challenge_trick = models.ForeignKey(
        ChallengeTrick, on_delete=models.CASCADE, related_name="entries"
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["joined_at"]
        constraints = [
            models.UniqueConstraint(fields=["challenge", "rider"], name="challengeentry_once"),
        ]

    def __str__(self) -> str:
        return f"{self.rider_id} in {self.challenge}"


class Landing(models.Model):
    """A claimed landing in a crew session, confirmed by the other rider (11.5, 11.6)."""

    entry = models.ForeignKey(ChallengeEntry, on_delete=models.CASCADE, related_name="landings")
    # Copied from the entry so the database can block confirming your own landing.
    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="landings"
    )
    ride_request = models.ForeignKey(
        "sessions_app.RideRequest", on_delete=models.CASCADE, related_name="landings"
    )
    clip_url = models.URLField(blank=True, validators=[validate_https_url])
    claimed_at = models.DateTimeField(auto_now_add=True)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="landings_confirmed",
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-claimed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["entry", "ride_request"], name="landing_once_per_session"
            ),
            models.CheckConstraint(
                condition=Q(confirmed_by__isnull=True) | ~Q(confirmed_by=F("rider")),
                name="landing_not_self_confirmed",
            ),
        ]

    def __str__(self) -> str:
        state = "confirmed" if self.confirmed_at else "claimed"
        return f"Landing by {self.rider_id} ({state})"
