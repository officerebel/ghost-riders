from django.contrib import admin

from challenges.models import Challenge, ChallengeEntry, ChallengeTrick, Landing


class ChallengeTrickInline(admin.TabularInline):
    model = ChallengeTrick
    extra = 3
    max_num = 3
    autocomplete_fields = ["trick"]


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    """Requirement 11.1: one challenge per month, one trick per level group."""

    list_display = ["month", "status", "description"]
    list_filter = ["status"]
    inlines = [ChallengeTrickInline]


@admin.register(ChallengeEntry)
class ChallengeEntryAdmin(admin.ModelAdmin):
    list_display = ["challenge", "rider", "challenge_trick", "joined_at"]
    list_filter = ["challenge"]
    raw_id_fields = ["rider"]


@admin.register(Landing)
class LandingAdmin(admin.ModelAdmin):
    list_display = ["rider", "entry", "claimed_at", "confirmed_by", "confirmed_at"]
    list_filter = ["entry__challenge"]
    raw_id_fields = ["rider", "confirmed_by", "entry", "ride_request"]
