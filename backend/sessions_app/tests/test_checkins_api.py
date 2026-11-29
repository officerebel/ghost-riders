from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from sessions_app import services
from sessions_app.models import CheckIn


@pytest.fixture
def tomorrow(venue):
    return (services.venue_today(venue) + timedelta(days=1)).isoformat()


def payload(date, start="19:00", end="21:00", venue="snowworld-zoetermeer"):
    return {"venue": venue, "date": date, "start_time": start, "end_time": end}


def test_create_checkin_uses_venue_local_time(login, make_rider, tomorrow):
    client = login(make_rider())
    response = client.post("/api/checkins/", payload(tomorrow), format="json")
    assert response.status_code == 201
    assert response.data["start_time"] == "19:00"
    assert response.data["end_time"] == "21:00"


def test_date_window_today_to_14_days(login, make_rider, venue):
    client = login(make_rider())
    today = services.venue_today(venue)
    yesterday = client.post(
        "/api/checkins/", payload((today - timedelta(days=1)).isoformat()), format="json"
    )
    too_far = client.post(
        "/api/checkins/", payload((today + timedelta(days=15)).isoformat()), format="json"
    )
    last_day = client.post(
        "/api/checkins/", payload((today + timedelta(days=14)).isoformat()), format="json"
    )
    assert yesterday.status_code == 400
    assert "date" in yesterday.data["fields"]
    assert too_far.status_code == 400
    assert last_day.status_code == 201


def test_minimum_30_minutes(login, make_rider, tomorrow):
    client = login(make_rider())
    short = client.post("/api/checkins/", payload(tomorrow, "19:00", "19:29"), format="json")
    exact = client.post("/api/checkins/", payload(tomorrow, "19:00", "19:30"), format="json")
    assert short.status_code == 400
    assert "end_time" in short.data["fields"]
    assert exact.status_code == 201


def test_overlapping_checkin_returns_409(login, make_rider, tomorrow):
    client = login(make_rider())
    assert (
        client.post(
            "/api/checkins/", payload(tomorrow, "19:00", "21:00"), format="json"
        ).status_code
        == 201
    )
    clash = client.post("/api/checkins/", payload(tomorrow, "20:00", "22:00"), format="json")
    assert clash.status_code == 409
    assert clash.data["detail"] == "You already have a check-in at this time."
    # Back-to-back is allowed.
    assert (
        client.post(
            "/api/checkins/", payload(tomorrow, "21:00", "22:00"), format="json"
        ).status_code
        == 201
    )


def test_cancelled_checkin_frees_the_slot(login, make_rider, tomorrow):
    client = login(make_rider())
    first = client.post("/api/checkins/", payload(tomorrow), format="json")
    assert client.delete(f"/api/checkins/{first.data['id']}/").status_code == 204
    assert client.post("/api/checkins/", payload(tomorrow), format="json").status_code == 201


def test_incomplete_profile_cannot_check_in(login, make_rider, tomorrow):
    client = login(make_rider(complete=False))
    response = client.post("/api/checkins/", payload(tomorrow), format="json")
    assert response.status_code == 400


def test_cannot_touch_someone_elses_checkin(login, make_rider, make_checkin):
    mine = make_checkin(make_rider())
    intruder = login(make_rider())
    assert intruder.get(f"/api/checkins/{mine.pk}/").status_code == 404
    assert intruder.delete(f"/api/checkins/{mine.pk}/").status_code == 404


def test_timeline_counts_only_and_leaks_no_identities(api, make_rider, make_checkin, venue):
    riders = [make_rider(f"Secret Name {i}") for i in range(3)]
    for rider in riders:
        make_checkin(rider, start_in=timedelta(hours=1), minutes=60)
    today = services.venue_today(venue)
    response = api.get(f"/api/venues/{venue.slug}/timeline/", {"date": today.isoformat()})
    assert response.status_code == 200
    body = response.content.decode()
    assert "Secret Name" not in body
    for rider in riders:
        assert rider.email not in body
    assert set(response.data) == {"venue", "date", "total_riders", "blocks"}
    assert all(set(block) == {"start", "end", "riders"} for block in response.data["blocks"])


def test_timeline_ignores_cancelled_and_hidden_riders(api, make_rider, venue):
    visible = make_rider()
    hidden = make_rider()
    hidden.profile.hidden_pending_review = True
    hidden.profile.save()
    cancelled = make_rider()
    # Tomorrow at 14:00, inside the timeline hours whatever time the test runs.
    zone = ZoneInfo(venue.timezone)
    day = services.venue_today(venue) + timedelta(days=1)
    start = datetime.combine(day, time(14, 0), tzinfo=zone)
    for rider in (visible, hidden, cancelled):
        CheckIn.objects.create(
            rider=rider, venue=venue, start_at=start, end_at=start + timedelta(hours=2)
        )
    CheckIn.objects.filter(rider=cancelled).update(status="cancelled")
    response = api.get(f"/api/venues/{venue.slug}/timeline/", {"date": day.isoformat()})
    assert response.data["total_riders"] == 1
