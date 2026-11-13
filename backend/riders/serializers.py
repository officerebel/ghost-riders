from rest_framework import serializers

from riders.models import AgeBand, Level, RiderProfile, Style, Trick, TrickGoal, TrickGoalStatus
from riders.validators import validate_https_url
from venues.models import Venue


class OwnProfileSerializer(serializers.ModelSerializer):
    """The logged-in rider's own profile.

    Includes ``contact_link`` because riders must be able to see and edit their own link.
    Never use this serializer for other riders (Requirement 2.5).
    """

    home_venue = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Venue.objects.filter(is_active=True),
        allow_null=True,
        required=False,
    )
    level = serializers.ChoiceField(choices=Level.choices, allow_null=True, required=False)
    styles = serializers.ListField(
        child=serializers.ChoiceField(choices=Style.choices), required=False, max_length=5
    )
    age_band = serializers.ChoiceField(choices=AgeBand.choices, allow_blank=True, required=False)
    bio = serializers.CharField(max_length=280, allow_blank=True, required=False)
    contact_link = serializers.URLField(
        max_length=200,
        allow_blank=True,
        required=False,
        validators=[validate_https_url],
    )
    is_complete = serializers.BooleanField(read_only=True)

    class Meta:
        model = RiderProfile
        fields = [
            "home_venue",
            "level",
            "styles",
            "age_band",
            "bio",
            "contact_link",
            "is_complete",
            "safety_tips_seen_at",
        ]
        read_only_fields = ["is_complete", "safety_tips_seen_at"]

    def validate_styles(self, value: list[str]) -> list[str]:
        # Keep the order the rider chose, drop duplicates.
        return list(dict.fromkeys(value))


class TrickSerializer(serializers.ModelSerializer):
    class Meta:
        model = Trick
        fields = ["id", "name", "style"]
        read_only_fields = fields


class TrickGoalSerializer(serializers.ModelSerializer):
    trick = serializers.PrimaryKeyRelatedField(
        queryset=Trick.objects.filter(is_active=True), allow_null=True, required=False
    )
    trick_detail = TrickSerializer(source="trick", read_only=True)
    custom_name = serializers.CharField(
        max_length=50, allow_null=True, required=False, trim_whitespace=True
    )
    status = serializers.ChoiceField(
        choices=TrickGoalStatus.choices, default=TrickGoalStatus.WORKING_ON
    )
    name = serializers.CharField(source="display_name", read_only=True)

    class Meta:
        model = TrickGoal
        fields = [
            "id",
            "trick",
            "trick_detail",
            "custom_name",
            "name",
            "status",
            "landed_at",
            "created_at",
        ]
        read_only_fields = ["id", "trick_detail", "name", "landed_at", "created_at"]

    def validate_custom_name(self, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        return value or None

    def validate(self, attrs: dict) -> dict:
        if self.instance is not None:
            # Only the status can change after a goal is created.
            changed = {"trick", "custom_name"} & set(self.initial_data)
            if changed:
                raise serializers.ValidationError(
                    {
                        name: ["Can't be changed. Remove the goal and add a new one."]
                        for name in changed
                    }
                )
            return attrs
        has_trick = attrs.get("trick") is not None
        has_custom = bool(attrs.get("custom_name"))
        if has_trick == has_custom:
            raise serializers.ValidationError(
                "Choose a trick from the list or type your own, not both."
            )
        return attrs
