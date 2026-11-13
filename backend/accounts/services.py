"""Account business rules (Requirement 1)."""

import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from accounts.models import User, normalize_email
from riders.models import RiderProfile

logger = logging.getLogger(__name__)


@transaction.atomic
def create_rider(*, email: str, password: str, display_name: str) -> User:
    """Create a rider who has confirmed they are 18+ and accepted the terms (1.1-1.3)."""
    now = timezone.now()
    user = User.objects.create_user(
        email=email,
        password=password,
        display_name=display_name.strip(),
        adult_confirmed_at=now,
        terms_accepted_at=now,
        terms_version=settings.TERMS_VERSION,
    )
    RiderProfile.objects.create(user=user)
    return user


def find_active_user(email: str) -> User | None:
    return User.objects.filter(
        email=normalize_email(email), is_active=True, deleted_at__isnull=True
    ).first()


def send_password_reset(email: str) -> None:
    """Email a single-use reset link that expires after PASSWORD_RESET_TIMEOUT (1.6).

    Does nothing when no active account exists, so callers can always answer the same
    way and nobody can find out which emails are registered.

    Django's token generator makes links single-use: the token includes the password
    hash and last login time, so it stops working once the password is changed.
    """
    user = find_active_user(email)
    if user is None:
        return

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60

    try:
        send_mail(
            subject="Reset your Ghost Riders password",
            message=(
                f"Hi {user.display_name},\n\n"
                f"Use this link to choose a new password. It works once and expires in "
                f"{minutes} minutes:\n\n{link}\n\n"
                "If you didn't ask for this, you can ignore this email.\n\n"
                "Ghost Riders by Luxerebels"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
        )
    except Exception:
        # Never log the link or token; the user id is enough to investigate.
        logger.exception("Password reset email failed for user id %s", user.pk)


def user_from_reset_uid(uid: str) -> User | None:
    try:
        pk = int(force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError):
        return None
    return User.objects.filter(pk=pk, is_active=True, deleted_at__isnull=True).first()


def reset_password(user: User, token: str, new_password: str) -> bool:
    if not default_token_generator.check_token(user, token):
        return False
    user.set_password(new_password)
    user.save(update_fields=["password"])
    return True
