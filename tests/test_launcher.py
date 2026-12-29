import sys
from pathlib import Path

import pytest

from app_map import launcher, storage
from test_models import DATA


@pytest.mark.parametrize(
    ("platform", "expected"),
    [("win32", "roaming/app-map"), ("darwin", "home/Library/Application Support/app-map"), ("linux", "xdg/app-map")],
)
def test_user_dir(monkeypatch, tmp_path, platform, expected):
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert launcher.user_dir() == tmp_path / expected


def test_desktop_update_keeps_user_data(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_MAP_DATA", str(tmp_path))
    monkeypatch.setenv("APP_MAP_DESKTOP", "")
    monkeypatch.setattr(sys, "stdout", sys.stdout)
    monkeypatch.setattr(sys, "stderr", sys.stderr)
    (tmp_path / "applications.json").write_text("[]", encoding="utf-8")
    launcher.prepare_desktop(DATA.parent)
    sys.stdout.close()
    assert (tmp_path / "sample_applications.json").exists()
    assert storage.load(tmp_path).applications == []


def test_validate(monkeypatch, tmp_path, capsys):
    def run():
        monkeypatch.setattr(sys, "argv", ["app-map", "validate", str(tmp_path)])
        with pytest.raises(SystemExit) as exit_:
            launcher.main()
        return exit_.value.code, "".join(capsys.readouterr())

    code, output = run()
    assert code == 1 and "applications.json, interfaces.json" in output
    for name in storage.FILES:
        (tmp_path / f"{name}.json").write_bytes((DATA / f"sample_{name}.json").read_bytes())
    code, output = run()
    assert code == 0 and "Catálogo válido" in output
    (tmp_path / "applications.json").write_text("[]", encoding="utf-8")
    code, output = run()
    assert code == 1 and "inexistente" in output
