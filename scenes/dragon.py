"""An ink dragon that chases the mouse. Click to flood the paper with a new scene."""
import math
import random

from engine import NOISE, Spread, brush, cloud, fill, luma, mix, paint_rows, scale, settle, smooth

ABOUT = "an ink dragon that chases your mouse; click for a new background"
RECORD = (24, 1)

# Traced in the units of the reference picture, about 1125 wide and 2000 high.
MIDDLE, CENTER, HIGH = 625, 1042, 1860

# How it rests on the paper, from past the tail tip to the skull: (x, y, roll in degrees, in front).
# Roll 0 shows its back; at -90 the belly is on the left of where it is heading.
POSE = [(610, 1900, 0, 0), (665, 1905, 0, 0), (705, 1865, 0, 0), (670, 1815, 0, 0), (590, 1800, 0, 0), (530, 1745, 0, 0),
        (485, 1660, 0, 0), (480, 1570, 0, 0), (540, 1480, 0, 0), (640, 1390, 0, 0), (705, 1310, 0, 0), (695, 1230, 0, 0),
        (630, 1210, 0, 0), (555, 1230, 0, 0), (530, 1180, 0, 0), (480, 1130, 0, 1), (400, 1080, 0, 1), (365, 980, -10, 1),
        (390, 885, -50, 1), (460, 830, -100, 1), (550, 830, -135, 1), (620, 880, -170, 1), (645, 960, -190, 1),
        (655, 1030, -230, 1), (715, 1050, -330, 0), (800, 990, -360, 0), (885, 880, -360, 0), (900, 760, -360, 0),
        (860, 665, -360, 0), (785, 645, -360, 0), (740, 715, -360, 0), (690, 795, -360, 0), (605, 815, -370, 0),
        (522, 765, -420, 0), (515, 690, -445, 0), (560, 605, -450, 0), (635, 520, -450, 0), (690, 450, -450, 0),
        (650, 405, -450, 0), (580, 425, -450, 0)]
TIP = 5  # which of those is the tip of the tail; the hair of the tail lies on the ones before
GIRTH = [(0, 44), (.05, 54), (.14, 62), (.5, 62), (.64, 52), (.72, 40), (.85, 27), (.95, 14), (1, 8)]

SKULL, FACING, JAW = (575, 430), (-.79, .613), (-.613, -.79)
HEAD = [(393, 545), (390, 565), (405, 576), (435, 576), (455, 556), (482, 540), (520, 522), (552, 512), (556, 486),
        (590, 474), (625, 450), (640, 405), (605, 372), (560, 380), (522, 408), (488, 428), (470, 405), (440, 385),
        (437, 430), (420, 462), (419, 492), (402, 516)]
EYE = (474, 498)
HORNS = [[(476, 418, 26), (482, 350, 22), (494, 300, 17), (510, 245, 13), (524, 205, 5)],
         [(494, 300, 15), (530, 248, 12), (582, 182, 4)],
         [(512, 432, 26), (548, 385, 24), (602, 345, 20), (652, 308, 16), (684, 270, 13), (702, 223, 4)],
         [(604, 345, 15), (622, 300, 11), (627, 255, 4)]]
LOCKS = [[(530, 392, 20), (570, 335, 14), (625, 300, 3)], [(560, 380, 24), (640, 330, 18), (735, 352, 3)],
         [(590, 385, 22), (680, 360, 16), (760, 395, 3)], [(560, 505, 12), (610, 500, 8), (640, 470, 2)]]
WHISKER = [(408, 535, 7), (395, 610, 6), (440, 660, 5), (520, 670, 3)]
MANE = [.035, .075, .12, .17, .30, .36, .42, .55, .62]  # where hair grows, along the body

DAY = dict(deep=(0, 40, 158), mid=(34, 96, 196), pale=(104, 156, 222), hair=(10, 42, 96), horn=(9, 12, 34),
           belly=(212, 210, 206), line=(26, 66, 122), scales=(196, 217, 243), eye=(250, 250, 248), wash=(92, 146, 220))
NIGHT = dict(deep=(34, 104, 232), mid=(78, 154, 246), pale=(150, 200, 255), hair=(204, 226, 252), horn=(242, 234, 206),
             belly=(240, 236, 224), line=(44, 88, 160), scales=(226, 241, 255), eye=(255, 210, 90), wash=(60, 120, 214))

