from rest_framework import serializers

from accounts.models import User
from safety.models import Block, Report, ReportReason


def _riders():
    return User.objects.filter(is_active=True, deleted_at__isnull=True, is_staff=False)


class BlockSerializer(serializers.ModelSerializer):
    rider = serializers.PrimaryKeyRelatedField(source="blocked", queryset=_riders())
    display_name = serializers.CharField(source="blocked.display_name", read_only=True)

    class Meta:
        model = Block
        fields = ["id", "rider", "display_name", "created_at"]
        read_only_fields = ["id", "display_name", "created_at"]


class ReportSerializer(serializers.ModelSerializer):
    rider = serializers.PrimaryKeyRelatedField(source="reported", queryset=_riders())
    reason = serializers.ChoiceField(choices=ReportReason.choices)
    note = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")

    class Meta:
        model = Report
        fields = ["id", "rider", "reason", "note", "created_at"]
        read_only_fields = ["id", "created_at"]
