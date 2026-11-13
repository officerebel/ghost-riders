from django.contrib import admin

from venues.models import Venue


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "country", "timezone", "is_active"]
    list_filter = ["is_active", "country"]
    search_fields = ["name", "city"]
    prepopulated_fields = {"slug": ["name"]}
