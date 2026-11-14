from django.contrib import admin

from riders.models import RiderProfile, Trick, TrickGoal


@admin.register(Trick)
class TrickAdmin(admin.ModelAdmin):
    list_display = ["name", "style", "sort_order", "is_active"]
    list_filter = ["style", "is_active"]
    list_editable = ["sort_order", "is_active"]
    search_fields = ["name"]


@admin.register(RiderProfile)
class RiderProfileAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "home_venue",
        "level",
        "age_band",
        "is_complete",
        "hidden_pending_review",
    ]
    list_filter = ["home_venue", "level", "age_band", "hidden_pending_review"]
    search_fields = ["user__email", "user__display_name"]
    raw_id_fields = ["user"]
    readonly_fields = ["created_at", "updated_at", "safety_tips_seen_at"]
    actions = ["clear_hidden"]

    @admin.action(description="Clear 'hidden pending review' after reviewing the reports")
    def clear_hidden(self, request, queryset) -> None:
        count = queryset.update(hidden_pending_review=False)
        self.message_user(request, f"Cleared {count} profile(s).")

    @admin.display(boolean=True)
    def is_complete(self, obj: RiderProfile) -> bool:
        return obj.is_complete


@admin.register(TrickGoal)
class TrickGoalAdmin(admin.ModelAdmin):
    list_display = ["rider", "display_name", "status", "landed_at", "created_at"]
    list_filter = ["status"]
    search_fields = ["rider__email", "rider__display_name", "trick__name", "custom_name"]
    raw_id_fields = ["rider"]
