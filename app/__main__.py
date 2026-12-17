"""The Maestro app: give work to Claude Code and Codex, and get it back with evidence.

  python3 maestro/app                     open it in the browser
  python3 maestro/app --port 4400 --no-browser
  python3 maestro/app/desktop/build.py    make the Mac app of it
"""
from __future__ import annotations

import argparse
import os
import signal
import sys
import threading
import webbrowser

if sys.version_info < (3, 9):
    sys.exit("Maestro cần Python 3.9 trở lên.")
sys.dont_write_bytecode = True

import actions  # noqa: E402
import server  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(prog="python3 maestro/app", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=4321)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    there = server.running()
    if there:
        print(f"Maestro đang chạy sẵn ở {there}", flush=True)
        if not args.no_browser:
            webbrowser.open(there)
        return 0
    try:
        app = server.make(args.port)
    except OSError:  # taken by another program
        app = server.make(0)
    port = app.server_address[1]
    actions.store("engine.json", {"port": port, "pid": os.getpid()})
    print(f"Maestro đang chạy ở {server.address(port)}\nĐóng bằng Ctrl+C.", flush=True)
    if not args.no_browser:
        webbrowser.open(server.address(port))

    def leave(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, leave)
    if os.environ.get("MAESTRO_DESKTOP"):  # the Mac app holds the other end of stdin, and lets go of it however it ends
        threading.Thread(target=lambda: (sys.stdin.read(), os.kill(os.getpid(), signal.SIGTERM)), daemon=True).start()
    try:
        app.serve_forever()
    except KeyboardInterrupt:
        live = server.desk.live()
        if live:
            print(f"\nĐang dừng {len(live)} việc, để lần sau làm tiếp được…", flush=True)
        server.desk.close()
        actions.store("engine.json", {})
        print("\nĐã đóng.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
