"""A poster of the BMW E30 M3 Sport Evolution that draws itself."""
import math

from engine import NOISE, average, line_cells, luma, mix, scale, smooth, two_tone

ABOUT = "a self-drawing poster of the BMW E30 M3 Sport Evolution"
RECORD = (16, 1)

PAPER, PENCIL, INK = (243, 238, 225), (150, 146, 136), (28, 27, 28)
SILVER, RED = (188, 191, 196), (214, 44, 48)
BLUE, NAVY, SKY = (88, 148, 214), (28, 62, 124), (62, 166, 222)
GLASS_LIGHT, GLASS_DARK = (190, 202, 197), (66, 78, 80)
LAMP = (255, 250, 214)

SKETCH = (.3, 3.2)  # seconds: the pencil lines
PAINT = (3.0, 6.4)  # the car is painted in
LIGHTS = 7.2

# The car, seen from the front left ------------------------------------------
OUTLINE = [(60, 612), (66, 600), (84, 588), (110, 576), (150, 567), (200, 556), (222, 547), (232, 538), (262, 502),
           (285, 481), (302, 471), (330, 464), (370, 460), (450, 458), (520, 460), (560, 464), (585, 469), (602, 479),
           (638, 511), (668, 511), (681, 515), (687, 542), (694, 560), (696, 598), (699, 603), (697, 618), (690, 642),
           (672, 657), (664, 684), (604, 684), (480, 718), (462, 726), (440, 760), (376, 754), (340, 758), (250, 751),
           (150, 741), (100, 735), (52, 729), (49, 721), (57, 712), (60, 698), (57, 681), (48, 675), (45, 655),
           (50, 649), (59, 645), (57, 625)]


def down(top, bottom, y0, y1):
    """A color running from top to bottom between two heights."""
    return lambda x, y: mix(top, bottom, max(0, min(1, (y - y0) / (y1 - y0))))


def across(left, right, x0, x1):
    return lambda x, y: mix(left, right, max(0, min(1, (x - x0) / (x1 - x0))))


def disc(cx, cy, rx, ry, n=28):
    return [(cx + rx * math.cos(k * math.tau / n), cy + ry * math.sin(k * math.tau / n)) for k in range(n)]


def wheel(cx, cy, rx, ry):
    """A cross-spoke alloy wheel."""
    def color(x, y):
        u, v = (x - cx) / rx, (y - cy) / ry
        r, a = math.hypot(u, v), math.atan2(v, u) / math.tau
        if r > .84:
            return mix((236, 238, 240), (126, 128, 132), smooth((u + v + 1) / 2))
        if r < .16:
            return (90, 130, 170) if r < .09 else (206, 208, 212)
        lattice = min(abs((a * 11 + r * 1.5) % 1 - .5), abs((a * 11 - r * 1.5) % 1 - .5))
        return mix((206, 208, 212), (150, 152, 158), r) if lattice < .15 else (34, 34, 38)
    return color


def grille(x, y):
    """Fine slats, sloping with the nose of the car."""
    return (44, 45, 52) if ((y - x * .055) / 6) % 1 < .42 else (13, 13, 16)


def lens(cx, cy, r):
    return lambda x, y: mix((240, 242, 240), (122, 126, 130), max(0, min(1, (math.hypot(x - cx + 4, y - cy + 5) / r) ** 2 * .7)))


