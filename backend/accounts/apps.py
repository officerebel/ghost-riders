from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Riders' accounts: sign-up, login, password reset, export and deletion."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
