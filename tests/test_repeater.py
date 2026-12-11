import threading
import time

import pytest

from suco_ap.config import KeyBinding
from suco_ap.repeater import Repeater


class ManualClock:
    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


class RecordingSender:
    def __init__(self, clock: ManualClock | None = None) -> None:
        self.clock = clock
        self.events: list[tuple[str, int]] = []
        self._lock = threading.Lock()

    def tap(self, key: str, hold_ms: int) -> None:
        with self._lock:
            self.events.append((key, hold_ms))
        if self.clock is not None and hold_ms > 0:
            self.clock.sleep(hold_ms / 1000)


def _bindings() -> list[KeyBinding]:
    return [
        KeyBinding("q", True, 1000),
        KeyBinding("w", True, 500),
        KeyBinding("e", False, 100),
    ]


def test_each_key_uses_its_own_cooldown():
    clock = ManualClock()
    sender = RecordingSender()
    repeater = Repeater(sender, clock=clock, hold_ms=0, stagger_ms=0)
    repeater.update_bindings(_bindings())
    repeater.arm(0.0)

    repeater.step(0.0)
    assert [event[0] for event in sender.events] == ["q", "w"]

    clock.t = 0.5
    repeater.step(0.5)
    assert [event[0] for event in sender.events] == ["q", "w", "w"]

    clock.t = 1.0
    repeater.step(1.0)
    assert [event[0] for event in sender.events] == ["q", "w", "w", "q", "w"]
    assert "e" not in [event[0] for event in sender.events]


def test_a_late_clock_does_not_burst():
    clock = ManualClock()
    sender = RecordingSender()
    repeater = Repeater(sender, clock=clock, hold_ms=0, stagger_ms=0)
    repeater.update_bindings(_bindings())
    repeater.arm(0.0)
    repeater.step(0.0)
    clock.t = 10.0
    repeater.step(10.0)
    pressed = [event[0] for event in sender.events]
    assert pressed == ["q", "w", "w", "q"]
    assert repeater._next["q"] == pytest.approx(11.0)
    assert repeater._next["w"] == pytest.approx(10.5)


def test_initial_presses_are_staggered():
    clock = ManualClock()
    sender = RecordingSender(clock)
    repeater = Repeater(sender, clock=clock, hold_ms=40, stagger_ms=80)
    repeater.update_bindings(
        [
            KeyBinding("q", True, 1000),
            KeyBinding("w", True, 1000),
            KeyBinding("e", True, 1000),
        ]
    )
    repeater.arm(0.0)
    assert repeater.due_keys(0.0) == ["q"]
    assert repeater._next["w"] == pytest.approx(0.08)
    assert repeater._next["e"] == pytest.approx(0.16)
    repeater.step(0.0)
    assert sender.events == [("q", 40)]
    assert clock.t == pytest.approx(0.04)


def test_enabling_a_key_schedules_it_and_disabling_removes_it():
    clock = ManualClock()
    sender = RecordingSender()
    repeater = Repeater(sender, clock=clock, hold_ms=0, stagger_ms=0)
    repeater.update_bindings(_bindings())
    repeater.arm(0.0)
    clock.t = 2.0
    repeater.update_bindings(
        [
            KeyBinding("q", True, 1000),
            KeyBinding("w", False, 500),
            KeyBinding("e", True, 1000),
        ]
    )
    assert "w" not in repeater._next
    assert repeater._next["e"] == pytest.approx(2.0)
    repeater.step(2.0)
    assert "e" in [event[0] for event in sender.events]
    assert "w" not in [event[0] for event in sender.events]


def test_hold_duration_is_passed_to_the_sender():
    sender = RecordingSender()
    clock = ManualClock()
    repeater = Repeater(sender, clock=clock, hold_ms=55, stagger_ms=0)
    repeater.update_bindings([KeyBinding("q", True, 1000)])
    repeater.arm(0.0)
    repeater.step(0.0)
    assert sender.events == [("q", 55)]


def test_thread_stops_cleanly():
    sender = RecordingSender()
    repeater = Repeater(sender, hold_ms=0, stagger_ms=0)
    repeater.update_bindings(
        [
            KeyBinding("q", True, 30),
            KeyBinding("w", False, 30),
            KeyBinding("e", False, 30),
        ]
    )
    repeater.start()
    deadline = time.monotonic() + 1.0
    while time.monotonic() < deadline and len(sender.events) < 2:
        time.sleep(0.01)
    repeater.stop()
    count = len(sender.events)
    assert count >= 2
    assert {event[0] for event in sender.events} == {"q"}
    time.sleep(0.12)
    assert len(sender.events) == count
    assert not repeater.running


def test_sender_error_stops_the_loop():
    class Boom:
        def tap(self, key: str, hold_ms: int) -> None:
            raise OSError("falhou")

    errors: list[Exception] = []
    repeater = Repeater(Boom(), hold_ms=0, stagger_ms=0, on_error=errors.append)
    repeater.update_bindings([KeyBinding("q", True, 1000)])
    repeater.start()
    assert repeater._thread is not None
    repeater._thread.join(1.0)
    assert errors and isinstance(errors[0], OSError)
    assert not repeater.running
