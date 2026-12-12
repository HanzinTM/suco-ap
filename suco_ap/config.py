"""Leitura e gravação da configuração local do Suco AP.

O arquivo é JSON. No Windows ele fica em %APPDATA%\\SucoAP\\config.json.
A variável SUCO_AP_CONFIG troca esse caminho, o que os testes usam.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from suco_ap.hotkey_names import is_modifier

POTION_KEYS: tuple[str, ...] = ("q", "w", "e")

MIN_COOLDOWN_MS = 5
MAX_COOLDOWN_MS = 600_000
DEFAULT_COOLDOWN_MS = 1000

MIN_HOLD_MS = 0
MAX_HOLD_MS = 200
DEFAULT_HOLD_MS = 40

DEFAULT_TOGGLE_HOTKEY = "f8"
DEFAULT_START_HOTKEY = "f8"
DEFAULT_STOP_HOTKEY = "f9"

SEND_METHODS = ("scancode", "vk_scancode", "keybd_event", "message")
DEFAULT_SEND_METHOD = "scancode"
DEFAULT_WINDOW_TITLE = "MU"

HOTKEY_MODES = ("toggle", "separate")


class ConfigError(ValueError):
    """Valor recusado pela interface, com mensagem em português."""


@dataclass(frozen=True)
class KeyBinding:
    key: str
    enabled: bool
    cooldown_ms: int


@dataclass(frozen=True)
class AppConfig:
    keys: tuple[KeyBinding, ...]
    hold_ms: int
    hotkey_mode: str
    toggle_hotkey: str
    start_hotkey: str
    stop_hotkey: str
    send_method: str
    window_title: str

    def binding(self, key: str) -> KeyBinding:
        for item in self.keys:
            if item.key == key:
                return item
        raise KeyError(key)

    def to_dict(self) -> dict:
        return {
            "version": 1,
            "hold_ms": self.hold_ms,
            "hotkey_mode": self.hotkey_mode,
            "toggle_hotkey": self.toggle_hotkey,
            "start_hotkey": self.start_hotkey,
            "stop_hotkey": self.stop_hotkey,
            "send_method": self.send_method,
            "window_title": self.window_title,
            "keys": [
                {
                    "key": item.key,
                    "enabled": item.enabled,
                    "cooldown_ms": item.cooldown_ms,
                }
                for item in self.keys
            ],
        }


def default_config() -> AppConfig:
    keys = tuple(
        KeyBinding(key=name, enabled=True, cooldown_ms=DEFAULT_COOLDOWN_MS)
        for name in POTION_KEYS
    )
    return AppConfig(
        keys=keys,
        hold_ms=DEFAULT_HOLD_MS,
        hotkey_mode="toggle",
        toggle_hotkey=DEFAULT_TOGGLE_HOTKEY,
        start_hotkey=DEFAULT_START_HOTKEY,
        stop_hotkey=DEFAULT_STOP_HOTKEY,
        send_method=DEFAULT_SEND_METHOD,
        window_title=DEFAULT_WINDOW_TITLE,
    )


def default_config_path() -> Path:
    override = os.environ.get("SUCO_AP_CONFIG")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        root = os.environ.get("APPDATA")
        base = Path(root) if root else Path.home() / "AppData" / "Roaming"
        return base / "SucoAP" / "config.json"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "suco-ap" / "config.json"


def parse_cooldown_ms(value: str) -> int:
    return _parse_range(
        value,
        minimum=MIN_COOLDOWN_MS,
        maximum=MAX_COOLDOWN_MS,
        invalid="Informe o intervalo em milissegundos, só com números.",
        out_of_range=(
            f"O intervalo precisa ficar entre {MIN_COOLDOWN_MS} e {MAX_COOLDOWN_MS} ms."
        ),
    )


def parse_hold_ms(value: str) -> int:
    return _parse_range(
        value,
        minimum=MIN_HOLD_MS,
        maximum=MAX_HOLD_MS,
        invalid="Informe a duração do toque em milissegundos, só com números.",
        out_of_range=(
            f"A duração do toque precisa ficar entre {MIN_HOLD_MS} e {MAX_HOLD_MS} ms."
        ),
    )


def parse_hotkey(value: str) -> str:
    name = str(value).strip().lower()
    if not name or is_modifier(name):
        raise ConfigError("Escolha uma tecla que não seja só modificadora.")
    if any(character not in "abcdefghijklmnopqrstuvwxyz0123456789_" for character in name):
        raise ConfigError("Esse atalho não é uma tecla reconhecida.")
    if name in POTION_KEYS:
        raise ConfigError("Q, W e E são as poções. Escolha outro atalho, como F8.")
    if len(name) > 24:
        raise ConfigError("Esse atalho é longo demais.")
    return name


def parse_send_method(value: str) -> str:
    method = str(value).strip().lower()
    if method not in SEND_METHODS:
        raise ConfigError("Escolha um modo de envio da lista.")
    return method


def parse_window_title(value: str) -> str:
    text = str(value).strip()
    if not text:
        raise ConfigError("Informe parte do título da janela do Mu, por exemplo MU.")
    if len(text) > 200:
        raise ConfigError("O título da janela é longo demais.")
    return text


def load_config(path: Path | None = None) -> AppConfig:
    target = path if path is not None else default_config_path()
    if not target.exists():
        return default_config()
    try:
        raw = target.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return default_config()
    try:
        return config_from_dict(data)
    except (TypeError, ValueError):
        return default_config()


def save_config(config: AppConfig, path: Path | None = None) -> Path:
    target = path if path is not None else default_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(config.to_dict(), ensure_ascii=False, indent=2) + "\n"
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(target)
    return target


def config_from_dict(data: object) -> AppConfig:
    base = default_config()
    if not isinstance(data, dict):
        raise ValueError("configuração inválida")
    mode = data.get("hotkey_mode", base.hotkey_mode)
    if mode not in HOTKEY_MODES:
        mode = base.hotkey_mode
    start = _hotkey_or(data.get("start_hotkey"), base.start_hotkey)
    stop = _hotkey_or(data.get("stop_hotkey"), base.stop_hotkey)
    if start == stop:
        stop = DEFAULT_STOP_HOTKEY if start != DEFAULT_STOP_HOTKEY else "f10"
    return AppConfig(
        keys=_keys_from(data.get("keys"), base.keys),
        hold_ms=_clamp_hold(data.get("hold_ms", base.hold_ms)),
        hotkey_mode=mode,
        toggle_hotkey=_hotkey_or(data.get("toggle_hotkey"), base.toggle_hotkey),
        start_hotkey=start,
        stop_hotkey=stop,
        send_method=_method_or(data.get("send_method"), base.send_method),
        window_title=_title_or(data.get("window_title"), base.window_title),
    )


def describe_active(keys: tuple[KeyBinding, ...] | list[KeyBinding]) -> str:
    enabled = [item.key.upper() for item in keys if item.enabled]
    if not enabled:
        return "Nenhuma tecla está marcada."
    if len(enabled) == 1:
        listed = enabled[0]
    elif len(enabled) == 2:
        listed = f"{enabled[0]} e {enabled[1]}"
    else:
        listed = f"{', '.join(enabled[:-1])} e {enabled[-1]}"
    return f"Pressionando {listed}."


def _keys_from(raw: object, defaults: tuple[KeyBinding, ...]) -> tuple[KeyBinding, ...]:
    found = {item.key: item for item in defaults}
    if isinstance(raw, list):
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            key = str(entry.get("key", "")).strip().lower()
            if key not in found:
                continue
            found[key] = KeyBinding(
                key=key,
                enabled=_coerce_bool(entry.get("enabled"), found[key].enabled),
                cooldown_ms=_clamp_cooldown(
                    entry.get("cooldown_ms", found[key].cooldown_ms)
                ),
            )
    return tuple(found[name] for name in POTION_KEYS)


def _method_or(value: object, fallback: str) -> str:
    try:
        return parse_send_method(str(value))
    except ConfigError:
        return fallback


def _title_or(value: object, fallback: str) -> str:
    try:
        return parse_window_title(str(value))
    except ConfigError:
        return fallback


def _hotkey_or(value: object, fallback: str) -> str:
    try:
        return parse_hotkey(str(value))
    except ConfigError:
        return fallback


def _clamp_cooldown(value: object) -> int:
    return _clamp_number(value, MIN_COOLDOWN_MS, MAX_COOLDOWN_MS, DEFAULT_COOLDOWN_MS)


def _clamp_hold(value: object) -> int:
    return _clamp_number(value, MIN_HOLD_MS, MAX_HOLD_MS, DEFAULT_HOLD_MS)


def _clamp_number(value: object, minimum: int, maximum: int, default: int) -> int:
    if isinstance(value, bool) or value is None:
        return default
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    return min(maximum, max(minimum, number))


def _parse_range(value: str, minimum: int, maximum: int, invalid: str, out_of_range: str) -> int:
    raw = str(value).strip()
    if not raw.isdigit():
        raise ConfigError(invalid)
    number = int(raw)
    if number < minimum or number > maximum:
        raise ConfigError(out_of_range)
    return number


def _coerce_bool(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        token = value.strip().lower()
        if token in {"1", "true", "sim", "yes", "on"}:
            return True
        if token in {"0", "false", "nao", "não", "no", "off"}:
            return False
    return default
