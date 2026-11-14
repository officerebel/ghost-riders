from django.apps import AppConfig


class SafetyConfig(AppConfig):
    """Blocks, reports and the auto-hide rule."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "safety"
