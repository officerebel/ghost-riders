from django.db import models


class Venue(models.Model):
    """An indoor or outdoor snow venue. Managed by admins in the Django admin."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=2, help_text="ISO 3166-1 alpha-2 code, e.g. NL")
    timezone = models.CharField(max_length=64, default="Europe/Amsterdam")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
