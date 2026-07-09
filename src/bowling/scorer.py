"""Scoring logic for a ten-pin bowling game.

Input format: a flat, ordered list of roll strings (see README for details).
Valid tokens are "X"/"x" (strike), "/" (spare), and single digits "0"-"9".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional, Sequence, Tuple

NUM_FRAMES = 10


class RollKind(Enum):
    STRIKE = auto()
    SPARE = auto()
    NUMBER = auto()


@dataclass(frozen=True)
class _Roll:
    kind: RollKind
    value: Optional[int]  # pins knocked down; None for STRIKE/SPARE (resolved separately)


@dataclass(frozen=True)
class _Frame:
    pins: List[int]
    is_strike: bool
    is_spare: bool


def _tokenize(rolls: Sequence[str]) -> List[_Roll]:
    tokens: List[_Roll] = []
    for raw in rolls:
        if raw in ("X", "x"):
            tokens.append(_Roll(RollKind.STRIKE, 10))
        elif raw == "/":
            tokens.append(_Roll(RollKind.SPARE, None))
        elif len(raw) == 1 and raw.isdigit():
            tokens.append(_Roll(RollKind.NUMBER, int(raw)))
        else:
            raise ValueError(f"Invalid roll value: {raw!r}")
    return tokens


def _check_pair_total(first: int, second: int) -> None:
    total = first + second
    if total > 10:
        raise ValueError(f"Frame total {total} exceeds 10 pins without a spare")
    if total == 10:
        raise ValueError(
            "A frame totaling 10 pins across two rolls must be denoted with '/' (spare)"
        )


def _read_frame(tokens: List[_Roll], pos: int) -> Optional[Tuple[_Frame, int]]:
    """Read one of frames 1-9. Returns (frame, new_pos), or None if the game
    doesn't yet contain enough rolls to complete this frame (partial game)."""
    if pos >= len(tokens):
        return None

    first = tokens[pos]
    if first.kind == RollKind.SPARE:
        raise ValueError("A spare ('/') cannot be the first roll of a frame")
    if first.kind == RollKind.STRIKE:
        return _Frame(pins=[10], is_strike=True, is_spare=False), pos + 1

    if pos + 1 >= len(tokens):
        return None

    second = tokens[pos + 1]
    if second.kind == RollKind.STRIKE:
        raise ValueError(
            "Second roll of a frame cannot be a strike while pins remain standing"
        )
    if second.kind == RollKind.SPARE:
        return (
            _Frame(pins=[first.value, 10 - first.value], is_strike=False, is_spare=True),
            pos + 2,
        )

    _check_pair_total(first.value, second.value)
    return _Frame(pins=[first.value, second.value], is_strike=False, is_spare=False), pos + 2


