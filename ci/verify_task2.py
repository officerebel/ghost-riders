"""Verification for task 2. Lives only on the ci/verify-task-2 branch."""

import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402
from rest_framework.exceptions import NotAuthenticated, ValidationError  # noqa: E402

from config.exceptions import api_exception_handler  # noqa: E402
from config.logging import RedactSensitiveFilter  # noqa: E402

client = Client(HTTP_HOST="localhost")

r = client.get("/api/health/")
assert r.status_code == 200 and r.json() == {"status": "ok"}, (r.status_code, r.content)
print("health OK")

r = client.get("/" + settings.ADMIN_PATH)
assert r.status_code == 302 and "login" in r["Location"], (r.status_code, r.get("Location"))
print("admin redirects to login OK")

r = api_exception_handler(ValidationError({"email": ["bad"]}), {})
assert r.status_code == 400
assert r.data == {"detail": "Please check the highlighted fields.", "fields": {"email": ["bad"]}}, r.data
r = api_exception_handler(NotAuthenticated(), {})
assert r.status_code in (401, 403) and r.data == {
    "detail": "Authentication credentials were not provided."
}, r.data
print("error format OK")

handlers = logging.getLogger().handlers + logging.getLogger("django").handlers
assert handlers and all(
    any(isinstance(f, RedactSensitiveFilter) for f in h.filters) for h in handlers
), handlers
print("redaction filter installed on all handlers OK")

assert settings.AXES_FAILURE_LIMIT == 5
assert settings.PASSWORD_RESET_TIMEOUT == 3600
assert settings.TIME_ZONE == "Europe/Amsterdam" and settings.USE_TZ
print("settings OK")
