"""A steel ball spinning between two hands that never quite reach it."""
import math

from engine import GLYPH_FOR_MASK, NOISE, Mask, average, line_cells, luma, mix, scale, smooth, two_tone

ABOUT = "a spinning steel ball, forever out of reach"
RECORD = (12, 1)

# The ball -------------------------------------------------------------------
# Plates sit where a cube's faces, corners and edges would be: six hexagons,
# eight domes and twelve grooved rails. The spin axis is tilted against them,
# so no two moments of a turn look alike.
LON, LAT = 360, 180
PLAIN, RIDGE, INK = 0, 1, 2

TONES = [  # polished steel: hard bands of reflection, from shadow to glare
    (-1.0, (2, 7, 3)), (-.66, (10, 44, 14)), (-.48, (3, 11, 5)), (-.24, (10, 48, 14)), (-.06, (18, 72, 18)),
    (.10, (4, 16, 6)), (.17, (34, 106, 22)), (.36, (62, 152, 26)), (.52, (104, 190, 34)), (.66, (170, 220, 58)),
    (.78, (226, 240, 112)), (.90, (252, 255, 226)),
]
STEPS = 400


def _tone_table():
    table = []
    for i in range(STEPS + 1):
        q = i / STEPS * 2 - 1
        k = max(n for n, (at, _) in enumerate(TONES) if at <= q)
        at, color = TONES[k]
        if k + 1 < len(TONES):  # soft within a band, hard at its edge
            end, after = TONES[k + 1]
            color = mix(color, after, .35 * (q - at) / (end - at))
        table.append(color)
    return table


SHINE = {PLAIN: _tone_table()}
SHINE[RIDGE] = [mix(c, (190, 236, 96), .30) for c in SHINE[PLAIN]]
SHINE[INK] = [scale(c, .10) for c in SHINE[PLAIN]]


def unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1
    return tuple(c / n for c in v)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def surface(p, line):
    """Return (kind, normal) of the ball's surface in direction p.

    line is the width of an engraved line in degrees. When lines have to be
    wide (a small ball), the double ones become single.
    """
    simple = line > 3.6
    big = max(range(3), key=lambda i: abs(p[i]))
    side = 1 if p[big] > 0 else -1
    plate = tuple(side if i == big else 0 for i in range(3))
    # hexagonal plate: how far out we are, in degrees from its middle to its edge
    u, v = p[(big + 1) % 3] / abs(p[big]), p[(big + 2) % 3] / abs(p[big])
    a = math.radians(14)
    u, v = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
    out = math.degrees(math.atan(max(abs(u), abs(u) * .5 + abs(v) * .866)))
    if out < 30:
        if out > 30 - line:
            return INK, p
        if simple:
            return PLAIN, unit(mix(p, plate, .45))
        if out > 25.5 - line * .5:
            return RIDGE, p
        if out > 25.5 - line * 1.4:
            return INK, p
        if out > 16:  # bevel sloping down from the raised middle
            return PLAIN, unit(tuple(c + .8 * (c - q) for c, q in zip(p, plate)))
        return PLAIN, unit(mix(p, plate, .45))

    corner = unit(tuple(1 if c > 0 else -1 for c in p))
    apart = math.degrees(math.acos(min(1, dot(p, corner))))
    if apart < 17:
        if apart > 17 - line:
            return INK, p
        return PLAIN, unit(tuple(c + 1.3 * (c - q) for c, q in zip(p, corner)))  # bulging dome

    # rail between two domes, crossing the gap between two hexagons
    small = min(range(3), key=lambda i: abs(p[i]))
    first, second = [i for i in range(3) if i != small]
    off = math.degrees(math.asin(min(1, abs(abs(p[first]) - abs(p[second])) / 1.4142)))
    along = math.degrees(math.asin(min(1, abs(p[small]))))
    if simple:
        return (INK if along < 17 and off < line * .55 else PLAIN), p
    core = 1.2 + line * .35
    if along < 17 and off < core + line * .8:
        return (RIDGE if off < core else INK), p
    return PLAIN, p


def make_texture(line):
    """Surface kind and normal over longitude and latitude about the spin axis."""
    axis = unit((.62, .48, .35))
    east = unit(cross(axis, (0, 0, 1)))
    north = cross(axis, east)
    rows = []
    for j in range(LAT):
        lat = (j + .5) / LAT * math.pi - math.pi / 2
        up, ring = math.sin(lat), math.cos(lat)
        row = []
        for i in range(LON):
            lon = i / LON * math.tau
            x, y = ring * math.cos(lon), ring * math.sin(lon)
            kind, n = surface(tuple(x * e + y * m + up * a for e, m, a in zip(east, north, axis)), line)
            row.append((SHINE[kind], dot(n, east), dot(n, north), dot(n, axis)))
        rows += row
    return rows


