#!/usr/bin/env python3
"""
appwindow.py: the board in a window of its own, and the icon that opens it.

The board is a page served by the helper (`serve.py`). Opened as a tab it was one tab among
many, with a background program nobody could see behind it. Here the helper opens the page
in the browser's "app" form instead: a window with no tabs and no address bar, its own
taskbar button, in a browser instance that belongs to the board alone. The helper started
that instance, so it knows the moment the window is closed, and stops. Nothing is left
running that cannot be seen.

The instance is private and never signs in. A fresh Edge profile on Windows signs itself
into the user's Microsoft account and syncs their tabs and extensions unless it is told not
to (`headless-edge-scratch-profile-syncs-your-account.md`): the flags below are that
lesson's, and they are not optional.

No Edge or Chrome on the machine: the caller falls back to an ordinary tab.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import zlib

PRIVATE = {"edge": "--inprivate", "chrome": "--incognito"}


def find_browser() -> tuple[list[str], str] | None:
    """The command for a Chromium browser that has an app form, and which one it is."""
    stand_in = os.environ.get("VIBE_BOARD_BROWSER")  # tests: a stand-in for the real browser
    if stand_in:
        return list(json.loads(stand_in)), "edge"
    home, pf, pf86, local = pathlib.Path.home(), os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""), os.environ.get("LOCALAPPDATA", "")
    places = {
        "edge": [
            f"{pf86}/Microsoft/Edge/Application/msedge.exe", f"{pf}/Microsoft/Edge/Application/msedge.exe",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", shutil.which("microsoft-edge") or "",
        ],
        "chrome": [
            f"{pf}/Google/Chrome/Application/chrome.exe", f"{pf86}/Google/Chrome/Application/chrome.exe",
            f"{local}/Google/Chrome/Application/chrome.exe", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            str(home / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chromium-browser") or "",
        ],
    }
    for kind, paths in places.items():
        for p in paths:
            if p and not p.startswith("/Microsoft") and not p.startswith("/Google") and pathlib.Path(p).is_file():
                return [p], kind
    return None


def open_window(url: str, profile: pathlib.Path) -> subprocess.Popen | None:
    """Opens the board in its own window and returns the browser process (None: no such browser).

    The process lives exactly as long as the window, because the instance is the board's own
    (`profile`). If a window of that instance is somehow open already, the new process hands
    over to it and ends at once: the caller tells the two apart by how soon it ends.
    """
    found = find_browser()
    if not found:
        return None
    cmd, kind = found
    profile.mkdir(parents=True, exist_ok=True)
    args = [
        *cmd, f"--app={url}", f"--user-data-dir={profile}", PRIVATE[kind],
        "--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-extensions", "--disable-background-mode",
        "--disable-features=msImplicitSignin,msEdgeImplicitSignIn", "--window-size=1560,960",
    ]
    try:
        return subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


# --- The icon -----------------------------------------------------------------

def icon_png(size: int = 256) -> bytes:
    """The board's icon, drawn here so no picture file has to be kept: three columns on a dark tile."""
    s = size / 256
    tile_r, bars = 52 * s, [(52, 60, 196, "efefef"), (108, 60, 150, "338ced"), (164, 60, 112, "e76624")]

    def inside_round(x: float, y: float, x0: float, y0: float, x1: float, y1: float, r: float) -> bool:
        if not (x0 <= x < x1 and y0 <= y < y1):
            return False
        cx = min(max(x, x0 + r), x1 - r)
        cy = min(max(y, y0 + r), y1 - r)
        return (x - cx) ** 2 + (y - cy) ** 2 <= r * r

    rows = bytearray()
    for y in range(size):
        rows.append(0)  # PNG filter: none
        for x in range(size):
            px = (0, 0, 0, 0)
            if inside_round(x + 0.5, y + 0.5, 0, 0, size, size, tile_r):
                px = (0x15, 0x15, 0x15, 255)
                for bx, by, bottom, colour in bars:
                    if inside_round(x + 0.5, y + 0.5, bx * s, by * s, (bx + 40) * s, bottom * s, 9 * s):
                        px = (int(colour[0:2], 16), int(colour[2:4], 16), int(colour[4:6], 16), 255)
            rows.extend(px)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")


def write_icon(path: pathlib.Path) -> pathlib.Path:
    """An .ico holding the 256 px picture (Windows scales it for the smaller sizes)."""
    png = icon_png(256)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22) + png)
    return path


def make_shortcuts(serve_py: pathlib.Path, home: pathlib.Path) -> list[str]:
    """Windows: a Board shortcut on the Desktop and beside the launcher, with the board's icon.

    It starts the helper directly with the windowless Python, so a double-click shows no
    console at all. Returns the shortcuts written (empty off Windows, or with no pythonw).
    """
    pythonw = shutil.which("pythonw")
    if os.name != "nt" or not pythonw:
        return []
    icon = write_icon(home / "board.ico")
    kb_root = serve_py.resolve().parents[2]
    script = (
        "$w = New-Object -ComObject WScript.Shell; $made = @(); "
        "foreach ($dir in @([Environment]::GetFolderPath('Desktop'), $env:BOARD_KB)) { "
        "$p = Join-Path $dir 'Board.lnk'; $s = $w.CreateShortcut($p); "
        "$s.TargetPath = $env:BOARD_PYW; $s.Arguments = '\"' + $env:BOARD_SERVE + '\" --open'; "
        "$s.WorkingDirectory = $env:BOARD_KB; $s.IconLocation = $env:BOARD_ICON + ',0'; "
        "$s.Description = 'Board: every project on one page'; $s.Save(); $made += $p }; $made -join \"`n\""
    )
    env = {**os.environ, "BOARD_KB": str(kb_root), "BOARD_PYW": pythonw, "BOARD_SERVE": str(serve_py.resolve()), "BOARD_ICON": str(icon)}
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        return []
    try:
        r = subprocess.run(
            [shell, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip().lower().endswith(".lnk")]


if __name__ == "__main__":  # python appwindow.py <file.png>: look at the icon
    pathlib.Path(sys.argv[1]).write_bytes(icon_png(256))
