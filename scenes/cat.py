"""A wide-eyed black cat and a firefly. The firefly follows the mouse."""
import math

from engine import GLYPH_FOR_MASK, NOISE, Mask, Spread, mix, scale, smooth

ABOUT = "a wide-eyed black cat, watching a firefly you can lead with the mouse"
RECORD = (26, 1)

# Drawn in the units of the reference picture, 736 square. y 50..737 fills the height.
TOP, BOTTOM, MIDDLE = 50, 737, 366

SKULL = [(300, 176), (333, 171), (366, 170), (400, 171), (432, 177), (470, 200), (560, 190), (598, 240), (596, 300),
         (583, 345), (590, 392), (572, 438), (525, 476), (450, 503), (366, 512), (282, 503), (205, 476), (156, 438),
         (137, 388), (148, 335), (136, 290), (133, 240), (172, 190), (262, 200)]
LEFT_EAR = [(302, 177), (240, 136), (182, 98), (163, 91), (148, 102), (134, 145), (128, 205), (134, 275), (148, 330),
            (200, 330), (290, 260)]
EAR_ROOT = (215, 250)
BODY = [(235, 520), (207, 580), (190, 650), (181, 750), (547, 750), (540, 650), (521, 580), (491, 520)]
COLLAR = [(234, 480), (234, 524), (262, 538), (310, 548), (362, 551), (415, 548), (465, 538), (493, 524), (491, 480)]
HOOK = (361, 541)  # the moon swings from here
MOON, MOON_R, BITE, BITE_R = (374, 620), 61, (411, 620), 50
EYES = [(260, 312), (465, 312)]
IRIS, PUPIL = 78, 64
NOSE = (363, 408)

FUR, COLLAR_ID, MOON_ID, HOOK_ID, IRIS_ID, PUPIL_ID = 1, 2, 3, 4, 5, 6
WALL, NIGHT = (109, 97, 130), (9, 8, 12)
COLORS = {0: WALL, FUR: NIGHT, COLLAR_ID: (44, 30, 66), MOON_ID: (226, 220, 170), HOOK_ID: (250, 250, 250),
          IRIS_ID: (126, 192, 28), PUPIL_ID: (3, 3, 5)}
WALLS = [WALL, (70, 104, 118), (150, 92, 88), (86, 112, 84), (62, 68, 112)]  # a click paints the next one
BORED = 20  # seconds without the mouse moving until the firefly goes its own way
GLOW = (255, 226, 110)

CYCLE = 26  # seconds for one visit
LANDS, LEAVES = 12.5, 17
# Where the firefly is: (second, x, y). It comes from the other side every second visit.
FLIGHT = [(4, -420, 330), (6, -60, 200), (7.5, 130, 60), (9, 366, 105), (10, 610, 175), (11, 640, 380),
          (LANDS, *NOSE), (LEAVES, *NOSE), (17.7, 300, 250), (18.6, 420, 110), (20, 720, 160), (22, 1200, 60)]


