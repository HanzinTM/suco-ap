"""Nomes de tecla, sem depender do gancho global.

O pynput entrega objetos diferentes para letra e para tecla especial.
Aqui a conversão vira um nome estável ("f8", "q", "space") que a
configuração grava e a interface mostra.
"""

from __future__ import annotations

import time

MODIFIER_KEYS = frozenset(
    {
        "ctrl",
        "ctrl_l",
        "ctrl_r",
        "alt",
        "alt_l",
        "alt_r",
        "alt_gr",
        "shift",
        "shift_l",
        "shift_r",
        "cmd",
        "cmd_l",
        "cmd_r",
    }
)

_FRIENDLY = {
    "esc": "Esc",
    "space": "Espaço",
    "tab": "Tab",
    "enter": "Enter",
    "backspace": "Backspace",
    "caps_lock": "Caps Lock",
    "delete": "Delete",
    "insert": "Insert",
    "home": "Home",
    "end": "End",
    "page_up": "Page Up",
    "page_down": "Page Down",
    "up": "Seta cima",
    "down": "Seta baixo",
    "left": "Seta esquerda",
    "right": "Seta direita",
    "pause": "Pause",
    "print_screen": "Print Screen",
    "menu": "Menu",
    "scroll_lock": "Scroll Lock",
    "num_lock": "Num Lock",
    "xbutton1": "Botão lateral 1",
    "xbutton2": "Botão lateral 2",
}


def is_modifier(name: str) -> bool:
    return name.lower() in MODIFIER_KEYS


def display_hotkey(name: str) -> str:
    token = name.strip().lower()
    if token in _FRIENDLY:
        return _FRIENDLY[token]
    if len(token) == 1:
        return token.upper()
    if token.startswith("f") and token[1:].isdigit():
        return token.upper()
    return token


def name_from_key_event(key: object) -> str | None:
    char = getattr(key, "char", None)
    if isinstance(char, str) and char:
        if char == " ":
            return "space"
        if len(char) == 1 and char.isprintable():
            return char.lower()
    name = getattr(key, "name", None)
    if isinstance(name, str) and name:
        return name.lower()
    return None


def classify_capture(name: str) -> str:
    """'ignore' para modificadora, 'cancel' para Esc, 'accept' para o resto."""
    if is_modifier(name):
        return "ignore"
    if name == "esc":
        return "cancel"
    return "accept"


class EdgeFilter:
    """Ignora a repetição automática do teclado no mesmo atalho."""

    def __init__(self, gap: float = 0.3, clock=time.monotonic) -> None:
        self.gap = gap
        self.clock = clock
        self._last: dict[str, float] = {}

    def allow(self, name: str) -> bool:
        now = self.clock()
        last = self._last.get(name)
        self._last[name] = now
        if last is None:
            return True
        return now - last >= self.gap
