from rest_framework import serializers

from venues.models import Venue


class VenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = ["slug", "name", "city", "country", "timezone"]
        read_only_fields = fields