def curve(points, steps=5):
    """A closed smooth outline through the points."""
    out, n = [], len(points)
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        for s in range(steps):
            k = s / steps
            out.append(tuple(.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k * k
                                   + (3 * b - a - 3 * c + d) * k ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def ring(x, y, r, n=40):
    return [(x + math.cos(i / n * math.tau) * r, y + math.sin(i / n * math.tau) * r) for i in range(n)]


def turned(points, pivot, angle):
    s, c = math.sin(angle), math.cos(angle)
    return [(pivot[0] + (x - pivot[0]) * c - (y - pivot[1]) * s,
             pivot[1] + (x - pivot[0]) * s + (y - pivot[1]) * c) for x, y in points]


def crescent():
    """The round moon with a bite out of its right side."""
    apart = BITE[0] - MOON[0]
    x = (apart ** 2 + MOON_R ** 2 - BITE_R ** 2) / (2 * apart)  # where the two circles cross
    y = math.sqrt(MOON_R ** 2 - x * x)
    a, b = math.atan2(y, x), math.atan2(y, x - apart)
    outer = [a + (math.tau - 2 * a) * i / 30 for i in range(31)]
    inner = [math.tau - b - (math.tau - 2 * b) * i / 30 for i in range(31)]
    return ([(MOON[0] + math.cos(v) * MOON_R, MOON[1] + math.sin(v) * MOON_R) for v in outer]
            + [(BITE[0] + math.cos(v) * BITE_R, BITE[1] + math.sin(v) * BITE_R) for v in inner])


def bump(u, start, length):
    """0, up to 1 and back to 0 again."""
    k = (u - start) / length
    return math.sin(math.pi * k) if 0 < k < 1 else 0


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.unit = min(h * 4 / (BOTTOM - TOP), w * 2 / 510)
        self.mask = Mask(w, h)
        self.skull, self.moon = curve(SKULL), crescent()
        self.ears = [curve(LEFT_EAR), curve([(2 * 367 - x, y) for x, y in LEFT_EAR])]
        self.body = curve(BODY[:3])[:10] + BODY[3:5] + curve(BODY[5:])[:10] + [BODY[-1]]
        # what a cell looks like when one thing fills all of it
        self.full = {ident: [self.texture(ident, x, y) for y in range(h) for x in range(w)] for ident in COLORS}
        self.wall = 0
        self.back = Spread(w, h, self.full[0])
        self.full[0] = self.back.cells
        self.t, self.mouse, self.moved, self.led = 0, None, -1e9, 0
        self.lead = None  # the firefly while it is being led
        self.stars = [i for i in range(w * h) if NOISE[(i * 193 + 7) % 4096] > .988]

    def place(self, p):
        return self.w + (p[0] - MIDDLE) * self.unit, self.h * 4 + (p[1] - BOTTOM) * self.unit

    # the mouse ---------------------------------------------------------
    def point(self, x, y):
        self.mouse = (MIDDLE + (x * 2 + 1 - self.w) / self.unit, BOTTOM + (y * 4 + 2 - self.h * 4) / self.unit)
        self.moved = self.t

    def click(self, x, y):
        self.wall = (self.wall + 1) % len(WALLS)
        cells = [self.texture(0, cx, cy, WALLS[self.wall]) for cy in range(self.h) for cx in range(self.w)]
        self.back.start(x, y, cells, self.wall, self.t, 1.2)

    def follow(self, t, fly):
        """Let the mouse lead the firefly, and hand it back when the mouse rests."""
        dt = max(0, min(.25, t - self.t))
        self.t = t
        led = self.mouse and t - self.moved < BORED
        self.led = min(1, self.led + dt * 1.6) if led else max(0, self.led - dt * .8)
        if not self.led:
            self.lead = None
            return fly
        away = fly or (-420, 330)
        x, y = self.lead or away
        k = 1 - math.exp(-dt * 7)
        self.lead = x, y = x + (self.mouse[0] - x) * k, y + (self.mouse[1] - y) * k
        k = smooth(self.led)
        return (away[0] + (x - away[0]) * k + math.sin(t * 7) * 7 * k,
                away[1] + (y - away[1]) * k + math.sin(t * 9.4) * 9 * k)

    def texture(self, ident, x, y, color=None):
        n = NOISE[(x * 53 + y * 211) % 4096]
        c = color or COLORS[ident]
        if ident == 0:
            far = math.hypot((x / self.w - .5) * 1.2, y / self.h - .5)
            c = scale(c, 1.06 - .22 * far * far * 2)
            return ".:~- "[int(n * 5)], scale(c, 1.07), c
        if ident == FUR:  # hairs lie outwards from the middle
            side = x / self.w - .5
            hair = "|" if abs(side) < .03 else "/" if side < 0 else "\\"
            return (hair if n > .5 else "'" if n > .3 else " "), (30, 27, 40), c
        if ident == PUPIL_ID:
            return " ", c, c
        ch = {COLLAR_ID: "=-~", MOON_ID: "o*+", HOOK_ID: "|H|", IRIS_ID: "%#*"}[ident][int(n * 3)]
        return ch, scale(c, 1.22), scale(c, .92 + .08 * n)

    # what happens when -------------------------------------------------
    def firefly(self, u, flip):
        """Its position in picture units, or None while it is away."""
        if not FLIGHT[0][0] <= u < FLIGHT[-1][0]:
            return None
        i = max(n for n, p in enumerate(FLIGHT) if p[0] <= u)
        (t0, x0, y0), (t1, x1, y1) = FLIGHT[i], FLIGHT[min(i + 1, len(FLIGHT) - 1)]
        resting = (x0, y0) == (x1, y1)

        def speed(n):
            if not 0 < n < len(FLIGHT) - 1 or FLIGHT[n][1:] == NOSE:
                return 0, 0
            (ta, xa, ya), (tb, xb, yb) = FLIGHT[n - 1], FLIGHT[n + 1]
            return (xb - xa) / (tb - ta), (yb - ya) / (tb - ta)

        k, span = (u - t0) / (t1 - t0), t1 - t0
        (ax, ay), (bx, by) = speed(i), speed(i + 1)
        a, b = k * (1 - k) ** 2 * span, k * k * (k - 1) * span
        s = smooth(k)
        x, y = x0 + (x1 - x0) * s + ax * a + bx * b, y0 + (y1 - y0) * s + ay * a + by * b
        if not resting:
            free = min(1, abs(u - LANDS), abs(u - LEAVES))  # no jitter while touching down
            x += math.sin(u * 7) * 9 * free
            y += math.sin(u * 9.4) * 12 * free
        return (2 * 366 - x if flip else x), y

    def draw_eye(self, center, side, tilt, fly, open_, pupil, close):
        x, y = center
        if fly:
            dx, dy = fly[0] - x, fly[1] - y
        # at rest it looks up and a little inwards, as in the picture
        rest = (6 * side, -8)
        room = IRIS - pupil - 2
        if fly:
            far = math.hypot(dx, dy) or 1
            pull = min(1, far / 90) * room
            look = mix((*rest, 0), (dx / far * pull, dy / far * pull, 0), close)
        else:
            look = rest
        shut = 1 - open_
        if open_ < .12:  # closed: just a contented curve
            arc = [(x + i * 7.4, y + 22 + 20 * (1 - (i / 10) ** 2)) for i in range(-10, 11)]
            shape = arc + [(px, py + 13 - abs(px - x) * .08) for px, py in reversed(arc)]
            self.polygon(shape, tilt, IRIS_ID)
            return
        def lids(points):
            out = []
            for px, py in points:
                bend = 1 - ((px - x) / IRIS) ** 2
                top = y - IRIS * 1.02 + shut * (IRIS * 1.75) - 16 * bend * shut
                low = y + IRIS * 1.02 - shut * IRIS * .2 + 8 * bend * shut
                out.append((px, min(max(py, top), low)))
            return out

        self.polygon(lids(ring(x, y, IRIS)), tilt, IRIS_ID)
        self.polygon(lids(ring(x + look[0], y + look[1], pupil)), tilt, PUPIL_ID)

    def polygon(self, points, tilt, ident):
        if tilt:
            points = [(x + self.nudge, y + self.bob) for x, y in turned(points, (366, 500), tilt)]
        self.mask.polygon([self.place(p) for p in points], ident)

    def pose(self, t):
        """Fill the mask with the cat at time t. Return the firefly."""
        visit, u = divmod(t, CYCLE)
        flip = visit % 2 == 1
        fly = self.follow(t, self.firefly(u, flip))
        if self.led > .5:  # none of the things that go with its usual flight
            u = 5.6 + t % 6.4 * .4
        # attention comes and goes smoothly
        close = max(smooth((u - 4.6) / 1) * (1 - smooth((u - 20.5) / 1.2)), smooth(self.led))
        on_nose = smooth((u - LANDS + .8) / .8) * (1 - smooth((u - LEAVES) / .3))
        aim = max(-1, min(1, (fly[0] - 366) / 500)) * close if fly else 0
        startled = bump(u, LEAVES - .1, .55)
        tilt = .055 * aim + .012 * math.sin(t * .8) + .03 * startled * math.sin(u * 40) + 1e-9
        breath = math.sin(t * 1.7)
        self.nudge = aim * 12
        self.bob = breath * 2.2 + 7 * on_nose + 1.5
        pupil = PUPIL - 9 * close * (1 - on_nose) + 3 * on_nose
        shut = max(bump(u, 2.4, .26), bump(u, 8.3, .22), bump(u, 14.6, .22), bump(u, 15, .22), startled * 1.3,
                   smooth((u - 22.8) / .7) * (1 - smooth((u - 24.6) / .8)))  # a slow blink means it likes you
        open_ = max(0, 1 - shut)

        self.mask.clear()
        wide = 1 + .010 * breath
        self.mask.polygon([self.place((366 + (x - 366) * wide, y - breath * 2)) for x, y in self.body], FUR)
        # collar and moon, set swinging by the shake of the head
        self.mask.polygon([self.place((x, y - breath)) for x, y in COLLAR], COLLAR_ID)
        after = u - LEAVES
        swing = .045 * math.sin(t * 1.9) + (.34 * math.exp(-after * .7) * math.sin(after * 5) if after > 0 else 0)
        self.mask.polygon([self.place(p) for p in turned(self.moon, HOOK, swing)], MOON_ID)
        x, y = HOOK
        hook = [(x - 6, y), (x + 6, y), (x + 6, y + 32), (x - 6, y + 32)]
        self.mask.polygon([self.place(p) for p in turned(hook, HOOK, swing * .5)], HOOK_ID)

        for n, ear in enumerate(self.ears):
            side = 1 - 2 * n
            flick = max(bump(u, 6.6 + n * 3.1, .3), bump(u, 7 + n * 3.1, .25), .8 * startled)
            root = (EAR_ROOT[0] if n == 0 else 2 * 367 - EAR_ROOT[0], EAR_ROOT[1])
            self.polygon(turned(ear, root, -side * .13 * flick), tilt, FUR)
        self.polygon(self.skull, tilt, FUR)
        for n, eye in enumerate(EYES):
            self.draw_eye(eye, 1 - 2 * n, tilt, fly, open_, pupil, close)
        if fly and LANDS <= u < LEAVES:  # it rides along on the nose
            (x, y), = turned([fly], (366, 500), tilt)
            fly = x + self.nudge, y + self.bob
        return fly

    # drawing -----------------------------------------------------------
    def draw(self, cv, t):
        fly = self.pose(t)
        self.back.step(t)
        mask, w = self.mask, self.w
        i = 0
        for y in range(self.h):
            for x in range(w):
                ids = mask.cell(x, y)
                first = ids[0]
                if ids.count(first) == 8:
                    cv.ch[i], cv.fg[i], cv.bg[i] = self.full[first][i]
                else:
                    # one character has two colors, so keep the two largest parts
                    a, b = sorted(set(ids), key=ids.count)[-2:]
                    if len(set(ids)) > 2:
                        ids = [a if v == a else b for v in ids]
                    bits = 0
                    for v in ids:
                        bits = bits * 2 + (v == a)
                    cv.ch[i] = GLYPH_FOR_MASK[bits]
                    cv.fg[i] = COLORS[a] if a else self.full[0][i][2]
                    cv.bg[i] = COLORS[b] if b else self.full[0][i][2]
                i += 1
        for i in self.stars:  # faint sparkles on the wall
            if not any(mask.cell(i % w, i // w)):
                k = .5 + .5 * math.sin(t * 1.3 + i)
                cv.ch[i], cv.fg[i] = ".+*"[int(k * 2.99)], mix(self.full[0][i][2], (206, 194, 226), .25 + .6 * k)
        if fly:
            self.draw_firefly(cv, fly, t)

    def draw_firefly(self, cv, fly, t):
        fx, fy = self.place(fly)
        pulse = .75 + .25 * math.sin(t * 5)
        reach = 105 * self.unit * (.85 + .15 * pulse)
        for y in range(max(0, int((fy - reach) / 4)), min(self.h, int((fy + reach) / 4) + 1)):
            for x in range(max(0, int((fx - reach) / 2)), min(self.w, int((fx + reach) / 2) + 1)):
                far = math.hypot(x * 2 + 1 - fx, y * 4 + 2 - fy) / reach
                if far < 1:
                    i, k = y * self.w + x, (1 - far) ** 2 * pulse
                    cv.bg[i] = mix(cv.bg[i], GLOW, k * .42)
                    cv.fg[i] = mix(cv.fg[i], GLOW, k * .6)
        x, y = int(fx / 2), int(fy / 4)
        wing = int(t * 14) % 2
        if self.unit > .15:
            cv.put(x - 1, y, "\\-"[wing], (250, 244, 214))
            cv.put(x + 1, y, "/-"[wing], (250, 244, 214))
        cv.put(x, y, "@" if self.unit > .15 else "*", (255, 252, 214), mix(GLOW, (255, 190, 40), .4))