CAR = [  # painted in this order
    (OUTLINE, down((40, 42, 50), (17, 17, 20), 470, 640)),
    # roof and pillars
    ([(302, 471), (330, 464), (370, 460), (450, 458), (560, 464), (592, 473), (540, 472), (505, 476), (495, 480), (470, 471), (340, 470)], (74, 76, 85)),
    ([(350, 462), (450, 459), (530, 461), (545, 466), (380, 466)], (132, 131, 128)),
    ([(236, 541), (300, 474), (312, 473), (250, 541)], (124, 131, 146)),
    ([(486, 478), (502, 478), (490, 572), (470, 572)], (58, 61, 73)),
    # windscreen and what is behind it
    ([(244, 541), (302, 478), (330, 471), (482, 476), (487, 486), (470, 561), (420, 560), (330, 548)], across(GLASS_LIGHT, GLASS_DARK, 300, 470)),
    ([(300, 479), (330, 470), (484, 475), (487, 487), (430, 482), (318, 482)], (58, 88, 95)),
    ([(325, 545), (350, 481), (372, 479), (354, 545)], (60, 68, 73)),
    ([(353, 541), (364, 486), (403, 483), (408, 508), (380, 508), (372, 532)], (208, 213, 205)),
    ([(368, 548), (372, 510), (405, 507), (418, 520), (420, 548)], (44, 50, 55)),
    ([(404, 480), (435, 482), (451, 522), (420, 537)], (56, 62, 67)),
    ([(437, 483), (484, 486), (479, 514), (450, 522)], (203, 214, 208)),
    ([(415, 556), (418, 540), (440, 534), (474, 526), (468, 560)], (62, 72, 77)),
    ([(366, 488), (401, 486), (403, 500), (366, 501)], (32, 40, 46)),
    # cowl and wipers
    ([(218, 551), (232, 544), (300, 541), (420, 560), (470, 562), (478, 572), (430, 581), (370, 583), (300, 571), (240, 563)], (36, 38, 46)),
    ([(232, 557), (300, 555), (400, 570), (300, 565)], (92, 97, 110)),
    # bonnet
    ([(64, 605), (100, 584), (150, 571), (240, 563), (300, 571), (370, 582), (425, 584), (372, 602), (330, 624), (200, 613), (100, 607)],
     down((112, 118, 136), (40, 42, 54), 566, 618)),
    ([(84, 590), (150, 568), (216, 555), (228, 563), (150, 576), (100, 588)], (92, 90, 80)),
    ([(180, 580), (262, 567), (298, 574), (245, 590), (212, 602), (160, 600)], (142, 148, 164)),
    ([(320, 584), (400, 586), (362, 602), (322, 612), (270, 604)], (104, 109, 126)),
    ([(209, 613), (238, 592), (305, 574), (362, 560), (366, 563), (308, 579), (243, 597), (217, 614)], (20, 21, 27)),
    # front wing and shoulder, catching the sky
    ([(332, 626), (374, 602), (470, 575), (486, 586), (490, 600), (440, 611), (376, 625), (346, 636)], (76, 81, 96)),
    ([(350, 632), (376, 624), (490, 599), (490, 605), (376, 632)], (182, 187, 199)),
    ([(494, 600), (502, 577), (540, 565), (640, 545), (686, 543), (691, 556), (640, 561), (600, 570), (550, 582)], (88, 93, 109)),
    ([(596, 577), (640, 572), (692, 559), (692, 564), (640, 581), (598, 583)], (186, 187, 189)),
    ([(492, 612), (590, 588), (595, 630), (588, 666), (490, 692)], (41, 40, 39)),
    ([(600, 600), (640, 590), (690, 575), (694, 598), (672, 612), (650, 594), (626, 612), (606, 660)], (36, 35, 35)),
    # side windows
    ([(506, 486), (513, 482), (549, 480), (557, 500), (568, 554), (540, 561), (503, 568)], down((208, 214, 209), (84, 94, 91), 505, 545)),
    ([(505, 512), (535, 510), (541, 540), (504, 545)], (112, 122, 122)),
    ([(563, 480), (590, 481), (632, 543), (584, 553), (575, 512)], down((204, 211, 206), (46, 55, 50), 503, 530)),
    # mirrors
    ([(497, 567), (496, 551), (506, 539), (538, 538), (542, 546), (538, 557), (500, 568)], (13, 14, 17)),
    ([(504, 543), (509, 538), (539, 537), (541, 543)], (120, 123, 134)),
    ([(468, 588), (478, 575), (498, 567), (501, 578), (488, 589)], (14, 15, 18)),
    ([(213, 526), (222, 522), (234, 524), (239, 532), (224, 547), (215, 540)], (52, 54, 66)),
    # doors and trim
    ([(484, 600), (488, 600), (492, 692), (488, 693)], (6, 6, 8)),
    ([(585, 556), (598, 588), (597, 640), (586, 668), (583, 667), (593, 640), (594, 590), (582, 558)], (6, 6, 8)),
    ([(576, 575), (589, 572), (591, 580), (580, 585)], (122, 124, 130)),
    ([(470, 660), (560, 640), (630, 622), (630, 626), (560, 645), (470, 665)], (190, 190, 190)),
    ([(480, 696), (560, 673), (628, 657), (604, 676), (540, 691), (484, 711)], (92, 100, 117)),
    # tail
    ([(645, 521), (665, 520), (661, 535), (653, 536)], PAPER),
    ([(636, 512), (668, 511), (681, 515), (683, 520), (640, 518)], (64, 66, 76)),
    ([(676, 612), (699, 602), (697, 618), (690, 641), (673, 656)], (58, 52, 47)),
    ([(677, 612), (698, 604), (697, 612), (677, 621)], RED),
    # wheels
    (disc(646, 652, 32, 54), (9, 9, 11)), (disc(630, 660, 28, 44), (15, 15, 17)), (disc(650, 653, 23, 51), (30, 29, 29)),
    (disc(654, 654, 15.5, 39), wheel(654, 654, 15.5, 39)),
    (disc(424, 700, 48, 78), (9, 9, 11)), (disc(414, 704, 32, 70), (17, 17, 19)), (disc(431, 706, 34, 70), (33, 32, 32)),
    (disc(434, 707, 25, 51), wheel(434, 707, 25, 51)),
    # nose
    ([(62, 606), (100, 608), (200, 616), (325, 627), (338, 641), (343, 658), (335, 667), (250, 661), (120, 651), (62, 645)], grille),
    ([(47, 655), (58, 645), (120, 655), (250, 671), (320, 679), (376, 675), (400, 666), (400, 673), (376, 683), (320, 687), (240, 679), (120, 665), (49, 662)],
     (106, 113, 129)),
    ([(59, 704), (135, 714), (142, 725), (215, 734), (232, 725), (300, 731), (362, 730), (350, 749), (300, 747), (200, 739), (100, 727), (57, 719)],
     across((104, 111, 128), (150, 157, 171), 60, 350)),
    ([(140, 703), (228, 708), (230, 730), (215, 733), (142, 724)], (9, 9, 11)),
    ([(88, 666), (123, 670), (123, 677), (88, 673)], RED),
    ([(230, 679), (273, 683), (273, 691), (230, 687)], RED),
    ([(328, 686), (396, 679), (396, 687), (328, 694)], RED),
    ([(62, 664), (85, 666), (86, 680), (63, 677)], (244, 132, 28)),
    ([(285, 686), (319, 688), (319, 702), (285, 701)], (244, 132, 28)),
    ([(66, 685), (89, 688), (91, 701), (68, 698)], (182, 184, 172)),
    ([(297, 708), (334, 711), (336, 726), (299, 723)], (182, 184, 172)),
    ([(152, 616), (176, 613), (181, 620), (181, 656), (164, 656), (156, 646)], (222, 224, 228)),
    ([(157, 620), (174, 618), (176, 622), (176, 651), (166, 651), (161, 643)], (16, 16, 19)),
    ([(182, 618), (205, 616), (211, 623), (211, 658), (192, 658), (185, 648)], (222, 224, 228)),
    ([(187, 622), (203, 621), (206, 625), (206, 653), (194, 653), (190, 645)], (16, 16, 19)),
    (disc(190, 600, 11, 5), (222, 228, 236)), (disc(190, 600, 5, 2.6), SKY),
    ([(121, 663), (229, 673), (229, 703), (121, 692)], (240, 240, 235)),
]
HEADLIGHTS = [(81, 624, 13, 16), (109, 627, 13.5, 17), (275, 641, 16, 18), (317, 643, 16, 18)]
for _x, _y, _rx, _ry in HEADLIGHTS:
    CAR.append((disc(_x - 1, _y, _rx + 4, _ry + 4), (10, 10, 12)))
    CAR.append((disc(_x, _y, _rx, _ry), lens(_x, _y, _ry)))
