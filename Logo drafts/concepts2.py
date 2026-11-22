import math
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from draw import *          # noqa
import concepts             # the eye
from concepts import SILVER_HI, SILVER_LO, DARK2, EMBER_HI, EMBER_LO


def frame(c, outline, rim=0.93, centre=(500, 500)):
    """A silver-rimmed dark badge in this outline; returns the inner mask."""
    m = mask_of([outline])
    shadow(c, m, (0, 12), 22, 130)
    paint(c, gradient((160, 166, 176), (60, 64, 72)), m)
    cx, cy = centre
    inner = [(cx + (x - cx) * rim, cy + (y - cy) * rim) for x, y in outline]
    im = mask_of([inner])
    paint(c, radial(DARK2, (16, 17, 21), cx, cy - 70, 520), im)
    return im


def fire(lay, base, angle, scale=1.0):
    """Three tongues of fire from base, pointing along angle (0 = up)."""
    bx, by = base
    for (dx, w, h, lean, col) in ((0, 70, 230, 0.25, (205, 62, 14)),
                                  (-10, 55, 300, -0.1, (238, 104, 26)),
                                  (8, 34, 170, 0.2, (255, 196, 86))):
        fl = flame(bx + dx * scale, by, w * scale, h * scale, lean)
        paint(lay, col, mask_of([rot(fl, bx, by, angle)]))


# ---------------------------------------------------------------- 2. Wyrm head
def head():
    c = new_canvas()
    shield = bez((500, 40), (700, 90), (860, 90), (905, 110), 20) + \
        bez((905, 110), (925, 520), (760, 800), (500, 965), 40)[1:] + \
        bez((500, 965), (240, 800), (75, 520), (95, 110), 40)[1:] + \
        bez((95, 110), (140, 90), (300, 90), (500, 40), 20)[1:]
    inner = frame(c, shield, 0.92, (500, 505))
    L = layer()
    # fire out of the open mouth, up and to the right
    fire(L, (770, 560), 62, 1.0)
    # two horns, swept back
    for hpoly in (bez((430, 330), (340, 220), (250, 150), (130, 110), 24) +
                  bez((130, 110), (250, 200), (320, 290), (360, 390), 24)[1:],
                  bez((380, 370), (290, 320), (200, 300), (90, 300), 24) +
                  bez((90, 300), (200, 340), (280, 380), (320, 430), 24)[1:]):
        hm = mask_of([hpoly])
        shadow(L, hm, (6, 8), 8, 150)
        paint(L, gradient(SILVER_HI, (110, 116, 126), False, 0.1, 0.45), hm)
    # head and neck, one smoothed outline (sharp at the snout and jaw tips)
    outline = [(215, 1000), (205, 760), (240, 580), (300, 450), (400, 350), (520, 325), (610, 355),
               (710, 385), (805, 405), (860, 440), (845, 480), (770, 495), (700, 500),
               (650, 530), (735, 560), (805, 590), (780, 628), (700, 642), (590, 645),
               (530, 700), (480, 800), (455, 1000)]
    hp = smooth(outline, {0, 9, 15, 21}, 3)
    hm = mask_of([hp])
    shadow(L, hm, (10, 12), 14, 180)
    paint(L, gradient(SILVER_HI, SILVER_LO, False, 0.25, 0.75), hm)
    # spines down the back of the neck
    for i in range(5):
        y = 460 + i * 95
        x = 268 - i * 14
        paint(L, (205, 210, 218), mask_of([[(x + 14, y - 10), (x - 85 + i * 6, y + 12), (x + 10, y + 60)]]))
    # the open mouth, teeth, eye
    gap = smooth([(700, 500), (650, 530), (735, 560), (615, 565), (570, 545)], {0, 2}, 2)
    paint(L, (20, 20, 24), mask_of([gap]))
    for tx in (712, 752, 790):
        paint(L, (248, 248, 250), mask_of([[(tx, 494), (tx + 16, 494), (tx + 7, 530)]]))
    for tx in (690, 730):
        paint(L, (248, 248, 250), mask_of([[(tx, 565), (tx + 16, 567), (tx + 9, 538)]]))
    paint(L, (140, 146, 156), mask_of([smooth([(470, 395), (620, 388), (700, 422), (600, 415), (510, 425)], {2}, 2)]))
    eye_poly = smooth([(555, 432), (625, 425), (660, 442), (615, 456), (570, 452)], {2}, 2)
    paint(L, (255, 120, 30), mask_of([eye_poly]).filter(ImageFilter.GaussianBlur(12 * S)))
    paint(L, (255, 160, 50), mask_of([eye_poly]))
    paint(L, (60, 64, 72), mask_of([], [(805, 420, 830, 436)]))
    d = ImageDraw.Draw(L)
    d.line(P([(480, 605), (560, 622), (650, 612)]), fill=(125, 131, 141), width=7 * S, joint="curve")
    clip_onto(c, shrink(L, 0.8, 500, 560, -70, 40), inner)
    return finish(c, "2_wyrm_head")


