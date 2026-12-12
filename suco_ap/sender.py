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


WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101


def key_events(scan: int) -> tuple[tuple[int, int], tuple[int, int]]:
    """(wScan, dwFlags) para descer e soltar a tecla, sem wVk."""
    code = int(scan) & 0xFF
    return (
        (code, KEYEVENTF_SCANCODE),
        (code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP),
    )


def key_message_lparam(scan: int, *, key_up: bool) -> int:
    """lParam de WM_KEYDOWN/WM_KEYUP: repetição 1, scan code e a transição."""
    value = 1 | ((int(scan) & 0xFF) << 16)
    if key_up:
        value |= (1 << 30) | (1 << 31)
    return value


def choose_window(titles: list[str], query: str) -> str | None:
    """Prefere título igual ao texto; senão, o primeiro que o contém."""
    needle = query.strip()
    if not needle:
        return None
    folded = needle.casefold()
    for title in titles:
        if title.casefold() == folded:
            return title
    for title in titles:
        if folded in title.casefold():
            return title
    return None


class KeySender:
    """Envia Q, W ou E pelo modo escolhido na configuração."""

    def __init__(
        self,
        method: str = "scancode",
        window_title: str = "MU",
        sleeper=time.sleep,
        logger=None,
    ) -> None:
        self.method = method
        self.window_title = window_title
        self._sleep = sleeper
        self.logger = logger
        self._user32 = None

    def tap(self, key: str, hold_ms: int) -> None:
        method = self.method
        try:
            self._require_windows()
            if method == "message":
                self._tap_message(key, hold_ms)
            elif method == "keybd_event":
                self._tap_keybd_event(key, hold_ms)
            elif method == "vk_scancode":
                self._tap_sendinput(key, hold_ms, scancode_only=False)
            else:
                self._tap_sendinput(key, hold_ms, scancode_only=True)
        except Exception as exc:
            self._log(f"falha ao enviar {key} metodo={method}: {exc}")
            raise
        self._log(f"envio {key} metodo={method} toque={hold_ms}ms janela={self.window_title}")

    def _tap_sendinput(self, key: str, hold_ms: int, *, scancode_only: bool) -> None:
        vk, scan = self._codes(key)
        if scancode_only:
            self._send_input(0, scan, KEYEVENTF_SCANCODE)
            self._hold(hold_ms)
            self._send_input(0, scan, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP)
            return
        self._send_input(vk, scan, 0)
        self._hold(hold_ms)
        self._send_input(vk, scan, KEYEVENTF_KEYUP)

    def _tap_keybd_event(self, key: str, hold_ms: int) -> None:
        vk, scan = self._codes(key)
        user32 = self._library()
        user32.keybd_event(vk, scan, 0, 0)
        self._hold(hold_ms)
        user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)

    def _tap_message(self, key: str, hold_ms: int) -> None:
        hwnd = find_hwnd(self.window_title)
        if not hwnd:
            raise OSError(
                f"Não achei uma janela com “{self.window_title}” no título."
            )
        vk, scan = self._codes(key)
        user32 = self._library()
        user32.PostMessageW(hwnd, WM_KEYDOWN, vk, key_message_lparam(scan, key_up=False))
        self._hold(hold_ms)
        user32.PostMessageW(hwnd, WM_KEYUP, vk, key_message_lparam(scan, key_up=True))

    def _codes(self, key: str) -> tuple[int, int]:
        normalized = key.strip().lower()
        vk = VK_CODES.get(normalized)
        if vk is None:
            raise ValueError(f"Tecla sem suporte: {key}")
        user32 = self._library()
        mapped = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)
        return vk, scan_code_for(normalized, mapped or None)

    def _send_input(self, vk: int, scan: int, flags: int) -> None:
        event = INPUT()
        event.type = INPUT_KEYBOARD
        event.ki.wVk = vk
        event.ki.wScan = scan
        event.ki.dwFlags = flags
        event.ki.time = 0
        event.ki.dwExtraInfo = 0
        inserted = self._library().SendInput(1, ctypes.byref(event), ctypes.sizeof(event))
        if inserted != 1:
            code = ctypes.get_last_error()
            raise OSError(f"SendInput falhou (código {code}).")

    def _hold(self, hold_ms: int) -> None:
        if hold_ms > 0:
            self._sleep(hold_ms / 1000)

    def _require_windows(self) -> None:
        if sys.platform != "win32":
            raise OSError(
                "O envio de teclas funciona no Windows, que é onde o Mu Online roda."
            )
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            raise OSError("O Suco AP precisa de Windows 64 bits.")

    def _log(self, message: str) -> None:
        logger = self.logger
        if logger is not None:
            logger.write(message)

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
            user32.keybd_event.argtypes = (
                ctypes.c_ubyte,
                ctypes.c_ubyte,
                DWORD,
                ULONG_PTR,
            )
            user32.keybd_event.restype = None
            user32.PostMessageW.argtypes = (
                ctypes.c_void_p,
                ctypes.c_uint,
                ctypes.c_size_t,
                ctypes.c_size_t,
            )
            user32.PostMessageW.restype = ctypes.c_int
            self._user32 = user32
        return self._user32


class SendInputSender(KeySender):
    """Compatível com o modo antigo: SendInput só com scan code."""

    def __init__(self, sleeper=time.sleep) -> None:
        super().__init__(method="scancode", sleeper=sleeper)


def list_window_titles() -> list[str]:
    return [title for _hwnd, title in list_open_windows()]


def find_hwnd(query: str) -> int:
    windows = list_open_windows()
    chosen = choose_window([title for _hwnd, title in windows], query)
    if chosen is None:
        return 0
    for hwnd, title in windows:
        if title == chosen:
            return hwnd
    return 0


def list_open_windows() -> list[tuple[int, str]]:
    if sys.platform != "win32":
        return []
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.IsWindowVisible.argtypes = (ctypes.c_void_p,)
    user32.IsWindowVisible.restype = ctypes.c_int
    user32.GetWindowTextLengthW.argtypes = (ctypes.c_void_p,)
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int)
    user32.GetWindowTextW.restype = ctypes.c_int
    found: list[tuple[int, str]] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        title = buffer.value.strip()
        if title:
            found.append((int(hwnd) or hwnd, title))
        return True

    user32.EnumWindows.argtypes = (
        ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p),
        ctypes.c_void_p,
    )
    user32.EnumWindows.restype = ctypes.c_int
    user32.EnumWindows(callback, 0)
    return found


def supported_potion_keys() -> tuple[str, ...]:
    return POTION_KEYS
