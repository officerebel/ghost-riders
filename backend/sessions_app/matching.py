"""Pure matching logic (Requirement 5.3, 5.4). No database access.

``overlap`` measures how long two check-ins share, and ``score_match`` ranks two riders
from 0 to 100 with plain-language reasons. Both are deterministic, and the score is
symmetric: ``score_match(a, b).score == score_match(b, a).score``.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

MIN_OVERLAP = timedelta(minutes=30)

STYLE_LABELS = {
    "park": "park",
    "rails": "rails",
    "kickers": "kickers",
    "carving": "carving",
    "butters": "butters",
}
AGE_ORDER = ["18-24", "25-34", "35-44", "45+"]


@dataclass(frozen=True)
class MatchWeights:
    """Points per part. With the defaults the parts add up to 100."""

    shared_trick_each: int = 20
    shared_trick_max_count: int = 2
    # Points for a level difference of 0, 1, 2 and 3 steps.
    level: tuple[int, ...] = (25, 15, 5, 0)
    styles: int = 20
    age_same: int = 15
    age_neighbour: int = 7


DEFAULT_WEIGHTS = MatchWeights()


@dataclass(frozen=True)
class RiderSnapshot:
    """What matching needs to know about one rider."""

    level: int | None
    styles: tuple[str, ...]
    age_band: str
    # "Working on" tricks as (key, display name). Catalogue tricks use "t:<id>" and
    # free-text tricks use "c:<lower-case name>", so they compare the same way everywhere.
    tricks: tuple[tuple[str, str], ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class MatchResult:
    score: int
    reasons: list[str]


def trick_key_catalogue(trick_id: int) -> str:
    return f"t:{trick_id}"


def trick_key_custom(name: str) -> str:
    return "c:" + " ".join(name.split()).casefold()


def overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> timedelta:
    """Time two ranges share. Zero when they don't touch."""
    shared = min(a_end, b_end) - max(a_start, b_start)
    return max(shared, timedelta(0))


def _join(items: list[str]) -> str:
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def score_match(
    a: RiderSnapshot, b: RiderSnapshot, weights: MatchWeights = DEFAULT_WEIGHTS
) -> MatchResult:
    parts: list[tuple[int, str]] = []

    # Shared "working on" tricks.
    b_keys = {key for key, _ in b.tricks}
    shared = sorted({name for key, name in a.tricks if key in b_keys}, key=str.casefold)
    if shared:
        count = min(len(shared), weights.shared_trick_max_count)
        points = count * weights.shared_trick_each
        reason = (
            f"Also working on {shared[0]}"
            if len(shared) == 1
            else f"{len(shared)} shared trick goals"
        )
        parts.append((points, reason))

    # Level.
    if a.level is not None and b.level is not None:
        diff = abs(a.level - b.level)
        if diff < len(weights.level) and weights.level[diff] > 0:
            parts.append((weights.level[diff], "Same level" if diff == 0 else "Close in level"))

    # Styles: shared styles as a share of all styles of both riders.
    a_styles, b_styles = set(a.styles), set(b.styles)
    common = a_styles & b_styles
    if common:
        points = round(weights.styles * len(common) / len(a_styles | b_styles))
        ordered = [STYLE_LABELS.get(s, s) for s in STYLE_LABELS if s in common]
        parts.append((points, f"Both into {_join(ordered)}"))

    # Age range.
    if a.age_band in AGE_ORDER and b.age_band in AGE_ORDER:
        gap = abs(AGE_ORDER.index(a.age_band) - AGE_ORDER.index(b.age_band))
        if gap == 0:
            parts.append((weights.age_same, "Same age range"))
        elif gap == 1:
            parts.append((weights.age_neighbour, "Neighbouring age range"))

    parts = [p for p in parts if p[0] > 0]
    parts.sort(key=lambda p: -p[0])  # stable: strongest first
    score = max(0, min(100, sum(points for points, _ in parts)))
    return MatchResult(score=score, reasons=[reason for _, reason in parts])
