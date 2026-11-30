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
            # Trick of the month badges the rider earned (Requirement 11.9).
            "badges": self.context.get("badges", {}).get(other.rider_id, []),
        }


def _rider_card(user) -> dict:
    """Public facts about a rider. Never the email address or contact link."""
    profile = user.profile
    return {
        "id": user.pk,
        "display_name": user.display_name,
        "is_demo": user.is_demo,
        "level": profile.level,
        "styles": profile.styles,
        "age_band": profile.age_band,
    }


class RideRequestInputSerializer(serializers.Serializer):
    sender_checkin = serializers.IntegerField(min_value=1)
    receiver_checkin = serializers.IntegerField(min_value=1)
    message = serializers.CharField(max_length=200, allow_blank=True, required=False, default="")
    safety_tips_accepted = serializers.BooleanField(required=False, default=False)


class RideRequestSerializer(serializers.Serializer):
    """A ride request as one of its two riders sees it.

    The sender sees a declined request as "not_this_time" (Requirement 6.3). No contact
    links here: those are only in CrewMemberSerializer.
    """

    def to_representation(self, request) -> dict:
        viewer = self.context["user"]
        outgoing = request.sender_id == viewer.pk
        mine = request.sender_checkin if outgoing else request.receiver_checkin
        theirs = request.receiver_checkin if outgoing else request.sender_checkin
        other = request.receiver if outgoing else request.sender
        zone = ZoneInfo(mine.venue.timezone)
        start = max(mine.start_at, theirs.start_at).astimezone(zone)
        end = min(mine.end_at, theirs.end_at).astimezone(zone)
        status = request.status
        if outgoing and status == "declined":
            status = "not_this_time"
        return {
            "id": request.pk,
            "direction": "outgoing" if outgoing else "incoming",
            "status": status,
            "message": request.message,
            "my_checkin": mine.pk,
            "other_checkin": theirs.pk,
            "other_rider": _rider_card(other),
            "venue": mine.venue.slug,
            "date": start.date().isoformat(),
            "overlap_start": start.strftime("%H:%M"),
            "overlap_end": end.strftime("%H:%M"),
            "created_at": request.created_at,
            "responded_at": request.responded_at,
        }


class CrewMemberSerializer(serializers.Serializer):
    """A rider in an accepted crew. The ONLY serializer besides OwnProfileSerializer that
    includes ``contact_link`` (Requirement 6.4)."""

    def to_representation(self, member) -> dict:
        zone = ZoneInfo(member.checkin.venue.timezone)
        return {
            **_rider_card(member.user),
            "badges": self.context.get("badges", {}).get(member.user.pk, []),
            "contact_link": member.user.profile.contact_link,
            "checkin_id": member.checkin.pk,
            "ride_request_id": member.ride_request.pk,
            "start_time": member.checkin.start_at.astimezone(zone).strftime("%H:%M"),
            "end_time": member.checkin.end_at.astimezone(zone).strftime("%H:%M"),
            # For the post-session "landed it?" step (task 11.6).
            "session_ended": member.session_ended,
            "feedback_given": member.ride_request.pk in self.context.get("answered", set()),
        }


class FeedbackInputSerializer(serializers.Serializer):
    happened = serializers.BooleanField()
    landed_trick_goals = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, default=list, max_length=20
    )
