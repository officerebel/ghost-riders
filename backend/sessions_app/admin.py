from django.contrib import admin

from sessions_app.models import CheckIn


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ["rider", "venue", "start_at", "end_at", "status"]
    list_filter = ["status", "venue"]
    search_fields = ["rider__email", "rider__display_name"]
    raw_id_fields = ["rider"]
    date_hierarchy = "start_at"
