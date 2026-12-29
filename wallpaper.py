"""Run a scene as the desktop background, using kitty's panel support."""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

NAME = "glint-wallpaper"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"glint-{os.getuid()}"
PIDS, LOG = RUNTIME / "wallpaper.pids", RUNTIME / "wallpaper.log"


def running():
    """Our panels that are still alive. A reused pid is never mistaken for one."""
    try:
        pids = [int(p) for p in PIDS.read_text().split()]
    except (OSError, ValueError):
        return []
    alive = []
    for pid in pids:
        try:
            command = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            # kitten hands over to kitty, which spells --class as --app-id
            if any(arg.endswith(b"=" + NAME.encode()) for arg in command):
                alive.append(pid)
        except OSError:
            pass
    return alive


def stop():
    pids = running()
    for pid in pids:
        os.kill(pid, signal.SIGTERM)
    limit = time.monotonic() + 3
    while running() and time.monotonic() < limit:
        time.sleep(.05)
    PIDS.unlink(missing_ok=True)
    return len(pids)


def outputs():
    try:
        text = subprocess.run(["kitten", "panel", "--output-name=listjson"],
                              capture_output=True, text=True, timeout=10).stdout
        return [o["name"] for o in json.loads(text)]
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        return []


def start(command, wanted, font_size):
    """Start one panel per monitor, each running command."""
    if not shutil.which("kitten"):
        sys.exit("glint: live wallpaper needs kitty installed (it draws the background layer)")
    found = outputs()
    if not found:
        sys.exit("glint: no monitors found; live wallpaper needs Wayland with layer-shell (Hyprland, Sway, ...)")
    if wanted and wanted not in found:
        sys.exit(f"glint: no monitor called {wanted} (found: {', '.join(found)})")
    stop()
    RUNTIME.mkdir(mode=0o700, exist_ok=True)
    children = []
    with open(LOG, "w") as log:
        for name in [wanted] if wanted else found:
            panel = ["kitten", "panel", "--edge=background", f"--class={NAME}", f"--output-name={name}",
                     "--config=NONE", "-o", "window_padding_width=0", "-o", "window_margin_width=0",
                     "-o", "background=#0c2c3a", "-o", f"font_size={font_size}"]
            children.append(subprocess.Popen(panel + command, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                             start_new_session=True, env={**os.environ, "GLINT_OUTPUT": name}))
    PIDS.write_text(" ".join(str(c.pid) for c in children))
    time.sleep(1.5)
    if any(c.poll() is not None for c in children):
        stop()
        sys.exit(f"glint: the wallpaper did not start:\n{LOG.read_text().strip()}")
    return [wanted] if wanted else found


def hyprland(request):
    path = Path(os.environ["XDG_RUNTIME_DIR"]) / "hypr" / os.environ["HYPRLAND_INSTANCE_SIGNATURE"] / ".socket.sock"
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(.5)
        s.connect(str(path))
        s.sendall(b"j/" + request)
        data = b""
        while chunk := s.recv(65536):
            data += chunk
    return json.loads(data)


def pace():
    """How fast to draw: 0 when hidden by a fullscreen window, .5 on battery."""
    try:
        shown = {m["activeWorkspace"]["id"] for m in hyprland(b"monitors") if m["name"] == os.environ["GLINT_OUTPUT"]}
        if any(w["id"] in shown and w["hasfullscreen"] for w in hyprland(b"workspaces")):
            return 0
    except (OSError, KeyError, ValueError):
        pass  # not Hyprland: keep drawing
    for supply in Path("/sys/class/power_supply").glob("BAT*/status"):
        try:
            if supply.read_text().strip() == "Discharging":
                return .5
        except OSError:
            pass
    return 1


_monitor = {"checked": 0, "box": None}


def pointer():
    """Where the mouse is on our monitor, from 0 to 1 each way, or None.

    Asking Hyprland means scenes can follow it over other windows too.
    """
    now = time.monotonic()
    try:
        if now - _monitor["checked"] > 5:
            _monitor["checked"], _monitor["box"] = now, None
            for m in hyprland(b"monitors"):
                if m["name"] == os.environ["GLINT_OUTPUT"]:
                    w, h = m["width"] / m["scale"], m["height"] / m["scale"]
                    if m["transform"] % 2:  # on its side
                        w, h = h, w
                    _monitor["box"] = m["x"], m["y"], w, h
        if not _monitor["box"]:
            return None
        at = hyprland(b"cursorpos")
        x, y, w, h = _monitor["box"]
        x, y = (at["x"] - x) / w, (at["y"] - y) / h
        return (x, y) if 0 <= x < 1 and 0 <= y < 1 else None
    except (OSError, KeyError, ValueError):
        return None  # not Hyprland: the terminal still reports it over the bare desktop
