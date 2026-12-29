"""A pond seen from above. The koi swim to the mouse; a click changes the water."""
import math
import random

from engine import NOISE, Spread, brush, cloud, fill, luma, mix, paint_rows, scale, settle, smooth

ABOUT = "koi that swim to your mouse; click for another pond"
RECORD = (24, 1)

WHITE, RED, ORANGE = (246, 240, 230), (222, 52, 30), (244, 126, 34)
GOLD, INK, BLUE = (246, 194, 74), (30, 30, 42), (120, 146, 176)
# (body, patches, small spots, how much is patched)
COATS = [(WHITE, RED, None, .50), (ORANGE, (250, 164, 70), None, .45), (WHITE, RED, INK, .46), (GOLD, (255, 222, 130), None, .5),
         (INK, RED, WHITE, .44), (WHITE, ORANGE, None, .56), (BLUE, (214, 110, 60), None, .34), (WHITE, INK, None, .42)]

# Half the width of a koi from nose to tail, as (along, width), in body lengths.
SHAPE = [(0, .035), (.04, .068), (.12, .098), (.28, .118), (.45, .108), (.65, .074), (.85, .036), (1, .024)]
JOINTS = 12
ACROSS = 9  # colors across the back
BORED = 25  # seconds without the mouse moving until they lose interest
CHANGE = 7  # seconds between ponds while nobody is there


# ponds -----------------------------------------------------------------
# Each takes the size in dots and returns the color of the water at a dot, and
# {(x, y): color} for what floats on it. Fish pass underneath that.

def pads(w, h, seed, tints, bloom=None):
    """Lily pads in clumps near the edges, some with a flower."""
    rng, out = random.Random(seed), {}
    spots = []
    for _ in range(max(3, round(w / h * 5))):
        cx, cy = rng.random() * w, h * rng.choice((rng.uniform(-.02, .16), rng.uniform(.84, 1.02)))
        for _ in range(rng.randrange(1, 4)):
            r = h * rng.uniform(.05, .10)
            x, y = cx + rng.uniform(-.17, .17) * h, cy + rng.uniform(-.08, .08) * h
            if all(math.hypot(x - a, y - b) > (r + c) * .86 for a, b, c in spots):
                spots.append((x, y, r))
    for n, (cx, cy, r) in enumerate(spots):
        notch, tint = rng.uniform(0, math.tau), mix(*tints, rng.random())
        for y in range(max(0, int(cy - r)), min(h, int(cy + r) + 1)):
            for x in range(max(0, int(cx - r)), min(w, int(cx + r) + 1)):
                far, a = math.hypot(x + .5 - cx, y + .5 - cy) / r, math.atan2(y - cy, x - cx)
                if far > 1 or abs(math.remainder(a - notch, math.tau)) < .26 and far > .12:
                    continue
                vein = abs(math.remainder((a - notch) * 7 / math.tau, 1)) < .07 * (1.3 - far) * 2
                light = 1.1 - .22 * math.sin(a) * far
                out[x, y] = scale(tint, .74 if far > .86 else light * (1.18 if vein else 1))
        if bloom and n % 3 == 0:
            size = r * .62
            for ring, k in ((8, 1), (6, .62)):
                for p in range(ring):
                    a = p * math.tau / ring + k
                    px, py = cx + math.cos(a) * size * k * .6, cy + math.sin(a) * size * k * .6
                    c = mix(bloom, (255, 250, 244), .75 - .55 * k + .2 * (p % 2))
                    for y in range(max(0, int(py - size * .36)), min(h, int(py + size * .36) + 1)):
                        for x in range(max(0, int(px - size * .36)), min(w, int(px + size * .36) + 1)):
                            if math.hypot(x + .5 - px, y + .5 - py) < size * .38:
                                out[x, y] = c
            for x in range(int(cx - size * .2), int(cx + size * .2) + 1):
                for y in range(int(cy - size * .2), int(cy + size * .2) + 1):
                    if 0 <= x < w and 0 <= y < h:
                        out[x, y] = 255, 206, 84
    return out


