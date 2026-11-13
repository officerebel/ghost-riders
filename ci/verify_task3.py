"""Verification for task 3 (accounts). Lives only on ci/verify-* branches."""

import os
import re
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

from django.contrib.auth.tokens import default_token_generator  # noqa: E402
from django.core import mail  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402

from accounts import services  # noqa: E402
from accounts.models import User  # noqa: E402

setup_test_environment()  # in-memory email outbox, "testserver" host allowed

c = Client(enforce_csrf_checks=True)


def post(path, data, csrf=True):
    headers = {}
    if csrf and "csrftoken" in c.cookies:
        headers["HTTP_X_CSRFTOKEN"] = c.cookies["csrftoken"].value
    return c.post(path, data, content_type="application/json", **headers)


def check(cond, label, resp=None):
    if not cond:
        detail = f" -> {resp.status_code} {resp.content[:300]!r}" if resp is not None else ""
        raise SystemExit(f"FAILED: {label}{detail}")
    print(f"OK  {label}")


SIGNUP = {
    "email": "Rider.One@Example.com",
    "password": "slope-session-2026",
    "display_name": "Rider One",
    "adult_confirmed": True,
    "terms_accepted": True,
}

r = c.get("/api/auth/csrf/")
check(r.status_code == 204 and "csrftoken" in c.cookies, "csrf endpoint sets cookie", r)

r = post("/api/auth/signup/", SIGNUP, csrf=False)
check(r.status_code == 403, "signup without CSRF token is rejected", r)

r = post("/api/auth/signup/", {**SIGNUP, "adult_confirmed": False})
check(
    r.status_code == 400 and "adult_confirmed" in r.json().get("fields", {}),
    "signup without 18+ confirmation is rejected (1.2)",
    r,
)
check(not User.objects.exists(), "no account created without 18+ confirmation")

r = post("/api/auth/signup/", {**SIGNUP, "terms_accepted": False})
check(
    r.status_code == 400 and "terms_accepted" in r.json()["fields"],
    "signup without terms is rejected (1.3)",
    r,
)

r = post("/api/auth/signup/", {**SIGNUP, "password": "short"})
check(r.status_code == 400 and "password" in r.json()["fields"], "weak password rejected", r)

r = post("/api/auth/signup/", {k: v for k, v in SIGNUP.items() if k != "display_name"})
check(r.status_code == 400 and "display_name" in r.json()["fields"], "display name required", r)

r = post("/api/auth/signup/", SIGNUP)
check(r.status_code == 201 and r.json()["email"] == "rider.one@example.com", "signup works", r)
user = User.objects.get(email="rider.one@example.com")
check(
    user.adult_confirmed_at and user.terms_accepted_at and user.terms_version == "2026-11-13",
    "consent timestamps and terms version recorded (1.2, 1.3)",
)

r = c.get("/api/me/")
check(r.status_code == 200 and r.json()["display_name"] == "Rider One", "logged in after signup", r)
check("password" not in r.json(), "me does not expose password", r)

r = post("/api/auth/signup/", {**SIGNUP, "email": "RIDER.ONE@example.com"})
check(r.status_code == 400 and "email" in r.json()["fields"], "duplicate email (any case)", r)

r = post("/api/auth/logout/", {})
check(r.status_code == 204, "logout", r)
r = c.get("/api/me/")
check(r.status_code in (401, 403), "me requires login after logout", r)

r = post("/api/auth/login/", {"email": "RIDER.ONE@example.com", "password": SIGNUP["password"]})
check(r.status_code == 200, "login is case-insensitive on email (1.4)", r)
post("/api/auth/logout/", {})

r = post("/api/auth/login/", {"email": "nobody@example.com", "password": "x"})
check(
    r.status_code == 400 and r.json() == {"detail": "Email or password is incorrect."},
    "wrong login gives generic message",
    r,
)

# Lockout (1.5): second user, 5 failures, then even the right password is blocked.
User.objects.create_user(
    email="locked@example.com",
    password="correct-horse-2026",
    display_name="Locked",
    adult_confirmed_at=datetime.now().astimezone(),
    terms_accepted_at=datetime.now().astimezone(),
    terms_version="2026-11-13",
)
codes = [
    post("/api/auth/login/", {"email": "locked@example.com", "password": f"wrong-{i}"}).status_code
    for i in range(5)
]
check(codes[:4] == [400] * 4 and codes[4] == 429, f"5th failure locks account {codes}")
r = post("/api/auth/login/", {"email": "locked@example.com", "password": "correct-horse-2026"})
check(
    r.status_code == 429 and "15 minutes" in r.json()["detail"],
    "locked account rejects right password",
    r,
)

r = post("/api/auth/login/", {"email": "rider.one@example.com", "password": SIGNUP["password"]})
check(r.status_code == 200, "other accounts are not locked", r)
post("/api/auth/logout/", {})

# Password reset (1.6)
mail.outbox.clear()
r = post("/api/auth/password-reset/", {"email": "nobody@example.com"})
same_message = r.json()["detail"]
check(r.status_code == 200 and len(mail.outbox) == 0, "unknown email: no mail, 200", r)

r = post("/api/auth/password-reset/", {"email": "Rider.One@example.com"})
check(
    r.status_code == 200 and r.json()["detail"] == same_message and len(mail.outbox) == 1,
    "known email: same answer and one mail",
    r,
)
body = mail.outbox[0].body
match = re.search(r"/reset-password\?uid=([^&\s]+)&token=([^\s]+)", body)
check(match is not None and "60 minutes" in body, "mail contains reset link and expiry")
uid, token = match.group(1), match.group(2)

r = post(
    "/api/auth/password-reset/confirm/",
    {"uid": uid, "token": token, "new_password": "brand-new-line-2026"},
)
check(r.status_code == 204, "reset with valid token", r)
r = post(
    "/api/auth/password-reset/confirm/",
    {"uid": uid, "token": token, "new_password": "another-new-line-2026"},
)
check(r.status_code == 400, "reset link works only once", r)

r = post("/api/auth/login/", {"email": "rider.one@example.com", "password": "brand-new-line-2026"})
check(r.status_code == 200, "login with new password", r)

# Expiry: a token checked 61 minutes later is rejected.
user.refresh_from_db()
fresh = default_token_generator.make_token(user)
real_now = default_token_generator._now
default_token_generator._now = lambda: real_now() + timedelta(minutes=61)
try:
    check(not services.reset_password(user, fresh, "late-password-2026"), "token expires after 1h")
finally:
    default_token_generator._now = real_now
check(services.reset_password(user, fresh, "on-time-password-2026"), "token valid within 1h")

print("ALL TASK 3 CHECKS PASSED")
