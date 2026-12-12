#!/usr/bin/env python3
"""
serve.py: the live board.

A small helper that runs on this computer only. It serves the board page, re-reads every
project when the page loads, and takes the changes made on the page: each becomes a request
file in that project's board outbox (`.vibe/.local/board-outbox/`, ignored by git), which the
project's own sessions apply. The helper never writes a project's tracked files and never
runs anything a page sent: a page can name a project that is on the board, one of ten
changes, and that change's own fields. It can also ask a question about the board, which
`ask.py` hands to Claude Code on stdin with read-only tools over a copy of the board's data
(never as a command, never over a project's files). Nothing else.

Who may talk to it:
  - only this computer: it listens on 127.0.0.1, never on the network;
  - only a page it served itself: a secret made at each launch rides every request;
  - only under its own address: a request whose Host or Origin is anything else is refused.
    That is what stops another website, or a domain re-pointed at this machine, from
    driving it (the hole Vite's dev server had: GHSA-vg6x-rcgg-rjx6).

Usage:
  python serve.py --open             start it (or find the one already running) and open the board
                                     in a window of its own (`appwindow.py`); closing that window
                                     stops the helper. With no Edge or Chrome: a browser tab.
  python serve.py --open --shortcut  the same, and put a Board icon on the Desktop if there is none
  python serve.py                    start it without opening anything
  python serve.py --port 47615       another port (0: any free one)
  python serve.py --root <folder>    the folder that holds the project checkouts
  python serve.py --stop             stop the one that is running
Opened as a tab or with no window, it stops by itself after four hours with no page open; the
page has a Stop button either way.

The helper runs with no window of its own (the launcher starts it with pythonw). On Windows a
program like that gets a NEW TERMINAL WINDOW for every console program it starts, unless
each one is started with "no window". The first real launch did exactly that: about 45 git
commands per read of the projects, a read a minute and at every click back into the page
(2026-12-12). So: every program this process starts is forced to have no window (below),
and a read starts as few as possible (a project not on the harness is re-read every five
minutes, not on every refresh; a harness project's read starts none once its git activity
is known).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hmac
import json
import logging
import os
import pathlib
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

if os.name == "nt":
    class _QuietPopen(subprocess.Popen):
        """Whatever this helper starts, now or in code not written yet, has no window of its own."""

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
            super().__init__(*args, **kwargs)

    subprocess.Popen = _QuietPopen  # type: ignore[misc]  # subprocess.run looks the name up at each call

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import appwindow  # noqa: E402
import ask as ask_mod  # noqa: E402
import build as build_mod  # noqa: E402
import snapshot as snap_mod  # noqa: E402  (puts the harness engine on the path)
import board_outbox  # noqa: E402
from core import git_run, load_config, read_jsonl  # noqa: E402
from vault_ops import VaultError  # noqa: E402

APP = "vibe-board"
DEFAULT_PORT = 47615
IDLE_SECONDS = 4 * 3600
STILL_SECONDS = 300  # how long a read that needs git is reused: such things change with commits, not clicks
MAX_BODY = 64 * 1024
STATE_FILE = pathlib.Path(os.environ.get("VIBE_BOARD_STATE") or pathlib.Path.home() / ".vibe" / "board-running.json")
HOME = STATE_FILE.parent  # the board's own folder, outside every repository
PROFILE = HOME / "board-window"  # the browser instance that is the board's window, and nothing else's
UI_FILE = HOME / "board-ui.json"  # folded columns and theme: the window is private, so the page cannot keep them itself
HANDED_OVER_SECONDS = 5  # a browser process that ends sooner found the board's window already open
LOG = logging.getLogger("board")


class Board:
    """What the helper knows: where the projects are, this launch's secret, the last full read."""

    def __init__(self, root: pathlib.Path, port: int) -> None:
        self.root, self.port = root, port
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.snap: dict[str, Any] | None = None
        self.seen = time.monotonic()
        self.kept: dict[tuple[str, str], tuple[float, Any]] = {}
        self.window_open = False  # true while the board's own window is up: then nothing stops the helper but its closing
        self.persist = False  # set for the real board (and a test's own folder): a trial run keeps nothing
        self.ui: dict[str, Any] = {}
        self.icon = appwindow.icon_png(64)

    def load_ui(self) -> None:
        try:
            self.set_ui(json.loads(UI_FILE.read_text(encoding="utf-8")), save=False)
        except (OSError, ValueError):
            pass

    def set_ui(self, raw: Any, save: bool = True) -> None:
        """What the reader set on the page, reduced to the three things it may hold."""
        raw = raw if isinstance(raw, dict) else {}
        names = lambda v: [str(x)[:20] for x in v][:12] if isinstance(v, list) else None  # noqa: E731
        ui = {k: names(raw.get(k)) for k in ("folded", "seen") if names(raw.get(k)) is not None}
        if raw.get("theme") in ("light", "dark"):
            ui["theme"] = raw["theme"]
        self.ui = ui
        if save and self.persist:
            UI_FILE.write_text(json.dumps(ui), encoding="utf-8")

    def hosts(self) -> set[str]:
        return {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}

    def _kept(self, what: str, repo: pathlib.Path, make: Any) -> Any:
        """A read that needs git, reused for STILL_SECONDS."""
        key, now = (what, str(repo)), time.monotonic()
        hit = self.kept.get(key)
        if hit and now - hit[0] < STILL_SECONDS:
            return hit[1]
        value = make()
        self.kept[key] = (now, value)
        return value

    def _harness(self, repo: pathlib.Path) -> dict[str, Any]:
        return snap_mod.harness_project(repo, self._kept("activity", repo, lambda: snap_mod.activity(repo)))

    def read_all(self) -> dict[str, Any]:
        projects, errors = [], []
        for kind, repo in snap_mod.discover(self.root):
            try:
                if kind == "vault":  # the Vault and the batons are plain files: always read fresh
                    projects.append(self._harness(repo))
                else:
                    projects.append(self._kept(kind, repo, lambda k=kind, r=repo: snap_mod.ledger_project(r, k)))
            except Exception as exc:  # noqa: BLE001  (one broken project must not blank the board)
                errors.append({"project": repo.name, "error": f"{type(exc).__name__}: {exc}"})
        snap = {"built": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "projects": projects, "errors": errors}
        build_mod.assign_colours(snap["projects"])
        with self.lock:
            self.snap = snap
        return snap

    def repo_of(self, name: str) -> pathlib.Path:
        """A harness project's checkout, found by the name the board shows. Never a path from the page."""
        for kind, repo in snap_mod.discover(self.root):
            if kind == "vault" and (load_config(repo)[0].get("project_name") or repo.name) == name:
                return repo
        raise VaultError(f"`{name[:60]}` is not a project the board can change.")

    def reread(self, repo: pathlib.Path) -> dict[str, Any]:
        """After a change: read that one project again and return the whole picture."""
        fresh = self._harness(repo)
        with self.lock:
            old = self.snap or {"projects": [], "errors": []}
            snap = {
                **old,
                "built": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                "projects": [fresh if p["name"] == fresh["name"] else p for p in old["projects"]],
            }
            build_mod.assign_colours(snap["projects"])
            self.snap = snap
        return snap

    def ask(self, body: dict[str, Any]) -> dict[str, Any]:
        """One change from the page: checked, then left in the project's outbox for its sessions."""
        repo = self.repo_of(str(body.get("project") or ""))
        cfg, _ = load_config(repo)
        probe = board_outbox.outbox_dir(repo) / "x.json"
        if git_run(repo, "check-ignore", "-q", "--", str(probe))[0] != 0:
            raise VaultError("That project does not keep `.vibe/.local/` out of git, so a change could ride a commit. Nothing was written.")
        # The check a session will make, against the project as it will be: refuse now what would be skipped later.
        rows, batons, _ = board_outbox.preview(repo, cfg, read_jsonl(repo / ".vibe" / "vault.jsonl"))
        board_outbox.apply_request(cfg, rows, batons, body, preview=True)
        req = board_outbox.write_request(repo, cfg, body)
        return {"ok": True, "rid": req["rid"], "text": board_outbox.describe(req), "snapshot": self.reread(repo)}

    def undo(self, body: dict[str, Any]) -> dict[str, Any]:
        repo = self.repo_of(str(body.get("project") or ""))
        return {"ok": board_outbox.cancel(repo, str(body.get("rid") or "")), "snapshot": self.reread(repo)}


