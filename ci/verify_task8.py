"""Verification for task 8 (matching and notifications)."""

import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402
from django.utils import timezone  # noqa: E402
from hypothesis import given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

from accounts.models import User  # noqa: E402
from notifications.models import Notification  # noqa: E402
from riders.models import Trick  # noqa: E402
from sessions_app.matching import (  # noqa: E402
    RiderSnapshot,
    overlap,
    score_match,
    trick_key,
    weights_from_settings,
)
from sessions_app.models import CheckIn  # noqa: E402
from venues.models import Venue  # noqa: E402

setup_test_environment()
AMS = ZoneInfo("Europe/Amsterdam")
D1 = (timezone.now().astimezone(AMS).date() + timedelta(days=1)).isoformat()
ZM, LG = "snowworld-zoetermeer", "snowworld-landgraaf"


def check(cond, label, resp=None):
    if not cond:
        detail = f" -> {resp.status_code} {resp.content[:500]!r}" if resp is not None else ""
        raise SystemExit(f"FAILED: {label}{detail}")
    print(f"OK  {label}")


# ---------------------------------------------------------------- pure functions
W = weights_from_settings()
check(W.total == 100, f"weights add up to 100 ({W.total})")

t = datetime(2026, 12, 1, 19, 0, tzinfo=AMS)
check(overlap(t, t + timedelta(hours=2), t + timedelta(hours=1), t + timedelta(hours=3))
      == timedelta(hours=1), "overlap of partly overlapping ranges")
check(overlap(t, t + timedelta(hours=1), t + timedelta(hours=1), t + timedelta(hours=2))
      == timedelta(0), "touching ranges don't overlap")

k360 = trick_key(1, None)
same = RiderSnapshot(2, frozenset({"park", "rails"}), "25-34", {k360: "Backside 360"})
r = score_match(same, same)
check(r.score == 80, f"identical riders with 1 shared trick score 80 ({r.score})")
check(r.reasons[0] == "Same level" and "Also working on Backside 360" in r.reasons,
      f"reasons strongest first {r.reasons}")
two = {k360: "Backside 360", trick_key(None, "Wildcat"): "Wildcat"}
a2 = RiderSnapshot(2, frozenset({"park"}), "25-34", two)
b2 = RiderSnapshot(2, frozenset({"park"}), "25-34",
                   {k360: "Backside 360", trick_key(None, "  wildcat "): "wildcat"})
r = score_match(a2, b2)
check(r.score == 100 and r.reasons[0] == "2 shared trick goals: Backside 360 and Wildcat",
      f"perfect match scores 100, custom tricks compared case-insensitively ({r})")
far = RiderSnapshot(4, frozenset({"carving"}), "45+", {})
r = score_match(RiderSnapshot(1, frozenset({"park"}), "18-24", two), far)
check(r.score == 0 and r.reasons == [], f"nothing in common scores 0 ({r})")
r = score_match(RiderSnapshot(1, frozenset(), "18-24"), RiderSnapshot(2, frozenset(), "25-34"))
check(r.score == 22 and r.reasons == ["Close in level", "Close in age"], f"neighbours ({r})")

snapshots = st.builds(
    RiderSnapshot,
    level=st.one_of(st.none(), st.integers(1, 4)),
    styles=st.frozensets(st.sampled_from(["park", "rails", "kickers", "carving", "butters"])),
    age_band=st.sampled_from(["", "18-24", "25-34", "35-44", "45+"]),
    working_on=st.dictionaries(
        st.one_of(
            st.integers(1, 30).map(lambda i: ("id", i)),
            st.sampled_from(["wildcat", "backflip", "tamedog"]).map(lambda n: ("custom", n)),
        ),
        st.just("x"),
        max_size=10,
    ),
)


@settings(max_examples=500, deadline=None)
@given(snapshots, snapshots)
def score_properties(a, b):
    first = score_match(a, b, W)
    assert 0 <= first.score <= 100
    assert first.score == score_match(b, a, W).score
    assert first == score_match(a, b, W)


score_properties()
check(True, "property test: score is 0-100, symmetric and deterministic (500 random pairs)")


# ---------------------------------------------------------------- API
def rider(email, name, *, level, styles, age, goals=(), custom=(), venue=ZM):
    c = Client()
    r = c.post("/api/auth/signup/", {
        "email": email, "password": "night-session-2026", "display_name": name,
        "adult_confirmed": True, "terms_accepted": True,
    }, content_type="application/json")
    assert r.status_code == 201, r.content
    r = c.patch("/api/profile/", {
        "home_venue": venue, "level": level, "styles": styles, "age_band": age,
        "bio": f"SECRET-BIO-{name}", "contact_link": f"https://wa.me/secret{name.replace(' ', '')}",
    }, content_type="application/json")
    assert r.status_code == 200, r.content
    for trick_name in goals:
        tid = Trick.objects.get(name=trick_name).pk
        assert c.post("/api/trick-goals/", {"trick": tid}, content_type="application/json").status_code == 201
    for name_ in custom:
        assert c.post("/api/trick-goals/", {"custom_name": name_},
                      content_type="application/json").status_code == 201
    return c, User.objects.get(email=email)


def checkin(c, start, end, venue=ZM):
    r = c.post("/api/checkins/", {"venue": venue, "date": D1, "start_time": start, "end_time": end},
               content_type="application/json")
    assert r.status_code == 201, r.content
    return r.json()["id"]


