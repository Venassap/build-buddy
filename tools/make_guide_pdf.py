"""Build "Build Buddy - How to use.pdf": a picture guide, like Arelith Buddy's.

    py -B tools\\make_guide_pdf.py

Takes its screenshots from Build Buddy with scratch settings in a temporary folder (never your own settings or
builds) and the example build in tools\\guide_example.json. Writes a page per topic as HTML with numbered callouts
over the screenshots, then has Microsoft Edge (or Chrome) print it to PDF. Nothing to install.
Run it again after a change to the windows, and before each release.
"""
import ctypes
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from ctypes import wintypes

from PIL import Image

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["BB_THEME"] = "Dark"   # the guide's pictures are in the default colours, whatever theme is picked
import build_buddy as BB        # noqa: E402
import rules as R               # noqa: E402

PDF = os.path.join(HERE, "Build Buddy - How to use.pdf")
EXAMPLE = os.path.join(HERE, "tools", "guide_example.json")
FAKE_HOME = "C:\\Users\\You"
BROWSERS = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe")
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32


class BIH(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
                ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


def capture(win, frame=True):
    """A window's own pixels (PrintWindow: fine when something covers it), and where its top left is on the screen."""
    win.update()
    hwnd = int(win.wm_frame(), 16) if frame else win.winfo_id()
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 2)
    bi = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).copy(), (r.left, r.top)


def walk(w, out=None):
    """Every widget inside w, not other windows."""
    out = [] if out is None else out
    for c in w.winfo_children():
        if isinstance(c, (tk.Toplevel, tk.Tk)):
            continue
        out.append(c)
        walk(c, out)
    return out


class Shots:
    """Screenshots and where their callouts go: {name: ((w, h), [(n, (x, y, where))])}."""

    def __init__(self, root, out):
        self.root, self.out, self.marks = root, out, {}

    def settle(self, n=10):
        for _ in range(n):
            self.root.update()
            time.sleep(0.03)

    def snap(self, name, win, frame=True, crop=None):
        self.settle()
        img, origin = capture(win, frame)
        if crop:            # (x0, y0, x1, y1) in the window's pixels
            img = img.crop(crop)
            origin = (origin[0] + crop[0], origin[1] + crop[1])
        img.save(os.path.join(self.out, name + ".png"))
        self.origin, self.size, self.name = origin, img.size, name
        self.marks[name] = (img.size, [])
        return img

    def find(self, win, text, nth=0, start=False):
        hits = []
        for w in [win] + walk(win):
            try:
                t = w.cget("text")
            except tk.TclError:
                continue
            if isinstance(t, str) and (t.startswith(text) if start else t == text):
                hits.append(w)
        if len(hits) <= nth:
            raise LookupError(f"no {text!r} in {win}")
        return hits[nth]

    def mark(self, w, where="l", dx=0, dy=0, name=None):
        """A numbered callout on widget w (or at (x, y) given as w) in the last screenshot."""
        if isinstance(w, tuple):
            x, y, ww, hh = w[0] - self.origin[0], w[1] - self.origin[1], w[2], w[3]
        else:
            w.update_idletasks()
            x, y = w.winfo_rootx() - self.origin[0], w.winfo_rooty() - self.origin[1]
            ww, hh = w.winfo_width(), w.winfo_height()
        px, py = {"l": (x, y + hh / 2), "r": (x + ww, y + hh / 2), "c": (x + ww / 2, y + hh / 2),
                  "t": (x + ww / 2, y), "tl": (x + 6, y + 6), "b": (x + ww / 2, y + hh)}[where]
        lst = self.marks[name or self.name][1]
        lst.append((len(lst) + 1, (round(px + dx), round(py + dy), where)))


def tab(app, text):
    for t in app.nb.tabs():
        if app.nb.tab(t, "text").startswith(text):
            app.nb.select(t)
            return
    raise LookupError(text)


def pick_level(app, lv):
    app.tree.selection_set(str(lv))
    app.tree.see(str(lv))
    app._row_selected()


def take_shots(out):
    BB.SETTINGS = os.path.join(out, "settings.json")      # scratch settings: never yours
    BB.App.confirm_discard = lambda self: True
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    app = BB.App(root)
    app.set_view("full")                                  # the guide shows everything
    root.state("normal")
    sc = BB.S(1)
    root.geometry(f"{BB.S(1500)}x{BB.S(900)}+20+20")
    s = Shots(root, out)
    s.settle()
    app.build = R.Build.from_json(json.load(open(EXAMPLE, encoding="utf-8")))
    app.path = os.path.join(FAKE_HOME, "Documents", "Build Buddy", "Builds", "Grimjaw (example).json")
    app.dirty = False
    app.refresh()
    s.settle()
    return app, root, s, sc


def child(w, cls):
    """The first widget of a class inside w."""
    return next(c for c in walk(w) if isinstance(c, cls))


def dialog(root, cls):
    return next(w for w in root.winfo_children() if isinstance(w, cls))


