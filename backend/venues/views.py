from rest_framework import generics
from rest_framework.permissions import AllowAny

from venues.models import Venue
from venues.serializers import VenueSerializer


class VenueListView(generics.ListAPIView):
    """Active venues. Public."""

    permission_classes = [AllowAny]
    serializer_class = VenueSerializer
    pagination_class = None
    queryset = Venue.objects.filter(is_active=True)
