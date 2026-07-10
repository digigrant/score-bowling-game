# score-bowling-game

A small Python library that scores a ten-pin bowling game.

Features:
- scoring logic for complete and incomplete games
- validation for input, rolls, frames
- configurable pytest suite with 30 tests, including 2 property-based tests using Hypothesis
- installation scripts for easy setup in Powershell or Bash

## Install

Run the installer script for your shell — it creates a `.venv` virtual
environment and installs the project into it (with pytest as a dev
dependency). Safe to re-run.

Powershell 🪟
```powershell
.\install.ps1
```

Bash 🍎🐧
```bash
./install.sh
```

*Note: The scripts install into `.venv` but don't activate it for you.*

Activate it yourself afterward:

```powershell
.venv\Scripts\Activate.ps1      # PowerShell
```

```bash
source .venv/Scripts/activate   # Git Bash on Windows
source .venv/bin/activate       # macOS/Linux
```

(You can also skip the scripts and install manually:)

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; use .venv\Scripts\activate on cmd/PowerShell
pip install -e ".[dev]"
```

## Usage

```python
from bowling import score_game

rolls = [
    "8", "/", "5", "4", "9", "0", "X", "X", "5", "/",
    "5", "3", "6", "3", "9", "/", "9", "/", "X",
]
score_game(rolls)
# [15, 24, 33, 58, 78, 93, 101, 110, 129, 149]
```

## Input format (Option B: flat list of rolls)

`score_game` takes a single flat, ordered list of roll strings, not grouped
into frames. The caller doesn't need to know frame boundaries; the scorer
figures out where each frame starts and ends.

Valid tokens for each roll:

| Token       | Meaning                                   |
|-------------|--------------------------------------------|
| `"X"`/`"x"` | Strike — all 10 pins on the first roll      |
| `"/"`       | Spare — remaining pins on the second roll   |
| `"0"`–`"9"` | Number of pins knocked down on that roll    |

Example: `["8", "/", "5", "4", "9", "0", "X", "X", "5", "/", "5", "3", "6", "3", "9", "/", "9", "/", "X"]`

## Scoring rules

- **Strike**: 10 + the pins knocked down on the next two rolls.
- **Spare**: 10 + the pins knocked down on the next one roll.
- **Open frame**: just the pins knocked down in that frame.
- **Frame 10**: gets one bonus roll for a spare, or two bonus rolls for a
  strike, played as part of the same frame. Its frame score is simply the
  total pins knocked down across all of its rolls (2 or 3). An open 10th
  frame ends the game with no bonus rolls.

`score_game` returns a list of exactly 10 cumulative scores, one per frame.

### Partial games

`score_game` accepts an in-progress game (fewer rolls than a complete game
requires). A frame is scored as soon as enough rolls exist to fully resolve
it, including any bonus rolls a strike or spare depends on. Frames that
can't be scored yet, and every frame after them, are returned as `None`.

```python
score_game(["8", "/", "5"])   # [15, None, None, None, None, None, None, None, None, None]
score_game(["X"])             # [None, None, None, None, None, None, None, None, None, None]
```

`score_game` is stateless and always calculates scores from scratch. Take your time, finish your game, and call the function again with the full list.

## Validation

`score_game` raises `ValueError` for any invalid game, including:

- A `"/"` (spare) as the first roll of a frame.
- A frame's two rolls totaling more than 10 pins (e.g. `"8", "5"`).
- A second roll of `"X"` when pins already remain standing from the first
  roll of the same frame.
- 10th-frame bonus rolls appearing without being earned (i.e. an open 10th
  frame followed by an extra roll).
- Any roll after the game (frame 10, including its earned bonus rolls) is
  already complete.
- Any character other than `X`/`x`, `/`, or a single digit `0`–`9`.

### Additional assumption

Two plain numeric rolls that happen to sum to 10 (e.g. `"5", "5"`) are
**not** treated as an implicit spare — a spare must be denoted with `"/"`.
This keeps the input notation unambiguous, so `score_game` raises
`ValueError` in that case rather than silently guessing the intent.

## Running tests

```bash
pytest -v
```

`tests/test_scorer.py` - 28 base tests which cover a variety of scenarios, including:
- the example game
- perfect game (300)
- all-spares game
- all open frames
- all gutter balls 😭
- each 10th-frame variant (strike/spare/open)
- partial-game scoring
- validation rules above

`tests/test_property_based.py` - adds 2 [Hypothesis](https://hypothesis.readthedocs.io/)
property-based tests, each generating 100 random examples by default:

- **Complete games**: random but rule-valid complete games (random mixes of
  strikes, spares, and open frames, including all three 10th-frame variants),
  asserting `score_game` never raises, always returns 10 fully resolved
  scores, that the scores are non-decreasing, that no frame's running total
  exceeds `30 * (frame number)`, and that the final score caps out at 300.
- **Incomplete games**: random truncations of those same valid games,
  asserting `score_game` never raises, that a `None` is never followed by a
  non-`None` score, that the same per-frame upper bound holds, and that
  every frame a truncated game *can* score agrees exactly with how the full
  (untruncated) game scores that same frame.

These are slower and randomized, so they're tagged with the `property`
marker. You can filter them out for a fast feedback loop:

```bash
pytest -m "not property"
```

You can also control how many examples each property test runs with `--property-runs`
(default 100, capped at 10000):

```bash
pytest --property-runs=1000
```

Each property test also prints up to 5 of its generated inputs (or all of
them, if run fewer than 5 times) plus the total number of examples it ran,
so you can see the randomization at work. Pytest captures stdout for
passing tests by default, so you won't see this unless you add `-s`:

```bash
pytest -s
```

## CI / branch setup
- `.github/workflows/tests.yml` runs the pytest suite on every pull request targeting `main`.
- `main` is protected: direct pushes are blocked, and merging requires the `test` check to pass (see repo Settings → Branches for the exact rule). Check the Actions tab for some examples of PRs I merged.

# Thank you for taking the time to look!

Author: Grant Joyner (gejoyner@outlook.com)
