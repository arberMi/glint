"""Recolor scenes to match the wallpaper, using colors matugen or pywal wrote."""
import colorsys
import json
import os
import re
from pathlib import Path

from engine import luma, mix, scale, smooth

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache"))
STATE = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local/state"))
OWN = CONFIG / "glint/colors.json"  # always wins if it exists
KNOWN = [CONFIG / "quickshell/colors.json", CACHE / "wal/colors.json", STATE / "caelestia/scheme.json"]


def find():
    """The color file to use: glint's own, else the most recently written."""
    if OWN.is_file():
        return OWN
    return max((p for p in KNOWN if p.is_file()), key=lambda p: p.stat().st_mtime, default=None)


def read(path):
    """Collect every named hex color in a JSON file, however it is nested."""
    colors = {}

    def walk(node, key=""):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, k)
        elif isinstance(node, str) and re.fullmatch(r"#?[0-9a-fA-F]{6}", node):
            h = node.lstrip("#")
            colors.setdefault(key.lower().replace("_", ""), tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)))

    walk(json.loads(path.read_text()))
    return colors


def choose(colors):
    """Pick (cool accent, warm accent, light) from a palette."""
    terminal = [c for k, c in colors.items() if re.fullmatch(r"(term|color)\d+", k)]

    def hsv(c):
        return colorsys.rgb_to_hsv(*(v / 255 for v in c))

    def vivid(c):
        return hsv(c)[1] * hsv(c)[2]

    main = colors.get("primary") or max(terminal, key=vivid, default=None)
    if not main:
        raise ValueError("no colors found")

    def contrast(c):
        apart = abs(hsv(c)[0] - hsv(main)[0])
        return min(apart, 1 - apart) * vivid(c)

    others = terminal + [colors[k] for k in ("secondary", "tertiary") if k in colors]
    second = max(others, key=contrast, default=main)
    ends = [colors[k] for k in ("foreground", "onsurface", "background", "surface") if k in colors]
    # the wallpaper's cooler accent paints sea and sky, its warmer one wood and stone
    cool, warm = sorted((main, second), key=lambda c: (c[0] - c[2]) / (max(c) + 1))
    return cool, warm, max(ends, key=luma, default=(235, 235, 235))


class Grade:
    """Maps scene colors onto the palette and follows it when it changes.

    Brightness is kept, so shapes and shading survive. Cool colors (sea, sky)
    move towards the cooler accent, warm ones (wood, stone) to the warmer one.
    """

    def __init__(self, path):
        self.path = path
        self.stamp = None
        self.cache = {}
        self.refresh()

    def refresh(self):
        """Reload if the file changed. A half-written file is retried later."""
        try:
            stamp = self.path.stat().st_mtime_ns
            if stamp == self.stamp:
                return
            self.cool, self.warm, self.light = choose(read(self.path))
        except (OSError, ValueError):
            if self.stamp is None:
                raise
            return
        self.stamp = stamp
        self.cache.clear()

    def ramp(self, accent, level):
        top, middle = luma(self.light), luma(accent)
        if level <= middle:
            k = level / max(1, middle)
            c = scale(accent, k)
            rich = 1 + .9 * (1 - k)  # pastels turn grey when darkened, so add color back
            return tuple(max(0, level + (v - level) * rich) for v in c)
        return mix(accent, self.light, min(1, (level - middle) / max(1, top - middle)))

    def __call__(self, c):
        key = (int(c[0]) >> 2, int(c[1]) >> 2, int(c[2]) >> 2)
        out = self.cache.get(key)
        if out is None:
            r, g, b = c = tuple(max(0, min(255, v)) for v in c)
            level = luma(c)
            warm = smooth((r - b + 12) / 60)
            target = mix(self.ramp(self.cool, level), self.ramp(self.warm, level), warm)
            # flags and lit windows are accents: let them mostly stay themselves
            hue, vivid, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            red = vivid > .7 and (hue < .035 or hue > .97)
            lamp = .08 < hue < .14 and vivid > .5 and r > 210
            strength = .25 if red or lamp else .82
            out = self.cache[key] = mix(c, target, strength)
        return out
