from django.apps import AppConfig


class SessionsAppConfig(AppConfig):
    """Check-ins, matching, ride requests and crews."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "sessions_app"
    verbose_name = "Sessions"
