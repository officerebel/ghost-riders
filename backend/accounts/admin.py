from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils import timezone

from accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ["-date_joined"]
    list_display = ["email", "display_name", "is_active", "is_staff", "is_demo", "date_joined"]
    list_filter = ["is_active", "is_staff", "is_demo"]
    search_fields = ["email", "display_name"]
    readonly_fields = [
        "date_joined",
        "last_login",
        "adult_confirmed_at",
        "terms_accepted_at",
        "terms_version",
        "deleted_at",
    ]
    fieldsets = [
        (None, {"fields": ["email", "password", "display_name"]}),
        ("Status", {"fields": ["is_active", "is_demo", "deleted_at"]}),
        (
            "Consent",
            {"fields": ["adult_confirmed_at", "terms_accepted_at", "terms_version"]},
        ),
        (
            "Permissions",
            {"fields": ["is_staff", "is_superuser", "groups", "user_permissions"]},
        ),
        ("Dates", {"fields": ["date_joined", "last_login"]}),
    ]
    add_fieldsets = [
        (
            None,
            {
                "classes": ["wide"],
                "fields": ["email", "display_name", "password1", "password2"],
            },
        ),
    ]

    def save_model(self, request, obj, form, change):  # type: ignore[no-untyped-def]
        # Accounts created in the admin are staff accounts, not sign-ups; record consent
        # fields so the non-null columns are filled.
        if not change:
            now = timezone.now()
            obj.adult_confirmed_at = obj.adult_confirmed_at or now
            obj.terms_accepted_at = obj.terms_accepted_at or now
            obj.terms_version = obj.terms_version or "admin"
        super().save_model(request, obj, form, change)
