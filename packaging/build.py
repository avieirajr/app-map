"""Gera o instalador do sistema em que é executado: python packaging/build.py

Windows: .exe (requer Inno Setup) · macOS: .dmg · Linux: .deb e .tar.gz
"""

import platform
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD, DIST, OUT = ROOT / "build", ROOT / "dist", ROOT / "dist" / "installers"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
ARCH = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64"}.get(platform.machine().lower(), platform.machine().lower())


def run(*command) -> None:
    subprocess.run([str(part) for part in command], check=True, cwd=ROOT)


def freeze() -> None:
    package = ROOT / "src" / "app_map"
    run(
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--windowed", "--name", "app-map",
        "--distpath", DIST, "--workpath", BUILD, "--specpath", BUILD,
        "--osx-bundle-identifier", "io.github.avieirajr.app-map",
        "--collect-all", "streamlit",
        "--collect-submodules", "app_map",
        # O Streamlit executa o app.py a partir do arquivo-fonte.
        "--add-data", f"{package / 'app.py'}:app_map",
        "--add-data", f"{package / 'static'}:app_map/static",
        "--add-data", f"{ROOT / 'data' / 'sample_applications.json'}:data",
        "--add-data", f"{ROOT / 'data' / 'sample_interfaces.json'}:data",
        package / "launcher.py",
    )  # fmt: skip


def windows() -> None:
    iscc = shutil.which("iscc") or r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    run(iscc, f"/DVersion={VERSION}", f"/O{OUT}", f"/Fapp-map-{VERSION}-windows-{ARCH}", ROOT / "packaging" / "windows.iss")


def macos() -> None:
    staging = BUILD / "dmg"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    shutil.copytree(DIST / "app-map.app", staging / "app-map.app", symlinks=True)
    (staging / "Applications").symlink_to("/Applications")
    run("hdiutil", "create", "-ov", "-volname", "app-map", "-srcfolder", staging, "-format", "UDZO",
        OUT / f"app-map-{VERSION}-macos-{ARCH}.dmg")  # fmt: skip


def linux() -> None:
    run("tar", "-czf", OUT / f"app-map-{VERSION}-linux-{ARCH}.tar.gz", "-C", DIST, "app-map")
    root = BUILD / "deb"
    shutil.rmtree(root, ignore_errors=True)
    for folder in ("DEBIAN", "opt", "usr/bin", "usr/share/applications"):
        (root / folder).mkdir(parents=True)
    shutil.copytree(DIST / "app-map", root / "opt" / "app-map", symlinks=True)
    (root / "usr/bin/app-map").symlink_to("/opt/app-map/app-map")
    arch = {"x64": "amd64"}.get(ARCH, ARCH)
    (root / "DEBIAN/control").write_text(
        f"Package: app-map\nVersion: {VERSION}\nArchitecture: {arch}\n"
        "Maintainer: app-map contributors <noreply@github.com>\nDepends: libc6, xdg-utils\n"
        "Description: Mapa de aplicações e interfaces\n",
        encoding="utf-8",
    )
    (root / "usr/share/applications/app-map.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=app-map\nComment=Mapa de aplicações e interfaces\n"
        "Exec=/opt/app-map/app-map\nIcon=applications-office\nCategories=Office;Development;\n",
        encoding="utf-8",
    )
    run("dpkg-deb", "--root-owner-group", "--build", root, OUT / f"app-map-{VERSION}-linux-{ARCH}.deb")


if __name__ == "__main__":
    freeze()
    OUT.mkdir(parents=True, exist_ok=True)
    {"win32": windows, "darwin": macos}.get(sys.platform, linux)()
    print(*OUT.iterdir(), sep="\n")