# The hands ------------------------------------------------------------------
# One hand, coming down from the upper right. The other is the same hand turned
# half way round. Each part is an outline, its base tone and shaded patches.
BLACK, DARK, GREY, PALE, WHITE = 1, 2, 3, 4, 5
INKS = {BLACK: (24, 24, 30), DARK: (66, 70, 86), GREY: (136, 142, 160), PALE: (204, 207, 216), WHITE: (250, 250, 252)}

PINKY = ((830, 590), [(812, 555), (812, 600), (795, 650), (785, 700), (785, 740), (795, 755), (810, 752), (815, 715),
                      (835, 690), (855, 640), (880, 600)], BLACK,
         [(GREY, [(808, 690), (845, 635), (840, 678), (816, 712), (802, 742)])])
RING = ((862, 640), [(850, 620), (835, 700), (815, 770), (795, 812), (797, 855), (815, 877), (835, 877), (842, 855),
                     (848, 815), (872, 775), (886, 740), (890, 620)], DARK,
        [(PALE, [(843, 728), (876, 706), (870, 760), (848, 795), (826, 800), (832, 768)]),
         (GREY, [(815, 822), (842, 812), (836, 856), (816, 850)])])
MIDDLE = ((905, 650), [(876, 620), (878, 740), (885, 790), (885, 860), (890, 900), (910, 945), (930, 958), (968, 958),
                       (967, 935), (945, 900), (942, 840), (948, 770), (955, 735), (930, 640)], DARK,
          [(BLACK, [(876, 620), (878, 740), (888, 790), (915, 745), (945, 725), (930, 650)]),
           (PALE, [(905, 788), (940, 766), (936, 850), (922, 892), (904, 910), (900, 850)]),
           (GREY, [(925, 905), (946, 908), (964, 938), (940, 948)])])
PALM = ((880, 300), [(1150, -1100), (960, -420), (843, 0), (822, 75), (805, 140), (775, 205), (748, 245), (715, 262),
                     (690, 300), (663, 355), (655, 375), (672, 462), (750, 480), (782, 498), (808, 525), (815, 560),
                     (840, 610), (900, 650), (958, 595), (968, 545), (968, 500), (952, 478), (942, 400), (932, 330),
                     (932, 280), (945, 240), (970, 195), (972, 150), (985, 100), (1005, 50), (1027, 0), (1200, -400),
                     (1440, -1100)], PALE,
        [(DARK, [(1150, -1100), (960, -420), (843, 0), (822, 75), (805, 140), (775, 205), (800, 195), (832, 150),
                 (846, 95), (858, 0), (985, -420), (1190, -1100)]),
         (GREY, [(800, 195), (832, 150), (872, 140), (866, 200), (800, 270), (745, 322), (720, 290)]),
         (DARK, [(800, 195), (750, 245), (715, 265), (690, 300), (663, 355), (695, 345), (745, 318), (790, 272), (815, 225)]),
         (WHITE, [(1230, -1100), (1040, -420), (900, 0), (885, 120), (880, 165), (892, 182), (955, 118), (975, 50),
                  (990, 0), (1140, -420), (1350, -1100)]),
         (DARK, [(955, 118), (900, 165), (880, 200), (868, 250), (850, 280), (815, 305), (825, 340), (860, 360),
                 (876, 400), (880, 470), (830, 505), (900, 600), (958, 595), (930, 540), (918, 470), (912, 380),
                 (915, 300), (930, 240), (955, 170)]),
         (BLACK, [(925, 290), (914, 380), (920, 460), (935, 540), (957, 590), (968, 545), (968, 500), (950, 478),
                  (942, 400), (932, 330)]),
         (WHITE, [(745, 335), (700, 372), (722, 405), (662, 440), (672, 460), (750, 450), (795, 462), (808, 505),
                  (808, 430), (790, 411), (745, 411)]),
         (DARK, [(680, 463), (740, 456), (780, 458), (800, 482), (808, 525), (782, 498), (750, 480)])])
