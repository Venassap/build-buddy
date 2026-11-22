import math
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from draw import *          # noqa
from concepts import SILVER_HI, SILVER_LO, DARK2, EMBER_HI, EMBER_LO
from concepts2 import frame


def along(p0, p1, p2, p3, t):
    a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
    x = a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0]
    y = a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]
    # the tangent, for the normal
    dx = 3 * (1 - t) ** 2 * (p1[0] - p0[0]) + 6 * (1 - t) * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0])
    dy = 3 * (1 - t) ** 2 * (p1[1] - p0[1]) + 6 * (1 - t) * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1])
    n = math.hypot(dx, dy) or 1
    return (x, y), (-dy / n, dx / n)


def quill(lay, shaft, vane_start=0.22, wide=(95, 70), notches=((0.55, 1), (0.72, -1), (0.4, -1)),
          membrane=False):
    """A feather along a curved shaft (nib first). wide: (left, right) half-widths.
    notches: (t, side) little V-splits in the vane. membrane: a dragon-wing vane,
    with bones and a scalloped edge, instead of a feather's."""
    p0, p1, p2, p3 = shaft
    steps = 90
    left, right = [], []
    for i in range(steps + 1):
        t = vane_start + (1 - vane_start) * i / steps
        (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
        u = (t - vane_start) / (1 - vane_start)
        prof = math.sin(math.pi * min(1, u * 1.05) ** 0.8) * (1 - 0.25 * u)
        wl, wr = wide[0] * prof, wide[1] * prof
        if membrane:            # scallops between the bones
            wl *= 0.66 + 0.34 * abs(math.cos(u * math.pi * 4.5)) ** 0.6
        for (tn, side) in notches:
            if side == 1 and abs(t - tn) < 0.035:
                wl *= 0.55 + 0.45 * abs(t - tn) / 0.035
            if side == -1 and abs(t - tn) < 0.035:
                wr *= 0.55 + 0.45 * abs(t - tn) / 0.035
        left.append((x + nx * wl, y + ny * wl))
        right.append((x - nx * wr, y - ny * wr))
    vane = left + right[::-1]
    vm = mask_of([vane])
    shadow(lay, vm, (8, 12), 14, 170)
    paint(lay, gradient(SILVER_HI, SILVER_LO, False, 0.15, 0.85), vm)
    d = ImageDraw.Draw(lay)
    # barbs (or wing bones), angled back toward the tip
    if membrane:
        bones = Image.new("L", lay.size, 0)
        db = ImageDraw.Draw(bones)
        for k in range(1, 5):
            t = vane_start + (1 - vane_start) * (k - 0.35) / 4.5
            (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
            (tx, ty), _ = along(p0, p1, p2, p3, min(1, t + 0.1))
            db.line([x * S, y * S, (x + nx * wide[0] + (tx - x) * 0.5) * S, (y + ny * wide[0] + (ty - y) * 0.5) * S],
                    fill=255, width=8 * S)
        bones.paste(0, (0, 0), Image.eval(vm, lambda v: 255 - v))
        paint(lay, (118, 124, 134), bones)
    else:
        line = Image.new("L", lay.size, 0)
        dl = ImageDraw.Draw(line)
        for k in range(26):
            t = vane_start + 0.03 + (1 - vane_start - 0.06) * k / 25
            (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
            (tx, ty), _ = along(p0, p1, p2, p3, min(1, t + 0.08))
            for sgn, w in ((1, wide[0]), (-1, wide[1])):
                dl.line([x * S, y * S, (x + sgn * nx * w + (tx - x) * 0.6) * S,
                         (y + sgn * ny * w + (ty - y) * 0.6) * S], fill=90, width=3 * S)
        line.paste(0, (0, 0), Image.eval(vm, lambda v: 255 - v))
        paint(lay, (110, 116, 126), line)
    # the shaft
    pts = [along(p0, p1, p2, p3, i / 60)[0] for i in range(61)]
    d.line(P(pts[int(60 * 0.15):]), fill=(250, 250, 252), width=13 * S, joint="curve")
    # the nib: a tapered point, its slit, glowing hot
    (nx0, ny0), (qx, qy) = along(p0, p1, p2, p3, 0.0)
    (bx, by), (mx, my) = along(p0, p1, p2, p3, 0.17)
    nib = [(nx0, ny0), (bx + mx * 34, by + my * 34), (bx - mx * 34, by - my * 34)]
    glow = mask_of([nib]).filter(ImageFilter.GaussianBlur(22 * S))
    paint(lay, (255, 120, 30), glow)
    paint(lay, radial(EMBER_HI, EMBER_LO, nx0, ny0, 120), mask_of([nib]))
    d.line(P([(nx0 * 0.4 + bx * 0.6, ny0 * 0.4 + by * 0.6), (bx, by)]), fill=(120, 40, 8), width=4 * S)


def ember_trail(lay, start, pts, k=1.0):
    """The glowing stroke the nib has just written."""
    path = bez(start, *pts, 400)
    m = Image.new("L", lay.size, 0)
    dm = ImageDraw.Draw(m)
    for i, (x, y) in enumerate(path):
        w = (3 + 20 * (1 - i / len(path)) ** 1.3) * k     # thick at the nib, thinning out
        dm.ellipse([(x - w) * S, (y - w) * S, (x + w) * S, (y + w) * S], fill=255)
    paint(lay, (255, 120, 30), m.filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: v * 150 // 255))
    paint(lay, gradient(EMBER_HI, EMBER_LO, False, 0.2, 0.8), m)


def hexagon(r=440):
    return [(500 + r * math.cos(math.radians(a)), 500 + r * math.sin(math.radians(a))) for a in range(-90, 270, 60)]


def d20_lines(lay, inner_hex):
    tri = [(500, 230), (735, 640), (265, 640)]
    d = ImageDraw.Draw(lay)
    h = inner_hex
    for a, b in ((h[0], tri[0]), (h[1], tri[0]), (h[1], tri[1]), (h[2], tri[1]), (h[3], tri[1]),
                 (h[3], tri[2]), (h[4], tri[2]), (h[5], tri[2]), (h[5], tri[0]),
                 (tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
        d.line(P([a, b]), fill=(46, 48, 56), width=6 * S)


# ---------------------------------------------------------------- 4. Ember Quill
def ember_quill():
    c = new_canvas()
    hexa = hexagon()
    inner = frame(c, hexa, 0.93)
    L = layer()
    d20_lines(L, [(500 + (x - 500) * 0.93, 500 + (y - 500) * 0.93) for x, y in hexa])
    ember_trail(L, (300, 760), ((380, 800), (520, 790), (640, 735)))
    quill(L, ((290, 770), (400, 560), (590, 330), (810, 150)), 0.2, (165, 120))
    clip_onto(c, L, inner)
    return finish(c, "4_ember_quill")


# ---------------------------------------------------------------- 5. Dragon Quill
def dragon_quill():
    c = new_canvas()
    inner = frame(c, [(500 + 450 * math.cos(math.radians(a)), 500 + 450 * math.sin(math.radians(a)))
                      for a in range(0, 360, 3)], 0.94)
    L = layer()
    ember_trail(L, (280, 770), ((360, 820), (520, 815), (660, 760)))
    quill(L, ((280, 770), (360, 560), (560, 330), (790, 165)), 0.2, (200, 85),
          notches=(), membrane=True)
    # a claw on the quill's top, like a wing's thumb
    paint(L, (250, 250, 252), mask_of([[(790, 170), (860, 120), (815, 200)]]))
    clip_onto(c, L, inner)
    return finish(c, "5_dragon_quill")


if __name__ == "__main__":
    ember_quill(); dragon_quill()
    print("ok")
