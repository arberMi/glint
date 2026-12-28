"""A square-rigged ship running through heavy seas."""
import math

from engine import GLYPH_FOR_MASK, NOISE, Mask, cloud, line_cells, mix, scale, smooth

ABOUT = "a sailing ship in heavy seas"

# The ship is drawn in its own units: x 40..560, y 100..860, bow to the left.
# In a sail the first two points sit on the yard; the rest billow in the wind.
SAILS = [
    [(490, 580), (552, 577), (535, 625), (502, 712), (478, 645)],
    [(262, 222), (390, 187), (400, 235), (420, 275), (454, 313), (395, 303), (320, 330), (290, 280)],
    [(335, 347), (460, 320), (462, 400), (478, 460), (514, 510), (440, 502), (372, 516), (350, 440)],
    [(388, 528), (510, 517), (492, 580), (484, 640), (502, 710), (445, 668), (372, 665), (385, 595)],
    [(131, 260), (262, 222), (282, 280), (324, 343), (230, 326), (160, 341), (114, 380), (117, 315)],
    [(108, 398), (337, 348), (345, 430), (376, 520), (270, 492), (175, 502), (103, 538), (106, 465)],
    [(66, 571), (392, 528), (376, 600), (368, 667), (290, 642), (195, 660), (130, 645), (74, 692), (84, 630)],
    [(205, 385), (95, 550), (120, 556), (150, 528), (182, 455)],
    [(122, 378), (50, 572), (41, 525), (52, 465), (80, 420)],
]
YARDS = [
    ((258, 224), (410, 180)), ((330, 349), (490, 312)), ((380, 530), (555, 513)),
    ((124, 262), (300, 212)), ((102, 400), (350, 345)), ((36, 574), (420, 522)),
]
MASTS = [((312, 125), (374, 745)), ((198, 165), (258, 720))]
SPARS = [((93, 550), (205, 705)), ((55, 698), (180, 692))]
TOPS = [((198, 338), (242, 338)), ((203, 503), (277, 500)), ((315, 312), (358, 312)), ((345, 495), (388, 495))]
STAYS = [  # seen against the sky, hidden by the sails
    ((200, 180), (93, 550)), ((200, 180), (40, 572)), ((93, 550), (55, 698)), ((36, 574), (60, 698)),
    ((315, 140), (200, 200)), ((315, 140), (408, 180)), ((408, 180), (490, 312)), ((490, 312), (555, 513)),
    ((460, 320), (540, 515)), ((555, 575), (500, 712)), ((480, 580), (555, 575)), ((55, 698), (165, 740)),
    ((500, 712), (462, 712)), ((124, 262), (102, 400)), ((102, 400), (36, 574)),
]
SHROUDS = [  # in front of the lower sails
    ((240, 510), (205, 695)), ((246, 510), (292, 715)), ((250, 510), (325, 725)),
    ((374, 505), (415, 718)), ((376, 505), (440, 708)),
]
HULL = [(200, 694), (250, 712), (310, 730), (382, 744), (386, 716), (464, 706), (471, 770), (464, 822), (212, 826), (208, 780)]
BOW = [(152, 700), (180, 690), (202, 694), (210, 780), (214, 826), (176, 822), (160, 770)]
RAIL = [(200, 694), (250, 712), (310, 730), (382, 744), (386, 742), (471, 730)]
PORTS = 9

CREAM, SHADE = (250, 236, 200), (140, 118, 92)
WOOD, WOOD_LIGHT, WOOD_DARK = (150, 88, 44), (222, 160, 88), (62, 36, 24)
SPAR, ROPE_SKY, ROPE_SAIL = (120, 74, 42), (150, 140, 128), (92, 66, 44)
RED = (238, 52, 40)
FOAM, FOAM_SHADE = (244, 248, 240), (128, 172, 178)
TEAL, DEEP, FAR = (34, 158, 150), (8, 40, 66), (70, 108, 132)

HULL_ID, BOW_ID, FLAG_ID = 20, 21, 22
PIVOT = (310, 800)
DEEPEN = 1.5  # stretch the hull downwards: a taller hull reads better at this size
LAYERS = 6
BEHIND = 2  # wave layers behind the ship


