"""The Build Buddy logo: the Forge Hammer, in Arelith Buddy's Ember Quill circle.
Original, drawn from scratch. small=True: a bolder, simpler drawing for 40 px and under."""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import *          # noqa
from concepts import SILVER_HI, SILVER_LO, EMBER_HI, EMBER_LO
from build_emblems import badge

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE


def forge_hammer(small=False):
    c = new_canvas()
    inner = badge(c, small)
    L = layer()
    # the handle, on the quill's diagonal: grip at the lower left
    gx, gy = 280, 800                    # the grip's end
    cx, cy = 610, 380                    # the head's centre
    ang = math.atan2(cy - gy, cx - gx)
    ux, uy = math.cos(ang), math.sin(ang)        # up the handle
    vx, vy = -uy, ux                             # across it (toward the striking face)
    length = math.hypot(cx - gx, cy - gy)

    def at(a, b, o=(gx, gy)):
        return (o[0] + ux * a + vx * b, o[1] + uy * a + vy * b)

    w0, w1 = (40, 30) if small else (34, 24)     # thicker at the grip, slimmer at the neck
    handle = [at(0, w0), at(length - 40, w1), at(length - 40, -w1), at(0, -w0)]
    hm = mask_of([handle])
    shadow(L, hm, (10, 14), 14, 180)
    paint(L, gradient((214, 218, 224), (104, 110, 120), True, 0.35, 0.85), hm)
    d = ImageDraw.Draw(L)
    # a bright line down the lit side of the handle
    d.line(P([at(30, -w0 * 0.45), at(length - 60, -w1 * 0.45)]), fill=(250, 250, 252), width=(8 if small else 6) * S)
    if not small:                                # leather wraps on the grip, and an end cap
        for k in range(5):
            a = 40 + k * 34
            wrap = [at(a, w0 + 4), at(a + 18, w0 + 3), at(a + 18, -w0 - 3), at(a, -w0 - 4)]
            paint(L, (88, 92, 100), mask_of([wrap]))
        cap = [at(-14, w0 + 8), at(14, w0 + 8), at(14, -w0 - 8), at(-14, -w0 - 8)]
        silver_cap = mask_of([smooth(cap, set(), 2)])
        paint(L, gradient(SILVER_HI, SILVER_LO, True, 0.5, 0.9), silver_cap)
    # the collar where the handle meets the head
    collar = [at(length - 110, w1 + 14), at(length - 70, w1 + 14), at(length - 70, -w1 - 14), at(length - 110, -w1 - 14)]
    paint(L, gradient(SILVER_HI, SILVER_LO, True, 0.3, 0.6), mask_of([smooth(collar, set(), 2)]))

    # the head: a block across the handle's end; the striking face (lower right)
    # flared a little and glowing, the back slightly tapered
    def h(a, b):
        return at(a, b, (cx, cy))
    face_w, back_w, half = 82, 70, 200
    head = [h(-face_w, half), h(face_w, half), h(face_w * 0.92, half - 30), h(back_w, -half + 30),
            h(back_w * 0.8, -half), h(-back_w * 0.8, -half), h(-back_w, -half + 30), h(-face_w * 0.92, half - 30)]
    hdm = mask_of([head])
    shadow(L, hdm, (12, 16), 18, 190)
    # lit from the upper left: the top long side bright, the lower one darker
    paint(L, gradient((236, 238, 242), (96, 102, 112), False, 0.3, 0.75), hdm)
    top_edge = [h(-face_w * 0.92, half - 30), h(-back_w, -half + 30), h(-back_w * 0.55, -half + 34),
                h(-face_w * 0.6, half - 34)]
    paint(L, (252, 252, 253), mask_of([top_edge]).filter(ImageFilter.GaussianBlur(4 * S)))
    if not small:                                # a bevel line near the face
        d.line(P([h(-face_w * 0.9, half - 46), h(face_w * 0.9, half - 46)]), fill=(150, 156, 166), width=5 * S)
    # the striking face, white hot
    face = [h(-face_w, half), h(face_w, half), h(face_w, half - 24), h(-face_w, half - 24)]
    fm = mask_of([face])
    paint(L, (255, 140, 40), fm.filter(ImageFilter.GaussianBlur(24 * S)))
    paint(L, gradient(EMBER_HI, EMBER_LO, False, 0.55, 0.75), fm)
    # sparks fanning off the face
    ox, oy = h(0, half + 22)
    toward = math.degrees(math.atan2(vy, vx))
    rnd = random.Random(11)
    m = Image.new("L", L.size, 0)
    dm = ImageDraw.Draw(m)
    n = 8 if small else 16
    for i in range(n):
        a = math.radians(toward - 70 + 140 * (i + 0.3 + rnd.random() * 0.4) / n)
        r0 = 18 + 30 * rnd.random()
        r1 = r0 + (95 + 95 * rnd.random()) * (1.1 if small else 1)
        wd = (16 if small else 8) * (0.7 + 0.5 * rnd.random())
        x0, y0 = ox + r0 * math.cos(a), oy + r0 * math.sin(a)
        x1, y1 = ox + r1 * math.cos(a), oy + r1 * math.sin(a)
        # a streak that thins toward its end
        for k in range(12):
            t0, t1 = k / 12, (k + 1) / 12
            ww = max(1.5, wd * (1 - 0.75 * t0))
            dm.line([(x0 + (x1 - x0) * t0) * S, (y0 + (y1 - y0) * t0) * S,
                     (x0 + (x1 - x0) * t1) * S, (y0 + (y1 - y0) * t1) * S], fill=255, width=int(ww * S))
        if not small and rnd.random() < 0.6:     # a few loose sparks past the streaks
            rr = r1 + 30 + 40 * rnd.random()
            px, py = ox + rr * math.cos(a + 0.05), oy + rr * math.sin(a + 0.05)
            dm.ellipse([(px - 5) * S, (py - 5) * S, (px + 5) * S, (py + 5) * S], fill=255)
    paint(L, (255, 120, 30), m.filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: v * 160 // 255))
    paint(L, radial(EMBER_HI, EMBER_LO, ox, oy, 300), m)
    clip_onto(c, shrink(L, 0.86 if not small else 0.9, 500, 520, -55, 10), inner)
    return c


if __name__ == "__main__":
    big, little = forge_hammer(False), forge_hammer(True)
    big.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "hammer_1024.png"))
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "hammer_512.png"))
    sizes = {}
    for n in (128, 64, 40, 32, 16):
        sizes[n] = (big if n >= 64 else little).resize((n, n), Image.LANCZOS)
        sizes[n].save(os.path.join(OUT, f"hammer_{n}.png"))
    # beside Arelith Buddy's logo
    ab = Image.open(r"C:\Users\harry\Arelith Buddy\arelith_buddy_logo.png")
    sheet = Image.new("RGB", (1180, 900), (32, 33, 38))
    hb = big.resize((420, 420), Image.LANCZOS)
    sheet.paste(ab.resize((300, 300), Image.LANCZOS), (40, 80), ab.resize((300, 300), Image.LANCZOS))
    sheet.paste(hb, (360, 20), hb)
    d = ImageDraw.Draw(sheet)
    from PIL import ImageFont
    font = ImageFont.truetype("segoeui.ttf", 26)
    d.text((95, 400), "Arelith Buddy", fill=(150, 156, 166), font=font)
    d.text((490, 450), "Build Buddy", fill=(230, 232, 236), font=font)
    for row, bg in enumerate(((24, 25, 29), (236, 238, 242))):
        y = 520 + row * 180
        d.rectangle([20, y, 1160, y + 160], fill=bg)
        x = 50
        for n in (128, 64, 40, 32, 16):
            sheet.paste(sizes[n], (x, y + (160 - n) // 2), sizes[n])
            x += n + 40
        x += 40
        for n in (64, 32, 16):                   # the pair, as they'd sit on a taskbar
            q = ab.resize((n, n), Image.LANCZOS)
            sheet.paste(q, (x, y + (160 - n) // 2), q)
            sheet.paste(sizes[n], (x + n + 10, y + (160 - n) // 2), sizes[n])
            x += 2 * n + 50
    sheet.save(os.path.join(OUT, "Forge Hammer - sizes.png"))
    print("ok")
