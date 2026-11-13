"""Verification for task 4 (venues, profiles, tricks, trick goals). ci/verify-* branches only."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402
from django.utils import timezone  # noqa: E402

from accounts.models import User  # noqa: E402
from riders.models import RiderProfile, Trick  # noqa: E402

setup_test_environment()


def check(cond, label, resp=None):
    if not cond:
        detail = f" -> {resp.status_code} {resp.content[:400]!r}" if resp is not None else ""
        raise SystemExit(f"FAILED: {label}{detail}")
    print(f"OK  {label}")


def signup(client, email, name):
    r = client.post(
        "/api/auth/signup/",
        {
            "email": email,
            "password": "park-lap-session-2026",
            "display_name": name,
            "adult_confirmed": True,
            "terms_accepted": True,
        },
        content_type="application/json",
    )
    assert r.status_code == 201, r.content
    return User.objects.get(email=email)


def patch(client, path, data):
    return client.patch(path, data, content_type="application/json")


def post(client, path, data):
    return client.post(path, data, content_type="application/json")


anon = Client()

# 4.1 venues
r = anon.get("/api/venues/")
slugs = [v["slug"] for v in r.json()]
check(
    r.status_code == 200 and slugs == ["snowworld-landgraaf", "snowworld-zoetermeer"],
    "public venue list has Zoetermeer and Landgraaf",
    r,
)

# 4.3 tricks
r = anon.get("/api/tricks/")
tricks = r.json()
styles = {t["style"] for t in tricks}
check(
    r.status_code == 200 and len(tricks) >= 25 and styles >= {"rails", "kickers", "butters"},
    f"public trick catalogue ({len(tricks)} tricks, styles {sorted(styles)})",
    r,
)

r = anon.get("/api/profile/")
check(r.status_code in (401, 403), "profile requires login", r)

# 4.2 profile
a = Client()
user_a = signup(a, "a@example.com", "Rider A")
check(RiderProfile.objects.filter(user=user_a).exists(), "profile created at sign-up")

r = a.get("/api/profile/")
check(
    r.status_code == 200 and r.json()["is_complete"] is False and r.json()["contact_link"] == "",
    "new profile is incomplete",
    r,
)

r = patch(
    a,
    "/api/profile/",
    {
        "home_venue": "snowworld-zoetermeer",
        "level": 2,
        "styles": ["park", "rails", "park"],
        "age_band": "25-34",
        "bio": "Thursday night park sessions.",
    },
)
body = r.json()
check(
    r.status_code == 200
    and body["is_complete"] is True
    and body["styles"] == ["park", "rails"]
    and body["home_venue"] == "snowworld-zoetermeer",
    "profile update completes profile and removes duplicate styles",
    r,
)

bad_cases = {
    "level": {"level": 7},
    "styles": {"styles": ["skiing"]},
    "age_band": {"age_band": "17"},
    "bio": {"bio": "x" * 281},
    "home_venue": {"home_venue": "nowhere"},
}
for field, data in bad_cases.items():
    r = patch(a, "/api/profile/", data)
    keys = r.json().get("fields", {})
    check(
        r.status_code == 400 and any(k == field or k.startswith(f"{field}.") for k in keys),
        f"invalid {field} {sorted(keys)}",
        r,
    )

for link in ["http://wa.me/31600000000", "javascript:alert(1)", "wa.me/316"]:
    r = patch(a, "/api/profile/", {"contact_link": link})
    check(
        r.status_code == 400 and "contact_link" in r.json()["fields"],
        f"contact link rejected: {link}",
        r,
    )
r = patch(a, "/api/profile/", {"contact_link": "https://wa.me/31600000000"})
check(r.status_code == 200 and r.json()["contact_link"].startswith("https://"), "https link ok", r)

r = patch(a, "/api/profile/", {"date_of_birth": "2000-01-01"})
field_names = {f.name for f in RiderProfile._meta.get_fields()} | {
    f.name for f in User._meta.get_fields()
}
check(
    r.status_code == 200 and not any("birth" in n for n in field_names),
    "no date of birth stored (2.2)",
    r,
)

r = a.put("/api/profile/", {}, content_type="application/json")
check(r.status_code == 405, "PUT not allowed on profile", r)

# 4.4 trick goals
ids = [t["id"] for t in tricks]
r = post(a, "/api/trick-goals/", {"trick": ids[0]})
check(r.status_code == 201 and r.json()["status"] == "working_on", "add catalogue goal", r)
first_goal = r.json()["id"]
r = post(a, "/api/trick-goals/", {"trick": ids[0]})
check(r.status_code == 400, "duplicate catalogue goal rejected", r)

r = post(a, "/api/trick-goals/", {"custom_name": "  Backflip   on  box "})
check(r.status_code == 201 and r.json()["name"] == "Backflip on box", "custom goal trimmed", r)
r = post(a, "/api/trick-goals/", {"custom_name": "backflip ON box"})
check(r.status_code == 400, "duplicate custom goal (any case) rejected", r)
r = post(a, "/api/trick-goals/", {"trick": ids[1], "custom_name": "Both"})
check(r.status_code == 400, "trick and custom name together rejected", r)
r = post(a, "/api/trick-goals/", {})
check(r.status_code == 400, "empty goal rejected", r)
r = post(a, "/api/trick-goals/", {"custom_name": "x" * 51})
check(r.status_code == 400 and "custom_name" in r.json()["fields"], "custom name max 50", r)

for i in range(2, 10):
    r = post(a, "/api/trick-goals/", {"trick": ids[i]})
    assert r.status_code == 201, r.content
r = post(a, "/api/trick-goals/", {"trick": ids[10]})
check(r.status_code == 400 and "up to 10" in r.json()["detail"], "11th working-on goal blocked", r)

r = post(a, "/api/trick-goals/", {"trick": ids[11], "status": "landed"})
today = timezone.localdate().isoformat()
check(
    r.status_code == 201 and r.json()["landed_at"] == today,
    "landed goal can be added at the limit and gets today's date",
    r,
)
landed_goal = r.json()["id"]

r = patch(a, f"/api/trick-goals/{first_goal}/", {"status": "landed"})
check(r.status_code == 200 and r.json()["landed_at"] == today, "mark landed records date (3.4)", r)
r = post(a, "/api/trick-goals/", {"trick": ids[10]})
check(r.status_code == 201, "space freed after landing a trick", r)
r = patch(a, f"/api/trick-goals/{landed_goal}/", {"status": "working_on"})
check(r.status_code == 400, "back to working-on blocked at the limit", r)

r = patch(a, f"/api/trick-goals/{landed_goal}/", {"trick": ids[12]})
check(r.status_code == 400 and "trick" in r.json()["fields"], "trick can't be changed", r)

r = a.get("/api/trick-goals/")
check(r.status_code == 200 and len(r.json()) == 12, "list own goals", r)

# Isolation between riders
b = Client()
signup(b, "b@example.com", "Rider B")
check(b.get("/api/trick-goals/").json() == [], "other rider sees none of A's goals")
r = patch(b, f"/api/trick-goals/{first_goal}/", {"status": "working_on"})
check(r.status_code == 404, "other rider can't edit A's goal", r)
r = b.delete(f"/api/trick-goals/{first_goal}/")
check(r.status_code == 404, "other rider can't delete A's goal", r)
check("contact_link" in b.get("/api/profile/").json(), "own profile shows own contact link")
check(
    b.get("/api/profile/").json()["contact_link"] == "",
    "B's profile does not contain A's link",
)

r = a.delete(f"/api/trick-goals/{first_goal}/")
check(r.status_code == 204, "delete own goal", r)

# 4.5 admin
superuser = User.objects.create_superuser("admin@example.com", "admin-pass-2026-x", "Admin")
admin = Client()
# Client.login() calls authenticate() without a request, which django-axes refuses.
admin.force_login(superuser, backend="django.contrib.auth.backends.ModelBackend")
for path in [
    "accounts/user/",
    "venues/venue/",
    "riders/trick/",
    "riders/riderprofile/",
    "riders/trickgoal/",
    f"riders/trick/{Trick.objects.first().pk}/change/",
    f"riders/riderprofile/{user_a.profile.pk}/change/",
]:
    r = admin.get(f"/admin/{path}")
    check(r.status_code == 200, f"admin page {path}", r)

print("ALL TASK 4 CHECKS PASSED")
