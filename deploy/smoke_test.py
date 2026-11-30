"""Smoke test (task 15.5) against a running site, through the public API like the app does.

    python deploy/smoke_test.py https://snowboardrebel.com

Creates two throwaway accounts on @example.com, runs the rider flow and deletes both
accounts at the end. Prints one line per check; never prints passwords or contact links.
Needs only the Python standard library.
"""

import json
import secrets
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.cookiejar import CookieJar

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://snowboardrebel.com").rstrip("/")
if not BASE.startswith(("https://", "http://localhost")):
    sys.exit("Use an https:// URL, or http://localhost for local testing.")
results: list[tuple[bool, str]] = []


class Client:
    def __init__(self) -> None:
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def csrf(self) -> str:
        return next((c.value for c in self.jar if c.name == "csrftoken"), "")

    def call(self, method: str, path: str, body=None):
        data = json.dumps(body).encode() if body is not None else None
        # BASE is limited to https:// and http://localhost above.
        req = urllib.request.Request(BASE + path, data=data, method=method)  # noqa: S310
        req.add_header("Content-Type", "application/json")
        req.add_header("Origin", BASE)
        req.add_header("Referer", BASE + "/")
        if method not in ("GET", "HEAD"):
            req.add_header("X-CSRFToken", self.csrf())
        try:
            with self.opener.open(req, timeout=20) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, None


def check(ok: bool, label: str) -> bool:
    results.append((ok, label))
    print(("PASS " if ok else "FAIL ") + label)
    return ok


anon = Client()
status, _ = anon.call("GET", "/api/health/")
check(status == 200, "health check")
status, venues = anon.call("GET", "/api/venues/")
has_zoetermeer = any(v["slug"] == "snowworld-zoetermeer" for v in venues or [])
check(status == 200 and has_zoetermeer, f"venues listed ({len(venues or [])})")
today = date.today().isoformat()
status, tl = anon.call("GET", f"/api/venues/snowworld-zoetermeer/timeline/?date={today}")
check(status == 200 and "blocks" in (tl or {}), "public timeline, counts only")
check("rider_id" not in json.dumps(tl), "timeline has no rider identities")
status, _ = anon.call("GET", "/api/checkins/")
check(status in (401, 403), f"check-ins need login ({status})")

tag = secrets.token_hex(3)
password = "smoke-" + secrets.token_urlsafe(12)
riders = {}
for name in ("Smoke A", "Smoke B"):
    c = Client()
    c.call("GET", "/api/auth/csrf/")
    email = f"smoke-{tag}-{name[-1].lower()}@example.com"
    status, _ = c.call(
        "POST",
        "/api/auth/signup/",
        {
            "email": email,
            "password": password,
            "display_name": f"{name} {tag}",
            "adult_confirmed": True,
            "terms_accepted": True,
        },
    )
    check(status in (200, 201), f"sign up {name} ({status})")
    c.call("GET", "/api/auth/csrf/")
    status, _ = c.call("POST", "/api/auth/login/", {"email": email, "password": password})
    check(status == 200, f"log in {name} ({status})")
    status, prof = c.call(
        "PATCH",
        "/api/profile/",
        {
            "home_venue": "snowworld-zoetermeer",
            "level": 2,
            "styles": ["rails"],
            "age_band": "25-34",
            "contact_link": f"https://wa.me/3160000{secrets.randbelow(10**4):04d}",
        },
    )
    check(status == 200 and (prof or {}).get("is_complete"), f"complete profile {name}")
    riders[name] = c

a, b = riders["Smoke A"], riders["Smoke B"]
# Tomorrow evening, both 19:00-21:00, so they match.
day = (date.today() + timedelta(days=1)).isoformat()
slot = {"venue": "snowworld-zoetermeer", "date": day, "start_time": "19:00", "end_time": "21:00"}
status, a_in = a.call("POST", "/api/checkins/", slot)
check(status == 201, f"check in A ({status})")
status, b_in = b.call("POST", "/api/checkins/", slot)
check(status == 201, f"check in B ({status})")

status, matches = a.call("GET", f"/api/checkins/{a_in['id']}/matches/")
mine = [m for m in matches or [] if m["checkin_id"] == b_in["id"]]
check(status == 200 and len(mine) == 1, "B shows up in A's matches")
check("contact_link" not in json.dumps(matches), "matches have no contact links")
check("email" not in json.dumps(matches), "matches have no emails")

status, rr = a.call(
    "POST",
    "/api/ride-requests/",
    {"sender_checkin": a_in["id"], "receiver_checkin": b_in["id"], "safety_tips_accepted": True},
)
check(status == 201, f"A sends a ride request ({status})")
status, crew = a.call("GET", f"/api/checkins/{a_in['id']}/crew/")
check(status == 200 and crew == [], "no crew (and no contact link) before accepting")
status, inbox = b.call("GET", "/api/ride-requests/?box=incoming")
check(status == 200 and any(r["id"] == rr["id"] for r in inbox or []), "B sees the request")
check("contact_link" not in json.dumps(inbox), "request list has no contact links")
status, _ = b.call("POST", f"/api/ride-requests/{rr['id']}/accept/")
check(status == 200, f"B accepts ({status})")
status, crew = a.call("GET", f"/api/checkins/{a_in['id']}/crew/")
check(
    status == 200 and len(crew) == 1 and crew[0]["contact_link"].startswith("https://"),
    "A sees B's contact link in the crew after accepting",
)
status, notes = a.call("GET", "/api/notifications/")
kinds = [n["kind"] for n in (notes or {}).get("results", notes or [])] if notes else []
check(status == 200 and "request_accepted" in kinds, "A got the 'request accepted' notification")

status, challenge = a.call("GET", "/api/challenges/current/")
check(status in (200, 204), f"trick of the month endpoint answers ({status})")
if status == 204:
    print("INFO no active challenge this month: the banner is hidden")

status, export = a.call("GET", "/api/me/export/")
check(status == 200 and export is not None, "A downloads their data")

for name, c in riders.items():
    status, _ = c.call("DELETE", "/api/me/", {"password": password})
    check(status == 204, f"delete {name} ({status})")
status, _ = a.call("GET", "/api/me/")
check(status in (401, 403), f"deleted account is logged out ({status})")

failed = [label for ok, label in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
