from datetime import timedelta

from django.core.management import call_command
from django.utils import timezone

from accounts.models import User
from conftest import PASSWORD
from notifications.models import Notification
from riders.models import RiderProfile, TrickGoal
from safety.models import Block, Report
from sessions_app.models import CheckIn, RideRequest


def test_export_contains_own_data_and_no_other_contact_links(
    login, make_rider, make_checkin, make_goal
):
    me = make_rider(contact_link="https://wa.me/31612340000")
    other = make_rider(contact_link="https://t.me/other_private")
    make_goal(me, "Ollie")
    mine, theirs = make_checkin(me), make_checkin(other)
    login(me).post(
        "/api/ride-requests/",
        {"sender_checkin": mine.pk, "receiver_checkin": theirs.pk, "safety_tips_accepted": True},
        format="json",
    )
    response = login(me).get("/api/me/export/")
    assert response.status_code == 200
    assert "attachment" in response["Content-Disposition"]
    data = response.json()
    assert data["account"]["email"] == me.email
    assert data["profile"]["contact_link"] == "https://wa.me/31612340000"
    assert [g["name"] for g in data["trick_goals"]] == ["Ollie"]
    assert len(data["checkins"]) == 1
    assert data["ride_requests"][0]["direction"] == "sent"
    assert "other_private" not in response.content.decode()
    assert other.email not in response.content.decode()


def test_delete_needs_password(login, make_rider):
    me = make_rider()
    client = login(me)
    assert client.delete("/api/me/", {"password": "wrong"}, format="json").status_code == 400
    assert client.delete("/api/me/", {}, format="json").status_code == 400
    me.refresh_from_db()
    assert me.deleted_at is None


def test_delete_removes_data_anonymises_and_notifies_crew(
    login, make_rider, make_checkin, make_goal
):
    me = make_rider("Real Name")
    friend = make_rider()
    make_goal(me, "Ollie")
    mine, theirs = make_checkin(me), make_checkin(friend)
    rid = (
        login(me)
        .post(
            "/api/ride-requests/",
            {
                "sender_checkin": mine.pk,
                "receiver_checkin": theirs.pk,
                "safety_tips_accepted": True,
            },
            format="json",
        )
        .data["id"]
    )
    login(friend).post(f"/api/ride-requests/{rid}/accept/")
    Block.objects.create(blocker=friend, blocked=me)
    Report.objects.create(reporter=me, reported=friend, reason="other")

    client = login(me)
    assert client.delete("/api/me/", {"password": PASSWORD}, format="json").status_code == 204

    me.refresh_from_db()
    assert me.display_name == "Deleted rider"
    assert "deleted.invalid" in me.email
    assert not me.is_active and me.deleted_at is not None
    assert not me.has_usable_password()
    assert not RiderProfile.objects.filter(user=me).exists()
    assert not TrickGoal.objects.filter(rider=me).exists()
    assert not CheckIn.objects.filter(rider=me).exists()
    assert not RideRequest.objects.filter(pk=rid).exists()
    assert not Block.objects.filter(blocked=me).exists()
    assert Report.objects.get(reported=friend).reporter is None
    assert Notification.objects.filter(user=friend, kind="checkin_cancelled").exists()
    assert client.get("/api/me/").status_code == 403


def test_purge_after_30_days_except_open_reports(login, make_rider):
    gone = make_rider()
    kept = make_rider()
    Report.objects.create(reporter=make_rider(), reported=kept, reason="harassment")
    for user in (gone, kept):
        login(user).delete("/api/me/", {"password": PASSWORD}, format="json")

    call_command("purge_deleted_accounts")
    assert User.objects.filter(pk__in=[gone.pk, kept.pk]).count() == 2

    User.objects.filter(pk__in=[gone.pk, kept.pk]).update(
        deleted_at=timezone.now() - timedelta(days=31)
    )
    call_command("purge_deleted_accounts")
    assert not User.objects.filter(pk=gone.pk).exists()
    assert User.objects.filter(pk=kept.pk).exists()

    Report.objects.filter(reported=kept).update(status="resolved")
    call_command("purge_deleted_accounts")
    assert not User.objects.filter(pk=kept.pk).exists()
