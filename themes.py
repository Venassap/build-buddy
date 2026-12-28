"""Colour themes (the user's idea, 2026-12-22): Dark stays the default, the others are for players to pick. The window
(bb_style.py) and the phone (mobile/app.js, through phone.py) both read this. Every theme keeps text, hints and the
problem colours readable on its page and panel colours (test_rules.py checks the contrast)."""

DEFAULT = "Dark"
THEMES = {
    "Dark": {"about": "Build Buddy's own: charcoal with teal.",          # teal since 2026-12-26 (the user's pick)
             "BG": "#1b1c1e", "PANEL": "#26282b", "TEXT": "#dcdde0", "DIM": "#8c9099", "HOVER_BG": "#373a3f",
             "SELECTED_BG": "#454950", "ERROR": "#ff5c8a", "WARN": "#ffd166", "OK": "#7bd88f", "INFO": "#6fb3ff",
             "ACCENT": "#6cc5bc", "ON_ACCENT": "#1b1c1e", "READ_OK": "#7fbf7f", "LIGHT": False},
    "Ember": {"about": "Charcoal with orange, Build Buddy's first look.",
             "BG": "#1b1c1e", "PANEL": "#26282b", "TEXT": "#dcdde0", "DIM": "#8c9099", "HOVER_BG": "#373a3f",
             "SELECTED_BG": "#454950", "ERROR": "#ff5c8a", "WARN": "#ffd166", "OK": "#7bd88f", "INFO": "#6fb3ff",
             "ACCENT": "#f2a541", "ON_ACCENT": "#1b1c1e", "READ_OK": "#7fbf7f", "LIGHT": False},
    "Arcane": {"about": "Deep indigo with violet.",
               "BG": "#16172a", "PANEL": "#212342", "TEXT": "#dcdcf0", "DIM": "#a3a6c8", "HOVER_BG": "#33365e",
               "SELECTED_BG": "#44477a", "ERROR": "#ff6b95", "WARN": "#ffd166", "OK": "#7bd88f", "INFO": "#7fbcff",
               "ACCENT": "#b197fc", "ON_ACCENT": "#16172a", "READ_OK": "#7fbf7f", "LIGHT": False},
    "Moonlit steel": {"about": "Blue-grey steel with teal.",
                      "BG": "#141b22", "PANEL": "#1e2833", "TEXT": "#d8e2ea", "DIM": "#99a8b6", "HOVER_BG": "#2e3b49",
                      "SELECTED_BG": "#3d4d5e", "ERROR": "#ff6b95", "WARN": "#ffd166", "OK": "#7bd88f",
                      "INFO": "#8fb8ff", "ACCENT": "#4fc3c9", "ON_ACCENT": "#0e2a2c", "READ_OK": "#7fbf7f",
                      "LIGHT": False},
    "Woodland": {"about": "Forest green with brass.",
                 "BG": "#151b17", "PANEL": "#1f2a22", "TEXT": "#dde5dc", "DIM": "#9dab9d", "HOVER_BG": "#2f3d33",
                 "SELECTED_BG": "#3e5043", "ERROR": "#ff6b95", "WARN": "#ffd166", "OK": "#8fdf9a", "INFO": "#8fd0ff",
                 "ACCENT": "#d4bc6f", "ON_ACCENT": "#2a2410", "READ_OK": "#8fdf9a", "LIGHT": False},
    "Parchment": {"about": "Light: cream page, ink text, wine red.",
                  "BG": "#f3ead6", "PANEL": "#fffaf0", "TEXT": "#2f251b", "DIM": "#65574a", "HOVER_BG": "#e6d9bd",
                  "SELECTED_BG": "#d6c6a3", "ERROR": "#b3261e", "WARN": "#805400", "OK": "#2c6e30", "INFO": "#1f5aa0",
                  "ACCENT": "#7a2e3a", "ON_ACCENT": "#fff6ee", "READ_OK": "#2c6e30", "LIGHT": True},
}
# the two lines of the damage graph, (yours, the other) on dark and on light themes: easy to tell apart for colour-blind players
# too, checked on every theme's panel (2026-12-28)
LINES = {False: ("#3f8ff0", "#d9822b"), True: ("#1f5aa0", "#b8590a")}
# the colours the window uses (bb_style.py's names); EDGE is HOVER_BG
NAMES = ("BG", "PANEL", "TEXT", "DIM", "READ_OK", "HOVER_BG", "SELECTED_BG", "ERROR", "WARN", "OK", "INFO", "ACCENT")


def theme(name):
    """A theme's colours by name; Dark for a name Build Buddy doesn't know."""
    return THEMES.get(name) or THEMES[DEFAULT]


def contrast(a, b):
    """The WCAG contrast ratio of two "#rrggbb" colours (4.5 or more reads well for normal text)."""
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
