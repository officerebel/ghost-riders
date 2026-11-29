from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from challenges import services
from challenges.serializers import (
    ClaimSerializer,
    JoinSerializer,
    challenge_payload,
    my_landing,
    public_landing,
)
from sessions_app.models import RideRequest


class CurrentChallengeView(APIView):
    """This month's challenge, public (11.2, 11.8, 11.10). 204 when there is none."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        challenge = services.current_challenge()
        if challenge is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        entry = services.entry_for(request.user, challenge)
        return Response(challenge_payload(challenge, entry))


class JoinChallengeView(APIView):
    def post(self, request: Request) -> Response:
        challenge = services.require_current_challenge()
        serializer = JoinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = services.join(request.user, challenge, serializer.validated_data["level_group"])
        return Response(challenge_payload(challenge, entry), status=status.HTTP_200_OK)


class ChallengeLandingsView(APIView):
    """Display names with confirmed landings, public (11.8)."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        challenge = services.require_current_challenge()
        landings = (
            services.confirmed_landings(challenge)
            .select_related("rider", "entry__challenge_trick__trick")
            .order_by("confirmed_at", "pk")
        )
        return Response([public_landing(landing) for landing in landings])


class LandingListView(APIView):
    """GET: landings in the user's crew sessions. POST: claim a landing (11.5, 11.7)."""

    def get(self, request: Request) -> Response:
        challenge = services.current_challenge()
        if challenge is None:
            return Response([])
        landings = services.my_landings(request.user, challenge)
        return Response([my_landing(landing, request.user) for landing in landings])

    def post(self, request: Request) -> Response:
        serializer = ClaimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ride_request = get_object_or_404(
            RideRequest.objects.filter(Q(sender=request.user) | Q(receiver=request.user)),
            pk=serializer.validated_data["ride_request"],
        )
        landing = services.claim_landing(
            request.user, ride_request, clip_url=serializer.validated_data["clip_url"]
        )
        return Response(my_landing(landing, request.user), status=status.HTTP_201_CREATED)


class ConfirmLandingView(APIView):
    """The other rider in the session confirms with a heart (11.6)."""

    def post(self, request: Request, pk: int) -> Response:
        challenge = services.require_current_challenge()
        landing = get_object_or_404(services.my_landings(request.user, challenge), pk=pk)
        landing = services.confirm_landing(request.user, landing)
        return Response(my_landing(landing, request.user))


class MyBadgesView(APIView):
    """Trick of the month badges on the rider's own profile (11.9)."""

    def get(self, request: Request) -> Response:
        return Response(
            [
                {"month": c.month.isoformat(), "label": f"Trick of the month · {c.month:%b %Y}"}
                for c in services.badges_for(request.user)
            ]
        )
