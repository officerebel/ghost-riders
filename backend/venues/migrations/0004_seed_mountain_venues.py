"""Add the first mountain venues, both with fun parks: Kitzsteinhorn Kaprun and LAAX.

On a mountain, riders check in for the day and agree on a meeting spot (for example a
café near the park) through their contact links once a ride request is accepted.
Ghost Riders is not affiliated with or endorsed by any venue.
"""

from django.db import migrations

VENUES = [
    {
        "slug": "kitzsteinhorn-kaprun",
        "name": "Kitzsteinhorn Kaprun",
        "city": "Kaprun",
        "country": "AT",
        "timezone": "Europe/Vienna",
    },
    {
        "slug": "laax",
        "name": "LAAX",
        "city": "Laax",
        "country": "CH",
        "timezone": "Europe/Zurich",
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
    dependencies = [("venues", "0003_seed_snowworld_venues")]

    operations = [migrations.RunPython(add_venues, remove_venues)]
