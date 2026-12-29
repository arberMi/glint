"""Terminal canvas, shape rasterizer and playback loop."""
import math
import os
import random
import re
import select
import shutil
import signal
import sys
import time

# Which character best fits a cell, by which of its 2x4 sub-pixels are filled.
_SHAPES = {
    "/": "01 01 10 10", "\\": "10 10 01 01", "|": "10 10 10 10", "_": "00 00 00 11",
    "-": "00 11 00 00", "=": "00 11 11 00", '"': "11 00 00 00", "'": "01 00 00 00",
    "`": "10 00 00 00", ".": "00 00 00 01", ",": "00 00 00 10", "L": "10 10 10 11",
    "J": "01 01 01 11", "7": "11 01 01 01", "P": "11 11 10 10", "b": "10 10 11 11",
    "d": "01 01 11 11", "q": "11 11 01 01", "o": "00 00 11 11", "#": "11 11 11 11",
    "^": "11 11 00 00", "Y": "11 11 11 00", "r": "11 10 10 10", "a": "00 11 11 11",
    "l": "01 01 01 01",
}


def _shape_table():
    shapes = [(c, int(bits.replace(" ", ""), 2)) for c, bits in _SHAPES.items()]
    table = [min(shapes, key=lambda s: (s[1] ^ mask).bit_count())[0] for mask in range(256)]
    return [{"l": "|"}.get(c, c) for c in table]


GLYPH_FOR_MASK = _shape_table()


