import pytest
from hypothesis import settings

MAX_PROPERTY_RUNS = 10000
DEFAULT_PROPERTY_RUNS = 100
SAMPLE_PRINT_LIMIT = 5


def pytest_addoption(parser):
    parser.addoption(
        "--property-runs",
        action="store",
        type=int,
        default=DEFAULT_PROPERTY_RUNS,
        help=(
            "Number of examples to run for each Hypothesis property-based "
            f"test (default: {DEFAULT_PROPERTY_RUNS}, capped at {MAX_PROPERTY_RUNS})."
        ),
    )


def pytest_configure(config):
    runs = max(1, min(config.getoption("--property-runs"), MAX_PROPERTY_RUNS))
    settings.register_profile("cli", max_examples=runs)
    settings.load_profile("cli")


@pytest.fixture
def example_logger(request):
    """Collect a handful of a property test's generated inputs, and report
    how many examples actually ran, so it's visible that inputs are
    randomized and how thoroughly the test ran. Printing is deferred until
    teardown (after the test's pass/fail result is reported) so it doesn't
    get interleaved with per-example output."""
    name = request.node.name
    count = 0
    actual = 0
    samples = []

    def log(value):
        nonlocal count
        nonlocal actual
        count += 1
        actual += 1
        if len(samples) < SAMPLE_PRINT_LIMIT:
            samples.append(f"\t{value}")

    yield log

    print(f"\n[{name}] ran {count} example(s):")
    for sample in samples:
        print(sample)
    if len(samples) < actual:
        print("\t...")
