"""Local development settings."""

import os

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv is a dev-only dependency
    load_dotenv = None

if load_dotenv is not None:
    from pathlib import Path

    load_dotenv(Path(__file__).resolve().parents[3] / ".env")

# Safe defaults so the project starts without a .env file. Never used in production.
os.environ.setdefault("DJANGO_SECRET_KEY", "dev-only-insecure-key")
os.environ.setdefault("POSTGRES_PASSWORD", "ghostriders")

from .base import *  # noqa: E402, F403
from .base import REST_FRAMEWORK  # noqa: E402

DEBUG = True

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}