def mix(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


def scale(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


_rng = random.Random(11)
NOISE = [_rng.random() for _ in range(4096)]


def smooth(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def cloud(x, y, period):
    """Fractal value noise that wraps horizontally after `period` cells."""
    total, amp, size = 0, .5, 26
    for octave in range(4):
        gx, gy = x / size, y / size * 2.4
        ix, iy = int(gx), int(gy)
        fx, fy = smooth(gx - ix), smooth(gy - iy)
        wrap = max(1, round(period / size))

        def at(i, j):
            return NOISE[(i % wrap * 131 + j * 977 + octave * 389) % 4096]

        top = at(ix, iy) + (at(ix + 1, iy) - at(ix, iy)) * fx
        low = at(ix, iy + 1) + (at(ix + 1, iy + 1) - at(ix, iy + 1)) * fx
        total += (top + (low - top) * fy) * amp
        amp, size = amp / 2, size / 2
    return total


def luma(c):
    return .30 * c[0] + .59 * c[1] + .11 * c[2]


def average(colors):
    n = len(colors)
    r, g, b = map(sum, zip(*colors))
    return (r / n, g / n, b / n)


def two_tone(colors):
    """Fit eight sub-pixel colors into one cell: (char, color, background).

    The character traces the edge between the light and the dark part. Returns
    None when the cell is even and has no edge worth tracing.
    """
    levels = [luma(c) for c in colors]
    low, high = min(levels), max(levels)
    if high - low < 26:
        return None
    middle = (low + high) / 2
    light = [level > middle for level in levels]
    fg = average([c for c, on in zip(colors, light) if on])
    bg = average([c for c, on in zip(colors, light) if not on])
    if sum(light) > 4:  # characters are thin: let the larger part be the background
        fg, bg, light = bg, fg, [not on for on in light]
    bits = 0
    for on in light:
        bits = bits * 2 + on
    return GLYPH_FOR_MASK[bits], fg, bg


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ch = [" "] * (w * h)
        self.fg = [(0, 0, 0)] * (w * h)
        self.bg = [(0, 0, 0)] * (w * h)

    def put(self, x, y, ch, fg, bg=None):
        """Draw one character. Without bg, the background already there stays."""
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            self.ch[i], self.fg[i] = ch, fg
            if bg:
                self.bg[i] = bg


class Mask:
    """Shape ids at 2x4 sub-pixels per cell. Sub-pixels are roughly square."""

    def __init__(self, w, h):
        self.w, self.h = w * 2, h * 4
        self.clear()

    def clear(self):
        self.data = bytearray(self.w * self.h)

    def polygon(self, points, ident):
        ys = [p[1] for p in points]
        edges = [(a, b) if a[1] < b[1] else (b, a)
                 for a, b in zip(points, points[1:] + points[:1]) if a[1] != b[1]]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            yc = y + .5
            xs = sorted(a[0] + (yc - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                        for a, b in edges if a[1] <= yc < b[1])
            for x0, x1 in zip(xs[::2], xs[1::2]):
                x0, x1 = max(0, round(x0)), min(self.w, round(x1))
                if x1 > x0:
                    self.data[y * self.w + x0:y * self.w + x1] = bytes((ident,)) * (x1 - x0)

    def cell(self, x, y):
        """The eight ids in a cell, left to right, top to bottom."""
        d, w = self.data, self.w
        i = y * 4 * w + x * 2
        return d[i:i + 2] + d[i + w:i + w + 2] + d[i + 2 * w:i + 2 * w + 2] + d[i + 3 * w:i + 3 * w + 2]


def line_cells(x0, y0, x1, y1):
    """Yield (x, y, char) for a line given in cell coordinates."""
    dx, dy = x1 - x0, y1 - y0
    if abs(dx) >= abs(dy):  # shallow: one character per column
        if dx < 0:
            x0, y0, x1, y1, dx, dy = x1, y1, x0, y0, -dx, -dy
        slope = dy / dx if dx else 0
        for x in range(int(x0), int(x1) + 1):
            y = y0 + slope * max(0, min(dx, x + .5 - x0))
            if abs(slope) > .6:
                ch = "\\" if slope > 0 else "/"
            else:
                ch = "\"-_"[min(2, int(y % 1 * 3))]
            yield x, int(y), ch
    else:
        if dy < 0:
            x0, y0, x1, y1, dx, dy = x1, y1, x0, y0, -dx, -dy
        slope = dx / dy
        ch = "|" if abs(slope) < .3 else "\\" if slope > 0 else "/"
        for y in range(int(y0), int(y1) + 1):
            yield int(x0 + slope * max(0, min(dy, y + .5 - y0))), y, ch


def paint_rows(at, w, h):
    """Paint a background a row at a time, so it can be done between frames.

    at(x, y) gives the color of a dot; there are 2 across and 4 down per character.
    """
    for y in range(h):
        row = []
        for x in range(w):
            dots = [at(x * 2 + a, y * 4 + b) for b in range(4) for a in (0, 1)]
            cell = two_tone(dots)
            if not cell:
                c = average(dots)
                n = NOISE[(x * 71 + y * 389) % 4096]
                cell = ".:'`-, "[int(n * 7)], scale(c, .94 if luma(c) > 120 else 1.25), c
            row.append(cell)
        yield row


# Loose dots: {y * w + x: color}, with w and h counted in dots.

def brush(dots, w, h, points, color):
    """A brush stroke through (x, y, thickness)."""
    for (x0, y0, r0), (x1, y1, r1) in zip(points, points[1:]):
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.3))
        for s in range(n + 1):
            k = s / n
            x, y, r = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, (r0 + (r1 - r0) * k) / 2
            left, top = math.floor(x - r + .5), math.floor(y - r + .5)
            for py in range(max(0, top), min(h, max(top + 1, math.floor(y + r + .5)))):
                for px in range(max(0, left), min(w, max(left + 1, math.floor(x + r + .5)))):
                    dots[py * w + px] = color


def fill(dots, w, h, points, color):
    """Fill a polygon with a color, or with color(x, y)."""
    edges = [(a, b) if a[1] < b[1] else (b, a) for a, b in zip(points, points[1:] + points[:1]) if a[1] != b[1]]
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(h, int(max(ys)) + 1)):
        xs = sorted(a[0] + (y + .5 - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                    for a, b in edges if a[1] <= y + .5 < b[1])
        for x0, x1 in zip(xs[::2], xs[1::2]):
            for x in range(max(0, round(x0)), min(w, round(x1))):
                dots[y * w + x] = color(x, y) if callable(color) else color


def settle(canvas, dots):
    """Draw loose dots onto the canvas, over what is there."""
    cells = {}
    for i, c in dots.items():
        y, x = divmod(i, canvas.w * 2)
        cells.setdefault((y >> 2) * canvas.w + (x >> 1), [None] * 8)[(y & 3) * 2 + (x & 1)] = c
    for i, eight in cells.items():
        inked = [c for c in eight if c]
        if len(inked) < 8:
            # the outline matters most: one color for the dots, one for behind
            bits = 0
            for c in eight:
                bits = bits * 2 + (c is not None)
            a, b = average(inked), canvas.bg[i]
            if len(inked) > 4:
                a, b, bits = b, a, 255 - bits
            canvas.ch[i], canvas.fg[i], canvas.bg[i] = GLYPH_FOR_MASK[bits], a, b
            continue
        cell = two_tone(eight)
        if not cell:
            c = average(eight)
            n = NOISE[(i * 31) % 4096]
            cell = "%#&@"[int(n * 4)], scale(c, 1.18) if luma(c) < 150 else scale(c, .9), c
        canvas.ch[i], canvas.fg[i], canvas.bg[i] = cell


class Spread:
    """A background that new ones flow over from a point, like ink into wet paper.

    `cells` holds (char, color, background) for every cell, and `owner` the tag
    of the background each one belongs to by now.
    """

    def __init__(self, w, h, cells, tag=0):
        self.w, self.h = w, h
        self.cells, self.owner = list(cells), [tag] * (w * h)
        self.order = [0] * (w * h)  # so an older wave never paints over a newer one
        self.waves, self.count = [], 0
        self.ragged = [(cloud(i % w * 1.6, i // w * 1.6, 9999) - .47) * .36 for i in range(w * h)]

    def start(self, x, y, cells, tag, t, seconds=1.6):
        """Let `cells` flow out from cell (x, y), beginning at time t."""
        reach = math.hypot(max(x, self.w - x), max(y, self.h - y) * 2) + 1
        arrivals = []
        for i in range(self.w * self.h):
            cx, cy = i % self.w, i // self.w
            far = math.hypot(cx - x, (cy - y) * 2) / reach
            far += self.ragged[i] * min(1, far * 6)
            arrivals.append((t + seconds * max(0, far) ** .8, i))
        arrivals.sort(reverse=True)
        self.count += 1
        self.waves.append((arrivals, list(cells), tag, self.count))

    def step(self, t):
        """Move on to time t. Return the cells the edge has just reached."""
        fresh = []
        for arrivals, cells, tag, number in self.waves:
            while arrivals and arrivals[-1][0] <= t:
                i = arrivals.pop()[1]
                if self.order[i] < number:
                    self.order[i], self.owner[i], self.cells[i] = number, tag, cells[i]
                    fresh.append(i)
        self.waves = [wave for wave in self.waves if wave[0]]
        return fresh


def _sgr(kind, c, truecolor):
    r, g, b = (max(0, min(255, int(v))) & 0xFC for v in c)
    if truecolor:
        return f"\x1b[{kind};2;{r};{g};{b}m"
    r, g, b = (round(v / 255 * 5) for v in (r, g, b))
    return f"\x1b[{kind};5;{16 + 36 * r + 6 * g + b}m"


def encode(canvas, previous, truecolor=True, grade=None):
    """Return (escape text, cells), writing only what changed since previous.

    grade, if given, maps each scene color to the one to show.
    """
    out, cells = [], []
    fg_now = bg_now = None
    w, pos = canvas.w, -1
    codes = {}
    paint = grade or (lambda c: c)
    for i, (ch, fg, bg) in enumerate(zip(canvas.ch, canvas.fg, canvas.bg)):
        f = codes.get((38, fg)) or codes.setdefault((38, fg), _sgr(38, paint(fg), truecolor))
        b = codes.get((48, bg)) or codes.setdefault((48, bg), _sgr(48, paint(bg), truecolor))
        cell = (ch, f, b)
        cells.append(cell)
        if previous and previous[i] == cell:
            continue
        if i != pos or i % w == 0:
            out.append(f"\x1b[{i // w + 1};{i % w + 1}H")
        if f != fg_now and ch != " ":
            out.append(f)
            fg_now = f
        if b != bg_now:
            out.append(b)
            bg_now = b
        out.append(ch)
        pos = i + 1
    return "".join(out), cells


_REPORT = re.compile(rb"\x1b\[<(\d+);(\d+);(\d+)([Mm])")
_PARTIAL = re.compile(rb"\x1b(\[<?[\d;]*)?$")


def read_input(data):
    """Split terminal input into (mouse events, keys, unfinished rest).

    An event is ("point" or "click", x, y), in cells.
    """
    events = []
    for button, x, y, end in _REPORT.findall(data):
        button, x, y = int(button), int(x) - 1, int(y) - 1
        events.append(("point", x, y))
        if end == b"M" and button & 0b11100011 == 0:  # left button, pressed, not dragged or scrolled
            events.append(("click", x, y))
    keys = _REPORT.sub(b"", data)
    partial = _PARTIAL.search(keys) if data != b"\x1b" else None  # that is the Esc key itself
    if partial:
        return events, keys[:partial.start()], partial[0]
    return events, keys, b""


def play(scene_class, fps, seconds=None, speed=1, grade=None, pace=None, pointer=None):
    """Run a scene in this terminal.

    pace, if given, is asked every other second for a frame rate factor; 0 pauses.
    pointer, if given, is asked every frame where the mouse is, as fractions of
    the width and height, or None. It sees the mouse where the terminal does not.
    """
    truecolor = os.environ.get("COLORTERM", "") in ("truecolor", "24bit")
    if not sys.stdout.isatty():  # piped: one plain still
        w, h = shutil.get_terminal_size((100, 36))
        canvas = Canvas(w, h)
        scene_class(w, h).draw(canvas, 0)
        for y in range(h):
            print("".join(canvas.ch[y * w:(y + 1) * w]).rstrip())
        return

    keys = saved = None
    if sys.stdin.isatty():
        import termios
        import tty
        keys = sys.stdin.fileno()
        saved = termios.tcgetattr(keys)

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)  # even if the parent had it ignored
    # foot: a solid sea color for any pixels left over beside the character grid
    foot = os.environ.get("TERM", "").startswith("foot")
    size = scene = canvas = previous = None
    mouse = hasattr(scene_class, "point") or hasattr(scene_class, "click")
    rest, seen = b"", None

    def tell(event, x, y):
        if hasattr(scene, event):
            getattr(scene, event)(x, y)

    try:
        if saved:
            tty.setcbreak(keys)
            mode = termios.tcgetattr(keys)
            mode[6][termios.VMIN] = 0  # never block: Ctrl+C can wake select with no key to read
            termios.tcsetattr(keys, termios.TCSANOW, mode)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l" + "\x1b]11;[100]#0c2c3a\x1b\\" * foot
                         + "\x1b[?1003h\x1b[?1006h" * mouse)
        start = last = time.monotonic()
        clock, checked, factor = 0, None, 1
        while seconds is None or time.monotonic() - start < seconds:
            began = time.monotonic()
            if checked is None or began - checked > 2:
                checked = began
                if pace:
                    factor = pace()
                if grade:
                    grade.refresh()
            if factor:
                clock += (began - last) * speed
            last = began
            if not factor:
                time.sleep(.5)
                continue
            now = shutil.get_terminal_size()
            if now != size:
                size, previous = now, None
                canvas, scene = Canvas(*size), scene_class(*size)
                sys.stdout.write("\x1b[0m\x1b[2J")
            if mouse and pointer:
                spot = pointer()
                if spot and seen and spot != seen:  # where it was at the start is not a move
                    tell("point", spot[0] * size[0], spot[1] * size[1])
                seen = spot or seen
            scene.draw(canvas, clock)
            text, previous = encode(canvas, previous, truecolor, grade)
            sys.stdout.write("\x1b[?2026h" + text + "\x1b[?2026l")
            sys.stdout.flush()
            due = began + 1 / (fps * factor)
            if keys is None:
                time.sleep(max(0, due - time.monotonic()))
                continue
            quit_ = False
            while not quit_ and select.select([keys], [], [], max(0, due - time.monotonic()))[0]:
                data = os.read(keys, 4096)
                if not data:  # the terminal is gone, or Ctrl+C woke select
                    time.sleep(max(0, due - time.monotonic()))
                    break
                events, typed, rest = read_input(rest + data)
                for event in events:
                    tell(*event)
                quit_ = typed in (b"q", b"Q", b"\x1b")
            if quit_:
                break
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?1006l\x1b[?1003l" * mouse + "\x1b]111\x1b\\" * foot + "\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        if saved:
            termios.tcsetattr(keys, termios.TCSADRAIN, saved)