CAR_SKETCH = [
    OUTLINE + OUTLINE[:1],
    [(244, 541), (302, 478), (330, 471), (482, 476), (487, 486), (470, 561), (330, 548), (244, 541)],
    [(503, 568), (506, 486), (549, 480), (568, 554), (503, 568)], [(584, 553), (563, 480), (590, 481), (632, 543), (584, 553)],
    [(64, 605), (200, 615), (325, 627), (372, 602), (470, 575)], [(213, 612), (305, 575), (362, 560)],
    [(45, 655), (120, 660), (320, 682), (400, 670)], [(470, 662), (630, 624)], [(486, 600), (490, 692)],
    disc(434, 707, 34, 68) + [(468, 707)], disc(434, 707, 25, 51) + [(459, 707)], disc(652, 653, 23, 51) + [(675, 653)],
] + [disc(x, y, rx, ry) + [(x + rx, y)] for x, y, rx, ry in HEADLIGHTS]
SHADOWS = [([(40, 752), (120, 742), (400, 742), (620, 684), (730, 690), (640, 728), (480, 774), (400, 794), (200, 782)], (208, 203, 191)),
           ([(90, 742), (400, 742), (640, 690), (690, 692), (600, 722), (470, 764), (400, 782), (200, 768)], (128, 124, 118))]

