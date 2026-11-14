from notifications.services import notify


def test_list_and_mark_read_only_touches_own(login, make_rider):
    a, b = make_rider(), make_rider()
    n1 = notify(a, "ride_request", {"ride_request_id": 1})
    notify(a, "ride_request", {"ride_request_id": 2})
    other = notify(b, "ride_request", {"ride_request_id": 3})

    client = login(a)
    data = client.get("/api/notifications/").data
    assert data["unread_count"] == 2
    assert {n["id"] for n in data["results"]} == {n1.pk, n1.pk + 1}

    client.post("/api/notifications/read/", {"ids": [n1.pk, other.pk]}, format="json")
    assert client.get("/api/notifications/").data["unread_count"] == 1
    other.refresh_from_db()
    assert other.read_at is None

    client.post("/api/notifications/read/", {}, format="json")
    assert client.get("/api/notifications/").data["unread_count"] == 0
