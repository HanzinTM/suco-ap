import ctypes
import sys

import pytest

from suco_ap.sender import (
    INPUT,
    KEYBDINPUT,
    KEYEVENTF_KEYUP,
    KEYEVENTF_SCANCODE,
    SCAN_CODES,
    SendInputSender,
    choose_window,
    key_events,
    key_message_lparam,
    scan_code_for,
)


def test_scan_codes_match_the_hardware_positions():
    assert scan_code_for("q") == 0x10
    assert scan_code_for("W") == 0x11
    assert scan_code_for("e") == 0x12
    assert scan_code_for("q", mapped=0x21) == 0x21


def test_unknown_key_is_rejected():
    with pytest.raises(ValueError):
        scan_code_for("f8")


def test_events_use_scan_code_without_a_virtual_key():
    down, up = key_events(SCAN_CODES["q"])
    assert down == (0x10, KEYEVENTF_SCANCODE)
    assert up == (0x10, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP)


def test_input_struct_matches_win64_sendinput():
    assert ctypes.sizeof(KEYBDINPUT) == 24
    assert KEYBDINPUT.wVk.offset == 0
    assert KEYBDINPUT.wScan.offset == 2
    assert KEYBDINPUT.dwFlags.offset == 4
    assert KEYBDINPUT.dwExtraInfo.offset == 16
    assert ctypes.sizeof(INPUT) == 40
    assert INPUT.type.offset == 0
    assert INPUT.u.offset == 8


def test_message_lparam_marks_the_key_up_transition():
    down = key_message_lparam(0x10, key_up=False)
    up = key_message_lparam(0x10, key_up=True)
    assert down & 0xFFFF == 1
    assert (down >> 16) & 0xFF == 0x10
    assert down & 0xC0000000 == 0
    assert up & 0xC0000000 == 0xC0000000


def test_choose_window_prefers_exact_title_then_mu_substring():
    titles = ["Bloco de notas", "MU Online", "MuMaker"]
    assert choose_window(titles, "MU Online") == "MU Online"
    assert choose_window(titles, "mu") == "MU Online"
    assert choose_window(titles, "arena") is None
    assert choose_window(titles, "  ") is None


def test_sender_refuses_to_run_off_windows():
    if sys.platform == "win32":
        pytest.skip("este ambiente é Windows")
    with pytest.raises(OSError, match="Windows"):
        SendInputSender().tap("q", 0)
