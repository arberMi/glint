"""A thunderhead catching the evening sun, over dark spruces."""
import math
import random

from engine import GLYPH_FOR_MASK, NOISE, Mask, cloud, mix, scale, smooth

ABOUT = "a towering cloud in evening light"
RECORD = (12, 2)

# Drawn in the units of the reference picture: 736 wide, 977 high. Wider windows
# show more sky and trees on both sides. y 95..977 fills the height.
TOP, BOTTOM, MIDDLE = 95, 977, 385

# Puffs from back to front: (x, y, radius, brightness).
PUFFS = [
    # the grey bank everything grows out of
    (-420, 860, 130, .30), (-300, 800, 130, .34), (-170, 750, 130, .36), (-40, 740, 120, .38),
    (90, 720, 120, .36), (230, 740, 130, .36), (380, 740, 140, .34), (530, 700, 150, .36),
    (690, 680, 150, .30), (840, 660, 160, .30), (990, 730, 150, .30), (1130, 800, 140, .28), (1260, 870, 130, .28),
    # the shaded side of the tower
    (735, 330, 62, .34), (800, 400, 90, .30), (880, 500, 100, .32), (960, 600, 100, .32),
    (640, 400, 85, .32), (700, 480, 110, .30), (590, 350, 58, .32), (545, 310, 50, .38), (560, 440, 100, .38),
    (610, 560, 110, .36), (490, 270, 38, .46), (510, 350, 62, .44), (500, 520, 100, .44), (420, 610, 100, .46),
    # the bank on the left
    (110, 620, 62, .36), (30, 660, 60, .38), (190, 650, 62, .38), (-60, 690, 60, .40), (-150, 730, 50, .46),
    (300, 640, 72, .48),
    # the sunlit face
    (430, 232, 38, .82), (385, 240, 32, .90), (350, 262, 30, .92), (465, 250, 28, .60), (400, 290, 48, .80),
    (338, 300, 36, .92), (300, 325, 38, .92), (440, 310, 42, .62), (272, 350, 27, .94), (360, 350, 52, .78),
    (295, 385, 46, .88), (345, 410, 50, .72), (415, 370, 40, .66), (255, 425, 40, .92), (300, 450, 52, .84),
    (208, 448, 34, .95), (194, 480, 24, .95), (235, 485, 42, .88), (380, 480, 46, .80), (330, 505, 50, .80),
    (440, 390, 32, .90), (468, 425, 34, .78), (405, 435, 32, .92), (445, 450, 34, .80), (495, 440, 26, .58),
    (440, 283, 17, .90), (454, 246, 10, .92), (412, 340, 15, .90), (543, 420, 13, .84),
    (260, 520, 42, .84), (205, 535, 36, .84), (150, 545, 30, .88), (95, 550, 22, .72), (320, 540, 46, .74),
    (385, 535, 40, .74), (250, 565, 40, .74), (365, 570, 24, .92), (205, 585, 28, .74), (310, 580, 38, .60),
    # small bright heads low down
    (370, 710, 50, .26), (150, 735, 34, .90), (112, 760, 32, .86), (190, 752, 36, .66), (245, 742, 22, .74),
    (150, 790, 48, .50), (222, 800, 20, .60), (430, 722, 20, .84), (442, 750, 30, .72), (375, 775, 24, .76),
    (330, 798, 26, .58), (715, 805, 34, .84), (760, 830, 46, .68),
    (735, 245, 24, .84), (775, 270, 36, .78), (690, 295, 25, .70), (722, 290, 16, .82), (825, 325, 40, .62),
    (-215, 775, 34, .84), (-255, 800, 36, .74), (-190, 810, 40, .56), (890, 770, 30, .70), (930, 795, 36, .58),
]
SUN = (-.62, -.55, .56)  # from the upper left, a little towards us

SKY = [(0, (70, 109, 146)), (.25, (86, 122, 150)), (.6, (116, 140, 150)), (1, (124, 138, 138))]
RAMP = [(.26, (116, 134, 140)), (.45, (154, 163, 157)), (.70, (207, 203, 183)), (1, (255, 248, 224))]
GOLD = (255, 214, 164)
WISP = (206, 216, 214)
STEPS = 48  # brightness levels

