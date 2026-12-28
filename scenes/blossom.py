"""An ink-painted plum tree: the branches grow, then the blossoms open."""
import math
import random

from engine import GLYPH_FOR_MASK, NOISE, average, luma, mix, scale, smooth

ABOUT = "an ink plum tree that grows, then blooms"
RECORD = (30, 1)

# Drawn in the units of the reference picture: 564 wide, 880 high.
WIDE, HIGH = 564, 880

# Brush strokes, each from where it leaves the tree to its tip: (x, y, thickness).
# A stroke starts growing when the ink reaches the place it leaves from.
BRANCHES = [
    # trunk
    [(80, 890, 44), (120, 845, 38), (150, 800, 36), (185, 768, 34), (235, 735, 30), (272, 690, 28), (290, 645, 27),
     (325, 605, 21), (375, 545, 16), (410, 520, 14), (440, 492, 14), (453, 465, 14), (455, 435, 14), (425, 415, 12),
     (408, 385, 12), (405, 350, 15), (415, 322, 17)],
    [(100, 855, 20), (60, 832, 18), (25, 845, 18), (-8, 872, 16)],
    # the long bough to the left
    [(415, 322, 14), (390, 298, 12), (345, 292, 10), (320, 268, 9), (285, 243, 8), (240, 218, 8), (190, 232, 6),
     (140, 241, 5), (108, 243, 2)],
    [(118, 252, 4), (95, 274, 7), (68, 300, 6), (42, 318, 3)],
    [(285, 243, 5), (276, 190, 4), (268, 140, 4), (258, 70, 5), (240, 35, 4), (222, -4, 3)],
    [(300, 252, 5), (305, 215, 4), (318, 165, 3), (328, 120, 2)],
    [(240, 218, 4), (228, 185, 3), (208, 158, 2)],
    [(190, 232, 4), (165, 210, 3), (146, 184, 2)],
    # up to the right
    [(415, 322, 14), (440, 310, 13), (450, 280, 11), (437, 250, 8), (433, 215, 7), (442, 175, 6), (452, 118, 3)],
    [(410, 312, 7), (405, 270, 6), (385, 240, 5), (374, 215, 5), (384, 180, 5), (386, 148, 4), (355, 95, 5),
     (342, 70, 5), (337, 38, 2)],
    [(385, 240, 4), (357, 230, 3), (338, 220, 2)],
    [(374, 215, 4), (395, 198, 3), (410, 180, 2)],
    [(437, 200, 3), (424, 186, 2)],
    # the middle spray
    [(372, 542, 9), (350, 510, 10), (343, 485, 8), (320, 450, 7), (295, 410, 6), (256, 383, 3)],
    [(346, 490, 6), (355, 450, 5), (372, 405, 4), (378, 382, 3)],
    [(336, 472, 4), (330, 435, 2)],
    [(316, 443, 4), (295, 441, 2)],
    [(355, 450, 3), (380, 438, 2)],
    [(350, 480, 3), (375, 468, 2)],
    [(405, 528, 4), (445, 540, 4), (475, 525, 3), (514, 497, 2)],
    # low on the left
    [(190, 760, 12), (185, 700, 9), (170, 655, 8), (155, 600, 7), (135, 550, 6), (122, 490, 5), (119, 433, 3)],
    [(170, 655, 6), (195, 610, 6), (207, 560, 5), (210, 510, 5), (217, 476, 2)],
    [(178, 640, 5), (205, 610, 4), (237, 576, 2)],
    [(124, 502, 3), (138, 493, 2)],
    [(209, 525, 3), (223, 521, 2)],
    [(300, 625, 5), (292, 588, 4), (268, 573, 2)],
    [(294, 592, 4), (310, 574, 2)],
    [(112, 845, 14), (100, 795, 9), (75, 770, 6), (66, 733, 3)],
    [(100, 795, 7), (100, 745, 5)],
    # the second stem, in paler ink further up
    [(130, 838, 20), (200, 845, 18), (260, 825, 18), (300, 795, 18), (350, 785, 18), (370, 765, 16), (372, 720, 12),
     (380, 660, 9), (400, 590, 7), (420, 530, 7), (430, 450, 6), (445, 385, 6), (465, 310, 6), (460, 230, 7),
     (466, 160, 7), (480, 80, 6), (497, -4, 8)],
    [(374, 738, 6), (425, 710, 7), (460, 690, 6), (490, 668, 5), (508, 652, 3)],
    [(462, 690, 5), (485, 718, 5), (530, 725, 4), (564, 718, 3)],
    [(484, 716, 3), (487, 742, 2)],
]
PALE = len(BRANCHES) - 4  # the stroke that fades to grey as it rises