FACETS = 64  # the skin is mapped around the body in this many steps
REST = 3.5  # seconds it stays a painting before it takes off by itself
TOUR = 24  # how long it flies when nobody leads it
BORED = 30  # seconds without the mouse moving until it goes back to rest


# backgrounds -----------------------------------------------------------
# Each takes the size in dots (2 across and 4 down per character) and returns a
# function giving the color of a dot.

def noise(x, seed):
    """Smooth 1D noise, for ridges."""
    i = math.floor(x)
    a, b = NOISE[(i * 7 + seed) % 4096], NOISE[(i * 7 + 7 + seed) % 4096]
    return a + (b - a) * smooth(x - i)


def ridge(x, seed):
    return noise(x, seed) * .6 + noise(x * 2.3, seed + 99) * .28 + noise(x * 6, seed + 555) * .12


def mountains(w, h, layers):
    """[(top, height, far color, mist color)] -> the color of the land at a dot, or None for sky."""
    tops = [[h * (top - high * ridge(x / h * 3.2 + n * 9, n * 777)) for x in range(w)]
            for n, (top, high, _, _) in enumerate(layers)]

    def at(x, y):
        for n in range(len(layers) - 1, -1, -1):
            if y >= tops[n][x]:
                k = smooth((y - tops[n][x]) / (h * .24))
                return mix(layers[n][2], layers[n][3], k)
    return at


