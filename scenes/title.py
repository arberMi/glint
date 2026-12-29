"""GLINT in big steel letters. The letter under the mouse fills with color."""
import math

from engine import GLYPH_FOR_MASK, NOISE, Mask, mix, smooth, two_tone

ABOUT = "GLINT in steel; each letter lights up under your mouse"
RECORD = (11, 1)

# Outlines, 100 high: (width, points)
LETTERS = [
    (78, [(18, 0), (62, 0), (78, 16), (78, 32), (52, 32), (52, 26), (26, 26), (26, 74), (52, 74), (52, 71), (40, 71),
          (40, 51), (78, 51), (78, 84), (62, 100), (18, 100), (0, 82), (0, 18)]),
    (62, [(0, 0), (26, 0), (26, 74), (62, 74), (62, 100), (0, 100)]),
    (28, [(0, 0), (28, 0), (28, 100), (0, 100)]),
    (82, [(0, 0), (26, 0), (56, 52), (56, 0), (82, 0), (82, 100), (56, 100), (26, 48), (26, 100), (0, 100)]),
    (76, [(0, 0), (76, 0), (76, 26), (51, 26), (51, 100), (25, 100), (25, 26), (0, 26)]),
]
GAP, DEPTH, BEVEL = 13, 13, 6
WIDE = sum(w for w, _ in LETTERS) + GAP * (len(LETTERS) - 1) + DEPTH

# Colors from dark to light.
STEEL = [(9, 12, 22), (58, 70, 98), (150, 166, 194), (252, 253, 255)]
LIT = [
    [(44, 2, 26), (200, 16, 92), (255, 92, 138), (255, 232, 226)],
    [(48, 10, 4), (214, 62, 14), (255, 158, 38), (255, 246, 190)],
    [(2, 34, 22), (4, 142, 82), (70, 226, 124), (232, 255, 206)],
    [(2, 22, 52), (0, 108, 204), (44, 200, 250), (222, 253, 255)],
    [(24, 6, 58), (108, 44, 220), (182, 122, 255), (248, 232, 255)],
]
NIGHT, DEEP = (17, 20, 34), (6, 7, 14)
SHADES = 64
TAGLINE = "animated ascii art for your terminal"
SWEEP = 5.5  # seconds between flashes of light


