import struct

from suco_ap.paths import asset_path


def test_pyke_icon_has_the_window_and_exe_sizes():
    path = asset_path("pyke.ico")
    data = path.read_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data, 0)
    assert reserved == 0
    assert kind == 1
    sizes = []
    for index in range(count):
        width, height = struct.unpack_from("<BB", data, 6 + 16 * index)
        sizes.append((256 if width == 0 else width, 256 if height == 0 else height))
    assert sizes == [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    assert asset_path("pyke.png").is_file()
