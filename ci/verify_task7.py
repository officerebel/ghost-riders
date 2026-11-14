"""Verification for task 7 (check-ins and the public venue timeline)."""

import json
import os
import sys
from datetime import timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

from django.db import IntegrityError, transaction  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402
from django.utils import timezone  # noqa: E402

from accounts.models import User  # noqa: E402
from sessions_app.models import CheckIn  # noqa: E402
from venues.models import Venue  # noqa: E402

setup_test_environment()
AMS = ZoneInfo("Europe/Amsterdam")
TODAY = timezone.now().astimezone(AMS).date()
D1 = (TODAY + timedelta(days=1)).isoformat()
ZM = "snowworld-zoetermeer"


def check(cond, label, resp=None):
    if not cond:
        detail = f" -> {resp.status_code} {resp.content[:400]!r}" if resp is not None else ""
        raise SystemExit(f"FAILED: {label}{detail}")
    print(f"OK  {label}")


def rider(email, name, complete=True):
    c = Client()
    r = c.post(
        "/api/auth/signup/",
        {
            "email": email,
            "password": "night-session-2026",
            "display_name": name,
            "adult_confirmed": True,
            "terms_accepted": True,
        },
        content_type="application/json",
    )
    assert r.status_code == 201, r.content
    if complete:
        r = c.patch(
            "/api/profile/",
            {"home_venue": ZM, "level": 2, "styles": ["park"], "age_band": "25-34"},
            content_type="application/json",
        )
        assert r.status_code == 200 and r.json()["is_complete"], r.content
    return c, User.objects.get(email=email)


def post(c, data):
    return c.post("/api/checkins/", data, content_type="application/json")


def slot(day=D1, start="19:00", end="21:00", venue=ZM):
    return {"venue": venue, "date": day, "start_time": start, "end_time": end}


anon = Client()
check(anon.get("/api/checkins/").status_code in (401, 403), "check-ins require login")

inc, _ = rider("incomplete@example.com", "Incomplete", complete=False)
r = post(inc, slot())
check(r.status_code == 400 and "profile" in r.json()["detail"], "incomplete profile can't check in (2.3)", r)

a, user_a = rider("a@example.com", "Rider A")
r = post(a, slot())
body = r.json()
check(
    r.status_code == 201
    and body["date"] == D1
    and body["start_time"] == "19:00"
    and body["end_time"] == "21:00"
    and body["venue"]["slug"] == ZM
    and body["status"] == "active",
    "create check-in (4.1)",
    r,
)
first_id = body["id"]
stored = CheckIn.objects.get(pk=first_id)
check(
    stored.start_at.astimezone(AMS).strftime("%Y-%m-%d %H:%M") == f"{D1} 19:00",
    "local time stored in venue time zone",
)

r = post(a, slot(day=(TODAY - timedelta(days=1)).isoformat()))
check(r.status_code == 400 and "date" in r.json()["fields"], "yesterday rejected (4.2)", r)
r = post(a, slot(day=(TODAY + timedelta(days=15)).isoformat()))
check(r.status_code == 400 and "date" in r.json()["fields"], "15 days ahead rejected (4.2)", r)
r = post(a, slot(day=(TODAY + timedelta(days=14)).isoformat()))
check(r.status_code == 201, "14 days ahead accepted (4.2)", r)

r = post(a, slot(start="10:00", end="10:20"))
check(r.status_code == 400 and "end_time" in r.json()["fields"], "20 minutes rejected (4.3)", r)
r = post(a, slot(start="12:00", end="11:00"))
check(r.status_code == 400 and "end_time" in r.json()["fields"], "end before start rejected", r)
r = post(a, slot(start="10:00", end="10:30"))
check(r.status_code == 201, "exactly 30 minutes accepted", r)
r = post(a, slot(start="25:00", end="26:00"))
check(r.status_code == 400 and "start_time" in r.json()["fields"], "invalid time rejected", r)
r = post(a, slot(venue="nowhere"))
check(r.status_code == 400 and "venue" in r.json()["fields"], "unknown venue rejected", r)

r = post(a, slot(start="20:00", end="22:00"))
check(
    r.status_code == 409 and r.json()["detail"] == "You already have a check-in at this time.",
    "overlapping check-in returns 409 (4.4)",
    r,
)
r = post(a, slot(start="20:00", end="22:00", venue="snowworld-landgraaf"))
check(r.status_code == 409, "overlap also blocked across venues", r)
r = post(a, slot(start="21:00", end="22:00"))
check(r.status_code == 201, "back-to-back check-in allowed", r)
adjacent_id = r.json()["id"]

# Database-level guarantee, e.g. two requests at the same moment.
other = CheckIn.objects.get(pk=first_id)
try:
    with transaction.atomic():
        CheckIn.objects.create(
            rider=user_a,
            venue=other.venue,
            start_at=other.start_at + timedelta(minutes=15),
            end_at=other.end_at,
        )
    check(False, "database blocks overlap")
