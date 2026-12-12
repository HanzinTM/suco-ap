"""Atalho global que funciona com o Mu Online em foco.

O pynput instala um gancho de baixo nível. Vários clientes engolem esse
gancho quando a janela do jogo está na frente. Por isso o caminho padrão
é amostrar GetAsyncKeyState num fio à parte. Os dois podem rodar juntos;
o filtro de borda evita ligar e desligar duas vezes no mesmo aperto.
Os botões laterais do mouse também servem de atalho.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from pynput import keyboard

from suco_ap.hotkey_names import EdgeFilter, classify_capture, is_modifier, name_from_key_event
from suco_ap.poller import AsyncKeyPoller


class HotkeyService:
    def __init__(
        self,
        on_toggle: Callable[[], None],
        on_start: Callable[[], None],
        on_stop: Callable[[], None],
        on_capture: Callable[[str], None],
        on_detected: Callable[[str], None] | None = None,
        poller: AsyncKeyPoller | None = None,
    ) -> None:
        self._on_toggle = on_toggle
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_capture = on_capture
        self._on_detected = on_detected
        self._mode = "toggle"
        self._toggle = "f8"
        self._start = "f8"
        self._stop = "f9"
        self._capturing = False
        self._edges = EdgeFilter()
        self._lock = threading.Lock()
        self._listener: keyboard.Listener | None = None
        self._poller = poller
        self._started = False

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
        poller = self._poller
        poller_on = poller is not None and poller.running
        listener = self._listener
        hook_on = listener is not None and bool(getattr(listener, "running", False))
        return poller_on or hook_on

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        try:
            listener = keyboard.Listener(on_press=self._on_press)
            listener.daemon = True
            listener.start()
            self._listener = listener
        except Exception:
            self._listener = None
        if self._poller is None:
            self._poller = AsyncKeyPoller(on_press=self._handle_name)
        self._poller.start()
        if not self.listening:
            self._started = False
            raise OSError("Não foi possível ler o teclado para o atalho.")

    def stop(self) -> None:
        self._started = False
        listener = self._listener
        self._listener = None
        if listener is not None:
            listener.stop()
        if self._poller is not None:
            self._poller.stop()

    def _on_press(self, key) -> None:
        name = name_from_key_event(key)
        if name is None:
            return
        self._handle_name(name)

    def _handle_name(self, name: str) -> None:
        if is_modifier(name):
            return
        with self._lock:
            if self._capturing:
                decision = classify_capture(name)
                if decision == "ignore":
                    return
                self._capturing = False
            else:
                watched = {self._toggle} if self._mode == "toggle" else {self._start, self._stop}
                if name not in watched:
                    return
                decision = "hotkey"
            mode = self._mode
            toggle = self._toggle
            start = self._start
            stop = self._stop
            if not self._edges.allow(name):
                return
        if decision == "cancel":
            self._notify(name)
            self._on_capture("")
            return
        if decision == "accept":
            self._notify(name)
            self._on_capture(name)
            return
        self._notify(name)
        if mode == "toggle" and name == toggle:
            self._on_toggle()
        elif mode == "separate" and name == start:
            self._on_start()
        elif mode == "separate" and name == stop:
            self._on_stop()

    def _notify(self, name: str) -> None:
        callback = self._on_detected
        if callback is not None:
            callback(name)
