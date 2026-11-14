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


def _local_hm(value: datetime, zone: ZoneInfo) -> str:
    return value.astimezone(zone).strftime("%H:%M")


def match_to_dict(match) -> dict:
    """A match as other riders see it (Requirement 5.5).

    Deliberately built field by field: never add contact_link, email or bio here.
    """
    other = match.checkin
    rider = other.rider
    profile = rider.profile
    zone = ZoneInfo(other.venue.timezone)
    goals = sorted(
        rider.trick_goals.all(), key=lambda g: (g.status != "working_on", g.display_name)
    )
    return {
        "checkin_id": other.pk,
        "rider": {
            "id": rider.pk,
            "display_name": rider.display_name,
            "level": profile.level,
            "styles": list(profile.styles),
            "age_band": profile.age_band,
            "is_demo": rider.is_demo,
            "trick_goals": [
                {"name": g.display_name, "status": g.status, "landed_at": g.landed_at}
                for g in goals
            ],
        },
        "their_time": {
            "start_time": _local_hm(other.start_at, zone),
            "end_time": _local_hm(other.end_at, zone),
        },
        "overlap": {
            "start_time": _local_hm(match.overlap_start, zone),
            "end_time": _local_hm(match.overlap_end, zone),
            "minutes": int((match.overlap_end - match.overlap_start).total_seconds() // 60),
        },
        "score": match.result.score,
        "reasons": match.result.reasons,
    }


class TimelineQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)
