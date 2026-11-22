import math
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from draw import *          # noqa

SILVER_HI, SILVER_LO = (236, 238, 242), (120, 126, 136)
DARK, DARK2 = (28, 29, 34), (40, 42, 48)
EMBER_HI, EMBER_LO = (255, 214, 110), (214, 72, 18)


def badge_circle(c, rim=26):
    outer = mask_of([], [(500 - 450, 500 - 450, 500 + 450, 500 + 450)])
    shadow(c, outer, (0, 10), 20, 120)
    paint(c, gradient((150, 156, 166), (66, 70, 78)), outer)
    inner = mask_of([], [(500 - 450 + rim, 500 - 450 + rim, 500 + 450 - rim, 500 + 450 - rim)])
    paint(c, radial(DARK2, (18, 19, 23), 500, 420, 470), inner)
    return inner


# ---------------------------------------------------------------- 1. Ember eye
def eye():
    c = new_canvas()
    badge_circle(c)
    # faint scales across the badge
    scales = Image.new("RGBA", c.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(scales)
    for row in range(9):
        y = 110 + row * 95
        off = 0 if row % 2 else 60
        for col in range(-1, 9):
            x = 80 + col * 120 + off
            d.arc([(x - 60) * S, (y - 50) * S, (x + 60) * S, (y + 50) * S], 200, 340,
                  fill=(46, 48, 56, 255), width=6 * S)
    clip = mask_of([], [(80, 80, 920, 920)])
    c.paste(scales, (0, 0), Image.composite(scales.split()[3], Image.new("L", c.size, 0), clip))
    ring = mask_of([], [(55, 55, 945, 945)])
    hole = mask_of([], [(76, 76, 924, 924)])
    rim = Image.new("L", ring.size, 0)
    rim.paste(ring, (0, 0))
    rim.paste(0, (0, 0), hole)
    paint(c, gradient((170, 176, 186), (70, 74, 82)), rim)
    base = c
    c = layer()
    # the eye: an almond, tilted, glowing
    upper = bez((170, 560), (330, 330), (640, 300), (840, 470), 40)
    lower = bez((840, 470), (690, 640), (380, 680), (170, 560), 40)
    almond = upper + lower[1:]
    glow = mask_of([almond]).filter(ImageFilter.GaussianBlur(28 * S))
    paint(c, (255, 120, 30), glow.point(lambda v: v * 110 // 255))
    am = mask_of([almond])
    paint(c, radial(EMBER_HI, EMBER_LO, 505, 485, 330), am)
    # iris streaks
    d = ImageDraw.Draw(c)
    for k in range(28):
        a = k / 28 * 2 * math.pi
        r0, r1 = 70, 200
        x0, y0 = 505 + r0 * math.cos(a), 485 + r0 * math.sin(a) * 0.8
        x1, y1 = 505 + r1 * math.cos(a), 485 + r1 * math.sin(a) * 0.8
        line = Image.new("L", c.size, 0)
        ImageDraw.Draw(line).line([x0 * S, y0 * S, x1 * S, y1 * S], fill=70, width=5 * S)
        line.paste(0, (0, 0), Image.eval(am, lambda v: 255 - v))
        paint(c, (150, 40, 8), line)
    # slit pupil
    slit = bez((512, 330), (455, 410), (455, 560), (500, 645), 30) + \
        bez((500, 645), (548, 560), (550, 410), (512, 330), 30)[1:]
    pm = mask_of([slit])
    pm.paste(0, (0, 0), Image.eval(am, lambda v: 255 - v))
    paint(c, (14, 10, 10), pm)
    # highlight
    paint(c, (255, 248, 230), mask_of([], [(575, 395, 625, 440)]))
    # lids: a silver brow plate that sweeps back into a spike
    brow = bez((880, 440), (700, 175), (380, 160), (70, 350), 40) + [(25, 330)] +         bez((25, 330), (300, 315), (600, 280), (860, 470), 40)[1:]
    bm = mask_of([brow])
    shadow(c, bm, (0, 12), 12, 170)
    paint(c, gradient(SILVER_HI, SILVER_LO, True, 0.15, 0.42), bm)
    for sx, sy in ((330, 215), (470, 190), (610, 205)):
        spike = [(sx - 40, sy + 25), (sx - 120, sy - 70), (sx + 20, sy + 10)]
        paint(c, gradient(SILVER_HI, SILVER_LO, True, 0.1, 0.3), mask_of([spike]))
    lid = bez((860, 470), (700, 700), (380, 730), (150, 575), 40) + \
        bez((150, 575), (380, 690), (690, 660), (860, 470), 40)[1:]
    paint(c, gradient((190, 196, 205), (95, 100, 110), True, 0.55, 0.75), mask_of([lid]))
    clip_onto(base, shrink(c, 0.9, 500, 470, 0, 30), mask_of([], [(78, 78, 922, 922)]))
    return finish(base, "1_ember_eye")


# ---------------------------------------------------------------- 2. Wyrm head
def head():
    c = new_canvas()
    # a dark shield badge
    shield = bez((500, 40), (700, 90), (860, 90), (900, 110), 20) + \
        bez((900, 110), (920, 520), (760, 800), (500, 960), 40)[1:] + \
        bez((500, 960), (240, 800), (80, 520), (100, 110), 40)[1:] + \
        bez((100, 110), (140, 90), (300, 90), (500, 40), 20)[1:]
    sm = mask_of([shield])
    shadow(c, sm, (0, 12), 22, 130)
    paint(c, gradient((150, 156, 166), (60, 64, 72)), sm)
    inner = [(500 + (x - 500) * 0.93, 505 + (y - 505) * 0.93) for x, y in shield]
    paint(c, radial(DARK2, (17, 18, 22), 520, 430, 520), mask_of([inner]))
    # flame from the mouth
    for (fx, fy, w, h, lean, col) in ((760, 640, 60, 150, 0.55, (214, 72, 18)),
                                       (705, 660, 52, 210, 0.45, (240, 110, 30)),
                                       (735, 655, 34, 110, 0.6, (255, 200, 90))):
        fl = flame(fx, fy, w, h, lean)
        fl = [(x, y) for x, y in fl]
        paint(c, col, mask_of([fl]))
    # horns, swept back
    horns = [
        bez((420, 330), (330, 230), (250, 170), (160, 140), 24) + bez((160, 140), (260, 220), (330, 300), (360, 380), 24)[1:],
        bez((380, 360), (280, 310), (200, 300), (120, 300), 24) + bez((120, 300), (210, 330), (290, 370), (330, 410), 24)[1:],
    ]
    for hpoly in horns:
        hm = mask_of([hpoly])
        shadow(c, hm, (6, 8), 8, 150)
        paint(c, gradient(SILVER_HI, (110, 116, 126), False, 0.1, 0.5), hm)
    # head and neck
    outline = [(250, 880), (225, 700), (250, 560), (310, 440), (400, 350), (520, 330), (600, 360),
               (700, 390), (800, 410), (850, 440), (840, 480), (760, 500), (690, 505),
               (640, 540), (720, 560), (790, 585), (770, 625), (690, 640), (580, 640),
               (520, 690), (470, 780), (440, 880)]
    sharp = {0, 9, 16, 21}
    hp = smooth(outline, sharp, 3)
    hm = mask_of([hp])
    shadow(c, hm, (8, 12), 14, 170)
    paint(c, gradient(SILVER_HI, SILVER_LO, False, 0.25, 0.8), hm)
    # spines down the neck
    for i in range(5):
        y = 470 + i * 85
        x = 285 - i * 8 + (0 if i < 2 else -10)
        sp = [(x + 10, y), (x - 70 + i * 4, y + 15), (x + 5, y + 55)]
        paint(c, (200, 205, 212), mask_of([sp]))
    # mouth gap and teeth
    gap = smooth([(690, 505), (640, 540), (720, 560), (600, 560), (560, 540)], {0, 2}, 2)
    paint(c, (22, 22, 26), mask_of([gap]))
    for tx in (700, 740, 775):
        paint(c, (245, 246, 248), mask_of([[(tx, 500), (tx + 14, 500), (tx + 6, 530)]]))
    # brow ridge and eye
    paint(c, (150, 156, 166), mask_of([smooth([(480, 400), (620, 395), (690, 425), (600, 420), (520, 425)], {2}, 2)]))
    eye_poly = smooth([(560, 430), (620, 425), (650, 440), (610, 452), (570, 448)], {2}, 2)
    glow = mask_of([eye_poly]).filter(ImageFilter.GaussianBlur(10 * S))
    paint(c, (255, 120, 30), glow)
    paint(c, (255, 150, 40), mask_of([eye_poly]))
    # nostril and jaw line
    paint(c, (70, 74, 82), mask_of([], [(795, 425, 820, 440)]))
    d = ImageDraw.Draw(c)
    d.line(P(smooth([(470, 600), (560, 620), (640, 610)], set(), 2)[:-1]), fill=(120, 126, 136), width=7 * S)
    return finish(c, "2_wyrm_head")


# ---------------------------------------------------------------- 3. Wing and die
def wing_die():
    c = new_canvas()
    # a d20 seen face-on: a hexagon with its triangles
    hexa = [(500 + 430 * math.cos(math.radians(a)), 500 + 430 * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    hm = mask_of([hexa])
    shadow(c, hm, (0, 12), 22, 130)
    paint(c, gradient((150, 156, 166), (60, 64, 72)), hm)
    inner = [(500 + (x - 500) * 0.93, 500 + (y - 500) * 0.93) for x, y in hexa]
    paint(c, radial(DARK2, (17, 18, 22), 500, 430, 520), mask_of([inner]))
    tri = [(500, 230), (735, 640), (265, 640)]
    d = ImageDraw.Draw(c)
    for a, b in ((inner[0], tri[0]), (inner[1], tri[0]), (inner[1], tri[1]), (inner[2], tri[1]),
                 (inner[3], tri[1]), (inner[3], tri[2]), (inner[4], tri[2]), (inner[5], tri[2]),
                 (inner[5], tri[0])):
        d.line(P([a, b]), fill=(48, 50, 58), width=6 * S)
    # the front face, glowing ember
    tm = mask_of([tri])
    paint(c, (255, 120, 30), tm.filter(ImageFilter.GaussianBlur(26 * S)).point(lambda v: v * 120 // 255))
    paint(c, radial(EMBER_HI, EMBER_LO, 500, 470, 300), tm)
    # a dragon wing sweeping over it: an arm with fingers and scalloped webbing
    arm = [(170, 760), (330, 520), (520, 300), (700, 200), (820, 180)]
    fingers = [(820, 180), (850, 420), (800, 560), (700, 660)]
    web = [(170, 760), (330, 520), (520, 300), (700, 200), (820, 180), (850, 420)]
    edge = []
    joints = [(850, 420), (800, 560), (700, 660), (520, 760), (300, 800), (170, 760)]
    for (x0, y0), (x1, y1) in zip(joints, joints[1:]):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        # pull the scallop toward the arm's root
        cx, cy = mx + (450 - mx) * 0.28, my + (420 - my) * 0.28
        edge += bez((x0, y0), (cx, cy), (cx, cy), (x1, y1), 18)[1:]
    wing = web + edge
    wm = mask_of([wing])
    shadow(c, wm, (10, 14), 16, 170)
    paint(c, gradient(SILVER_HI, SILVER_LO, False, 0.2, 0.9), wm)
    # wing bones
    for (fx, fy) in ((850, 420), (800, 560), (700, 660), (520, 760), (300, 800)):
        d.line(P([(820, 180), (fx, fy)]) if fx > 650 else P([(520, 300), (fx, fy)]),
               fill=(120, 126, 136), width=9 * S)
    d.line(P(arm), fill=(245, 246, 248), width=16 * S, joint="curve")
    paint(c, (245, 246, 248), mask_of([[(820, 180), (880, 120), (840, 200)]]))
    return finish(c, "3_wing_die")


if __name__ == "__main__":
    eye(); head(); wing_die()
    print("ok")
