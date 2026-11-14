from django.contrib import admin

from sessions_app.models import CheckIn, RideRequest, SessionFeedback


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ["rider", "venue", "start_at", "end_at", "status"]
    list_filter = ["status", "venue"]
    search_fields = ["rider__email", "rider__display_name"]
    raw_id_fields = ["rider"]
    date_hierarchy = "start_at"


@admin.register(RideRequest)
class RideRequestAdmin(admin.ModelAdmin):
    list_display = ["sender", "receiver", "status", "created_at", "responded_at"]
    list_filter = ["status"]
    raw_id_fields = ["sender", "receiver", "sender_checkin", "receiver_checkin"]


@admin.register(SessionFeedback)
class SessionFeedbackAdmin(admin.ModelAdmin):
    list_display = ["ride_request", "rider", "happened", "created_at"]
    raw_id_fields = ["ride_request", "rider"]
