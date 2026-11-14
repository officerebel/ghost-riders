from django.apps import AppConfig


class DemoConfig(AppConfig):
    """seed_demo and clear_demo commands."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "demo"
