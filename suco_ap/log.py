"""Registro simples em %APPDATA%\\SucoAP\\log.txt."""

from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path

from suco_ap.config import default_config_path


def log_path() -> Path:
    return default_config_path().with_name("log.txt")


class FileLog:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path if path is not None else log_path()
        self._lock = threading.Lock()

    def write(self, message: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{stamp} {message}\n"
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line)
