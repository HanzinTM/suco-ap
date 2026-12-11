"""Envio de teclas para o cliente do Mu Online.

O Mu lê o teclado pelo DirectInput. Uma tecla virtual solta, ou um
WM_KEYDOWN mandado para a janela, costuma ser ignorada. SendInput com
KEYEVENTF_SCANCODE escreve o código de varredura do hardware, que é o
que o jogo vê quando a pessoa aperta Q, W ou E no teclado.

O scan code vem de MapVirtualKeyW, então acompanha o layout ativo. A
tabela fixa é o conjunto 1 da IBM para essas letras, igual no ABNT2 e
no QWERTY americano. É o mesmo caminho da biblioteca pydirectinput; o
código fica aqui para o tempo entre descer e soltar a tecla ser explícito.

A estrutura INPUT abaixo é a do Windows 64 bits (40 bytes). O programa
não tenta contornar proteção que bloqueia teclado simulado.
"""

from __future__ import annotations

import ctypes
import sys
import time

from suco_ap.config import POTION_KEYS

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MAPVK_VK_TO_VSC = 0

# Códigos virtuais estáveis e scan codes do conjunto 1.
VK_CODES = {"q": 0x51, "w": 0x57, "e": 0x45}
SCAN_CODES = {"q": 0x10, "w": 0x11, "e": 0x12}

DWORD = ctypes.c_uint32
WORD = ctypes.c_uint16
LONG = ctypes.c_int32
ULONG_PTR = ctypes.c_uint64


class KEYBDINPUT(ctypes.Structure):
    _fields_ = (
        ("wVk", WORD),
        ("wScan", WORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    )


class MOUSEINPUT(ctypes.Structure):
    _fields_ = (
        ("dx", LONG),
        ("dy", LONG),
        ("mouseData", DWORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    )


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = (
        ("uMsg", DWORD),
        ("wParamL", WORD),
        ("wParamH", WORD),
    )


class INPUTUNION(ctypes.Union):
    _fields_ = (
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    )


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = (
        ("type", DWORD),
        ("u", INPUTUNION),
    )


def scan_code_for(key: str, mapped: int | None = None) -> int:
    """Devolve o scan code da tecla. `mapped` vem do MapVirtualKeyW."""
    normalized = key.strip().lower()
    if normalized not in SCAN_CODES:
        raise ValueError(f"Tecla sem suporte: {key}")
    if mapped:
        return int(mapped) & 0xFF
    return SCAN_CODES[normalized]


def key_events(scan: int) -> tuple[tuple[int, int], tuple[int, int]]:
    """(wScan, dwFlags) para descer e soltar a tecla, sem wVk."""
    code = int(scan) & 0xFF
    return (
        (code, KEYEVENTF_SCANCODE),
        (code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP),
    )


class SendInputSender:
    """Pressiona e solta uma tecla com SendInput e scan code."""

    def __init__(self, sleeper=time.sleep) -> None:
        self._sleep = sleeper
        self._user32 = None

    def tap(self, key: str, hold_ms: int) -> None:
        if sys.platform != "win32":
            raise OSError(
                "O envio de teclas funciona no Windows, que é onde o Mu Online roda."
            )
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            raise OSError("O Suco AP precisa de Windows 64 bits.")
        down, up = key_events(self._scan(key))
        self._send(*down)
        if hold_ms > 0:
            self._sleep(hold_ms / 1000)
        self._send(*up)

    def _scan(self, key: str) -> int:
        user32 = self._library()
        vk = VK_CODES.get(key.strip().lower())
        mapped = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC) if vk is not None else 0
        return scan_code_for(key, mapped or None)

    def _send(self, scan: int, flags: int) -> None:
        event = INPUT()
        event.type = INPUT_KEYBOARD
        event.ki.wVk = 0
        event.ki.wScan = scan
        event.ki.dwFlags = flags
        event.ki.time = 0
        event.ki.dwExtraInfo = 0
        user32 = self._library()
        inserted = user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(event))
        if inserted != 1:
            code = ctypes.get_last_error()
            raise OSError(f"SendInput falhou (código {code}).")

    def _library(self):
        if self._user32 is None:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.SendInput.argtypes = (
                ctypes.c_uint,
                ctypes.POINTER(INPUT),
                ctypes.c_int,
            )
            user32.SendInput.restype = ctypes.c_uint
            user32.MapVirtualKeyW.argtypes = (ctypes.c_uint, ctypes.c_uint)
            user32.MapVirtualKeyW.restype = ctypes.c_uint
            self._user32 = user32
        return self._user32


def supported_potion_keys() -> tuple[str, ...]:
    return POTION_KEYS
