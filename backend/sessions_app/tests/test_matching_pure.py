from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from sessions_app.matching import (
    AGE_ORDER,
    RiderSnapshot,
    overlap,
    score_match,
    trick_key_custom,
)

T0 = datetime(2026, 12, 1, 19, 0, tzinfo=UTC)


def test_overlap_is_shared_time_and_never_negative():
    assert overlap(
        T0, T0 + timedelta(hours=2), T0 + timedelta(hours=1), T0 + timedelta(hours=3)
    ) == (timedelta(hours=1))
    assert overlap(
        T0, T0 + timedelta(hours=1), T0 + timedelta(hours=2), T0 + timedelta(hours=3)
    ) == (timedelta(0))


def test_identical_riders_get_reasons_for_every_part():
    rider = RiderSnapshot(
        level=2, styles=("park", "rails"), age_band="25-34", tricks=(("t:1", "Backside 360"),)
    )
    result = score_match(rider, rider)
    assert result.score == 20 + 25 + 20 + 15  # one shared trick, level, styles, age
    assert result.reasons[:2] == ["Same level", "Also working on Backside 360"]
    assert "Same age range" in result.reasons
    assert "Both into park and rails" in result.reasons


def test_free_text_tricks_match_ignoring_case_and_spaces():
    a = RiderSnapshot(None, (), "", ((trick_key_custom("Cab  720"), "Cab  720"),))
    b = RiderSnapshot(None, (), "", ((trick_key_custom(" cab 720"), "cab 720"),))
    assert score_match(a, b).score == 20


def test_unrelated_riders_score_zero():
    a = RiderSnapshot(1, ("park",), "18-24")
    b = RiderSnapshot(4, ("carving",), "45+")
    result = score_match(a, b)
    assert result.score == 0
    assert result.reasons == []


snapshots = st.builds(
    RiderSnapshot,
    level=st.one_of(st.none(), st.integers(1, 4)),
    styles=st.lists(
        st.sampled_from(["park", "rails", "kickers", "carving", "butters"]), unique=True
    ).map(tuple),
    age_band=st.sampled_from(["", *AGE_ORDER]),
    tricks=st.lists(
        st.tuples(st.sampled_from([f"t:{i}" for i in range(8)]), st.just("x")),
        unique_by=lambda t: t[0],
    ).map(tuple),
)


@given(snapshots, snapshots)
def test_score_is_between_0_and_100(a, b):
    assert 0 <= score_match(a, b).score <= 100


@given(snapshots, snapshots)
def test_score_is_symmetric(a, b):
    assert score_match(a, b).score == score_match(b, a).score


@given(snapshots, snapshots)
def test_score_is_deterministic(a, b):
    assert score_match(a, b) == score_match(a, b)
