"""Control time in tests instead of waiting for it.

Run it on its own, on invented data, with no network:

    python3 -I -m pytest time-control-example.py -q

Three patterns from references/fast-reliable-tests.md:
  1. an injected clock and sleep, so a retry with a 30 s delay costs nothing;
  2. a poll bounded by a deadline in seconds, not by an attempt count;
  3. a test that asserts the result, not how long it took.
"""

from __future__ import annotations

import time
from collections.abc import Callable


class FakeClock:
    """A clock that only the test moves. `sleep` advances it instead of waiting."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def retry(
    action: Callable[[], str],
    *,
    attempts: int = 4,
    delay: float = 30.0,  # the production default; tests pass a clock instead
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    """Call `action` until it succeeds, waiting `delay` seconds between tries."""
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            return action()
        except ConnectionError as error:
            last = error
            if attempt < attempts - 1:
                sleep(delay)
    raise TimeoutError(f"gave up after {attempts} attempts") from last


def wait_until(
    condition: Callable[[], bool],
    *,
    timeout: float = 10.0,
    interval: float = 0.01,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Poll until `condition()` holds or `timeout` seconds pass. Returns at once when it holds."""
    deadline = clock() + timeout
    while True:
        if condition():
            return True
        if clock() >= deadline:
            return False
        sleep(interval)


def test_retry_succeeds_without_waiting_thirty_seconds() -> None:
    clock = FakeClock()
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("invented failure")
        return "ok"

    assert retry(flaky, sleep=clock.sleep) == "ok"
    assert clock.sleeps == [30.0, 30.0]  # asserts the policy, costs no real time


def test_retry_gives_up_after_the_last_attempt() -> None:
    clock = FakeClock()

    def always_down() -> str:
        raise ConnectionError("invented failure")

    try:
        retry(always_down, attempts=3, sleep=clock.sleep)
    except TimeoutError as error:
        assert "3 attempts" in str(error)
    else:  # pragma: no cover
        raise AssertionError("retry should have raised")
    assert len(clock.sleeps) == 2  # no sleep after the final attempt


def test_the_production_default_is_still_thirty_seconds() -> None:
    import inspect

    assert inspect.signature(retry).parameters["delay"].default == 30.0


def test_wait_until_returns_as_soon_as_the_condition_holds() -> None:
    clock = FakeClock()
    ticks = {"n": 0}

    def ready() -> bool:
        ticks["n"] += 1
        return ticks["n"] >= 5

    assert wait_until(ready, timeout=60, clock=clock.monotonic, sleep=clock.sleep) is True
    assert clock.now < 1.0  # four short sleeps, nowhere near the 60 s deadline


def test_wait_until_reports_a_missed_deadline() -> None:
    clock = FakeClock()
    assert wait_until(lambda: False, timeout=2.0, interval=0.5, clock=clock.monotonic, sleep=clock.sleep) is False
    assert clock.now >= 2.0
