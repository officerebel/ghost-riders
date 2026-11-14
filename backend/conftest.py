"""Shared test helpers."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.services import create_rider
from riders.models import AgeBand, Level, Style, Trick, TrickGoal, TrickGoalStatus
from riders.services import get_profile
from sessions_app.models import CheckIn
from venues.models import Venue

PASSWORD = "a-long-test-password-1"  # noqa: S105 (test-only)


@pytest.fixture
def venue(db) -> Venue:
    return Venue.objects.get(slug="snowworld-zoetermeer")


@pytest.fixture
def other_venue(db) -> Venue:
    return Venue.objects.get(slug="snowworld-landgraaf")


@pytest.fixture
def make_rider(db, venue):
    """Create a rider with a complete profile. Contact link is set so leaks are detectable."""
    counter = {"n": 0}

    def _make(
        name: str | None = None,
        *,
        level: int = Level.INTERMEDIATE,
        styles: list[str] | None = None,
        age_band: str = AgeBand.AGE_25_34,
        contact_link: str | None = None,
        complete: bool = True,
        **user_fields,
    ):
        counter["n"] += 1
        n = counter["n"]
        user = create_rider(
            email=f"rider{n}@example.com", password=PASSWORD, display_name=name or f"Rider {n}"
        )
        for key, value in user_fields.items():
            setattr(user, key, value)
        if user_fields:
            user.save()
        profile = get_profile(user)
        if complete:
            profile.home_venue = venue
            profile.level = level
            profile.styles = styles or [Style.PARK]
            profile.age_band = age_band
        profile.contact_link = contact_link or f"https://wa.me/31600000{n:03d}"
        profile.save()
        return user

    return _make


@pytest.fixture
def make_goal(db):
    def _make(user, trick_name: str | None = None, *, custom: str | None = None, landed=False):
        status = TrickGoalStatus.LANDED if landed else TrickGoalStatus.WORKING_ON
        if trick_name:
            return TrickGoal.objects.create(
                rider=user, trick=Trick.objects.get(name=trick_name), status=status
            )
        return TrickGoal.objects.create(rider=user, custom_name=custom, status=status)

    return _make


@pytest.fixture
def make_checkin(db, venue):
    """Create a check-in that starts ``start_in`` from now and lasts ``minutes``."""

    def _make(user, *, start_in=timedelta(hours=1), minutes=120, venue_=None):
        start = timezone.now().replace(second=0, microsecond=0) + start_in
        return CheckIn.objects.create(
            rider=user,
            venue=venue_ or venue,
            start_at=start,
            end_at=start + timedelta(minutes=minutes),
        )

    return _make


@pytest.fixture
def api(db):
    return APIClient()


@pytest.fixture
def login(api):
    def _login(user):
        client = APIClient()
        client.force_login(user)
        return client

    return _login