# Open flowers and closed buds: (x, y, radius).
FLOWERS = [
    (485, 35, 19), (376, 142, 24), (374, 97, 15), (275, 125, 18), (292, 146, 22), (235, 155, 22), (222, 190, 18),
    (255, 205, 19), (260, 172, 21), (183, 190, 22), (286, 192, 22), (325, 182, 22), (262, 250, 17), (487, 260, 20),
    (312, 300, 22), (452, 358, 19), (357, 382, 23), (290, 397, 14), (470, 512, 23), (115, 556, 18), (162, 568, 17),
    (224, 596, 18), (447, 672, 23), (102, 733, 23),
]
BUDS = [
    (265, 50, 9), (327, 60, 8), (322, 117, 8), (247, 105, 9), (204, 160, 6), (123, 228, 9), (66, 282, 10),
    (56, 320, 9), (209, 247, 9), (337, 218, 9), (357, 242, 10), (400, 203, 9), (423, 185, 8), (369, 183, 9),
    (310, 218, 9), (476, 317, 9), (249, 397, 10), (310, 400, 9), (294, 442, 9), (373, 468, 10), (328, 434, 6),
    (378, 440, 6), (105, 470, 10), (137, 494, 10), (196, 487, 10), (222, 521, 9), (266, 577, 8), (310, 581, 11),
    (469, 544, 9), (510, 667, 10), (487, 742, 12), (551, 735, 9), (67, 728, 7), (56, 764, 9), (226, 3, 7),
]

PAPER, FIBRE = (240, 235, 224), (208, 198, 180)
INK, GREY = (24, 22, 26), (112, 110, 112)
ROSE, BLUSH, DEEP = (226, 40, 74), (250, 128, 146), (150, 14, 46)
GOLD = (255, 214, 70)

