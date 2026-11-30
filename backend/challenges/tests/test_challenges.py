"""Trick of the month, phase A (task 18.7)."""

from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from challenges import services
from challenges.models import Challenge, ChallengeStatus, ChallengeTrick, Landing
from notifications.models import Notification
from riders.models import Level, Trick, TrickGoal
from riders.services import get_profile
from safety.models import Block
from sessions_app.models import CheckIn, RideRequest

TRICKS = {"beginner": "Nose press", "intermediate": "Boardslide on a box", "advanced": "540"}


@pytest.fixture
def challenge(db) -> Challenge:
    c = Challenge.objects.create(
        month=services.this_month(),
        description="Land it, get your crew to confirm it.",
        status=ChallengeStatus.ACTIVE,
    )
    for group, name in TRICKS.items():
        ChallengeTrick.objects.create(
            challenge=c, level_group=group, trick=Trick.objects.get(name=name)
        )
    return c


@pytest.fixture
def crew(make_rider, make_checkin):
    """Alice and Bob with an accepted ride request whose session has ended."""
    a = make_rider("Alice", level=Level.INTERMEDIATE)
    b = make_rider("Bob", level=Level.ADVANCED)
    past = timezone.now() - timedelta(hours=3)
    a_in = make_checkin(a)
    b_in = make_checkin(b)
    CheckIn.objects.filter(pk__in=[a_in.pk, b_in.pk]).update(
        start_at=past, end_at=past + timedelta(hours=2)
    )
    request = RideRequest.objects.create(
        sender=a,
        receiver=b,
        sender_checkin=a_in,
        receiver_checkin=b_in,
        status="accepted",
        responded_at=past,
    )
    return a, b, request


def join(client, group="intermediate"):
    return client.post("/api/challenges/current/join/", {"level_group": group}, format="json")


def claim(client, request, clip_url=""):
    body = {"ride_request": request.pk, "clip_url": clip_url}
    return client.post("/api/landings/", body, format="json")


def test_no_challenge_gives_204(api):
    assert api.get("/api/challenges/current/").status_code == 204


def test_one_challenge_per_month(challenge):
    with pytest.raises(IntegrityError), transaction.atomic():
        Challenge.objects.create(month=challenge.month, description="Again")


def test_month_must_start_on_day_one(db):
    with pytest.raises(IntegrityError), transaction.atomic():
        Challenge.objects.create(month=services.this_month().replace(day=2), description="x")


def test_public_challenge_shows_tricks_counts_and_safety_note(api, challenge):
    data = api.get("/api/challenges/current/").data
    assert {t["level_group"]: t["trick_name"] for t in data["tricks"]} == TRICKS
    assert data["safety_note"] == services.SAFETY_NOTE
    assert data["joined_count"] == 0
    assert data["my_entry"] is None


def test_draft_challenge_is_not_shown(api, challenge):
    Challenge.objects.filter(pk=challenge.pk).update(status=ChallengeStatus.DRAFT)
    assert api.get("/api/challenges/current/").status_code == 204


def test_join_adds_the_trick_goal_and_allows_another_level(login, make_rider, challenge):
    rider = make_rider(level=Level.BEGINNER)
    client = login(rider)
    response = join(client, "advanced")
    assert response.status_code == 200
    assert response.data["my_entry"]["trick_name"] == "540"
    assert response.data["joined_count"] == 1
    assert TrickGoal.objects.filter(rider=rider, trick__name="540", status="working_on").exists()
    # Joining again with the same group doesn't add a second goal.
    join(client, "advanced")
    assert TrickGoal.objects.filter(rider=rider, trick__name="540").count() == 1


def test_join_respects_the_ten_goal_limit(login, make_rider, make_goal, challenge):
    rider = make_rider()
    for n in range(10):
        make_goal(rider, custom=f"Custom trick {n}")
    response = join(login(rider))
    assert response.status_code == 400
    assert "10" in response.data["detail"]
    assert not rider.challenge_entries.exists()


