"""Build Buddy's look, shared by the main window (build_buddy.py) and its dialogs (dialogs.py)."""

APP_NAME = "Build Buddy"
# Arelith Buddy's colours, so the two look like one family
# DIM was #6c7077 (Arelith Buddy's), too faint for small hint text: this one is readable on BG and PANEL (4.5:1+)
BG, PANEL, TEXT, DIM = "#1b1c1e", "#26282b", "#dcdde0", "#8c9099"
READ_OK = "#7fbf7f"
HOVER_BG, SELECTED_BG, EDGE = "#373a3f", "#454950", "#373a3f"
ERROR, WARN, OK, INFO, ACCENT = "#ff5c8a", "#ffd166", "#7bd88f", "#6fb3ff", "#f2a541"
KIND_COLOR = {"error": ERROR, "warning": WARN, "info": INFO}
KIND_MARK = {"error": "✗", "warning": "!", "info": "i"}
SCALE = 1.0          # Windows display scaling (1.0 at 100%, 1.5 at 150%), set when the window opens


def S(n):
    """A size in pixels at 100% scaling, for this screen."""
    return int(round(n * SCALE))
