from urllib.parse import urlparse

from django.core.exceptions import ValidationError


def validate_https_url(value: str) -> None:
    """Contact links must be https URLs (Requirement 2.4)."""
    if not value:
        return
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValidationError("Use a link that starts with https://", code="https_required")
