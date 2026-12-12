from suco_ap.log import FileLog, log_path


def test_log_file_appends_timestamped_lines(tmp_path):
    target = tmp_path / "log.txt"
    log = FileLog(target)
    log.write("atalho detectado: f8")
    log.write("envio q metodo=scancode toque=40ms janela=MU")
    text = target.read_text(encoding="utf-8")
    assert "atalho detectado: f8" in text
    assert "envio q metodo=scancode" in text
    assert text.count("\n") == 2


def test_default_log_sits_beside_the_config(monkeypatch, tmp_path):
    monkeypatch.setenv("SUCO_AP_CONFIG", str(tmp_path / "config.json"))
    assert log_path() == tmp_path / "log.txt"