def all_shots(out):
    app, root, s, sc = take_shots(out)
    W = root

    # 1 the main window
    pick_level(app, 6)
    tab(app, "Numbers")
    s.snap("main", W)
    s.mark(s.find(W, "New"), "b")
    s.mark(s.find(W, "Import build…"), "b")
    s.mark(app.undo_btn, "b")
    s.mark(app.more_btn, "b")
    s.mark(app.left, "c", 0, -60)
    s.mark(app.tree, "c", 60, 0)
    s.mark(app.ed_frame, "c", 60, 0)
    s.mark(app.nb, "t", 120, 34)

    # Simple, with the example not finished yet
    example = app.build
    app.build = b = R.Build.from_json(json.loads(json.dumps(example.to_json())))
    for lv in b.levels[12:]:
        lv.update({"class": None, "increase": None, "feats": {}})
    b.levels[8]["feats"], b.levels[11]["increase"] = {}, None
    b.skills, b.gear, b.buffs = {}, {}, {}
    app.set_view("simple")
    app.refresh()
    app.tree.yview_moveto(0)
    s.settle()
    s.snap("simple", W)
    s.mark(app.view_btns["simple"], "l")
    s.mark(app.next_lbl, "r", 14)
    s.mark(app.next_btn, "b")
    s.mark(app.tree, "c", 60, 0)
    s.mark(app.num_text, "c", 40, 60)
    s.mark(app.more_btn, "t")
    app.build = example
    app.set_view("full")
    app.refresh()
    pick_level(app, 6)
    s.settle()

    # 2 the Character panel
    s.snap("character", W, crop=(0, 0, app.left.winfo_rootx() - s.origin[0] + app.left.winfo_width() + 12, s.size[1]))
    for t, where in (("Race", "r"), ("Alignment", "r"), ("Gifts", "r"), ("Abilities", "r"), ("Notes", "r")):
        s.mark(s.find(W, t), where, 8)
        if t == "Alignment":
            s.mark(app.deity_btn, "r", -30)

    # 3 a level and its feats
    x0 = app.mid.winfo_rootx() - s.origin[0]
    s.snap("level", W, crop=(x0, app.ed_frame.winfo_rooty() - root.winfo_rooty() - 10 + (root.winfo_rooty() - s.origin[1]),
                             x0 + app.mid.winfo_width(), app.ed_frame.winfo_rooty() - s.origin[1] + 170))
    s.mark(s.find(W, "Class"), "l")
    s.mark(s.find(W, "for"), "t")
    s.mark(s.find(W, "General feat", start=True), "l")
    s.mark(s.find(W, "Fighter bonus feat", start=True), "l")

    # 4 the feat picker, with the feats you can't take shown
    pick_level(app, 6)
    s.find(W, "Toughness").invoke()
    fp = dialog(root, BB.FeatPicker)
    s.settle()
    kids = list(fp.rows)
    pick = next((k for k in kids if fp.rows[k]["name"] == "Cleave"), kids[0])
    fp.lst.selection_set(pick)
    fp.lst.yview_moveto(0)
    s.snap("featpicker", fp)
    s.mark(child(fp, tk.Entry), "l")
    s.mark(child(fp, BB.ttk.Checkbutton), "b")
    s.mark(fp.lst, "c", 0, -40)
    s.mark(fp.detail, "c", 60, 20)
    fp.destroy()

    # 5 Problems, with a mistake put in on purpose
    keep = app.build.levels[0]["feats"].get("general")
    app.build.levels[0]["feats"]["general"] = app.data.feat_by_name["Great Cleave"]["id"]
    app.refresh()
    tab(app, "Problems")
    s.settle()
    s.snap("problems", W, crop=right_crop(app, s, 420))
    s.mark((app.nb.winfo_rootx() + 8, app.nb.winfo_rooty(), BB.S(120), BB.S(26)), "r")
    first = app.prob_tree.get_children()[0]
    x, y, w, h = app.prob_tree.bbox(first)
    s.mark((app.prob_tree.winfo_rootx() + x, app.prob_tree.winfo_rooty() + y, BB.S(300), h), "r")
    app.build.levels[0]["feats"]["general"] = keep
    app.refresh()

    # 6 Numbers
    tab(app, "Numbers")
    app.num_text.yview_moveto(0)
    s.settle()
    s.snap("numbers", W, crop=right_crop(app, s, 640))
    s.mark(app.num_pick, "r", 10)
    s.mark(app.num_sum, "l")
    s.mark(text_at(app.num_text, "Hit points"), "l")
    s.mark(text_at(app.num_text, "Attack: "), "l")
    s.mark(text_at(app.num_text, "Damage "), "l")
    s.mark(text_at(app.num_text, "about "), "r", 30)
    s.mark(text_at(app.num_text, "+ 1d6 Sonic"), "r", 40)

    # 7 Gear, with the scimitar's essence
    tab(app, "Gear")
    i = 1 + list(BB.G.SLOTS).index("Main hand")
    app.gear_list.selection_clear(0, "end")
    app.gear_list.selection_set(i)
    app._gear_show()
    s.settle()
    s.snap("gear", W, crop=right_crop(app, s, None))
    s.mark(app.gear_list, "l", 0, -60)
    s.mark(app.gear_base_cb, "r")
    s.mark(child(app.ess_row, BB.ttk.Combobox), "r")
    s.mark(app.gear_text, "c")
    s.mark(app.gear_read, "c")
    s.mark(s.find(W, "Add property…"), "b")
    s.mark(s.find(W, "Pick from recipes…"), "b")
    s.mark(s.find(W, "Enchant…"), "b")
    s.mark(s.find(W, "Shopping list…"), "r")

    # 8 the Enchanter, on a ring
    i = 1 + list(BB.G.SLOTS).index("Ring 1")
    app.gear_list.selection_clear(0, "end")
    app.gear_list.selection_set(i)
    app._gear_show()
    app._open_enchant()
    en = dialog(root, BB.Enchanter)
    s.settle()
    en.asp.set(next(v for c in walk(en) if isinstance(c, BB.ttk.Combobox) for v in c.cget("values")
                    if str(v).startswith("General Saving Throws: +1")))
    en._aspect_changed()
    en.choice.set("Will")
    en.add()                    # one aspect prepared, so the list shows how it works
    s.snap("enchanter", en)
    s.mark(en.cap_lbl, "tl")
    s.mark(s.find(en, "Add to the list"), "r")
    s.mark(en.lst, "c")
    s.mark(en.tot_lbl, "l")
    en.destroy()

    # 9 the shopping list
    pick_num_level(app, 17)
    BB.ShoppingList(app)
    sh = dialog(root, BB.ShoppingList)
    s.snap("shopping", sh, crop=(0, 0, capture(sh)[0].size[0], BB.S(440)))
    s.mark(s.find(sh, "Copy"), "b")
    s.mark(s.find(sh, "Save as…"), "b")
    box = child(sh, tk.Text)
    s.mark(text_at(box, "CRAFTED FROM RECIPES"), "r", 10)
    s.mark(text_at(box, "MADE FROM A PLAIN BASE ITEM"), "r", 10)
    sh.destroy()

    # 10 Buffs
    tab(app, "Buffs")
    s.settle()
    was, app.buff_open = app.buff_open, {"Arcane", BB.BF.FRIENDS}
    app._buffs_layout()
    s.snap("buffs", W, crop=right_crop(app, s, None))
    s.mark(app.buff_cl_hint, "r")
    s.mark(app.buff_box, "tl", 20, 10)
    cv = app.buff_box
    i = next(i for i in cv.find_all() if cv.type(i) == "text" and BB.BF.FRIENDS in cv.itemcget(i, "text"))
    x0, y0, x1, y1 = cv.bbox(i)
    s.mark((cv.winfo_rootx() + x0, int(cv.winfo_rooty() + y0 - cv.canvasy(0)), x1 - x0, y1 - y0), "r")
    app.buff_open = was
    app._buffs_layout()

    # 11 Skills
    tab(app, "Skills")
    kids = app.skill_tree.get_children()
    pick = next((k for k in kids if k == "Discipline"), kids[0])
    app.skill_tree.selection_set(pick)
    app.skill_tree.see(pick)
    app._skill_selected()
    s.settle()
    s.snap("skills", W, crop=right_crop(app, s, None))
    s.mark(app.skill_head, "r", 10)
    x, y, w, h = app.skill_tree.bbox(pick)
    s.mark((app.skill_tree.winfo_rootx() + x, app.skill_tree.winfo_rooty() + y, 120, h), "r")
    s.mark(app.skill_why, "l")

    # 12 Feat search
    tab(app, "Feats")
    app.search_var.set("Divine Might")
    s.settle()
    if app.search_list.size():
        app.search_list.selection_set(0)
        app.search_list.event_generate("<<ListboxSelect>>")
    s.settle()
    s.snap("search", W, crop=right_crop(app, s, 700))
    s.mark(child(app.search_list.master, tk.Entry), "r", -40)
    s.mark(app.search_list, "c")
    s.mark(app.search_detail, "c")

    # 13 the deity picker and 14 Import build
    DeityPicker = BB.DeityPicker
    DeityPicker(app)
    dp = dialog(root, DeityPicker)
    s.snap("deity", dp)
    s.mark(child(dp, tk.Entry), "l")
    s.mark(child(dp, BB.ttk.Checkbutton), "b")
    s.mark(child(dp, BB.ttk.Treeview), "c")
    dp.destroy()
    BB.CompendiumPicker(app)
    cp = dialog(root, BB.CompendiumPicker)
    s.snap("import", cp)
    s.mark(child(cp, tk.Entry), "c")
    s.mark(s.find(cp, "My own spreadsheet…"), "t")
    cp.destroy()

    # 15 Spells, 16 What could raise this? and 17 Goals, on copies of the example
    example = app.build
    so = R.Build()
    so.race, so.base["Cha"] = app.data.race_by_name["Human"]["id"], 18
    for lv in so.levels[:20]:
        lv["class"] = app.data.class_by_name["Sorcerer"]["id"]
    so.spells_known = {"Sorcerer": {"1": ["Mage Armor", "Shield", "Magic Missile"]}}
    app.build = so
    app.spell_open = {"Sorcerer|1": True}
    tab(app, "Spells")
    app.refresh()
    s.settle()
    app.spell_tree.selection_set("Sorcerer|1|Shield|")
    app.spell_tree.yview_moveto(0)
    s.settle()
    s.snap("spells", W, crop=right_crop(app, s, None))

    def row(iid, where, dx=0, col="#0"):
        x, y, w, h = app.spell_tree.bbox(iid, col)
        s.mark((app.spell_tree.winfo_rootx() + x, app.spell_tree.winfo_rooty() + y, w, h), where, dx)
    s.mark(child(app.spell_frame, tk.Entry), "r", -20)
    row("Sorcerer|1", "r", -70)
    row("Sorcerer|1|Mage Armor|", "r", -6, "note")
    s.mark(app.spell_sooner, "r")
    s.mark(app.spell_go, "l")
    s.mark(app.spell_text, "r", -30)
    app.build = R.Build.from_json(json.loads(json.dumps(example.to_json())))
    app.build.overrides["targets"] = {"AB": 35, "AC": 55, "Will": 20, "full12": False}
    app.refresh()
    tab(app, "Numbers")
    app.num_text.yview_moveto(0)
    s.settle()
    s.snap("goals", W, crop=right_crop(app, s, 300))
    s.mark(s.find(W, "Goals…"), "l")
    s.mark(text_at(app.num_text, "Goals  "), "r", 110)
    import dialogs
    dialogs.RaiseNumber(app, "AB")
    rn = dialog(root, dialogs.RaiseNumber)
    end = time.time() + 120
    while not rn.options and time.time() < end:
        root.update()
        time.sleep(.05)
    rn.tree.selection_set(next(iter(rn.options)))
    s.settle()
    s.snap("raise", rn)
    s.mark(child(rn, BB.ttk.Combobox), "r")
    s.mark(rn.tree, "c", 0, -40)
    s.mark(rn.detail, "c", 80)
    s.mark(rn.try_btn, "r")
    rn.destroy()

    # 18 Compare, with a gear set, and 19 Export to spreadsheet, on a copy again
    b = app.build = R.Build.from_json(json.loads(json.dumps(example.to_json())))
    b.gear_sets["PvP"] = json.loads(json.dumps(b.gear))
    b.gear_sets["PvP"]["Boots"] = {"name": "Custom Boots", "text": "AC Bonus +1\nSkill Bonus: Discipline +5"}
    b.gear_sets["PvP"]["Cloak"] = {"name": "Custom Cloak", "text": "+2 Con\nSkill Bonus: Discipline +3\nSaving Throw Bonus: Will +2"}
    app.refresh()
    app.compare(("set", "PvP"))
    co = dialog(root, dialogs.Compare)
    line = next(i for i, x in co.rows.items() if x.label == "Discipline")
    co.tree.selection_set(line)
    co.tree.yview_moveto(0)
    s.settle()
    s.snap("compare", co)
    s.mark(co.pick_btn, "r", 20)
    s.mark(co.mode_cb, "l")
    s.mark(co.tree, "c", 0, -60)
    s.mark(co.detail, "c", 80)
    s.mark(co.wear_btn, "r")
    co.destroy()
    # 8 In a fight
    DM = BB.DM
    DM.save_setup(b, 45, [], 50)
    DM.save_enemy_ab(b, 50)
    BB.DB.save(b, {"Curse Song": "friend", "Oath of Wrath": "friend"})
    b.buffs["active"].append("Displacement")
    app.num_open.add(BB.DB.EFFECTIVE)
    tab(app, "Numbers")
    app.refresh()
    s.settle()
    i = app.num_text.search("How often you're hit", "1.0", "end")
    app.num_text.yview(i.split(".")[0] + ".0")
    s.snap("effective", W, crop=right_crop(app, s, 390))
    app.num_open.discard(BB.DB.EFFECTIVE)
    nums = BB.N.Buffed(R.Planner(app.data, b), R.Planner(app.data, b).last_level())
    for name, cls in (("round", dialogs.DamageRound), ("hits", dialogs.EnemyHits), ("debuffs", dialogs.Debuffs)):
        w = cls(app, nums)
        s.settle()
        s.snap(name, w)
        w.destroy()
    b.buffs["active"].remove("Displacement")
    for k in ("round", "debuffs"):
        b.overrides.pop(k, None)
    DM.save_enemy_ab(b, 0)
    # the damage graph: against a gear set with a bigger, less accurate weapon
    big = json.loads(json.dumps(b.gear))
    big["Main hand"] = {"name": "Greatsword", "base": "Greatsword", "text": "Damage Bonus: Fire 1d6\nMassive Criticals 2d6"}
    big.pop("Off hand", None)
    b.gear_sets["Greatsword"] = big
    app.refresh()
    app.compare(("set", "Greatsword"))
    co = dialog(root, dialogs.Compare)
    s.settle()
    dg = dialogs.DamageGraph(app, co)
    s.settle()
    dg.point(dg.cv.winfo_width() * .5)
    s.snap("graph", dg)
    dg.hits.set(True)
    dg.fill()
    s.settle()
    dg.point(dg.cv.winfo_width() * .5)
    s.snap("hitgraph", dg)
    dg.destroy()
    co.destroy()
    # the animal companion's card
    ra = R.Build()
    ra.race = app.data.race_by_name["Human"]["id"]
    ra.base.update(Str=16, Dex=14, Con=14, Wis=14, Int=10, Cha=8)
    for lv in ra.levels:
        lv["class"] = app.data.class_by_name["Ranger"]["id"]
    BB.CP.save(ra, animal="Panther")
    app.build = ra
    tab(app, "Numbers")
    app.refresh()
    s.settle()
    s.snap("pet", W, crop=right_crop(app, s, 480))
    app.build = b
    app.refresh()
    dialogs.ExportSheet(app)
    ex = dialog(root, dialogs.ExportSheet)
    for k in ("gear_list", "runes", "breakdowns"):
        ex.vars[k].set(True)
    s.settle()
    s.snap("export", ex)
    ex.destroy()
    app.build = example
    return app, root, s


