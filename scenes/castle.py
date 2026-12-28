"""An overgrown ruin that is slowly rebuilt into a castle."""
import math
from bisect import bisect_right

from engine import GLYPH_FOR_MASK, NOISE, Mask, cloud, mix, scale, smooth

ABOUT = "a ruin rebuilt, brick by brick, into a castle"

HOLD = 5  # seconds to look at the ruin first
BUILD = 80  # seconds of building
RECORD = (16, 6)  # a good recording: seconds, speed
FOREVER = 9.0  # later than any build time

# Everything is placed in picture units: x 80..975 is the castle, y grows down.
# Build times run from 0 (ruin) to 1 (finished).
GROUND = [(0, 850), (100, 832), (250, 815), (400, 790), (560, 778), (700, 758), (830, 742), (960, 715), (1080, 690)]
FAR_TREES = [(-500, 300), (-300, 210), (-120, 290), (0, 230), (90, 200), (170, 180), (270, 205), (340, 285), (430, 290),
             (560, 345), (700, 390), (830, 335), (930, 295), (1000, 190), (1060, 110), (1160, 60), (1300, 170), (1500, 110)]
NEAR_TREES = [(-500, 420), (-250, 500), (0, 440), (100, 400), (200, 425), (300, 545), (420, 570), (700, 560),
              (830, 490), (930, 440), (1010, 460), (1090, 330), (1200, 250), (1500, 330)]

# name, left, right, top, build start, build end, kind, outline of the ruin
PARTS = [
    ("hall", 412, 690, 405, .26, .54, "wall",
     [(412, 800), (412, 412), (445, 415), (450, 480), (457, 420), (498, 424), (506, 560), (572, 560), (578, 330),
      (605, 326), (612, 346), (640, 335), (646, 500), (690, 440), (690, 800)]),
    ("east wall", 815, 925, 655, .52, .68, "wall", [(815, 800), (815, 700), (850, 690), (880, 725), (900, 800)]),
    ("east tower", 905, 968, 590, .56, .74, "tower", None),
    ("curtain", 550, 700, 600, .24, .46, "wall", [(550, 800), (552, 690), (600, 640), (640, 565), (700, 470), (700, 800)]),
    ("keep", 694, 826, 130, .44, .66, "tower",
     [(694, 800), (690, 440), (697, 220), (703, 108), (735, 112), (752, 140), (780, 148), (798, 135), (816, 140),
      (826, 182), (808, 205), (826, 250), (826, 800)]),
    ("west wall", 165, 325, 655, .08, .30, "wall",
     [(165, 860), (180, 745), (215, 712), (270, 703), (300, 690), (325, 640), (325, 860)]),
    ("west tower", 92, 172, 525, .10, .36, "tower",
     [(92, 860), (100, 700), (128, 635), (135, 575), (174, 570), (170, 700), (172, 860)]),
    ("gatehouse", 390, 560, 585, .18, .40, "wall",
     [(390, 840), (390, 598), (440, 604), (478, 572), (520, 602), (545, 650), (560, 690), (560, 840)]),
    ("gate tower", 315, 400, 375, .16, .46, "tower",
     [(312, 840), (320, 600), (332, 432), (350, 402), (378, 396), (384, 520), (400, 596), (400, 840)]),
]
HOLES = {"keep": [[(757, 205), (775, 200), (778, 250), (757, 250)], [(790, 205), (806, 200), (804, 245), (790, 245)]]}
ROOFS = [  # drawn behind this part's battlements: part, outline, start, end, color
    ("hall", [(400, 408), (705, 408), (655, 300), (455, 300)], .56, .72, "tile"),
    ("east tower", [(900, 595), (973, 595), (936, 470)], .75, .82, "slate"),
    ("keep", [(690, 135), (830, 135), (760, -18)], .68, .86, "slate"),
    ("west tower", [(88, 530), (176, 530), (132, 405)], .38, .50, "slate"),
    ("gate tower", [(311, 380), (404, 380), (357, 235)], .48, .62, "slate"),
]
WINDOWS = [  # part, x, y, rows
    ("hall", 455, 480, 2), ("hall", 520, 480, 2), ("hall", 585, 480, 2), ("hall", 650, 480, 2),
    ("keep", 775, 425, 2), ("keep", 740, 235, 1), ("keep", 785, 235, 1), ("keep", 760, 590, 1),
    ("gate tower", 360, 450, 1), ("gate tower", 360, 580, 1), ("west tower", 132, 600, 1), ("west tower", 132, 715, 1),
    ("east tower", 937, 650, 1), ("curtain", 590, 655, 1),
]
ARCHES = [  # center, top, half width, trim
    (487, 640, 40, 12), (243, 728, 42, 10), (640, 668, 20, 0),
]
IVY = [(500, 450, 55), (610, 420, 62), (560, 510, 82), (640, 590, 72), (535, 625, 48), (590, 660, 45), (400, 490, 26),
       (765, 245, 20), (812, 318, 36), (775, 475, 18), (688, 298, 12)]
