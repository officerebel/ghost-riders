from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    """In-app notifications, fetched by the frontend every 60 seconds."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "notifications"
