"""Class colours (the user's idea, 2026-12-30): each class's rows on the Levels list get their own soft colour, as builders
do on their spreadsheets. Classes get one by themselves; a player's own pick is kept in Build.class_colours. The window,
the web version (phone.py) and the spreadsheet all ask here. No tkinter."""

import re

import themes

# what the picker offers. Orange and red come last and are never given out: they look like problems
PALETTE = {"Green": "#4caf6a", "Blue": "#4a90e2", "Violet": "#a070e0", "Tan": "#c0a078", "Teal": "#35b5ac", "Pink": "#e070b0",
           "Lime": "#a5c84a", "Indigo": "#6d78e8", "Sky": "#6cc4ee", "Grey": "#9aa3b0", "Orange": "#e8913c", "Red": "#e05555"}
GIVEN = [c for n, c in PALETTE.items() if n not in ("Orange", "Red")]
STRENGTH = 0.30                 # how much of the colour a row gets, at most


def clean(picks):
    """Only real colours: a build can come from anyone, and these go into a web page."""
    return {str(k): v.lower() for k, v in (picks if isinstance(picks, dict) else {}).items()
            if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v)}


def colours(names, picks):
    """{class name: "#rrggbb"}: the player's picks, and for the others the first colours nobody picked. names: the build's
    classes in the order they're taken."""
    free = [c for c in GIVEN if c not in [picks[n] for n in names if n in picks]]
    out = {}
    for n in names:
        out[n] = picks[n] if n in picks else free.pop(0) if free else GIVEN[len(out) % len(GIVEN)]
    return out


def mix(colour, page, part):
    return "#" + "".join(f"{round(int(colour[i:i + 2], 16) * part + int(page[i:i + 2], 16) * (1 - part)):02x}" for i in (1, 3, 5))


def tint(colour, page, text, strength=STRENGTH):
    """The colour laid softly over the page: weaker when the text on it would stop being easy to read (7:1)."""
    part = strength
    while part > 0.01:
        c = mix(colour, page, part)
        if themes.contrast(text, c) >= 7:
            return c
        part -= 0.01
    return page


def row_tint(colour, theme, page="BG"):
    """A row's background in a theme."""
    t = themes.theme(theme)
    return tint(colour, t[page], t["TEXT"])


def readable(colour, row, text, least=4.5):
    """A problem's colour for the words on a tinted row: nearer the normal text colour when it would be hard to read."""
    part = 1.0
    while part > 0 and themes.contrast(mix(colour, text, part), row) < least:
        part -= 0.05
    return mix(colour, text, max(part, 0))


def sheet_fill(colour):
    """A cell's fill in the spreadsheet (white page, near-black text), without the #."""
    return tint(colour, "#ffffff", "#222222", 0.35)[1:].upper()