def _read_tenth_frame(
    tokens: List[_Roll], pos: int
) -> Optional[Tuple[List[int], int, bool]]:
    """Read frame 10, including any earned bonus rolls. Returns (pins, new_pos,
    complete) where `complete` is False if the game doesn't yet contain enough
    rolls to finish the frame (partial game), or None if frame 10 hasn't
    started at all."""
    if pos >= len(tokens):
        return None

    r1 = tokens[pos]
    if r1.kind == RollKind.SPARE:
        raise ValueError("A spare ('/') cannot be the first roll of a frame")

    if r1.kind == RollKind.STRIKE:
        pins = [10]
        pos += 1
        if pos >= len(tokens):
            return pins, pos, False

        r2 = tokens[pos]
        if r2.kind == RollKind.SPARE:
            raise ValueError("A spare ('/') cannot be the first roll of a frame")
        pins.append(10 if r2.kind == RollKind.STRIKE else r2.value)
        pos += 1
        if pos >= len(tokens):
            return pins, pos, False

        r3 = tokens[pos]
        if r2.kind == RollKind.STRIKE:
            # Pins reset after a strike, so r3 stands alone on a fresh rack.
            if r3.kind == RollKind.SPARE:
                raise ValueError("A spare ('/') cannot be the first roll of a frame")
            pins.append(10 if r3.kind == RollKind.STRIKE else r3.value)
        else:
            if r3.kind == RollKind.STRIKE:
                raise ValueError(
                    "Third roll cannot be a strike while pins remain standing"
                )
            if r3.kind == RollKind.SPARE:
                pins.append(10 - r2.value)
            else:
                _check_pair_total(r2.value, r3.value)
                pins.append(r3.value)
        pos += 1
        return pins, pos, True

    # First roll is a number.
    pins = [r1.value]
    pos += 1
    if pos >= len(tokens):
        return pins, pos, False

    r2 = tokens[pos]
    if r2.kind == RollKind.STRIKE:
        raise ValueError("Second roll of a frame cannot be a strike while pins remain standing")

    if r2.kind == RollKind.SPARE:
        pins.append(10 - r1.value)
        pos += 1
        if pos >= len(tokens):
            return pins, pos, False

        r3 = tokens[pos]
        if r3.kind == RollKind.SPARE:
            raise ValueError("A spare ('/') cannot be the first roll of a frame")
        pins.append(10 if r3.kind == RollKind.STRIKE else r3.value)
        pos += 1
        return pins, pos, True

    _check_pair_total(r1.value, r2.value)
    pins.append(r2.value)
    pos += 1
    return pins, pos, True  # open frame: no bonus earned, frame is complete


def score_game(rolls: Sequence[str]) -> List[Optional[int]]:
    """Score a ten-pin bowling game from a flat list of roll strings.

    Returns a list of 10 cumulative scores, one per frame. If the game is
    incomplete, frames that cannot yet be scored (because their bonus rolls
    haven't happened) are returned as None; scoring resumes once enough
    rolls are supplied.

    Raises ValueError for any invalid game (bad symbols, malformed frames,
    illegal bonus rolls, or extra rolls beyond a complete game).
    """
    tokens = _tokenize(rolls)

    frames: List[_Frame] = []
    pos = 0
    for _ in range(NUM_FRAMES - 1):
        result = _read_frame(tokens, pos)
        if result is None:
            break
        frame, pos = result
        frames.append(frame)

    frame10_pins: Optional[List[int]] = None
    frame10_complete = False
    if len(frames) == NUM_FRAMES - 1:
        result10 = _read_tenth_frame(tokens, pos)
        if result10 is not None:
            frame10_pins, pos, frame10_complete = result10
            if frame10_complete and pos < len(tokens):
                raise ValueError(
                    "Unexpected extra roll(s): no more rolls are allowed once "
                    "the game is complete"
                )

    flat_pins: List[int] = []
    frame_bounds: List[Tuple[int, int]] = []
    for frame in frames:
        start = len(flat_pins)
        flat_pins.extend(frame.pins)
        frame_bounds.append((start, len(flat_pins)))
    if frame10_pins is not None:
        flat_pins.extend(frame10_pins)
    elif pos < len(tokens):
        # A dangling first roll of a not-yet-completable next frame still
        # counts toward an earlier strike/spare's bonus lookup.
        flat_pins.extend(10 if tok.kind == RollKind.STRIKE else tok.value for tok in tokens[pos:])

    scores: List[Optional[int]] = [None] * NUM_FRAMES
    running = 0
    for i, frame in enumerate(frames):
        start, end = frame_bounds[i]
        if frame.is_strike:
            if end + 2 > len(flat_pins):
                break
            frame_total = 10 + flat_pins[end] + flat_pins[end + 1]
        elif frame.is_spare:
            if end + 1 > len(flat_pins):
                break
            frame_total = 10 + flat_pins[end]
        else:
            frame_total = sum(frame.pins)
        running += frame_total
        scores[i] = running
    else:
        # All of frames 1-9 were scored; attempt frame 10.
        if frame10_complete:
            running += sum(frame10_pins)
            scores[NUM_FRAMES - 1] = running

    return scores