a, ua = rider("a@example.com", "Rider A", level=2, styles=["park", "rails"], age="25-34",
              goals=["Backside 360"], custom=["Wildcat"])
b, ub = rider("b@example.com", "Rider B", level=2, styles=["park"], age="25-34",
              goals=["Backside 360"], custom=["wildcat"])
c_, uc = rider("c@example.com", "Rider C", level=4, styles=["carving"], age="45+")
d, ud = rider("d@example.com", "Rider D", level=2, styles=["park"], age="25-34", venue=LG)
e, ue = rider("e@example.com", "Rider E", level=2, styles=["park"], age="25-34")
f, uf = rider("f@example.com", "Rider F", level=2, styles=["park"], age="25-34")
g, ug = rider("g@example.com", "Rider G", level=2, styles=["park"], age="25-34")

ca = checkin(a, "19:00", "21:00")
cb = checkin(b, "19:30", "21:30")
cc = checkin(c_, "18:00", "20:00")
checkin(d, "19:00", "21:00", venue=LG)
checkin(e, "20:40", "22:00")              # only 20 minutes with A
cf = checkin(f, "19:00", "21:00")
cg = checkin(g, "19:00", "21:00")
uf.profile.hidden_pending_review = True    # hidden after reports
uf.profile.save()
g.delete(f"/api/checkins/{cg}/")           # cancelled

r = a.get(f"/api/checkins/{ca}/matches/")
matches = r.json()
ids = [m["checkin_id"] for m in matches]
check(r.status_code == 200 and ids == [cb, cc],
      f"matches: same venue, 30+ min overlap, not hidden or cancelled, ranked ({ids})", r)
mb = matches[0]
# 2 shared tricks 40 + same level 25 + styles park/(park, rails) 10 + same age 15 = 90
check(mb["score"] == 90 and mb["reasons"][0].startswith("2 shared trick goals"),
      f"best match first with reasons {mb['score']} {mb['reasons']}")
check(matches[1]["score"] < mb["score"], "lower score second")
check(mb["overlap"] == {"start_time": "19:30", "end_time": "21:00", "minutes": 90},
      f"overlap window {mb['overlap']}")
check(mb["their_time"] == {"start_time": "19:30", "end_time": "21:30"}, "their time shown")
check(mb["rider"]["display_name"] == "Rider B" and mb["rider"]["level"] == 2
      and mb["rider"]["styles"] == ["park"] and mb["rider"]["age_band"] == "25-34"
      and {t_["name"] for t_ in mb["rider"]["trick_goals"]} == {"Backside 360", "wildcat"},
      "match shows name, level, styles, age range, trick goals (5.5)")
text = json.dumps(matches)
leaks = [s for s in ["secret", "SECRET-BIO", "@example.com", "contact_link", "email"] if s in text]
check(not leaks, f"no contact link, bio or email in matches {leaks}")

check(b.get(f"/api/checkins/{ca}/matches/").status_code == 404, "can't read matches of another rider's check-in")
r = c_.get(f"/api/checkins/{cc}/matches/")
check([m["checkin_id"] for m in r.json()] == [ca, cb] or [m["checkin_id"] for m in r.json()] == [cb, ca],
      "C sees A and B (30 min with B counts)")

venue = Venue.objects.get(slug=ZM)
now = timezone.now()
ended = CheckIn.objects.create(rider=ua, venue=venue, start_at=now - timedelta(hours=3),
                               end_at=now - timedelta(hours=1))
check(a.get(f"/api/checkins/{ended.pk}/matches/").json() == [], "ended check-in has no matches (4.6)")

# Notifications (5.6)
na = Notification.objects.filter(user=ua, kind="new_match")
check(na.count() == 1 and na.first().payload == {"checkin_id": ca},
      f"A got one grouped new_match for their check-in ({list(na.values_list('payload', flat=True))})")
nb = Notification.objects.filter(user=ub, kind="new_match")
check(nb.count() == 1 and nb.first().payload == {"checkin_id": cb}, "B notified once (grouped)")
check(not Notification.objects.filter(user=ud).exists(), "rider at another venue not notified")
all_payloads = list(Notification.objects.values_list("payload", flat=True))
check(all(set(p_) == {"checkin_id"} and isinstance(p_["checkin_id"], int) for p_ in all_payloads),
      "notification payloads hold IDs only")

r = a.get("/api/notifications/")
check(r.status_code == 200 and r.json()["unread"] == 1 and r.json()["results"][0]["kind"] == "new_match",
      "notification list with unread count", r)
check(b.get("/api/notifications/").json()["results"][0]["payload"]["checkin_id"] == cb,
      "riders only see their own notifications")
nid = r.json()["results"][0]["id"]
r = b.post("/api/notifications/read/", {"ids": [nid]}, content_type="application/json")
check(r.json()["marked"] == 0, "can't mark another rider's notification", r)
r = a.post("/api/notifications/read/", {}, content_type="application/json")
check(r.status_code == 200 and r.json()["marked"] == 1, "mark all read", r)
check(a.get("/api/notifications/").json()["unread"] == 0, "unread count back to 0")
check(Client().get("/api/notifications/").status_code in (401, 403), "notifications require login")

print("ALL TASK 8 CHECKS PASSED")
