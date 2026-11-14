from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.models import Notification

LIST_LIMIT = 50


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "payload", "created_at", "read_at"]
        read_only_fields = fields


class MarkReadSerializer(serializers.Serializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, max_length=200
    )


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        own = Notification.objects.filter(user=request.user)
        return Response(
            {
                "unread": own.filter(read_at__isnull=True).count(),
                "results": NotificationSerializer(own[:LIST_LIMIT], many=True).data,
            }
        )


class NotificationReadView(APIView):
    """Mark the given notifications (or all when ``ids`` is omitted) as read."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        qs = Notification.objects.filter(user=request.user, read_at__isnull=True)
        ids = serializer.validated_data.get("ids")
        if ids is not None:
            qs = qs.filter(pk__in=ids)
        updated = qs.update(read_at=timezone.now())
        return Response({"marked": updated})
