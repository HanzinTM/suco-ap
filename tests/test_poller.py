from suco_ap.keycodes import VK_XBUTTON1, VK_XBUTTON2, virtual_key
from suco_ap.poller import AsyncKeyPoller, KeyEdgeTracker


def test_virtual_keys_cover_function_keys_and_mouse_sides():
    assert virtual_key("f8") == 0x77
    assert virtual_key("xbutton1") == VK_XBUTTON1
    assert virtual_key("xbutton2") == VK_XBUTTON2
    assert virtual_key("q") == 0x51
    assert virtual_key(" ") is None


def test_edge_tracker_fires_only_when_the_key_goes_down():
    tracker = KeyEdgeTracker()
    assert tracker.update(["f8"]) == ["f8"]
    assert tracker.update(["f8"]) == []
    assert tracker.update([]) == []
    assert tracker.update(["f8", "xbutton1"]) == ["f8", "xbutton1"]


class _Reader:
    def __init__(self) -> None:
        self.down: set[int] = set()

    def __call__(self, vk: int) -> bool:
        return vk in self.down


def test_poller_reports_a_rising_edge_to_the_callback():
    reader = _Reader()
    seen: list[str] = []
    poller = AsyncKeyPoller(
        on_press=seen.append,
        reader=reader,
        keys=(("f8", 0x77), ("xbutton1", VK_XBUTTON1)),
    )
    assert poller.poll_once() == []
    reader.down.add(0x77)
    assert poller.poll_once() == ["f8"]
    assert seen == ["f8"]
    assert poller.poll_once() == []
    reader.down.add(VK_XBUTTON1)
    assert poller.poll_once() == ["xbutton1"]
    assert seen == ["f8", "xbutton1"]