except IntegrityError:
    check(True, "database exclusion constraint blocks overlap")

# Edit (4.5)
r = a.patch(f"/api/checkins/{first_id}/", {"end_time": "21:30"}, content_type="application/json")
check(r.status_code == 409, "edit into an overlap returns 409", r)
r = a.patch(
    f"/api/checkins/{first_id}/",
    {"start_time": "18:00", "end_time": "20:30"},
    content_type="application/json",
)
check(
    r.status_code == 200 and r.json()["start_time"] == "18:00" and r.json()["end_time"] == "20:30",
    "edit own check-in (4.5)",
    r,
)

# Cancel (4.5) frees the slot.
r = a.delete(f"/api/checkins/{adjacent_id}/")
check(r.status_code == 204, "cancel own check-in", r)
check(CheckIn.objects.get(pk=adjacent_id).status == "cancelled", "cancel keeps the row as cancelled")
r = a.delete(f"/api/checkins/{adjacent_id}/")
check(r.status_code == 400, "can't cancel twice", r)
r = post(a, slot(start="21:00", end="22:00"))
check(r.status_code == 201, "cancelled slot can be used again", r)

# Ended check-ins disappear (4.6).
venue = Venue.objects.get(slug=ZM)
now = timezone.now()
past = CheckIn.objects.create(
    rider=user_a, venue=venue, start_at=now - timedelta(hours=3), end_at=now - timedelta(hours=2)
)
listed = [c["id"] for c in a.get("/api/checkins/").json()]
check(past.pk not in listed and adjacent_id not in listed, "list hides ended and cancelled (4.6)")
check(first_id in listed, "list shows upcoming")
r = a.patch(f"/api/checkins/{past.pk}/", {"end_time": "23:00"}, content_type="application/json")
check(r.status_code == 400, "ended check-in can't be edited", r)

# Isolation
b, user_b = rider("b@example.com", "Rider B")
check(b.get("/api/checkins/").json() == [], "other rider sees none of A's check-ins")
check(b.get(f"/api/checkins/{first_id}/").status_code == 404, "other rider can't read A's check-in")
r = b.patch(f"/api/checkins/{first_id}/", {"end_time": "22:00"}, content_type="application/json")
check(r.status_code == 404, "other rider can't edit A's check-in", r)
check(b.delete(f"/api/checkins/{first_id}/").status_code == 404, "other rider can't cancel A's check-in")
r = post(b, slot(start="19:00", end="21:00"))
check(r.status_code == 201, "other riders can check in at the same time", r)

# Public timeline (4.7)
c, user_c = rider("hidden@example.com", "Hidden Rider")
post(c, slot(start="19:00", end="20:00"))
user_c.profile.hidden_pending_review = True
user_c.profile.save()

r = anon.get(f"/api/venues/{ZM}/timeline/?date={D1}")
tl = r.json()
blocks = {b_["start"]: b_["riders"] for b_ in tl["blocks"]}
check(r.status_code == 200 and len(tl["blocks"]) == 16, "timeline has 16 hourly blocks 08-24", r)
# A: 10:00-10:30, 18:00-20:30, 21:00-22:00. B: 19:00-21:00. C hidden.
check(blocks["10:00"] == 1, f"10:00 block counts 1 ({blocks['10:00']})")
check(blocks["18:00"] == 1 and blocks["19:00"] == 2 and blocks["20:00"] == 2, "evening blocks counted")
check(blocks["21:00"] == 1 and blocks["22:00"] == 0, "late blocks counted")
check(tl["total_riders"] == 2, "total counts distinct riders and skips hidden ones")
text = json.dumps(tl).lower()
leaks = [s for s in ["rider a", "rider b", "hidden", "@example"] if s in text]
check(
    set(tl) == {"venue", "date", "total_riders", "blocks"}
    and all(set(b_) == {"start", "end", "riders"} for b_ in tl["blocks"])
    and not leaks,
    "timeline contains counts only, no identities",
)
check(tl["blocks"][-1]["end"] == "24:00", "last block ends at 24:00")

r = anon.get(f"/api/venues/{ZM}/timeline/")
check(r.status_code == 200 and r.json()["date"] == TODAY.isoformat(), "timeline defaults to today", r)
r = anon.get(f"/api/venues/{ZM}/timeline/?date={(TODAY + timedelta(days=20)).isoformat()}")
check(r.status_code == 400, "timeline date outside window rejected", r)
r = anon.get(f"/api/venues/{ZM}/timeline/?date=notadate")
check(r.status_code == 400, "timeline bad date rejected", r)
check(anon.get("/api/venues/nowhere/timeline/").status_code == 404, "unknown venue timeline 404")

print("ALL TASK 7 CHECKS PASSED")
