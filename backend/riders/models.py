from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from riders.validators import validate_https_url


class Level(models.IntegerChoices):
    BEGINNER = 1, "Beginner"
    INTERMEDIATE = 2, "Intermediate"
    ADVANCED = 3, "Advanced"
    EXPERT = 4, "Expert"


class Style(models.TextChoices):
    PARK = "park", "Park"
    RAILS = "rails", "Rails and boxes"
    KICKERS = "kickers", "Kickers"
    CARVING = "carving", "Carving"
    BUTTERS = "butters", "Butters and flatground"


class AgeBand(models.TextChoices):
    AGE_18_24 = "18-24", "18–24"
    AGE_25_34 = "25-34", "25–34"
    AGE_35_44 = "35-44", "35–44"
    AGE_45_PLUS = "45+", "45+"


class RiderProfile(models.Model):
    """How a rider rides (Requirement 2). One per user, created at sign-up."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    home_venue = models.ForeignKey(
        "venues.Venue",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="home_riders",
    )
    level = models.PositiveSmallIntegerField(choices=Level.choices, null=True, blank=True)
    styles = ArrayField(
        models.CharField(max_length=20, choices=Style.choices), default=list, blank=True
    )
    # Only an age range is stored, never a date of birth (Requirement 2.2).
    age_band = models.CharField(max_length=5, choices=AgeBand.choices, blank=True)
    bio = models.CharField(max_length=280, blank=True)
    # Private: only shown to the rider and to their accepted crew (Requirements 2.5, 6.4).
    contact_link = models.URLField(blank=True, validators=[validate_https_url])

    hidden_pending_review = models.BooleanField(default=False)
    safety_tips_seen_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Profile of {self.user.display_name}"

    @property
    def is_complete(self) -> bool:
        """Needed before a rider can check in (Requirement 2.3)."""
        return bool(
            self.home_venue_id is not None
            and self.level is not None
            and self.styles
            and self.age_band
        )


class Trick(models.Model):
    """Catalogue of common tricks, grouped by style (Requirement 3.1)."""

    name = models.CharField(max_length=50, unique=True)
    style = models.CharField(max_length=20, choices=Style.choices)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["style", "sort_order", "name"]

    def __str__(self) -> str:
        return self.name


class TrickGoalStatus(models.TextChoices):
    WORKING_ON = "working_on", "Working on"
    LANDED = "landed", "Landed"


class TrickGoal(models.Model):
    """A trick a rider is working on or has landed (Requirement 3)."""

    MAX_WORKING_ON = 10

    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trick_goals"
    )
    trick = models.ForeignKey(
        Trick, on_delete=models.PROTECT, null=True, blank=True, related_name="goals"
    )
    # NULL (not "") means "catalogue trick", which the check constraint below relies on.
    custom_name = models.CharField(max_length=50, null=True, blank=True)  # noqa: DJ001
    status = models.CharField(
        max_length=20, choices=TrickGoalStatus.choices, default=TrickGoalStatus.WORKING_ON
    )
    landed_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["status", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(trick__isnull=False, custom_name__isnull=True)
                    | Q(trick__isnull=True, custom_name__isnull=False)
                ),
                name="riders_trickgoal_catalogue_xor_custom",
            ),
            models.UniqueConstraint(
                fields=["rider", "trick"],
                condition=Q(trick__isnull=False),
                name="riders_trickgoal_unique_trick",
            ),
            models.UniqueConstraint(
                "rider",
                Lower("custom_name"),
                condition=Q(custom_name__isnull=False),
                name="riders_trickgoal_unique_custom",
            ),
        ]

    def __str__(self) -> str:
        return self.display_name

    @property
    def display_name(self) -> str:
        return self.trick.name if self.trick_id else (self.custom_name or "")
