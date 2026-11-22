"""The Arelith Buddy logo: the Ember Quill, in the Dragon Quill's minimal circle.
Original, drawn from scratch. small=True: a bolder, simpler drawing for 40 px and under."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from draw import *          # noqa
from concepts import SILVER_HI, SILVER_LO, EMBER_HI, EMBER_LO
from concepts3 import along, ember_trail
from final_quill import circle_pts

OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def ember_quill(small=False):
    c = new_canvas()
    rim = 50 if small else 30
    outer = mask_of([circle_pts(460)])
    shadow(c, outer, (0, 10), 20, 120)
    paint(c, gradient((176, 182, 192), (70, 74, 82)), outer)
    inner = mask_of([circle_pts(460 - rim)])
    paint(c, radial((44, 46, 53), (15, 16, 20), 420, 380, 520), inner)
    L = layer()
    shaft = ((290, 770), (395, 560), (590, 330), (805, 155))
    p0, p1, p2, p3 = shaft
    ember_trail(L, (290, 772), ((365, 830), (530, 825), (690, 762)), 2.0 if small else 1.25)
    # a feather: full, a little narrower on the leading side, with a few
    # splits in the vane (fewer, wider ones when small)
    vane_start, lw, rw = 0.2, 150, 118
    notches = (((0.62, 1), (0.47, -1)) if small else
               ((0.42, 1), (0.66, 1), (0.52, -1), (0.78, -1)))
    width = 0.045 if small else 0.032
    steps = 200
    left, right = [], []
    for i in range(steps + 1):
        t = vane_start + (1 - vane_start) * i / steps
        (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
        u = (t - vane_start) / (1 - vane_start)
        prof = math.sin(math.pi * min(1, u * 1.03) ** 0.8) * (1 - 0.22 * u)
        wl, wr = lw * prof, rw * prof
        for (tn, side) in notches:
            k = abs(t - tn) / width
            if k < 1:
                cut = 0.5 + 0.5 * k
                if side == 1:
                    wl *= cut
                else:
                    wr *= cut
        left.append((x + nx * wl, y + ny * wl))
        right.append((x - nx * wr, y - ny * wr))
    vane = left + right[::-1]
    vm = mask_of([vane])
    shadow(L, vm, (10, 14), 16, 180)
    paint(L, gradient(SILVER_HI, SILVER_LO, False, 0.25, 0.85), vm)
    # a soft highlight along the upper side
    hl = mask_of([right[8:] + [along(p0, p1, p2, p3, vane_start + (1 - vane_start) * (1 - k / 40))[0]
                               for k in range(41)][::-1]])
    paint(L, (255, 255, 255), hl.filter(ImageFilter.GaussianBlur(6 * S)).point(lambda v: v * 60 // 255))
    if not small:
        # fine barbs, angled toward the tip
        barbs = Image.new("L", L.size, 0)
        db = ImageDraw.Draw(barbs)
        for k in range(30):
            t = vane_start + 0.03 + (1 - vane_start - 0.07) * k / 29
            (x, y), (nx, ny) = along(p0, p1, p2, p3, t)
            (tx, ty), _ = along(p0, p1, p2, p3, min(1, t + 0.08))
            for sgn, w in ((1, lw), (-1, rw)):
                db.line([x * S, y * S, (x + sgn * nx * w + (tx - x) * 0.7) * S,
                         (y + sgn * ny * w + (ty - y) * 0.7) * S], fill=80, width=3 * S)
        barbs.paste(0, (0, 0), Image.eval(vm, lambda v: 255 - v))
        paint(L, (112, 118, 128), barbs)
    # the shaft, bright, tapering to the tip
    d = ImageDraw.Draw(L)
    pts = [along(p0, p1, p2, p3, i / 80)[0] for i in range(81)]
    for i in range(int(80 * 0.15), 80):
        w = (16 if small else 13) * (1 - 0.6 * i / 80)
        d.line(P([pts[i], pts[i + 1]]), fill=(252, 252, 253), width=max(2, int(w * S)))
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
    big = ember_quill(False)
    little = ember_quill(True)
    big.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "ember_1024.png"))
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "ember_512.png"))
    for n in (128, 64):
        big.resize((n, n), Image.LANCZOS).save(os.path.join(OUT, f"ember_{n}.png"))
    for n in (40, 32, 16):
        little.resize((n, n), Image.LANCZOS).save(os.path.join(OUT, f"ember_{n}.png"))
    from PIL import Image as I, ImageDraw as D
    sheet = I.new("RGB", (1180, 560), (32, 33, 38))
    b = I.open(os.path.join(OUT, "ember_512.png"))
    sheet.paste(b, (20, 24), b)
    d = D.Draw(sheet)
    for row, bg in enumerate(((24, 25, 29), (236, 238, 242))):
        y = 60 + row * 240
        d.rectangle([560, y, 1160, y + 200], fill=bg)
        x = 590
        for n in (128, 64, 40, 32, 16):
            im = I.open(os.path.join(OUT, f"ember_{n}.png"))
            sheet.paste(im, (x, y + (200 - n) // 2), im)
            x += n + 36
    sheet.save(os.path.join(OUT, "ember_sheet.png"))
    print("ok")