STONES = [(400, 868, 85, 16), (560, 898, 62, 15), (700, 888, 50, 13), (960, 905, 62, 24), (565, 796, 65, 9),
          (480, 806, 45, 9), (475, 948, 55, 18), (250, 905, 24, 8), (850, 770, 34, 9), (890, 745, 26, 14),
          (700, 958, 80, 14), (130, 890, 20, 7)]

LIGHT, MID, DARK = (206, 197, 180), (146, 135, 118), (98, 91, 82)
NEW_LIGHT, NEW_MID, NEW_DARK = (232, 221, 196), (182, 170, 148), (128, 119, 108)
MOSS, GLOOM = (88, 100, 58), (34, 31, 30)
SLATE, TILE = (74, 96, 134), (164, 86, 60)
WOOD, ROPE, CLOTH = (138, 96, 56), (120, 104, 82), (206, 48, 44)
TUNICS = [(196, 66, 52), (62, 104, 164), (208, 158, 62), (92, 130, 70)]
GLOW = (255, 206, 112)


def along(points, x):
    """Height of a polyline at x."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def noise(*key):
    a = key[0] * 73 + 7
    for k in key[1:]:
        a = a * 31 + k * 149
    return NOISE[a % 4096]


class Part:
    """A block of masonry on the cell grid, and how far the builders have got."""

    def __init__(self, x0, x1, top, bottom, low, t0, t1):
        self.x0, self.x1, self.top, self.bottom = x0, x1, top, bottom
        self.low = low  # lowest row with missing stone
        self.t0, self.t1 = t0, t1

    def when(self, x, y):
        """Build time of a missing cell: row by row, back and forth."""
        across = (x - self.x0 + .5) / (self.x1 - self.x0 + 1)
        if y % 2:
            across = 1 - across
        k = (self.low - y + min(.98, max(0, across))) / (self.low - self.top + 2)
        return self.t0 + (self.t1 - self.t0) * min(1, max(0, k))

    def front(self, p):
        """Row being worked on, and how far across it the mason is (0..1)."""
        k = (p - self.t0) / (self.t1 - self.t0) * (self.low - self.top + 2)
        row = self.low - int(k)
        return row, 1 - k % 1 if row % 2 else k % 1


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = min(h * 4 / 1045, w * 2 / 1030)
        self.sx = self.s * 1.15
        self.stack = [[] for _ in range(w * h)]  # layers per cell, back to front
        self.flashes = []
        self.parts = {}
        self.windows = []

        self.add_trees(FAR_TREES, (112, 150, 146), (62, 98, 94), 1)
        self.add_trees(NEAR_TREES, (98, 112, 62), (36, 44, 32), 2)
        for part in PARTS:
            self.add_part(*part)
        self.add_openings()
        self.add_ivy()
        self.add_meadow()

        self.events = sorted((time, i) for i, layers in enumerate(self.stack)
                             for layer in layers for time in layer[:2] if 0 < time < FOREVER)
        self.event_times = [e[0] for e in self.events]
        self.flashes.sort()
        self.flash_times = [f[0] for f in self.flashes]
        self.base = [None] * (w * h)
        self.done = None
        self.light = None
        period = math.ceil(w * 1.6 / 26) * 26
        self.clouds = [[smooth((cloud(x, y + 40, period) - .46) / .3) for x in range(period)] * 2 for y in range(h)]

    # placement ---------------------------------------------------------
    def sub(self, p):
        return self.w + (p[0] - 528) * self.sx, self.h * 4 - (965 - p[1]) * self.s

    def cell(self, x, y):
        a, b = self.sub((x, y))
        return round(a / 2), round(b / 4)

    def units(self, x, y):
        return (x * 2 + 1 - self.w) / self.sx + 528, 965 - (self.h * 4 - y * 4 - 2) / self.s

    def ground_row(self, x):
        return self.cell(0, along(GROUND, self.units(x, 0)[0]))[1]

    def layer(self, x, y, ch, fg, bg, start=-1.0, end=FOREVER, kind=""):
        """Add a cell on top of what is there. bg None lets it show through."""
        if 0 <= x < self.w and 0 <= y < self.h:
            self.stack[y * self.w + x].append((start, end, ch, fg, bg, kind))

    def shape(self, points, holes=()):
        """Yield (x, y, char or None) for a polygon; char only on its edges."""
        mask = Mask(self.w, self.h)
        mask.polygon([self.sub(p) for p in points], 1)
        for hole in holes:
            mask.polygon([self.sub(p) for p in hole], 0)
        ys = [self.sub(p)[1] / 4 for p in points]
        xs = [self.sub(p)[0] / 2 for p in points]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            for x in range(max(0, int(min(xs))), min(self.w, int(max(xs)) + 1)):
                bits = 0
                for v in mask.cell(x, y):
                    bits = bits * 2 + v
                if bits:
                    yield x, y, None if bits.bit_count() >= 7 else GLYPH_FOR_MASK[bits]

    # landscape ---------------------------------------------------------
    def leaf(self, x, y, lit, light, dark, seed):
        n, m = noise(x, y, seed), noise(x // 2, y, seed + 5)
        c = mix(dark, light, max(0, min(1, lit + (m - .5) * .35)))
        return "&%@8o*&#"[int(n * 8)], scale(c, 1.12 + .16 * n), scale(c, .84)

    def add_trees(self, line, light, dark, seed):
        rows = 1045 / 40
        for x in range(self.w):
            ux = self.units(x, 0)[0]
            bump = 34 * math.sin(ux / 31 + seed) + 22 * math.sin(ux / 13 + seed * 2)
            top = along(line, ux) + bump * .6 + (noise(x, seed) - .5) * 30
            row = self.sub((0, top))[1] / 4
            for y in range(max(0, int(row)), self.h):
                uy = self.units(x, y)[1]
                depth = (uy - top) / 260
                puff = cloud(ux / 9 + seed * 200 + 200, uy / 20 + seed * 70, 2600)
                ch, fg, bg = self.leaf(x, y, 1.05 - depth * .9 + (puff - .5) * 2.4, light, dark, seed)
                if y < row + .6:
                    self.layer(x, y, ".,oa*%"[int(noise(x, y) * 6)], fg, None, kind="leaf")
                else:
                    self.layer(x, y, ch, fg, bg, kind="leaf")

    def add_ivy(self):
        for n, (cx, cy, r) in enumerate(IVY):
            points = []
            for k in range(16):
                a = k * math.pi / 8
                rr = r * (.86 + .3 * noise(n, k))
                points.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
            for x, y, edge in self.shape(points):
                ux, uy = self.units(x, y)
                lit = .62 - (uy - cy) / r * .5 - (ux - cx) / r * .15
                ch, fg, bg = self.leaf(x, y, lit, (150, 166, 78), (42, 58, 34), n + 9)
                gone = .02 + .16 * noise(x, y, n) + .05 * (n % 3)
                self.layer(x, y, edge or ch, fg, None if edge else bg, end=gone, kind="leaf")

    def add_meadow(self):
        path = [(520, 772, 30), (505, 810, 34), (455, 860, 46), (430, 910, 62), (470, 985, 90)]
        for x in range(self.w):
            row = self.ground_row(x)
            for y in range(max(0, row - 1), self.h):
                ux, uy = self.units(x, y)
                n = noise(x, y, 3)
                if y < row:  # tufts against the walls
                    if n > .45:
                        self.layer(x, y, "\"',;|/"[int(n * 40) % 6], (156, 152, 66), None, kind="grass")
                    continue
                f = cloud(ux / 11 + 300, uy / 13, 2600)
                c = mix((104, 104, 40), (184, 168, 62), smooth((f - .3) / .4))
                shade = smooth((f + (ux - 640) / 900 + (uy - 880) / 300 - .55) / .2)
                c = mix(c, (52, 78, 46), shade)
                ch = "\"',;.:`~"[int(n * 8)]
                self.layer(x, y, ch, scale(c, 1.12 + .2 * n), scale(c, .86), kind="grass")
                bloom = noise(x, y, 17)
                if bloom > .955 - .03 * (uy > 860):
                    color = (246, 196, 62) if noise(x, y, 23) > .5 else (206, 226, 232)
                    self.layer(x, y, "*", color, None, kind="grass")
                for (x0, y0, r0), (x1, y1, r1) in zip(path, path[1:]):
                    if y0 <= uy < y1:
                        k = (uy - y0) / (y1 - y0)
                        if abs(ux - x0 - (x1 - x0) * k) < r0 + (r1 - r0) * k + (n - .5) * 16:
                            c = scale((186, 164, 124), .86 + .2 * n)
                            self.layer(x, y, ".:o,"[int(n * 4)], scale(c, .82), c, .80 + .14 * (985 - uy) / 215 + .02 * n)
        for n, (cx, cy, rx, ry) in enumerate(STONES):
            points = []
            for k in range(12):
                a, r = k * math.pi / 6, .8 + .35 * noise(n, k, 5)
                points.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
            for x, y, edge in self.shape(points):
                c = scale(mix(DARK, LIGHT, .55 + .5 * noise(x // 2, y, 31)), .95)
                self.layer(x, y, edge or ".:,%"[int(noise(x, y, 8) * 4)], scale(c, 1.1 if edge else .8),
                           None if edge else c, end=.12 + .055 * n + .04 * noise(x, y))

    # masonry -----------------------------------------------------------
    def stone(self, x, y, part, fresh):
        """Return (char, color, background) of one cell of brickwork."""
        u = (x - part.x0 + .5) / (part.x1 - part.x0 + 1)
        light, mid, dark = (NEW_LIGHT, NEW_MID, NEW_DARK) if fresh else (LIGHT, MID, DARK)
        if part.kind == "tower":  # sun from the left, wrapping round
            c = mix(light, mid, smooth((u - .18) / .3)) if u < .5 else mix(mid, dark, smooth((u - .5) / .5))
        else:
            c = mix(mix(light, mid, .55), mix(mid, dark, .35), u)
            if part.name == "hall":  # further back, in the shade of the front walls
                c = scale(mix(c, (112, 118, 132), .30), .80)
        joint = (x + y % 2 * 2) % 4 == 0
        brick = noise((x + y % 2 * 2) // 4, y, 41)
        if fresh:
            c = scale(c, .93 + .14 * brick)
            return "|" if joint else "_", scale(c, .70), c
        c = scale(c, .78 + .34 * brick)
        stain = cloud(x * 1.6 + 90, y * 2 + 30, 2600)
        c = mix(c, MOSS, .75 * smooth((stain - .54) / .14))
        n = noise(x, y, 43)
        ch = ("|" if joint else "_") if n < .5 else ".:,%"[int(n * 40) % 4]
        return ch, scale(c, .68), c

    def add_part(self, name, left, right, top, t0, t1, kind, ruin):
        x0, y0 = self.cell(left, top)
        x1 = max(x0 + 1, self.cell(right, top)[0] - 1)
        bottom = max(self.ground_row(x0), self.ground_row(x1)) + 1
        old = {}
        if ruin:
            old = {(x, y): edge for x, y, edge in self.shape(ruin, HOLES.get(name, ()))}
        missing = [y for y in range(y0, bottom + 1) for x in range(x0, x1 + 1) if old.get((x, y), "x")]
        part = Part(x0, x1, y0, bottom, max(missing, default=y0), t0, t1)
        part.kind, part.name = kind, name
        part.ground = min(self.ground_row(x0), self.ground_row(x1))
        self.parts[name] = part

        for owner, outline, r0, r1, color in ROOFS:
            if owner == name:
                self.add_roof(outline, r0, r1, SLATE if color == "slate" else TILE)
        # what still stands
        for (x, y), edge in old.items():
            ch, fg, bg = self.stone(x, y, part, False)
            inside = x0 <= x <= x1 and y >= y0
            self.layer(x, y, edge or ch, bg if edge else fg, None if edge else bg,
                       end=FOREVER if inside else part.when(x, max(y, y0)))
        # what the builders add, and the old stone they clean up
        for y in range(y0 - 1, bottom + 1):
            wide = kind == "tower" and y < y0 + 2
            for x in range(x0 - wide, x1 + 1 + wide):
                if y < y0 and (x - x0 + wide) % 4 > 1:
                    continue  # gap between merlons
                ch, fg, bg = self.stone(x, y, part, True)
                if wide and y == y0 + 1:
                    ch, bg = "v", scale(bg, .82)
                when = part.when(x, y)
                if old.get((x, y), "x") is None:
                    when = t0 + (t1 - t0) * (.1 + .8 * noise(x // 3, y, 47))
                else:
                    self.flashes.append((when, y * self.w + x) if 0 <= x < self.w and 0 <= y < self.h else (when, -1))
                self.layer(x, y, ch, fg, bg, when)
        for owner, wx, wy, rows in WINDOWS:
            if owner != name:
                continue
            x, y = self.cell(wx, wy)
            for r in range(rows):
                standing = old.get((x, y + r), "x") is None
                self.layer(x, y + r, "#", (52, 46, 44), GLOOM, -1 if standing else part.when(x, y + r))
                self.windows.append((x, y + r))

    def add_roof(self, outline, t0, t1, color):
        cells = list(self.shape(outline))
        if not cells:
            return
        top, low = min(c[1] for c in cells), max(c[1] for c in cells)
        left, right = min(c[0] for c in cells), max(c[0] for c in cells)
        for x, y, edge in cells:
            u = (x - left) / max(1, right - left)
            c = scale(color, 1.28 - .62 * u + .16 * (noise(x, y, 53) - .5))
            when = t0 + (t1 - t0) * (low - y + u * .9) / (low - top + 1)
            self.layer(x, y, edge or "vu"[(x + y) % 2], c if edge else scale(c, .72), None if edge else c, when)
            if 0 <= x < self.w and 0 <= y < self.h:
                self.flashes.append((when, y * self.w + x))

    def add_openings(self):
        for cx, top, half, trim in ARCHES:
            for grow, inner in ((trim, False), (0, True)):
                if not (inner or trim):
                    continue
                r = half + grow
                points = [(cx - r, 850), (cx - r, top + half)]
                points += [(cx - r * math.cos(k * math.pi / 8), top + half - r * math.sin(k * math.pi / 8)) for k in range(1, 8)]
                points += [(cx + r, top + half), (cx + r, 850)]
                for x, y, edge in self.shape(points):
                    if inner:
                        c = scale(GLOOM, .8 + .5 * noise(x, y, 61))
                        self.layer(x, y, edge or " ", c, None if edge else c)
                        if cx == 487 and not edge:  # a portcullis for the gate
                            self.layer(x, y, "#", (150, 112, 70), (58, 42, 32), .74 + .05 * noise(x, y))
                    else:
                        self.layer(x, y, edge or "=", scale(MID, .8), None if edge else scale(MID, 1.05), end=.3)
                        self.layer(x, y, edge or "=", scale(NEW_LIGHT, .7), None if edge else scale(NEW_LIGHT, .95), .3)
        # red banners either side of the gate
        for bx in (425, 548):
            x, y = self.cell(bx, 640)
            for r in range(max(2, round(self.h / 13))):
                self.layer(x, y + r, "|", scale(CLOTH, 1.2), scale(CLOTH, .85), .88 + r * .01)

    # time --------------------------------------------------------------
    def compose(self, i, p):
        """Flatten the layers of one cell: (char, color, background, kind)."""
        ch = fg = None
        kind = ""
        for start, end, c, f, b, k in reversed(self.stack[i]):
            if start <= p < end:
                if ch is None:
                    ch, fg, kind = c, f, k
                if b:
                    return ch, fg, b, kind
        return ch, fg, None, kind  # sky behind

    def set_light(self, day):
        """Morning mist, then a clear day, then golden evening."""
        clear, dusk = smooth(day / .35), smooth((day - .72) / .38)
        top = mix(mix((168, 182, 196), (104, 154, 204), clear), (70, 74, 128), dusk)
        low = mix(mix((196, 204, 208), (190, 212, 220), clear), (250, 172, 108), dusk)
        horizon = self.h * .55
        self.sky = [mix(top, low, smooth(y / horizon)) for y in range(self.h)]
        self.cloud_color = mix(mix((208, 214, 218), (244, 246, 246), clear), (255, 196, 168), dusk)
        tint = mix((.94, .97, 1.0), (1.06, 1.04, .98), clear)
        self.tint = mix(tint, (1.0, .83, .76), dusk)
        self.dusk = dusk

    def paint(self, i):
        ch, fg, bg, kind = self.base[i]
        sky = self.sky[i // self.w]
        r, g, b = self.tint
        self.bg[i] = (bg[0] * r, bg[1] * g, bg[2] * b) if bg else sky
        self.fg[i] = (fg[0] * r, fg[1] * g, fg[2] * b) if fg else sky
        self.ch[i] = ch or " "

    def update(self, p, day):
        n = bisect_right(self.event_times, p)
        light = round(day * 90)
        cells = ()
        if self.done is None or n < self.done:
            cells = range(self.w * self.h)
            self.ch, self.fg, self.bg = ([None] * (self.w * self.h) for _ in range(3))
        elif n > self.done:
            cells = {i for _, i in self.events[self.done:n]}
        for i in cells:
            self.base[i] = self.compose(i, p)
        if light != self.light:
            self.light = light
            self.set_light(light / 90)
            cells = range(self.w * self.h)
        for i in cells:
            self.paint(i)
        if cells:
            self.open_sky = [i for i, b in enumerate(self.base) if b[0] is None]
            self.leaves = [i for i, b in enumerate(self.base) if b[3]]
        self.done = n

    # life --------------------------------------------------------------
    def worker(self, cv, x, y, t, n, load=False):
        """A little figure whose feet are on row y."""
        color = scale(TUNICS[n % 4], .5 + .5 * self.tint[1])
        up = int(t * 3 + n * 1.3) % 2
        if load:
            cv.put(x, y - 2, "#", (60, 54, 48), (188, 178, 160))
        cv.put(x, y - 1, "o", (255, 222, 186), (92, 62, 44))
        if not load:
            cv.put(x + 1, y - (1 if up else 0), "/" if up else "-", (222, 222, 226))
        cv.put(x, y, "AH"[load and up], scale(color, 1.5), scale(color, .8))

    def draw_site(self, cv, p, t):
        """Scaffolding, a crane and masons on every part being worked on."""
        wood = tuple(c * k for c, k in zip(WOOD, self.tint))
        for n, part in enumerate(self.parts.values()):
            if not part.t0 - .015 < p < part.t1 + .015:
                continue
            row, across = part.front(min(part.t1, max(part.t0, p)))
            row = max(part.top - 1, row)
            wide = part.kind == "tower"
            left, right = part.x0 - 1 - wide, part.x1 + 1 + wide
            for y in range(row - 1, part.ground):
                deck = (y - row) % 5 == 2
                for x, inward in ((left, 1), (right, -1)):
                    cv.put(x, y, "+" if deck else "|", wood)
                    if deck:
                        cv.put(x + inward, y, "=", wood)
                        cv.put(x - inward, y, "=", wood)
            # crane: a mast, an arm and a block going up on a rope
            arm = row - 4
            for y in range(arm, row - 1):
                cv.put(right, y, "|", wood)
            for x in range(right - 2, right + 4):
                cv.put(x, arm, "=", wood)
            lift = (t * .22 + n * .37) % 1
            y_block = round(part.ground - 1 - (part.ground - 1 - arm - 2) * min(1, lift * 1.25))
            for y in range(arm + 1, y_block):
                cv.put(right + 3, y, ":", ROPE)
            cv.put(right + 2, y_block, "[", (70, 62, 54), (196, 186, 166))
            cv.put(right + 3, y_block, "]", (70, 62, 54), (196, 186, 166))
            x = part.x0 + int(across * (part.x1 - part.x0))
            self.worker(cv, x, row - 1, t, n)
            if part.x1 - part.x0 > 9:
                self.worker(cv, part.x0 + int((1 - across) * (part.x1 - part.x0)), row - 1, t + .5, n + 1)

    def draw_carriers(self, cv, p, t):
        if not .03 < p < .93:
            return
        a, b = self.cell(230, 0)[0], self.cell(820, 0)[0]
        span = max(1, b - a)
        for n in range(4):
            k = (t * (.035 + .006 * n) + n * .27) % 1
            loaded = k < .5
            x = a + int(span * (2 * k if loaded else 2 - 2 * k))
            self.worker(cv, x, self.ground_row(x) + 1 + n % 3, t, n, loaded)

    def draw_flags(self, cv, p, t):
        for owner, outline, _, end, _ in ROOFS:
            raised = (p - max(end, .84)) / .05
            if owner == "hall" or raised <= 0:
                continue
            x, y = self.cell(*outline[2])
            size = max(3, round(self.h / 9))
            for r in range(3):
                cv.put(x, y - r, "|", (92, 74, 60))
            for i in range(1, 1 + int(size * min(1, raised))):
                wave = math.sin(t * 5 - i * .8 + x)
                dip = i > size / 2 and math.sin(t * 2.5 + x) > .3  # the tail droops now and then
                for r in range(2 if i < size - 1 else 1):
                    cv.put(x + i, y - 2 + r + dip, "~", scale(CLOTH, 1.25), scale(CLOTH, .86 + .2 * wave))

    def draw(self, cv, t):
        p = max(0.0, min(1.0, (t - HOLD) / BUILD))
        self.update(p, max(0.0, min(1.12, (t - HOLD) / BUILD)))
        w = self.w
        cv.ch[:], cv.fg[:], cv.bg[:] = self.ch, self.fg, self.bg

        off = int(t * .7) % (len(self.clouds[0]) // 2)
        for i in self.open_sky:
            y = i // w
            c = self.clouds[y][off + i % w] if y < self.h else 0
            if c > .1:
                cv.bg[i] = mix(self.sky[y], self.cloud_color, c * .7)
                cv.fg[i] = mix(self.sky[y], self.cloud_color, min(1, c * .7 + .25))
                cv.ch[i] = ".:~=oO"[min(5, int(c * 6))]
        for i in self.leaves:  # gusts running through the leaves and grass
            if math.sin(i % w * .16 - t * 1.6 + i // w * .23) > .90 and noise(i, int(t * 3)) > .4:
                cv.fg[i] = scale(cv.fg[i], 1.22)

        birds = [(n, (t * (2.4 + n * .5) + n * 31) % (w + 30) - 10) for n in range(3)]
        for n, bx in birds:
            by = int(self.h * (.10 + .05 * n) + math.sin(t * .8 + n * 2) * 1.4)
            wings = ("\\v/", "-v-", "/^\\", "-v-")[int(t * 5 + n * 1.7) % 4]
            for i, ch in enumerate(wings):
                x = int(bx) + i
                if 0 <= x < w and 0 <= by < self.h and self.base[by * w + x][0] is None:
                    cv.put(x, by, ch, (58, 62, 74))

        # dust where a stone has just been set
        now = bisect_right(self.flash_times, p)
        for when, i in self.flashes[bisect_right(self.flash_times, p - .5 / BUILD):now]:
            if i >= 0:
                cv.ch[i], cv.fg[i], cv.bg[i] = "*", (255, 250, 232), mix(cv.bg[i], (255, 244, 214), .45)
        if p < 1:
            self.draw_site(cv, p, t)
            self.draw_carriers(cv, p, t)

        if p > .72:  # smoke from the hall
            x, y = self.cell(610, 296)
            for k in range(9):
                age = (t * .28 + k / 9) % 1
                fade = mix((226, 220, 214), self.sky[max(0, min(self.h - 1, y))], age)
                cv.put(int(x + age * 5 + math.sin(t + age * 7) * age * 2), int(y - age * self.h * .24), "oO@o."[int(age * 5)], fade)
        self.draw_flags(cv, p, t)
        glow = smooth((p - .84) / .14)
        if glow:
            for n, (x, y) in enumerate(self.windows):
                k = glow * (.86 + .14 * math.sin(t * 3 + n * 2.1))
                cv.put(x, y, "#", scale((150, 84, 34), k), mix(GLOOM, GLOW, k))
