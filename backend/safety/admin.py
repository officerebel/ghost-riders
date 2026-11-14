from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest

from safety import services
from safety.models import Block, Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    """Requirement 7.4: review reports, resolve them and suspend riders."""

    list_display = ["reported", "reason", "status", "reporter", "created_at", "resolved_at"]
    list_filter = ["status", "reason"]
    search_fields = ["reported__email", "reported__display_name", "note"]
    raw_id_fields = ["reporter", "reported"]
    readonly_fields = ["created_at", "resolved_at"]
    actions = ["resolve", "suspend_rider"]

    @admin.action(description="Resolve selected reports")
    def resolve(self, request: HttpRequest, queryset: QuerySet[Report]) -> None:
        count = services.resolve_reports(queryset)
        self.message_user(request, f"Resolved {count} report(s).", messages.SUCCESS)

    @admin.action(description="Suspend the reported rider(s)")
    def suspend_rider(self, request: HttpRequest, queryset: QuerySet[Report]) -> None:
        riders = {report.reported for report in queryset.select_related("reported")}
        for rider in riders:
            rider.is_active = False
            rider.save(update_fields=["is_active"])
        self.message_user(request, f"Suspended {len(riders)} rider(s).", messages.WARNING)


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ["blocker", "blocked", "created_at"]
    raw_id_fields = ["blocker", "blocked"]
