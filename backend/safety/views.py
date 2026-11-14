from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from safety import services
from safety.models import Block
from safety.serializers import BlockSerializer, ReportSerializer


class BlockListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        own = Block.objects.filter(blocker=request.user).select_related("blocked")
        return Response(BlockSerializer(own, many=True).data)

    def post(self, request: Request) -> Response:
        serializer = BlockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.block(request.user, serializer.validated_data["blocked"])
        return Response(BlockSerializer(created).data, status=status.HTTP_201_CREATED)


class BlockDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request: Request, pk: int) -> Response:
        services.unblock(request.user, get_object_or_404(Block, pk=pk, blocker=request.user))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReportCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "report"

    def post(self, request: Request) -> Response:
        serializer = ReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        created = services.report(
            request.user, data["reported"], reason=data["reason"], note=data["note"]
        )
        return Response(ReportSerializer(created).data, status=status.HTTP_201_CREATED)
