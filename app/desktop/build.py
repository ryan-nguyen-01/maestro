#!/usr/bin/env python3
"""Make Maestro.app for this Mac, from main.swift and icon.svg beside this file.

  python3 maestro/app/desktop/build.py                put it into ~/Applications
  python3 maestro/app/desktop/build.py --to FOLDER

The app holds only the window, the menus, and the Dock. The page and the engine stay in this repository, so a `git pull` is
enough to update them. It is signed for this Mac only; every Mac makes its own.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SIZES = [(size, scale) for size in (16, 32, 128, 256, 512) for scale in (1, 2)]
FOLDERS = "Maestro mở dự án của bạn trong thư mục này, để agent đọc và sửa code khi bạn giao việc."


def shell_id() -> str:
    """What the app was built from. The engine compares it with these two files (actions.py), and says when a new build is due."""
    return hashlib.sha256(b"".join((HERE / f).read_bytes() for f in ("main.swift", "icon.svg"))).hexdigest()[:16]


def run(*cmd, **kw) -> None:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"Không dựng được app. Lệnh `{cmd[0]}` báo:\n{(r.stderr or r.stdout).strip()}")


def info(python: str) -> dict:
    version = (REPO / "platform/.workspace/framework/VERSION").read_text(encoding="utf-8").strip()
    return {
        "CFBundleIdentifier": "dev.maestro.desktop", "CFBundleName": "Maestro", "CFBundleDisplayName": "Maestro", "CFBundleExecutable": "Maestro",
        "CFBundleIconFile": "Maestro", "CFBundlePackageType": "APPL", "CFBundleShortVersionString": version, "CFBundleVersion": version,
        "CFBundleDevelopmentRegion": "vi", "CFBundleLocalizations": ["vi"], "LSMinimumSystemVersion": "14.0",
        "LSApplicationCategoryType": "public.app-category.developer-tools", "NSHighResolutionCapable": True,
        "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},  # the page comes from this computer
        **{f"NS{name}UsageDescription": FOLDERS for name in ("DocumentsFolder", "DesktopFolder", "DownloadsFolder", "NetworkVolumes", "RemovableVolumes")},
        "MaestroRepo": str(REPO), "MaestroPython": python, "MaestroShell": shell_id()}


def build(to: Path) -> Path:
    if sys.platform != "darwin":
        sys.exit("App này chỉ dựng được trên Mac. Ở Windows hay Linux: chạy `python3 maestro/app`, rồi chọn “Cài app” trong trình duyệt.")
    if subprocess.run(["xcrun", "--sdk", "macosx", "--find", "swiftc"], capture_output=True).returncode:
        sys.exit("Cần bộ công cụ dòng lệnh của Xcode. Chạy `xcode-select --install`, rồi chạy lại lệnh này.")
    to.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".maestro-build-", dir=to) as tmp:  # beside its place, so that the last step is one move
        app, icons = Path(tmp) / "Maestro.app", Path(tmp) / "Maestro.iconset"
        for folder in (app / "Contents/MacOS", app / "Contents/Resources", icons):
            folder.mkdir(parents=True)
        run("xcrun", "--sdk", "macosx", "swiftc", "-swift-version", "5", "-O", "-target", f"{platform.machine()}-apple-macos14.0",
            "-o", app / "Contents/MacOS/Maestro", HERE / "main.swift")
        for size, scale in SIZES:
            run("sips", "-s", "format", "png", "-z", size * scale, size * scale, HERE / "icon.svg",
                "--out", icons / f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png")
        run("iconutil", "-c", "icns", icons, "-o", app / "Contents/Resources/Maestro.icns")
        with (app / "Contents/Info.plist").open("wb") as f:
            plistlib.dump(info(sys.executable), f)
        run("codesign", "--force", "--sign", "-", app)
        place, old = to / "Maestro.app", Path(tmp) / "old.app"
        if place.exists():
            os.rename(place, old)  # one that runs now keeps running from there
        os.rename(app, place)
        shutil.rmtree(old, ignore_errors=True)
    return place


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--to", type=Path, default=Path.home() / "Applications")
    place = build(ap.parse_args().to.expanduser().resolve())
    print(f"Đã dựng {place}\nMở nó từ Launchpad hoặc bằng: open {str(place).replace(' ', chr(92) + ' ')}\n"
          "Lần mở đầu, macOS có thể hỏi có cho Maestro đọc thư mục Documents không: đó là nơi dự án của bạn nằm.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