# ---------------------------------------------------------------- 3. Winged die
def wing_shape():
    """The left wing: from a root beside the die, up to the wrist and tip,
    then a scalloped edge back between the finger bones."""
    root, wrist, tip = (380, 560), (230, 300), (95, 175)
    fingers = [(70, 330), (85, 480), (150, 600), (260, 660)]
    top = bez(root, (330, 430), (280, 340), wrist, 16) + bez(wrist, (190, 250), (150, 210), tip, 12)[1:]
    edge = []
    pts = [tip] + fingers + [(370, 640)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        cx, cy = mx + (wrist[0] - mx) * 0.3, my + (wrist[1] - my) * 0.3
        edge += bez((x0, y0), (cx, cy), (cx, cy), (x1, y1), 16)[1:]
    return top + edge, wrist, tip, fingers


def wing_die():
    c = new_canvas()
    badge = [(500 + 440 * math.cos(math.radians(a)), 500 + 440 * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    inner = frame(c, badge, 0.93)
    L = layer()
    wing, wrist, tip, fingers = wing_shape()
    for side in (wing, mirror(wing)):
        wm = mask_of([side])
        shadow(L, wm, (8, 12), 14, 170)
        paint(L, gradient(SILVER_HI, SILVER_LO, True, 0.2, 0.8), wm)
    d = ImageDraw.Draw(L)
    for flip in (False, True):
        f = (lambda p: mirror([p])[0]) if flip else (lambda p: p)
        for fx in fingers:
            d.line(P([f(wrist), f(fx)]), fill=(118, 124, 134), width=8 * S)
        d.line(P([f((380, 560)), f((330, 430)), f(wrist), f(tip)]), fill=(250, 250, 252), width=14 * S, joint="curve")
        paint(L, (250, 250, 252), mask_of([[f(tip), f((60, 140)), f((115, 190))]]))
    # the die's face: a glowing triangle with its facets
    tri = [(500, 255), (700, 640), (300, 640)]
    tm = mask_of([tri])
    paint(L, (255, 120, 30), tm.filter(ImageFilter.GaussianBlur(30 * S)).point(lambda v: v * 140 // 255))
    shadow(L, tm, (6, 10), 10, 160)
    paint(L, radial(EMBER_HI, EMBER_LO, 500, 470, 300), tm)
    mid = (500, 515)
    for corner in tri:
        d.line(P([mid, corner]), fill=(196, 70, 16), width=5 * S)
    # the lower facets of the die, in shadow
    for poly, col in (([(300, 640), (700, 640), (500, 800)], (60, 62, 70)),):
        paint(L, col, mask_of([poly]))
    d.line(P([(300, 640), (500, 800), (700, 640)]), fill=(96, 100, 110), width=5 * S)
    clip_onto(c, shrink(L, 0.86, 500, 500, 0, 10), inner)
    return finish(c, "3_winged_die")


if __name__ == "__main__":
    concepts.eye(); head(); wing_die()
    from PIL import Image as I
    ims = [I.open(os.path.join(OUT, n + ".png")) for n in ("1_ember_eye", "2_wyrm_head", "3_winged_die")]
    sheet = I.new("RGB", (512 * 3 + 40, 512 + 20), (32, 33, 38))
    for i, im in enumerate(ims):
        sheet.paste(im, (10 + i * 522, 10), im)
    sheet.save(os.path.join(OUT, "sheet.png"))
    print("ok")
