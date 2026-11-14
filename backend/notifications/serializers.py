from rest_framework import serializers

from notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "payload", "created_at", "read_at"]
        read_only_fields = fields


class MarkReadSerializer(serializers.Serializer):
    # Leave out "ids" to mark everything as read.
    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, max_length=200
    )