INDEX = ((890, 575), [(812, 515), (815, 545), (848, 590), (885, 615), (905, 660), (925, 700), (950, 745), (975, 790),
                      (995, 845), (1020, 890), (1045, 910), (1075, 912), (1073, 880), (1060, 850), (1045, 820),
                      (1035, 770), (1018, 725), (1010, 670), (990, 635), (958, 590), (930, 540), (880, 500)], PALE,
         [(DARK, [(872, 500), (930, 540), (958, 590), (1010, 670), (1018, 725), (1045, 820), (1073, 880), (1050, 884),
                  (1015, 822), (985, 745), (970, 685), (930, 610), (880, 552)]),
          (GREY, [(890, 560), (930, 610), (970, 685), (960, 700), (925, 640), (898, 600)]),
          (WHITE, [(812, 518), (848, 590), (885, 612), (930, 705), (962, 752), (952, 715), (925, 660), (896, 598),
                   (850, 565), (822, 520)])])
THUMB = ((735, 410), [(745, 345), (690, 350), (655, 366), (615, 392), (560, 407), (525, 415), (495, 430), (433, 427),
                      (433, 450), (455, 475), (495, 500), (540, 504), (553, 492), (610, 480), (672, 462), (720, 464),
                      (765, 452), (770, 400)], WHITE,
         [(DARK, [(433, 427), (495, 430), (525, 415), (615, 392), (662, 364), (690, 362), (655, 395), (602, 405),
                  (576, 450), (540, 468), (490, 455), (450, 442)]),
          (GREY, [(450, 446), (490, 458), (540, 470), (550, 488), (500, 482)]),
          (DARK, [(615, 426), (650, 405), (722, 384), (716, 410), (650, 436)]),
          (GREY, [(702, 448), (718, 425), (742, 414), (738, 432), (715, 450)])])
HAND = [PINKY, RING, MIDDLE, PALM, INDEX, THUMB]
GRASP = (500, 990)  # where the ball sits when the hand is at its closest
HAND_SCALE = .70  # size of a hand compared to the drawing it is based on


def noise(*key):
    a = key[0] * 73 + 7
    for k in key[1:]:
        a = a * 31 + k * 149
    return NOISE[a % 4096]


