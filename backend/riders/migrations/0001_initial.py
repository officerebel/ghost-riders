import django.contrib.postgres.fields
import django.db.models.deletion
import django.db.models.functions.text
from django.conf import settings
from django.db import migrations, models

import riders.validators

STYLE_CHOICES = [
    ("park", "Park"),
    ("rails", "Rails and boxes"),
    ("kickers", "Kickers"),
    ("carving", "Carving"),
    ("butters", "Butters and flatground"),
]


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("venues", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Trick",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=50, unique=True)),
                ("style", models.CharField(choices=STYLE_CHOICES, max_length=20)),
                ("sort_order", models.PositiveSmallIntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ["style", "sort_order", "name"],
            },
        ),
        migrations.CreateModel(
            name="RiderProfile",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "level",
                    models.PositiveSmallIntegerField(
                        blank=True,
                        choices=[
                            (1, "Beginner"),
                            (2, "Intermediate"),
                            (3, "Advanced"),
                            (4, "Expert"),
                        ],
                        null=True,
                    ),
                ),
                (
                    "styles",
                    django.contrib.postgres.fields.ArrayField(
                        base_field=models.CharField(choices=STYLE_CHOICES, max_length=20),
                        blank=True,
                        default=list,
                        size=None,
                    ),
                ),
                (
                    "age_band",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("18-24", "18–24"),
                            ("25-34", "25–34"),
                            ("35-44", "35–44"),
                            ("45+", "45+"),
                        ],
                        max_length=5,
                    ),
                ),
                ("bio", models.CharField(blank=True, max_length=280)),
                (
                    "contact_link",
                    models.URLField(
                        blank=True, validators=[riders.validators.validate_https_url]
                    ),
                ),
                ("hidden_pending_review", models.BooleanField(default=False)),
                ("safety_tips_seen_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "home_venue",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="home_riders",
                        to="venues.venue",
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="profile",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="TrickGoal",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("custom_name", models.CharField(blank=True, max_length=50, null=True)),
                (
                    "status",
                    models.CharField(
                        choices=[("working_on", "Working on"), ("landed", "Landed")],
                        default="working_on",
                        max_length=20,
                    ),
                ),
                ("landed_at", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "rider",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="trick_goals",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "trick",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="goals",
                        to="riders.trick",
                    ),
                ),
            ],
            options={
                "ordering": ["status", "-created_at"],
                "constraints": [
                    models.CheckConstraint(
                        condition=(
                            models.Q(trick__isnull=False, custom_name__isnull=True)
                            | models.Q(trick__isnull=True, custom_name__isnull=False)
                        ),
                        name="riders_trickgoal_catalogue_xor_custom",
                    ),
                    models.UniqueConstraint(
                        condition=models.Q(trick__isnull=False),
                        fields=("rider", "trick"),
                        name="riders_trickgoal_unique_trick",
                    ),
                    models.UniqueConstraint(
                        models.F("rider"),
                        django.db.models.functions.text.Lower("custom_name"),
                        condition=models.Q(custom_name__isnull=False),
                        name="riders_trickgoal_unique_custom",
                    ),
                ],
            },
        ),
    ]