def ramp(stops):
    out = []
    for i in range(SHADES):
        k = i / (SHADES - 1) * (len(stops) - 1)
        n = min(len(stops) - 2, int(k))
        out.append(mix(stops[n], stops[n + 1], k - n))
    return out


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.unit = min(w * 2 * .93 / WIDE, h * 4 * .70 / (100 + DEPTH))
        self.left = (w * 2 - WIDE * self.unit) / 2
        self.top = (h * 4 - (100 + DEPTH) * self.unit) * .46
        self.steel, self.lit = ramp(STEEL), [ramp(c) for c in LIT]
        self.boxes = []
        x = self.left
        for wide, _ in LETTERS:
            self.boxes.append((x / 2, (x + (wide + DEPTH) * self.unit) / 2))
            x += (wide + GAP) * self.unit
        self.make_letters()
        self.make_planes()
        self.heat = [0.0] * len(LETTERS)
        self.spot = [(0, 0)] * len(LETTERS)  # where the color flows from, and back to
        self.mouse, self.met, self.t = None, False, None

    # the letters -------------------------------------------------------
    def make_letters(self):
        """Work out for every dot which letter it is part of and how light it is, 0 to 1."""
        w, h, u = self.w * 2, self.h * 4, self.unit
        mask = Mask(self.w, self.h)
        x = self.left
        for n, (wide, points) in enumerate(LETTERS):
            mask.polygon([(x + px * u, self.top + py * u) for px, py in points], n + 1)
            x += (wide + GAP) * u
        face = mask.data
        # how far each dot is from the edge of its letter
        far = [0.0 if not v else 99.0 for v in face]
        for order, near in ((range(w * h), ((-1, 0, 1), (0, -1, 1), (-1, -1, 1.41), (1, -1, 1.41))),
                            (range(w * h - 1, -1, -1), ((1, 0, 1), (0, 1, 1), (1, 1, 1.41), (-1, 1, 1.41)))):
            for i in order:
                if face[i]:
                    y, x = divmod(i, w)
                    for dx, dy, cost in near:
                        inside = 0 <= x + dx < w and 0 <= y + dy < h
                        d = (far[i + dy * w + dx] if inside else 0) + cost
                        if d < far[i]:
                            far[i] = d
        self.owner, self.light = [0] * (w * h), [0.0] * (w * h)
        bevel, depth = max(1.5, BEVEL * u), max(1, round(DEPTH * u))
        for i in range(w * h):
            y, x = divmod(i, w)
            if face[i]:
                self.owner[i] = face[i]
                d = far[i]
                down = (y - self.top) / (100 * u)
                if d <= bevel + .5:  # slanted edge, lit from the upper left
                    gx = (far[i + 1] if x + 1 < w else 0) - (far[i - 1] if x else 0)
                    gy = (far[i + w] if y + 1 < h else 0) - (far[i - w] if y else 0)
                    long = math.hypot(gx, gy) or 1
                    level = .56 + .42 * (gx * .55 + gy * .83) / long
                else:
                    # polished steel: sky above, a dark horizon, ground below
                    level = .80 - .34 * smooth(down / .5) if down < .5 else .36 + .40 * smooth((down - .5) / .5)
                    level += .05 * (NOISE[(y * 57) % 4096] - .5)  # brushed
                    if abs(d - bevel * 1.9) < max(.55, u * .8):  # an engraved line
                        level -= .20
                self.light[i] = level
                continue
            for s in range(1, depth + 1):  # the sides, running back to the lower right
                if x >= s and y >= s and face[i - s * w - s]:
                    j = i - s * w - s
                    self.owner[i] = face[j]
                    below = y - s + 1 < h and not face[j + w]
                    self.light[i] = (.12 if below else .26) * (1.15 - .6 * s / depth) + (.10 if s == 1 else 0)
                    break

    def make_planes(self):
        """Everything as it looks at rest, and the cells that are made of letter."""
        w, wide = self.w, self.w * 2
        self.plain, self.parts = [], [[] for _ in LETTERS]
        self.night = []
        for y in range(self.h):
            for x in range(w):
                i = y * w + x
                off = math.hypot((x / w - .5) * 1.5, y / self.h - .5)
                back = mix(NIGHT, DEEP, smooth(off * 1.5))
                n = NOISE[(x * 71 + y * 389) % 4096]
                self.night.append(back)
                ch, fg = " ", back
                if x % 4 == 0 and y % 2 == 0:  # a faint grid
                    ch, fg = ".", mix(back, (96, 112, 160), .22)
                if n > .985:
                    ch, fg = "+*'"[int(n * 7919) % 3], mix(back, (150, 170, 220), .5)
                dots = [(y * 4 + b) * wide + x * 2 + a for b in range(4) for a in (0, 1)]
                owners = [self.owner[d] for d in dots]
                mine = [d for d, o in zip(dots, owners) if o]
                if not mine:
                    self.plain.append((ch, fg, back))
                    continue
                letter = max(set(owners) - {0}, key=owners.count) - 1
                level = sum(self.light[d] for d in mine) / len(mine)
                if len(mine) < 8:
                    bits = 0
                    for o in owners:
                        bits = bits * 2 + (o > 0)
                    a, b = level, None
                    if len(mine) > 4:
                        a, b, bits = b, a, 255 - bits
                    ch = GLYPH_FOR_MASK[bits]
                else:
                    cell = two_tone([(self.light[d] * 255,) * 3 for d in dots])
                    if cell:
                        ch, a, b = cell[0], cell[1][0] / 255, cell[2][0] / 255
                    elif level > .30:  # the name again, in small, struck into the metal
                        ch, a, b = "glint"[(x + y * 2) % 5], level + (.13 if level < .62 else -.13), level
                    else:
                        ch, a, b = ":;/%"[int(n * 4)], level + .08, level
                part = i, x, y, ch, a, b
                self.parts[letter].append(part)
                self.plain.append((ch, self.tone(self.steel, a, i), self.tone(self.steel, b, i)))
        if self.h * 4 - self.top - (100 + DEPTH) * self.unit > 14:
            text = " ".join(TAGLINE) if w > len(TAGLINE) * 2 + 4 else TAGLINE
            y = min(self.h - 2, int((self.top + (100 + DEPTH) * self.unit) / 4) + 2)
            x = (w - len(text)) // 2
            if x >= 0:
                for n, ch in enumerate(text):
                    i = y * w + x + n
                    self.plain[i] = ch, (138, 152, 186), self.night[i]
        self.planes = [list(p) for p in zip(*self.plain)]
        # corners that sparkle as the light passes
        self.corners = [(self.boxes[n][0] + px * self.unit / 2, (self.top + py * self.unit) / 4)
                        for n, px, py in ((0, 12, 6), (1, 23, 4), (2, 25, 4), (3, 79, 4), (4, 72, 4), (1, 59, 77), (3, 23, 4))]

    def tone(self, colors, level, i):
        """The color for a lightness; None is the night behind the letters."""
        return self.night[i] if level is None else colors[max(0, min(SHADES - 1, int(level * SHADES)))]

    # the mouse ---------------------------------------------------------
    def point(self, x, y):
        self.mouse, self.met = (x, y), True

    def under(self, x, y):
        """Which letter is at a cell, or None."""
        if self.top / 4 - 1 <= y <= (self.top + (100 + DEPTH) * self.unit) / 4:
            for n, (a, b) in enumerate(self.boxes):
                if a <= x < b:
                    return n
        return None

    def wander(self, t):
        """A mouse of its own while nobody has moved the real one."""
        stops = [(-.08, 1.1)] + [((a + b) / 2 / self.w, .5 + .13 * (-1) ** n) for n, (a, b) in enumerate(self.boxes)] + [(1.08, 1.1)]
        k = t % RECORD[0] / RECORD[0] * (len(stops) - 1)
        n = int(k)
        s = smooth((k - n - .25) / .75)
        (x0, y0), (x1, y1) = stops[n], stops[n + 1]
        return (x0 + (x1 - x0) * s) * self.w, (y0 + (y1 - y0) * s) * self.h

    # drawing -----------------------------------------------------------
    def draw(self, cv, t):
        dt = 0 if self.t is None else max(0, min(.25, t - self.t))
        self.t = t
        mouse = self.mouse if self.met else self.wander(t)
        over = self.under(*mouse)
        cv.ch[:], cv.fg[:], cv.bg[:] = self.planes

        flash = (t % SWEEP) / 1.5 * (self.w + self.h * 2 + 24) - 12  # where the band of light is
        for n, parts in enumerate(self.parts):
            if n == over:
                self.spot[n] = mouse
                self.heat[n] = min(1, self.heat[n] + dt * 3.2)
            else:
                self.heat[n] = max(0, self.heat[n] - dt * 2.2)
            heat, (sx, sy), lit = self.heat[n], self.spot[n], self.lit[n]
            a, b = self.boxes[n]
            shining = a - self.h - 9 < flash - self.h < b + self.h + 9
            if not heat and not shining:
                continue
            if heat:
                self.glow(cv, n, heat)
            reach = max(1, math.hypot(max(sx - a, b - sx), self.h * 1.4))
            for i, x, y, ch, fg, bg in parts:
                k = 0
                if heat:
                    far = math.hypot(x - sx, (y - sy) * 2) / reach
                    k = max(0, min(1, (heat * 1.35 - far) / .35))
                extra = 0
                if shining:
                    extra = max(0, 1 - abs(x + y * 1.1 - flash) / 7) * .5
                if not k and not extra:
                    continue
                if k:  # lit metal shimmers
                    extra += .07 * k * math.sin(x * .33 + y * .5 - t * 5)
                    if k < 1:
                        extra += .3 * k * (1 - k) * 2  # bright along the front
                for plane, level in ((cv.fg, fg), (cv.bg, bg)):
                    if level is not None:
                        # the sides hardly catch the light
                        s = max(0, min(SHADES - 1, int((level + extra * min(1, level * 2)) * SHADES)))
                        plane[i] = mix(self.steel[s], lit[s], k) if k < 1 else lit[s]
        self.sparkle(cv, flash, t)
        if not self.met:
            self.pointer(cv, *mouse)

    def glow(self, cv, n, heat):
        """Colored light on the night around a letter."""
        a, b = self.boxes[n]
        top, low = self.top / 4, (self.top + (100 + DEPTH) * self.unit) / 4
        reach, color = max(5, self.h * .55), LIT[n][1]
        for y in range(self.h):
            dy = max(top - y, 0, y - low) * 2
            for x in range(max(0, int(a - reach)), min(self.w, int(b + reach) + 1)):
                far = math.hypot(max(a - x, 0, x - b), dy) / reach
                if far < 1:
                    i = y * self.w + x
                    k = .34 * heat * (1 - far) ** 2
                    if self.plain[i][2] == self.night[i]:
                        cv.bg[i], cv.fg[i] = mix(cv.bg[i], color, k), mix(cv.fg[i], LIT[n][2], k * 1.6)

    def sparkle(self, cv, flash, t):
        for cx, cy in self.corners:
            k = 1 - abs(cx + cy * 1.1 + 4 - flash) / 11
            if k <= 0:
                continue
            x, y, long = int(cx), int(cy), 1 + k * self.unit * 7
            for dx, dy, ch in ((1, 0, "-"), (-1, 0, "-"), (0, 1, "|"), (0, -1, "|")):
                for s in range(1, int(long * (1 if dx else .5)) + 1):
                    self.shine(cv, x + dx * s, y + dy * s, ch, k * (1 - s / (long + 1)))
            self.shine(cv, x, y, "*", 1)

    def shine(self, cv, x, y, ch, k):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            cv.put(x, y, ch, (255, 255, 255), mix(cv.bg[i], (255, 255, 255), .6 * k))

    def pointer(self, cv, x, y):
        """An arrow, so it is clear what lights the letters up."""
        x, y = int(x), int(y)
        for row, line in enumerate(("#", "##", "###", "# \\")):
            for n, ch in enumerate(line):
                if ch != " ":
                    cv.put(x + n, y + row, " " if ch == "#" else ch, (255, 255, 255), (250, 250, 252) if ch == "#" else None)
