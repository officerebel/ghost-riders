from datetime import time, timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from notifications.models import Notification
from sessions_app import services
from sessions_app.models import CheckIn, RideRequest


@pytest.fixture
def pair(make_rider, make_checkin):
    a = make_rider("Alice", contact_link="https://wa.me/31611111111")
    b = make_rider("Bob", contact_link="https://instagram.com/bob_secret")
    return a, make_checkin(a), b, make_checkin(b)


def send(client, mine, theirs, **extra):
    body = {"sender_checkin": mine.pk, "receiver_checkin": theirs.pk, "safety_tips_accepted": True}
    return client.post("/api/ride-requests/", {**body, **extra}, format="json")


def test_full_flow_shares_contact_links_only_after_accept(login, pair):
    a, a_in, b, b_in = pair
    ca, cb = login(a), login(b)

    sent = send(ca, a_in, b_in, message="Park laps at 19:30?")
    assert sent.status_code == 201
    rid = sent.data["id"]
    assert ca.get(f"/api/checkins/{a_in.pk}/crew/").data == []

    incoming = cb.get("/api/ride-requests/", {"box": "incoming"}).data
    assert [r["id"] for r in incoming] == [rid]
    assert incoming[0]["message"] == "Park laps at 19:30?"

    assert cb.post(f"/api/ride-requests/{rid}/accept/").data["status"] == "accepted"
    crew_a = ca.get(f"/api/checkins/{a_in.pk}/crew/").data
    crew_b = cb.get(f"/api/checkins/{b_in.pk}/crew/").data
    assert [m["contact_link"] for m in crew_a] == ["https://instagram.com/bob_secret"]
    assert [m["contact_link"] for m in crew_b] == ["https://wa.me/31611111111"]
    assert Notification.objects.filter(user=a, kind="request_accepted").exists()


def test_safety_tips_needed_before_first_request(login, pair):
    a, a_in, _, b_in = pair
    response = send(login(a), a_in, b_in, safety_tips_accepted=False)
    assert response.status_code == 400
    a.profile.refresh_from_db()
    assert a.profile.safety_tips_seen_at is None


def test_decline_shows_not_this_time_and_sends_no_notification(login, pair):
    a, a_in, b, b_in = pair
    rid = send(login(a), a_in, b_in).data["id"]
    login(b).post(f"/api/ride-requests/{rid}/decline/")
    outgoing = login(a).get("/api/ride-requests/", {"box": "outgoing"}).data
    assert outgoing[0]["status"] == "not_this_time"
    assert not Notification.objects.filter(user=a).exclude(kind="new_match").exists()
    # Can't push again for the same session.
    assert send(login(a), a_in, b_in).status_code == 409


def test_only_receiver_accepts_and_only_sender_withdraws(login, pair):
    a, a_in, b, b_in = pair
    rid = send(login(a), a_in, b_in).data["id"]
    assert login(a).post(f"/api/ride-requests/{rid}/accept/").status_code == 400
    assert login(b).post(f"/api/ride-requests/{rid}/withdraw/").status_code == 400
    assert login(a).post(f"/api/ride-requests/{rid}/withdraw/").data["status"] == "cancelled"
    # A withdrawn request can be sent again.
    assert send(login(a), a_in, b_in).status_code == 201


def test_duplicate_or_reverse_open_request_is_409(login, pair):
    a, a_in, b, b_in = pair
    assert send(login(a), a_in, b_in).status_code == 201
    assert send(login(a), a_in, b_in).status_code == 409
    assert send(login(b), b_in, a_in).status_code == 409


def test_request_must_be_a_valid_match(login, make_rider, make_checkin, other_venue):
    a = make_rider()
    a_in = make_checkin(a)
    far = make_checkin(make_rider(), venue_=other_venue)
    assert send(login(a), a_in, far).status_code == 400
    # And not from someone else's check-in.
    b = make_rider()
    b_in = make_checkin(b)
    assert send(login(make_rider()), b_in, a_in).status_code == 404


def test_daily_limit_of_20(login, make_rider, make_checkin):
    me = make_rider()
    mine = make_checkin(me)
    client = login(me)
    for _ in range(20):
        assert send(client, mine, make_checkin(make_rider())).status_code == 201
    assert send(client, mine, make_checkin(make_rider())).status_code == 429
    RideRequest.objects.filter(sender=me).update(created_at=timezone.now() - timedelta(hours=25))
    assert send(client, mine, make_checkin(make_rider())).status_code == 201


def test_cancel_checkin_cancels_requests_and_notifies_crew(login, pair, make_rider, make_checkin):
    a, a_in, b, b_in = pair
    c = make_rider()
    c_in = make_checkin(c)
    accepted = send(login(a), a_in, b_in).data["id"]
    login(b).post(f"/api/ride-requests/{accepted}/accept/")
    pending = send(login(c), c_in, a_in).data["id"]

    assert login(a).delete(f"/api/checkins/{a_in.pk}/").status_code == 204
    assert set(
        RideRequest.objects.filter(pk__in=[accepted, pending]).values_list("status", flat=True)
    ) == {"cancelled"}
    assert Notification.objects.filter(user=b, kind="checkin_cancelled").count() == 1
    assert login(b).get(f"/api/checkins/{b_in.pk}/crew/").data == []


def test_editing_checkin_away_cancels_broken_requests(login, pair, venue):
    a, a_in, b, b_in = pair
    rid = send(login(a), a_in, b_in).data["id"]
    login(b).post(f"/api/ride-requests/{rid}/accept/")
    # The next day at noon never overlaps Bob's check-in, whenever the test runs.
    local_day = a_in.start_at.astimezone(__import__("zoneinfo").ZoneInfo(venue.timezone)).date()
    services.update_checkin(
        a_in,
        venue=venue,
        day=local_day + timedelta(days=1),
        start=time(12, 0),
        end=time(13, 0),
    )
    assert RideRequest.objects.get(pk=rid).status == "cancelled"
    assert Notification.objects.filter(user=b, kind="checkin_cancelled").exists()


def test_ended_session_asks_for_feedback_once_and_marks_landed(login, pair, make_goal):
    a, a_in, b, b_in = pair
    rid = send(login(a), a_in, b_in).data["id"]
    login(b).post(f"/api/ride-requests/{rid}/accept/")
    goal = make_goal(a, "Backside 360")

    # Too early for feedback.
    early = login(a).post(f"/api/ride-requests/{rid}/feedback/", {"happened": True}, format="json")
    assert early.status_code == 400

    past = timezone.now() - timedelta(hours=3)
    CheckIn.objects.filter(pk__in=[a_in.pk, b_in.pk]).update(
        start_at=past, end_at=past + timedelta(hours=2)
    )
    call_command("notify_ended_sessions")
    call_command("notify_ended_sessions")
    assert Notification.objects.filter(kind="session_feedback").count() == 2

    response = login(a).post(
        f"/api/ride-requests/{rid}/feedback/",
        {"happened": True, "landed_trick_goals": [goal.pk]},
        format="json",
    )
    assert response.status_code == 200
    crew = login(a).get(f"/api/checkins/{a_in.pk}/crew/").data
    assert crew[0]["session_ended"] is True
    assert crew[0]["feedback_given"] is True
    assert login(b).get(f"/api/checkins/{b_in.pk}/crew/").data[0]["feedback_given"] is False
    goal.refresh_from_db()
    assert goal.status == "landed"
    assert goal.landed_at is not None
