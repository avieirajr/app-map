"""Abre o app instalado e confere no Chrome se o mapa é desenhado: python packaging/smoke.py <executável>"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
    app = subprocess.Popen([sys.argv[1]], env={**os.environ, "APP_MAP_DATA": data})
    try:
        with sync_playwright() as p:
            page = p.chromium.launch(channel="chrome").new_page()
            for attempt in range(60):
                try:
                    page.goto("http://127.0.0.1:47811")
                    break
                except Exception:
                    if app.poll() is not None or attempt == 59:
                        raise
                    page.wait_for_timeout(2000)
            cards = page.frame_locator("iframe").first.locator(".node")
            cards.first.wait_for(timeout=120_000)
            assert cards.count() == 10, cards.count()
            page.get_by_role("button", name="Encerrar app-map").click()
            assert app.wait(timeout=30) == 0
        print("ok: mapa desenhado e aplicativo encerrado")
    finally:
        app.kill()
        log = Path(data) / "app-map.log"
        print(log.read_text(encoding="utf-8") if log.exists() else "sem log")
