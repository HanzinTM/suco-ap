"""Lê o teclado por amostragem, sem gancho global.

Um cliente com foco exclusivo, ou com anti-cheat, costuma engolir o
gancho WH_KEYBOARD_LL. GetAsyncKeyState continua vendo a tecla física.
A amostra roda a cada poucos milissegundos e só avisa na borda de subida,
para segurar a tecla não disparar o atalho o tempo todo.
"""

from __future__ import annotations

import ctypes
import sys
import threading
from collections.abc import Callable, Iterable

from suco_ap.keycodes import polled_keys

POLL_INTERVAL_S = 0.012


class KeyEdgeTracker:
    """Guarda o que está abaixado e devolve só o que acabou de descer."""

    def __init__(self) -> None:
        self.held: set[str] = set()

    def update(self, down: Iterable[str]) -> list[str]:
        current = set(down)
        pressed = sorted(name for name in current if name not in self.held)
        self.held = current
        return pressed


def async_key_down(vk: int) -> bool:
    if sys.platform != "win32":
        return False
    user32 = _user32()
    state = user32.GetAsyncKeyState(int(vk))
    return bool(state & 0x8000)


class AsyncKeyPoller:
    def __init__(
        self,
        on_press: Callable[[str], None],
        reader: Callable[[int], bool] | None = None,
        interval: float = POLL_INTERVAL_S,
        keys: tuple[tuple[str, int], ...] | None = None,
    ) -> None:
        self._on_press = on_press
        self._reader = reader or async_key_down
        self.interval = interval
        self._keys = keys if keys is not None else polled_keys()
        self._edges = KeyEdgeTracker()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def poll_once(self) -> list[str]:
        down = {name for name, vk in self._keys if self._reader(vk)}
        pressed = self._edges.update(down)
        for name in pressed:
            self._on_press(name)
        return pressed

    def start(self) -> None:
        if self.running:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="suco-ap-poll", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 1.0) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout)
        if self._thread is thread:
            self._thread = None

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.poll_once()
            except Exception:
                # Uma falha de leitura não pode derrubar o atalho.
                pass
            self._stop.wait(self.interval)


_USER32 = None


def _user32():
    global _USER32
    if _USER32 is None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
        user32.GetAsyncKeyState.restype = ctypes.c_short
        _USER32 = user32
    return _USER32