def lilies(w, h):
    def water(x, y):
        c = mix((22, 92, 100), (10, 56, 76), smooth(cloud(x * .5, y * .5, 9999) * 1.7 - .35))
        light = 1 - min(1, abs(cloud(x * .9 + 50, y * .9, 9999) - .47) * 26)  # threads of light on the bottom
        return mix(c, (96, 190, 176), .26 * light)
    return water, pads(w, h, 4, ((52, 128, 70), (104, 164, 76)), (240, 120, 160))


def autumn(w, h):
    rng, leaves = random.Random(6), {}
    for _ in range(round(w * h / 1300)):  # fallen maple leaves
        cx, cy, r, turn = rng.random() * w, rng.random() * h, h * rng.uniform(.028, .048), rng.uniform(0, math.tau)
        tint = rng.choice(((206, 50, 30), (232, 112, 30), (238, 172, 52), (166, 34, 34)))
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                a = math.atan2(y + .5 - cy, x + .5 - cx) - turn
                if math.hypot(x + .5 - cx, y + .5 - cy) < r * (.70 + .30 * math.cos(a * 5)) + .6:
                    leaves[x, y] = tint

    def water(x, y):
        c = mix((48, 82, 104), (22, 40, 70), smooth(y / h))
        sky = smooth((cloud(x * .35, y * 1.5, 9999) - .42) * 5)  # the evening sky lies on it in bands
        return mix(c, (232, 156, 118), sky * .55 * (1.1 - y / h * .8))
    return water, leaves


def night(w, h):
    mx, my, r = w * .73, h * .34, h * .15

    def water(x, y):
        c = mix((14, 22, 58), (6, 10, 32), y / h)
        c = mix(c, (30, 44, 92), smooth((cloud(x * .4, y * 1.3, 9999) - .48) * 6) * .6)
        slip = math.sin(y * .9) * h * .008 + (noise_at(y) - .5) * h * .03  # the moon, broken up by the water
        far = math.hypot(x - mx - slip, y - my)
        if far < r and noise_at(y + 90) > .12:
            return 238, 232, 200
        return mix(c, (120, 132, 176), max(0, 1 - far / (r * 3.4)) ** 2 * .6)
    return water, pads(w, h, 9, ((24, 62, 66), (36, 84, 78)), (188, 170, 232))


