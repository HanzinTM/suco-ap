import json
import sys

import pytest

from suco_ap.config import (
    DEFAULT_COOLDOWN_MS,
    ConfigError,
    config_from_dict,
    default_config,
    default_config_path,
    describe_active,
    load_config,
    parse_cooldown_ms,
    parse_hold_ms,
    parse_hotkey,
    parse_send_method,
    parse_window_title,
    save_config,
)


def test_default_enables_potion_keys():
    config = default_config()
    assert [item.key for item in config.keys] == ["q", "w", "e"]
    assert all(item.enabled for item in config.keys)
    assert all(item.cooldown_ms == DEFAULT_COOLDOWN_MS for item in config.keys)
    assert config.hotkey_mode == "toggle"
    assert config.toggle_hotkey == "f8"


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "config.json"
    original = default_config()
    changed = config_from_dict(
        {
            "hold_ms": 60,
            "hotkey_mode": "separate",
            "toggle_hotkey": "f6",
            "start_hotkey": "f6",
            "stop_hotkey": "f7",
            "keys": [
                {"key": "q", "enabled": False, "cooldown_ms": 250},
                {"key": "e", "enabled": True, "cooldown_ms": 800},
            ],
        }
    )
    save_config(changed, path)
    assert not path.with_suffix(".json.tmp").exists()
    loaded = load_config(path)
    assert loaded == changed
    assert loaded.binding("w").enabled is True
    assert loaded.binding("w").cooldown_ms == DEFAULT_COOLDOWN_MS
    assert json.loads(path.read_text(encoding="utf-8"))["version"] == 1


def test_missing_file_returns_default(tmp_path):
    assert load_config(tmp_path / "ausente.json") == default_config()


def test_corrupt_file_returns_default(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{não é json", encoding="utf-8")
    assert load_config(path) == default_config()


def test_load_clamps_out_of_range_values():
    loaded = config_from_dict(
        {
            "hold_ms": -3,
            "hotkey_mode": "outro",
            "toggle_hotkey": "q",
            "start_hotkey": "pause",
            "stop_hotkey": "pause",
            "keys": [{"key": "q", "enabled": "não", "cooldown_ms": 3}],
        }
    )
    assert loaded.hold_ms == 0
    assert loaded.hotkey_mode == "toggle"
    assert loaded.toggle_hotkey == "f8"
    assert loaded.binding("q").enabled is False
    assert loaded.binding("q").cooldown_ms == 5
    assert loaded.start_hotkey != loaded.stop_hotkey


def test_config_path_follows_environment(monkeypatch, tmp_path):
    target = tmp_path / "custom.json"
    monkeypatch.setenv("SUCO_AP_CONFIG", str(target))
    assert default_config_path() == target
    save_config(default_config())
    assert load_config() == default_config()


def test_windows_config_path_uses_appdata(monkeypatch, tmp_path):
    monkeypatch.delenv("SUCO_AP_CONFIG", raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert default_config_path() == tmp_path / "SucoAP" / "config.json"


@pytest.mark.parametrize(
    "raw",
    ["abc", "4", "600001", "", "1000.5", "  "],
)
def test_parse_cooldown_rejects_bad_values(raw):
    with pytest.raises(ConfigError):
        parse_cooldown_ms(raw)


def test_parse_cooldown_accepts_bounds():
    assert parse_cooldown_ms(" 5 ") == 5
    assert parse_cooldown_ms("600000") == 600_000


def test_parse_hold_and_hotkey():
    assert parse_hold_ms("0") == 0
    assert parse_hold_ms("40") == 40
    with pytest.raises(ConfigError):
        parse_hold_ms("-1")
    assert parse_hotkey(" F8 ") == "f8"
    with pytest.raises(ConfigError):
        parse_hotkey("q")
    with pytest.raises(ConfigError):
        parse_hotkey("shift_l")


def test_send_method_and_window_title_roundtrip_and_fallback():
    loaded = config_from_dict({"send_method": "message", "window_title": "Mu Online"})
    assert loaded.send_method == "message"
    assert loaded.window_title == "Mu Online"
    fallback = config_from_dict({"send_method": "driver", "window_title": "  "})
    assert fallback.send_method == "scancode"
    assert fallback.window_title == "MU"
    assert parse_send_method("keybd_event") == "keybd_event"
    assert parse_window_title(" MU ") == "MU"
    with pytest.raises(ConfigError):
        parse_send_method("injetor")


def test_describe_active_lists_enabled_keys():
    keys = default_config().keys
    assert describe_active(keys) == "Pressionando Q, W e E."
    only_q = tuple(
        item if item.key != "q" else type(item)(item.key, False, item.cooldown_ms)
        for item in keys
    )
    # q disabled, w and e stay on
    assert describe_active(only_q) == "Pressionando W e E."
    none = tuple(type(item)(item.key, False, item.cooldown_ms) for item in keys)
    assert describe_active(none) == "Nenhuma tecla está marcada."
