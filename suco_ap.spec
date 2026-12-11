# -*- mode: python ; coding: utf-8 -*-
"""Executável único do Suco AP para Windows 64 bits.

Na pasta do projeto, no Windows:

    python -m PyInstaller --noconfirm --clean suco_ap.spec

O arquivo sai em dist/SucoAP.exe. uac_admin fica desligado de propósito:
quem joga com o Mu elevado abre o exe pelo botão direito, "Executar como
administrador". Troque para True se quiser que o exe sempre peça elevação.
"""

import sys

if sys.platform != "win32":
    raise SystemExit("Gere o SucoAP.exe no Windows. Este spec não vale para outro sistema.")

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

datas = collect_data_files("customtkinter")
datas += [
    ("assets/pyke.ico", "assets"),
    ("assets/pyke.png", "assets"),
]
hidden = collect_submodules("customtkinter")
hidden += [
    "pynput.keyboard._win32",
    "pynput.mouse._win32",
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SucoAP",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=False,
    icon="assets/pyke.ico",
)
