from datetime import time, timedelta

from notifications.models import Notification
from safety.models import Block


def test_matches_are_ranked_and_exclude_self_blocked_and_short_overlap(
    login, make_rider, make_checkin, make_goal, other_venue
):
    me = make_rider(styles=["park", "rails"])
    make_goal(me, "Backside 360")
    mine = make_checkin(me)

    best = make_rider("Best", styles=["park", "rails"])
    make_goal(best, "Backside 360")
    make_checkin(best)
    ok = make_rider("Ok", level=4, styles=["carving"], age_band="45+")
    make_checkin(ok)
    blocked = make_rider("Blocked")
    make_checkin(blocked)
    Block.objects.create(blocker=blocked, blocked=me)
    short = make_rider("Short")
    make_checkin(short, start_in=timedelta(hours=2, minutes=40), minutes=60)  # 20 min overlap
    elsewhere = make_rider("Elsewhere")
    make_checkin(elsewhere, venue_=other_venue)

    response = login(me).get(f"/api/checkins/{mine.pk}/matches/")
    assert response.status_code == 200
    names = [m["display_name"] for m in response.data]
    assert names == ["Best", "Ok"]
    assert response.data[0]["score"] > response.data[1]["score"]
    assert "Also working on Backside 360" in response.data[0]["reasons"]


def test_hidden_riders_are_not_matched(login, make_rider, make_checkin):
    me = make_rider()
    mine = make_checkin(me)
    hidden = make_rider()
    hidden.profile.hidden_pending_review = True
    hidden.profile.save()
    make_checkin(hidden)
    assert login(me).get(f"/api/checkins/{mine.pk}/matches/").data == []


def test_matches_only_for_own_checkin(login, make_rider, make_checkin):
    theirs = make_checkin(make_rider())
    assert login(make_rider()).get(f"/api/checkins/{theirs.pk}/matches/").status_code == 404


def test_new_checkin_notifies_existing_matches_once_per_hour(login, make_rider, venue):
    from sessions_app import services

    # Fixed clock times tomorrow, so the test doesn't depend on when it runs.
    tomorrow = services.venue_today(venue) + timedelta(days=1)
    existing = make_rider()
    their_checkin = services.create_checkin(
        existing, venue=venue, day=tomorrow, start=time(12, 0), end=time(15, 0)
    )
    for _ in range(2):
        newcomer = make_rider()
        services.create_checkin(
            newcomer, venue=venue, day=tomorrow, start=time(12, 0), end=time(13, 0)
        )
    notes = Notification.objects.filter(user=existing, kind="new_match")
    assert notes.count() == 1
    assert notes.get().payload == {"checkin_id": their_checkin.pk, "venue": venue.slug}
