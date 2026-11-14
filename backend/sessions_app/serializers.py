from datetime import datetime
from zoneinfo import ZoneInfo

from rest_framework import serializers

from sessions_app.models import CheckIn
from venues.models import Venue
from venues.serializers import VenueSerializer


class CheckInInputSerializer(serializers.Serializer):
    """A check-in as riders enter it: venue, date and local start and end times."""

    venue = serializers.SlugRelatedField(slug_field="slug", queryset=Venue.objects.all())
    date = serializers.DateField()
    start_time = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])
    end_time = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])


class CheckInSerializer(serializers.ModelSerializer):
    """The rider's own check-in. Times are shown in the venue's time zone."""

    venue = VenueSerializer(read_only=True)
    date = serializers.SerializerMethodField()
    start_time = serializers.SerializerMethodField()
    end_time = serializers.SerializerMethodField()

    class Meta:
        model = CheckIn
        fields = ["id", "venue", "date", "start_time", "end_time", "start_at", "end_at", "status"]
        read_only_fields = fields

    def _local(self, obj: CheckIn, value: datetime) -> datetime:
        return value.astimezone(ZoneInfo(obj.venue.timezone))

    def get_date(self, obj: CheckIn) -> str:
        return self._local(obj, obj.start_at).date().isoformat()

    def get_start_time(self, obj: CheckIn) -> str:
        return self._local(obj, obj.start_at).strftime("%H:%M")

    def get_end_time(self, obj: CheckIn) -> str:
        local = self._local(obj, obj.end_at)
        if local.date() > self._local(obj, obj.start_at).date():
            return "24:00"
        return local.strftime("%H:%M")


class TimelineQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)


class MatchSerializer(serializers.Serializer):
    """Another rider as shown on a match card (Requirement 5.5).

    Deliberately built by hand from a short list of fields: no email and no contact link.
    """

    def to_representation(self, match) -> dict:
        other = match.checkin
        profile = other.rider.profile
        zone = ZoneInfo(other.venue.timezone)
        return {
            "checkin_id": other.pk,
            "rider_id": other.rider_id,
            "display_name": other.rider.display_name,
            "is_demo": other.rider.is_demo,
            "level": profile.level,
            "styles": profile.styles,
            "age_band": profile.age_band,
            "trick_goals": [
                {"name": goal.display_name, "status": goal.status} for goal in match.goals
            ],
            "overlap_start": match.overlap_start.astimezone(zone).strftime("%H:%M"),
            "overlap_end": match.overlap_end.astimezone(zone).strftime("%H:%M"),
            "score": match.score,
            "reasons": match.reasons,
        }
