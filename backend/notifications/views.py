from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications import services
from notifications.serializers import MarkReadSerializer, NotificationSerializer

PAGE_SIZE = 50


class NotificationListView(APIView):
    """The rider's own notifications, newest first, with the unread count."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        own = services.for_user(request.user)
        return Response(
            {
                "unread_count": own.filter(read_at__isnull=True).count(),
                "results": NotificationSerializer(own[:PAGE_SIZE], many=True).data,
            }
        )


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.mark_read(request.user, serializer.validated_data.get("ids"))
        return Response({"updated": updated})
