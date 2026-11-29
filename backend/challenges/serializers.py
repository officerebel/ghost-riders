"""Responses are built field by field: never contact links, emails or ages (11.8)."""

from rest_framework import serializers

from challenges import services
from challenges.models import Challenge, ChallengeEntry, Landing, LevelGroup
from riders.validators import validate_https_url


def challenge_payload(challenge: Challenge, entry: ChallengeEntry | None) -> dict:
    counts = services.counts(challenge)
    return {
        "id": challenge.pk,
        "month": challenge.month.isoformat(),
        "description": challenge.description,
        "prize_text": challenge.prize_text,
        "safety_note": services.SAFETY_NOTE,
        "tricks": [
            {
                "level_group": t.level_group,
                "level_label": t.get_level_group_display(),
                "trick_id": t.trick_id,
                "trick_name": t.trick.name,
            }
            for t in challenge.tricks.all()
        ],
        "joined_count": counts.joined,
        "landed_count": counts.landed,
        "my_entry": entry_payload(entry) if entry else None,
    }


def entry_payload(entry: ChallengeEntry) -> dict:
    return {
        "level_group": entry.challenge_trick.level_group,
        "trick_name": entry.challenge_trick.trick.name,
        "landed": services.has_confirmed_landing(entry),
    }


def public_landing(landing: Landing) -> dict:
    trick = landing.entry.challenge_trick
    return {
        "display_name": landing.rider.display_name,
        "is_demo": landing.rider.is_demo,
        "trick_name": trick.trick.name,
        "level_group": trick.level_group,
        "clip_url": landing.clip_url,
        "confirmed_at": landing.confirmed_at.date().isoformat() if landing.confirmed_at else None,
    }


def my_landing(landing: Landing, user) -> dict:
    """A landing in one of the user's crew sessions, for the crew page."""
    return {
        "id": landing.pk,
        "ride_request_id": landing.ride_request_id,
        "is_mine": landing.rider_id == user.pk,
        "rider_display_name": landing.rider.display_name,
        "trick_name": landing.entry.challenge_trick.trick.name,
        "clip_url": landing.clip_url,
        "confirmed": landing.confirmed_at is not None,
    }


class JoinSerializer(serializers.Serializer):
    level_group = serializers.ChoiceField(choices=LevelGroup.choices)


class ClaimSerializer(serializers.Serializer):
    ride_request = serializers.IntegerField()
    clip_url = serializers.URLField(
        required=False, allow_blank=True, default="", validators=[validate_https_url]
    )