def paper(w, h):
    unit = h / HIGH
    seals = [(w / 2 + (690 - MIDDLE) * unit * 1.9, h / 2 + (y - CENTER) * unit) for y in (1500, 1610)]
    half = max(4, round(23 * unit) * 2)
    seals = [(sx, round((sy - half) / 4) * 4 + half) for sx, sy in seals]  # line up with the characters
    seals[1] = seals[1][0], max(seals[1][1], seals[0][1] + half * 2 + 4)

    def at(x, y):
        c = scale((246, 245, 242), .93 + .10 * cloud(x * 1.3, y * .8, 9999))
        for n, (sx, sy) in enumerate(seals):
            dx, dy = abs(x + .5 - sx), abs(y + .5 - sy)
            if max(dx, dy) < half and dx + dy < half * 1.75:
                inner = max(dx, dy) < half * .58
                stroke = (int(x - sx + 90) // 2 + int(y - sy + 90) // 2) % 2 if n == 0 else dx + dy < half * .5
                if max(dx, dy) > half * .74 or inner and stroke:
                    return 196, 26, 40
        return c
    return at


def sunrise(w, h):
    land = mountains(w, h, [(.80, .30, (214, 142, 136), (246, 204, 178)), (.92, .30, (176, 98, 112), (238, 178, 160)),
                            (1.05, .28, (104, 54, 84), (190, 116, 124))])
    sx, sy, r = w * .70, h * .36, h * .24

    def at(x, y):
        ground = land(x, y)
        if ground:
            return ground
        far = math.hypot(x - sx, y - sy)
        sky = mix((250, 232, 200), (247, 188, 158), smooth(y / h * 1.2))
        if far < r:
            return mix((226, 58, 44), (240, 112, 70), smooth((y - sy + r) / r / 2))
        band = smooth((cloud(x * .5, y * 1.7, 9999) - .52) * 7)
        return mix(mix(sky, (255, 214, 160), max(0, 1 - (far - r) / r) * .7), (255, 243, 224), band * .55)
    return at


def moonlight(w, h):
    land = mountains(w, h, [(.90, .20, (24, 34, 72), (44, 58, 104)), (1.03, .22, (10, 15, 38), (22, 30, 64))])
    mx, my, r = w * .24, h * .30, h * .17

    def at(x, y):
        ground = land(x, y)
        if ground:
            return ground
        far = math.hypot(x - mx, y - my)
        sky = mix((10, 13, 38), (38, 48, 98), smooth(y / h))
        if far < r:
            return scale((248, 240, 208), 1 - .22 * smooth((cloud(x * 2 + 40, y * 2, 9999) - .42) * 6))
        glow = max(0, 1 - (far - r) / (r * 2.4)) ** 2
        band = smooth((cloud(x * .45, y * 1.5 + 70, 9999) - .53) * 7)
        return mix(mix(sky, (190, 196, 214), glow * .5), (74, 84, 138), band * .5)
    return at


def bamboo(w, h):
    rng = random.Random(8)
    stalks = [[None] * w for _ in range(1)][0]
    for depth in (0, 1, 2):  # far ones first
        thick = (max(2, h * .012), max(2, h * .022), max(3, h * .038))[depth]
        tint = ((176, 204, 170), (126, 172, 124), (72, 124, 84))[depth]
        for _ in range(round(w / h * (7, 5, 3)[depth]) + 1):
            x0, start, joint = rng.random() * w, rng.random(), h * (.13, .18, .25)[depth]
            for x in range(max(0, int(x0)), min(w, int(x0 + thick) + 1)):
                stalks[x] = tint, (x - x0) / thick, start, joint
    leaves = {}
    for _ in range(round(w * h / 420)):  # sprays of narrow leaves from the top
        x, y = rng.random() * w, rng.random() ** 2.2 * h * .7
        a, long = rng.uniform(.5, 2.6), h * rng.uniform(.05, .11)
        tint = mix((58, 112, 74), (158, 192, 142), rng.random())
        for s in range(int(long * 1.4)):
            k = s / (long * 1.4)
            for side in range(-1, 2) if .15 < k < .7 else (0,):
                leaves[int(x + math.cos(a) * k * long + side * .6), int(y + math.sin(a) * k * long)] = tint

    def at(x, y):
        fog = mix((226, 236, 208), (198, 220, 190), cloud(x * .6, y, 9999))
        c = leaves.get((x, y))
        if c is None and stalks[x]:
            tint, across, start, joint = stalks[x]
            c = scale(tint, 1.16 - .34 * across)
            if (y / joint + start) % 1 < 1.6 / joint:
                c = scale(tint, .66)
        if c is None:
            return fog
        return mix(c, fog, .12 + .75 * smooth((y / h - .45) * 1.7))  # mist rises from the ground
    return at


def waves(w, h):
    """Seigaiha: overlapping rows of concentric waves."""
    r = max(9, h / 8.5)

    def at(x, y):
        found = None
        # rows further down lie in front
        for row in range(int(y / (r / 2)) + 3, int(y / (r / 2)) - 1, -1):
            cy = row * r / 2
            cx = (math.floor(x / (2 * r) - row % 2 / 2 + .5) + row % 2 / 2) * 2 * r
            far = math.hypot(x + .5 - cx, y + .5 - cy) / r
            if far <= 1 and y <= cy:
                found = far
                break
        base = mix((10, 58, 76), (6, 28, 50), y / h)
        if found is None:
            return base
        light = found > .86 or .52 < found < .66 or found < .22
        return mix(base, (84, 172, 172), (.46 if light else .08) * (.7 + .5 * cloud(x * .4, y * .4, 9999)))
    return at


# (painter, dragon colors, what drifts in the air, its characters)
VIEWS = [(paper, DAY, None, ""), (sunrise, DAY, (255, 250, 236), "~v~-"), (moonlight, NIGHT, (236, 236, 214), ".+*+"),
         (bamboo, DAY, (52, 112, 66), "/,\\'"), (waves, NIGHT, (206, 238, 232), ".o°o")]


# geometry --------------------------------------------------------------
def spline(points, step):
    """A smooth curve through the points, sampled evenly. Works for any number of values."""
    fine = []
    for i in range(len(points) - 1):
        ps = [points[max(0, min(len(points) - 1, i + k))] for k in (-1, 0, 1, 2)]
        n = max(2, int(math.dist(ps[1][:2], ps[2][:2]) / step * 3))
        for s in range(n):
            k = s / n
            fine.append(tuple(.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k * k
                                    + (3 * b - a - 3 * c + d) * k ** 3) for a, b, c, d in zip(*ps)))
    fine.append(points[-1])
    out, gone = [fine[0]], 0
    for a, b in zip(fine, fine[1:]):
        gone += math.dist(a[:2], b[:2])
        if gone >= step:
            gone -= step
            out.append(b)
    return out


def girth(k):
    for (a, ra), (b, rb) in zip(GIRTH, GIRTH[1:]):
        if k <= b:
            return ra + (rb - ra) * (k - a) / (b - a)
    return GIRTH[-1][1]


