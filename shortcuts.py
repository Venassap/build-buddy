"""Windows shortcuts for Build Buddy (Desktop and Start menu), with the Forge Hammer icon and an AppUserModelID,
so a taskbar pin and the running window are one icon. Same approach as Arelith Buddy (ctypes only, no extra
modules)."""
import os
import sys

APP_ID = "BuildBuddy"
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "build_buddy.ico")


def set_app_id():
    """Give this process the app's ID (call before the window opens)."""
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def _make_lnk(lnk, target, args, workdir, icon, desc, app_id):
    """Write a Windows shortcut with an AppUserModelID, through the Shell's COM objects."""
    import ctypes
    from ctypes import wintypes, POINTER, byref, c_void_p, c_wchar_p, WINFUNCTYPE

    class GUID(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

        def __init__(self, s):
            h = s.strip("{}").replace("-", "")
            super().__init__(int(h[:8], 16), int(h[8:12], 16), int(h[12:16], 16),
                             (ctypes.c_ubyte * 8)(*bytes.fromhex(h[16:])))

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]

    class PROPVARIANT(ctypes.Structure):
        _fields_ = [("vt", wintypes.USHORT), ("r1", wintypes.WORD), ("r2", wintypes.WORD),
                    ("r3", wintypes.WORD), ("p", c_void_p), ("pad", c_void_p)]

    HR = ctypes.HRESULT

    def call(obj, index, *types_and_args):
        types = [t for t, _ in types_and_args]
        vals = [v for _, v in types_and_args]
        return WINFUNCTYPE(HR, *types)(index, "m")(obj, *vals)

    def query(obj, iid):
        out = c_void_p()
        call(obj, 0, (POINTER(GUID), byref(GUID(iid))), (POINTER(c_void_p), byref(out)))
        if not out:
            raise OSError("Windows couldn't make a shortcut")
        return out

    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    link = c_void_p()
    ole32.CoCreateInstance(byref(GUID("00021401-0000-0000-C000-000000000046")), None, 1,
                           byref(GUID("000214F9-0000-0000-C000-000000000046")), byref(link))
    if not link:
        raise OSError("Windows couldn't make a shortcut")
    call(link, 20, (c_wchar_p, target))                         # IShellLinkW::SetPath
    call(link, 11, (c_wchar_p, args))                           # SetArguments
    call(link, 9, (c_wchar_p, workdir))                         # SetWorkingDirectory
    call(link, 7, (c_wchar_p, desc))                            # SetDescription
    call(link, 17, (c_wchar_p, icon), (ctypes.c_int, 0))        # SetIconLocation
    store = query(link, "886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")                    # IPropertyStore
    key = PROPERTYKEY(GUID("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), 5)             # AppUserModel.ID
    text = ctypes.create_unicode_buffer(app_id)
    val = PROPVARIANT(31, 0, 0, 0, ctypes.cast(text, c_void_p), None)              # VT_LPWSTR
    call(store, 6, (POINTER(PROPERTYKEY), byref(key)), (POINTER(PROPVARIANT), byref(val)))
    call(store, 7)                                              # Commit
    call(store, 2)                                              # Release
    pf = query(link, "0000010B-0000-0000-C000-000000000046")    # IPersistFile
    call(pf, 6, (c_wchar_p, lnk), (wintypes.BOOL, True))        # Save
    call(pf, 2)
    call(link, 2)


def create_shortcuts():
    """Desktop and Start menu shortcuts. Returns the paths made."""
    import ctypes
    script = os.path.join(HERE, "build_buddy.py")
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")       # no console window
    if os.path.exists(w):
        exe = w
    made = []
    for csidl in (0x10, 0x02):                                  # Desktop, Start menu > Programs
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) != 0:
            continue
        lnk = os.path.join(buf.value, "Build Buddy.lnk")
        _make_lnk(lnk, exe, f'"{script}"', HERE, ICON, "Build Buddy: plan an Arelith build", APP_ID)
        if os.path.exists(lnk):
            made.append(lnk)
    try:
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # redraw icons
    except Exception:
        pass
    return made