def rail_at(x):
    for (x0, y0), (x1, y1) in zip(RAIL, RAIL[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return RAIL[-1][1]


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.horizon = max(1, round(h * .66))
        self.sea = h - self.horizon
        # ship units to sub-pixels; the ship is a touch wider than in life
        waterline = self.horizon + self.sea * .30
        self.sy = min((waterline - .5) * 4 / 755, w * 2 * .8 / 640)
        self.sx = self.sy * 1.22
        self.cx = w * 2 * .47
        self.cy = waterline * 4 - (PIVOT[1] - 690) * (DEEPEN - 1) * self.sy
        self.mask = Mask(w, h)
        self.sky = self.make_sky()

    # sky ---------------------------------------------------------------
    def make_sky(self):
        period = math.ceil(self.w * 1.5 / 26) * 26
        rows = []
        for y in range(min(self.h, self.horizon + 2)):
            k = y / self.horizon
            base = mix((24, 50, 88), (78, 98, 116), min(1, k))
            row = []
            for x in range(period):
                n = cloud(x, y, period)
                c = smooth((n - .43) / .24)
                body = mix((66, 82, 100), (128, 128, 124), smooth((n - .5) / .22))
                bg = mix(base, body, c * .8)
                ch = " " if c < .12 else ".:~=oO"[min(5, int(c * 5 + NOISE[(x * 7 + y * 131) % 4096]))]
                row.append((ch, scale(bg, 1.22), bg))
            rows.append(row * 2)
        self.period = period
        return rows

    def draw_sky(self, cv, t):
        off = int(t * .8) % self.period
        for y, row in enumerate(self.sky):
            part, i = row[off:off + self.w], y * self.w
            cv.ch[i:i + self.w], cv.fg[i:i + self.w], cv.bg[i:i + self.w] = map(list, zip(*part))
        # a far-off sail
        x = int(self.w * .87 - t * .06 % (self.w * .1))
        for dx, dy, ch in ((0, -2, "."), (-1, -1, "/"), (0, -1, "|"), (1, -1, "\\")):
            cv.put(x + dx, self.horizon + dy, ch, (44, 52, 64))
        for n in range(3):
            gx = int((self.w * (.2 + n * .33) + t * (2.2 + n * .5)) % (self.w + 12)) - 6
            gy = int(self.h * (.12 + .09 * n) + math.sin(t * .7 + n * 2) * 1.5)
            wings = ("\\v/", "-v-", "/^\\", "-v-")[int(t * 4 + n * 1.7) % 4]
            for i, ch in enumerate(wings):
                cv.put(gx + i, gy, ch, (226, 230, 232))

    # sea ---------------------------------------------------------------
    def crest(self, layer, x, t):
        """Return (row of the surface, height 0..1, 0..1 position in the wave)."""
        d = (layer / LAYERS) ** 1.3
        size = self.h / 40
        length = (13 + 62 * d) * size
        amp = (.5 + 8.5 * d) * size
        p = x / length - t * (.13 + .10 * (1 - d)) + layer * .618
        p += .08 * math.sin(x * .11 / size + layer)
        swell = .66 + .34 * math.sin(p * 2.3 + layer * 1.9)
        q = p % 1
        # long back, steep breaking face
        h = smooth(q / .70) ** 1.4 if q < .70 else smooth((1 - q) / .30)
        h *= swell
        return self.horizon + d * self.sea * 1.1 - amp * (h - .35), h, q, amp, d

    def draw_sea(self, cv, t, first, last):
        w = self.w
        for x in range(w):
            # nearest wave first, to find what each one hides behind it
            visible, limit = [], self.h
            for layer in range(last - 1, first - 1, -1):
                wave = self.crest(layer, x, t)
                row = max(self.horizon if layer == 0 else 0, int(wave[0]))
                if row < limit:
                    # one extra row, to show behind the next wave's crest
                    visible.append((layer, wave, row, min(self.h, limit + 1)))
                    limit = row
            for layer, (top, h, q, amp, d), row, limit in reversed(visible):
                part = 1 - top % 1  # how much of the first cell is water
                drift = int(x - t * (3 + 9 * d))
                breaking = q > .55
                # foam caps the crest and tumbles down the breaking face
                foam = h * h * amp * (.62 if breaking else .34)
                foam *= 1 + .35 * math.sin(x * .9 - t * 2 + layer) * math.sin(x * .37 + t)
                if layer == BEHIND and self.hull_left < x < self.hull_right:
                    foam += .7 + .5 * math.sin(x * .7 - t * 3)
                slope = "~" if h < .2 else "/" if q < .62 else "~" if q < .75 else "\\"
                haze = max(0, .7 - d * 2.4)
                for y in range(row, limit):
                    depth = max(0, y + .5 - top)
                    n = NOISE[(drift * 37 + y * 419 + layer * 97) % 4096]
                    i = y * w + x
                    if foam > .3 and depth < foam * (.85 + .3 * n):
                        k = min(1, max(0, depth / (foam + .01)))
                        c = mix(FOAM, FOAM_SHADE, min(1, k * .8 + n * .2))
                        if y == row and part < .8:
                            cv.ch[i], cv.fg[i] = "_" if part < .3 else "." if part < .5 else "o", c
                            continue
                        ch = "@%#*oo"[min(5, int(k * 4 + n * 2))]
                        bg = scale(c, .70)
                    else:
                        k = min(1, max(0, depth / (amp * 1.1 + .6)))
                        glow = h * (1 - k) * (1.5 if breaking else .75)
                        c = mix(mix(DEEP, TEAL, min(1, .12 + glow)), FAR, haze)
                        # streaks of old foam curving along the wave
                        s = math.sin(depth * 1.9 / (self.h / 40) + (q - .70) * (9 if breaking else 5)
                                     + math.sin(drift * .13 + layer) * 1.6)
                        if s > .90 and n > .25 and d > .1:
                            ch, bg, c = slope, scale(c, .72), mix(c, FOAM_SHADE, .7)
                        else:
                            ch = slope if s > -.2 else "-" if n > .5 else " "
                            bg, c = scale(c, .70), scale(c, 1.05 + .2 * n)
                        if y == row and part < .45 and layer:
                            cv.ch[i], cv.fg[i] = "_", mix(c, FOAM_SHADE, .3)
                            continue
                    cv.ch[i], cv.fg[i], cv.bg[i] = ch, c, bg

    # ship --------------------------------------------------------------
    def place(self, p):
        """Ship units to sub-pixels, with the current roll and heave."""
        x = (p[0] - PIVOT[0]) * self.sx
        y = p[1] - PIVOT[1]
        if p[1] > 690:
            y = 690 - PIVOT[1] + (p[1] - 690) * DEEPEN
        y *= self.sy
        return self.cx + x * self.cos - y * self.sin, self.cy + x * self.sin + y * self.cos + self.heave

    def unplace(self, x, y):
        x, y = x - self.cx, y - self.cy - self.heave
        ux = (x * self.cos + y * self.sin) / self.sx + PIVOT[0]
        uy = (-x * self.sin + y * self.cos) / self.sy + PIVOT[1]
        return ux, 690 + (uy - 690) / DEEPEN if uy > 690 else uy

    def line(self, cv, a, b, over_sky, over_ship, thick=False):
        (x0, y0), (x1, y1) = self.place(a), self.place(b)
        for x, y, ch in line_cells(x0 / 2, y0 / 4, x1 / 2, y1 / 4):
            if not (0 <= x < self.w and 0 <= y < self.h):
                continue
            solid = self.mask.cell(x, y).count(0) < 5
            color = over_ship if solid else over_sky
            if color:
                if thick:
                    ch = {"|": "H", '"': "=", "-": "=", "_": "="}.get(ch, ch)
                cv.put(x, y, ch, color, scale(color, .55) if thick and not solid else None)

    def shade(self, ident, x, y, t):
        """Return (char, color, background) for the middle of a filled cell."""
        ux, uy = self.unplace(x * 2 + 1, y * 4 + 2)
        n = NOISE[(int(ux / 9) * 53 + int(uy / 14) * 211) % 4096]
        if ident == FLAG_ID:
            k = .8 + .3 * math.sin(ux * .12 + t * 7)
            return "~", scale(RED, k * 1.1), scale(RED, k * .7)
        if ident == BOW_ID:
            c = mix(WOOD_DARK, WOOD, .15 + .3 * n + .35 * max(0, (ux - 185) / 30))
            return "\\" if n > .5 else "|", scale(c, 1.3), scale(c, .7)
        if ident == HULL_ID:
            below = uy - rail_at(ux)
            light = .95 - .45 * max(0, (ux - 330) / 140) + .15 * n
            if below < 0:  # raised stern
                return "H", scale(WOOD, light), scale(WOOD_DARK, .9)
            if below < 13:
                return "=", scale(WOOD_LIGHT, light * 1.15), scale(WOOD, light * .75)
            if below < 42:
                c = scale(mix(WOOD_LIGHT, CREAM, .25), light * .9)
                return "=-"[n > .6], c, scale(c, .7)
            c = scale(mix(WOOD, WOOD_DARK, min(1, (below - 42) / 60)), light * 1.1)
            return "=-~"[int(n * 3)], scale(c, 1.3), scale(c, .75)
        x0, y0, x1, y1 = self.boxes[ident - 1]
        u, v = (ux - x0) / (x1 - x0), (uy - y0) / (y1 - y0)
        # light falls from the upper right; the belly of the sail catches it,
        # and the foot and the lee edge turn away into shadow
        belly = math.sin(math.pi * min(1, max(0, .14 + v * .80)))
        k = .10 + .62 * belly + .34 * min(1, u * 1.5) * belly
        k += .13 * math.sin(u * 7 + v * 4 - t * 1.8 + ident) + .16 * (n - .5)
        if ident <= 4:
            k -= .14 + .30 * max(0, 1 - u * 3.5)  # shaded by the sails in front
        k = max(0, min(1, k))
        c = mix(SHADE, CREAM, k)
        return ".:;+*#%@"[min(7, int(k * 8))], scale(c, 1.05), scale(c, .68)

    def draw_ship(self, cv, t):
        roll = .034 * math.sin(t * .75) + .014 * math.sin(t * 1.27 + 1)
        self.sin, self.cos = math.sin(roll), math.cos(roll)
        self.heave = (13 * math.sin(t * .9 + .8) + 5 * math.sin(t * 1.6)) * self.sy
        self.hull_left = int(self.place((150, 800))[0] / 2)
        self.hull_right = int(self.place((480, 800))[0] / 2)
        mask = self.mask
        mask.clear()
        self.boxes = []

        for a, b in MASTS:
            self.line(cv, a, b, SPAR, SPAR, True)
        for a, b in STAYS:
            self.line(cv, a, b, ROPE_SKY, None)

        flags = []
        for (mx, my), phase in (((312, 125), 0), ((198, 165), 1.7)):
            top, low = [], []
            for i in range(6):
                wave = math.sin(t * 6 + phase - i * 1.1) * i * 1.8
                top.append((mx - i * 13, my + wave + i * 2))
                low.append((mx - i * 13, my + 36 + wave - i * 2))
            flags.append(top + low[::-1])
        for flag in flags:
            mask.polygon([self.place(p) for p in flag], FLAG_ID)

        mask.polygon([self.place(p) for p in HULL], HULL_ID)
        mask.polygon([self.place(p) for p in BOW], BOW_ID)
        for ident, sail in enumerate(SAILS, 1):
            pts = sail[:2]
            for x, y in sail[2:]:
                g = math.sin(t * 1.5 + ident * .9 + y * .012)
                pts.append((x + 5 * g, y + 3 * g))
            xs, ys = zip(*pts)
            self.boxes.append((min(xs), min(ys), max(xs), max(ys)))
            mask.polygon([self.place(p) for p in pts], ident)

        for y in range(self.h):
            if not any(mask.data[y * 4 * mask.w:(y + 1) * 4 * mask.w]):
                continue
            for x in range(self.w):
                ids = mask.cell(x, y)
                if not any(ids):
                    continue
                ident = max(set(ids) - {0}, key=ids.count)
                ch, fg, bg = self.shade(ident, x, y, t)
                if 0 in ids:  # outline: shape the character to the edge
                    bits = 0
                    for v in ids:
                        bits = bits * 2 + (v != 0)
                    if bits.bit_count() < 7:
                        cv.put(x, y, GLYPH_FOR_MASK[bits], fg)
                        continue
                elif ident < 10 and any(v != ident for v in ids):
                    bg = scale(bg, .72)  # shadow where one sail overlaps another
                cv.put(x, y, ch, fg, bg)

        for a, b in SHROUDS:
            self.line(cv, a, b, ROPE_SKY, ROPE_SAIL)
        for a, b in YARDS:
            self.line(cv, a, b, (170, 112, 68), (70, 36, 18))
        for a, b in TOPS:
            self.line(cv, a, b, (150, 96, 58), (70, 36, 18), True)
        for a, b in SPARS:
            self.line(cv, a, b, (176, 108, 58), (140, 82, 44), True)
        last = None
        for i in range(PORTS):
            ux = 238 + i * 26
            x, y = self.place((ux, rail_at(ux) + 28))
            x, y = int(x / 2), int(y / 4)
            if last is None or x - last > 1:
                cv.put(x, y, "#", (40, 22, 16), (18, 12, 12))
                last = x

    def draw_spray(self, cv, t):
        bx, by = self.place((200, 815))
        reach = self.h / 40
        for n in range(26):
            life = t * 1.1 + n / 26 * 3
            age, burst = life % 1, int(life)
            r1, r2 = NOISE[(burst * 71 + n * 13) % 4096], NOISE[(burst * 17 + n * 101) % 4096]
            x = bx / 2 + (r1 * 1.7 - 1.05) * 11 * age * reach
            y = by / 4 - (2 + 5 * r2) * reach * age * (1.25 - age) * 2
            cv.put(int(x), int(y), "*o.'"[int(age * 4)], mix(FOAM, FOAM_SHADE, age))

    def draw(self, cv, t):
        t += 20
        self.hull_left = self.hull_right = 0
        self.draw_sky(cv, t)
        start = self.w * self.horizon  # water behind every wave
        below = max(0, self.w * self.h - start)
        cv.ch[start:], cv.bg[start:] = [" "] * below, [scale(FAR, .6)] * below
        self.draw_sea(cv, t, 0, BEHIND)
        self.draw_ship(cv, t)
        self.draw_sea(cv, t, BEHIND, LAYERS)
        self.draw_spray(cv, t)