def distance(p, a, b):
    """From point p to the line segment a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    k = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)
    k = max(0, min(1, k))
    return math.hypot(p[0] - a[0] - dx * k, p[1] - a[1] - dy * k)


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        wide, tall = w * 2, h * 4  # sub-pixels
        self.r = max(2.0, min(tall * .30, wide * .215))
        self.margin = max(5.5, self.r * .10)  # closer than this, no hand may come
        self.unit = self.r / 197 * HAND_SCALE
        # turn the hands so that the arms come in from the corners
        aim = math.atan2(tall, -wide)
        rest = math.atan2(GRASP[1] - 450, GRASP[0] - 880)
        self.turn = max(-.1, min(.75, aim - rest))
        self.mask = Mask(w, h)
        # an engraved line stays about two and a half sub-pixels wide
        self.texture = make_texture(max(2.2, min(6.5, math.degrees(2.4 / self.r))))
        self.axis = unit((.30, -.88, .36))  # x right, y down, z towards you
        self.east = unit(cross(self.axis, (0, 0, 1)))
        self.north = cross(self.axis, self.east)
        self.gaps = []
        self.make_ball()

    def make_ball(self):
        """For every sub-pixel of the ball, where it falls on the texture."""
        r = self.r
        self.reach = (int(r / 2) + 2, int(r / 4) + 2)
        self.cells = []
        for cy in range(-self.reach[1], self.reach[1] + 1):
            for cx in range(-self.reach[0], self.reach[0] + 1):
                samples, inside = [], 0
                for sy in range(4):
                    for sx in range(2):
                        x, y = (cx * 2 + sx + .5) / r, (cy * 4 + sy + .5) / r
                        d = x * x + y * y
                        if d >= 1:
                            samples.append(None)
                            continue
                        inside += 1
                        p = (x, y, math.sqrt(1 - d))
                        lat = math.asin(max(-1, min(1, dot(p, self.axis))))
                        lon = math.atan2(dot(p, self.north), dot(p, self.east)) % math.tau
                        j = min(LAT - 1, int((lat + math.pi / 2) / math.pi * LAT))
                        samples.append((j * LON, int(lon / math.tau * LON), d > .955))
                if inside:
                    self.cells.append((cx, cy, samples))

    # motion ------------------------------------------------------------
    @staticmethod
    def longing(t, which):
        """How far a hand is stretched out: 0 resting, 1 as close as it gets."""
        k = (t * .13 + which * .5 + .12) % 1
        # a slow reach, a trembling moment at the limit, then it sinks back
        return smooth(k / .5) if k < .5 else 1 if k < .72 else 1 - smooth((k - .72) / .28)

    def spin(self, t):
        """Rotation of the ball in turns; it surges and calms."""
        return t * .42 - .16 * math.cos(t * .82) / .82

    def pose(self, which, t, ball):
        """Outlines of one hand in sub-pixels, kept clear of the ball."""
        want = self.longing(t, which)
        strain = smooth((want - .8) / .2)
        shake = strain * .012 * math.sin(t * 21 + which)
        turn = self.turn + .05 * math.sin(t * .6 + which * 2) + math.pi * which
        sin, cos = math.sin(turn), math.cos(turn)
        parts = []
        for n, (pivot, outline, base, patches) in enumerate(HAND):
            bend = 0
            if n in (0, 1, 2, 4):  # fingers: curled at rest, spread when straining
                bend = .13 - .24 * want + .05 * math.sin(t * 1.3 + n * 1.1 + which) + shake * (1 + n % 2)
            elif n == 5:
                bend = -.10 + .20 * want + .03 * math.sin(t * 1.1 + which) - shake
            bs, bc = math.sin(bend), math.cos(bend)

            def place(p):
                x, y = p[0] - pivot[0], p[1] - pivot[1]
                x, y = x * bc - y * bs + pivot[0] - GRASP[0], x * bs + y * bc + pivot[1] - GRASP[1]
                return ((x * cos - y * sin) * self.unit + ball[0], (x * sin + y * cos) * self.unit + ball[1])

            parts.append(([place(p) for p in outline], base, [(tone, [place(p) for p in patch]) for tone, patch in patches]))

        # slide the hand along its reach until the gap is exactly as wanted
        x, y = 880 - GRASP[0], 450 - GRASP[1]
        away = unit((x * cos - y * sin, x * sin + y * cos, 0))
        gap = self.margin + self.r * (.62 * (1 - want) + .02 * strain * (1 + math.sin(t * 17 + which)))
        edges = [(a, b) for outline, _, _ in parts for a, b in zip(outline, outline[1:] + outline[:1])]

        def clearance(slide):
            p = (ball[0] - away[0] * slide, ball[1] - away[1] * slide)
            return min(distance(p, a, b) for a, b in edges) - self.r

        slide = 0
        for _ in range(12):
            miss = gap - clearance(slide)
            slide += miss
            if abs(miss) < .2:
                break
        while clearance(slide) < self.margin - .3:  # whatever happens: never touch
            slide += .5
        self.gaps.append(clearance(slide))
        dx, dy = away[0] * slide, away[1] * slide

        def move(points):
            return [(px + dx, py + dy) for px, py in points]

        return [(move(outline), base, [(tone, move(p)) for tone, p in patches]) for outline, base, patches in parts]

    # drawing -----------------------------------------------------------
    def draw_trails(self, cv, t, ball, front):
        """Streaks of air dragged round by the spin."""
        turn = self.spin(t) * math.tau
        for n, (height, size, length) in enumerate(((.05, 1.30, 1.5), (-.38, 1.16, 1.1), (.42, 1.20, 1.2), (0, 1.52, .8))):
            head = turn * (.62 + .09 * n) + n * 2.2
            last = None
            steps = 26
            for i in range(steps + 1):
                a = head - length * i / steps
                p = [size * (math.cos(a) * e + math.sin(a) * m) + height * x
                     for e, m, x in zip(self.east, self.north, self.axis)]
                x, y = (ball[0] + p[0] * self.r) / 2, (ball[1] + p[1] * self.r) / 4
                if last and (p[2] > 0) == front:
                    fade = 1 - i / steps
                    color = mix((10, 34, 12), (178, 236, 96), fade * fade)
                    for cx, cy, ch in line_cells(*last, x, y):
                        cv.put(cx, cy, ch, color)
                last = (x, y)

    def draw_glow(self, cv, t, ball):
        r = self.r * 1.75
        pulse = .85 + .15 * math.sin(t * 1.64)
        for y in range(max(0, int((ball[1] - r) / 4)), min(self.h, int((ball[1] + r) / 4) + 1)):
            for x in range(max(0, int((ball[0] - r) / 2)), min(self.w, int((ball[0] + r) / 2) + 1)):
                k = 1 - (math.hypot(x * 2 + 1 - ball[0], y * 4 + 2 - ball[1]) - self.r) / (r - self.r)
                if k > 0:
                    k = min(1, k) ** 2 * pulse
                    n = noise(x, y, int(t * 2 + noise(x, y) * 8))
                    cv.put(x, y, "." if n > .985 else " ", (90, 150, 60), (5 * k, 30 * k, 9 * k))

    def draw_ball(self, cv, t, ball):
        turn = self.spin(t) % 1
        shift = int(turn * LON)
        a = turn * math.tau
        sin, cos = math.sin(a), math.cos(a)

        def body(v):
            """A fixed direction, seen from the turning ball."""
            e, m, x = dot(v, self.east), dot(v, self.north), dot(v, self.axis)
            return e * cos + m * sin, m * cos - e * sin, x

        lx, ly, lz = body(unit((-.36, -.58, .73)))  # the lamp
        ux, uy, uz = body((0, -1, 0))
        vx, vy, vz = body((0, 0, 1))
        texture = self.texture
        ox, oy = int(ball[0] // 2), int(ball[1] // 4)
        half = STEPS / 2
        for cx, cy, samples in self.cells:
            x, y = ox + cx, oy + cy
            if not (0 <= x < self.w and 0 <= y < self.h):
                continue
            behind = cv.bg[y * self.w + x]
            colors = []
            for s in samples:
                if s is None:
                    colors.append(behind)
                    continue
                shine, nx, ny, nz = texture[s[0] + (s[1] - shift) % LON]
                facing = nx * vx + ny * vy + nz * vz
                q = .72 * (nx * lx + ny * ly + nz * lz) + .40 * facing * (nx * ux + ny * uy + nz * uz) - .03
                color = shine[int((max(-1, min(1, q)) + 1) * half)]
                if s[2]:  # a thin pale line round the ball, like an inked drawing
                    color = mix(color, (206, 232, 190), .62)
                colors.append(color)
            cell = two_tone(colors)
            if cell is None:
                c = average(colors)
                level = luma(c)
                ch = " .:-=+*#%@"[min(9, int(level / 24))]
                cell = ch, scale(c, 1.22), scale(c, .92)
            cv.put(x, y, *cell)

    def draw_hands(self, cv, t, ball):
        mask = self.mask
        for which in (0, 1):
            mask.clear()
            for outline, base, patches in self.pose(which, t, ball):
                mask.polygon(outline, base)
                for tone, patch in patches:
                    mask.polygon(patch, tone)
            stroke = "/\\"[which]
            for y in range(self.h):
                if not any(mask.data[y * 4 * mask.w:(y + 1) * 4 * mask.w]):
                    continue
                for x in range(self.w):
                    ids = mask.cell(x, y)
                    if not any(ids):
                        continue
                    away = math.hypot(x * 2 + 1 - ball[0], y * 4 + 2 - ball[1]) / self.r - 1
                    green = .42 * max(0, 1 - away / 1.5) ** 1.5  # light thrown by the ball

                    def lit(c):
                        return mix(c, (c[0] * .55, min(255, c[1] * 1.12 + 14), c[2] * .45), green)

                    if 0 in ids:  # the bright cut-out edge of the drawing
                        bits = 0
                        for v in ids:
                            bits = bits * 2 + (v != 0)
                        cv.put(x, y, GLYPH_FOR_MASK[bits], lit((232, 234, 240)))
                        continue
                    cell = two_tone([INKS[v] for v in ids])
                    if cell:
                        ch, fg, bg = cell
                    else:
                        tone = ids[0]
                        bg = INKS[tone]
                        n = (x + y) % 3 if which == 0 else (x - y) % 3
                        if tone == BLACK:
                            ch, fg = (stroke if n == 0 else " "), (62, 64, 78)
                        elif tone == DARK:  # cross-hatching
                            ch, fg = ("X" if n == 0 else stroke), (20, 21, 28)
                        elif tone == GREY:
                            ch, fg = stroke, (58, 62, 78)
                        elif tone == PALE:
                            ch, fg = (stroke if n else " "), (112, 116, 134)
                        else:
                            ch, fg = " ", bg
                    cv.put(x, y, ch, lit(fg), lit(bg))

    def draw(self, cv, t):
        size = self.w * self.h
        cv.ch[:], cv.fg[:], cv.bg[:] = [" "] * size, [(0, 0, 0)] * size, [(0, 0, 0)] * size
        self.gaps = []
        # whole cells only, so the ball's outline does not shimmer as it floats
        ball = (self.w // 2 * 2, (self.h // 2) * 4)
        self.draw_glow(cv, t, ball)
        self.draw_trails(cv, t, ball, False)
        self.draw_ball(cv, t, ball)
        self.draw_trails(cv, t, ball, True)
        self.draw_hands(cv, t, ball)