def test_claim_and_heart_confirm_marks_the_goal_landed_and_gives_a_badge(login, crew, challenge):
    a, b, request = crew
    join(login(a))
    response = claim(login(a), request, "https://instagram.com/p/abc")
    assert response.status_code == 201
    landing_id = response.data["id"]
    note = Notification.objects.get(user=b, kind="landing_claimed")
    assert note.payload == {"landing_id": landing_id, "checkin_id": request.receiver_checkin_id}

    bob_sees = login(b).get("/api/landings/").data
    assert bob_sees == [
        {
            "id": landing_id,
            "ride_request_id": request.pk,
            "is_mine": False,
            "rider_display_name": "Alice",
            "trick_name": "Boardslide on a box",
            "clip_url": "https://instagram.com/p/abc",
            "confirmed": False,
        }
    ]
    assert login(b).post(f"/api/landings/{landing_id}/confirm/").data["confirmed"] is True
    goal = TrickGoal.objects.get(rider=a, trick__name="Boardslide on a box")
    assert goal.status == "landed"
    assert Notification.objects.filter(user=a, kind="landing_confirmed").count() == 1
    assert login(a).get("/api/challenges/badges/").data == [
        {
            "month": challenge.month.isoformat(),
            "label": f"Trick of the month · {challenge.month:%b %Y}",
        }
    ]
    data = login(a).get("/api/challenges/current/").data
    assert data["my_entry"]["landed"] is True
    assert data["landed_count"] == 1


def test_riders_cannot_confirm_their_own_landing(login, crew, challenge):
    a, _, request = crew
    join(login(a))
    landing_id = claim(login(a), request).data["id"]
    response = login(a).post(f"/api/landings/{landing_id}/confirm/")
    assert response.status_code == 400
    assert Landing.objects.get(pk=landing_id).confirmed_at is None
    # The database blocks it too.
    with pytest.raises(IntegrityError), transaction.atomic():
        Landing.objects.filter(pk=landing_id).update(confirmed_by=a, confirmed_at=timezone.now())


def test_only_the_crew_from_that_session_can_confirm(login, make_rider, crew, challenge):
    a, _, request = crew
    join(login(a))
    landing_id = claim(login(a), request).data["id"]
    stranger = make_rider("Stranger")
    assert login(stranger).post(f"/api/landings/{landing_id}/confirm/").status_code == 404
    assert login(stranger).get("/api/landings/").data == []


def test_blocked_crew_member_cannot_confirm(login, crew, challenge):
    a, b, request = crew
    join(login(a))
    landing_id = claim(login(a), request).data["id"]
    Block.objects.create(blocker=a, blocked=b)
    assert login(b).post(f"/api/landings/{landing_id}/confirm/").status_code == 400


def test_claim_needs_an_ended_accepted_session_and_an_entry(login, crew, challenge):
    a, _, request = crew
    assert claim(login(a), request).status_code == 400  # not joined yet
    join(login(a))
    future = timezone.now() + timedelta(hours=1)
    CheckIn.objects.filter(pk__in=[request.sender_checkin_id, request.receiver_checkin_id]).update(
        start_at=future, end_at=future + timedelta(hours=2)
    )
    assert claim(login(a), request).status_code == 400
    assert not Landing.objects.exists()


def test_clip_links_must_be_https(login, crew, challenge):
    a, _, request = crew
    join(login(a))
    response = claim(login(a), request, "http://example.com/clip")
    assert response.status_code == 400
    assert "clip_url" in response.data["fields"]


def test_public_landings_have_no_private_data(api, login, crew, challenge):
    a, b, request = crew
    join(login(a))
    landing_id = claim(login(a), request).data["id"]
    login(b).post(f"/api/landings/{landing_id}/confirm/")
    api.logout()
    rows = api.get("/api/challenges/current/landings/").data
    assert len(rows) == 1
    assert set(rows[0]) == {
        "display_name",
        "is_demo",
        "trick_name",
        "level_group",
        "clip_url",
        "confirmed_at",
    }
    body = str(api.get("/api/challenges/current/landings/").content) + str(
        api.get("/api/challenges/current/").content
    )
    alice, bob = get_profile(a), get_profile(b)
    for private in (a.email, alice.contact_link, bob.contact_link, alice.age_band):
        assert private
        assert private not in body


def test_badges_show_on_crew_and_match_cards(login, make_rider, make_checkin, crew, challenge):
    a, b, request = crew
    join(login(a))
    landing_id = claim(login(a), request).data["id"]
    label = f"Trick of the month · {challenge.month:%b %Y}"
    crew_before = login(b).get(f"/api/checkins/{request.receiver_checkin_id}/crew/").data
    assert crew_before[0]["badges"] == []
    login(b).post(f"/api/landings/{landing_id}/confirm/")
    crew_after = login(b).get(f"/api/checkins/{request.receiver_checkin_id}/crew/").data
    assert crew_after[0]["badges"] == [label]
    # Alice also shows the badge to new matches.
    future_a = make_checkin(a, start_in=timedelta(days=2))
    other = make_rider("Chris")
    mine = make_checkin(other, start_in=timedelta(days=2))
    matches = login(other).get(f"/api/checkins/{mine.pk}/matches/").data
    alice = next(m for m in matches if m["checkin_id"] == future_a.pk)
    assert alice["badges"] == [label]