def noise_at(y):
    return NOISE[int(y // 2) * 37 % 4096]


def shallows(w, h):
    rng, size = random.Random(2), max(6, h / 15)
    stones = {}
    for gy in range(-1, int(h / size) + 2):
        for gx in range(-1, int(w / size) + 2):
            grey = mix(rng.choice(((196, 188, 164), (150, 160, 150), (120, 136, 136), (178, 160, 136))), (150, 180, 170), .35)
            stones[gx, gy] = (gx + rng.random()) * size, (gy + rng.random()) * size, grey

    def water(x, y):
        gx, gy = int(x // size), int(y // size)
        near = sorted((math.hypot(x - sx, (y - sy) * 1.15), c) for sx, sy, c in
                      (stones.get((gx + a, gy + b), (-99, -99, (0, 0, 0))) for a in (-1, 0, 1) for b in (-1, 0, 1)))
        (d0, c), (d1, _) = near[:2]
        c = scale(c, .62 + .38 * smooth((d1 - d0) / size * 2.6))
        light = 1 - min(1, abs(cloud(x * .8, y * .8 + 30, 9999) - .47) * 22)
        return mix(mix(c, (84, 172, 162), .52), (228, 250, 232), .30 * light)
    return water, {}


def sumi(w, h):
    rings = [(w * .16, h * .74, h * .34), (w * .86, h * .22, h * .30)]

    def water(x, y):
        c = scale((244, 241, 232), .93 + .10 * cloud(x * 1.3, y * .8, 9999))
        for cx, cy, r in rings:
            far = math.hypot(x - cx, y - cy)
            if far < r and abs(far / r * 4 % 1 - .5) < .07 and cloud(x + 9, y, 9999) > .40:
                return mix(c, (120, 134, 146), .55)
        return c
    return water, pads(w, h, 15, ((74, 88, 92), (128, 142, 140)), (232, 110, 128))


# (painter, tint of the light, how strong it is on the fish, color of ripples)
PONDS = [(lilies, (20, 90, 100), .06, (176, 232, 220)), (autumn, (40, 70, 96), .06, (250, 206, 160)),
         (night, (40, 64, 150), .24, (150, 176, 240)), (shallows, (120, 200, 190), .05, (255, 255, 246)),
         (sumi, (96, 104, 116), .10, (110, 128, 144))]


def width(k):
    for (a, ra), (b, rb) in zip(SHAPE, SHAPE[1:]):
        if k <= b:
            return ra + (rb - ra) * (k - a) / (b - a)
    return SHAPE[-1][1]


class Koi:
    def __init__(self, number, w, h, size, rng):
        self.number = number
        self.long = max(9, size * rng.uniform(.78, 1.15))
        self.x, self.y = rng.uniform(.1, .9) * w, rng.uniform(.15, .85) * h
        self.heading, self.speed = rng.uniform(0, math.tau), 0
        self.beat, self.eager = rng.uniform(0, 9), rng.uniform(.85, 1.15)
        self.seed = rng.uniform(0, 500)
        self.gap = self.long * .82 / (JOINTS - 1)
        self.spine = [(self.x - math.cos(self.heading) * self.gap * i, self.y - math.sin(self.heading) * self.gap * i)
                      for i in range(JOINTS)]
        self.scared = -9
        self.fin = COATS[number % len(COATS)][0]
        self.steps = int(self.long * .82 / .7)
        bare = self.coat()
        # as seen through the water of each pond, the tail a little deeper
        self.coats = [[[mix(c, tint, strength + .16 * i / self.steps) for c in row] for i, row in enumerate(bare)]
                      for _, tint, strength, _ in PONDS]

    def coat(self):
        """Colors along and across the back."""
        body, patch, spot, much = COATS[self.number % len(COATS)]
        rows = []
        for i in range(self.steps + 1):
            k, row = i / self.steps, []
            for j in range(ACROSS):
                v = j / (ACROSS - 1) * 2 - 1
                n = cloud(k * 62 + self.seed, v * 5 + 20 + self.seed % 40, 9999)
                c = mix(body, patch, smooth((n - (.94 - much)) * 16))
                if spot and cloud(k * 120 + self.seed, v * 9 + 70, 9999) > .60:
                    c = spot
                row.append(scale(c, 1.04 - .34 * v * v))  # round
            rows.append(row)
        return rows

    def swim(self, t, dt, gx, gy, others, w, h):
        dx, dy = gx - self.x, gy - self.y
        far = math.hypot(dx, dy) or 1
        dx, dy = dx / far, dy / far
        for o in others:  # keep out of each other's way
            if o is not self:
                ax, ay = self.x - o.x, self.y - o.y
                apart = math.hypot(ax, ay) or 1
                room = (self.long + o.long) * .32
                if apart < room:
                    push = (1 - apart / room) * 1.7
                    dx, dy = dx + ax / apart * push, dy + ay / apart * push
        flee = max(0, 1 - (t - self.scared) / .9)
        wanted = min(h * .95, h * .07 + far * 1.35) * self.eager + flee * h * .9
        self.speed += (wanted - self.speed) * min(1, dt * (9 if flee else 3))
        turn = math.remainder(math.atan2(dy, dx) - self.heading, math.tau)
        limit = min(4.5, .35 + self.speed / self.long * 2.1)  # it cannot turn on the spot
        self.heading += max(-limit, min(limit, turn * 4.5)) * dt
        self.x += math.cos(self.heading) * self.speed * dt
        self.y += math.sin(self.heading) * self.speed * dt
        self.beat += dt * (3 + 3.4 * self.speed / self.long)
        # the body is drawn along behind the head
        spine = [(self.x, self.y)]
        for x, y in self.spine[1:]:
            px, py = spine[-1]
            away = math.hypot(x - px, y - py) or 1
            spine.append((px + (x - px) / away * self.gap, py + (y - py) / away * self.gap))
        self.spine = spine

    def curve(self):
        """Points along the back, swaying more towards the tail: (x, y, normal x, normal y)."""
        sway = self.long * (.035 + .045 * min(1, self.speed / self.long / 2))
        bent = []
        for i, (x, y) in enumerate(self.spine):
            a, b = self.spine[max(0, i - 1)], self.spine[min(JOINTS - 1, i + 1)]
            k = i / (JOINTS - 1)
            off = math.sin(self.beat - k * 3.6) * sway * (.12 + 1.5 * k * k)
            bent.append((x - (a[1] - b[1]) / self.gap / 2 * off, y + (a[0] - b[0]) / self.gap / 2 * off))
        out = []
        for i in range(self.steps + 1):
            k = i / self.steps * (JOINTS - 1)
            n = min(JOINTS - 2, int(k))
            (x0, y0), (x1, y1) = bent[n], bent[n + 1]
            dx, dy = x0 - x1, y0 - y1
            far = math.hypot(dx, dy) or 1
            out.append((x0 + (x1 - x0) * (k - n), y0 + (y1 - y0) * (k - n), -dy / far, dx / far))
        return out


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.wide, self.high = w * 2, h * 4
        rng = random.Random(12)
        size = min(self.high * .27, self.wide * .20)
        count = max(4, min(14, round(self.wide * self.high / max(1, size * size) / 2.6)))
        self.fish = [Koi(n, self.wide, self.high, size, rng) for n in range(count)]
        self.size = size
        self.pond, self.ready, self.cover = 0, {}, {}
        self.painting = self.paint_all()
        while 0 not in self.ready:
            next(self.painting)
        self.back = Spread(w, h, self.ready[0])
        self.planes = None
        self.t, self.mouse, self.moved, self.met = None, None, -1e9, False
        self.clicks, self.rings = [], []  # rings: (born, x, y, size, seconds)
        self.next_change = CHANGE

    def paint_all(self):
        for n, pond in enumerate(PONDS):
            water, floating = pond[0](self.wide, self.high)
            cells = []
            for row in paint_rows(lambda x, y: floating.get((x, y)) or water(x, y), self.w, self.h):
                cells += row
                yield
            self.cover[n] = {y * self.wide + x for x, y in floating if 0 <= x < self.wide and 0 <= y < self.high}
            self.ready[n] = cells

    # the mouse ---------------------------------------------------------
    def point(self, x, y):
        self.mouse, self.moved, self.met = (x * 2 + 1, y * 4 + 2), self.t or 0, True

    def click(self, x, y):
        self.clicks.append((x, y))
        self.met = True

    def change_pond(self, x, y, t):
        self.pond = (self.pond + 1) % len(PONDS)
        while self.pond not in self.ready:
            next(self.painting)
        self.back.start(x, y, self.ready[self.pond], self.pond, t, 1.8)
        x, y = x * 2 + 1, y * 4 + 2
        self.rings += [(t + n * .22, x, y, self.high * (.75 - n * .14), 1.9) for n in range(3)]
        for fish in self.fish:  # a splash startles the ones close by
            if math.hypot(fish.x - x, fish.y - y) < self.high * .45:
                fish.scared = t

    def goal(self, fish, t):
        w, h, n = self.wide, self.high, fish.number
        led = self.mouse and t - self.moved < BORED
        if led or not self.met:
            if led:
                x, y = self.mouse
            else:  # nobody there: they follow a wandering point
                x, y = w * (.5 + .34 * math.sin(t * .47)), h * (.5 + .28 * math.sin(t * .8 + 1))
            if t - fish.scared < .9:
                return fish.x * 2 - x, fish.y * 2 - y
            # each has a place in a slowly turning ring, tighter while the mouse moves
            loose = .55 + .45 * smooth((t - self.moved - .6) / 1.5)
            r = self.size * (.22 + .27 * math.sqrt(n)) * loose
            a = n * 2.4 + t * .55
            x, y = x + math.cos(a) * r, y + math.sin(a) * r
        else:
            x = w * (.5 + .46 * math.sin(t * (.11 + .013 * n) + n * 2.1))
            y = h * (.5 + .42 * math.sin(t * (.16 + .011 * n) + n * 1.3))
        edge = self.size * .15
        return max(edge, min(w - edge, x)), max(edge, min(h - edge, y))

    def advance(self, t):
        if self.t is None or t < self.t:
            self.t = t
        gap = min(t - self.t, .25)
        steps = max(1, math.ceil(gap * 40))
        for n in range(1, steps + 1):
            now = t - gap + gap * n / steps
            for fish in self.fish:
                fish.swim(now, gap / steps, *self.goal(fish, now), self.fish, self.wide, self.high)
        self.t = t
        if not self.met and t > self.next_change:
            self.next_change = t + CHANGE
            self.clicks.append((int(self.fish[0].x / 2), int(self.fish[0].y / 4)))
        for x, y in self.clicks:
            self.change_pond(x, y, t)
        self.clicks.clear()
        if t - self.moved < .3 and (not self.rings or t - self.rings[-1][0] > .3):  # the mouse stirs the water
            self.rings.append((t, *self.mouse, self.high * .16, 1.1))
        self.rings = [r for r in self.rings if t - r[0] < r[4]]

    # drawing -----------------------------------------------------------
    def draw_fish(self, fish, dots, shadow, cv, t):
        w, h = self.wide, self.high
        cx, cy = max(0, min(self.w - 1, int(fish.x / 2))), max(0, min(self.h - 1, int(fish.y / 4)))
        pond = self.back.owner[cy * self.w + cx]
        coat, tint = fish.coats[pond], PONDS[pond][1]
        curve, long = fish.curve(), fish.long
        fin = mix(fish.fin, tint, .34)

        def spot(k, side, out, back):
            """A point beside the body: k along it, then out sideways and back."""
            x, y, nx, ny = curve[int(k * fish.steps)]
            return x + (nx * side * out - ny * back) * long, y + (ny * side * out + nx * back) * long

        # which way is back: the normal turned, so check it once
        x, y, nx, ny = curve[fish.steps // 2]
        ahead = curve[fish.steps // 2 - 1]
        flip = 1 if (ahead[0] - x) * ny - (ahead[1] - y) * nx > 0 else -1
        # fins open and close as it swims
        row = .5 + .5 * math.sin(fish.beat * .7)
        shapes = []
        for side in (-1, 1):
            reach = .20 - .05 * row
            shapes.append([spot(.24, side, .08, 0), spot(.24, side, reach, flip * (.06 + .06 * row)),
                           spot(.24, side, reach * .8, flip * (.15 + .04 * row)), spot(.36, side, .07, 0)])
            shapes.append([spot(.60, side, .05, 0), spot(.60, side, .125, flip * .09), spot(.70, side, .04, 0)])
        flick = math.sin(fish.beat - 4.3) * .10
        for side in (-1, 1):
            shapes.append([spot(1, side, .01, 0), spot(1, side, .10 + side * flick, flip * .19),
                           spot(1, side, .035 + side * flick, flip * .13), spot(1, -side, .01, 0)])
        dx, dy = long * .07, long * .13
        for shape in shapes:
            fill(shadow, w, h, [(x + dx, y + dy) for x, y in shape], True)
            fill(dots, w, h, shape, fin)
        for i, (x, y, nx, ny) in enumerate(curve):
            r = width(i / fish.steps) * long
            n, colors = max(1, int(r / .62)), coat[i]
            for s in range(-n, n + 1):
                v = s / n
                px, py = int(x + nx * r * v), int(y + ny * r * v)
                if 0 <= px < w and 0 <= py < h:
                    dots[py * w + px] = colors[int((v + 1) / 2 * (ACROSS - 1) + .5)]
                px, py = int(px + dx), int(py + dy)
                if 0 <= px < w and 0 <= py < h:
                    shadow[py * w + px] = True
        if long > 22:  # a fin along the back, and eyes
            brush(dots, w, h, [(*curve[int(k * fish.steps)][:2], 1) for k in (.34, .45, .58)], scale(coat[len(coat) // 2][4], .78))
            for side in (-1, 1):
                brush(dots, w, h, [(*spot(.085, side, .062, 0), 1)] * 2, (16, 16, 24))

    def draw_rings(self, cv, t):
        for born, x, y, size, lasts in self.rings:
            age = (t - born) / lasts
            if not 0 < age < 1:
                continue
            r = size * (1 - (1 - age) ** 1.6)
            seen = None
            for s in range(n := max(8, int(r * 3.5))):
                a = s / n * math.tau
                cx, cy = int((x + math.cos(a) * r) // 2), int((y + math.sin(a) * r) // 4)
                if (cx, cy) != seen and 0 <= cx < self.w and 0 <= cy < self.h:
                    seen = cx, cy
                    i = cy * self.w + cx
                    light = PONDS[self.back.owner[i]][3]
                    slope = abs(math.cos(a))
                    ch = "-" if slope < .38 else "|" if slope > .92 else "/" if math.cos(a) * math.sin(a) < 0 else "\\"
                    cv.ch[i], cv.fg[i] = ch, mix(cv.bg[i], light, .95 * (1 - age))
                    cv.bg[i] = mix(cv.bg[i], light, .30 * (1 - age))

    def draw_glints(self, cv, t):
        """Light playing on the surface."""
        for n in range(self.w * self.h // 45):
            pace = .22 + .25 * NOISE[n * 3 % 4096]
            turn, k = divmod(t * pace + NOISE[(n * 3 + 1) % 4096], 1)
            place = int(NOISE[(n * 7 + int(turn) * 131) % 4096] * 1e6) + n * 7919
            i = place % (self.w * self.h)
            glow = math.sin(math.pi * k)
            light = PONDS[self.back.owner[i]][3]
            for d in range(int(1 + 3 * glow)):
                if i % self.w + d < self.w:
                    cv.ch[i + d], cv.fg[i + d] = "~-"[(n + d) % 2], mix(cv.bg[i + d], light, .42 * glow)

    def draw(self, cv, t):
        self.advance(t)
        for _ in range(max(1, 480 // self.w)):  # get the other ponds ready, a little at a time
            next(self.painting, None)
        if self.back.step(t) or not self.planes:
            self.planes = [list(p) for p in zip(*self.back.cells)]
        cv.ch[:], cv.fg[:], cv.bg[:] = self.planes
        self.draw_glints(cv, t)

        dots, shadow = {}, {}
        for fish in self.fish:
            self.draw_fish(fish, dots, shadow, cv, t)
        w, owner = self.w, self.back.owner
        shades = {}
        for i in shadow:
            if i not in dots:
                y, x = divmod(i, self.wide)
                cell = (y >> 2) * w + (x >> 1)
                if cell not in shades:
                    shades[cell] = scale(cv.bg[cell], .74)
                dots[i] = shades[cell]
        if any(self.cover.values()):  # lily pads and leaves lie on top
            for i in list(dots):
                y, x = divmod(i, self.wide)
                if i in self.cover[owner[(y >> 2) * w + (x >> 1)]]:
                    del dots[i]
        settle(cv, dots)
        self.draw_rings(cv, t)