START, GROW = .6, 12  # seconds: a breath of empty paper, then the branches
BUDDING = START + GROW + .4  # nothing pink before the last branch is done
BLOOM = 9  # seconds from the first flower opening to the last
OPENING = 2.4  # how long one flower takes
PETALS = 14  # falling once everything is open


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        # Fit the height, and spread the branches sideways in a wide window.
        self.sy = min(h * 4 / HIGH, w * 2 / WIDE)
        self.sx = min(self.sy * 1.4, w * 2 / WIDE)
        self.left = (w * 2 - WIDE * self.sx) / 2
        self.top = h * 4 - HIGH * self.sy  # rooted at the bottom edge
        # flowers a little large, and more so in small windows, to read at this scale
        self.size = self.sy * (1.3 + .4 * smooth((.32 - self.sy) / .16))
        self.make_paper()
        self.make_ink()
        self.make_flowers()
        self.dry = {}  # finished cells of ink
        self.moment = None

    def place(self, x, y):
        return self.left + x * self.sx, self.top + y * self.sy

    # paper -------------------------------------------------------------
    def make_paper(self):
        self.paper = []
        for y in range(self.h):
            for x in range(self.w):
                n = NOISE[(x * 71 + y * 389) % 4096]
                self.paper.append((" ", FIBRE, scale(PAPER, .985 + .02 * n)))
        rng = random.Random(5)
        for _ in range(self.w * self.h // 110):  # thin wandering fibres
            x, y = rng.randrange(self.w), rng.randrange(self.h)
            for _ in range(rng.randrange(2, 7)):
                step = rng.choice((-1, 0, 0, 0, 1))
                if 0 <= x < self.w and y < self.h:
                    i = y * self.w + x
                    self.paper[i] = ("/|\\"[1 - step] if step else rng.choice("|:'"),
                                     mix(PAPER, FIBRE, rng.uniform(.4, 1)), self.paper[i][2])
                x, y = x + step, y + 1

    # branches ----------------------------------------------------------
    def make_ink(self):
        """Stamp every stroke once, noting when the ink reaches each sub-pixel."""
        dots = []  # (time, x, y, thickness, paleness), in picture units
        for number, stroke in enumerate(BRANCHES):
            x, y, _ = stroke[0]
            begin = 0
            if number:
                begin = min(dots, key=lambda d: (d[1] - x) ** 2 + (d[2] - y) ** 2)[0]
            gone, new = 0, []
            for i in range(len(stroke) - 1):
                p0, p1, p2, p3 = (stroke[max(0, min(len(stroke) - 1, i + k))] for k in (-1, 0, 1, 2))
                length = math.dist(p1[:2], p2[:2])
                steps = max(1, int(length / 2))
                for s in range(steps):
                    k = s / steps
                    # a smooth curve through the traced points
                    x, y, r = (.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k * k
                                     + (3 * b - a - 3 * c + d) * k ** 3) for a, b, c, d in zip(p0, p1, p2, p3))
                    pale = smooth((740 - y) / 160) if number == PALE else 0
                    new.append((begin + gone + length * k, x, y, max(1.5, r), pale))
                gone += length
            dots += new
        last = max(d[0] for d in dots)
        # thick wood takes longer, so the twigs do not all finish in a rush
        self.dots = [(START + GROW * (d[0] / last) ** .85, *d[1:]) for d in dots]

        w, h = self.w * 2, self.h * 4
        born, tone = [1e9] * (w * h), [0.0] * (w * h)
        for when, x, y, thick, pale in self.dots:
            px, py = self.place(x, y)
            ragged = .85 + .35 * NOISE[(int(x / 5) * 31 + int(y / 5) * 97) % 4096]
            rx = max(.62, thick / 2 * (self.sx + self.sy) / 2 * ragged)
            for sy in range(max(0, math.floor(py - rx)), min(h, math.ceil(py + rx) + 1)):
                for sx in range(max(0, math.floor(px - rx)), min(w, math.ceil(px + rx) + 1)):
                    far = math.hypot(sx + .5 - px, sy + .5 - py) / rx
                    i = sy * w + sx
                    if far <= 1 and when + far * .25 < born[i]:
                        born[i] = when + far * .25  # the stroke also swells sideways
                        tone[i] = pale
        self.inks = {}  # cell -> eight (birth, color)
        for y in range(self.h):
            for x in range(self.w):
                subs = [(y * 4 + b) * w + x * 2 + a for b in range(4) for a in (0, 1)]
                if min(born[i] for i in subs) < 1e9:
                    n = NOISE[(x * 53 + y * 211) % 4096]
                    self.inks[y * self.w + x] = [
                        (born[i], scale(mix(INK, GREY, min(1, tone[i] * (.6 + .5 * n))), .8 + .5 * n)) for i in subs]
        self.changes = {}  # cell -> when its ink is complete, and when it begins
        for i, subs in self.inks.items():
            self.changes[i] = max(b for b, _ in subs if b < 1e9), min(b for b, _ in subs)

    # flowers -----------------------------------------------------------
    def make_flowers(self):
        rng = random.Random(3)

        def reached(x, y):
            return min(self.dots, key=lambda d: (d[1] - x) ** 2 + (d[2] - y) ** 2)[0]

        self.buds = [(x, y, r, BUDDING + rng.random() * 2.5) for x, y, r in BUDS]
        # flowers show as buds first, then open from the root towards the tips
        order = sorted(FLOWERS, key=lambda f: reached(f[0], f[1]))
        self.flowers = []
        for n, (x, y, r) in enumerate(order):
            bud = BUDDING + rng.random() * 2.5
            opens = BUDDING + 3 + n / len(order) * (BLOOM - OPENING) + rng.random() * .5
            self.flowers.append((x, y, r, bud, opens, rng.uniform(0, math.tau), rng.random()))
        self.done = BUDDING + 3 + BLOOM + 1
        # paint order must not depend on when a flower opens
        self.flowers.sort(key=lambda f: FLOWERS.index(f[:3]))

    def paint_flowers(self, t):
        """Return {sub-pixel: color} and the flower hearts as [(x, y, openness)]."""
        w, h = self.w * 2, self.h * 4
        out, hearts = {}, []

        def disc(cx, cy, r, inner, outer):
            r = max(r, .75)
            for y in range(max(0, math.floor(cy - r)), min(h, math.ceil(cy + r) + 1)):
                for x in range(max(0, math.floor(cx - r)), min(w, math.ceil(cx + r) + 1)):
                    far = math.hypot(x + .5 - cx, y + .5 - cy) / r
                    if far <= 1:
                        out[y * w + x] = mix(inner, outer, far * far)

        for x, y, r, bud in self.buds:
            k = smooth((t - bud) / 1.4)
            if k > 0:
                px, py = self.place(x, y)
                disc(px, py, r * self.size * k, ROSE, mix(ROSE, BLUSH, .5))
        for x, y, r, bud, opens, turn, tint in self.flowers:
            k = smooth((t - bud) / 1.4)
            if k <= 0:
                continue
            px, py = self.place(x, y)
            r *= self.size
            wide = smooth((t - opens) / OPENING)
            if wide <= 0:
                disc(px, py, r * .42 * k, ROSE, mix(ROSE, BLUSH, .5))
                continue
            wide *= 1 + .12 * math.sin(math.pi * wide)  # a little overshoot
            turn += (1 - wide) * .9  # petals unwind as they open
            for petal in range(5):
                a = turn + petal * math.tau / 5
                lit = mix(ROSE, BLUSH, .15 + .55 * tint + .25 * (petal % 2) - .25 * math.sin(a))
                disc(px + math.cos(a) * r * .56 * wide, py + math.sin(a) * r * .56 * wide,
                     r * (.42 + .08 * wide), mix(ROSE, DEEP, .45 - .4 * tint), lit)
            disc(px, py, r * .34, DEEP, ROSE)
            if r > 7:  # room for stamens: dark threads with golden ends
                for s in range(9):
                    a = turn + .2 + s * math.tau / 9
                    for d in range(2, int(r * .62 * wide)):
                        i = int(py + math.sin(a) * d) * w + int(px + math.cos(a) * d)
                        if i in out:
                            out[i] = scale(DEEP, .45)
            if wide > .6:
                hearts.append((px, py, r, (wide - .6) / .4, turn))
        return out, hearts

    # drawing -----------------------------------------------------------
    def cell(self, i, t, petals):
        """Work out one cell from its ink and petals."""
        ch, fg, paper = self.paper[i]
        x, y = i % self.w, i // self.w
        ink = self.inks.get(i)
        n = NOISE[(x * 37 + y * 419) % 4096]
        groups = {0: [], 1: [], 2: []}  # paper, ink, petal
        kinds, colors = [], []
        for s in range(8):
            c = petals.get((y * 4 + s // 2) * self.w * 2 + x * 2 + s % 2) if petals else None
            if c:
                kind = 2
            elif ink and ink[s][0] <= t:
                kind, c = 1, ink[s][1]
            else:
                kind, c = 0, paper
            kinds.append(kind)
            colors.append(c)
            groups[kind].append(c)
        if len(groups[0]) == 8:
            return ch, fg, paper
        if len(groups[2]) == 8:
            low, high = min(colors, key=luma), max(colors, key=luma)
            if luma(high) - luma(low) > 38:  # one petal over another
                middle = (luma(low) + luma(high)) / 2
                return self.split([luma(c) > middle for c in colors], colors)
            c = average(colors)
            return "@%&o*"[int(n * 5)], mix(c, BLUSH, .35), scale(c, .88)
        if len(groups[1]) == 8:
            c = average(colors)
            return "#%@&"[int(n * 4)], mix(scale(c, 1.5), GREY, .15), c
        # One character has two colors: the front-most thing, and most of the rest.
        top = max(g for g in groups if groups[g])
        rest = max((g for g in groups if g != top), key=lambda g: len(groups[g]))
        behind = average(groups[rest])
        return self.split([k == top for k in kinds], [c if k == top else behind for k, c in zip(kinds, colors)])

    @staticmethod
    def split(on, colors):
        a = average([c for c, v in zip(colors, on) if v])
        b = average([c for c, v in zip(colors, on) if not v])
        if sum(on) > 4:
            a, b, on = b, a, [not v for v in on]
        bits = 0
        for v in on:
            bits = bits * 2 + v
        return GLYPH_FOR_MASK[bits], a, b

    def picture(self, t):
        """The whole tree at time t."""
        cells = list(self.paper)
        petals, hearts = self.paint_flowers(t) if t > BUDDING else ({}, [])
        wide = self.w * 2
        touched = {(i // wide // 4) * self.w + i % wide // 2 for i in petals}
        for i, (complete, first) in self.changes.items():
            if i in touched or first > t:
                continue
            if complete > t:
                cells[i] = self.cell(i, t, None)
                continue
            if i not in self.dry:
                self.dry[i] = self.cell(i, t, None)
            cells[i] = self.dry[i]
        for i in touched:
            cells[i] = self.cell(i, t, petals)

        def dot(x, y, ch, color):
            x, y = int(x / 2), int(y / 4)
            if 0 <= x < self.w and 0 <= y < self.h:
                i = y * self.w + x
                cells[i] = ch, color, cells[i][2] if i not in touched else mix(cells[i][2], DEEP, .35)

        for x, y, r, k, turn in hearts:
            dot(x, y, "*", mix(ROSE, GOLD, k))
            if r > 7:
                for s in range(5):
                    a = turn + .6 + s * math.tau / 5
                    dot(x + math.cos(a) * r * .5, y + math.sin(a) * r * .5, ".", mix(ROSE, GOLD, k))
        return cells

    def draw_petals(self, cv, t):
        """Loose petals drifting down, each starting from a flower."""
        for n in range(PETALS):
            pace = 9 + 5 * NOISE[n * 17]
            age = (t - self.done) / pace - n / PETALS * 1.3
            if age < 0:
                continue
            turn, age = int(age), age % 1
            x, y, _ = FLOWERS[int(NOISE[(n * 71 + turn * 13) % 4096] * len(FLOWERS))]
            px, py = self.place(x, y)
            fall = age * self.h * 1.15
            sway = math.sin(age * 9 + n) * (1.5 + self.h * .05) * min(1, age * 5)
            cx = int(px / 2 + sway - age * self.w * .10)
            cy = int(py / 4 + fall)
            if 0 <= cx < self.w and 0 <= cy < self.h:
                ch = "o,`'"[int(t * 2.2 + n) % 4]
                dark = luma(cv.bg[cy * self.w + cx]) < 150
                cv.put(cx, cy, ch, BLUSH if dark else ROSE)

    def draw(self, cv, t):
        moment = min(t, self.done)  # after that, only loose petals move
        if moment != self.moment:
            self.moment = moment
            self.planes = [list(p) for p in zip(*self.picture(moment))]
        cv.ch[:], cv.fg[:], cv.bg[:] = self.planes
        self.draw_petals(cv, t)
