from django.db import migrations

# Common tricks by style (Requirement 3.1). Admins can add more in the Django admin.
TRICKS = {
    "butters": [
        "Ollie",
        "Nollie",
        "Nose press",
        "Tail press",
        "Butter 180",
        "Butter 360",
        "Nose roll 180",
        "Tail roll 180",
    ],
    "kickers": [
        "Straight air",
        "Indy grab",
        "Mute grab",
        "Frontside 180",
        "Backside 180",
        "Frontside 360",
        "Backside 360",
        "540",
    ],
    "rails": [
        "50-50 on a box",
        "Boardslide on a box",
        "Nose press on a box",
        "Tail press on a box",
        "50-50 on a rail",
        "Boardslide on a rail",
        "Lipslide",
    ],
    "carving": [
        "Linked carves",
        "Switch riding",
        "Euro carve",
    ],
    "park": [
        "First park lap",
        "Full park line",
    ],
}


def add_tricks(apps, schema_editor):
    Trick = apps.get_model("riders", "Trick")
    for style, names in TRICKS.items():
        for order, name in enumerate(names):
            Trick.objects.update_or_create(
                name=name, defaults={"style": style, "sort_order": order}
            )


def remove_tricks(apps, schema_editor):
    Trick = apps.get_model("riders", "Trick")
    names = [name for names in TRICKS.values() for name in names]
    Trick.objects.filter(name__in=names, goals__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("riders", "0001_initial")]

    operations = [migrations.RunPython(add_tricks, remove_tricks)]
