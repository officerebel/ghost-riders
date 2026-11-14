from riders.models import RiderProfile
from safety.models import Report
from safety.services import resolve_reports
from sessions_app.models import RideRequest


def report(client, rider, reason="harassment"):
    return client.post("/api/reports/", {"rider": rider.pk, "reason": reason}, format="json")


def test_three_distinct_reporters_hide_the_rider(login, make_rider):
    target = make_rider()
    first = login(make_rider())
    report(first, target)
    report(first, target, "unsafe")  # same reporter twice counts once
    report(login(make_rider()), target)
    assert not RiderProfile.objects.get(user=target).hidden_pending_review
    assert report(login(make_rider()), target).status_code == 201
    assert RiderProfile.objects.get(user=target).hidden_pending_review


def test_resolved_reports_do_not_count(login, make_rider):
    target = make_rider()
    for _ in range(2):
        report(login(make_rider()), target)
    resolve_reports(Report.objects.all())
    report(login(make_rider()), target)
    assert not RiderProfile.objects.get(user=target).hidden_pending_review


def test_cannot_report_or_block_yourself(login, make_rider):
    me = make_rider()
    assert report(login(me), me).status_code == 400
    assert login(me).post("/api/blocks/", {"rider": me.pk}, format="json").status_code == 400


def test_block_hides_both_ways_and_cancels_pending(login, make_rider, make_checkin):
    a, b = make_rider(), make_rider()
    a_in, b_in = make_checkin(a), make_checkin(b)
    rid = (
        login(a)
        .post(
            "/api/ride-requests/",
            {"sender_checkin": a_in.pk, "receiver_checkin": b_in.pk, "safety_tips_accepted": True},
            format="json",
        )
        .data["id"]
    )

    blocked = login(b).post("/api/blocks/", {"rider": a.pk}, format="json")
    assert blocked.status_code == 201
    assert RideRequest.objects.get(pk=rid).status == "cancelled"
    assert login(a).get(f"/api/checkins/{a_in.pk}/matches/").data == []
    assert login(b).get(f"/api/checkins/{b_in.pk}/matches/").data == []
    again = login(a).post(
        "/api/ride-requests/",
        {"sender_checkin": a_in.pk, "receiver_checkin": b_in.pk},
        format="json",
    )
    assert again.status_code == 400

    # Block list and unblock.
    blocks = login(b).get("/api/blocks/").data
    assert [x["rider"] for x in blocks] == [a.pk]
    assert login(a).delete(f"/api/blocks/{blocks[0]['id']}/").status_code == 404
    assert login(b).delete(f"/api/blocks/{blocks[0]['id']}/").status_code == 204
    assert len(login(a).get(f"/api/checkins/{a_in.pk}/matches/").data) == 1


def test_blocking_twice_is_fine(login, make_rider):
    a, b = make_rider(), make_rider()
    client = login(a)
    assert client.post("/api/blocks/", {"rider": b.pk}, format="json").status_code == 201
    assert client.post("/api/blocks/", {"rider": b.pk}, format="json").status_code == 201
    assert len(client.get("/api/blocks/").data) == 1
