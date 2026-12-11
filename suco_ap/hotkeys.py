"""Atalho global que funciona com o Mu Online em foco.

No Windows o pynput instala um gancho de baixo nível (WH_KEYBOARD_LL).
Se o jogo estiver elevado, o Windows só entrega esse gancho para um
processo elevado também. Por isso o Suco AP precisa ser aberto como
administrador quando o cliente do Mu foi aberto assim.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from pynput import keyboard

from suco_ap.hotkey_names import EdgeFilter, classify_capture, is_modifier, name_from_key_event


class HotkeyService:
    def __init__(
        self,
        on_toggle: Callable[[], None],
        on_start: Callable[[], None],
        on_stop: Callable[[], None],
        on_capture: Callable[[str], None],
    ) -> None:
        self._on_toggle = on_toggle
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_capture = on_capture
        self._mode = "toggle"
        self._toggle = "f8"
        self._start = "f8"
        self._stop = "f9"
        self._capturing = False
        self._edges = EdgeFilter()
        self._lock = threading.Lock()
        self._listener: keyboard.Listener | None = None

    def configure(self, mode: str, toggle: str, start: str, stop: str) -> None:
        with self._lock:
            self._mode = mode
            self._toggle = toggle
            self._start = start
            self._stop = stop

    def arm_capture(self) -> None:
        with self._lock:
            self._capturing = True

    def cancel_capture(self) -> None:
        with self._lock:
            self._capturing = False

    @property
    def listening(self) -> bool:
        listener = self._listener
        return listener is not None and listener.running

    def start(self) -> None:
        if self._listener is not None:
            return
        listener = keyboard.Listener(on_press=self._on_press)
        listener.daemon = True
        listener.start()
        self._listener = listener

    def stop(self) -> None:
        listener = self._listener
        self._listener = None
        if listener is not None:
            listener.stop()

    def _on_press(self, key) -> None:
        name = name_from_key_event(key)
        if name is None or is_modifier(name):
            return
        with self._lock:
            capturing = self._capturing
            if capturing:
                decision = classify_capture(name)
                if decision == "ignore":
                    return
                self._capturing = False
                mode = self._mode
                toggle = self._toggle
                start = self._start
                stop = self._stop
            else:
                decision = "hotkey"
                mode = self._mode
                toggle = self._toggle
                start = self._start
                stop = self._stop
        if decision == "cancel":
            self._edges.allow(name)
            self._on_capture("")
            return
        if decision == "accept":
            self._edges.allow(name)
            self._on_capture(name)
            return
        if not self._edges.allow(name):
            return
        if mode == "toggle" and name == toggle:
            self._on_toggle()
        elif mode == "separate" and name == start:
            self._on_start()
        elif mode == "separate" and name == stop:
            self._on_stop()