def right_crop(app, s, height):
    """The right-hand panel of the last window shot (height: how much of it, None: all)."""
    x0 = app.right.winfo_rootx() - s.root.winfo_rootx() + (s.root.winfo_rootx() - capture(s.root)[1][0])
    y0 = app.right.winfo_rooty() - capture(s.root)[1][1]
    h = app.right.winfo_height() if height is None else BB.S(height)
    return (x0, y0, x0 + app.right.winfo_width(), y0 + min(h, app.right.winfo_height()))


def text_at(t, what):
    """Where some text first shows in a Text widget, as (x, y, w, h) on the screen."""
    i = t.search(what, "1.0", "end")
    if not i:
        raise LookupError(what)
    t.see(i)
    t.update_idletasks()
    x, y, w, h = t.bbox(i)
    return (t.winfo_rootx() + x, t.winfo_rooty() + y, max(w, 8) * len(what), h)


def pick_num_level(app, lv):
    vals = list(app.num_pick.cget("values"))
    idx = next(i for i, v in enumerate(vals) if v.startswith(f"Level {lv}"))
    app.num_pick.current(idx)
    app._num_level_picked()


CSS = """
@page { size: A4; margin: 0 }
* { box-sizing: border-box }
body { margin: 0; font-family: 'Segoe UI', Tahoma, sans-serif; color: #24272e; font-size: 10.3pt;
       line-height: 1.42; -webkit-print-color-adjust: exact; print-color-adjust: exact }
.page { width: 210mm; height: 297mm; padding: 15mm 16mm 13mm; position: relative; overflow: hidden;
        page-break-after: always; background: #fbf8f3 }
.page:last-child { page-break-after: auto }
.foot { position: absolute; bottom: 7mm; left: 16mm; right: 16mm; font-size: 8pt; color: #9a948a;
        display: flex; justify-content: space-between; border-top: 1px solid #e6dfd3; padding-top: 2mm }
h1 { font-size: 21pt; margin: 0 0 1mm; color: #1d2026; letter-spacing: -0.2px }
h1 .n { color: #1f8a80; margin-right: 3mm }
.lead { color: #5a5f69; font-size: 11pt; margin: 0 0 5mm }
h2 { font-size: 12.5pt; margin: 4mm 0 1.5mm; color: #17736a }
h3 { font-size: 10.5pt; margin: 3mm 0 1mm; color: #1d2026 }
p { margin: 0 0 2mm }
ul { margin: 0 0 2mm; padding-left: 5mm }
li { margin-bottom: 1mm }
b { color: #1d2026 }
.k { display: inline-block; font-family: Consolas, monospace; font-size: 9pt; background: #fff;
     border: 1px solid #cfc6b8; border-bottom-width: 2px; border-radius: 3px; padding: 0 1.4mm; color: #222 }
.ui { font-weight: 600; color: #1d2026; background: #efe8dc; border-radius: 3px; padding: 0 1mm }
.shot { position: relative; display: inline-block; line-height: 0; border-radius: 6px;
        box-shadow: 0 1.5mm 4mm rgba(40, 30, 20, .28); }
.shot img { width: 100%; border-radius: 6px }
.c { position: absolute; transform: translate(-50%, -50%); width: 6.2mm; height: 6.2mm; border-radius: 50%;
     background: #f5b32f; color: #1b1b1b; font-weight: 800; font-size: 9pt; line-height: 6.2mm;
     text-align: center; box-shadow: 0 0 0 0.6mm #fff, 0 0.5mm 1.5mm rgba(0, 0, 0, .7) }
.ln { position: absolute; left: -3.2mm; height: 0; border-top: 0.45mm solid #f5b32f;
      box-shadow: 0 0 0.6mm rgba(0, 0, 0, .55) }
.key { list-style: none; padding: 0; margin: 0 }
.key li { position: relative; padding-left: 8.5mm; margin-bottom: 2.1mm; min-height: 6mm }
.key li::before { content: attr(data-n); position: absolute; left: 0; top: 0.2mm; width: 5.6mm; height: 5.6mm;
     border-radius: 50%; background: #f5b32f; color: #1b1b1b; font-weight: 800; font-size: 8.5pt;
     line-height: 5.6mm; text-align: center }
.row { display: flex; gap: 7mm; align-items: flex-start }
.col { flex: 1; min-width: 0 }
.tip { background: #e6f4f2; border-left: 1.2mm solid #1f8a80; padding: 2.5mm 3.5mm; border-radius: 0 4px 4px 0;
       margin: 3mm 0; font-size: 9.8pt }
.tip b:first-child { color: #17736a }
.cap { font-size: 8.6pt; color: #7d776c; margin-top: 2mm; line-height: 1.3 }
table.t { border-collapse: collapse; width: 100%; font-size: 9.6pt; margin: 1mm 0 3mm }
table.t td { border-bottom: 1px solid #e6dfd3; padding: 1.3mm 2mm; vertical-align: top }
table.t td:first-child { white-space: nowrap; width: 1% }
.steps { counter-reset: s; list-style: none; padding: 0 }
.steps > li { counter-increment: s; position: relative; padding-left: 10mm; margin-bottom: 3mm }
.steps > li::before { content: counter(s); position: absolute; left: 0; top: -0.5mm; width: 7mm; height: 7mm;
     border-radius: 50%; background: #1f8a80; color: #fff; font-weight: 800; text-align: center; line-height: 7mm }
.cover { background: radial-gradient(circle at 50% 30%, #3a3340 0%, #1d1b22 60%, #141318 100%); color: #efe9df;
         display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center }
.cover h1 { color: #fff; font-size: 38pt; margin: 6mm 0 2mm }
.cover .sub { font-size: 15pt; color: #6cc5bc; margin-bottom: 10mm }
.cover .ver { font-size: 10pt; color: #a49c90 }
.cover .what { max-width: 135mm; font-size: 11pt; color: #d6cfc3; margin: 0 0 10mm }
.themes { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm 4mm; margin-bottom: 3mm }
.themes .shot { box-shadow: 0 0.6mm 2mm rgba(40, 30, 20, .3) }
.themes .cap { margin-top: 1mm; text-align: center }
.toc { background: rgba(255, 255, 255, .06); border-radius: 6px; padding: 5mm 9mm; text-align: left;
       font-size: 10.5pt; columns: 2; column-gap: 12mm; width: 150mm }
.toc div { break-inside: avoid; margin-bottom: 1.4mm; color: #e9e2d6; white-space: nowrap }
.toc span { color: #6cc5bc; font-weight: 700; display: inline-block; width: 7mm }
"""