CHURN = 17  # seconds for a billow to swell and be replaced
SWELL = 13  # how far it travels meanwhile, in picture units
RATE = 5  # the sky is repainted this often each second, a few rows at a time

SPRUCES = [(522, 672, 1.0), (630, 676, 1.04), (-205, 768, .72), (1010, 742, .8), (1085, 700, .95)]
LEAF, NEEDLE = (32, 40, 24), (18, 27, 25)
LEAF_ID, NEEDLE_ID = 1, 2


def blend(stops, k):
    for (k0, a), (k1, b) in zip(stops, stops[1:]):
        if k <= k1:
            return mix(a, b, max(0, (k - k0) / (k1 - k0)))
    return stops[-1][1]


def billows():
    """The puffs, each covered in smaller ones: (x, y, z, radius, brightness, big puff)."""
    rng = random.Random(4)
    out = []
    for depth, (x, y, r, tone) in enumerate(PUFFS):
        big = (x, y, r)
        z = depth * 3 + (90 if tone > .5 else 0)  # sunlit puffs stand in front
        out.append((x, y, z, r, tone, big))
        for size, count in ((.46, 13), (.25, 22)):
            for _ in range(count):
                angle, far = rng.uniform(0, math.tau), math.sqrt(rng.random()) * .93
                small = r * size * rng.uniform(.7, 1.2)
                out.append((x + math.cos(angle) * far * r, y + math.sin(angle) * far * r,
                            z + math.sqrt(1 - far * far) * r - small * .45, small,
                            tone + rng.uniform(-.05, .05), big))
    return out


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.unit = h * 4 / (BOTTOM - TOP)  # picture units to sub-pixels
        self.left = w - MIDDLE * self.unit
        self.make_cloud()
        self.make_wisps()
        self.make_trees()
        self.painted = [None] * h
        self.rows = [None] * h

    def place(self, x, y):
        return self.left + x * self.unit, (y - TOP) * self.unit

    # cloud -------------------------------------------------------------
    def make_cloud(self):
        """Light the billows once, at 2x4 sub-pixels per cell. 0 is open sky."""
        w, h, unit = self.w * 2, self.h * 4, self.unit
        light, front = [0.0] * (w * h), [-1e9] * (w * h)
        flow = [(0, 0)] * (w * h)
        lx, ly, lz = SUN
        for x, y, z, r, tone, (bx, by, br) in billows():
            px, py = self.place(x, y)
            pr = r * unit
            if pr < 2.6 and r < br * .7:  # finer than a character: only noise
                continue
            soft = .46 if tone > .55 else .15  # the shaded side is hazy and flat
            for sy in range(max(0, math.ceil(py - pr - .5)), min(h, int(py + pr + .5))):
                ny = (sy + .5 - py) / pr
                if abs(ny) >= 1:
                    continue
                reach = math.sqrt(1 - ny * ny) * pr
                uy = (sy + .5) / unit + TOP
                for sx in range(max(0, math.ceil(px - reach - .5)), min(w, int(px + reach + .5))):
                    nx = (sx + .5 - px) / pr
                    nz = math.sqrt(max(0, 1 - nx * nx - ny * ny))
                    i = sy * w + sx
                    if z + nz * r <= front[i]:
                        continue
                    front[i] = z + nz * r
                    gx, gy = ((sx + .5 - self.left) / unit - bx) / br, (uy - by) / br
                    gz = math.sqrt(max(0, 1 - gx * gx - gy * gy))
                    small = nx * lx + ny * ly + nz * lz
                    large = gx * lx + gy * ly + gz * lz
                    k = tone + soft * (small * .9 + large * .6 - .92)
                    if tone > .5:  # shadow gathers in the creases between billows
                        k -= .24 * (1 - nz) ** 2 * (1 if nx * lx + ny * ly < 0 else .15)
                    light[i] = max(.24, min(1, k))
                    flow[i] = (gx * .8 - .1, gy * .6 - .5)
        # low down everything sinks into haze
        for sy in range(h):
            haze = smooth((sy / h - .60) / .34) * .55
            veil = .27 * smooth((sy / h - .52) / .22)
            for i in range(sy * w, sy * w + w):
                light[i] = max(veil, light[i] + (.27 - light[i]) * haze) if light[i] else veil
        self.light = light
        # one direction per cell is enough
        self.flow = [flow[(y * 4 + 2) * w + x * 2 + 1] for y in range(self.h) for x in range(self.w)]
        self.sky = [blend(SKY, y / self.h) for y in range(self.h)]

    def make_wisps(self):
        """Thin high clouds, one value per cell, wide enough to scroll around."""
        self.period = period = math.ceil(self.w * 1.4 / 26) * 26
        self.wisps = []
        for y in range(self.h):
            fade = smooth(1.25 - y / self.h * 2.6)
            self.wisps.append([
                smooth((cloud(x, y * 1.1 + 9, period) - .50) / .26) * .75 * fade if fade else 0
                for x in range(period)] * 2)

    def paint_row(self, y, t):
        """Work out one row of sky and cloud."""
        w, wide, light = self.w, self.w * 2, self.light
        size = w * self.h * 8
        # the sun warms and cools slowly as thin cloud passes in front of it
        warm = .30 - .30 * math.cos(t * .07)
        sky = self.sky[y]
        colors = [mix(sky, blend(RAMP, .26), min(1, k / STEPS / .26)) if k < STEPS * .26 else
                  mix(blend(RAMP, k / STEPS), GOLD, warm * max(0, k / STEPS - .4)) for k in range(STEPS + 1)]
        fronts = [scale(c, 1.12) for c in colors]
        backs = [scale(c, .86) for c in colors]
        off = int(t * .5) % self.period
        wisps = self.wisps[y]
        # Two copies of the cloud flow outwards, taking turns: each one fades out
        # before it jumps back, so the billows keep swelling without ever ending.
        a = t / CHURN % 1
        b = (a + .5) % 1
        share = 1 - abs(2 * a - 1)
        far_a, far_b = (a - .5) * SWELL * self.unit, (b - .5) * SWELL * self.unit
        chars, fgs, bgs = [], [], []
        start = y * 4 * wide
        for x in range(w):
            fx, fy = self.flow[y * w + x]
            i = start + x * 2
            ia = i - round(fx * far_a) - round(fy * far_a) * wide
            ib = i - round(fx * far_b) - round(fy * far_b) * wide
            if not 0 <= ia < size - 3 * wide - 1:
                ia = i
            if not 0 <= ib < size - 3 * wide - 1:
                ib = i
            cell = []
            for _ in range(4):
                cell.append(light[ia] * share + light[ib] * (1 - share))
                cell.append(light[ia + 1] * share + light[ib + 1] * (1 - share))
                ia += wide
                ib += wide
            low, high = min(cell), max(cell)
            wisp = wisps[off + x]
            n = NOISE[(x * 53 + y * 211) % 4096]
            if not high:
                chars.append(" .:-~=+"[int(wisp * 7 + n * .9)])
                fgs.append(mix(sky, WISP, min(1, wisp + .25)))
                bgs.append(mix(sky, WISP, wisp * .75))
                continue
            if high - low > .13:  # an edge: let the character follow it
                middle = (low + high) / 2
                bits = count = 0
                bright = dark = 0
                for v in cell:
                    bits *= 2
                    if v > middle:
                        bits += 1
                        count += 1
                        bright += v
                    else:
                        dark += v
                bright, dark = bright / count, dark / (8 - count)
                if count > 4:
                    bits, bright, dark = bits ^ 255, dark, bright
                chars.append(GLYPH_FOR_MASK[bits])
                fgs.append(colors[int(bright * STEPS)])
                bgs.append(colors[int(dark * STEPS)])
                continue
            k = sum(cell) / len(cell)
            level = int(k * STEPS)
            chars.append(".:-~=+*o#%@"[min(10, int(k * 10 + n * 1.2))])
            # fade the texture in, so wisps have no hard border
            fgs.append(fronts[level])
            bgs.append(backs[level] if k > .26 else mix(sky, backs[level], k / .26))
        return chars, fgs, bgs

    # trees -------------------------------------------------------------
    def make_trees(self):
        rng = random.Random(8)
        self.mask = Mask(self.w, self.h)
        self.spruces = []
        for x, y, size in SPRUCES:
            tiers, down = [], 14
            while y + down < BOTTOM + 20:
                half = (5 + down * .40) * size
                tiers.append((down, half * rng.uniform(.75, 1.25), half * rng.uniform(.75, 1.25)))
                down += 19 + down * .04
            self.spruces.append((x, y, tiers, rng.uniform(0, 6)))
        self.leaves = []  # (x, y, radius, phase)

        def clump(x, y, r):
            self.leaves.append((x, y, r, rng.uniform(0, 6), [rng.uniform(.72, 1.2) for _ in range(13)]))

        for x, y, r in ((-8, 782, 26), (28, 790, 24), (62, 800, 26), (5, 820, 44), (60, 838, 38), (-45, 822, 36), (96, 846, 24),
                        (130, 868, 28), (166, 862, 14), (150, 890, 34), (30, 890, 80), (-95, 850, 34), (-60, 890, 66),
                        (190, 900, 24), (110, 920, 60), (-140, 885, 36)):
            clump(x, y, r)
        edge = self.w / self.unit + 60
        x = MIDDLE - edge
        while x < MIDDLE + edge:  # the hedge along the bottom
            rise = 14 * math.sin(x * .013) + 9 * math.sin(x * .041 + 1)
            clump(x, 925 - rise + rng.uniform(-10, 10), rng.uniform(28, 44))
            clump(x + 12, 965, 52)
            x += 27

    def tree_shapes(self, t):
        mask = self.mask
        mask.clear()
        gust = .6 + .4 * math.sin(t * .31)
        for x, y, r, phase, bumps in self.leaves:
            dx = math.sin(t * 1.3 + phase + x * .01) * 2.6 * gust
            n = len(bumps)
            mask.polygon([self.place(x + dx + math.cos(i / n * math.tau) * r * b,
                                     y + math.sin(i / n * math.tau) * r * b) for i, b in enumerate(bumps)], LEAF_ID)
        for x, y, tiers, phase in self.spruces:
            tall = BOTTOM - y

            def sway(down):
                return x + math.sin(t * .8 + phase) * 6 * gust * (1 - down / tall) ** 2

            left, right = [], []
            last = 0
            for down, a, b in tiers:
                inner = last + (down - last) * .25
                left += [(sway(down) - a * .45, y + inner), (sway(down) - a, y + down)]
                right += [(sway(down) + b * .45, y + inner), (sway(down) + b, y + down + 5)]
                last = down
            shape = [(sway(0) - 1.5, y)] + left + right[::-1] + [(sway(0) + 1.5, y)]
            mask.polygon([self.place(*p) for p in shape], NEEDLE_ID)

    def draw_trees(self, cv, t):
        self.tree_shapes(t)
        mask, w = self.mask, self.w
        for y in range(self.h):
            if not any(mask.data[y * 4 * mask.w:(y + 1) * 4 * mask.w]):
                continue
            for x in range(w):
                ids = mask.cell(x, y)
                if not any(ids):
                    continue
                n = NOISE[(x * 37 + y * 419) % 4096]
                if ids.count(NEEDLE_ID) * 2 >= 8 - ids.count(0):
                    c, ch = scale(NEEDLE, .8 + .9 * n * n), "/\\|^#%"[int(n * 6)]
                else:
                    # a little sun still reaches the tops of the leaves
                    patch = cloud(x * 2, y * 2 + 60, 2600)
                    c = scale(LEAF, .45 + 2.2 * max(0, patch - .3) + .5 * n * n)
                    ch = "&%*oa@"[int(n * 6)]
                if 0 in ids:
                    bits = 0
                    for v in ids:
                        bits = bits * 2 + (v != 0)
                    if bits.bit_count() < 6:
                        cv.put(x, y, GLYPH_FOR_MASK[bits], c)
                        continue
                cv.put(x, y, ch, scale(c, 1.45), scale(c, .62))

    def draw(self, cv, t):
        t += 8
        w = self.w
        for y in range(self.h):
            # rows take turns, so each frame repaints only some of them
            step = int(t * RATE + (y * .618) % 1)
            if step != self.painted[y]:
                self.painted[y] = step
                self.rows[y] = self.paint_row(y, step / RATE)
            i = y * w
            cv.ch[i:i + w], cv.fg[i:i + w], cv.bg[i:i + w] = self.rows[y]
        self.draw_trees(cv, t)
