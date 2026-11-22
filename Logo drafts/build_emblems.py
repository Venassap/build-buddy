"""Build Buddy logo drafts: Arelith Buddy's circle, rim and ember glow, with a
different emblem. Original, drawn from scratch. small=True: bolder, simpler."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import *          # noqa
from concepts import SILVER_HI, SILVER_LO, EMBER_HI, EMBER_LO
from final_quill import circle_pts

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))


def badge(c, small):
    """Arelith Buddy's badge: a silver ring, a dark centre lit from the upper left."""
    rim = 50 if small else 30
    outer = mask_of([circle_pts(460)])
    shadow(c, outer, (0, 10), 20, 120)
    paint(c, gradient((176, 182, 192), (70, 74, 82)), outer)
    inner = mask_of([circle_pts(460 - rim)])
    paint(c, radial((44, 46, 53), (15, 16, 20), 420, 380, 520), inner)
    return inner


def silver(lay, poly, sharp=(), rounds=2, shade=(0.2, 0.85), horizontal=False):
    m = mask_of([smooth(poly, sharp, rounds) if rounds else poly])
    shadow(lay, m, (10, 14), 16, 180)
    paint(lay, gradient(SILVER_HI, SILVER_LO, not horizontal, *shade), m)
    return m


def sparks(lay, origin, n, spread, length, small, seed=3):
    """A burst of ember sparks: short streaks fanning out from origin."""
    import random
    rnd = random.Random(seed)
    ox, oy = origin
    m = Image.new("L", lay.size, 0)
    d = ImageDraw.Draw(m)
    a0, a1 = spread
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * (i + rnd.random() * 0.6) / n)
        r0 = length * (0.15 + 0.35 * rnd.random())
        r1 = r0 + length * (0.35 + 0.5 * rnd.random()) * (1.3 if small else 1)
        w = (14 if small else 7) * (0.7 + 0.6 * rnd.random())
        x0, y0 = ox + r0 * math.cos(a), oy + r0 * math.sin(a)
        x1, y1 = ox + r1 * math.cos(a), oy + r1 * math.sin(a)
        d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=255, width=int(w * S))
        d.ellipse([(x1 - w / 2) * S, (y1 - w / 2) * S, (x1 + w / 2) * S, (y1 + w / 2) * S], fill=255)
    paint(lay, (255, 120, 30), m.filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: v * 160 // 255))
    paint(lay, radial(EMBER_HI, EMBER_LO, ox, oy, length * 1.3), m)


def ember_glow(lay, poly, blur=26):
    m = mask_of([poly])
    paint(lay, (255, 120, 30), m.filter(ImageFilter.GaussianBlur(blur * S)))
    return m


# ---------------------------------------------------------------- A. Forge hammer
def hammer(small=False):
    c = new_canvas()
    inner = badge(c, small)
    L = layer()
    # the handle, diagonal like the quill
    hx0, hy0, hx1, hy1 = 285, 790, 600, 400
    ang = math.atan2(hy1 - hy0, hx1 - hx0)
    nx, ny = -math.sin(ang), math.cos(ang)
    hw = 34 if small else 28
    handle = [(hx0 + nx * hw * 0.85, hy0 + ny * hw * 0.85), (hx1 + nx * hw, hy1 + ny * hw),
              (hx1 - nx * hw, hy1 - ny * hw), (hx0 - nx * hw * 0.85, hy0 - ny * hw * 0.85)]
    silver(L, handle, set(), 0, (0.3, 0.9))
    d = ImageDraw.Draw(L)
    if not small:                               # leather wraps on the grip
        for k in (0.08, 0.16, 0.24, 0.32):
            x, y = hx0 + (hx1 - hx0) * k, hy0 + (hy1 - hy0) * k
            d.line(P([(x + nx * hw * 1.05, y + ny * hw * 1.05), (x - nx * hw * 1.05, y - ny * hw * 1.05)]),
                   fill=(110, 116, 126), width=10 * S)
    # the head: a block across the end of the handle, one face flat, one tapered
    cx, cy = 625, 370
    ux, uy = math.cos(ang), math.sin(ang)       # along the handle
    vx, vy = nx, ny                             # across it
    def at(a, b):
        return (cx + ux * a + vx * b, cy + uy * a + vy * b)
    head = [at(-70, 190), at(70, 190), at(80, 120), at(60, -150), at(-60, -150), at(-80, 120)]
    silver(L, head, {0, 1, 3, 4}, 1, (0.15, 0.75), horizontal=True)
    face = [at(-70, 190), at(70, 190), at(66, 165), at(-66, 165)]
    paint(L, (250, 250, 252), mask_of([face]))
    if not small:
        d.line(P([at(-55, 110), at(-45, -130)]), fill=(255, 255, 255, 120), width=6 * S)
    # a hot glow on the striking face, and sparks flying off it
    paint(L, (255, 140, 40), mask_of([face]).filter(ImageFilter.GaussianBlur(18 * S)))
    toward = math.degrees(math.atan2(vy, vx))
    sx, sy = at(0, 215)
    sparks(L, (sx, sy), 9 if small else 15, (toward - 75, toward + 75), 200, small)
    clip_onto(c, shrink(L, 0.9 if not small else 0.94, 500, 520, 0, 0), inner)
    return c


# ---------------------------------------------------------------- B. Anvil
def anvil(small=False):
    c = new_canvas()
    inner = badge(c, small)
    L = layer()
    body = [(250, 455), (330, 420), (780, 420), (780, 500), (650, 520), (620, 610),
            (720, 690), (720, 735), (320, 735), (320, 690), (420, 610), (400, 520),
            (300, 505), (150, 470)]
    silver(L, body, {0, 2, 3, 7, 8}, 2, (0.35, 0.8))
    # the face, catching the light
    paint(L, (250, 250, 252), mask_of([smooth([(330, 420), (780, 420), (780, 445), (330, 445)], {0, 1, 2, 3}, 0)]))
    # a glowing ingot on the face, and sparks off it
    ingot = [(470, 405), (650, 405), (630, 370), (490, 370)]
    sparks(L, (560, 360), 9 if small else 16, (-160, -20), 250, small, seed=7)
    ember_glow(L, ingot, 22)
    paint(L, gradient(EMBER_HI, EMBER_LO, True, 0.36, 0.42), mask_of([ingot]))
    clip_onto(c, shrink(L, 0.9 if not small else 0.95, 500, 560, 0, -10), inner)
    return c


# ---------------------------------------------------------------- C. Sword
def sword(small=False):
    c = new_canvas()
    inner = badge(c, small)
    L = layer()
    # the blade along the quill's diagonal, point up and right
    tip, base = (790, 175), (420, 590)
    ang = math.atan2(tip[1] - base[1], tip[0] - base[0])
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    w = 50 if small else 44
    def at(a, b, o=base):
        return (o[0] + ux * a + nx * b, o[1] + uy * a + ny * b)
    length = math.hypot(tip[0] - base[0], tip[1] - base[1])
    blade = [at(0, w), at(length - 120, w * 0.85), tip, at(length - 120, -w * 0.85), at(0, -w)]
    bm = silver(L, blade, {0, 2, 4}, 0, (0.2, 0.85))
    # an ember edge: the lower edge glows hot, fading toward the point
    edge = [at(0, -w), at(length - 120, -w * 0.85), tip, at(length - 140, -w * 0.55), at(0, -w * 0.6)]
    em = mask_of([edge])
    paint(L, (255, 120, 30), em.filter(ImageFilter.GaussianBlur(18 * S)).point(lambda v: v * 150 // 255))
    paint(L, gradient(EMBER_LO, EMBER_HI, False, 0.35, 0.8), em)
    if not small:                               # the fuller
        d = ImageDraw.Draw(L)
        d.line(P([at(30, w * 0.25), at(length - 200, w * 0.2)]), fill=(140, 146, 156), width=9 * S)
    # crossguard, grip, pommel
    guard = [at(-30, 130), at(10, 130), at(10, -130), at(-30, -130)]
    silver(L, guard, {0, 1, 2, 3}, 0, (0.3, 0.85), horizontal=True)
    grip = [at(-30, 26), at(-170, 24), at(-170, -24), at(-30, -26)]
    silver(L, grip, set(), 0, (0.4, 0.9))
    pom = at(-200, 0)
    r = 46 if small else 40
    paint(L, (255, 120, 30), mask_of([], [(pom[0] - r * 1.6, pom[1] - r * 1.6, pom[0] + r * 1.6, pom[1] + r * 1.6)])
          .filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: v * 150 // 255))
    paint(L, radial(EMBER_HI, EMBER_LO, pom[0] - 10, pom[1] - 10, r * 1.4),
          mask_of([], [(pom[0] - r, pom[1] - r, pom[0] + r, pom[1] + r)]))
    clip_onto(c, shrink(L, 0.9 if not small else 0.93, 520, 470, 0, 0), inner)
    return c


if __name__ == "__main__":
    out = {}
    for name, fn in (("A_hammer", hammer), ("B_anvil", anvil), ("C_sword", sword)):
        big, little = fn(False), fn(True)
        big.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, f"{name}.png"))
        sizes = {n: (big if n >= 64 else little).resize((n, n), Image.LANCZOS) for n in (128, 64, 40, 32, 16)}
        out[name] = sizes
    # a sheet: each draft big, then its icon sizes, beside Arelith Buddy's for the family look
    from PIL import ImageFont
    font = ImageFont.truetype("segoeui.ttf", 28)
    ab = Image.open(os.path.join(os.path.dirname(OUT), "..", "Arelith Buddy", "arelith_buddy_logo.png")) \
        if False else Image.open(r"C:\Users\harry\Arelith Buddy\arelith_buddy_logo.png")
    labels = {"A_hammer": "A  Forge Hammer", "B_anvil": "B  Anvil", "C_sword": "C  Ember Sword"}
    W, H = 4 * 430 + 30, 700
    sheet = Image.new("RGB", (W, H), (32, 33, 38))
    d = ImageDraw.Draw(sheet)
    cols = [("Arelith Buddy (for reference)", ab, None)] + [(labels[k], Image.open(os.path.join(OUT, k + ".png")), out[k]) for k in out]
    for i, (label, img, sizes) in enumerate(cols):
        x = 20 + i * 430
        big = img.resize((330, 330), Image.LANCZOS)
        sheet.paste(big, (x + 35, 20), big)
        tw = d.textlength(label, font=font)
        d.text((x + 200 - tw / 2, 360), label, fill=(230, 232, 236) if sizes else (150, 156, 166), font=font)
        for row, bg in enumerate(((24, 25, 29), (236, 238, 242))):
            y = 420 + row * 130
            d.rectangle([x, y, x + 400, y + 110], fill=bg)
            px = x + 20
            for n in (64, 40, 32, 16):
                ic = sizes[n] if sizes else img.resize((n, n), Image.LANCZOS)
                sheet.paste(ic, (px, y + (110 - n) // 2), ic)
                px += n + 30
    sheet.save(os.path.join(OUT, "Build Buddy logo drafts.png"))
    print("ok")
