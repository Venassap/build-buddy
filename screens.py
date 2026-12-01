"""Keeps Build Buddy's windows on the screen and above the taskbar, whatever the resolution and Windows scaling."""
import re


def work_area(x, y):
    """(x, y, width, height) of the screen at this point without its taskbar (the nearest screen if it's off them
    all), or None if Windows can't say."""
    try:
        import ctypes
        from ctypes import wintypes

        class MonitorInfo(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                        ("dwFlags", wintypes.DWORD)]

        user32 = ctypes.WinDLL("user32")
        user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
        user32.MonitorFromPoint.restype = wintypes.HMONITOR
        user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MonitorInfo)]
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(info)
        screen = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)       # 2: the nearest one
        if not screen or not user32.GetMonitorInfoW(screen, ctypes.byref(info)):
            return None
        r = info.rcWork
        return r.left, r.top, r.right - r.left, r.bottom - r.top
    except (ImportError, AttributeError, OSError, ValueError):
        return None


def area_at(root, x, y, scale=1.0):
    """work_area(), or else the whole main screen less room for a taskbar."""
    return work_area(x, y) or (0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - int(48 * scale))


def frame_size(scale=1.0):
    """(extra width, extra height) around a window's inside: its borders and title bar, a little generous."""
    return int(round(16 * scale)), int(round(40 * scale))


def fit(width, height, area, centre, frame):
    """(width, height, x, y) for a window wanted at this size: made smaller if it doesn't fit in the area with its
    frame, centred on a point, and moved so that all of it is inside. x and y are the frame's corner."""
    ax, ay, aw, ah = area
    fw, fh = frame
    w, h = min(width, aw - fw), min(height, ah - fh)
    x = min(max(ax, int(centre[0] - (w + fw) / 2)), ax + aw - w - fw)
    y = min(max(ay, int(centre[1] - (h + fh) / 2)), ay + ah - h - fh)
    return w, h, x, y


def centre_of(width, height, x, y, frame):
    """The centre of a window, frame included: fit() puts a window that fits back exactly where it was."""
    return x + (width + frame[0]) / 2, y + (height + frame[1]) / 2


def parse(geometry):
    """(width, height, x, y) of a saved "1400x860+100+-8", or None."""
    m = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", str(geometry or ""))
    return tuple(int(v) for v in m.groups()) if m else None
