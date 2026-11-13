from django.db.models import QuerySet
from rest_framework import generics, mixins, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.serializers import BaseSerializer

from riders import services
from riders.models import RiderProfile, Trick, TrickGoal
from riders.serializers import OwnProfileSerializer, TrickGoalSerializer, TrickSerializer


class OwnProfileView(generics.RetrieveUpdateAPIView):
    """GET/PATCH the logged-in rider's profile. PUT is not offered."""

    permission_classes = [IsAuthenticated]
    serializer_class = OwnProfileSerializer
    http_method_names = ["get", "patch", "options"]

    def get_object(self) -> RiderProfile:
        return services.get_profile(self.request.user)


class TrickListView(generics.ListAPIView):
    """Trick catalogue. Public."""

    permission_classes = [AllowAny]
    serializer_class = TrickSerializer
    pagination_class = None
    queryset = Trick.objects.filter(is_active=True)


class TrickGoalViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """The logged-in rider's trick goals."""

    permission_classes = [IsAuthenticated]
    serializer_class = TrickGoalSerializer
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "options"]

    def get_queryset(self) -> QuerySet[TrickGoal]:
        return TrickGoal.objects.filter(rider=self.request.user).select_related("trick")

    def perform_create(self, serializer: BaseSerializer) -> None:
        data = serializer.validated_data
        serializer.instance = services.add_trick_goal(
            self.request.user,
            trick=data.get("trick"),
            custom_name=data.get("custom_name") if data.get("trick") is None else None,
            status=data["status"],
        )

    def perform_update(self, serializer: BaseSerializer) -> None:
        status = serializer.validated_data.get("status")
        if status is not None:
            services.set_trick_goal_status(serializer.instance, status)