def local(p):
    """A point of the traced head as (forward, towards the jaw, ...) from the skull."""
    x, y = p[0] - SKULL[0], p[1] - SKULL[1]
    return (x * FACING[0] + y * FACING[1], -(x * JAW[0] + y * JAW[1])) + tuple(p[2:])


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.unit = min(h * 4 / HIGH, w * 2 / 1000)  # dots per traced unit
        self.step = .8  # dots between samples of the body
        pose = [(w + (x - MIDDLE) * self.unit, h * 2 + (y - CENTER) * self.unit, math.radians(roll), front)
                for x, y, roll, front in POSE]
        self.pose = spline(pose, self.step)
        tip = min(range(len(self.pose)), key=lambda i: math.dist(self.pose[i][:2], pose[TIP][:2]))
        self.length = len(self.pose) - tip
        # `trail` is where the skull has been, newest first: (x, y, roll, in front)
        self.trail = self.pose[::-1]
        self.x, self.y, self.roll, _ = self.trail[0]
        self.heading = math.atan2(FACING[1], FACING[0])
        self.side = -1  # which side the belly is on
        self.speed = self.over = 0
        self.t = None
        self.mood, self.since, self.route = "rest", 0, []
        self.mouse, self.moved, self.met = None, -1e9, False
        self.flourish = 1  # how much it loops around its goal instead of racing there
        self.dash = -1e9
        self.clicks, self.next_change = [], REST + 5
        self.puffs, self.drops = [], []
        self.view = 0
        self.ready = {0: [c for row in paint_rows(VIEWS[0][0](w * 2, h * 4), w, h) for c in row]}
        self.painting = self.paint_rest()
        self.back = Spread(w, h, self.ready[0])
        self.planes = None
        self.skins = [self.make_skin(DAY), self.make_skin(NIGHT)]
        self.palettes = [DAY, NIGHT]
        self.head = [local(p) for p in HEAD]
        self.eye = local(EYE)
        self.horns, self.locks = ([[local(p) for p in s] for s in group] for group in (HORNS, LOCKS))
        self.whisker = [local(p) for p in WHISKER]

    def paint_rest(self):
        for view in range(1, len(VIEWS)):
            cells = []
            for row in paint_rows(VIEWS[view][0](self.w * 2, self.h * 4), self.w, self.h):
                cells += row
                yield
            self.ready[view] = cells

    # the mouse ---------------------------------------------------------
    def point(self, x, y):
        self.mouse, self.moved, self.met = (x * 2 + 1, y * 4 + 2), self.t or 0, True

    def click(self, x, y):
        self.met = True
        self.clicks.append((x, y))

    def change_view(self, x, y, t):
        self.view = (self.view + 1) % len(VIEWS)
        while self.view not in self.ready:
            next(self.painting)
        self.back.start(x, y, self.ready[self.view], self.view, t)
        self.dash = t
        rng = random.Random(int(t * 1000))
        for _ in range(14):  # splashes
            a, fast = rng.uniform(0, math.tau), rng.uniform(.15, .75) * self.h * 4
            self.drops.append((t, x * 2 + 1, y * 4 + 2, math.cos(a) * fast, math.sin(a) * fast - self.h * .8))

    # skin --------------------------------------------------------------
    def make_skin(self, ink):
        """Colors for every point of the body: skin[along][around], 0 being the middle of the back."""
        skin = []
        self.radii = []
        px = 1 / self.unit
        for i in range(self.length):
            k, s = i / self.length, i * self.step
            r = max(1.0, girth(k) * self.unit * 1.05)
            self.radii.append(r)
            scaled = smooth((noise(k * 11, 40) - .38) * 8) if r > 3 else 0
            tuft = smooth((k - .93) / .07)
            row = []
            size = max(3.6, 34 * self.unit)
            for f in range(FACETS):
                a = (f + FACETS / 2) % FACETS - FACETS / 2  # -32..31
                around = abs(a) / (FACETS / 2)  # 0 on the back, 1 under the belly
                if around > .54 and k < .66:
                    off = (1 - around) / .46  # belly plates, their edges bowed towards the tail
                    plate = max(4.5, 62 * self.unit)
                    if (s - off * off * plate * .5) % plate < 1.1 or off > .9:
                        row.append(ink["line"])
                    else:
                        shade = .84 + .16 * ((s - off * off * plate * .5) % plate) / plate
                        row.append(scale(ink["belly"], shade))
                    continue
                n = cloud(s * px * .10 + 7, abs(a) * .55, 9999)
                c = mix(ink["deep"], ink["mid"], smooth((n - .28) * 3.6))
                c = mix(c, ink["pale"], smooth((n - .52) * 5) * .9)
                c = mix(c, ink["deep"], .55 * smooth(1 - k / .06))
                if scaled > .5 and around < .5:
                    across = a / FACETS * math.tau * r / size
                    line = math.floor(s / size)
                    d = (across + line % 2 / 2) % 1 - .5
                    if abs(s / size - line - (.95 - 2.6 * d * d)) < .15:
                        c = mix(c, ink["scales"], .75)
                row.append(mix(c, ink["hair"], tuft))
            skin.append(row)
        return skin

    # flying ------------------------------------------------------------
    def goal(self, t):
        """Where it wants to be. Around the mouse it loops instead of stopping dead."""
        w, h = self.w * 2, self.h * 4
        wide = min(w, h * 1.6)
        if self.mouse and self.met:
            x, y = self.mouse
            loop = .05 + .09 * smooth((t - self.moved - .8) / 2)  # straight at a moving mouse, looser once it rests
        else:
            x = w * (.5 + .36 * math.sin(t * .43 + 2))
            y = h * (.5 + .24 * math.sin(t * .71 + 1))
            loop = .12
        far = math.hypot(x - self.x, y - self.y)
        near = 1 - smooth((far - h * .25) / (h * .5))
        self.flourish += (near - self.flourish) * .02
        reach = wide * loop * self.flourish
        x += math.sin(t * 1.15) * reach
        y += math.sin(t * 1.9 + .6) * reach * .62
        edge = h * .15
        return max(edge, min(w - edge, x)), max(edge, min(h - edge, y))

    def go_home(self):
        """Plan a way back into the resting pose: one bend, then along the painting."""
        x1, y1, *_ = self.pose[0]
        x2, y2, *_ = self.pose[6]
        far = math.dist((self.x, self.y), (x1, y1))
        pull = max(far, self.h * 1.2) * .5
        a = math.atan2(y2 - y1, x2 - x1)
        p = [(self.x, self.y), (self.x + math.cos(self.heading) * pull, self.y + math.sin(self.heading) * pull),
             (x1 - math.cos(a) * pull, y1 - math.sin(a) * pull), (x1, y1)]
        bend = []
        for i in range(41):
            k = i / 40
            q = [(1 - k) ** 3, 3 * k * (1 - k) ** 2, 3 * k * k * (1 - k), k ** 3]
            bend.append((sum(c * v[0] for c, v in zip(q, p)), sum(c * v[1] for c, v in zip(q, p)),
                         self.roll * (1 - smooth(k)), 0))
        self.route = (spline(bend, self.step) + self.pose)[::-1]  # popped from the end

    def push(self, x, y, roll, front=0):
        self.trail.insert(0, (x, y, roll, front))
        self.x, self.y = x, y

    def fly(self, t, dt):
        mouse_active = t - self.moved < BORED
        if self.mood == "rest":
            if mouse_active or not self.met and t - self.since > REST:
                self.mood, self.since = "fly", t
                self.roll = math.remainder(self.roll, math.tau)
                self.speed = 0
            else:
                return
        if self.mood == "home" and mouse_active and self.moved > self.since:
            self.mood, self.since, self.route = "fly", t, []
            self.roll = math.remainder(self.roll, math.tau)
        if self.mood == "fly" and t - self.since > (0 if self.met else TOUR) and not mouse_active:
            self.mood, self.since = "home", t
            self.go_home()

        quick = self.h * 4
        if self.mood == "home":
            self.speed += (quick * .6 - self.speed) * min(1, dt * 2)
            left = len(self.route) * self.step
            self.over += min(self.speed, left * 1.6 + 6) * dt
            while self.over >= self.step and self.route:
                self.over -= self.step
                x, y, self.roll, front = self.route.pop()
                self.heading = math.atan2(y - self.y, x - self.x)
                self.push(x, y, self.roll, front)
            if not self.route:
                self.mood, self.since, self.over = "rest", t, 0
                self.trail = self.pose[::-1]
                self.x, self.y, self.roll, _ = self.trail[0]
                self.heading = math.atan2(FACING[1], FACING[0])
                self.side = -1
            return
        gx, gy = self.goal(t)
        far = math.hypot(gx - self.x, gy - self.y)
        wanted = quick * (.42 + .75 * min(1, far / quick)) + quick * .5 * math.exp(-max(0, t - self.dash) * 1.5)
        self.speed += (wanted - self.speed) * min(1, dt * 2.5)
        turn = math.remainder(math.atan2(gy - self.y, gx - self.x) + .35 * math.sin(t * 3.4) - self.heading, math.tau)
        tight = self.speed / (200 * self.unit)  # the sharpest bend its body can take
        self.heading += max(-tight, min(tight, turn * 4)) * dt
        # keep the belly down: roll over when it turns around
        c = math.cos(self.heading)
        if c * self.side < -.3:
            self.side = -self.side
        self.roll += (self.side * math.pi / 2 - self.roll) * min(1, dt * 4.5)
        self.over += self.speed * dt
        while self.over >= self.step:
            self.over -= self.step
            self.push(self.x + math.cos(self.heading) * self.step, self.y + math.sin(self.heading) * self.step, self.roll)

    def advance(self, t):
        if self.t is None or t < self.t:
            self.t = self.since = t
        gap = min(t - self.t, .25)
        now = t - gap
        for n in range(1, (steps := max(1, math.ceil(gap * 60))) + 1):
            self.fly(now + gap * n / steps, gap / steps)
        self.t = t
        del self.trail[len(self.pose) + 200:]
        if not self.met and self.mood == "fly" and t > self.next_change:  # nobody there: change by itself
            self.next_change = t + 6
            self.clicks.append((int(self.x / 2), int(self.y / 4)))
        for x, y in self.clicks:
            self.change_view(x, y, t)
        self.clicks.clear()
        if self.mood != "rest" and (not self.puffs or t - self.puffs[-1][0] > .28):
            spot = self.trail[int(self.length * (.10 + .5 * NOISE[int(t * 50) % 4096]))]
            self.puffs.append((t, spot[0], spot[1], int(t * 97) % 4096))
        self.puffs = [p for p in self.puffs if t - p[0] < 2.6]
        self.drops = [d for d in self.drops if t - d[0] < 1.1]

    # drawing the dragon ------------------------------------------------
    def ink_at(self, x, y):
        """0 or 1: which colors it has here. They follow the background as it changes."""
        x, y = max(0, min(self.w - 1, int(x / 2))), max(0, min(self.h - 1, int(y / 4)))
        return 0 if VIEWS[self.back.owner[y * self.w + x]][1] is DAY else 1

    def stroke(self, dots, points, color):
        brush(dots, self.w * 2, self.h * 4, points, color)

    def draw_dragon(self, t):
        """Return {dot: color}. Later parts lie over earlier ones."""
        w, h, n = self.w * 2, self.h * 4, self.length
        dots, trail = {}, self.trail
        count = min(len(trail), len(self.pose))
        # a slow ripple runs down the body, so it never quite holds still
        xs, ys = [], []
        for i in range(count):
            a, b = trail[max(0, i - 3)], trail[min(count - 1, i + 3)]
            dx, dy = a[0] - b[0], a[1] - b[1]
            far = math.hypot(dx, dy) or 1
            swell = math.sin(i / n * 13 - t * 2.6) * 13 * self.unit * smooth(i / n * 3)
            xs.append(trail[i][0] - dy / far * swell)
            ys.append(trail[i][1] + dx / far * swell)

        def normal(i):
            a, b = max(0, i - 3), min(count - 1, i + 3)
            dx, dy = xs[a] - xs[b], ys[a] - ys[b]
            far = math.hypot(dx, dy) or 1
            return -dy / far, dx / far

        # the brush at the end of the tail
        hair = count - n
        for lock in range(-4, 5):
            points = []
            for s in range(0, 11):
                k = s / 10
                i = min(count - 1, n - 4 + int(k * hair * (1 - .09 * ((lock * 3) % 5)) * 1.0))
                nx, ny = normal(i)
                off = lock * self.unit * (2 + 13 * math.sin(k * 2.7) ** 2) + math.sin(t * 3 - k * 4 + lock) * k * 14 * self.unit
                points.append((xs[i] + nx * off, ys[i] + ny * off, max(.8, 15 * self.unit * math.sin(.35 + k * 2.7))))
            ink = self.palettes[self.ink_at(*points[5][:2])]
            self.stroke(dots, points, mix(ink["hair"], ink["mid"], .22 * (lock % 2)))

        tufts = {int(k * n): number for number, k in enumerate(MANE)}
        full = FACETS / math.tau
        # where it rests, one coil lies over a part nearer to the head
        for i in sorted(range(n - 1, -1, -1), key=lambda i: trail[i][3] > .5):
            x, y, r = xs[i], ys[i], self.radii[i]
            if -r <= x < w + r and -r <= y < h + r:
                which = self.ink_at(x, y)
                row, edge = self.skins[which][i], self.palettes[which]["hair"]
                nx, ny = normal(i)
                turn = trail[i][2] * full
                steps = max(1, int(r / .62))
                for s in range(-steps, steps + 1):
                    v = s / steps
                    px, py = int(x + nx * r * v), int(y + ny * r * v)
                    if 0 <= px < w and 0 <= py < h:
                        c = row[int(math.asin(v) * full + turn) % FACETS]
                        dots[py * w + px] = mix(c, edge, .45) if abs(s) == steps and r > 2 else c
            if i in tufts:
                self.draw_tuft(dots, i, tufts[i], xs, ys, normal(i), t)
        self.draw_head(dots, xs[0], ys[0], t)
        return dots

    def draw_tuft(self, dots, i, number, xs, ys, across, t):
        """A few loose strokes of mane, swept back from the ridge of the body."""
        lean = math.sin(self.trail[i][2])  # towards the belly
        (nx, ny), r = across, self.radii[i]
        bx, by = -ny, nx  # towards the tail
        if xs[min(i + 4, len(xs) - 1)] * bx + ys[min(i + 4, len(ys) - 1)] * by < xs[i] * bx + ys[i] * by:
            bx, by = -bx, -by
        ink = self.palettes[self.ink_at(xs[i], ys[i])]
        big = self.unit * (.8 + .5 * NOISE[number * 31])
        for hair in range(4):
            along, out = (60 + 34 * hair) * big, (66 - 12 * hair) * big
            sway = math.sin(t * 3.1 + number * 1.7 + hair * .8) * 12 * big
            points = []
            for k in (0, .35, .7, 1):
                o = -lean * (r * .72 + out * math.sin(k * 1.9)) + sway * k * (1 if lean < 0 else -1)
                b = along * k + hair * 7 * big
                points.append((xs[i] + nx * o + bx * b, ys[i] + ny * o + by * b, max(1, (20 - 18 * k) * big)))
            self.stroke(dots, points, mix(ink["hair"], ink["deep"], .3 * (hair % 2)))

    def draw_head(self, dots, x, y, t):
        size = self.unit * 1.22
        fx, fy = math.cos(self.heading), math.sin(self.heading)
        lean = math.sin(self.roll)
        lean = math.copysign(max(.8, abs(lean)), lean)
        jx, jy = -fy * lean, fx * lean  # towards the jaw
        ink = self.palettes[self.ink_at(x + fx * 60 * size, y + fy * 60 * size)]
        flow = math.sin(t * 2.9)

        def place(p, sway=0):
            f, j = p[0] * size, (p[1] + sway) * size
            return (x + fx * f + jx * j, y + fy * f + jy * j) + tuple(max(1, v * size) for v in p[2:])

        for n, lock in enumerate(self.locks):
            c = mix(ink["hair"], ink["mid"], .25 * (n % 2))
            self.stroke(dots, [place(p, k * 7 * math.sin(t * 3 + n + k)) for k, p in enumerate(lock)], c)

        def shade(px, py):
            f = ((px - x) * fx + (py - y) * fy) / size  # palest where it meets the neck
            return mix(ink["mid"], ink["deep"], smooth((f + 40) / 110))

        fill(dots, self.w * 2, self.h * 4, [place(p) for p in self.head], shade)
        self.stroke(dots, [place(p, k * 5 * flow) for k, p in enumerate(self.whisker)], ink["hair"])
        for horn in self.horns:
            self.stroke(dots, [place(p) for p in horn], ink["horn"])
        if math.sin(t * .9) > -.995:  # now and then it blinks
            self.gaze = place(self.eye)[:2], ink
        else:
            self.gaze = None

    # drawing -----------------------------------------------------------
    def draw_air(self, cv, t):
        """What drifts about in each background, only where that one is showing."""
        for n in range(self.w * self.h // 170):
            a, b, c = NOISE[n * 3 % 4096], NOISE[(n * 3 + 1) % 4096], NOISE[(n * 3 + 2) % 4096]
            view = 1 + n % (len(VIEWS) - 1)
            _, _, color, chars = VIEWS[view]
            x, y, glow = a * self.w, b * self.h, .8
            if view == 1:  # a few distant birds
                if n % 3:
                    continue
                x, y = (x + t * (1 + c)) % self.w, y * .5 + math.sin(t * .6 + n)
            elif view == 2:  # stars
                y, glow = y * .72, .25 + .75 * (.5 + .5 * math.sin(t * (1 + c) + n))
            elif view == 3:  # falling leaves
                y = (y + t * (1 + c * 1.6)) % self.h
                x += math.sin(t * .9 + n) * 3
            else:  # bubbles
                y = (y - t * (.8 + c * 1.5)) % self.h
                x += math.sin(t * 1.4 + n) * 1.2
            x, y = int(x), int(y)
            if 0 <= x < self.w and 0 <= y < self.h:
                i = y * self.w + x
                if self.back.owner[i] == view and not (view == 2 and luma(cv.bg[i]) > 90):
                    cv.ch[i] = chars[int(t * (0 if view == 2 else 2) + n) % 4]
                    cv.fg[i] = mix(cv.bg[i], color, glow)

    def draw_puffs(self, cv, t):
        """Watery blots of ink the dragon leaves behind."""
        blots = [((t - born) / 2.6, x, y, seed, (30 + 95 * smooth((t - born) / 1.5)) * self.unit * 1.2)
                 for born, x, y, seed in self.puffs]
        if self.mood == "rest":  # the ones on the painting itself
            k = smooth((t - self.since) / 1.5)
            blots += [(1 - .55 * k, self.w + (x - MIDDLE) * self.unit, self.h * 2 + (y - CENTER) * self.unit, x, r * self.unit)
                      for x, y, r in ((750, 390, 130), (930, 730, 130), (930, 870, 120), (500, 1010, 90), (650, 1320, 80))]
        for age, bx, by, seed, r in blots:
            for y in range(max(0, int((by - r) / 4)), min(self.h, int((by + r) / 4) + 1)):
                for x in range(max(0, int((bx - r) / 2)), min(self.w, int((bx + r) / 2) + 1)):
                    far = math.hypot(x * 2 + 1 - bx, y * 4 + 2 - by) / r
                    n = NOISE[(x * 37 + y * 101 + seed) % 4096]
                    k = (1 - far * (.75 + .5 * n)) * 2.2
                    if k > 0:
                        i = y * self.w + x
                        wash = VIEWS[self.back.owner[i]][1]["wash"]
                        k = min(.62, k) * (1 - age) ** 1.2
                        cv.bg[i], cv.fg[i] = mix(cv.bg[i], wash, k), mix(cv.fg[i], wash, k)
                        if n > .93:
                            cv.ch[i], cv.fg[i] = "o*.,"[int(n * 400) % 4], mix(cv.bg[i], wash, .5 + .5 * k)

    def draw(self, cv, t):
        self.advance(t)
        for _ in range(3):  # get the next backgrounds ready, a little at a time
            next(self.painting, None)
        edge = self.back.step(t)
        if edge or not self.planes:
            self.planes = [list(p) for p in zip(*self.back.cells)]
        cv.ch[:], cv.fg[:], cv.bg[:] = self.planes
        self.draw_air(cv, t)
        self.draw_puffs(cv, t)
        for i in edge:  # wet ink along the front
            wash = VIEWS[self.back.owner[i]][1]["deep"]
            cv.ch[i], cv.fg[i], cv.bg[i] = "~*o%"[i * 7 % 4], mix(cv.bg[i], wash, .9), mix(cv.bg[i], wash, .55)

        dots = self.draw_dragon(t)
        for born, x, y, vx, vy in self.drops:
            age = t - born
            wash = self.palettes[self.ink_at(x, y)]["deep"]
            px, py = x + vx * age, y + vy * age + self.h * 3 * age * age
            self.stroke(dots, [(px, py, 3.4 * (1 - age / 1.1) + .6)] * 2, wash)
        settle(cv, dots)
        if self.gaze:  # one bright character, or it would be lost
            (x, y), ink = self.gaze
            cv.put(int(x / 2), int(y / 4), "-", ink["deep"], ink["eye"])
