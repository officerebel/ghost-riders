from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


def normalize_email(email: str) -> str:
    """Emails are compared case-insensitively, so they are stored in lower case."""
    return email.strip().lower()


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def create_user(
        self, email: str, password: str | None, display_name: str, **extra_fields: Any
    ) -> "User":
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=normalize_email(email), display_name=display_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email: str, password: str | None, display_name: str, **extra_fields: Any
    ) -> "User":
        now = timezone.now()
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("adult_confirmed_at", now)
        extra_fields.setdefault("terms_accepted_at", now)
        extra_fields.setdefault("terms_version", "admin")
        return self.create_user(email, password, display_name, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """A rider (18+) or an admin. Riders log in with their email address."""

    email = models.EmailField(max_length=254, unique=True)
    display_name = models.CharField(max_length=30)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    # Requirement 1.2 and 1.3: recorded at sign-up, never null.
    adult_confirmed_at = models.DateTimeField()
    terms_accepted_at = models.DateTimeField()
    terms_version = models.CharField(max_length=20)

    is_demo = models.BooleanField(default=False)
    # Set when the account is deleted and anonymised (Requirement 8.3).
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["display_name"]

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]

    def __str__(self) -> str:
        return f"{self.display_name} <{self.email}>"
