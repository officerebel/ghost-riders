from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from challenges.services import badge_labels
from sessions_app import services
from sessions_app.models import CheckIn, CheckInStatus, RideRequest, SessionFeedback
from sessions_app.serializers import (
    CheckInInputSerializer,
    CheckInSerializer,
    CrewMemberSerializer,
    FeedbackInputSerializer,
    MatchSerializer,
    RideRequestInputSerializer,
    RideRequestSerializer,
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
        matches = services.matches_for(checkin)
        badges = badge_labels([m.checkin.rider_id for m in matches])
        return Response(MatchSerializer(matches, many=True, context={"badges": badges}).data)

    @action(detail=True, methods=["get"])
    def crew(self, request: Request, pk: str | None = None) -> Response:
        """Crew members with contact links (Requirement 6.4)."""
        checkin = get_object_or_404(self._own(), pk=pk)
        members = services.crew_for(checkin)
        answered = set(
            SessionFeedback.objects.filter(
                rider=request.user, ride_request__in=[m.ride_request for m in members]
            ).values_list("ride_request_id", flat=True)
        )
        return Response(
            CrewMemberSerializer(
                members,
                many=True,
                context={
                    "answered": answered,
                    "badges": badge_labels([m.user.pk for m in members]),
                },
            ).data
        )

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


class RideRequestViewSet(viewsets.ViewSet):
    """Ride requests the rider sent or received (Requirement 6)."""

    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        if self.action == "create":
            self.throttle_scope = "ride_request"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def _mine(self) -> QuerySet[RideRequest]:
        user = self.request.user
        return RideRequest.objects.filter(Q(sender=user) | Q(receiver=user)).select_related(
            "sender__profile",
            "receiver__profile",
            "sender_checkin__venue",
            "receiver_checkin__venue",
        )

    def _out(self, ride_request: RideRequest) -> dict:
        return RideRequestSerializer(ride_request, context={"user": self.request.user}).data

    def list(self, request: Request) -> Response:
        qs = self._mine()
        box = request.query_params.get("box")
        if box == "incoming":
            qs = qs.filter(receiver=request.user)
        elif box == "outgoing":
            qs = qs.filter(sender=request.user)
        # Only requests for sessions that haven't ended yet, newest first.
        now = timezone.now()
        qs = qs.filter(sender_checkin__end_at__gt=now, receiver_checkin__end_at__gt=now)
        return Response(
            RideRequestSerializer(qs[:100], many=True, context={"user": request.user}).data
        )

    def create(self, request: Request) -> Response:
        serializer = RideRequestInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        sender_checkin = get_object_or_404(
            CheckIn.objects.select_related("venue"),
            pk=data["sender_checkin"],
            rider=request.user,
        )
        receiver_checkin = get_object_or_404(
            CheckIn.objects.select_related("rider", "venue"), pk=data["receiver_checkin"]
        )
        ride_request = services.send_ride_request(
            request.user,
            sender_checkin=sender_checkin,
            receiver_checkin=receiver_checkin,
            message=data["message"],
            safety_tips_accepted=data["safety_tips_accepted"],
        )
        return Response(self._out(self._mine().get(pk=ride_request.pk)), status=201)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(self._out(get_object_or_404(self._mine(), pk=pk)))

    def _respond(self, pk: str | None, fn) -> Response:
        ride_request = get_object_or_404(self._mine(), pk=pk)
        fn(self.request.user, ride_request)
        return Response(self._out(self._mine().get(pk=ride_request.pk)))

    @action(detail=True, methods=["post"])
    def accept(self, request: Request, pk: str | None = None) -> Response:
        return self._respond(pk, services.accept_ride_request)

    @action(detail=True, methods=["post"])
    def decline(self, request: Request, pk: str | None = None) -> Response:
        return self._respond(pk, services.decline_ride_request)

    @action(detail=True, methods=["post"])
    def withdraw(self, request: Request, pk: str | None = None) -> Response:
        return self._respond(pk, services.withdraw_ride_request)

    @action(detail=True, methods=["post"])
    def feedback(self, request: Request, pk: str | None = None) -> Response:
        ride_request = get_object_or_404(self._mine(), pk=pk)
        serializer = FeedbackInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        feedback = services.give_feedback(
            request.user,
            ride_request,
            happened=serializer.validated_data["happened"],
            landed_goal_ids=serializer.validated_data["landed_trick_goals"],
        )
        return Response({"happened": feedback.happened}, status=status.HTTP_200_OK)
