"""Janela do Suco AP, em português."""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

import customtkinter as ctk

from suco_ap.config import (
    POTION_KEYS,
    SEND_METHODS,
    AppConfig,
    ConfigError,
    KeyBinding,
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
from suco_ap.log import FileLog
from suco_ap.hotkey_names import display_hotkey
from suco_ap.hotkeys import HotkeyService
from suco_ap.paths import asset_path
from suco_ap.repeater import Repeater
from suco_ap.sender import KeySender, list_window_titles
from suco_ap.theme import (
    BLOOD,
    BLOOD_BRIGHT,
    BLOOD_DEEP,
    BRASS,
    CARD,
    CARD_EDGE,
    FOAM,
    INPUT,
    INPUT_EDGE,
    MIST,
    OCEAN,
    TEAL,
    TEAL_BRIGHT,
    TEAL_SOFT,
    draw_lamp,
    draw_mark,
)


SEND_LABELS = {
    "scancode": "SendInput (scan code)",
    "vk_scancode": "SendInput (virtual + scan code)",
    "keybd_event": "keybd_event",
    "message": "Mensagem na janela (PostMessage)",
}


def run() -> None:
    ctk.set_appearance_mode("dark")
    app = SucoApp()
    app.mainloop()


def _ui_family() -> str:
    families = set(tkfont.families())
    for name in ("Segoe UI", "Liberation Sans", "DejaVu Sans"):
        if name in families:
            return name
    return "TkDefaultFont"


class SucoApp(ctk.CTk):
    def __init__(
        self,
        config_path: Path | None = None,
        *,
        sender=None,
        start_hotkeys: bool = True,
    ) -> None:
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=OCEAN)
        self.config_path = config_path or default_config_path()
        self.config = load_config(self.config_path)
        self.log = FileLog(self.config_path.with_name("log.txt"))
        self._active = False
        self._capture_slot: str | None = None
        self.hotkey_values = {
            "toggle": self.config.toggle_hotkey,
            "start": self.config.start_hotkey,
            "stop": self.config.stop_hotkey,
        }

        self.title("Suco AP")
        self.geometry("540x820")
        self.minsize(500, 760)
        self._icon_image = None
        self._apply_window_icon()
        self._fonts()
        self._build()

        backend = sender or KeySender()
        if hasattr(backend, "logger") and getattr(backend, "logger", None) is None:
            backend.logger = self.log
        self.repeater = Repeater(
            backend,
            hold_ms=self.config.hold_ms,
            on_error=self._on_sender_error,
        )
        self.hotkeys = HotkeyService(
            on_toggle=lambda: self._later(self.toggle),
            on_start=lambda: self._later(self.start_repetition),
            on_stop=lambda: self._later(self.stop_repetition),
            on_capture=lambda name: self._later(lambda: self._apply_capture(name)),
            on_detected=lambda name: self._later(lambda detected=name: self._note_hotkey(detected)),
        )
        self._apply_mode_visibility()
        self._show_active(False)
        try:
            self._commit()
        except (ConfigError, OSError) as exc:
            self._show_form_message(str(exc), error=True)
        if start_hotkeys:
            try:
                self.hotkeys.start()
            except Exception as exc:
                self._show_form_message(
                    f"Atalho global indisponível ({exc}). O botão Iniciar continua funcionando.",
                    error=True,
                )
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Escape>", self._on_escape)
        self.minsize(500, 720)
        self.geometry("540x860")

    def _apply_window_icon(self) -> None:
        ico = asset_path("pyke.ico")
        png = asset_path("pyke.png")
        if ico.is_file():
            try:
                self.iconbitmap(default=str(ico))
            except tk.TclError:
                pass
        if png.is_file():
            try:
                image = tk.PhotoImage(file=str(png))
            except tk.TclError:
                return
            self._icon_image = image
            self.iconphoto(True, image)

    def _fonts(self) -> None:
        family = _ui_family()
        self.font_title = ctk.CTkFont(family=family, size=28, weight="bold")
        self.font_sub = ctk.CTkFont(family=family, size=14)
        self.font_status = ctk.CTkFont(family=family, size=28, weight="bold")
        self.font_section = ctk.CTkFont(family=family, size=12, weight="bold")
        self.font_body = ctk.CTkFont(family=family, size=14)
        self.font_small = ctk.CTkFont(family=family, size=12)
        self.font_key = ctk.CTkFont(family=family, size=16, weight="bold")
        self.font_button = ctk.CTkFont(family=family, size=16, weight="bold")

    def _build(self) -> None:
        accent = ctk.CTkFrame(self, height=4, fg_color=BLOOD, corner_radius=0)
        accent.pack(side="top", fill="x")

        self._build_header()
        self._build_status()
        content = ctk.CTkScrollableFrame(
            self,
            height=430,
            fg_color=OCEAN,
            scrollbar_button_color=TEAL,
            scrollbar_button_hover_color=TEAL_BRIGHT,
        )
        content.pack(side="top", fill="both", expand=True, padx=12, pady=(4, 0))
        self._build_keys(content)
        self._build_hotkeys(content)
        self._build_output(content)
        self._build_actions()
        self._build_footer()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color=OCEAN)
        header.pack(side="top", fill="x", padx=20, pady=(12, 2))
        mark = tk.Canvas(
            header,
            width=64,
            height=64,
            bg=OCEAN,
            highlightthickness=0,
            bd=0,
        )
        mark.pack(side="left")
        draw_mark(mark)
        self._mark = mark
        text = ctk.CTkFrame(header, fg_color=OCEAN)
        text.pack(side="left", fill="x", expand=True, padx=(14, 0))
        ctk.CTkLabel(
            text,
            text="Suco AP",
            font=self.font_title,
            text_color=FOAM,
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            text,
            text="Auto poção para Mu Online",
            font=self.font_sub,
            text_color=MIST,
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

    def _build_status(self) -> None:
        self.status_card = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=16,
            border_width=1,
            border_color=CARD_EDGE,
        )
        self.status_card.pack(side="top", fill="x", padx=20, pady=(8, 2))
        row = ctk.CTkFrame(self.status_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=12)
        self.lamp = tk.Canvas(row, width=28, height=28, highlightthickness=0, bd=0)
        self.lamp.pack(side="left", padx=(0, 12))
        words = ctk.CTkFrame(row, fg_color="transparent")
        words.pack(side="left", fill="x", expand=True)
        self.status_value = ctk.CTkLabel(
            words,
            text="INATIVO",
            font=self.font_status,
            text_color=TEAL_SOFT,
            anchor="w",
        )
        self.status_value.pack(anchor="w")
        self.status_detail = ctk.CTkLabel(
            words,
            text="",
            font=self.font_small,
            text_color=MIST,
            anchor="w",
            justify="left",
            wraplength=380,
        )
        self.status_detail.pack(anchor="w", pady=(2, 0))

    def _build_keys(self, parent) -> None:
        card = self._card(parent, "TECLAS")
        self.enabled_vars: dict[str, tk.BooleanVar] = {}
        self.cooldown_entries: dict[str, ctk.CTkEntry] = {}
        for name in POTION_KEYS:
            self._key_row(card, name)
        line = ctk.CTkFrame(card, height=1, fg_color=CARD_EDGE)
        line.pack(fill="x", padx=14, pady=(8, 8))
        hold = ctk.CTkFrame(card, fg_color="transparent")
        hold.pack(fill="x", padx=14, pady=(0, 4))
        ctk.CTkLabel(
            hold,
            text="Duração do toque",
            font=self.font_body,
            text_color=FOAM,
        ).pack(side="left")
        self.hold_entry = self._ms_entry(hold, str(self.config.hold_ms))
        self.hold_entry.pack(side="left", padx=(12, 6))
        self.hold_entry.bind("<FocusOut>", lambda _event: self._on_hold_commit())
        self.hold_entry.bind("<Return>", lambda _event: self._on_hold_commit())
        ctk.CTkLabel(hold, text="ms", font=self.font_body, text_color=MIST).pack(side="left")
        ctk.CTkLabel(
            card,
            text="Padrão de 40 ms. Zero é permitido, mas o Mu costuma ignorar um toque tão curto.",
            font=self.font_small,
            text_color=MIST,
            wraplength=430,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(2, 10))

    def _key_row(self, parent, name: str) -> None:
        binding = self.config.binding(name)
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=3)
        variable = tk.BooleanVar(value=binding.enabled)
        self.enabled_vars[name] = variable
        switch = ctk.CTkSwitch(
            row,
            text="",
            variable=variable,
            onvalue=True,
            offvalue=False,
            command=lambda key=name: self._on_switch(key),
            width=46,
            progress_color=TEAL_BRIGHT,
            button_color=FOAM,
            button_hover_color=TEAL_SOFT,
            fg_color=INPUT_EDGE,
        )
        switch.pack(side="left", padx=(0, 10))
        badge = ctk.CTkFrame(
            row,
            width=36,
            height=36,
            corner_radius=8,
            fg_color=INPUT,
            border_width=1,
            border_color=INPUT_EDGE,
        )
        badge.pack(side="left")
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge,
            text=name.upper(),
            font=self.font_key,
            text_color=TEAL_BRIGHT,
        ).place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(
            row,
            text="intervalo",
            font=self.font_body,
            text_color=MIST,
        ).pack(side="left", padx=(12, 8))
        entry = self._ms_entry(row, str(binding.cooldown_ms))
        entry.pack(side="left")
        entry.bind("<FocusOut>", lambda _event, key=name: self._on_cooldown_commit(key))
        entry.bind("<Return>", lambda _event, key=name: self._on_cooldown_commit(key))
        entry.bind("<FocusIn>", lambda _event, widget=entry: widget.select_range(0, "end"))
        self.cooldown_entries[name] = entry
        ctk.CTkLabel(row, text="ms", font=self.font_body, text_color=MIST).pack(
            side="left", padx=(6, 0)
        )

    def _build_hotkeys(self, parent) -> None:
        card = self._card(parent, "ATALHO GLOBAL")
        self.mode_var = tk.StringVar(value=self.config.hotkey_mode)
        radios = ctk.CTkFrame(card, fg_color="transparent")
        radios.pack(fill="x", padx=14, pady=(0, 6))
        for value, text in (
            ("toggle", "Uma tecla alterna"),
            ("separate", "Iniciar e parar separados"),
        ):
            ctk.CTkRadioButton(
                radios,
                text=text,
                variable=self.mode_var,
                value=value,
                command=self._on_mode,
                font=self.font_body,
                text_color=FOAM,
                fg_color=TEAL_BRIGHT,
                hover_color=TEAL,
                border_color=TEAL,
            ).pack(anchor="w", pady=3)
        self.hotkey_rows = ctk.CTkFrame(card, fg_color="transparent")
        self.hotkey_rows.pack(fill="x")
        self.hotkey_labels: dict[str, ctk.CTkLabel] = {}
        self.toggle_row = self._hotkey_row("Atalho para alternar", "toggle")
        self.start_row = self._hotkey_row("Atalho para iniciar", "start")
        self.stop_row = self._hotkey_row("Atalho para parar", "stop")
        ctk.CTkLabel(
            card,
            text=(
                "O atalho é lido direto do teclado, então funciona com o Mu na frente. "
                "Botões laterais do mouse também servem. Esc cancela a captura."
            ),
            font=self.font_small,
            text_color=MIST,
            wraplength=430,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(2, 10))

    def _hotkey_row(self, title: str, slot: str) -> ctk.CTkFrame:
        row = ctk.CTkFrame(self.hotkey_rows, fg_color="transparent")
        ctk.CTkLabel(
            row,
            text=title,
            font=self.font_body,
            text_color=FOAM,
            width=170,
            anchor="w",
        ).pack(side="left")
        label = ctk.CTkLabel(
            row,
            text=display_hotkey(self.hotkey_values[slot]),
            font=self.font_key,
            text_color=BRASS,
            fg_color=INPUT,
            corner_radius=8,
            width=150,
            height=34,
        )
        label.pack(side="left", padx=(0, 8))
        self.hotkey_labels[slot] = label
        ctk.CTkButton(
            row,
            text="Capturar",
            width=110,
            height=34,
            font=self.font_body,
            fg_color=TEAL,
            hover_color="#17645F",
            text_color=FOAM,
            command=lambda chosen=slot: self._begin_capture(chosen),
        ).pack(side="left")
        return row

    def _build_output(self, parent) -> None:
        card = self._card(parent, "ENVIO PARA O MU")
        ctk.CTkLabel(
            card,
            text="Modo",
            font=self.font_body,
            text_color=FOAM,
            anchor="w",
        ).pack(fill="x", padx=14)
        labels = [SEND_LABELS[name] for name in SEND_METHODS]
        self.method_menu = ctk.CTkOptionMenu(
            card,
            values=labels,
            command=self._on_method,
            font=self.font_small,
            fg_color=INPUT,
            button_color=TEAL,
            button_hover_color="#17645F",
            dropdown_fg_color=CARD,
            dropdown_text_color=FOAM,
            text_color=FOAM,
        )
        self.method_menu.set(SEND_LABELS[self.config.send_method])
        self.method_menu.pack(fill="x", padx=14, pady=(4, 8))
        title_row = ctk.CTkFrame(card, fg_color="transparent")
        title_row.pack(fill="x", padx=14, pady=(0, 4))
        ctk.CTkLabel(
            title_row,
            text="Janela",
            font=self.font_body,
            text_color=FOAM,
            width=70,
            anchor="w",
        ).pack(side="left")
        self.window_box = ctk.CTkComboBox(
            title_row,
            values=self._window_choices(self.config.window_title),
            font=self.font_small,
            fg_color=INPUT,
            border_color=INPUT_EDGE,
            button_color=TEAL,
            button_hover_color="#17645F",
            dropdown_fg_color=CARD,
            dropdown_text_color=FOAM,
            text_color=FOAM,
            command=lambda _value: self._on_window_commit(),
        )
        self.window_box.set(self.config.window_title)
        self.window_box.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.window_box.bind("<FocusOut>", lambda _event: self._on_window_commit())
        self.window_box.bind("<Return>", lambda _event: self._on_window_commit())
        ctk.CTkButton(
            title_row,
            text="Atualizar",
            width=100,
            height=32,
            font=self.font_small,
            fg_color=TEAL,
            hover_color="#17645F",
            text_color=FOAM,
            command=self._refresh_windows,
        ).pack(side="left")
        ctk.CTkLabel(
            card,
            text="A mensagem (PostMessage) chega na janela mesmo sem ela estar em foco.",
            font=self.font_small,
            text_color=MIST,
            wraplength=430,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(2, 6))
        self.diag_label = ctk.CTkLabel(
            card,
            text="Atalho: nenhum detectado ainda.",
            font=self.font_body,
            text_color=TEAL_SOFT,
            wraplength=430,
            justify="left",
            anchor="w",
        )
        self.diag_label.pack(fill="x", padx=14, pady=(0, 6))
        ctk.CTkButton(
            card,
            text="Testar",
            height=36,
            font=self.font_body,
            fg_color=BLOOD,
            hover_color="#8E1C30",
            text_color=FOAM,
            command=self._test_send,
        ).pack(fill="x", padx=14, pady=(0, 12))

    def _window_choices(self, current: str) -> list[str]:
        values: list[str] = []
        for title in (current, "MU", *list_window_titles()):
            if title and title not in values:
                values.append(title)
        return values

    def _refresh_windows(self) -> None:
        current = self.window_box.get().strip() or self.config.window_title
        self.window_box.configure(values=self._window_choices(current))
        self.window_box.set(current)

    def _method_name(self) -> str:
        label = self.method_menu.get()
        for name, text in SEND_LABELS.items():
            if text == label:
                return name
        return parse_send_method(label)

    def _on_method(self, _label: str | None = None) -> None:
        if not hasattr(self, "repeater"):
            return
        self._commit_or_revert(
            lambda: self.method_menu.set(SEND_LABELS[self.config.send_method])
        )

    def _on_window_commit(self) -> None:
        if not hasattr(self, "repeater"):
            return

        def revert() -> None:
            self.window_box.set(self.config.window_title)

        self._commit_or_revert(revert)

    def _note_hotkey(self, name: str) -> None:
        label = display_hotkey(name)
        self.diag_label.configure(text=f"Atalho detectado: {label}", text_color=TEAL_SOFT)
        self.log.write(f"atalho detectado: {name}")

    def _test_send(self) -> None:
        try:
            self._commit()
        except ConfigError as exc:
            self._show_form_message(str(exc), error=True)
            return
        except OSError as exc:
            self._show_form_message(f"Não consegui salvar a configuração: {exc}", error=True)
            return
        enabled = [item.key for item in self.config.keys if item.enabled]
        key = enabled[0] if enabled else "q"
        try:
            self.repeater.sender.tap(key, self.config.hold_ms)
        except Exception as exc:
            self.diag_label.configure(text=f"Teste falhou: {exc}", text_color=BLOOD_BRIGHT)
            return
        self.diag_label.configure(
            text=f"Teste enviado: {key.upper()} · {SEND_LABELS[self.config.send_method]}",
            text_color=TEAL_SOFT,
        )

    def _build_actions(self) -> None:
        self.form_message = ctk.CTkLabel(
            self,
            text="",
            font=self.font_small,
            text_color=BLOOD_BRIGHT,
            wraplength=460,
            justify="left",
            anchor="w",
        )
        self.form_message.pack(side="top", fill="x", padx=20, pady=(8, 0))
        self.power = ctk.CTkButton(
            self,
            text="Iniciar",
            height=48,
            font=self.font_button,
            fg_color=TEAL,
            hover_color="#17645F",
            text_color=FOAM,
            corner_radius=12,
            command=self.toggle,
        )
        self.power.pack(side="top", fill="x", padx=20, pady=(8, 4))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=OCEAN)
        footer.pack(side="top", fill="x", padx=20, pady=(2, 12))
        ctk.CTkLabel(
            footer,
            text=(
                "O SucoAP.exe pede administrador ao abrir. Se rodar pelo Python "
                "e o Mu estiver elevado, abra este programa como administrador também."
            ),
            font=self.font_small,
            text_color=MIST,
            wraplength=470,
            justify="left",
            anchor="w",
        ).pack(fill="x")
        self.path_label = ctk.CTkLabel(
            footer,
            text=f"Salvo em {self.config_path}",
            font=self.font_small,
            text_color=BRASS,
            wraplength=470,
            justify="left",
            anchor="w",
        )
        self.path_label.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(
            footer,
            text=f"Log em {self.log.path}",
            font=self.font_small,
            text_color=BRASS,
            wraplength=470,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

    def _card(self, parent, title: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=CARD,
            corner_radius=16,
            border_width=1,
            border_color=CARD_EDGE,
        )
        card.pack(fill="x", pady=6)
        ctk.CTkLabel(
            card,
            text=title,
            font=self.font_section,
            text_color=BRASS,
            anchor="w",
        ).pack(fill="x", padx=14, pady=(10, 6))
        return card

    def _ms_entry(self, parent, value: str) -> ctk.CTkEntry:
        entry = ctk.CTkEntry(
            parent,
            width=88,
            height=34,
            justify="center",
            font=self.font_body,
            fg_color=INPUT,
            border_color=INPUT_EDGE,
            text_color=FOAM,
        )
        entry.insert(0, value)
        return entry

    def toggle(self) -> None:
        if self.repeater.running:
            self.stop_repetition()
        else:
            self.start_repetition()

    def start_repetition(self) -> None:
        try:
            self._commit()
        except ConfigError as exc:
            self._show_form_message(str(exc), error=True)
            return
        except OSError as exc:
            self._show_form_message(f"Não consegui salvar a configuração: {exc}", error=True)
            return
        if not any(item.enabled for item in self.config.keys):
            self._show_form_message("Ative pelo menos uma tecla.", error=True)
            return
        self._show_form_message("")
        self.repeater.start()
        self._show_active(True)

    def stop_repetition(self) -> None:
        self.repeater.stop()
        self._show_active(False)

    def _commit(self) -> None:
        self.config = self._read_config()
        save_config(self.config, self.config_path)
        self.repeater.hold_ms = self.config.hold_ms
        self.repeater.update_bindings(self.config.keys)
        output = self.repeater.sender
        if hasattr(output, "method"):
            output.method = self.config.send_method
            output.window_title = self.config.window_title
        self.hotkeys.configure(
            self.config.hotkey_mode,
            self.config.toggle_hotkey,
            self.config.start_hotkey,
            self.config.stop_hotkey,
        )
        self._refresh_copy()

    def _read_config(self) -> AppConfig:
        keys: list[KeyBinding] = []
        for name in POTION_KEYS:
            cooldown = parse_cooldown_ms(self.cooldown_entries[name].get())
            keys.append(
                KeyBinding(
                    key=name,
                    enabled=bool(self.enabled_vars[name].get()),
                    cooldown_ms=cooldown,
                )
            )
        hold = parse_hold_ms(self.hold_entry.get())
        mode = self.mode_var.get()
        if mode not in {"toggle", "separate"}:
            raise ConfigError("Modo de atalho inválido.")
        toggle = parse_hotkey(self.hotkey_values["toggle"])
        start = parse_hotkey(self.hotkey_values["start"])
        stop = parse_hotkey(self.hotkey_values["stop"])
        if mode == "separate" and start == stop:
            raise ConfigError("Iniciar e parar precisam ser teclas diferentes.")
        return AppConfig(
            keys=tuple(keys),
            hold_ms=hold,
            hotkey_mode=mode,
            toggle_hotkey=toggle,
            start_hotkey=start,
            stop_hotkey=stop,
            send_method=parse_send_method(self._method_name()),
            window_title=parse_window_title(self.window_box.get()),
        )

    def _on_switch(self, key: str) -> None:
        self._commit_or_revert(
            lambda: self.enabled_vars[key].set(self.config.binding(key).enabled)
        )

    def _on_cooldown_commit(self, key: str) -> None:
        def revert() -> None:
            entry = self.cooldown_entries[key]
            entry.delete(0, "end")
            entry.insert(0, str(self.config.binding(key).cooldown_ms))

        self._commit_or_revert(revert)

    def _on_hold_commit(self) -> None:
        def revert() -> None:
            self.hold_entry.delete(0, "end")
            self.hold_entry.insert(0, str(self.config.hold_ms))

        self._commit_or_revert(revert)

    def _on_mode(self) -> None:
        def revert() -> None:
            self.mode_var.set(self.config.hotkey_mode)
            self._apply_mode_visibility()

        self._apply_mode_visibility()
        self._commit_or_revert(revert)

    def _commit_or_revert(self, revert) -> None:
        try:
            self._commit()
        except ConfigError as exc:
            revert()
            self._show_form_message(str(exc), error=True)
        except OSError as exc:
            revert()
            self._show_form_message(f"Não consegui salvar a configuração: {exc}", error=True)
        else:
            self._show_form_message("")

    def _begin_capture(self, slot: str) -> None:
        if not self.hotkeys.listening:
            self._show_form_message(
                "Não foi possível ouvir o teclado. Abra o programa de novo.",
                error=True,
            )
            return
        self._capture_slot = slot
        self.hotkeys.arm_capture()
        self._show_form_message("Pressione a tecla agora. Esc cancela.")

    def _apply_capture(self, name: str) -> None:
        slot = self._capture_slot
        self._capture_slot = None
        if slot is None:
            return
        if not name:
            self._show_form_message("Captura cancelada.")
            return
        try:
            parsed = parse_hotkey(name)
        except ConfigError as exc:
            self._show_form_message(str(exc), error=True)
            return
        previous = self.hotkey_values[slot]
        self.hotkey_values[slot] = parsed
        self.hotkey_labels[slot].configure(text=display_hotkey(parsed))
        try:
            self._commit()
        except ConfigError as exc:
            self.hotkey_values[slot] = previous
            self.hotkey_labels[slot].configure(text=display_hotkey(previous))
            self._show_form_message(str(exc), error=True)
        else:
            self._show_form_message(f"Atalho definido: {display_hotkey(parsed)}.")

    def _apply_mode_visibility(self) -> None:
        separate = self.mode_var.get() == "separate"
        self.toggle_row.pack_forget()
        self.start_row.pack_forget()
        self.stop_row.pack_forget()
        if separate:
            self.start_row.pack(fill="x", padx=14, pady=4)
            self.stop_row.pack(fill="x", padx=14, pady=4)
        else:
            self.toggle_row.pack(fill="x", padx=14, pady=4)

    def _show_active(self, active: bool) -> None:
        self._active = active
        if active:
            self.status_card.configure(fg_color=BLOOD_DEEP, border_color=BLOOD_BRIGHT)
            self.status_value.configure(text="ATIVO", text_color=FOAM)
            self.power.configure(text="Parar", fg_color=BLOOD, hover_color="#8E1C30")
            self.lamp.configure(bg=BLOOD_DEEP)
            draw_lamp(self.lamp, BLOOD_BRIGHT, BLOOD)
        else:
            self.status_card.configure(fg_color=CARD, border_color=CARD_EDGE)
            self.status_value.configure(text="INATIVO", text_color=TEAL_SOFT)
            self.power.configure(text="Iniciar", fg_color=TEAL, hover_color="#17645F")
            self.lamp.configure(bg=CARD)
            draw_lamp(self.lamp, TEAL_BRIGHT, TEAL)
        self._refresh_copy()

    def _refresh_copy(self) -> None:
        if self._active:
            self.status_detail.configure(text=describe_active(self.config.keys))
        else:
            self.status_detail.configure(text=self._idle_hint())

    def _idle_hint(self) -> str:
        if self.config.hotkey_mode == "toggle":
            key = display_hotkey(self.config.toggle_hotkey)
            return f"Parado. Deixe o Mu em foco e use {key} ou Iniciar."
        start = display_hotkey(self.config.start_hotkey)
        stop = display_hotkey(self.config.stop_hotkey)
        return f"Parado. {start} inicia e {stop} para. O Mu precisa estar em foco."

    def _show_form_message(self, text: str, *, error: bool = False) -> None:
        self.form_message.configure(text=text, text_color=BLOOD_BRIGHT if error else TEAL_SOFT)

    def _on_sender_error(self, exc: Exception) -> None:
        self._later(lambda: self._handle_sender_error(exc))

    def _handle_sender_error(self, exc: Exception) -> None:
        self.repeater.stop()
        self._show_active(False)
        self._show_form_message(str(exc), error=True)

    def _on_escape(self, _event=None) -> None:
        if self._capture_slot is None:
            return
        self.hotkeys.cancel_capture()
        self._capture_slot = None
        self._show_form_message("Captura cancelada.")

    def _later(self, callback) -> None:
        try:
            self.after(0, callback)
        except tk.TclError:
            pass

    def _on_close(self) -> None:
        try:
            self._commit()
        except (ConfigError, OSError):
            pass
        self.repeater.stop()
        self.hotkeys.stop()
        self.destroy()
