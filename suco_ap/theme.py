"""Paleta e marcas desenhadas do Suco AP.

Verde-mar, oceano fundo e vermelho de sangue. O arpão desenhado aqui é
original. O ícone da janela é o retrato do Pyke, à parte deste módulo.
"""

from __future__ import annotations

import tkinter as tk

OCEAN = "#071418"
CARD = "#102C34"
CARD_EDGE = "#1C4E52"
TEAL = "#1B6F6A"
TEAL_BRIGHT = "#3ECFC2"
TEAL_SOFT = "#9ADFD6"
MIST = "#8FADA9"
FOAM = "#E7F4F2"
INK = "#041014"
BLOOD = "#B4233A"
BLOOD_BRIGHT = "#FF5A68"
BLOOD_DEEP = "#4C101C"
BRASS = "#C6A15B"
INPUT = "#0A1C22"
INPUT_EDGE = "#245E60"


def draw_mark(canvas: tk.Canvas) -> None:
    """Emblema: anel, arpão e uma gota. Desenho original, sem imagem externa."""
    canvas.delete("all")
    canvas.create_oval(3, 3, 61, 61, outline=TEAL, width=2)
    canvas.create_oval(8, 8, 56, 56, outline=CARD_EDGE, width=1)
    canvas.create_line(18, 48, 40, 24, fill=TEAL_BRIGHT, width=3, capstyle="round")
    canvas.create_polygon(
        40, 23,
        33, 15,
        52, 8,
        46, 28,
        fill=BLOOD,
        outline=BLOOD_BRIGHT,
    )
    canvas.create_line(36, 30, 27, 24, fill=FOAM, width=2, capstyle="round")
    canvas.create_oval(44, 34, 51, 42, fill=BLOOD_BRIGHT, outline="")


def draw_lamp(canvas: tk.Canvas, core: str, halo: str) -> None:
    canvas.delete("all")
    width = int(canvas["width"])
    height = int(canvas["height"])
    canvas.create_oval(1, 1, width - 1, height - 1, fill=halo, outline="")
    inset = max(5, width // 5)
    canvas.create_oval(inset, inset, width - inset, height - inset, fill=core, outline="")
