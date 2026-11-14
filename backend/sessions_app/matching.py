"""Pure matching logic (Requirement 5.3, 5.4). No database access, so it is easy to test.

Score parts (weights live in settings.MATCH_WEIGHTS and add up to 100):

* shared "working on" trick goals: ``per_shared_trick`` each, up to ``max_shared_tricks``
* level: same level gets the full ``level`` weight, then less per step apart
* styles: ``styles`` x (shared styles / all styles of both riders)
* age range: same range gets ``age``, neighbouring range gets half (rounded down)

Properties: the score is always 0-100, symmetric and deterministic.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from django.conf import settings

AGE_ORDER = ["18-24", "25-34", "35-44", "45+"]


@dataclass(frozen=True)
class MatchWeights:
    per_shared_trick: int = 20
    max_shared_tricks: int = 2
    level: int = 25
    # Points for a level difference of 0, 1, 2, 3 steps.
    level_steps: tuple[int, ...] = (25, 15, 5, 0)
    styles: int = 20
    age: int = 15
    age_neighbour: int = 7

    @property
    def total(self) -> int:
        return self.per_shared_trick * self.max_shared_tricks + self.level + self.styles + self.age


def weights_from_settings() -> MatchWeights:
    return MatchWeights(**getattr(settings, "MATCH_WEIGHTS", {}))


@dataclass(frozen=True)
class RiderSnapshot:
    """What matching needs to know about a rider."""

    level: int | None
    styles: frozenset[str]
    age_band: str
    # Key -> display name. Keys are ("id", trick_id) or ("custom", normalised name).
    working_on: dict[tuple[str, object], str] = field(default_factory=dict)


def trick_key(trick_id: int | None, custom_name: str | None) -> tuple[str, object]:
    if trick_id is not None:
        return ("id", trick_id)
    return ("custom", " ".join((custom_name or "").split()).casefold())


@dataclass(frozen=True)
class MatchResult:
    score: int
    reasons: list[str]


def overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> timedelta:
    """Length of the time two ranges share; zero if they don't overlap."""
    return max(timedelta(0), min(a_end, b_end) - max(a_start, b_start))


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def score_match(
    a: RiderSnapshot, b: RiderSnapshot, weights: MatchWeights | None = None
) -> MatchResult:
    w = weights or weights_from_settings()
    parts: list[tuple[float, str]] = []

    shared = sorted(set(a.working_on) & set(b.working_on), key=lambda k: a.working_on[k].casefold())
    if shared:
        points = w.per_shared_trick * min(len(shared), w.max_shared_tricks)
        if len(shared) == 1:
            reason = f"Also working on {a.working_on[shared[0]]}"
        else:
            names = [a.working_on[k] for k in shared[:3]]
            reason = f"{len(shared)} shared trick goals: {_join(names)}"
        parts.append((points, reason))

    if a.level is not None and b.level is not None:
        diff = abs(a.level - b.level)
        points = w.level_steps[diff] if diff < len(w.level_steps) else 0
        if points:
            parts.append((points, "Same level" if diff == 0 else "Close in level"))

    union = a.styles | b.styles
    common = a.styles & b.styles
    if common:
        points = w.styles * len(common) / len(union)
        names = sorted(common)
        parts.append((points, f"Both into {_join(names)}"))

    if a.age_band and b.age_band and a.age_band in AGE_ORDER and b.age_band in AGE_ORDER:
        diff = abs(AGE_ORDER.index(a.age_band) - AGE_ORDER.index(b.age_band))
        if diff == 0:
            parts.append((w.age, "Same age range"))
        elif diff == 1:
            parts.append((w.age_neighbour, "Close in age"))

    total = sum(points for points, _ in parts)
    score = max(0, min(100, round(total * 100 / w.total))) if w.total else 0
    # Strongest reason first; ties keep a fixed order so results are deterministic.
    reasons = [reason for _, reason in sorted(parts, key=lambda p: (-p[0], p[1]))]
    return MatchResult(score=score, reasons=reasons)