# The two small views, as pencil lines ----------------------------------------
SIDE = [
    [(55, 858), (62, 850), (90, 843), (155, 838), (205, 806), (218, 800), (260, 798), (320, 799), (345, 804), (387, 836),
     (415, 838), (425, 826), (441, 826), (437, 840), (437, 874), (444, 878), (444, 892), (436, 902), (385, 903)],
    [(325, 905), (150, 905)], [(92, 906), (57, 903), (55, 893), (48, 888), (48, 877), (58, 873), (55, 858)],
    [(172, 839), (213, 808), (230, 805), (320, 805), (341, 813), (355, 837), (172, 839)], [(285, 806), (276, 838)],
    [(172, 842), (169, 868), (175, 902)], [(280, 842), (282, 870), (275, 902)], [(60, 862), (150, 848), (436, 846)],
    [(150, 880), (325, 878)], disc(119, 895, 27, 27) + [(146, 895)], disc(354, 895, 27, 27) + [(381, 895)],
    [(38, 923), (456, 923)],
]
SIDE_DIMS = [[(48, 942), (444, 942)], [(462, 800), (462, 922)]]
SIDE_WHEELS = [(119, 895), (354, 895)]
FRONT = [
    [(520, 905), (518, 878), (520, 860), (531, 844), (546, 807), (562, 801), (640, 801), (653, 807), (666, 844), (674, 860),
     (674, 905), (664, 911), (530, 911), (520, 905)],
    [(533, 843), (551, 806), (645, 806), (662, 843), (533, 843)], [(522, 858), (672, 858)], [(520, 877), (674, 877)],
    disc(541, 867, 8, 8, 12), disc(652, 867, 8, 8, 12), [(588, 859), (588, 875), (606, 875), (606, 859)],
    [(570, 883), (624, 883), (624, 893), (570, 893), (570, 883)], [(524, 911), (524, 922), (540, 922), (540, 911)],
    [(652, 911), (652, 922), (670, 922), (670, 911)], [(531, 842), (514, 842), (514, 831), (529, 831)],
    [(665, 842), (682, 842), (682, 831), (667, 831)], [(506, 923), (690, 923)],
]
FRONT_DIMS = [[(518, 942), (674, 942)]]

# Logos and lettering ----------------------------------------------------------
STRIPES = [
    ([(55, 0), (98, 0), (43, 98), (0, 98)], BLUE), ([(98, 0), (140, 0), (84, 98), (43, 98)], NAVY),
    ([(140, 0), (180, 0), (122, 98), (84, 98)], RED),
    ([(180, 0), (220, 0), (217, 52), (246, 0), (279, 0), (279, 98), (242, 98), (244, 42), (213, 98), (184, 98), (182, 44),
      (160, 98), (122, 98)], None),
]
DIGITS = {  # upright, one unit high and one wide; None is a hole
    "1": [([(.30, 0), (.70, 0), (.70, .90), (.95, .93), (.95, 1), (.05, 1), (.05, .93), (.30, .90), (.30, .22), (.0, .30), (.0, .19)], 1)],
    "8": [(disc(.5, .26, .43, .26), 1), (disc(.5, .73, .5, .27), 1), (disc(.5, .25, .13, .17), 0), (disc(.5, .74, .16, .18), 0)],
    "9": [(disc(.5, .33, .5, .33), 1), ([(1, .30), (1, .58), (.90, .84), (.62, 1), (.28, 1), (.06, .88), (.06, .74), (.32, .74), (.36, .88),
                                         (.52, .92), (.64, .80), (.66, .50)], 1), (disc(.47, .32, .15, .24), 0)],
}
TITLE = "BMW E30 M3 SPORT EVOLUTION"
SPECS = ["The last and wildest E30 M3, built for", "racing homologation. Only 600 were made.",
         "S14 four-cylinder ....... 2.5 litres", "Power ........ 238 hp at 7000 rpm", "Top speed ............... 248 km/h"]


def noise(*key):
    a = key[0] * 73 + 7
    for k in key[1:]:
        a = a * 31 + k * 149
    return NOISE[a % 4096]


