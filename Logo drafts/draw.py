"""Original logo drafts for Arelith Buddy, drawn from scratch in code.
Everything is drawn on a 1000x1000 grid at 4x, then scaled down."""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
S = 4                      # supersampling
N = 1000                   # design grid


def P(pts):
    return [(x * S, y * S) for x, y in pts]


def smooth(pts, sharp=(), rounds=3):
    """Chaikin corner-cutting on a closed polygon; points whose index is in
    `sharp` stay as sharp corners (horn tips, teeth)."""
    pts = [(float(x), float(y), i in sharp) for i, (x, y) in enumerate(pts)]
    for _ in range(rounds):
        out = []
        n = len(pts)
        for i in range(n):
            x0, y0, s0 = pts[i]
            x1, y1, s1 = pts[(i + 1) % n]
            if s0:
                out.append((x0, y0, True))
            else:
                out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1, False))
            if s1:
                pass
            else:
                pass
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1, False) if not s1 else
                       (0.5 * x0 + 0.5 * x1, 0.5 * y0 + 0.5 * y1, False))
        pts = out
    return [(x, y) for x, y, _ in pts]


def bez(p0, p1, p2, p3, n=24):
    """Points along a cubic Bezier."""
    out = []
    for i in range(n + 1):
        t = i / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t * t
        d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def mask_of(polys, ellipses=()):
    m = Image.new("L", (N * S, N * S), 0)
    d = ImageDraw.Draw(m)
    for poly in polys:
        d.polygon(P(poly), fill=255)
    for (x0, y0, x1, y1) in ellipses:
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=255)
    return m


def gradient(c0, c1, vertical=True, a=0.0, b=1.0):
    """A linear gradient image from c0 to c1 (RGB tuples)."""
    g = Image.new("RGB", (N * S, N * S))
    d = ImageDraw.Draw(g)
    span = N * S
    for i in range(0, span, S):
        t = min(1, max(0, (i / span - a) / max(1e-6, b - a)))
        col = tuple(int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3))
        if vertical:
            d.rectangle([0, i, span, i + S], fill=col)
        else:
            d.rectangle([i, 0, i + S, span], fill=col)
    return g


def radial(c0, c1, cx, cy, r):
    g = Image.new("RGB", (N * S, N * S), c1)
    d = ImageDraw.Draw(g)
    steps = 80
    for i in range(steps, 0, -1):
        t = i / steps
        col = tuple(int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3))
        rr = r * t
        d.ellipse([(cx - rr) * S, (cy - rr) * S, (cx + rr) * S, (cy + rr) * S], fill=col)
    return g


def paint(canvas, fill, mask):
    """Put a fill (colour or image) onto the canvas through a mask."""
    if isinstance(fill, tuple):
        fill = Image.new("RGB", canvas.size, fill)
    canvas.paste(fill, (0, 0), mask)


def shadow(canvas, mask, offset=(10, 14), blur=18, alpha=150):
    sh = mask.filter(ImageFilter.GaussianBlur(blur * S / 2)).point(lambda v: v * alpha // 255)
    shifted = Image.new("L", mask.size, 0)
    shifted.paste(sh, (offset[0] * S, offset[1] * S))
    paint(canvas, (0, 0, 0), shifted)


def finish(canvas_rgba, name):
    img = canvas_rgba.resize((512, 512), Image.LANCZOS)
    img.save(os.path.join(OUT, name + ".png"))
    return img


def new_canvas():
    return Image.new("RGBA", (N * S, N * S), (0, 0, 0, 0))


def flame(cx, cy, w, h, lean=0.0):
    """A flame tongue: a teardrop with a pointed, slightly bent tip."""
    tip = (cx + lean * h, cy - h)
    left = bez((cx, cy), (cx - w, cy), (cx - w * 0.9, cy - h * 0.55), tip, 30)
    right = bez(tip, (cx + w * 0.7 + lean * h * 0.4, cy - h * 0.5), (cx + w, cy), (cx, cy), 30)
    return left + right[1:]


def layer():
    return Image.new("RGBA", (N * S, N * S), (0, 0, 0, 0))


def clip_onto(canvas, lay, mask):
    """Paste a drawn layer onto the canvas, only inside mask."""
    a = Image.composite(lay.split()[3], Image.new("L", lay.size, 0), mask)
    canvas.paste(lay, (0, 0), a)


def rot(points, cx, cy, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in points]


def mirror(points, cx=500):
    return [(2 * cx - x, y) for x, y in points]


def shrink(lay, f, cx=500, cy=500, dx=0, dy=0):
    """The layer scaled by f around (cx, cy), then moved by (dx, dy) (grid units)."""
    w = int(lay.width * f)
    small = lay.resize((w, w), Image.LANCZOS)
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    ox = int((cx * S) * (1 - f) + dx * S)
    oy = int((cy * S) * (1 - f) + dy * S)
    out.paste(small, (ox, oy), small)
    return out
