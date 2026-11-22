"""The Arelith Buddy logo: the Dragon Quill. Original, drawn from scratch.
small=True draws a bolder, simpler version for 40 px and under."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from draw import *          # noqa
from concepts import SILVER_HI, SILVER_LO, DARK2, EMBER_HI, EMBER_LO
from concepts3 import along, ember_trail

OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def circle_pts(r, cx=500, cy=500, step=2):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(0, 360, step)]


def dragon_quill(small=False):
    c = new_canvas()
    # the badge: a silver ring, a dark centre lit from the upper left
    rim = 50 if small else 30
    outer = mask_of([circle_pts(460)])
    shadow(c, outer, (0, 10), 20, 120)
    paint(c, gradient((176, 182, 192), (70, 74, 82)), outer)
    inner = mask_of([circle_pts(460 - rim)])
    paint(c, radial((44, 46, 53), (15, 16, 20), 420, 380, 520), inner)
    L = layer()
    shaft = ((285, 765), (365, 560), (560, 330), (790, 165))
    p0, p1, p2, p3 = shaft
    # the fire it writes
    if small:
        ember_trail(L, (285, 770), ((360, 835), (540, 830), (700, 760)), 2.0)
    else:
        ember_trail(L, (285, 770), ((365, 825), (530, 820), (680, 762)), 1.25)
    # the wing-feather: a smooth leading edge, three scallops on the trailing edge
    vane_start, lead_w, trail_w = 0.2, 92, (230 if small else 215)
    steps = 160
    lead, trail = [], []
    for i in range(steps + 1):
        t = vane_start + (1 - vane_start) * i / steps
        (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
        u = (t - vane_start) / (1 - vane_start)
        prof = math.sin(math.pi * min(1, u * 1.04) ** 0.85) * (1 - 0.2 * u)
        scallop = 1.0 if small else 0.72 + 0.28 * abs(math.cos(u * math.pi * 3.0 + 0.2)) ** 0.5
        if small:
            scallop = 0.84 + 0.16 * abs(math.cos(u * math.pi * 3.0 + 0.2)) ** 0.5
        trail.append((x + nx * trail_w * prof * scallop, y + ny * trail_w * prof * scallop))
        lead.append((x - nx * lead_w * prof, y - ny * lead_w * prof))
    vane = trail + lead[::-1]
    vm = mask_of([vane])
    shadow(L, vm, (10, 14), 16, 180)
    paint(L, gradient(SILVER_HI, SILVER_LO, False, 0.25, 0.85), vm)
    # a soft highlight along the leading edge
    hl = mask_of([lead[10:] + [along(p0, p1, p2, p3, vane_start + (1 - vane_start) * (1 - k / 40))[0]
                               for k in range(41)][::-1]])
    paint(L, (255, 255, 255), hl.filter(ImageFilter.GaussianBlur(6 * S)).point(lambda v: v * 70 // 255))
    if not small:
        # wing bones from the shaft to each scallop's point
        bones = Image.new("L", L.size, 0)
        db = ImageDraw.Draw(bones)
        for k in (0.26, 0.6, 0.93):
            t = vane_start + (1 - vane_start) * (k * 0.98)
            (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
            (tx, ty), _ = along(p0, p1, p2, p3, min(1, t + 0.14))
            db.line([x * S, y * S, (x + nx * trail_w * 0.95 + (tx - x) * 0.55) * S,
                     (y + ny * trail_w * 0.95 + (ty - y) * 0.55) * S], fill=255, width=7 * S)
        bones.paste(0, (0, 0), Image.eval(vm, lambda v: 255 - v))
        paint(L, (122, 128, 138), bones)
    # the shaft, bright, tapering to the tip
    d = ImageDraw.Draw(L)
    pts = [along(p0, p1, p2, p3, i / 80)[0] for i in range(81)]
    for i in range(int(80 * 0.15), 80):
        w = (16 if small else 13) * (1 - 0.6 * i / 80)
        d.line(P([pts[i], pts[i + 1]]), fill=(252, 252, 253), width=max(2, int(w * S)))
    # the claw at the top: a small hook, like a wing's thumb
    claw = bez((785, 175), (835, 120), (880, 110), (905, 125), 20) + \
        bez((905, 125), (870, 135), (840, 160), (805, 200), 20)[1:]
    # the nib, glowing hot
    (nx0, ny0), _ = along(p0, p1, p2, p3, 0.0)
    (bx, by), (mx, my) = along(p0, p1, p2, p3, 0.17)
    wn = 44 if small else 36
    nib = [(nx0, ny0), (bx + mx * wn, by + my * wn), (bx - mx * wn, by - my * wn)]
    paint(L, (255, 120, 30), mask_of([nib]).filter(ImageFilter.GaussianBlur(26 * S)))
    paint(L, radial(EMBER_HI, EMBER_LO, nx0, ny0, 140), mask_of([nib]))
    if not small:
        d.line(P([(nx0 * 0.45 + bx * 0.55, ny0 * 0.45 + by * 0.55), (bx, by)]), fill=(120, 40, 8), width=5 * S)
    clip_onto(c, shrink(L, 0.88 if not small else 0.9, 520, 470, 0, 0), inner)
    return c


if __name__ == "__main__":
    big = dragon_quill(False)
    little = dragon_quill(True)
    big.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "quill_1024.png"))
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "quill_512.png"))
    for n in (128, 64):
        big.resize((n, n), Image.LANCZOS).save(os.path.join(OUT, f"quill_{n}.png"))
    for n in (40, 32, 16):
        little.resize((n, n), Image.LANCZOS).save(os.path.join(OUT, f"quill_{n}.png"))
    print("ok")