def shot_html(name, shots, width_mm, out, numbers=True):
    """A screenshot with its numbered callouts."""
    (w, h), marks = shots[name]
    dots, gutter = [], False
    for n, (x, y, where) in (marks if numbers else []):
        X, Y = f"{x / w * 100:.2f}%", f"{y / h * 100:.2f}%"
        if where == "l" and x / w < 0.16:       # in the margin, with a line to it
            gutter = True
            dots.append(f'<span class="ln" style="top:{Y};width:calc({X} + 3.2mm)"></span>'
                        f'<span class="c" style="left:-6.4mm;top:{Y}">{n}</span>')
            continue
        left = {"l": f"calc({X} - 3.4mm)", "L": f"calc({X} - 3.4mm)", "r": f"calc({X} + 3.4mm)"}.get(where, X)
        top = f"calc({Y} - 3.4mm)" if where == "t" else (f"calc({Y} + 3.4mm)" if where == "b" else Y)
        dots.append(f'<span class="c" style="left:{left};top:{top}">{n}</span>')
    pic = os.path.join(out, name + ".jpg")
    pic = pic if os.path.exists(pic) else os.path.join(out, name + ".png")
    src = "file:///" + pic.replace(chr(92), "/")
    margin = "margin-left:9.6mm;" if gutter else ""
    return (f'<div class="shot" style="width:{width_mm - (9.6 if gutter else 0)}mm;{margin}">'
            f'<img src="{src}">{"".join(dots)}</div>')