class Handler(BaseHTTPRequestHandler):
    board: Board  # set once, before the server starts
    server_version = "board"
    sys_version = ""

    def log_message(self, fmt: str, *args: Any) -> None:  # no request lines on a console nobody watches
        return

    def _send(self, status: int, body: bytes, ctype: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        for k, v in {
            "Content-Type": ctype,
            "Content-Length": str(len(body)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Cross-Origin-Resource-Policy": "same-origin",
            **(extra or {}),
        }.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, obj: dict[str, Any]) -> None:
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _allowed(self, post: bool, secret: bool) -> bool:
        b = self.board
        if self.headers.get("Host", "") not in b.hosts():
            self._json(403, {"error": "Refused: this is not the board's own address."})
            return False
        if post:
            if self.headers.get("Origin", "") not in {f"http://{h}" for h in b.hosts()}:
                self._json(403, {"error": "Refused: the request did not come from the board's own page."})
                return False
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                self._json(415, {"error": "Refused: not JSON."})
                return False
        if secret and not hmac.compare_digest(self.headers.get("X-Board-Token", "").encode(), b.token.encode()):
            # A page served before the helper was restarted carries the old secret: it only needs a reload.
            self._json(403, {"error": "reload"})
            return False
        b.seen = time.monotonic()
        return True

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        try:
            if path in ("/", "/index.html"):
                if not self._allowed(post=False, secret=False):
                    return
                nonce = secrets.token_urlsafe(16)
                live = {"token": self.board.token, "ask": bool(ask_mod.claude_cmd()), "ui": self.board.ui}
                page = build_mod.build(self.board.read_all(), live=live, nonce=nonce)
                policy = (
                    f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; connect-src 'self'; "
                    "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
                )
                self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", {"Content-Security-Policy": policy})
            elif path == "/api/health":
                if self._allowed(post=False, secret=False):
                    self._json(200, {"app": APP})
            elif path == "/api/snapshot":
                if self._allowed(post=False, secret=True):
                    self._json(200, self.board.read_all())
            elif path == "/favicon.png":  # the window's and the taskbar button's picture
                if self._allowed(post=False, secret=False):
                    self._send(200, self.board.icon, "image/png")
            elif path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
            else:
                self._json(404, {"error": "Not found."})
        except Exception:  # noqa: BLE001
            LOG.exception("GET %s failed", path)
            self._json(500, {"error": "The board's helper hit an error. Its log has the details."})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        try:
            if path not in ("/api/request", "/api/undo", "/api/beat", "/api/ask", "/api/quit", "/api/ui"):
                self._json(404, {"error": "Not found."})
                return
            if not self._allowed(post=True, secret=True):
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY:
                self._json(413, {"error": "Too long."})
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            except ValueError:
                body = None
            if not isinstance(body, dict):
                self._json(400, {"error": "Not a request."})
                return
            if path == "/api/beat":
                self._json(200, {"ok": True})
                return
            if path == "/api/ui":
                self.board.set_ui(body.get("ui"))
                self._json(200, {"ok": True})
                return
            if path == "/api/quit":  # the page's Stop button, and `serve.py --stop`
                self._json(200, {"ok": True})
                LOG.info("stopped on request")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if path == "/api/ask":
                answer = ask_mod.ask(
                    self.board.read_all(), str(body.get("question") or ""), str(body.get("session") or ""),
                    folder=ask_mod.brief_dir(self.board.root),
                )
                self._json(400 if "error" in answer else 200, answer)
                return
            try:
                self._json(200, self.board.ask(body) if path == "/api/request" else self.board.undo(body))
            except VaultError as exc:
                self._json(400, {"error": str(exc)})
        except Exception:  # noqa: BLE001
            LOG.exception("POST %s failed", path)
            self._json(500, {"error": "The board's helper hit an error. Its log has the details."})


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows "reuse" lets a second helper bind the same port silently
    daemon_threads = True


def running(port: int) -> bool:
    """Is a board helper already answering on this port?"""
    if not port:
        return False
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # this machine, never through a proxy
    try:
        with opener.open(f"http://127.0.0.1:{port}/api/health", timeout=1.5) as r:
            return json.loads(r.read().decode("utf-8")).get("app") == APP
    except Exception:  # noqa: BLE001
        return False


def stop_running() -> str:
    """Asks the helper named in the state file to stop. Returns a line saying what happened."""
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        port, token = int(state["port"]), str(state["token"])
    except (OSError, ValueError, KeyError):
        return "board: no helper is running"
    if not running(port):
        return "board: no helper is running"
    host = f"127.0.0.1:{port}"
    req = urllib.request.Request(
        f"http://{host}/api/quit", data=b"{}", method="POST",
        headers={"Host": host, "Origin": f"http://{host}", "Content-Type": "application/json", "X-Board-Token": token},
    )
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as r:
            return "board: stopped" if r.status == 200 else f"board: it answered {r.status}"
    except Exception as exc:  # noqa: BLE001
        return f"board: could not stop it ({exc})"


def show(url: str) -> subprocess.Popen | None:
    """Opens the board: its own window where there is a browser for that, else a tab."""
    proc = appwindow.open_window(url, PROFILE)
    if proc is None:
        webbrowser.open(url)
    return proc


def main() -> None:
    snap_mod.configure_utf8()
    ap = argparse.ArgumentParser(description="The live board: a helper on this computer only")
    ap.add_argument("--open", action="store_true", help="open the board in the browser")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--root", default="", help="folder that holds the project checkouts")
    ap.add_argument("--idle", type=int, default=IDLE_SECONDS, help="stop after this many seconds with no page open")
    ap.add_argument("--stop", action="store_true", help="stop the helper that is running")
    ap.add_argument("--shortcut", action="store_true", help="put a Board icon on the Desktop (Windows) if there is none")
    a = ap.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=str(pathlib.Path.home() / ".vibe" / "board.log"), level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if a.stop:
        print(stop_running(), flush=True)
        return
    if a.shortcut and not (pathlib.Path.home() / "Desktop" / "Board.lnk").is_file():
        made = appwindow.make_shortcuts(pathlib.Path(__file__), HOME)
        LOG.info("shortcuts: %s", ", ".join(made) or "none made")
    if running(a.port):
        url = f"http://127.0.0.1:{a.port}/"
        print(f"board: already running at {url}", flush=True)
        if a.open:
            show(url)  # another window onto the helper that is up; that helper keeps watching its own
        return
    httpd = None
    for port in [a.port] + ([a.port + i for i in range(1, 21)] if a.port else []):
        try:
            httpd = Server(("127.0.0.1", port), Handler)
            break
        except OSError:  # something else has that port
            continue
    if httpd is None:
        LOG.error("no free port from %s", a.port)
        raise SystemExit(f"board: no free port from {a.port}")
    port = httpd.server_address[1]
    root = pathlib.Path(a.root).resolve() if a.root else snap_mod.KB_ROOT.parent
    board = Handler.board = Board(root, port)
    url = f"http://127.0.0.1:{port}/"
    # The real projects, or a test's own folder: a trial root keeps no state file and no settings.
    named = board.persist = (not a.root) or bool(os.environ.get("VIBE_BOARD_STATE"))
    if named:  # so `--stop` can find this helper and be believed by it; written before the line that says it is up
        board.load_ui()
        STATE_FILE.write_text(json.dumps({"pid": os.getpid(), "port": port, "token": board.token}), encoding="utf-8")
    LOG.info("started at %s for %s", url, root)
    print(f"board: {url}", flush=True)

    def watch() -> None:
        # With the board's own window up, only its closing stops the helper (a window left
        # open overnight goes quiet, it has not gone away). Otherwise: no page for `idle` seconds.
        while board.window_open or time.monotonic() - board.seen < a.idle:
            time.sleep(min(30, max(1, a.idle / 4)))
        LOG.info("no page open for %ss: stopping", a.idle)
        httpd.shutdown()

    def until_closed(window: subprocess.Popen) -> None:
        opened = time.monotonic()
        window.wait()
        if time.monotonic() - opened < HANDED_OVER_SECONDS:
            LOG.info("the board's window was already open: the new one joined it, and the idle rule applies")
            board.window_open = False
            board.seen = time.monotonic()
            return
        LOG.info("the board's window was closed: stopping")
        httpd.shutdown()

    if a.open:
        window = show(url)
        if window is not None:
            board.window_open = True
            threading.Thread(target=until_closed, args=(window,), daemon=True).start()
    threading.Thread(target=watch, daemon=True).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        if named:
            try:
                STATE_FILE.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    main()
