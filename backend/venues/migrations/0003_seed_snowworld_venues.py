"""Add the other SnowWorld locations, as listed on snowworld.com (November 2026).

Ghost Riders is not affiliated with or endorsed by SnowWorld or any other venue.
"""

from django.db import migrations

VENUES = [
    {
        "slug": "snowworld-amsterdam",
        "name": "SnowWorld Amsterdam",
        "city": "Amsterdam",
        "country": "NL",
        "timezone": "Europe/Amsterdam",
    },
    {
        "slug": "snowworld-rucphen-breda",
        "name": "SnowWorld Rucphen-Breda",
        "city": "Rucphen",
        "country": "NL",
        "timezone": "Europe/Amsterdam",
    },
    {
        "slug": "snowworld-terneuzen",
        "name": "SnowWorld Terneuzen",
        "city": "Terneuzen",
        "country": "NL",
        "timezone": "Europe/Amsterdam",
    },
    {
        "slug": "snowworld-antwerpen",
        "name": "SnowWorld Antwerpen",
        "city": "Antwerpen",
        "country": "BE",
        "timezone": "Europe/Brussels",
    },
    {
        "slug": "snowworld-amneville",
        "name": "SnowWorld Amnéville",
        "city": "Amnéville",
        "country": "FR",
        "timezone": "Europe/Paris",
    },
    {
        "slug": "snowworld-bispingen",
        "name": "SnowWorld Bispingen",
        "city": "Bispingen",
        "country": "DE",
        "timezone": "Europe/Berlin",
    },
    {
        "slug": "snowworld-neuss",
        "name": "SnowWorld Neuss",
        "city": "Neuss",
        "country": "DE",
        "timezone": "Europe/Berlin",
    },
]


def add_venues(apps, schema_editor):
    Venue = apps.get_model("venues", "Venue")
    for venue in VENUES:
        Venue.objects.update_or_create(slug=venue["slug"], defaults=venue)


def remove_venues(apps, schema_editor):
    Venue = apps.get_model("venues", "Venue")
    Venue.objects.filter(slug__in=[v["slug"] for v in VENUES]).delete()


class Migration(migrations.Migration):
    dependencies = [("venues", "0002_seed_venues")]

    operations = [migrations.RunPython(add_venues, remove_venues)]