def key(items, start=1):
    return '<ol class="key">' + "".join(f'<li data-n="{n}">{t}</li>' for n, t in enumerate(items, start)) + "</ol>"




def page(n, title, lead, body, version):
    head = f'<h1><span class="n">{n}</span>{title}</h1>' if n else f"<h1>{title}</h1>"
    return (f'<section class="page">{head}<p class="lead">{lead}</p>{body}'
            f'<div class="foot"><span>Build Buddy {version} · How to use</span><span>{n or ""}</span></div></section>')


def ui(t):
    return f'<span class="ui">{html.escape(t)}</span>'


def pages(shots, out, version):
    S = lambda name, mm, numbers=True: shot_html(name, shots, mm, out, numbers)   # noqa: E731
    logo = "file:///" + os.path.join(HERE, "build_buddy_logo.png").replace("\\", "/")
    toc = ["Getting started", "The main window", "Simple and Full", "Your character", "Levels and feats", "Problems", "Numbers",
           "In a fight", "Goals", "Gear", "Enchanting and the shopping list", "Buffs and skills", "Spells", "Feats and deities",
           "Importing builds", "Comparing and sharing", "Graphs and companions", "Good to know"]
    p = [f"""<section class="page cover">
<img src="{logo}" style="width:46mm">
<h1>Build Buddy</h1>
<div class="sub">How to use: a picture guide</div>
<p class="what">A build planner for Arelith. Plan a character level by level, the way builders do in
spreadsheets, but with the rules built in: every class, feat, skill and ability pick is checked as you make
it, and Build Buddy works out your HP, attack, AC, saves, skills and damage with your gear and buffs.</p>
<div class="toc">{"".join(f"<div><span>{i}</span>{t}</div>" for i, t in enumerate(toc, 1))}</div>
<p class="ver" style="margin-top:12mm">{version} · This is an alpha: it works, but it's still being improved.
Nearly every picture here comes from an example build, Grimjaw, a Half-Orc Fighter / Blackguard.</p>
</section>"""]

    p.append(page(1, "Getting started", "Use it in your browser, or on your PC.", f"""
<div class="tip"><b>Is it allowed?</b> Yes. Build Buddy is an offline planner: it never touches the game.
Its rules come from Arelith's game files, the Arelith wiki and real characters made in the PGCC. The PGCC is
still the final word on what's legal.</div>
<h2>In your browser</h2>
<p>Open <b>venassap.github.io/build-buddy</b> on a computer or a phone: nothing to install. The first visit takes a
little longer; after that it works offline too. Builds are kept in that browser, on that device only, and clearing the
browser's data deletes them. So save the ones you care about as a file: click the build's name at the top, then
{ui("Share this build")}. This guide shows the desktop version. The browser version works much the same way, and both open the same
files.</p>
<h2>On your PC</h2>
<ol class="steps">
<li><h3>Install Python</h3>Build Buddy is a Python program. Go to <b>python.org/downloads</b>, click the big
{ui("Download Python")} button and run what you downloaded. Newer versions open a black window with a few
questions the first time: type <span class="k">y</span> and press <span class="k">Enter</span> for each.
Older versions show an installer: tick {ui("Add python.exe to PATH")} at the bottom of the first screen, then
click {ui("Install Now")}. If you already run Arelith Buddy, you have Python: skip this.</li>
<li><h3>Unzip Build Buddy</h3>Unzip the whole zip into a folder of its own, for example
<b>Documents\\Build Buddy</b>. Keep the files and the <b>data</b> folder together: Build Buddy needs them
all.</li>
<li><h3>Start it</h3>Double-click <b>build_buddy.py</b>. A black console window may open behind Build
Buddy: leave it open, closing it closes Build Buddy.</li>
<li><h3>Make a shortcut</h3>Click {ui("☰")} at the top right, then {ui("Make shortcut")}. It puts Build Buddy, with its own icon,
on your Desktop and in the Start menu. To pin it to the taskbar, right-click the Desktop shortcut and choose
{ui("Pin to taskbar")} (on Windows 11 it may be under {ui("Show more options")}).</li>
</ol>
<h2>Your builds on your PC</h2>
<p>Builds are saved in a <b>Builds</b> folder next to build_buddy.py ({ui("Save")} and {ui("Open…")} at the
top). A build is one small .json file, easy to send to a friend.</p>
<h2>Window off the screen?</h2>
<p>Build Buddy always opens on your screen. {ui("☰")} › {ui("Fit to screen")} fills it, and
<span class="k">F11</span> (or {ui("☰")} › {ui("Full screen")}) goes full screen; <span class="k">F11</span> or <span class="k">Esc</span>
comes back.</p>""", version))

    p.append(page(2, "The main window", "Your character on the left, its 30 levels in the middle, everything "
                  "it adds up to on the right.", S("main", 178) + key([
        f"{ui('New')}, {ui('Open…')}, {ui('Save')} and {ui('Save as…')}: your builds, in the Builds folder. "
        "<span class=\"k\">Ctrl+S</span> saves, <span class=\"k\">Ctrl+O</span> opens.",
        f"{ui('Import build…')}: a Top-Rated build (the Build Compendium Revamped), one from the older Build Compendium, or your own spreadsheet.",
        f"{ui('↶ Undo')} and {ui('↷ Redo')} (<span class=\"k\">Ctrl+Z</span>, <span class=\"k\">Ctrl+Y</span>): "
        "your last 100 changes to the build. Before them: the " f"{ui('Level-up guide…')} (what to pick at each level, to follow in "
        f"game), and {ui('Compare…')} and {ui('Share ▾')} (page 16).",
        f"{ui('☰')}: {ui('Fit to screen')}, {ui('Full screen')} (<span class=\"k\">F11</span>) and "
        f"{ui('Make shortcut')} (Desktop and Start menu), {ui('Animal companions…')}, the colour {ui('Theme')}, and {ui('Report a problem, and credits…')}.",
        "<b>Character</b>: race, alignment, deity, Gifts and ability scores.",
        "<b>Levels</b>: one row per level, with its class, BAB, ability increase and feats. A ✓ means the level "
        "is fine; ✗ and ! point at a problem. Click a row to edit that level, or a feat to go straight to the feat picker.",
        "<b>The level you clicked</b>: its class and feat picks. Drag the bar above it to make it bigger.",
        "<b>The tabs</b>: Problems, Numbers, Gear, Buffs, Spells, Skills and Feats."]), version))

    p.append(page(3, "Simple and Full", "Two views of the same build. Switch at the top right whenever you like.",
                  S("simple", 178) + key([
        f"<b>The switch</b>: {ui('Simple')} has less on screen, {ui('Full')} has everything. The rules, the numbers and your build are "
        "the same in both. A fresh download starts in Simple, and Build Buddy remembers what you pick.",
        "<b>The Next line</b>: the one thing to do next, in the order you'd make a character. Something against the rules comes "
        "first, in red.",
        f"{ui('Take me there')} opens what it's about: the list of races, the feat picker for that slot…",
        "<b>Levels</b>: click a feat, an empty slot or a +1 to pick or change it.",
        "<b>Numbers</b>, one line each. Click one to see where it comes from.",
        f"{ui('☰')} has the buttons Simple leaves out: {ui('Save as…')}, {ui('Import build…')}, {ui('Level-up guide…')} and {ui('Compare…')}."]) +
        f"<p>{ui('See them all')} on the Next line lists everything still to do or fix. The rest of this guide shows "
        f"{ui('Full')}.</p>", version))

    p.append(page(4, "Your character", "The left-hand panel: who your character is before level 1.",
                  f'<div class="row"><div style="width:52mm">{S("character", 52)}</div><div class="col">' + key([
        "<b>Race</b>. Under it: the race's ability changes, its ECL and how many Gifts it may take. Races with a "
        f"Bloodline (Ogre, Orog, Firbolg, the Half-Giants, Gith…) get a {ui('Bloodline')} drop-down here too.",
        "<b>Alignment</b>, with the Deity, Domains (Clerics), School (Wizards) and Status (Free, Slave, "
        "Outcast) under it.",
        f"<b>Deity</b>: {ui('Choose…')} lists the deities your build can follow (see page 14).",
        "<b>Gifts</b>, checked against your race's allowance.",
        "<b>Abilities</b>: point buy with − and +, 30 points as in the PGCC. <b>Start</b> is with your race and "
        "Gifts; <b>Lvl 30</b> your hard scores at level 30 with every ability increase.",
        "<b>Notes</b>: anything you want to keep with the build. Imported builds put what didn't match here."])
                  + "</div></div>", version))

    p.append(page(5, "Levels and feats", "Click a level in the table, then pick its class and feats below it. Or click a feat, or an empty slot, right in the table.",
                  S("level", 120) + key([
        "<b>Class</b>. A new class must be taken 3 levels in a row (as on Arelith): Build Buddy won't let you "
        "break that.",
        "<b>for N level(s)</b> and Set fills several levels at once.",
        "<b>General feat</b>: click it to choose. Levels 4, 8, 12… also have a <b>+1 ability</b> here.",
        "<b>Class bonus feat</b>, and the Human bonus feat at level 1. Feats the level gives you for free are "
        "listed in grey."]) + "<h2>Choosing a feat</h2>" + S("featpicker", 150) + key([
        "<b>Search</b> by name, or by what a feat does.",
        f"Three switches: headings, {ui('Also feats I can’t take here')} (each with what it still needs), and descriptions.",
        "The feats for this slot, under headings. Click a heading to fold it. Double-click a feat to take it.",
        "Point at a feat to see what it does, what you get and what it needs."]) +
                  "<p><b>Class colours</b>: each class's levels have their own soft colour. Click a class above the table to change "
                  f"it, or turn colours off in {ui('☰')}.</p>", version))

    p.append(page(6, "Problems", "Everything wrong with the build, in one list.",
                  f'<div class="row"><div style="width:95mm">{S("problems", 95)}</div><div class="col">' + key([
        "The tab shows how many errors (✗) and warnings (!) the build has.",
        "Click a problem to jump to its level, or to where you put it right. "
        f"{ui('Find me a legal fix')} tries to move feats and skill points so they're legal, and shows you every change first."]) + """
<p><span style="color:#c4373a;font-weight:700">Red ✗</span>: an error. The game won't let you do this.</p>
<p><span style="color:#b07a12;font-weight:700">Yellow !</span>: worth a look, like feats still to pick
or a class not taken 3 levels in a row.</p>
<p><span style="color:#3b78c4;font-weight:700">Blue i</span>: a reminder, like levels with no class yet.</p>
<p>Here Grimjaw took Great Cleave at level 1 without Cleave, Power Attack or the BAB, and losing Power Attack
breaks Divine Might and Divine Shield too.</p></div></div>""", version))

    p.append(page(7, "Numbers", "HP, attacks, damage, AC and saves, with every bonus spelled out.",
                  f'<div class="row"><div style="width:96mm">{S("numbers", 96)}</div><div class="col">' + key([
        "<b>Show numbers for</b>: your full build, one level, or <b>Level selected in the table</b> to follow "
        "the row you click.",
        "<b>At a glance</b>: HP, attack, damage, AC and saves. Click one to jump to its breakdown.",
        "<b>Hit points</b>, with gear and buffs, and naked.",
        "<b>Attack</b> for each weapon: the whole sequence, then where every point comes from.",
        "<b>Damage</b>: the dice and the bonus.",
        "Your <b>average normal hit and critical</b>, before the target's resistances.",
        "Tick the damage lines that apply (songs, sneak attack, essences…) and Build Buddy adds them up. "
        "Your ticks are saved with the build."]) + """
<p>Under your attacks and your Armour class are <b>Damage per round</b> and <b>How often you're hit</b>: see the next page.</p>
<div class="tip"><b>Gear and buffs</b> count only when you've filled them in (Gear and Buffs tabs). The
numbers below Attack go on: unarmed attacks, Armour class, saves, and spell and ability DCs.</div>
</div></div>""", version))

    p.append(page(8, "In a fight", "What your numbers mean against a real enemy. All of it starts on the Numbers tab.",
                  f"""<div class="row"><div class="col"><h2>Damage per round</h2>{S("round", 85, False)}
<p>Click {ui("Set AC…")} or {ui("Set concealment…")} under your attacks. You see each attack's chance to hit and crit, and your average
damage a round. Concealment starts at 0%; many opponents have 50%, from Improved Invisibility. {ui("Raise it…")} finds what would
add the most damage.</p></div>
<div class="col"><h2>How often you're hit</h2>{S("hits", 85, False)}
<p>Click {ui("Set enemy's AB…")} under your Armour class: how often their attacks land, with your AC and concealment, and with or
without Blind-Fight on their side.</p></div></div>
<div class="row"><div class="col"><h2>Debuffs on the enemy</h2>{S("debuffs", 85, False)}
<p>Click {ui("Debuffs…")} beside either of them, or open the same list at the bottom of the Buffs tab. Tick what lowers the enemy's
AC and AB, like Curse Song or Oath of Wrath, from you or a friend.</p></div>
<div class="col"><h2>Effective AB and AC</h2>{S("effective", 85, False)}
<p>Click its arrow, under How often you're hit: what your AB and AC are worth with those debuffs on the enemy.</p></div></div>""", version))

    p.append(page(9, "Goals", "Say what you want to reach, and see what could get you there.",
                  S("goals", 96) + key([
        f"{ui('Goals…')} on the Numbers tab: type the numbers you want, such as AB 50. Leave the rest blank. "
        "They're saved with the build.",
        "Each goal shows green when you reach it, or red with how far off you are."]) +
                  f"<p>{ui('Save and find a plan…')} in the Goals window looks for changes that reach all your goals "
                  "together, or get as close as it can.</p>"
                  "<h2>What could raise this?</h2><p>Click this link beside AB, AC, a save or a goal. Build Buddy tries "
                  "changes on a copy of your build and lists the ones that work without breaking a rule.</p>" +
                  S("raise", 128) + key([
        "The number to raise. The list also has AC in Expertise, HP and the saves vs spells.",
        "<b>What you could change</b>: the gain, what it takes, and what else it moves. Each gain is for that change "
        "alone, so they don't always add up.",
        "Click a line for its details.",
        f"{ui('Try it')} puts the change in your build. <span class=\"k\">Ctrl+Z</span> in the main window takes it "
        "back."]), version))

    p.append(page(10, "Gear", "Your items, slot by slot, read from their properties.",
                  f'<div class="row"><div style="width:84mm">{S("gear", 84)}</div><div class="col">' + key([
        f"<b>Slots</b>. {ui('Overview')} at the top shows every item and the totals.",
        "<b>The weapon</b> (or armour's base AC, or shield).",
        "<b>Essences</b> on a melee weapon in a hand: one permanent, one temporary. They add damage and use "
        "no motes. Build Buddy warns you when a buff (Elemental Weapon, Darkfire…) removes "
        "the temporary one, when to put it on after Corrupt Weapon or Bless Weapon, or a permanent one replaces damage the weapon came with.",
        "<b>The item's properties</b>: paste them from the item's window in the game, or type shorthand like "
        "<b>+1 Str, Con, Wis</b> or <b>+1 AC</b>.",
        "<b>What Build Buddy read</b>, line by line. Anything it didn't understand is in yellow or red.",
        f"{ui('Add property…')}: pick a property from a list instead of typing it.",
        f"{ui('Pick from recipes…')}: the Arelith wiki's craftable items for the slot.",
        f"{ui('Enchant…')}: the Enchanter (next page).",
        f"{ui('Shopping list…')}: everything to get in the game (next page)."]) + "</div></div>", version))

    p.append(page(11, "Enchanting and the shopping list", "Dweomercraft within each item's motes, and a list "
                  "of what to craft and enchant.", S("enchanter", 100) + key([
        "<b>The mote cap</b>: your level and Dweomercraft tier, minus what the item already uses.",
        f"Choose an aspect and {ui('Add to the list')}.",
        "What you're adding, with its motes and gold.",
        f"<b>The total</b>. {ui('Imbue Dweomers')} adds them to the item. Someone else enchanting it? Tick "
        f"{ui('Someone else enchants it')} and set their level and tier."]) + S("shopping", 104) + key([
        f"{ui('Copy')}: paste it into Discord or Notepad.",
        f"{ui('Save as…')}: a text file in your Builds folder.",
        "Items to craft from a recipe, with the crafting skill and the recipe's level.",
        "Items made from a plain base item, with what to enchant on and its motes and gold."], 1), version))

    p.append(page(12, "Buffs and skills", "What's on, and where your skill points go.",
                  f'<div class="row"><div class="col">{S("buffs", 86)}' + key([
        "<b>Caster level</b> for your buffs (blank: your own) and potions.",
        f"Tick what's on. {ui('Add…')} makes a custom buff, written like item properties. Two of a kind "
        "(War Cry and Battletide…) don't stack: the one ticked last counts. Spells say if your build casts them or if they come from an item "
        "or a friend; you can tick them all.",
        "<b>From a friend</b>: class buffs another player puts on you, like a Knight's Rallying Cry or a Bard's song. Under it are "
        "<b>Debuffs on the enemy</b> and what only works for other classes. The search finds them all."]) +
                  f'</div><div class="col">{S("skills", 86)}' + key([
        "Skill points spent and left.",
        "Double-click a skill (or select it and type) to set its ranks at level 30.",
        "Click a skill for its total with every bonus."]) + "</div></div>", version))

    p.append(page(13, "Spells", "What your character can cast. Buffs you have on are ticked on the Buffs tab.",
                  f'<div class="row"><div style="width:100mm">{S("spells", 100)}</div><div class="col">' + key([
        f"<b>Search</b> by name or by what a spell does, pick a school, or show only what you {ui('Can cast now')} or "
        f"{ui('My picks')}.",
        "<b>Each spell level</b>, with your slots a day. Click it to see how they add up.",
        "<b>Tick the spells you'll learn</b>, if your class learns a set number (Sorcerer, Bard, Favored Soul…). They "
        "fill up in the order you tick them, and the Level-up guide says when to take each one.",
        f"{ui('Learn it sooner')} moves a picked spell up that order.",
        f"{ui('Show in Buffs')}: go to the same spell on the Buffs tab, to count it in your numbers.",
        "<b>What the spell does</b>, in the game's own words, and which other classes get it."]) + """
<p>Grey spells can't be cast yet: the list says which level or ability score they need. A Cleric's domain spells are
here too, and a specialist Wizard's barred school is grey.</p></div></div>""", version))

    p.append(page(14, "Feats and deities", "Look anything up.",
                  f'<div class="row"><div style="width:72mm">{S("search", 72)}</div><div class="col">' + key([
        "<b>Feats</b> tab: type part of a feat's name.",
        "Every feat that matches.",
        "Which classes get it, at what level, and what it needs."]) + "</div></div>" +
                  "<h2>Choosing a deity</h2>" + S("deity", 118) + key([
        "Search by name.",
        "Only the deities this build can follow (alignment, race, domains). Untick to see them all.",
        "Every deity with its alignment and races; click one for its details."]), version))

    p.append(page(15, "Importing builds", "Start from a build that's already written down.",
                  S("import", 130) + key([
        "Top-Rated builds (the Build Compendium Revamped) and Other builds (the older Compendium), saved in "
        "Build Buddy. Search, then double-click a build.",
        f"{ui('My own spreadsheet…')}: copy your build's cells in Google Sheets or Excel and paste them in, or "
        "open the sheet saved as .xlsx or .csv (Google Sheets: File › Download)."]) + """
<p>Levels, classes, feats and ability increases come in, and from most sheets the race, starting stats, Gifts
and skills too. Top-Rated builds bring their builder's notes. Anything Build Buddy changed or couldn't match goes
in the build's Notes. <b>Update from Google Sheets</b> fetches the newest Top-Rated sheets.</p>
<div class="tip"><b>Sheets can be out of date.</b> Arelith changes; old sheets don't. Check the Problems tab
after importing.</div>""", version))

    p.append(page(16, "Comparing and sharing", "See what changes between two builds, and show yours to others.",
                  S("compare", 118) + key([
        f"{ui('Compare…')} at the top puts your build beside a saved build, a Compendium build, your last saved version or "
        "one of your gear sets.",
        "<b>What counts</b>: gear and buffs, gear only, or neither.",
        "The numbers side by side. Green: the other one is higher. Red: it's lower.",
        "Click a line to see where its difference comes from.",
        f"{ui('Wear this set')} puts the gear set on."]) +
                  f"<p><b>Gear sets</b>: {ui('Gear sets ▾')} on the Gear tab keeps what you're wearing under a name, to swap or "
                  "compare. They're saved with the build.</p><h2>Sharing your build</h2>"
                  f'<div class="row"><div style="width:72mm">{S("export", 72, False)}</div><div class="col">'
                  f"<p>{ui('Share ▾')} at the top has two ways:</p><p><b>Share as text</b>: a short summary to paste into Discord, "
                  "WhatsApp or a forum. Tick the parts you want in it.</p><p><b>Export to spreadsheet</b>: the whole build for "
                  "Excel, LibreOffice or Google Sheets (there: File › Import › Upload). Tick what to include. Import it with "
                  f"{ui('My own spreadsheet…')} and the build comes back, gear and buffs too.</p></div></div>", version))

    p.append(page(17, "Graphs and companions", "Two builds against every AC and AB, and what your animal companion can do.",
                  f"""<h2>The graphs</h2><div class="row"><div class="col">{S("graph", 85, False)}</div>
<div class="col">{S("hitgraph", 85, False)}</div></div>
<p>In {ui("Compare…")}, click {ui("Graphs…")}. <b>Damage you do</b> shows the damage a round of both builds (or gear sets) against
every AC, and where one overtakes the other. Point at the graph for the numbers at one AC.
It counts the damage that always applies, not the lines you ticked on the Numbers tab. <b>How often you're hit</b>
compares the defence of both builds the same way, at every enemy AB.</p>
<h2>Animal companions</h2>
<div class="row"><div style="width:92mm">{S("pet", 92, False)}</div><div class="col">
<p>Builds with a companion get this card on the Numbers tab. Pick your animal there. For a Beast-Master it
also shows its attack on marked and favored enemies. The arrow folds the card away.</p>
<p>Its own buffs are on the <b>Buffs</b> tab. {ui("☰")} › {ui("Animal companions…")} puts all nine side by
side, and says which is best at what.</p>
<div class="tip"><b>Ranger companions are bugged</b> in the game right now. Build Buddy shows the numbers they really have,
measured in the PGCC, not the ones on the wiki.</div></div></div>""", version))

    p.append(page(18, "Good to know", "What Build Buddy knows, what it doesn't yet, and how to report a problem.",
                  f"""
<h2>Gear tips</h2>
<ul>
<li><b>Runes</b>: {ui("Add a crafted rune")} in the Enchanter offers Lesser, Greater and Masterwork (tiers 1-3)
and says which kind to get (Bejeweled for jewellery, Blade for melee weapons; Woven, Forged or Etched by what
the item is made of). A rune in a script other than Thorass only counts if your character knows one of its
languages (Improved Dweomercrafting reads them all).</li>
<li><b>Already enchanted in game?</b> Paste it as it is, unless it's naturally runic and over its cap (the
Enchanter tells you): then paste only what it came with and add your own properties with
{ui("Enchant…")}.</li>
<li><b>Ammunition and thrown weapons</b>: {ui("Enchant…")} opens the Assembly Template instead (template,
essences and weapon spells).</li>
<li><b>Ticked damage</b>: dice count as their average, the total is rounded down, and it's before the
target's resistances. You decide what stacks.</li>
</ul>
<h2>Checked against the game</h2>
<p>Real PGCC characters (Wizard / Loremaster / Specialist, Fighter / Loremaster, Cleric / Bard, Rogue /
Invisible Blade, Rangers, Blackguards, Monks and more): naked, geared and buffed HP, AB, AC, saves, damage and
critical range all match.</p>
<h2>Not covered yet</h2>
<ul><li>Open Hand of Deliverance's Force damage above Spiritual Novice.</li>
<li>Summons and familiars. Some of the buffs for animal companions aren't tested in the game yet.</li>
<li>Whether all debuffs stack with each other. Buffs from a friend follow the game's own descriptions; they aren't tested in
the PGCC yet.</li>
<li>Spells from a Warlock pact or a path. The number of spells a class knows is from the wiki.</li>
<li>Some spells' exact numbers: if one is off, use a custom buff and please report it.</li>
<li>Server-side rules the game files don't show. The PGCC decides.</li></ul>
<h2>Something not right?</h2>
<p>Report it on GitHub
(<b>github.com/Venassap/build-buddy/issues</b>, which needs a free account). Please send:</p>
<ul><li>your build: its .json file from the Builds folder, or a link from {ui("Share this build")} in the browser,</li>
<li>what Build Buddy says, and what the PGCC or the game says, ideally with a screenshot of the character
sheet,</li>
<li>for an item that isn't read right: its properties text.</li></ul>
<h2>Made with AI</h2>
<p>Claude Code, Anthropic's AI coding tool, wrote all of Build Buddy's code.
Venassap runs the project: deciding what it should do, and testing it against real characters in the PGCC.</p>
<h2>Credits</h2>
<p>Rules and data: Arelith's game files and the Arelith wiki (wiki.nwnarelith.com) and its editors. Builds:
the Build Compendium Revamped, the Arelith Discord Build Compendium and the builders who wrote them. Item recipes: the Arelith wiki, via
Arelith Buddy. Thanks to The Figure, whose Character Planner gave us the idea for the damage graph.</p>
<p>Build Buddy is a fan-made planning aid, not an official Arelith tool.</p>""", version))
    return p


