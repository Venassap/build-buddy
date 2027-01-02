"""Build Buddy's look, shared by the main window (build_buddy.py) and its dialogs (dialogs.py)."""

import json
import os

import themes

APP_NAME = "Build Buddy"


def saved_theme():
    """The theme picked in the window (build_buddy_settings.json, only read here), or the default. BB_THEME (an
    environment variable) wins: the picture guide is made in Dark."""
    if os.environ.get("BB_THEME") in themes.THEMES:
        return os.environ["BB_THEME"]
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_buddy_settings.json"),
                  encoding="utf-8") as f:
            name = json.load(f).get("theme")
    except (OSError, ValueError, AttributeError):
        name = None
    return name if name in themes.THEMES else themes.DEFAULT


# the colours (themes.py). Dark is Arelith Buddy's colours, so the two look like one family; its DIM is lighter than
# Arelith Buddy's #6c7077, too faint for small hint text
THEME = saved_theme()
_t = themes.theme(THEME)
BG, PANEL, TEXT, DIM, READ_OK = _t["BG"], _t["PANEL"], _t["TEXT"], _t["DIM"], _t["READ_OK"]
HOVER_BG, SELECTED_BG, EDGE = _t["HOVER_BG"], _t["SELECTED_BG"], _t["HOVER_BG"]
ERROR, WARN, OK, INFO, ACCENT = _t["ERROR"], _t["WARN"], _t["OK"], _t["INFO"], _t["ACCENT"]
KIND_COLOR = {"error": ERROR, "warning": WARN, "info": INFO}
KIND_MARK = {"error": "✗", "warning": "!", "info": "i"}
SCALE = 1.0          # Windows display scaling (1.0 at 100%, 1.5 at 150%), set when the window opens


def S(n):
    """A size in pixels at 100% scaling, for this screen."""
    return int(round(n * SCALE))


def links_dont_select(t):
    """Pressing on something clickable in a Text never starts selecting text. Without this, a tick redraws the text under the mouse,
    and a click that moves a little highlights everything below it (the user's screenshot, 2027-01-02). Other text still selects."""
    over = [False]

    def clickable(e):
        return any(t.tk.call(t, "tag", "bind", tag, "<Button-1>") for tag in t.tag_names(f"@{e.x},{e.y}"))

    def moved(e):
        over[0] = clickable(e)

    def press(e):
        over[0] = over[0] or clickable(e)            # the click may have redrawn the line already: what it was on before counts
        if over[0]:
            t.focus_set()
            t.tag_remove("sel", "1.0", "end")
            return "break"
    t.bind("<Motion>", moved)
    for ev in ("<Button-1>", "<Double-Button-1>", "<Triple-Button-1>"):
        t.bind(ev, press)
    for ev in ("<B1-Motion>", "<B1-Leave>"):
        t.bind(ev, lambda e: "break" if over[0] else None)
