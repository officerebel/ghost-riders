from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from sessions_app import services
from sessions_app.models import CheckIn, CheckInStatus
from sessions_app.serializers import (
    CheckInInputSerializer,
    CheckInSerializer,
    MatchSerializer,
    TimelineQuerySerializer,
)
from venues.models import Venue


class CheckInViewSet(viewsets.ViewSet):
    """The logged-in rider's own check-ins. DELETE cancels (Requirement 4.5)."""

    permission_classes = [IsAuthenticated]

    def _own(self) -> QuerySet[CheckIn]:
        return CheckIn.objects.filter(rider=self.request.user).select_related("venue")

    def _input(self, request: Request) -> dict:
        serializer = CheckInInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return {
            "venue": data["venue"],
            "day": data["date"],
            "start": data["start_time"],
            "end": data["end_time"],
        }

    def list(self, request: Request) -> Response:
        # Upcoming active check-ins only; ended ones drop off (Requirement 4.6).
        upcoming = self._own().filter(status=CheckInStatus.ACTIVE, end_at__gt=timezone.now())
        return Response(CheckInSerializer(upcoming, many=True).data)

    def create(self, request: Request) -> Response:
        checkin = services.create_checkin(request.user, **self._input(request))
        return Response(CheckInSerializer(checkin).data, status=status.HTTP_201_CREATED)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(CheckInSerializer(get_object_or_404(self._own(), pk=pk)).data)

    def partial_update(self, request: Request, pk: str | None = None) -> Response:
        checkin = get_object_or_404(self._own(), pk=pk)
        local = CheckInSerializer(checkin).data
        merged = {
            "venue": checkin.venue.slug,
            "date": local["date"],
            "start_time": local["start_time"],
            "end_time": local["end_time"],
            **{k: v for k, v in request.data.items() if k in CheckInInputSerializer().fields},
        }
        serializer = CheckInInputSerializer(data=merged)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        checkin = services.update_checkin(
            checkin,
            venue=data["venue"],
            day=data["date"],
            start=data["start_time"],
            end=data["end_time"],
        )
        return Response(CheckInSerializer(checkin).data)

    @action(detail=True, methods=["get"])
    def matches(self, request: Request, pk: str | None = None) -> Response:
        """Ranked matches for one of the rider's own check-ins (Requirement 5)."""
        checkin = get_object_or_404(self._own(), pk=pk)
        return Response(MatchSerializer(services.matches_for(checkin), many=True).data)

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        services.cancel_checkin(get_object_or_404(self._own(), pk=pk))
        return Response(status=status.HTTP_204_NO_CONTENT)


class VenueTimelineView(APIView):
    """Public rider counts per hour for a venue and date (Requirement 4.7)."""

    permission_classes = [AllowAny]

    def get(self, request: Request, slug: str) -> Response:
        venue = get_object_or_404(Venue, slug=slug, is_active=True)
        query = TimelineQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        day = query.validated_data.get("date") or services.venue_today(venue)
        return Response(services.venue_timeline(venue, day))