def find_browser():
    for b in BROWSERS:
        if os.path.exists(b):
            return b
    raise SystemExit("Needs Microsoft Edge or Google Chrome to print the PDF.")


def build_pdf(shots, out, version, pdf=PDF):
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Build Buddy - How to use</title>'
           f"<style>{CSS}</style></head><body>{''.join(pages(shots, out, version))}</body></html>")
    page_file = os.path.join(out, "guide.html")
    with open(page_file, "w", encoding="utf-8") as f:
        f.write(doc)
    tmp = os.path.join(out, "guide.pdf")
    if os.path.exists(tmp):
        os.remove(tmp)
    subprocess.run([find_browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", f"--print-to-pdf={tmp}",
                    "file:///" + page_file.replace("\\", "/")], check=True, capture_output=True, timeout=180)
    size, end = -1, time.time() + 60        # Edge can return before it has written the file
    while time.time() < end:
        now = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        if now and now == size:
            break
        size = now
        time.sleep(1)
    shutil.copy(tmp, pdf)
    return pdf


def debug(out, marks):
    """Each screenshot with its callouts drawn on, to check where they land."""
    from PIL import ImageDraw
    for name, ((w, h), lst) in marks.items():
        img = Image.open(os.path.join(out, name + ".png")).convert("RGB")
        d = ImageDraw.Draw(img)
        for n, (x, y, where) in lst:
            d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(245, 179, 47), outline="white", width=2)
            d.text((x - 4, y - 7), str(n), fill="black")
        img.save(os.path.join(out, name + "_debug.png"))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="bb_guide_")
    os.makedirs(out, exist_ok=True)
    app, root, s = all_shots(out)
    debug(out, s.marks)
    print("screenshots in", out)
    print("wrote", build_pdf(s.marks, out, BB.VERSION))