class Picture:
    """A grid of sub-pixels, two by four in every cell. None is see-through."""

    def __init__(self, w, h):
        self.w, self.h = w * 2, h * 4
        self.data = [None] * (self.w * self.h)

    def fill(self, points, color, place):
        """Fill a polygon. place is (x, y, scale); color may depend on position."""
        ox, oy, s = place
        points = [(ox + x * s, oy + y * s) for x, y in points]
        ys = [p[1] for p in points]
        edges = [(a, b) for a, b in zip(points, points[1:] + points[:1]) if a[1] != b[1]]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            yc = y + .5
            xs = sorted(a[0] + (yc - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                        for a, b in edges if min(a[1], b[1]) <= yc < max(a[1], b[1]))
            for x0, x1 in zip(xs[::2], xs[1::2]):
                for x in range(max(0, round(x0)), min(self.w, round(x1))):
                    self.data[y * self.w + x] = color((x + .5 - ox) / s, (yc - oy) / s) if callable(color) else color

    def cell(self, x, y):
        i = y * 4 * self.w + x * 2
        return [self.data[i + r * self.w + c] for r in range(4) for c in (0, 1)]


def shaded(colors, blank=False):
    """Turn eight sub-pixels into (char, color, background)."""
    cell = two_tone(colors)
    if cell:
        return cell
    c = average(colors)
    if blank or luma(c) > 225:
        return " ", c, c
    ch = ".:-=+*#%@"[min(8, int(luma(c) / 26))]
    return ch, tuple(v * 1.22 + 10 for v in c), scale(c, .95)


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.lines = []  # (time, cell, char, color)
        self.lay_out()
        self.make_poster()
        self.make_car()
        self.lines.sort(key=lambda line: line[0])

    def lay_out(self):
        """Choose places, in sub-pixels, for a wide or a tall window."""
        wide, tall = self.w * 2, self.h * 4
        self.views = []
        if wide > tall * 1.3:
            s = min(tall * .60 / 330, wide * .72 / 660)
            self.car = (wide * .985 - 702 * s, tall * .975 - 790 * s, s)
            r = min(tall * .15, wide * .085)
            self.roundel = (wide * .022 + r, tall * .03 + r, r)
            top = tall * .06 + r * 2
            run = tall * .96 - top
            free = self.car[0] + 40 * s - wide * .03
            size = max(1, min(run / 2.55, free * .92))
            self.year = (wide * .022, top + (run - size * 2.5) / 2, size)
            logo = min(wide * .23, tall * .42)
            self.logo = (wide * .98 - logo, tall * .035, logo / 279)
            left, right = self.roundel[0] + r * 1.35, wide * .98 - 2 * 43
            s2 = min((right - left) / 425, tall * .335 / 150)
            if s2 > .13:
                self.views.append((left + (right - left - 425 * s2) / 2 - 38 * s2, tall * .03 - 796 * s2, s2, SIDE, SIDE_DIMS, SIDE_WHEELS))
        else:
            s = min(tall * .46 / 330, wide * .95 / 660)
            self.car = ((wide - 744 * s) / 2, tall * .795 - 785 * s, s)
            r = min(tall * .085, wide * .12)
            self.roundel = (wide * .025 + r, tall * .02 + r, r)
            top = tall * .04 + r * 2
            size = max(1, min((self.car[1] + 556 * s - top) / 2.6, wide * .2))
            self.year = (wide * .03, top, size)
            logo = min(wide * .36, tall * .40)
            self.logo = (wide * .97 - logo, tall * .025, logo / 279)
            s2 = min(tall * .185 / 150, wide * .96 / 660)
            x = (wide - 655 * s2) / 2 - 38 * s2
            if s2 > .1:
                self.views.append((x, tall * .985 - 945 * s2, s2, SIDE, SIDE_DIMS, SIDE_WHEELS))
                self.views.append((x, tall * .985 - 945 * s2, s2, FRONT, FRONT_DIMS, []))

    # building ----------------------------------------------------------
    def polyline(self, points, place, t0, t1, color, marks=False):
        """Record a pencil line that is drawn between two moments."""
        ox, oy, s = place
        points = [((ox + x * s) / 2, (oy + y * s) / 4) for x, y in points]
        lengths = [math.dist((a[0], a[1] * 2), (b[0], b[1] * 2)) for a, b in zip(points, points[1:])]
        total, done = sum(lengths) or 1, 0
        for a, b, length in zip(points, points[1:], lengths):
            cells = list(line_cells(*a, *b))
            if cells and math.dist(cells[0][:2], a) > math.dist(cells[-1][:2], a):
                cells.reverse()
            for n, (x, y, ch) in enumerate(cells):
                if 0 <= x < self.w and 0 <= y < self.h:
                    when = t0 + (t1 - t0) * (done + length * n / len(cells)) / total
                    self.lines.append((when, y * self.w + x, ch, color))
            done += length
        if marks and points:  # arrow heads on a measuring line
            flat = abs(points[0][1] - points[-1][1]) < 1
            for (x, y), ch in zip((points[0], points[-1]), "<>" if flat else "^v"):
                if 0 <= x < self.w and 0 <= y < self.h:
                    self.lines.append((t1, int(y) * self.w + int(x), ch, color))

    def make_poster(self):
        w, h = self.w, self.h
        pic = Picture(w, h)
        for points, color in SHADOWS:
            pic.fill(points, color, self.car)
        self.shadow = {}
        for y in range(h):
            for x in range(w):
                cell = pic.cell(x, y)
                if any(cell):
                    self.shadow[y * w + x] = shaded([c or PAPER for c in cell], True)
        self.paper = [scale(PAPER, .996 + .008 * noise(i, 3)) for i in range(w * h)]
        # faint construction lines right across the sheet
        faint = mix(PAPER, PENCIL, .38)
        wide, tall = w * 2, h * 4
        rx, ry, r = self.roundel
        one = (0, 0, 1)
        for line in ([(rx, 0), (rx, tall)], [(rx + r * 1.5, 0), (rx + r * 1.5, tall)], [(0, ry), (wide, ry)],
                     [(0, tall * .985), (wide, tall * .70)]):
            self.polyline(line, one, 0, 1.6, faint)
        for n, (x, y, s, lines, dims, _) in enumerate(self.views):
            for k, line in enumerate(lines):
                self.polyline(line, (x, y, s), SKETCH[0] + .12 * k + .4 * n, SKETCH[0] + 1.2 + .12 * k + .4 * n, (104, 101, 96))
            for line in dims:
                self.polyline(line, (x, y, s), 2.2, 3.2, PENCIL, True)
        for k, line in enumerate(CAR_SKETCH):
            self.polyline(line, self.car, SKETCH[0] + .06 * k, SKETCH[1] - .8 + .05 * k, (92, 90, 88))

        # the year, reading upwards
        x0, y0, size = self.year
        pic = Picture(w, h)
        digit = size * .58
        for n, name in enumerate("9891"):
            for points, on in DIGITS[name]:
                turned = [(x0 + py * size, y0 + n * size * .635 + (1 - px) * digit) for px, py in points]
                pic.fill(turned, INK if on else PAPER, (0, 0, 1))
        self.year_cells = []
        for y in range(h):
            for x in range(w):
                cell = pic.cell(x, y)
                if any(cell):
                    ch, fg, bg = shaded([c or PAPER for c in cell], True)
                    if ch == " " and luma(bg) < 60:  # worn letterpress ink
                        ch, fg = "=" if noise(x // 3, y, 5) > .55 else " ", (62, 60, 60)
                    self.year_cells.append((y * w + x, ch, fg, bg, (y * 4 - y0) / (size * 2.54 or 1)))

        # M stripes
        self.logo_cells = []
        lx, ly, s = self.logo
        for n, (points, color) in enumerate(STRIPES):
            pic = Picture(w, h)
            pic.fill(points, color or (lambda x, y: mix((204, 207, 212), (118, 122, 130), abs((x * .012 + y * .010) % 1.2 - .6) / .6)), self.logo)
            for y in range(max(0, int(ly / 4)), min(h, int((ly + 98 * s) / 4) + 1)):
                for x in range(max(0, int(lx / 2)), min(w, int((lx + 280 * s) / 2) + 1)):
                    cell = pic.cell(x, y)
                    if any(cell):
                        self.logo_cells.append((n, y * w + x, cell))

        # lettering, right aligned under the stripes
        self.text = []
        row = int((ly + 98 * s) / 4) + 1
        right = int(w * .98) - (0 if wide > tall * 1.3 else 1)
        roof = int((self.car[1] + 458 * self.car[2]) / 4)
        limit = int((self.roundel[0] + self.roundel[2]) / 2) + 2
        block = max(map(len, SPECS))
        for n, line in enumerate([TITLE, ""] + SPECS):
            if row + n >= roof:
                break
            start = right - (len(line) if n == 0 else block)
            if start >= limit:
                self.text += [(row + n, start + k, ch, n == 0, n * .22 + k * .018) for k, ch in enumerate(line) if ch != " "]

    def make_car(self):
        w, h = self.w, self.h
        ox, oy, s = self.car
        pic = Picture(w, h)
        for points, color in CAR:
            pic.fill(points, color, self.car)
        self.car_cells = []
        x0, x1 = ox + 44 * s, ox + 700 * s
        for y in range(h):
            for x in range(w):
                cell = pic.cell(x, y)
                if not any(cell):
                    continue
                under = self.shadow.get(y * w + x, (0, 0, PAPER))[2]
                k = ((x * 2 - x0) / (x1 - x0) + noise(x, y, 9) * .05) / 1.05
                # paint matters for the gleam: only the car itself may shine
                self.car_cells.append((y * w + x, *shaded([c or under for c in cell]), k, None not in cell))

        def at(ux, uy):
            return int((ox + ux * s) / 2), int((oy + uy * s) / 4)

        plate, y = at(125, 683)
        end = at(227, 683)[0]
        text = "M-ZS 32" if end - plate >= 7 else "MZS32" if end - plate >= 5 else ""
        self.badges = [(plate + (end - plate - len(text) + 1) // 2 + i, y, ch, (24, 24, 26), (240, 240, 235)) for i, ch in enumerate(text)]
        x, y = at(222, 640)
        if s > .27:
            self.badges += [(x + i, y, ch, c, (16, 16, 19)) for i, (ch, c) in enumerate(zip("//M3", (BLUE, RED, (230, 230, 232), (230, 230, 232))))]

        self.lamps = []
        for cx, cy, rx, ry in HEADLIGHTS:
            px, py, r = ox + cx * s, oy + cy * s, ry * s
            for y in range(max(0, int((py - r * 4) / 4)), min(h, int((py + r * 4) / 4) + 1)):
                for x in range(max(0, int((px - r * 4) / 2)), min(w, int((px + r * 4) / 2) + 1)):
                    d = math.hypot((x * 2 + 1 - px), (y * 4 + 2 - py)) / r
                    if d < 4:
                        core = smooth((1.35 - d) / .5)
                        self.lamps.append((y * w + x, max(core, .24 * (1 - d / 4) ** 2), core > .5))

    # drawing -----------------------------------------------------------
    def draw_roundel(self, cv, t):
        cx, cy, r = self.roundel
        grow = smooth((t - .6) / .9)
        if not grow:
            return
        # spins up like a propeller, then rests, with a turn now and then
        settle = max(0, 1 - (t - .6) / 2.6)
        turn = -settle ** 2 * 9
        idle = (t - 10) % 14
        if t > 10 and idle < 2:
            turn = smooth(idle / 2) * math.pi
        sin, cos = math.sin(turn), math.cos(turn)
        radius = r * grow
        for y in range(max(0, int((cy - r) / 4)), min(self.h, int((cy + r) / 4) + 1)):
            for x in range(max(0, int((cx - r) / 2)), min(self.w, int((cx + r) / 2) + 1)):
                i = y * self.w + x
                colors, hit = [], False
                for sy in range(4):
                    for sx in range(2):
                        u, v = (x * 2 + sx + .5 - cx) / radius, (y * 4 + sy + .5 - cy) / radius
                        d = math.hypot(u, v)
                        if d > 1:
                            colors.append(cv.bg[i])
                            continue
                        hit = True
                        if d > .60:
                            colors.append((20, 20, 23) if d < .97 else (120, 122, 126))
                        elif d > .54:
                            colors.append((206, 208, 212))
                        else:
                            a, b = u * cos + v * sin, v * cos - u * sin
                            colors.append(SKY if (a < 0) == (b < 0) else (250, 250, 250))
                if hit:
                    cv.put(x, y, *shaded(colors, True))
        if grow == 1 and r > 9:
            for ch, u, v in (("B", -.58, -.52), ("M", 0, -.79), ("W", .58, -.52)):
                x, y = int((cx + u * r) / 2), int((cy + v * r) / 4)
                cv.put(x, y, ch, (250, 250, 250), (20, 20, 23))

    def draw_logo(self, cv, t):
        cells = {}
        for n, i, colors in self.logo_cells:
            k = smooth((t - 1.2 - n * .22) / .5)
            if k:
                under = cells.setdefault(i, [cv.bg[i]] * 8)
                cells[i] = [mix(a, b, k) if b else a for a, b in zip(under, colors)]
        shine = (t * .16 % 1) * 3 - 1
        width = max(1, 279 * self.logo[2] / 2)
        for i, colors in cells.items():
            x, y = i % self.w, i // self.w
            ch, fg, bg = shaded(colors, True)
            u = (x - self.logo[0] / 2) / width + y * .03
            glow = .45 * max(0, 1 - abs(u - shine) / .10) if t > 3 else 0
            if ch == " ":
                ch, fg = "/", scale(bg, .86)
            cv.ch[i], cv.fg[i], cv.bg[i] = ch, mix(fg, (255, 255, 255), glow), mix(bg, (255, 255, 255), glow)

    def draw(self, cv, t):
        w = self.w
        size = w * self.h
        cv.ch[:], cv.fg[:], cv.bg[:] = [" "] * size, [PENCIL] * size, self.paper
        for when, i, ch, color in self.lines:
            if when > t:
                break
            cv.ch[i], cv.fg[i] = ch, mix((40, 60, 120), color, min(1, (t - when) * 2.5))

        # wheels of the side view turn
        for x, y, s, _, _, wheels in self.views:
            for cx, cy in wheels:
                if t > 1.8:
                    px, py, r = (x + cx * s) / 2, (y + cy * s) / 4, 17 * s
                    for k in range(5):
                        a = -t * 3.2 + k * math.tau / 5
                        cv.put(int(px + math.cos(a) * r / 2), int(py + math.sin(a) * r / 4), "*", (120, 116, 110))
                    cv.put(int(px), int(py), "o", (90, 88, 84))

        for i, ch, fg, bg, k in self.year_cells:  # stamped from the bottom up
            shown = smooth((t - 1.0 - (1 - k) * 1.3) / .25)
            if shown:
                cv.ch[i], cv.fg[i], cv.bg[i] = ch, mix(cv.bg[i], fg, shown), mix(cv.bg[i], bg, shown)
        self.draw_roundel(cv, t)
        self.draw_logo(cv, t)
        for y, x, ch, bold, delay in self.text:
            if t > 2 + delay:
                cv.put(x, y, ch, INK if bold else (78, 75, 72))

        # the car is painted in from its nose, wet edge first
        done = (t - PAINT[0]) / (PAINT[1] - PAINT[0])
        if done > 0:
            fade = smooth(done)
            for i, (ch, fg, bg) in self.shadow.items():
                cv.ch[i], cv.fg[i], cv.bg[i] = ch, mix(PAPER, fg, fade), mix(PAPER, bg, fade)
            gleam = ((t - PAINT[1] - 2) % 7.5) / 2.4 * 1.5 - .25 if t > PAINT[1] + 2 else -9
            for i, ch, fg, bg, k, solid in self.car_cells:
                wet = done - k
                if wet <= 0:
                    continue
                if wet < .035:
                    ch, fg = "#%*/"[int(noise(i, int(t * 12)) * 4)], (150, 170, 220)
                elif solid:
                    d = abs(k + i // w * .012 - .3 - gleam)
                    if d < .07:
                        glow = (1 - d / .07) * .30
                        fg, bg = mix(fg, (235, 240, 255), glow), mix(bg, (225, 232, 250), glow)
                cv.ch[i], cv.fg[i], cv.bg[i] = ch, fg, bg
            if done > 1:
                for x, y, ch, fg, bg in self.badges:
                    cv.put(x, y, ch, fg, bg)

        on = t - LIGHTS
        if on > 0:  # two flickers, then steady; a double flash every so often
            power = 1 if on > .75 else (1 if on < .12 or .3 < on < .42 or on > .6 else .1)
            flash = (on - 9) % 15
            if on > 9 and (flash < .15 or .35 < flash < .5):
                power = 1.5
            for i, k, core in self.lamps:
                k = min(1, k * power * (.97 + .03 * math.sin(t * 9)))
                cv.fg[i], cv.bg[i] = mix(cv.fg[i], LAMP, k), mix(cv.bg[i], LAMP, k * .96)
                if core and power >= 1:
                    cv.ch[i], cv.fg[i] = "*", (255, 226, 150)
