"""Laço que repete Q, W e E, cada uma no próprio intervalo.

As teclas não descem juntas. Na largada elas saem escalonadas, e se
duas ficarem atrasadas o laço manda uma e só então a outra. Um atraso
grande não vira uma rajada: cada tecla dispara uma vez e o próximo
prazo conta a partir desse aperto.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Sequence

from suco_ap.config import KeyBinding

DEFAULT_STAGGER_MS = 80


class SystemClock:
    def now(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            time.sleep(seconds)


class Repeater:
    def __init__(
        self,
        sender,
        clock: SystemClock | None = None,
        hold_ms: int = 40,
        stagger_ms: int = DEFAULT_STAGGER_MS,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        self.sender = sender
        self.clock = clock or SystemClock()
        self.hold_ms = hold_ms
        self.stagger_ms = stagger_ms
        self.on_error = on_error
        self._bindings: dict[str, KeyBinding] = {}
        self._order: tuple[str, ...] = ()
        self._next: dict[str, float] = {}
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def update_bindings(self, bindings: Sequence[KeyBinding]) -> None:
        with self._lock:
            previous = self._next
            self._bindings = {item.key: item for item in bindings}
            self._order = tuple(item.key for item in bindings)
            enabled = {item.key for item in bindings if item.enabled}
            now = self.clock.now()
            self._next = {
                key: when
                for key, when in previous.items()
                if key in enabled and when != float("inf")
            }
            for key in self._order:
                if key in enabled and key not in self._next:
                    self._next[key] = now
        self._wake.set()

    def arm(self, now: float | None = None) -> None:
        with self._lock:
            self._arm_unlocked(self.clock.now() if now is None else now)

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._wake.clear()
            self._arm_unlocked(self.clock.now())
            self._thread = threading.Thread(
                target=self._loop,
                name="suco-ap-repeater",
                daemon=True,
            )
            self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        self._stop.set()
        self._wake.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout)
        with self._lock:
            if self._thread is thread:
                self._thread = None

    def due_keys(self, now: float) -> list[str]:
        due = [key for key, when in self._next.items() if when <= now + 1e-9]
        due.sort(key=lambda key: (self._next[key], key))
        return due

    def seconds_until_next(self, now: float) -> float | None:
        with self._lock:
            times = [when for when in self._next.values() if when != float("inf")]
        if not times:
            return None
        return max(0.0, min(times) - now)

    def step(self, now: float) -> None:
        with self._lock:
            due = self.due_keys(now)
            cooldowns = {key: self._bindings[key].cooldown_ms for key in due}
            for key in due:
                self._next[key] = float("inf")
        for key in due:
            if self._stop.is_set():
                return
            pressed_at = self.clock.now()
            self.sender.tap(key, self.hold_ms)
            with self._lock:
                binding = self._bindings.get(key)
                if binding is None or not binding.enabled:
                    self._next.pop(key, None)
                else:
                    self._next[key] = pressed_at + cooldowns[key] / 1000

    def _arm_unlocked(self, now: float) -> None:
        self._next = {}
        offset = 0.0
        gap = self.stagger_ms / 1000
        for key in self._order:
            binding = self._bindings.get(key)
            if binding is None or not binding.enabled:
                continue
            self._next[key] = now + offset
            offset += gap

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.step(self.clock.now())
            except Exception as exc:
                handler = self.on_error
                if handler is not None:
                    handler(exc)
                self._stop.set()
                break
            if self._stop.is_set():
                break
            wait = self.seconds_until_next(self.clock.now())
            delay = 0.1 if wait is None else min(wait, 0.05)
            if self._wake.wait(timeout=delay):
                self._wake.clear()
