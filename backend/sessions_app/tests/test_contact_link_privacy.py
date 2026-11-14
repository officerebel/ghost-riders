"""Task 9.5: contact links never appear outside the rider's own profile and their accepted
crew (Requirements 2.5, 6.4). Do not skip these tests."""

from notifications.models import Notification

LINK_A = "https://wa.me/31699999991"
LINK_B = "https://t.me/secret_rider_b"


def send(client, mine, theirs):
    return client.post(
        "/api/ride-requests/",
        {"sender_checkin": mine.pk, "receiver_checkin": theirs.pk, "safety_tips_accepted": True},
        format="json",
    )


def assert_no_links(response):
    body = response.content.decode()
    assert LINK_A not in body
    assert LINK_B not in body
    assert "contact_link" not in body


def test_contact_link_never_leaks_before_accept(login, make_rider, make_checkin):
    a = make_rider(contact_link=LINK_A)
    b = make_rider(contact_link=LINK_B)
    a_in, b_in = make_checkin(a), make_checkin(b)
    ca, cb = login(a), login(b)

    assert_no_links(ca.get(f"/api/checkins/{a_in.pk}/matches/"))
    assert_no_links(cb.get(f"/api/checkins/{b_in.pk}/matches/"))

    sent = send(ca, a_in, b_in)
    assert_no_links(sent)
    rid = sent.data["id"]
    for client in (ca, cb):
        assert_no_links(client.get("/api/ride-requests/"))
        assert_no_links(client.get(f"/api/ride-requests/{rid}/"))
        assert_no_links(client.get("/api/notifications/"))
    assert_no_links(ca.get(f"/api/checkins/{a_in.pk}/crew/"))

    # Declined: still nothing.
    assert_no_links(cb.post(f"/api/ride-requests/{rid}/decline/"))
    assert_no_links(ca.get(f"/api/checkins/{a_in.pk}/crew/"))
    assert_no_links(cb.get(f"/api/checkins/{b_in.pk}/crew/"))


def test_own_profile_shows_own_link_only(login, make_rider):
    a = make_rider(contact_link=LINK_A)
    make_rider(contact_link=LINK_B)
    body = login(a).get("/api/profile/").content.decode()
    assert LINK_A in body
    assert LINK_B not in body
    me = login(a).get("/api/me/").content.decode()
    assert LINK_A not in me


def test_accepted_crew_sees_the_other_link_but_not_after_a_block(login, make_rider, make_checkin):
    from safety.models import Block

    a = make_rider(contact_link=LINK_A)
    b = make_rider(contact_link=LINK_B)
    a_in, b_in = make_checkin(a), make_checkin(b)
    rid = send(login(a), a_in, b_in).data["id"]
    accepted = login(b).post(f"/api/ride-requests/{rid}/accept/")
    assert_no_links(accepted)
    crew = login(a).get(f"/api/checkins/{a_in.pk}/crew/").content.decode()
    assert LINK_B in crew
    assert LINK_A not in crew

    Block.objects.create(blocker=b, blocked=a)
    assert LINK_B not in login(a).get(f"/api/checkins/{a_in.pk}/crew/").content.decode()


def test_notification_payloads_hold_ids_only(login, make_rider, make_checkin):
    a = make_rider(contact_link=LINK_A)
    b = make_rider(contact_link=LINK_B)
    a_in, b_in = make_checkin(a), make_checkin(b)
    rid = send(login(a), a_in, b_in).data["id"]
    login(b).post(f"/api/ride-requests/{rid}/accept/")
    for note in Notification.objects.all():
        for value in note.payload.values():
            assert isinstance(value, int | str)
            assert "http" not in str(value)
