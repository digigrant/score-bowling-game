import pytest

from bowling import score_game


def test_example_game_from_spec():
    rolls = [
        "8", "/", "5", "4", "9", "0", "X", "X", "5", "/",
        "5", "3", "6", "3", "9", "/", "9", "/", "X",
    ]
    assert score_game(rolls) == [15, 24, 33, 58, 78, 93, 101, 110, 129, 149]


def test_perfect_game():
    rolls = ["X"] * 12
    assert score_game(rolls) == [30, 60, 90, 120, 150, 180, 210, 240, 270, 300]


def test_all_spares_with_five_bonus():
    rolls = ["5", "/"] * 10 + ["5"]
    assert score_game(rolls) == [15, 30, 45, 60, 75, 90, 105, 120, 135, 150]


def test_all_open_frames():
    rolls = ["3", "4"] * 10
    assert score_game(rolls) == [7, 14, 21, 28, 35, 42, 49, 56, 63, 70]


def test_all_gutter_balls():
    rolls = ["0"] * 20
    assert score_game(rolls) == [0] * 10


class TestTenthFrameVariants:
    # Frames 1-9 are constant open frames (3+4=7 each -> 63 running) so each
    # case only differs in how the 10th frame plays out.
    LEADING = ["3", "4"] * 9

    def test_strike_plus_two_bonus_rolls(self):
        rolls = self.LEADING + ["X", "7", "2"]
        scores = score_game(rolls)
        assert scores[8] == 63
        assert scores[9] == 63 + (10 + 7 + 2)

    def test_spare_plus_one_bonus_roll(self):
        rolls = self.LEADING + ["9", "/", "5"]
        scores = score_game(rolls)
        assert scores[8] == 63
        assert scores[9] == 63 + (10 + 5)

    def test_open_frame_ends_game_with_no_bonus(self):
        rolls = self.LEADING + ["4", "5"]
        scores = score_game(rolls)
        assert scores[8] == 63
        assert scores[9] == 63 + 9


@pytest.mark.parametrize(
    "rolls",
    [
        ["/", "5", "3"] + ["3", "4"] * 8 + ["3", "4"],  # spare as first roll of frame 1
        ["3", "4"] * 4 + ["/", "2"] + ["3", "4"] * 4 + ["3", "4"],  # spare as first roll mid-game
    ],
)
def test_spare_cannot_be_first_roll_of_a_frame(rolls):
    with pytest.raises(ValueError):
        score_game(rolls)


@pytest.mark.parametrize("bad_token", ["Y", "-1", "10", "xx", "3.0", ""])
def test_invalid_character_raises(bad_token):
    rolls = ["3", "4"] * 9 + [bad_token, "4"]
    with pytest.raises(ValueError):
        score_game(rolls)


def test_too_many_rolls_in_tenth_frame_open():
    # 10th frame is open (4+5=9, no strike/spare) so a 3rd roll is illegal.
    rolls = ["3", "4"] * 9 + ["4", "5", "2"]
    with pytest.raises(ValueError):
        score_game(rolls)


def test_frame_total_exceeds_ten_without_spare():
    rolls = ["8", "5"] + ["3", "4"] * 9
    with pytest.raises(ValueError):
        score_game(rolls)


def test_extra_rolls_after_game_already_complete():
    rolls = ["3", "4"] * 10 + ["5"]
    with pytest.raises(ValueError):
        score_game(rolls)


def test_second_roll_cannot_be_strike():
    rolls = ["3", "X"] + ["3", "4"] * 9
    with pytest.raises(ValueError):
        score_game(rolls)


def test_numeric_pair_summing_to_ten_must_use_spare_notation():
    rolls = ["5", "5"] + ["3", "4"] * 9
    with pytest.raises(ValueError):
        score_game(rolls)


class TestPartialGames:
    def test_no_rolls_yet_returns_all_none(self):
        assert score_game([]) == [None] * 10

    def test_open_frame_scored_immediately(self):
        rolls = ["3", "4"]
        scores = score_game(rolls)
        assert scores[0] == 7
        assert scores[1:] == [None] * 9

    def test_strike_awaiting_bonus_rolls_is_unscored(self):
        rolls = ["X"]
        assert score_game(rolls) == [None] * 10

    def test_strike_scored_once_bonus_rolls_arrive(self):
        rolls = ["X", "3", "4"]
        scores = score_game(rolls)
        assert scores[0] == 10 + 3 + 4
        assert scores[1] == scores[0] + 7
        assert scores[2:] == [None] * 8

    def test_spare_awaiting_bonus_roll_is_unscored(self):
        rolls = ["8", "/"]
        assert score_game(rolls) == [None] * 10

    def test_spare_scored_once_bonus_roll_arrives(self):
        rolls = ["8", "/", "5"]
        scores = score_game(rolls)
        assert scores[0] == 15
        assert scores[1:] == [None] * 9

    def test_tenth_frame_strike_awaiting_bonus_rolls(self):
        rolls = ["3", "4"] * 9 + ["X"]
        scores = score_game(rolls)
        assert scores[8] == 63
        assert scores[9] is None
