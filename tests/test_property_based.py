"""Property-based tests: generate random but rule-valid complete games and
check that score_game never raises and always returns a sane result."""

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from bowling import score_game

pytestmark = pytest.mark.property

# example_logger is a function-scoped fixture that intentionally persists
# state across every example @given generates for a single test, so it can
# count runs and print a sample. That's exactly what Hypothesis's
# function_scoped_fixture health check warns about; it's safe here since the
# fixture never affects the test's own correctness, only its reporting.
_SUPPRESS_FIXTURE_HEALTH_CHECK = settings(
    suppress_health_check=[HealthCheck.function_scoped_fixture]
)


def _open_pair() -> st.SearchStrategy:
    """Two rolls that knock down 9 or fewer pins total (no spare)."""
    return st.integers(min_value=0, max_value=9).flatmap(
        lambda first: st.integers(min_value=0, max_value=9 - first).map(
            lambda second: [str(first), str(second)]
        )
    )


def _spare_pair() -> st.SearchStrategy:
    return st.integers(min_value=0, max_value=9).map(lambda first: [str(first), "/"])


def _regular_frame() -> st.SearchStrategy:
    """A valid frame 1-9: strike, spare, or open."""
    return st.one_of(st.just(["X"]), _spare_pair(), _open_pair())


def _bonus_roll() -> st.SearchStrategy:
    """A single standalone roll (fresh rack): strike or any pin count."""
    return st.one_of(st.just("X"), st.integers(min_value=0, max_value=9).map(str))


@st.composite
def _tenth_frame(draw) -> list:
    """A valid, fully-played frame 10 (2 or 3 rolls)."""
    kind = draw(st.sampled_from(["open", "spare", "strike"]))

    if kind == "open":
        first, second = draw(_open_pair())
        return [first, second]

    if kind == "spare":
        first, _ = draw(_spare_pair())
        bonus = draw(_bonus_roll())
        return [first, "/", bonus]

    # strike: pins reset, so the next two rolls form an independent mini-game
    second_kind = draw(st.sampled_from(["strike", "non_strike"]))
    if second_kind == "strike":
        third = draw(_bonus_roll())
        return ["X", "X", third]

    second = draw(st.integers(min_value=0, max_value=9))
    third_kind = draw(st.sampled_from(["spare", "open"]))
    if third_kind == "spare":
        return ["X", str(second), "/"]
    third = draw(st.integers(min_value=0, max_value=9 - second))
    return ["X", str(second), str(third)]


@st.composite
def valid_complete_game(draw) -> list:
    rolls: list = []
    for _ in range(9):
        rolls.extend(draw(_regular_frame()))
    rolls.extend(draw(_tenth_frame()))
    return rolls


@st.composite
def valid_incomplete_game(draw) -> tuple:
    """A random truncation of a valid complete game, paired with the full
    game it was cut from."""
    full = draw(valid_complete_game())
    cut = draw(st.integers(min_value=1, max_value=len(full) - 1))
    return full[:cut], full


@given(valid_complete_game())
@_SUPPRESS_FIXTURE_HEALTH_CHECK
def test_valid_complete_games_score_without_error(example_logger, rolls):
    example_logger(rolls)
    scores = score_game(rolls)

    assert len(scores) == 10
    assert all(score is not None for score in scores)
    assert all(isinstance(score, int) for score in scores)
    assert all(scores[i] <= scores[i + 1] for i in range(9))
    # A game can never earn more than 30 points in a single frame (a strike
    # plus two more strikes), so the running total after frame i is capped.
    assert all(scores[i] <= 30 * (i + 1) for i in range(10))
    assert 0 <= scores[-1] <= 300


@given(valid_incomplete_game())
@_SUPPRESS_FIXTURE_HEALTH_CHECK
def test_valid_incomplete_games_score_without_error(example_logger, games):
    # Test is run using two games:
    # 1. A valid full game (random)
    # 2. A valid partial game randomly truncated from that full game
    example_logger(games)
    partial_rolls, full_rolls = games
    partial_scores = score_game(partial_rolls)
    full_scores = score_game(full_rolls)

    assert len(partial_scores) == 10

    seen_none = False
    for i, (partial_score, full_score) in enumerate(zip(partial_scores, full_scores)):
        if partial_score is None:
            seen_none = True
            continue
        # Once a frame can't be scored, no later frame should be either.
        assert not seen_none
        assert isinstance(partial_score, int)
        assert partial_score <= 30 * (i + 1)
        # In this implementation, any frame in a partial game will score identically
        # to how the full game scores that same frame, i.e. adding more rolls later
        # never changes an already-resolved frame's score.
        assert partial_score == full_score
