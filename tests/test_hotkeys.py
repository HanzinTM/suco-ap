from suco_ap.hotkey_names import (
    EdgeFilter,
    classify_capture,
    display_hotkey,
    name_from_key_event,
)
from suco_ap.poller import AsyncKeyPoller
from suco_ap.hotkeys import HotkeyService


class FakeKey:
    def __init__(self, char=None, name=None) -> None:
        self.char = char
        self.name = name


class ManualClock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_key_event_names_and_labels():
    assert name_from_key_event(FakeKey(char="Q")) == "q"
    assert name_from_key_event(FakeKey(char=" ")) == "space"
    assert name_from_key_event(FakeKey(name="f8")) == "f8"
    assert display_hotkey("f8") == "F8"
    assert display_hotkey("xbutton1") == "Botão lateral 1"
    assert display_hotkey("space") == "Espaço"
    assert classify_capture("shift_l") == "ignore"
    assert classify_capture("esc") == "cancel"
    assert classify_capture("f8") == "accept"


def test_edge_filter_swallows_key_repeat():
    clock = ManualClock()
    edges = EdgeFilter(gap=0.3, clock=clock)
    assert edges.allow("f8") is True
    clock.t = 0.2
    assert edges.allow("f8") is False
    clock.t = 0.5
    assert edges.allow("f8") is True
    assert edges.allow("f9") is True


def test_hotkey_service_toggles_once_per_press_and_can_capture():
    calls: list[object] = []
    service = HotkeyService(
        on_toggle=lambda: calls.append("toggle"),
        on_start=lambda: calls.append("start"),
        on_stop=lambda: calls.append("stop"),
        on_capture=lambda name: calls.append(("cap", name)),
    )
    service.configure("toggle", "f8", "f6", "f7")
    service._on_press(FakeKey(name="f8"))
    service._on_press(FakeKey(name="f8"))
    assert calls == ["toggle"]

    service.arm_capture()
    service._on_press(FakeKey(name="shift_l"))
    service._on_press(FakeKey(name="esc"))
    assert calls[-1] == ("cap", "")

    service.arm_capture()
    service._on_press(FakeKey(name="f9"))
    assert calls[-1] == ("cap", "f9")
    service.configure("toggle", "f9", "f6", "f7")
    service._on_press(FakeKey(name="f9"))
    assert calls == ["toggle", ("cap", ""), ("cap", "f9")]

    service.configure("separate", "f8", "f6", "f7")
    service._edges._last.clear()
    service._on_press(FakeKey(name="f6"))
    service._on_press(FakeKey(name="f7"))
    assert calls[-2:] == ["start", "stop"]
    before = list(calls)
    service._handle_name("a")
    assert calls == before


def test_poller_and_hook_share_the_same_edge_so_they_do_not_double_toggle():
    calls: list[object] = []
    service = HotkeyService(
        on_toggle=lambda: calls.append("toggle"),
        on_start=lambda: calls.append("start"),
        on_stop=lambda: calls.append("stop"),
        on_capture=lambda name: calls.append(("cap", name)),
    )
    service.configure("toggle", "xbutton1", "f6", "f7")

    class Reader:
        def __init__(self) -> None:
            self.down: set[int] = set()

        def __call__(self, vk: int) -> bool:
            return vk in self.down

    reader = Reader()
    poller = AsyncKeyPoller(
        on_press=service._handle_name,
        reader=reader,
        keys=(("xbutton1", 0x05),),
    )
    reader.down.add(0x05)
    poller.poll_once()
    service._handle_name("xbutton1")
    assert calls == ["toggle"]
