"""Códigos virtuais usados na leitura do atalho, sem chamar o Windows.

GetAsyncKeyState enxerga o teclado físico mesmo quando o Mu Online está
na frente e engole o gancho do pynput. Os botões laterais do mouse
entram aqui porque muitos clientes não os capturam.
"""

from __future__ import annotations

VK_XBUTTON1 = 0x05
VK_XBUTTON2 = 0x06

_SPECIAL = {
    "xbutton1": VK_XBUTTON1,
    "xbutton2": VK_XBUTTON2,
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "esc": 0x1B,
    "backspace": 0x08,
    "pause": 0x13,
    "insert": 0x2D,
    "delete": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "page_up": 0x21,
    "page_down": 0x22,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
}


def virtual_key(name: str) -> int | None:
    token = name.strip().lower()
    if token in _SPECIAL:
        return _SPECIAL[token]
    if len(token) == 1 and "a" <= token <= "z":
        return ord(token.upper())
    if len(token) == 1 and token.isdigit():
        return ord(token)
    if token.startswith("f") and token[1:].isdigit():
        number = int(token[1:])
        if 1 <= number <= 24:
            return 0x70 + number - 1
    return None


def polled_keys() -> tuple[tuple[str, int], ...]:
    names = ["xbutton1", "xbutton2", "space", "tab", "enter", "esc", "backspace", "pause"]
    names += ["insert", "delete", "home", "end", "page_up", "page_down"]
    names += ["up", "down", "left", "right"]
    names += [f"f{number}" for number in range(1, 13)]
    names += [chr(code) for code in range(ord("a"), ord("z") + 1)]
    names += [str(number) for number in range(10)]
    found: list[tuple[str, int]] = []
    for name in names:
        vk = virtual_key(name)
        if vk is not None:
            found.append((name, vk))
    return tuple(found)
