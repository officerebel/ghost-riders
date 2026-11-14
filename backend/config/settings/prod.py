"""Production settings for snowboardrebels.com on Hetzner, behind nginx and Caddy."""

from .base import *  # noqa: F403
from .base import env, env_list

DEBUG = False

SITE_DOMAIN = env("SITE_DOMAIN")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", SITE_DOMAIN)
FRONTEND_URL = f"https://{SITE_DOMAIN}"
CSRF_TRUSTED_ORIGINS = [f"https://{host}" for host in ALLOWED_HOSTS]

# nginx terminates TLS; Caddy passes its X-Forwarded-Proto on to Gunicorn.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
# Caddy talks to Gunicorn over plain HTTP on the internal network; skip the redirect for
# the health check so the container can be checked locally.
SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# Preloading is hard to undo, so it stays off until the domain is settled.
SECURE_HSTS_PRELOAD = False
SILENCED_SYSTEM_CHECKS = ["security.W021"]
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
