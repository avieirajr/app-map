"""Inicia o app-map e abre o navegador: comando `app-map` e aplicativo instalado."""

import http.client
import os
import shutil
import sys
import threading
import time
import webbrowser
from pathlib import Path

import app_map

PORT = 47811
URL = f"http://localhost:{PORT}"


def user_dir() -> Path:
    """Pasta do usuário, preservada ao atualizar ou desinstalar o aplicativo."""
    if sys.platform == "win32":
        base = Path(os.environ["APPDATA"])
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "app-map"


def prepare_desktop(bundle: Path) -> None:
    data = Path(os.environ.setdefault("APP_MAP_DATA", str(user_dir())))
    data.mkdir(parents=True, exist_ok=True)
    for sample in (bundle / "data").glob("sample_*.json"):
        shutil.copyfile(sample, data / sample.name)
    os.environ["APP_MAP_DESKTOP"] = "1"
    # O aplicativo não tem console: sem isto, qualquer print derruba o processo no Windows.
    sys.stdout = sys.stderr = open(data / "app-map.log", "w", encoding="utf-8", buffering=1)


def is_running() -> bool:
    connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
    try:
        connection.request("GET", "/_stcore/health")
        return connection.getresponse().status == 200
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def open_when_ready() -> None:
    for _ in range(240):
        if is_running():
            webbrowser.open(URL)
            return
        time.sleep(0.5)


def main() -> None:
    if is_running():
        webbrowser.open(URL)
        return
    if getattr(sys, "frozen", False):
        prepare_desktop(Path(sys._MEIPASS))

    from streamlit.web import cli

    threading.Thread(target=open_when_ready, daemon=True).start()
    sys.argv = [
        "streamlit",
        "run",
        str(Path(app_map.__file__).with_name("app.py")),
        f"--server.port={PORT}",
        "--server.address=127.0.0.1",
        "--server.headless=true",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
        "--client.toolbarMode=viewer",
        "--global.developmentMode=false",
    ]
    sys.exit(cli.main())


if __name__ == "__main__":
    main()
