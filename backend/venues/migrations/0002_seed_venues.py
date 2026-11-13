from django.db import migrations

VENUES = [
    {
        "slug": "snowworld-zoetermeer",
        "name": "SnowWorld Zoetermeer",
        "city": "Zoetermeer",
        "country": "NL",
    },
    {
        "slug": "snowworld-landgraaf",
        "name": "SnowWorld Landgraaf",
        "city": "Landgraaf",
        "country": "NL",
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
    dependencies = [("venues", "0001_initial")]

    operations = [migrations.RunPython(add_venues, remove_venues)]
