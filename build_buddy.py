"""Build Buddy: plan an Arelith build, level by level, with every pick checked against the
game's own tables (and the Arelith wiki). The PGCC stays the final word.

Run: python build_buddy.py
"""
import json
import re
import os
import sys
import time
import tkinter as tk
from tkinter import font as tkfont, ttk, filedialog, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as R
import bb_numbers as N
import goals as GO
import gear as G
import buffs as BF
import classcolours as CC
import feathelp as FH
import classlines as CLL
import companions as CP
import spells as SP
import screens as SC
import shortcuts
import damage as DM
import debuffs as DB
from dialogs import (About, Companions, DamageRound, Debuffs, EnemyHits, ReachGoals, ShoppingList, LevelGuide, ShareText, ExportSheet, Compare, NameBox, FixPreview, Goals, RaiseNumber, ChoicePicker, ClassColour, BloodlinePicker, ARELITH_SKILL_USES, SteedPicker, FeatPicker, DeityPicker, Enchanter, AssemblyTemplate, RecipePicker, CustomBuff, AddProperty, CompendiumPicker)

import bb_style as ST
import themes
from bb_style import (APP_NAME, BG, PANEL, TEXT, DIM, READ_OK, HOVER_BG, SELECTED_BG, EDGE, ERROR, WARN, OK, INFO, ACCENT,
                      KIND_COLOR, KIND_MARK, S)
VERSION = "Alpha 1.12"
SETTINGS = os.path.join(HERE, "build_buddy_settings.json")
# the order of Arelith's character creation window (Wisdom before Intelligence)
SHOWN_ABILITIES = ("Str", "Dex", "Con", "Wis", "Int", "Cha")
FOE_BUFFS, OTHER_BUFFS = "Debuffs on the enemy", "Only for other classes"       # the last two groups on the Buffs tab


def load_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_settings(s):
    try:
        with open(SETTINGS, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=1)
    except OSError:
        pass


class SmoothScroll:
    """Glides a canvas to where the mouse wheel sends it, and keeps its place when what's on it is drawn again."""

    def __init__(self, canvas, bar):
        self.cv, self.high, self.goal, self.job = canvas, 1, 0, None
        canvas.configure(yscrollincrement=1)
        bar.configure(command=self.bar)
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", self.wheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        canvas.bind("<Destroy>", lambda e: self.stop())

    def stop(self):
        if self.job:
            self.cv.after_cancel(self.job)
            self.job = None

    def sized(self, width, high):
        """The canvas was drawn again, this high: stay where it was."""
        y = self.cv.canvasy(0)
        self.high = max(1, int(high))
        self.cv.configure(scrollregion=(0, 0, width, self.high))
        self.to(y)

    def to(self, y):
        now, most = self.cv.canvasy(0), max(0, self.high - self.cv.winfo_height())
        self.cv.yview_scroll(int(round(min(max(0, y), most) - now)), "units")          # a unit is a pixel

    def bar(self, *how):
        self.stop()
        if how[0] == "scroll" and how[2].startswith("unit"):
            how = ("scroll", int(how[1]) * S(24), "units")
        self.cv.yview(*how)

    def wheel(self, e):
        start = self.goal if self.job else self.cv.canvasy(0)
        self.goal = min(max(0, start - e.delta / 120 * S(80)), max(0, self.high - self.cv.winfo_height()))
        if not self.job:
            self.step()

    def step(self):
        left = self.goal - self.cv.canvasy(0)
        if abs(left) < 1:
            self.job = None
            return
        move = left * 0.3
        self.cv.yview_scroll(int(move) if abs(move) >= 1 else (1 if left > 0 else -1), "units")
        self.job = self.cv.after(10, self.step)


class App:
    def __init__(self, root):
        self.root = root
        self.data = R.GameData()
        self.build = R.Build()
        self.path = None
        self.dirty = False
        self._undo, self._redo, self._undo_build, self._last = [], [], None, None     # Undo / Redo (see _track)
        self.settings = load_settings()
        # Simple (less on screen, and a "Next" line) or Full. New players start in Simple; whoever has used Build Buddy
        # before keeps the window they know
        self.settings.setdefault("view", "full" if self.settings else "simple")
        self.num_open = {"Hit points"}          # Simple: the numbers that are folded open
        self.sel_level = 1
        try:
            ST.SCALE = max(1.0, root.winfo_fpixels("1i") / 96.0)
        except tk.TclError:
            ST.SCALE = 1.0
        self._style()
        root.title(f"{APP_NAME} {VERSION}")
        root.configure(bg=BG)
        # where it was last time, or centred: always inside a screen and above its taskbar
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        was = SC.parse(self.settings.get("geometry"))
        w, h = was[:2] if was else (S(1400), S(860))
        frame = SC.frame_size(ST.SCALE)
        centre = SC.centre_of(*was, frame) if was else (sw // 2, sh // 2)
        area = SC.area_at(root, *centre, ST.SCALE)
        root.minsize(min(S(1100), area[2] - frame[0]), min(S(680), area[3] - frame[1]))
        w, h, x, y = SC.fit(w, h, area, centre, frame)
        root.geometry(f"{w}x{h}+{x}+{y}")
        if self.settings.get("maximised"):
            root.state("zoomed")
        self.full = None            # (size and place, "normal" or "zoomed") from before full screen, while it's on
        root.bind("<F11>", self.toggle_full_screen)
        # Ctrl+S / Ctrl+O, Ctrl+Shift+S for Save as: in the main window only (not in a dialog that's open)
        def key(fn):
            def go(e):
                if e.widget.winfo_toplevel() is root:
                    fn()
                return "break"
            return go
        root.bind_class("Text", "<Control-o>", lambda e: None)     # Tk's "open a new line" there, not wanted
        root.bind_all("<Control-s>", key(lambda: self.save()))
        root.bind_all("<Control-S>", key(lambda: self.save_as()))
        root.bind_all("<Control-o>", key(lambda: self.open()))

        def undo_key(fn):            # in a text box Ctrl+Z undoes your typing there (Tk's own), not a build change
            def go(e):
                if e.widget.winfo_toplevel() is root and not isinstance(e.widget, (tk.Text, tk.Entry)):
                    fn()
                    return "break"
            return go
        root.bind_all("<Control-z>", undo_key(lambda: self.undo()))
        root.bind_all("<Control-y>", undo_key(lambda: self.redo()))
        root.bind_all("<Control-Z>", undo_key(lambda: self.redo()))
        root.bind("<Escape>", lambda e: self.leave_full_screen() if self.full else None)
        # the size above is worked out from estimates: once it's showing, measure it and pull it fully on screen
        root.after(150, self.keep_on_screen)
        try:
            if os.path.exists(shortcuts.ICON):
                root.iconbitmap(default=shortcuts.ICON)
        except tk.TclError:
            pass
        try:
            self.logo = tk.PhotoImage(file=os.path.join(HERE, "build_buddy_logo.png"))
            root.iconphoto(True, self.logo.subsample(max(1, self.logo.width() // 64)))
        except tk.TclError:
            pass
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self._toolbar()
        body = tk.PanedWindow(root, orient="horizontal", bg=BG, sashwidth=6, bd=0)
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.body = body
        self._next_line()
        # the character panel scrolls when the window is shorter than it
        outer = tk.Frame(body, bg=PANEL)
        self.left_canvas = tk.Canvas(outer, bg=PANEL, highlightthickness=0, bd=0)
        lsb = ttk.Scrollbar(outer, orient="vertical", command=self.left_canvas.yview)
        self.left_canvas.configure(yscrollcommand=lsb.set)
        self.left = tk.Frame(self.left_canvas, bg=PANEL)
        win = self.left_canvas.create_window(0, 0, window=self.left, anchor="nw")
        self.left.bind("<Configure>", lambda e: self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all")))
        self.left_canvas.bind("<Configure>", lambda e: self.left_canvas.itemconfigure(win, width=e.width))
        self.left_canvas.pack(side="left", fill="both", expand=True)
        lsb.pack(side="right", fill="y")

        def wheel(e):
            if self.left.winfo_reqheight() > self.left_canvas.winfo_height():
                self.left_canvas.yview_scroll(int(-e.delta / 120), "units")
        self.left_canvas.bind("<Enter>", lambda e: self.left_canvas.bind_all("<MouseWheel>", wheel))
        self.left_canvas.bind("<Leave>", lambda e: self.left_canvas.unbind_all("<MouseWheel>"))
        self.mid = tk.Frame(body, bg=BG)
        self.right = tk.Frame(body, bg=PANEL)
        body.add(outer, minsize=S(270), width=S(300))
        body.add(self.mid, minsize=S(520), width=S(640))
        body.add(self.right, minsize=S(330), width=S(440))
        self._character_panel()
        self._levels_panel()
        self._right_panel()
        self._apply_view()
        self.refresh()

    # ------------------------------------------------------------ look
    def _style(self):
        s = ttk.Style()
        s.theme_use("clam")
        self.font = ("Segoe UI", 10)
        self.bold = ("Segoe UI", 10, "bold")
        self.small = ("Segoe UI", 9)
        self.big = ("Segoe UI", 12, "bold")
        s.configure(".", background=PANEL, foreground=TEXT, fieldbackground=BG, font=self.font,
                    bordercolor=EDGE, lightcolor=PANEL, darkcolor=PANEL)
        s.configure("Treeview", background=BG, fieldbackground=BG, foreground=TEXT, borderwidth=0)
        self._row_height()
        s.map("Treeview", background=[("selected", SELECTED_BG)], foreground=[("selected", TEXT)])
        s.configure("Treeview.Heading", background=PANEL, foreground=DIM, relief="flat", font=self.small)
        s.map("Treeview.Heading", background=[("active", HOVER_BG)])
        s.configure("TCombobox", fieldbackground=BG, background=PANEL, foreground=TEXT, arrowcolor=TEXT)
        s.map("TCombobox", fieldbackground=[("readonly", BG)], foreground=[("disabled", DIM), ("readonly", TEXT)],
              background=[("disabled", PANEL), ("active", HOVER_BG)], arrowcolor=[("disabled", DIM)],
              selectbackground=[("readonly", BG)], selectforeground=[("readonly", TEXT)])
        self.root.option_add("*TCombobox*Listbox.background", BG)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", SELECTED_BG)
        s.configure("TNotebook", background=PANEL, borderwidth=0)
        s.configure("TNotebook.Tab", background=BG, foreground=DIM, padding=(12, 4))
        s.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", TEXT)])
        s.configure("TCheckbutton", background=PANEL, foreground=TEXT, focuscolor=PANEL,
                    indicatorbackground=BG, indicatorforeground=TEXT)
        # the theme's own hover and disabled colours are nearly white, with our light text on top. Tick boxes: only the
        # box itself changes, not the text's background
        s.map("TCheckbutton", background=[("disabled", PANEL), ("active", PANEL)],
              foreground=[("disabled", DIM), ("active", TEXT)],
              indicatorbackground=[("disabled", PANEL), ("pressed", SELECTED_BG), ("active", HOVER_BG)])
        s.configure("TButton", background=HOVER_BG, foreground=TEXT, focuscolor=HOVER_BG)
        s.map("TButton", background=[("disabled", PANEL), ("active", SELECTED_BG)], foreground=[("disabled", DIM)])
        s.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG, arrowcolor=DIM)
        s.map("Vertical.TScrollbar", background=[("disabled", PANEL), ("active", HOVER_BG)])

    def _row_height(self):
        """Table rows fit the text; Compact rows trims the space around it (the text stays the same size)."""
        pad = S(1) if self.settings.get("compact_rows") else S(6)
        ttk.Style().configure("Treeview", rowheight=tkfont.Font(root=self.root, font=self.font).metrics("linespace") + pad)

    def set_compact(self):
        self.settings["compact_rows"] = bool(self.compact_var.get())
        self._row_height()

    def button(self, parent, text, cmd, **kw):
        b = tk.Button(parent, text=text, command=cmd, bg=HOVER_BG, fg=TEXT, activebackground=SELECTED_BG,
                      activeforeground=TEXT, relief="flat", bd=0, padx=10, pady=3, font=self.font,
                      cursor="hand2", **kw)
        return b

    def label(self, parent, text="", fg=None, font=None, **kw):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=fg or TEXT, font=font or self.font, **kw)

    def info(self, parent, text):
        """A small (i): click it for an explanation that would otherwise sit on screen all the time (the user,
        2026-12-18: tidier screens). Click it again, press Esc or click elsewhere to close it. text can be a function,
        for explanations that change with the build."""
        icon = tk.Label(parent, text="\u24d8", bg=parent["bg"], fg=INFO, font=self.font, cursor="hand2", padx=2)
        state = {"pop": None, "closed": 0.0}

        def close(e=None):
            if state["pop"] is not None:
                state["pop"].destroy()
                state["pop"] = None
                state["closed"] = time.monotonic()

        def toggle(e=None):
            if state["pop"] is not None:
                close()
                return
            if time.monotonic() - state["closed"] < 0.3:      # this click is what just closed it
                return
            pop = tk.Toplevel(icon)
            pop.overrideredirect(True)
            pop.configure(bg=EDGE)
            body = tk.Label(pop, text=text() if callable(text) else text, bg=PANEL, fg=TEXT, font=self.small,
                            justify="left", wraplength=S(420), padx=S(10), pady=S(8))
            body.pack(padx=1, pady=1)
            pop.update_idletasks()
            x, y = icon.winfo_rootx(), icon.winfo_rooty() + icon.winfo_height() + 2
            win = icon.winfo_toplevel()
            if x - win.winfo_rootx() > win.winfo_width() / 2:     # on the right of its window: open leftwards
                x = max(win.winfo_rootx(), x + icon.winfo_width() - pop.winfo_reqwidth())
            pop.geometry(f"+{x}+{y}")
            for w in (pop, body):
                w.bind("<Button-1>", close)
                w.bind("<Escape>", close)
            pop.bind("<FocusOut>", close)
            state["pop"] = pop
            pop.focus_force()

        icon.bind("<Button-1>", toggle)
        icon.bind("<Destroy>", close, add="+")
        return icon

    # ------------------------------------------------------------ Simple and Full
    @property
    def simple(self):
        return self.settings.get("view") == "simple"

    def set_view(self, name):
        if name != self.settings.get("view"):
            self.settings["view"] = name
            self._apply_view()
            self.refresh()

    def _apply_view(self):
        """Shows what Simple or Full has on screen. The rules, the numbers and the build are the same in both."""
        simple = self.simple
        for name, b in self.view_btns.items():
            on = name == self.settings["view"]
            b.configure(bg=ACCENT if on else HOVER_BG, fg=BG if on else TEXT, activebackground=ACCENT if on else SELECTED_BG,
                        activeforeground=BG if on else TEXT, font=self.bold if on else self.font)
        # toolbar: the less used buttons are in the menu instead
        for _, _, b in self.full_btns:
            b.pack_forget()
            if not simple:
                b.pack(side="left", padx=(0, 6), before=self.share_btn)
        if self.menu_extra:
            self.more_menu.delete(0, self.menu_extra - 1)
        self.menu_extra = 0
        if simple:
            for i, (text, cmd, _) in enumerate(self.full_btns):
                self.more_menu.insert_command(i, label=text, command=cmd)
            self.more_menu.insert_separator(len(self.full_btns))
            self.menu_extra = len(self.full_btns) + 1
            self.next_box.pack(fill="x", padx=8, pady=(0, 8), before=self.body)
        else:
            self.next_box.pack_forget()
        self._note_room()
        # character: abilities before Gifts, with only what you buy and where it ends
        for w in (self.gift_box, self.ab_box, self.notes_box):
            w.pack_forget()
        for w in (self.ab_box, self.gift_box) if simple else (self.gift_box, self.ab_box):
            w.pack(fill="x")
        self.notes_box.pack(fill="both", expand=True)       # refresh() hides it in Simple while there are no notes
        for w in self.ab_detail:
            w.grid_remove() if simple else w.grid()
        # levels
        self.tree.configure(displaycolumns=("lvl", "class", "feats", "ok") if simple else "#all")
        self._fit_feats()
        self.tree.heading("feats", text="Feats and +1s (click one to pick or change it)" if simple else
                          "Feats (click one to pick or change it)")
        if simple:
            self.compact_btn.pack_forget()
        else:
            self.compact_btn.pack(side="right", before=self.split_box)
        self._hint_room()
        # tabs
        for i, name in enumerate(("Problems", "Numbers", "Skills", "Gear", "Buffs", "Spells", "Feats") if simple else
                                 ("Problems", "Numbers", "Gear", "Buffs", "Spells", "Skills", "Feats")):
            self.nb.insert(i, self.tabs[name])
        if simple and self.nb.select() == str(self.tabs["Problems"]):
            self.nb.select(self.tabs["Numbers"])
        # numbers
        if simple:
            self.num_row.pack_forget()
            self.num_sum.pack_forget()
        else:
            self.num_row.pack(fill="x", padx=8, pady=(8, 2), before=self.num_head)
            self.num_sum.pack(fill="x", padx=6, pady=(6, 0), before=self.pet_box)
        self.num_head.pack_configure(pady=(8, 0) if simple else 0)
        self.num_text.configure(tabs=(S(200),) if simple else "")

    def _fit_feats(self):
        """A Treeview doesn't share the space out again when its columns change: the feats get what the others leave."""
        t = self.tree
        shown = [c for c in t.cget("columns") if c != "feats"] if not self.simple else ["lvl", "class", "ok"]
        room = t.winfo_width() - sum(t.column(c, "width") for c in shown)
        if room > S(100):
            t.column("feats", width=room)

    def _show_tabs(self, p=None):
        """Simple hides the Problems and Feats tabs (while you're not on Problems), and Spells for builds that can't cast."""
        casts = p is not None and any(self.data.classes[c]["name"] in self.data.spells.get("slots", {})
                                      for c in p.classes_up_to(R.MAX_LEVEL))
        for name, hide in (("Problems", self.nb.select() != str(self.tabs["Problems"]) or p is None), ("Feats", True),
                           ("Spells", not casts)):
            state = "hidden" if self.simple and hide else "normal"
            if str(self.nb.tab(self.tabs[name], "state")) != state:
                self.nb.tab(self.tabs[name], state=state)

    def _next_line(self):
        """Simple's line under the toolbar: the one thing to do next, and a button that goes there."""
        self.next = None
        f = self.next_box = tk.Frame(self.root, bg=PANEL)
        self.next_lbl = self.label(f, "", font=self.bold, justify="left", anchor="w")
        self.next_more = self.label(f, "", DIM)
        self.next_btn = self.button(f, "Take me there", lambda: self._next_go())
        self.next_btn.configure(bg=ACCENT, fg=BG, activebackground=ACCENT, activeforeground=BG, font=self.bold)
        self.next_all = self.button(f, "See them all", lambda: self.show_problems())
        self.next_fix = self.button(f, "Find me a legal fix", lambda: FixPreview(self))
        f.bind("<Configure>", lambda e: self.next_lbl.configure(wraplength=max(S(200), e.width - S(620))))

    def show_problems(self):
        self.nb.tab(self.tabs["Problems"], state="normal")
        self.nb.select(self.tabs["Problems"])

    def _draw_next(self, p, probs):
        x = self.next = R.next_step(p, probs)
        kind, shown = x["kind"], R.problem_list(probs)
        self.next_lbl.configure(text={"error": f"\u2717 {x['text']}.", "step": f"Next: {x['text'][0].lower() + x['text'][1:]}.",
                                      "look": f"All filled in. Worth a look: {x['text']}.",
                                      "done": "\u2713 Your build is complete, and no problems found."}[kind],
                                fg={"error": ERROR, "look": WARN, "done": OK}.get(kind, TEXT))
        self.next_more.configure(text=f"Then {x['more']} more thing{'s' if x['more'] > 1 else ''} to do." if x["more"] else "")
        for w in (self.next_lbl, self.next_more):       # after the buttons, so a long line never squeezes them
            w.pack_forget()
        for b, on in ((self.next_btn, kind != "done"), (self.next_fix, R.fix_may_help(probs)), (self.next_all, len(shown) > 1)):
            b.pack_forget()
            if on:
                b.pack(side="right", padx=(0, 8), pady=6)
        self.next_lbl.pack(side="left", padx=(12, 8), pady=8)
        self.next_more.pack(side="left")

    def _next_go(self):
        """Take me there: opens what the Next line is about."""
        x = self.next or {}
        where, lv = x.get("where"), x.get("level") or 1

        def drop(cb):
            def go():
                if cb.winfo_exists():
                    cb.focus_set()
                    cb.event_generate("<Down>")     # opens its list
            self.root.after(60, go)                 # once any scrolling is done: it would close the list again
        at = R.FIX_AT.get(where)
        if at == "character":
            self.root.update_idletasks()
            w = {"race": self.race_cb, "alignment": self.align_cb, "deity": self.deity_btn, "domains": self.domain_cbs[0],
                 "school": self.school_cb, "gifts": self.gift_cbs[0], "status": self.status_cb}.get(where, self.points_lbl)
            high = max(1, self.left.winfo_reqheight())
            y = w.winfo_rooty() - self.left.winfo_rooty()
            top, bottom = (v * high for v in self.left_canvas.yview())
            if not top <= y <= bottom - S(40):
                self.left_canvas.yview_moveto(max(0, y - S(40)) / high)
                self.root.update_idletasks()
            if where == "deity":
                DeityPicker(self)
            elif where == "abilities":
                self._flash(self.ab_box)
            elif x["kind"] != "error" or self.build.race is None:
                drop(w)
            else:
                self._flash(w.master if w.master is not self.left else w)
        elif at or where == "spells":
            self.nb.select(self.tabs[(at or where).title()])
        else:
            self.tree.selection_set(str(lv))
            self.tree.see(str(lv))
            self.root.update()                      # the level's own boxes are drawn when its row is picked
            slot = next((s for s in FH.level_slots(R.Planner(self.data, self.build), lv) if s["key"] == where and s["kind"]), None)
            if x["kind"] == "error" and not (slot and not slot["feat"]):
                self._flash(self.editor)
            elif slot:
                self.pick_feat(lv, slot["key"], slot["kind"], slot["cid"])
            elif where == "increase":
                self._pick_increase(lv)
            elif where == "class":
                drop(self.class_cb)

    def _flash(self, w):
        """A short outline around the part of the window you were taken to."""
        try:
            w.configure(highlightthickness=2, highlightbackground=ACCENT, highlightcolor=ACCENT)
        except tk.TclError:
            return
        self.root.after(1500, lambda: w.winfo_exists() and w.configure(highlightthickness=0))

    def _pick_increase(self, lv):
        """The six abilities in a small menu, at the mouse."""
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG, activeforeground=TEXT,
                    relief="flat", font=self.font)
        for a in SHOWN_ABILITIES:
            m.add_command(label=f"+1 {a}", command=lambda a=a: self.set_increase(lv, a))
        box = self.tree.bbox(str(lv), "feats") or (0, 0, 0, 0)
        m.tk_popup(self.tree.winfo_rootx() + box[0], self.tree.winfo_rooty() + box[1] + box[3])

    # ------------------------------------------------------------ toolbar
    def _toolbar(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=8, pady=8)
        self.full_btns, self.menu_extra = [], 0       # (text, what it does, its button): in the menu in Simple
        for text, cmd in (("New", self.new), ("Open…", self.open), ("Save", self.save),
                          ("Save as…", self.save_as), ("Import build…", self.import_compendium),
                          ("Level-up guide…", lambda: LevelGuide(self)), ("Compare…", self.compare)):
            b = self.button(bar, text, cmd)
            b.pack(side="left", padx=(0, 6))
            if text not in ("New", "Open…", "Save"):
                self.full_btns.append((text, cmd, b))
        self.share_menu = sm = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG,
                                       activeforeground=TEXT, relief="flat", font=self.font)
        sm.add_command(label="Share as text…", command=lambda: ShareText(self))
        sm.add_command(label="Export to spreadsheet…", command=lambda: ExportSheet(self))
        self.share_btn = self.button(bar, "Share ▾", lambda: sm.tk_popup(
            self.share_btn.winfo_rootx(), self.share_btn.winfo_rooty() + self.share_btn.winfo_height()))
        self.share_btn.pack(side="left", padx=(0, 6))
        self.undo_btn = self.button(bar, "↶ Undo", lambda: self.undo(), state="disabled", disabledforeground=DIM)
        self.undo_btn.pack(side="left", padx=(8, 6))
        self.redo_btn = self.button(bar, "↷ Redo", lambda: self.redo(), state="disabled", disabledforeground=DIM)
        self.redo_btn.pack(side="left", padx=(0, 6))
        # the rarely used ones in a menu on the right (packed before the note so a narrow window squeezes the note)
        self.more_menu = m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG,
                                     activeforeground=TEXT, relief="flat", font=self.font)
        m.add_command(label="Animal companions…", command=lambda: Companions(self))
        m.add_separator()
        m.add_command(label="Fit to screen", command=self.fit_to_screen)
        m.add_command(label="Full screen", accelerator="F11", command=self.toggle_full_screen)
        tm = tk.Menu(m, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG, activeforeground=TEXT,
                     relief="flat", font=self.font, selectcolor=TEXT)
        self.theme_var = tk.StringVar(value=ST.THEME)
        for name, t in themes.THEMES.items():
            tm.add_radiobutton(label=f"{name}: {t['about']}", value=name, variable=self.theme_var,
                               command=lambda n=name: self.set_theme(n))
        m.add_cascade(label="Theme", menu=tm)
        self.colour_var = tk.BooleanVar(value=self.settings.get("class_colours", True))
        m.add_checkbutton(label="Class colours on the Levels list", variable=self.colour_var, command=self.set_class_colours,
                          selectcolor=TEXT)
        m.add_separator()
        m.add_command(label="Make shortcut (Desktop and Start menu)", command=self.make_shortcut)
        m.add_separator()
        m.add_command(label="Report a problem, and credits…", command=lambda: About(self))
        self.more_btn = self.button(bar, "☰", lambda: m.tk_popup(self.more_btn.winfo_rootx(),
                                                                 self.more_btn.winfo_rooty() + self.more_btn.winfo_height()))
        self.more_btn.pack(side="right", padx=(6, 0))
        sw = tk.Frame(bar, bg=BG)
        sw.pack(side="right", padx=(6, 0))
        self.view_btns = {}
        for name, text in (("simple", "Simple"), ("full", "Full")):
            self.view_btns[name] = self.button(sw, text, lambda n=name: self.set_view(n))
            self.view_btns[name].pack(side="left")
        self.label(bar, "Build name", DIM).pack(side="left", padx=(14, 4))
        self.name_var = tk.StringVar(value=self.build.name)
        e = tk.Entry(bar, textvariable=self.name_var, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat",
                     width=34, font=self.font)
        e.pack(side="left", ipady=3)
        self.name_var.trace_add("write", lambda *a: self._set_name())
        note = self.label(bar, "Planning aid: the PGCC is the final word on what's legal.", DIM, self.small)
        note.pack(side="right")

        def room(e):                        # the note only when there's room for it beside the buttons
            def gaps(w):                    # the space kept beside it: padx is one number, or (left, right)
                x = w.pack_info()["padx"]
                return sum(x) if isinstance(x, tuple) else 2 * int(x)
            others = sum(w.winfo_reqwidth() + gaps(w) for w in bar.pack_slaves() if w is not note) + S(12)
            if bar.winfo_width() >= others + note.winfo_reqwidth():
                if not note.winfo_manager():
                    note.pack(side="right")
            elif note.winfo_manager():
                note.pack_forget()
        bar.bind("<Configure>", room)
        self._note_room = lambda: self.root.after_idle(room, None)

    def _set_name(self):
        if self.build.name != self.name_var.get():
            self.build.name = self.name_var.get()
            self.mark_dirty()

    # ------------------------------------------------------------ left: character
    def _character_panel(self):
        f = self.left
        pad = {"padx": 12}
        self.label(f, "Character", font=self.big).pack(anchor="w", pady=(10, 6), **pad)
        self.label(f, "Race", DIM, self.small).pack(anchor="w", **pad)
        # award subraces made from a base race (Aasimar, Tiefling, Genasi, Rakshasa...) are in the list too
        self.race_names = sorted(self.data.playable_race_names + list(self.data.templates["templates"]))
        self.race_var = tk.StringVar()
        cb = self.race_cb = ttk.Combobox(f, textvariable=self.race_var, values=self.race_names, state="readonly", height=24)
        cb.pack(fill="x", **pad)
        cb.bind("<<ComboboxSelected>>", lambda e: self.set_race())
        self.race_info = self.label(f, "", DIM, self.small, justify="left", wraplength=S(250))
        self.race_info.pack(anchor="w", pady=(2, 8), **pad)
        # a race's Bloodline choices (Ogre Pact, Firbolg Moon-Seer, Githyanki...): shown only for races that have them
        self.blood_row = tk.Frame(f, bg=PANEL)
        self.label(self.blood_row, "Bloodline", DIM, self.small).pack(side="left", padx=(0, 6))
        self.blood_var = tk.StringVar()
        self.blood_cb = ttk.Combobox(self.blood_row, textvariable=self.blood_var, state="readonly", height=8)
        self.blood_cb.pack(side="left", fill="x", expand=True)
        self.blood_cb.bind("<<ComboboxSelected>>", lambda e: self.set_bloodline())
        self.blood_pad = pad
        # an award subrace: which base race it's made from, and an Aasimar's / Tiefling's Heritage
        self.tmpl_row = tk.Frame(f, bg=PANEL)
        self.label(self.tmpl_row, "Made from", DIM, self.small).grid(row=0, column=0, sticky="w", padx=(0, 6), pady=1)
        self.base_var = tk.StringVar()
        self.base_cb = ttk.Combobox(self.tmpl_row, textvariable=self.base_var, state="readonly", height=12)
        self.base_cb.grid(row=0, column=1, sticky="ew", pady=1)
        self.base_cb.bind("<<ComboboxSelected>>", lambda e: self.set_template_base())
        self.her_lbl = self.label(self.tmpl_row, "Heritage", DIM, self.small)
        self.her_var = tk.StringVar()
        self.her_cb = ttk.Combobox(self.tmpl_row, textvariable=self.her_var, state="readonly", height=8)
        self.her_cb.bind("<<ComboboxSelected>>", lambda e: self.set_heritage())
        self.tmpl_row.columnconfigure(1, weight=1)
        self.her_shown = {}
        self.blood_shown = {}               # what the drop-down shows -> the Bloodline's name (None: no Bloodline)

        faith = tk.Frame(f, bg=PANEL)
        faith.pack(fill="x", pady=(0, 8), **pad)
        faith.columnconfigure(1, weight=1)
        faith.columnconfigure(2, weight=1)
        self.label(faith, "Alignment", DIM, self.small).grid(row=0, column=0, sticky="w", pady=1)
        self.align_var = tk.StringVar()
        al = self.align_cb = ttk.Combobox(faith, textvariable=self.align_var, state="readonly", height=10,
                          values=[""] + [R.ALIGNMENT_NAMES[a] for a in R.ALIGNMENTS])
        al.grid(row=0, column=1, columnspan=2, sticky="ew", pady=1)
        al.bind("<<ComboboxSelected>>", lambda e: self.set_alignment())
        self.label(faith, "Deity", DIM, self.small).grid(row=1, column=0, sticky="w", pady=1)
        self.deity_btn = self.button(faith, "Choose…", lambda: DeityPicker(self), anchor="w")
        self.deity_btn.grid(row=1, column=1, columnspan=2, sticky="ew", pady=1)
        dl = self.label(faith, "Domains", DIM, self.small)
        dl.grid(row=2, column=0, sticky="w", pady=1, padx=(0, 6))
        self.domain_vars, self.domain_cbs = [], []
        for i in range(2):
            v = tk.StringVar()
            d = ttk.Combobox(faith, textvariable=v, state="readonly", height=20, width=10,
                             values=[""] + sorted(self.data.domains))
            d.grid(row=2, column=1 + i, sticky="ew", pady=1, padx=(0 if i == 0 else 2, 0))
            d.bind("<<ComboboxSelected>>", lambda e: self.set_domains())
            self.domain_vars.append(v)
            self.domain_cbs.append(d)
        cl = self.label(faith, "School", DIM, self.small)
        cl.grid(row=3, column=0, sticky="w", pady=1)
        self.school_var = tk.StringVar()
        sc = self.school_cb = ttk.Combobox(faith, textvariable=self.school_var, state="readonly", values=("",) + R.WIZARD_SCHOOLS)
        sc.grid(row=3, column=1, columnspan=2, sticky="ew", pady=1)
        sc.bind("<<ComboboxSelected>>", lambda e: self.set_school())
        tl = self.label(faith, "Status", DIM, self.small)
        tl.grid(row=4, column=0, sticky="w", pady=1)
        self.status_var = tk.StringVar()
        st = self.status_cb = ttk.Combobox(faith, textvariable=self.status_var, state="readonly", values=("Free", "Slave", "Outcast"))
        st.grid(row=4, column=1, columnspan=2, sticky="ew", pady=1)
        st.bind("<<ComboboxSelected>>", lambda e: self.set_status())
        # rows Simple only shows for builds that use them
        self.faith_rows = {"domains": [dl, *self.domain_cbs], "school": [cl, sc], "status": [tl, st]}
        self.faith_info = self.label(f, "", DIM, self.small, justify="left", wraplength=S(250))
        self.faith_info.pack(anchor="w", pady=(0, 8), **pad)

        page = f
        f = self.gift_box = tk.Frame(page, bg=PANEL)
        f.pack(fill="x")
        self.label(f, "Gifts", DIM, self.small).pack(anchor="w", **pad)
        gifts = self.data.gifts.get("gifts", [])
        # the list shows what each gift gives: "Gift of Might   (+2 Str)"
        self.gift_shown = {g["name"]: f"{g['name']}   ({R.gift_short(g)})" if R.gift_short(g) else g["name"] for g in gifts}
        self.gift_from_shown = {v: k for k, v in self.gift_shown.items()}
        self.gift_vars, self.gift_cbs = [], []
        for i in range(3):
            v = tk.StringVar()
            g = ttk.Combobox(f, textvariable=v, state="readonly", height=20)
            g.pack(fill="x", pady=1, **pad)
            g.bind("<<ComboboxSelected>>", lambda e: self.set_gifts())
            self.gift_vars.append(v)
            self.gift_cbs.append(g)
        self.gift_warn = self.label(f, "", ERROR, self.small, justify="left", wraplength=S(250))
        self.gift_info = self.label(f, "", DIM, self.small, justify="left", wraplength=S(250))
        self.gift_info.pack(anchor="w", pady=(2, 8), **pad)

        f = self.ab_box = tk.Frame(page, bg=PANEL)
        f.pack(fill="x")
        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", **pad)
        self.label(top, "Abilities", DIM, self.small).pack(side="left")
        self.info(top, "Start = point buy + race + Gifts.\nLvl 30 = start + ability increases + Great / Legendary "
                       "Ability.\nThese are hard scores: gear and buffs come later, on the Numbers tab.").pack(side="left")
        self.points_lbl = self.label(top, "", font=self.bold)
        self.points_lbl.pack(side="right")
        grid = tk.Frame(f, bg=PANEL)
        grid.pack(fill="x", pady=(2, 8), **pad)
        self.ab_detail = []                     # the columns Simple leaves out
        for c, h in enumerate(("", "Buy", "Cost", "Start", "Lvl 30")):
            w = self.label(grid, h, DIM, self.small)
            w.grid(row=0, column=c, sticky="e" if c else "w", padx=3)
            if h in ("Cost", "Start"):
                self.ab_detail.append(w)
        self.ab_rows = {}
        for r, a in enumerate(SHOWN_ABILITIES, start=1):
            self.label(grid, a, font=self.bold).grid(row=r, column=0, sticky="w", padx=3)
            cell = tk.Frame(grid, bg=PANEL)
            cell.grid(row=r, column=1, padx=3)
            minus = self.button(cell, "−", lambda a=a: self.bump(a, -1), width=2)
            minus.configure(padx=0, pady=0)
            minus.pack(side="left")
            val = self.label(cell, "8", width=3)
            val.pack(side="left")
            plus = self.button(cell, "+", lambda a=a: self.bump(a, 1), width=2)
            plus.configure(padx=0, pady=0)
            plus.pack(side="left")
            cost = self.label(grid, "0", DIM)
            cost.grid(row=r, column=2, sticky="e", padx=3)
            start = self.label(grid, "8")
            start.grid(row=r, column=3, sticky="e", padx=3)
            end = self.label(grid, "8", ACCENT, self.bold)
            end.grid(row=r, column=4, sticky="e", padx=3)
            self.ab_rows[a] = (val, cost, start, end)
            self.ab_detail += [cost, start]
        f = self.notes_box = tk.Frame(page, bg=PANEL)
        f.pack(fill="both", expand=True)
        self.label(f, "Notes", DIM, self.small).pack(anchor="w", pady=(10, 0), **pad)
        self.notes = tk.Text(f, height=6, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="word",
                             font=self.small)
        self.notes.pack(fill="both", expand=True, pady=(2, 12), **pad)
        self.notes.bind("<<Modified>>", self._notes_changed)

    def _notes_changed(self, e=None):
        if self.notes.edit_modified():
            self.build.notes = self.notes.get("1.0", "end-1c")
            self.notes.edit_modified(False)
            self.mark_dirty(refresh=False)

    def set_race(self):
        name = self.race_var.get()
        ov = self.build.overrides
        if name in self.data.templates["templates"]:          # an award subrace: keep the base race if it can be one
            p = R.Planner(self.data, self.build)
            bases = p.template_bases(name)
            cur = p.race()
            if ov.get("template") != name:
                ov.pop("heritage", None)
            ov["template"] = name
            if not cur or cur["name"] not in bases:
                base = "Human" if "Human" in bases else bases[0]
                r = self.data.race_by_name.get(base)
            else:
                r = cur
        else:
            r = self.data.race_by_name.get(name)
            ov.pop("template", None)
            ov.pop("heritage", None)
        if (r["id"] if r else None) != self.build.race:      # another race: its Bloodline goes
            ov.pop("bloodline", None)
            ov.pop("bloodline_pact", None)
        self.build.race = r["id"] if r else None
        self.mark_dirty()

    def set_template_base(self):
        r = self.data.race_by_name.get(self.base_var.get())
        if r and r["id"] != self.build.race:
            self.build.overrides.pop("bloodline", None)
            self.build.race = r["id"]
            self.mark_dirty()

    def set_heritage(self):
        h = self.her_shown.get(self.her_var.get())
        if h:
            self.build.overrides["heritage"] = h
        else:
            self.build.overrides.pop("heritage", None)
        self.mark_dirty()

    def set_bloodline(self):
        name = self.blood_shown.get(self.blood_var.get())
        self.build.overrides.pop("bloodline_pact", None)
        if name:
            self.build.overrides["bloodline"] = name
        else:
            self.build.overrides.pop("bloodline", None)
        self.mark_dirty()

    def set_alignment(self):
        names = {v: k for k, v in R.ALIGNMENT_NAMES.items()}
        self.build.alignment = names.get(self.align_var.get())
        self.mark_dirty()

    def set_domains(self):
        self.build.domains = [v.get() for v in self.domain_vars if v.get()]
        self.mark_dirty()

    def set_status(self):
        self.build.status = self.status_var.get() or "Free"
        self.mark_dirty()

    def set_school(self):
        self.build.school = self.school_var.get() or None
        self.mark_dirty()

    def set_gifts(self):
        self.build.gifts = [self.gift_from_shown.get(v.get(), v.get()) for v in self.gift_vars if v.get()]
        self.mark_dirty()

    def bump(self, a, d):
        v = self.build.base[a] + d
        if 8 <= v <= 18:
            self.build.base[a] = v
            self.mark_dirty()

    # ------------------------------------------------------------ middle: levels
    def _levels_panel(self):
        f = self.mid
        head = tk.Frame(f, bg=BG)
        head.pack(fill="x")
        self.label(head, "Levels", font=self.big).pack(side="left")
        self.split_box = tk.Frame(head, bg=BG)       # the classes, each with its colour: click one to change it
        self.split_shown = None
        self.compact_var = tk.BooleanVar(value=bool(self.settings.get("compact_rows")))
        self.compact_btn = tk.Checkbutton(head, text="Compact rows", variable=self.compact_var, command=self.set_compact,
                                          bg=BG, fg=DIM, selectcolor=BG, activebackground=BG, activeforeground=TEXT,
                                          font=self.small, bd=0, highlightthickness=0)
        self.compact_btn.pack(side="right")
        self.split_box.pack(side="left", padx=12)
        self.drag_hint = self.label(head, "drag the bar under the list to resize", DIM, self.small)
        head.bind("<Configure>", lambda e: self._hint_room())
        cols = ("lvl", "class", "bab", "inc", "feats", "ok")
        # the list and the level editor share the height; the bar between them drags
        self.lv_pane = tk.PanedWindow(f, orient="vertical", bg=EDGE, sashwidth=S(6), bd=0, sashrelief="flat",
                                      sashcursor="sb_v_double_arrow")
        self.lv_pane.pack(fill="both", expand=True, pady=(4, 0))
        frame = tk.Frame(self.lv_pane, bg=BG)
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse", height=18)
        for c, h, w, anchor in (("lvl", "Lvl", 40, "center"), ("class", "Class", 150, "w"),
                                ("bab", "BAB", 44, "center"), ("inc", "+1", 44, "center"),
                                ("feats", "Feats (click one to pick or change it)", 320, "w"),
                                ("ok", "", 30, "center")):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=S(w), anchor=anchor, stretch=(c == "feats"))
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for k, c in KIND_COLOR.items():
            self.tree.tag_configure(k, foreground=c)
        self.tree.tag_configure("empty", foreground=DIM)
        self.tree.bind("<<TreeviewSelect>>", self._row_selected)
        # a feat, or an empty slot, under the mouse: a link over its words, straight to the picker
        self.lv_feats, self.link_at = {}, None
        self.tk_pad = 4                                  # the space a Treeview leaves before a cell's words
        self.feat_link = tk.Label(self.tree, cursor="hand2", bd=0, padx=0, pady=0, anchor="w", font=(*self.font, "underline"))
        self.tree.bind("<Motion>", self._feat_hover)
        self.tree.bind("<Leave>", self._feat_left)
        self.tree.bind("<Configure>", lambda e: self._feat_unlink(), add="+")
        self.feat_link.bind("<Leave>", self._feat_left)
        self.feat_link.bind("<Button-1>", self._feat_click)
        self.feat_link.bind("<MouseWheel>", lambda e: (self._feat_unlink(), self.tree.event_generate("<MouseWheel>", delta=e.delta)))
        for lv in range(1, R.MAX_LEVEL + 1):
            self.tree.insert("", "end", iid=str(lv), values=(lv, "", "", "", "", ""))

        # the editor scrolls when the bar is dragged down past its contents
        ed = tk.Frame(self.lv_pane, bg=PANEL)
        self.ed_canvas = tk.Canvas(ed, bg=PANEL, highlightthickness=0, bd=0)
        esb = ttk.Scrollbar(ed, orient="vertical", command=self.ed_canvas.yview)
        self.ed_canvas.configure(yscrollcommand=esb.set)
        self.editor = tk.Frame(self.ed_canvas, bg=PANEL)
        win = self.ed_canvas.create_window(0, 0, window=self.editor, anchor="nw")
        self.editor.bind("<Configure>", lambda e: self.ed_canvas.configure(scrollregion=self.ed_canvas.bbox("all")))
        self.ed_canvas.bind("<Configure>", lambda e: self.ed_canvas.itemconfigure(win, width=e.width))
        self.ed_canvas.pack(side="left", fill="both", expand=True)
        esb.pack(side="right", fill="y")

        def wheel(e):
            if self.editor.winfo_reqheight() > self.ed_canvas.winfo_height():
                self.ed_canvas.yview_scroll(int(-e.delta / 120), "units")
        self.ed_canvas.bind("<Enter>", lambda e: self.ed_canvas.bind_all("<MouseWheel>", wheel))
        self.ed_canvas.bind("<Leave>", lambda e: self.ed_canvas.unbind_all("<MouseWheel>"))
        self.ed_frame = ed
        self.lv_pane.add(frame, stretch="always", minsize=S(120))
        self.lv_pane.add(ed, stretch="never", minsize=S(50), height=self.settings.get("editor_height") or S(250))

    def set_class_colours(self):
        self.settings["class_colours"] = bool(self.colour_var.get())
        self.refresh()

    def _hint_room(self):
        """The hint only shows when it fits beside the classes."""
        head = self.split_box.master
        used = sum(w.winfo_reqwidth() for w in head.winfo_children() if w is not self.drag_hint) + S(24)
        if not self.simple and used + self.drag_hint.winfo_reqwidth() + S(20) <= head.winfo_width():
            self.drag_hint.pack(side="right", padx=10)
        else:
            self.drag_hint.pack_forget()

    def _draw_split(self, p):
        """The classes over the Levels list, with their colours."""
        colours = p.class_colours() if self.colour_var.get() else {}
        names = [(self.data.classes[c]["name"], n) for c, n in p.classes_up_to(R.MAX_LEVEL).items()]
        now = (ST.THEME, names, colours)
        if now == self.split_shown:
            return
        self.split_shown = now
        for w in self.split_box.winfo_children():
            w.destroy()
        for i, (name, n) in enumerate(names):
            if i:
                self.label(self.split_box, "/", DIM).pack(side="left", padx=S(4))
            parts = [self.label(self.split_box, f"{name} {n}", ACCENT, self.bold)]
            if colours:
                parts.insert(0, tk.Frame(self.split_box, bg=colours[name], width=S(12), height=S(12)))
            for w in parts:
                w.pack(side="left", padx=(0, S(5) if len(parts) > 1 and w is parts[0] else 0))
                w.configure(cursor="hand2")
                w.bind("<Button-1>", lambda e, c=name: ClassColour(self, c))
        self.root.after_idle(self._hint_room)

    FEAT_GAP = "     "

    def _feat_hover(self, e):
        """Which feat or empty slot of the Levels list the mouse is over, found by measuring the words before it."""
        t, row = self.tree, self.tree.identify_row(e.y)
        box = t.bbox(row, "feats") if row and t.column(t.identify_column(e.x), "id") == "feats" else ""
        if not box:
            return self._feat_unlink()
        f = tkfont.Font(root=self.root, font=self.font)
        x = box[0] + self.tk_pad
        for words, slot in self.lv_feats.get(int(row), ()):
            w = f.measure(words)
            if slot and x <= e.x < min(x + w, box[0] + box[2]):
                if self.link_at != (row, slot["key"]):
                    self.link_at = (row, slot["key"])
                    tag = (t.item(row, "tags") or ("",))[0]
                    back = SELECTED_BG if row in t.selection() else str(t.tag_configure(tag, "background") or BG) if tag else BG
                    self.feat_link.configure(text=words, bg=back, fg=TEXT)
                    self.feat_link.place(x=x, y=box[1], width=min(w + 2, box[0] + box[2] - x), height=box[3] - 1)
                return
            x += w
        self._feat_unlink()

    def _feat_left(self, e):
        if e.widget is self.feat_link or self.root.winfo_containing(e.x_root, e.y_root) is not self.feat_link:
            self._feat_unlink()

    def _feat_unlink(self):
        self.link_at = None
        self.feat_link.place_forget()

    def _feat_click(self, e=None):
        if not self.link_at:
            return
        lv, key = int(self.link_at[0]), self.link_at[1]
        slot = next(s for _, s in self.lv_feats[lv] if s and s["key"] == key)
        self._feat_unlink()
        self.tree.selection_set(str(lv))
        self.root.update_idletasks()
        if key == "increase":
            return self._pick_increase(lv)
        self.pick_feat(lv, key, slot["kind"], slot["cid"])

    def _row_selected(self, e=None):
        sel = self.tree.selection()
        if sel:
            self.sel_level = int(sel[0])
            self.draw_editor()
            if self.num_mode == "table":        # otherwise Numbers doesn't change (and keeps its place)
                self.draw_numbers()

    def draw_editor(self):
        for w in self.editor.winfo_children():
            w.destroy()
        lv = self.sel_level
        p = R.Planner(self.data, self.build)
        f = self.editor
        pad = {"padx": 12}
        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", pady=(8, 4), **pad)
        self.label(top, f"Level {lv}", font=self.big).pack(side="left")
        cid, n = p.class_level_at(lv)
        if cid is not None:
            self.label(top, f"{self.data.classes[cid]['name']} {n}", ACCENT, self.bold).pack(side="left", padx=10)

        row = tk.Frame(f, bg=PANEL)
        row.pack(fill="x", pady=2, **pad)
        self.label(row, "Class", DIM, width=9, anchor="w").pack(side="left")
        names = [""] + [k["name"] for k in self.data.class_list()]
        cv = tk.StringVar(value=self.data.classes[cid]["name"] if cid is not None else "")
        cb = ttk.Combobox(row, textvariable=cv, values=names, state="readonly", width=24, height=24)
        cb.pack(side="left")
        self.class_cb = cb
        self.label(row, "for", DIM).pack(side="left", padx=(10, 4))
        count = tk.Spinbox(row, from_=1, to=R.MAX_LEVEL, width=4, bg=BG, fg=TEXT, buttonbackground=HOVER_BG,
                           relief="flat", insertbackground=TEXT)
        count.delete(0, "end")
        count.insert(0, "1")
        count.pack(side="left")
        self.label(row, "level(s)", DIM).pack(side="left", padx=4)
        self.button(row, "Set", lambda: self.set_class(lv, cv.get(), count.get())).pack(side="left", padx=6)
        here, end = self.build.levels[lv - 1], self.build.last_filled()
        if (here["class"] is not None or here["feats"] or here.get("increase")) and not (self.simple and end > lv):
            self.button(row, "Clear level", lambda: self.clear_levels(lv, lv)).pack(side="left")
        if end > lv:
            self.button(row, f"Clear {lv}-{end}", lambda: self.clear_levels(lv, end)).pack(side="left", padx=6)

        if lv in R.ABILITY_INCREASE_LEVELS:
            row = tk.Frame(f, bg=PANEL)
            row.pack(fill="x", pady=2, **pad)
            self.label(row, "+1 ability", DIM, width=9, anchor="w").pack(side="left")
            iv = tk.StringVar(value=self.build.levels[lv - 1].get("increase") or "")
            ib = ttk.Combobox(row, textvariable=iv, values=("",) + SHOWN_ABILITIES, state="readonly", width=8)
            ib.pack(side="left")
            ib.bind("<<ComboboxSelected>>", lambda e: self.set_increase(lv, iv.get()))

        slots = p.slots_at(lv)
        picks = self.build.levels[lv - 1]["feats"]
        if cid is None:
            self.label(f, "Pick a class for this level first.", DIM).pack(anchor="w", pady=6, **pad)
        elif not slots:
            self.label(f, "No feat to pick at this level.", DIM).pack(anchor="w", pady=4, **pad)
        for key, kind, scid in slots if cid is not None or not self.simple else ():
            row = tk.Frame(f, bg=PANEL)
            row.pack(fill="x", pady=2, **pad)
            what = "General" if kind == "general" and not key.startswith("race") else \
                ("Race bonus" if key.startswith("race") else f"{self.data.classes[scid]['name']} bonus")
            self.label(row, what + " feat", DIM, width=16, anchor="w").pack(side="left")
            fid = picks.get(key)
            txt = self.data.feat_name(fid) if fid is not None else "Choose…"
            why = p.check_feat(fid, lv, p.owned_for_pick(lv, key)) if fid is not None else []
            ok_slot = p.slot_allows(kind, scid, fid, lv)[0] if fid is not None else True
            bad = (not ok_slot) or any(not w.startswith("~") for w in why)
            b = self.button(row, txt, lambda k=key, kd=kind, c=scid: self.pick_feat(lv, k, kd, c), anchor="w")
            b.configure(fg=ERROR if bad else (TEXT if fid is not None else DIM), width=34)
            b.pack(side="left")
            if fid is not None:
                self.button(row, "✕", lambda k=key: self.clear_feat(lv, k)).pack(side="left", padx=4)
        # picks left in a slot this level no longer has (its class changed after they were picked)
        have = {s[0] for s in slots}
        for key, fid in list(picks.items()):
            if key in have:
                continue
            row = tk.Frame(f, bg=PANEL)
            row.pack(fill="x", pady=2, **pad)
            self.label(row, "No slot here", ERROR, width=16, anchor="w").pack(side="left")
            self.label(row, self.data.feat_name(fid), ERROR).pack(side="left")
            self.button(row, "✕ Remove", lambda k=key: self.clear_feat(lv, k)).pack(side="left", padx=8)
        granted = p.granted_at(lv)
        if granted and not self.simple:
            self.label(f, "Granted: " + ", ".join(self.data.feat_name(x) for x in granted), DIM, self.small,
                       justify="left", wraplength=S(600)).pack(anchor="w", pady=(4, 0), **pad)
        also = []
        for fid in picks.values():
            for n in p.pick_grants(fid):
                if n not in also:
                    also.append(n)
        if also and not self.simple:
            self.label(f, "Your picks here also give (once the level-up is done): " + ", ".join(also), DIM,
                       self.small, justify="left", wraplength=S(600)).pack(anchor="w", **pad)
        probs = [x for x in p.problems() if x.level == lv and not (self.simple and (x.kind != "error" or x.where in R.FIX_AT))]
        for x in probs[:6]:
            self.label(f, f"{KIND_MARK[x.kind]} {x.text}", KIND_COLOR[x.kind], self.small, justify="left",
                       wraplength=S(600)).pack(anchor="w", **pad)
        tk.Frame(f, bg=PANEL, height=8).pack()

    def set_class(self, lv, name, count):
        k = self.data.class_by_name.get(name)
        try:
            n = max(1, int(count))
        except ValueError:
            n = 1
        before = [x["class"] for x in self.build.levels]
        for i in range(lv, min(R.MAX_LEVEL, lv + n - 1) + 1):
            self.build.levels[i - 1]["class"] = k["id"] if k else None
        breaks = R.Planner(self.data, self.build).run_breaks()
        if breaks:
            for i, c in enumerate(before):               # undo, and say why
                self.build.levels[i]["class"] = c
            first, cid, run = breaks[0]
            cn = self.data.classes[cid]["name"]
            messagebox.showwarning(APP_NAME, f"{cn} was first taken at level {first}, so it must be taken for "
                                             f"{R.MIN_CLASS_RUN} levels in a row.\n\nTake {R.MIN_CLASS_RUN - run} more "
                                             f"{cn} level(s) before picking another class.", parent=self.root)
            self.refresh()
            return
        self.mark_dirty()

    def clear_levels(self, first, last):
        self.build.clear_levels(first, last)
        self.mark_dirty()

    def set_increase(self, lv, a):
        self.build.levels[lv - 1]["increase"] = a or None
        self.mark_dirty()

    def clear_feat(self, lv, key):
        self.build.levels[lv - 1]["feats"].pop(key, None)
        self.mark_dirty()

    def pick_feat(self, lv, key, kind, cid):
        FeatPicker(self, lv, key, kind, cid)

    # ------------------------------------------------------------ right: problems, skills, search
    def _right_panel(self):
        nb = ttk.Notebook(self.right)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self.nb = nb
        # problems
        pf = tk.Frame(nb, bg=PANEL)
        nb.add(pf, text="Problems")
        self.prob_tree = ttk.Treeview(pf, columns=("lvl", "text"), show="headings", selectmode="browse")
        self.prob_tree.heading("lvl", text="Lvl")
        self.prob_tree.heading("text", text="What")
        self.prob_tree.column("lvl", width=S(40), anchor="center", stretch=False)
        self.prob_tree.column("text", width=S(360))
        for k, c in KIND_COLOR.items():
            self.prob_tree.tag_configure(k, foreground=c)
        self.prob_tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.prob_tree.bind("<<TreeviewSelect>>", self._problem_selected)
        foot = tk.Frame(pf, bg=PANEL)
        foot.pack(fill="x", padx=6, pady=(0, 6))
        self.fix_btn = self.button(foot, "Find me a legal fix", lambda: FixPreview(self))
        self.fix_btn.pack(side="left")
        self.info(foot, "Tries the fixes that don't change what you're building: a feat picked twice is dropped, "
                        "feats taken too early are swapped with a later pick or moved to a later free slot, and "
                        "skill ranks a feat or class needs are added. You see every change first, and Undo puts "
                        "it all back.\n\nClick a problem to jump to its level.").pack(side="left", padx=4)
        # skills
        sf = tk.Frame(nb, bg=PANEL)
        nb.add(sf, text="Skills")
        self.skill_head = self.label(sf, "", font=self.bold)
        self.skill_head.pack(anchor="w", padx=8, pady=(8, 2))
        hint = tk.Frame(sf, bg=PANEL)
        hint.pack(anchor="w", padx=8)
        self.label(hint, "Double-click a skill (or select it and type a number) to set its ranks at level 30.",
                   DIM, self.small).pack(side="left")
        self.info(hint, "A skill costs 1 point a rank if any of your classes has it as a class skill (you can save "
                        "points for a class you take later), and 2 points a rank if none do.\n\nMost ranks: 33, or "
                        "16 in a cross-class skill.").pack(side="left")
        self.skill_tree = ttk.Treeview(sf, columns=("skill", "ab", "cls", "ranks", "cost", "max", "total"),
                                       show="headings", selectmode="browse")
        for c, h, w in (("skill", "Skill", 130), ("ab", "Ab", 36), ("cls", "Class?", 50), ("ranks", "Ranks", 48),
                        ("cost", "Points", 48), ("max", "Max", 40), ("total", "Total", 48)):
            self.skill_tree.heading(c, text=h)
            self.skill_tree.column(c, width=S(w), anchor="w" if c == "skill" else "center", stretch=(c == "skill"))
        self.skill_tree.tag_configure("cross", foreground=DIM)
        self.skill_tree.tag_configure("error", foreground=ERROR)
        self.skill_tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.skill_tree.bind("<Double-1>", self._edit_skill)
        self.skill_tree.bind("<Key>", self._skill_key)
        self.skill_tree.bind("<<TreeviewSelect>>", self._skill_selected)
        self.skill_why = self.label(sf, "", DIM, self.small, justify="left", wraplength=S(420))
        self.skill_why.pack(anchor="w", padx=8, pady=(0, 8))
        # numbers (unbuffed)
        nf = tk.Frame(nb, bg=PANEL)
        nb.insert(1, nf, text="Numbers")
        # which level Numbers shows: "full" (the build's last level), "table" (the selected row) or a level number.
        # "full" / "table" are remembered; one level only lasts until another build is opened
        self.num_mode = "table" if self.settings.get("numbers_level") == "table" else "full"
        self.num_build = None
        self.num_newer = False                  # was Numbers' level picked after the Enchanter's? See craft_level()
        nr = self.num_row = tk.Frame(nf, bg=PANEL)
        nr.pack(fill="x", padx=8, pady=(8, 2))
        self.label(nr, "Show numbers for", DIM, self.small).pack(side="left")
        self.num_pick = ttk.Combobox(nr, state="readonly", width=30, height=16)
        self.num_pick.pack(side="left", padx=8)
        self.num_pick.bind("<<ComboboxSelected>>", self._num_level_picked)
        self.button(nr, "Goals\u2026", lambda: Goals(self)).pack(side="right")
        self.num_head = self.label(nf, "", font=self.bold, justify="left", wraplength=S(420))
        self.num_head.pack(anchor="w", padx=8)
        # the build at a glance: HP, attack, damage, AC, saves; click one to jump to its breakdown below
        self.num_sum = tk.Frame(nf, bg=PANEL)
        self.num_sum.pack(fill="x", padx=6, pady=(6, 0))
        self.pet_box = tk.Frame(nf, bg=PANEL)              # the animal companion's card, for builds that have one
        self.pet_box.pack(fill="x", padx=6)
        self.num_text = tk.Text(nf, bg=BG, fg=TEXT, relief="flat", wrap="word", font=self.small, padx=8, pady=6)
        self.num_text.pack(fill="both", expand=True, padx=6, pady=6)
        ST.links_dont_select(self.num_text)
        self.num_text.tag_configure("big", font=self.bold, foreground=ACCENT)
        self.num_text.tag_configure("dim", foreground=DIM)
        self.num_text.tag_configure("bad", foreground=ERROR)
        self.num_text.tag_configure("good", foreground=OK)
        # gear
        gf = tk.Frame(nb, bg=PANEL)
        nb.insert(2, gf, text="Gear")
        self._gear_panel(gf)
        # buffs
        bf = tk.Frame(nb, bg=PANEL)
        nb.insert(3, bf, text="Buffs")
        self._buffs_panel(bf)
        # spells
        spf = tk.Frame(nb, bg=PANEL)
        nb.insert(4, spf, text="Spells")
        self._spells_panel(spf)
        # feat search
        ff = tk.Frame(nb, bg=PANEL)
        nb.add(ff, text="Feats")
        self.search_var = tk.StringVar()
        e = tk.Entry(ff, textvariable=self.search_var, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat",
                     font=self.font)
        e.pack(fill="x", padx=8, pady=8, ipady=3)
        self.search_var.trace_add("write", lambda *a: self.do_search())
        self.search_list = tk.Listbox(ff, bg=BG, fg=TEXT, selectbackground=SELECTED_BG, relief="flat",
                                      highlightthickness=0, font=self.font, height=10, activestyle="none")
        self.search_list.pack(fill="both", expand=True, padx=8)
        self.search_list.bind("<<ListboxSelect>>", self._search_pick)
        self.search_detail = tk.Text(ff, height=14, bg=BG, fg=TEXT, relief="flat", wrap="word", font=self.small)
        self.search_detail.pack(fill="both", expand=True, padx=8, pady=8)
        self.search_hits = []
        self.tabs = {"Problems": pf, "Numbers": nf, "Gear": gf, "Buffs": bf, "Spells": spf, "Skills": sf, "Feats": ff}
        nb.bind("<<NotebookTabChanged>>", lambda e: self.simple and self._show_tabs(R.Planner(self.data, self.build)), add="+")

    def buffs_on(self):
        return BF.any_on(self.build.buffs)

    # ------------------------------------------------------------ right: spells
    def _spells_panel(self, f):
        """What the build can cast: its classes' spells by level, with slots a day. Only a book to read: buffs are
        ticked on the Buffs tab, so one place decides the numbers (agreed with the user, 2026-12-19)."""
        self.spell_frame = f
        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", padx=8, pady=(8, 2))
        self.label(top, "Search", DIM, self.small).pack(side="left")
        self.spell_q = tk.StringVar()
        tk.Entry(top, textvariable=self.spell_q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", width=16,
                 font=self.font).pack(side="left", padx=(4, 10), ipady=2)
        self.label(top, "School", DIM, self.small).pack(side="left")
        self.spell_school = tk.StringVar(value="All")
        sc = ttk.Combobox(top, textvariable=self.spell_school, state="readonly", width=13,
                          values=["All"] + [x for x in R.WIZARD_SCHOOLS if x != "General"])
        sc.pack(side="left", padx=(4, 10))
        self.spell_can = tk.BooleanVar(value=self.settings.get("spells_can_cast", False))
        tk.Checkbutton(top, text="Can cast now", variable=self.spell_can, command=self._spells_filter, bg=PANEL, fg=TEXT,
                       selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=self.small).pack(side="left")
        self.spell_mine = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text="My picks", variable=self.spell_mine, command=self._spells_fill, bg=PANEL, fg=TEXT,
                       selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=self.small).pack(side="left")
        self.info(top, "Your classes' spells, from the game's own tables. Grey: you can't cast it yet, with the reason. "
                       "Casting a level 5 spell needs 15 in the class's casting ability.\n\n"
                       "Classes that learn a set number of spells (Sorcerer, Bard, Favored Soul...) have a tick box on "
                       "each spell. Pick the ones you'll know: they're saved with the build, and the Level-up guide lists "
                       "them in the order you picked them. Picking spells doesn't change your numbers. How many you know "
                       "is from the wiki.\n\n"
                       "Slots a day count your class levels, casting ability with gear, and bonus slots on gear. Spells and "
                       "potions that raise an ability don't add slots. Checked in the PGCC for Cleric, Wizard and Sorcerer.\n\n"
                       "Not covered: spells your path, pact or a script gives you on top, and Harper, Shadowdancer and "
                       "other class abilities that copy spells.").pack(side="left", padx=4)
        self.spell_head = self.label(f, "", DIM, self.small, anchor="w", justify="left")
        self.spell_head.pack(fill="x", padx=8, pady=(2, 0))
        self.spell_head.bind("<Configure>", lambda e: self.spell_head.configure(wraplength=max(100, e.width - 4)))
        pane = tk.PanedWindow(f, orient="vertical", bg=EDGE, sashwidth=S(6), bd=0, sashrelief="flat")
        pane.pack(fill="both", expand=True, padx=6, pady=6)
        box = tk.Frame(pane, bg=PANEL)
        self.spell_tree = ttk.Treeview(box, columns=("school", "note"), show="tree headings", selectmode="browse")
        for c, text, w, grow in (("#0", "Spell", 230, True), ("school", "School", 95, False), ("note", "", 130, True)):
            self.spell_tree.heading(c, text=text, anchor="w")
            self.spell_tree.column(c, width=S(w), minwidth=S(60), stretch=grow, anchor="w")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.spell_tree.yview)
        self.spell_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.spell_tree.pack(side="left", fill="both", expand=True)
        self.spell_tree.tag_configure("class", foreground=ACCENT, font=self.bold)
        self.spell_tree.tag_configure("level", foreground=TEXT)
        self.spell_tree.tag_configure("no", foreground=DIM)
        self.spell_tree.tag_configure("mine", foreground=OK)
        low = tk.Frame(pane, bg=PANEL)
        self.spell_bar = tk.Frame(low, bg=PANEL)
        self.spell_pick = self.button(self.spell_bar, "Learn it", self._spell_toggle)
        self.spell_sooner = self.button(self.spell_bar, "Learn it sooner", self._spell_sooner)
        self.spell_go = self.button(self.spell_bar, "Show in Buffs", self._spell_to_buffs)
        self.spell_text = tk.Text(low, height=8, bg=BG, fg=TEXT, relief="flat", wrap="word", font=self.small,
                                  state="disabled", padx=8, pady=6)
        self.spell_text.tag_configure("name", foreground=ACCENT, font=self.bold)
        self.spell_text.tag_configure("dim", foreground=DIM)
        self.spell_text.tag_configure("good", foreground=OK)
        self.spell_text.tag_configure("warn", foreground=WARN)
        self.spell_text.pack(side="bottom", fill="both", expand=True)
        pane.add(box, minsize=S(140), stretch="always")
        pane.add(low, minsize=S(120), height=S(250), stretch="never")
        self.spell_rows, self.spell_open, self.spell_stale = {}, {}, True
        self.spell_q.trace_add("write", lambda *a: self._spells_fill())
        sc.bind("<<ComboboxSelected>>", lambda e: self._spells_fill())
        self.spell_tree.bind("<<TreeviewSelect>>", self._spell_show)
        self.spell_tree.bind("<Button-1>", self._spell_box_click)
        self.spell_tree.bind("<Double-1>", lambda e: self._spell_toggle() if self.spell_tree.identify_row(e.y) in
                             self.spell_rows and not self._spell_on_box(e) else None)
        for ev, on in (("<<TreeviewOpen>>", True), ("<<TreeviewClose>>", False)):
            self.spell_tree.bind(ev, lambda e, on=on: self._spell_folded(on))
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.spell_stale and self._spells_fill(), add="+")

    def _spells_filter(self):
        self.settings["spells_can_cast"] = bool(self.spell_can.get())
        self._spells_fill()

    def _spell_folded(self, on):
        if not self._spells_narrowed():              # a search opens everything by itself: that isn't the user's choice
            self.spell_open[self.spell_tree.focus()] = on

    def _spells_narrowed(self):
        return bool(self.spell_q.get().strip() or self.spell_school.get() != "All" or self.spell_mine.get())

    def _spell_on_box(self, e):
        """Is the mouse on a spell's tick box? (The mark is the first letter of the row's text.)"""
        t = self.spell_tree
        row = t.identify_row(e.y)
        box = row and t.bbox(row, "#0")
        if not box or not t.item(row, "text")[:1] in ("\u2610", "\u2611"):
            return False
        return box[0] <= e.x <= box[0] + S(38)

    def _spell_box_click(self, e):
        if self._spell_on_box(e):
            row = self.spell_tree.identify_row(e.y)
            self.spell_tree.focus(row)
            self.spell_tree.selection_set(row)
            self._spell_toggle(row)
            return "break"

    def _spell_toggle(self, iid=None):
        """Learn or forget the chosen spell (classes that learn a set number only)."""
        row = self.spell_rows.get(iid or (self.spell_tree.selection() or ("",))[0])
        if not row or len(row) == 3 or row[0] not in self.data.spells.get("learns", []):
            return
        cls, k, s = row[:3]
        p = R.Planner(self.data, self.build)
        on = s["name"] not in p.spells_picked(cls, k)
        if not p.pick_spell(cls, k, s["name"], on):
            most = p.spells_to_know(cls, p.learning_classes().get(cls, 0)).get(k, 0)
            what = "cantrips" if k == 0 else f"level {k} spells"
            self.spell_head.configure(fg=WARN, text=f"Your {cls} knows {most} {what}, and you've picked them all. Forget "
                                      "one first." if most else f"Your {cls} doesn't learn {what} at this many levels.")
            return
        self.mark_dirty()

    def _spell_sooner(self):
        """Move a picked spell one place up in the order the class learns them."""
        row = self.spell_rows.get((self.spell_tree.selection() or ("",))[0])
        if not row or len(row) == 3:
            return
        picks = (self.build.spells_known.get(row[0]) or {}).get(str(row[1])) or []
        i = picks.index(row[2]["name"]) if row[2]["name"] in picks else 0
        if i:
            picks[i - 1], picks[i] = picks[i], picks[i - 1]
            self.mark_dirty()

    def _spells_fill(self):
        """The spell list for the build as it is. Only drawn while its tab is open."""
        if self.nb.select() != str(self.spell_frame):
            self.spell_stale = True
            return
        self.spell_stale = False
        t = self.spell_tree
        chosen, at = (t.selection() or ("",))[0], t.yview()[0]
        t.delete(*t.get_children())
        self.spell_rows = {}
        p = R.Planner(self.data, self.build)
        lv = p.last_level()
        books = SP.spellbook(self.data, N.Buffed(p, lv), N.Geared(p, lv)) if lv else []
        q, school = self.spell_q.get().strip().lower(), self.spell_school.get()
        narrowed, found = self._spells_narrowed(), 0
        for book in books:
            cls = book["class"]
            cn = p.classes_up_to(lv)[self.data.class_by_name[cls]["id"]]
            know = p.spells_to_know(cls, cn) if book["learns"] else {}
            mine = {k: p.spells_picked(cls, k) for k in book["levels"]}
            top = t.insert("", "end", iid=cls, text=f"{cls} {cn}",
                           values=("", f"{sum(map(len, mine.values()))} of {sum(know.values())} picked" if know else ""),
                           open=narrowed or self.spell_open.get(cls, True), tags=("class",))
            for k, spells in book["levels"].items():
                rows = [(s, why, dom) for s, why, dom in spells if (not q or q in s["name"].lower() or q in s["text"].lower())
                        and (school == "All" or s["school"] == school) and (not self.spell_can.get() or not why)
                        and (not self.spell_mine.get() or s["name"] in mine[k])]
                if not rows:
                    continue
                rows.sort(key=lambda x: (bool(q) and q not in x[0]["name"].lower(), x[0]["name"]))
                found += len(rows)
                n = book["slots"].get(k)
                iid = f"{cls}|{k}"
                can = any(not why for _, why, _ in spells)
                t.insert(top, "end", iid=iid, text=(f"Level {k}  ({len(rows)})" if not know.get(k) and not mine[k] else
                                                      f"Level {k}  ({len(mine[k])} of {know.get(k, 0)} picked)"), open=narrowed or self.spell_open.get(iid, False),
                         values=("", f"{n[0]} slot{'' if n[0] == 1 else 's'} a day" if n and can else
                                 next(why for _, why, _ in spells if not why.startswith("barred")).split(",")[0] if not can else ""),
                         tags=("level" if can else "no",))
                for i, (s, why, dom) in enumerate(rows):
                    has = s["name"] in mine[k]
                    mark = ("\u2611 " if has else "\u2610 ") if book["learns"] else ""
                    when = p.spell_learned_at(cls, k, s["name"]) if has else None
                    tags = ("mine",) if has and not why else ("no",) if why else ()
                    r = t.insert(iid, "end", iid=f"{iid}|{s['name']}|{dom}", text=mark + s["name"], tags=tags, values=(
                        s["school"], re.split("[:,]", why)[0] or (f"{dom} domain" if dom else "") or
                        (f"learned at {cls} {when}" if when else "one too many" if has else "") or
                        ("on the Buffs tab" if SP.buffs_for(s["name"]) else "")))
                    self.spell_rows[r] = (cls, k, s, why, dom)
                self.spell_rows[iid] = (cls, k, n)
            if not t.get_children(top):
                t.delete(top)
        if not books:
            msg = "This build has no casting class. Spells from items and friends are on the Buffs tab."
        elif not found:
            msg = "No spells picked yet." if self.spell_mine.get() and not self.spell_q.get().strip() else "No spell matches."
        elif any(b["learns"] for b in books):
            msg = "Open a level and tick the spells you'll learn. Click a spell to read it."
        else:
            msg = "Open a level to see its spells. Click a spell to read it."
        self.spell_head.configure(text=msg, fg=DIM)
        t.yview_moveto(at)
        if chosen and t.exists(chosen):
            t.selection_set(chosen)
            t.focus(chosen)
            if narrowed or t.item(t.parent(chosen), "open"):
                t.see(chosen)
        self._spell_show()

    def _spell_show(self, e=None):
        row = self.spell_rows.get((self.spell_tree.selection() or ("",))[0])
        t = self.spell_text
        t.configure(state="normal")
        t.delete("1.0", "end")
        for w in (self.spell_bar, self.spell_pick, self.spell_sooner, self.spell_go):
            w.pack_forget()
        if row and len(row) == 3:                                    # a spell level: how its slots add up
            cls, k, n = row
            t.insert("end", f"{cls}, level {k} spells\n", "name")
            if n:
                t.insert("end", f"{n[0]} a day\n" if n[0] else "")
                for why, v in n[1]:
                    t.insert("end", f"  {v:+d}  {why}\n" if v or len(n[1]) > 1 or "needs" not in why else f"  {why}\n", "dim")
        elif row:
            cls, k, s, why, dom = row
            t.insert("end", s["name"] + "\n", "name")
            if why:
                t.insert("end", f"{cls} level {k}: {why}\n", "warn")
            else:
                t.insert("end", f"Your {cls} {SP.verb(self.data, self.build, cls, s['name'])} (level {k}"
                                + (f", {dom} domain" if dom else "") + ")\n", "good")
            others = [f"{c} {v}" for c, v in s["levels"].items() if c != cls]
            if others:
                t.insert("end", "Also: " + ", ".join(others) + "\n", "dim")
            if s["self_only"]:
                t.insert("end", "You can only cast it on yourself.\n", "dim")
            does, facts = SP.text_parts(s["text"])
            t.insert("end", f"\n{does}\n")
            t.insert("end", "\n" + facts, "dim")
            learns, buff = cls in self.data.spells.get("learns", []), SP.buffs_for(s["name"])
            if learns or buff:
                self.spell_bar.pack(side="top", fill="x", pady=(4, 2))
            if learns:
                picks = (self.build.spells_known.get(cls) or {}).get(str(k)) or []
                self.spell_pick.configure(text="Forget it" if s["name"] in picks else "Learn it")
                self.spell_pick.pack(side="left")
                if s["name"] in picks[1:]:
                    self.spell_sooner.pack(side="left", padx=6)
            if buff:
                self.spell_go.pack(side="right")
        t.configure(state="disabled")

    def _spell_to_buffs(self):
        row = self.spell_rows.get((self.spell_tree.selection() or ("",))[0])
        if not row or len(row) == 3:
            return
        names = SP.buffs_for(row[2]["name"])
        self.buff_ticked_only.set(False)
        self.buff_q.set(names[0] if len(names) == 1 else row[2]["name"])
        self.nb.select(next(t for t in self.nb.tabs() if self.nb.tab(t, "text") == "Buffs"))

    # ------------------------------------------------------------ right: buffs
    def _buffs_panel(self, f):
        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", padx=8, pady=(8, 2))
        self.label(top, "Caster level", DIM).pack(side="left")
        self.buff_cl = tk.StringVar()
        e = tk.Spinbox(top, from_=1, to=40, width=4, textvariable=self.buff_cl, bg=BG, fg=TEXT, relief="flat",
                       buttonbackground=HOVER_BG, insertbackground=TEXT, command=self._buffs_changed)
        e.pack(side="left", padx=6)
        e.bind("<KeyRelease>", lambda ev: self._buffs_changed())
        self.buff_cl_hint = self.label(top, "(blank: your caster level)", DIM, self.small)
        self.buff_cl_hint.pack(side="left")
        self.button(top, "Clear all", self._buffs_clear).pack(side="right")
        pot = tk.Frame(f, bg=PANEL)
        pot.pack(fill="x", padx=8, pady=(4, 2))
        self.label(pot, "Potions etc. (soft)", DIM, self.small).pack(side="left")
        self.pot_vars = {}
        for a in SHOWN_ABILITIES:
            self.label(pot, a, DIM, self.small).pack(side="left", padx=(6, 1))
            v = tk.StringVar()
            sp = tk.Spinbox(pot, from_=0, to=12, width=3, textvariable=v, bg=BG, fg=TEXT, relief="flat",
                            buttonbackground=HOVER_BG, insertbackground=TEXT, command=self._buffs_changed)
            sp.pack(side="left")
            sp.bind("<KeyRelease>", lambda ev: self._buffs_changed())
            self.pot_vars[a] = v
        hint = tk.Frame(f, bg=PANEL)
        hint.pack(anchor="w", padx=8, pady=(4, 2))
        self.buff_hint = self.label(hint, "Tick the buffs that are on.", DIM, self.small)
        self.buff_hint.pack(side="left")
        self.info(hint, "Green: your build casts it, with the class and spell level (Cleric 3). \"item / friend\": your "
                        "build can't cast it, so it has to come from somewhere else. \"item\" alone: you can only "
                        "cast it on yourself, so a friend can't help. You can tick any of them: plenty of items cast "
                        "spells if your Use Magic Device is high enough, and Build Buddy doesn't know them all.\n"
                        "Two of a kind don't stack: War Cry and Battletide, Mage Armor and Greater Mage Armor, two "
                        "weapon enchantments. The one ticked last counts, like the last one cast.").pack(side="left")
        flt = tk.Frame(f, bg=PANEL)
        flt.pack(fill="x", padx=8, pady=(2, 2))
        self.label(flt, "Search", DIM, self.small).pack(side="left")
        self.buff_q = tk.StringVar()
        q = tk.Entry(flt, textvariable=self.buff_q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", width=18,
                     font=self.font)
        q.pack(side="left", padx=(4, 10), ipady=2)
        self.buff_q.trace_add("write", lambda *a: self._buffs_layout())
        self.buff_ticked_only = tk.BooleanVar(value=False)
        tk.Checkbutton(flt, text="Ticked only", variable=self.buff_ticked_only, command=self._buffs_layout, bg=PANEL, fg=TEXT,
                       selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=self.small).pack(side="left", padx=(0, 8))
        outer = tk.Frame(f, bg=PANEL)
        outer.pack(fill="both", expand=True, padx=6, pady=4)
        # The list is drawn on the canvas, not made of widgets: hundreds of them smeared while scrolling and lost your place at every
        # tick (the user's video, 2026-12-31)
        cv = self.buff_box = tk.Canvas(outer, bg=PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical")
        cv.configure(yscrollcommand=sb.set)
        self.buff_scroll = SmoothScroll(cv, sb)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.buff_add = tk.Frame(cv, bg=PANEL)
        self.label(self.buff_add, "Custom buffs", ACCENT, self.bold).pack(side="left")
        self.button(self.buff_add, "Add…", lambda: CustomBuff(self, None)).pack(side="left", padx=8)
        self.info(self.buff_add, "For anything not listed, or a buff whose numbers differ for you. Write its effects like item "
                                 "properties: \"+2 Attack Bonus\", \"+4 dodge AC\", \"Str +4\", "
                                 "\"Saving Throw Bonus: +2 Will\".").pack(side="left")
        self.pet_info = self.info(cv, CP.BUFF_NOTES)
        # a friend's Bard Song depends on their level
        self.song_bar = tk.Frame(cv, bg=PANEL)
        self.label(self.song_bar, "A friend's Bard Song: sung at level", DIM, self.small).pack(side="left")
        self.song_lv = tk.StringVar()
        e = tk.Spinbox(self.song_bar, from_=1, to=30, width=4, textvariable=self.song_lv, bg=BG, fg=TEXT, relief="flat",
                       buttonbackground=HOVER_BG, insertbackground=TEXT, command=self._buffs_changed)
        e.pack(side="left", padx=6)
        e.bind("<KeyRelease>", lambda ev: self._buffs_changed())
        self.foe_info = self.info(cv, "What lowers the enemy's AC makes you hit more often, and what lowers their AB makes them hit you "
                                      "less. It counts in Damage per round and How often you're hit, on the Numbers tab. Your own AC "
                                      "and AB don't change.\n\n" + DB.STACKS)
        self.buff_info, self.pet_rows, self.foe_rows, self.buff_hits, self.buff_width = {}, [], [], [], 0
        opened = self.settings.get("buff_groups_open")
        self.buff_open = set(BF.GROUPS[:-1] if opened is None else opened)      # a friend's buffs, debuffs and the rest start closed
        cv.bind("<Configure>", lambda e: e.width != self.buff_width and self._buffs_layout())
        cv.bind("<Button-1>", self._buff_click)
        cv.bind("<Double-1>", self._buff_click)            # two quick clicks: tick and untick
        cv.bind("<Motion>", lambda e: cv.configure(cursor="hand2" if self._buff_at(e) else ""))
        self._buffs_fill()

    def _buff_at(self, e):
        """What a click at this place in the buff list does, or None."""
        x, y = self.buff_box.canvasx(e.x), self.buff_box.canvasy(e.y)
        return next((cmd for x0, y0, x1, y1, cmd in self.buff_hits if x0 <= x < x1 and y0 <= y < y1), None)

    def _buff_click(self, e):
        cmd = self._buff_at(e)
        if cmd:
            cmd()

    def _buff_group_toggle(self, grp):
        if grp in self.buff_open:
            self.buff_open.discard(grp)
        else:
            self.buff_open.add(grp)
        self.settings["buff_groups_open"] = sorted(self.buff_open)
        self._buffs_layout()

    def _buffs_layout(self):
        """Draw the groups and rows the search and filters leave, with each group's ticked buffs in its header, and stay where
        the list was scrolled to. A search or 'Ticked only' opens every group that has a match."""
        cv, q = self.buff_box, self.buff_q.get().strip().lower()
        only_ticked = self.buff_ticked_only.get()
        width = self.buff_width = max(cv.winfo_width(), S(300))
        cv.delete("all")
        self.buff_hits, y = [], S(6)
        src_x, text_x = S(208), S(318)

        def text(x, y, words, colour, font, room):
            i = cv.create_text(x, y, text=words, fill=colour, font=font, anchor="nw", width=max(S(60), room))
            box = cv.bbox(i)
            return i, box[3] - box[1]

        def head(y, words, cmd):
            _, h = text(S(4), y + S(6), words, ACCENT, self.bold, width - S(8))
            self.buff_hits.append((0, y + S(4), width, y + S(6) + h, cmd))
            return y + S(8) + h

        def row(y, name, on, ok, cmd, src="", own=False, words="", warn=False, x=text_x, edit=None):
            """One buff: its box, name, where it's from and what it gives, in the middle of the row's height."""
            parts = [text(S(28), 0, name, TEXT if ok else DIM, self.font, src_x - S(34)),
                     text(x, 0, words, WARN if warn else DIM, self.small, width - x - S(44 if edit else 6))]
            if src:
                parts.append(text(src_x, 0, src, OK if own else DIM, self.small, text_x - src_x - S(4)))
            if edit:
                i, h = text(width - S(38), 0, "Edit", INFO, self.small, S(40))
                parts.append((i, h))
                self.buff_hits.append((width - S(44), y, width, y + S(24), edit))
            high = max(S(24), *(h + S(4) for _, h in parts))
            for i, h in parts:
                cv.move(i, 0, y + (high - h) / 2)
            a, b, size = S(7), y + (high - S(14)) / 2, S(14)
            cv.create_rectangle(a, b, a + size, b + size, fill=BG, outline=DIM)
            if on:
                cv.create_line(a + size * .22, b + size * .52, a + size * .43, b + size * .74, a + size * .8, b + size * .26,
                               fill=TEXT, width=max(2, S(2)))
            if cmd:
                self.buff_hits.append((0, y, width, y + high, cmd))
            return y + high

        cv.create_window(S(2), y, window=self.buff_add, anchor="nw")
        y += self.buff_add.winfo_reqheight()
        for i, entry in enumerate(self.build.buffs.get("custom") or []):
            y = row(y, entry.get("name") or "Custom buff", entry.get("on", True), True, lambda i=i: self._custom_toggle(i),
                    words=self._custom_summary(BF.custom_item(entry)), x=src_x, edit=lambda i=i: CustomBuff(self, i))
        act, info = BF.active(self.build.buffs or {}), self.buff_info

        def pet_part(y):
            """The companion's buffs, for builds that have one (the user, 2026-12-31)."""
            rows = [r for r in self.pet_rows if (not only_ticked or r["on"]) and
                    (not q or any(q in x.lower() for x in (r["name"], r["text"], r["from"], "animal companion")))]
            if not rows:
                return y
            on, is_open = CP.buffs_on(self.build), bool(q or only_ticked) or not self.settings.get("companion_buffs_closed", False)
            words = ("\u25be " if is_open else "\u25b8 ") + "Animal companion" + (f"  ({len(on)} on)" if on else "")

            def fold(shut=is_open):
                self.settings["companion_buffs_closed"] = shut
                self._buffs_layout()
            y = head_info(y, words, fold, self.pet_info)
            for r in rows if is_open else ():
                y = row(y, r["name"], r["on"], True, lambda r=r: self._pet_ticked(r["name"], not r["on"]), r["from"], r["own"],
                        r["text"] + ("   (replaced by a later one)" if r["replaced"] else ""), r["replaced"])
            return y

        def head_info(y, words, cmd, button):
            """A header with an info button behind it."""
            i, h = text(S(4), y + S(6), words, ACCENT, self.bold, width - S(40))
            end = cv.bbox(i)[2] + S(4)
            cv.create_window(end, y + S(6) + h / 2, window=button, anchor="w")
            self.buff_hits.append((0, y + S(4), end, y + S(6) + h, cmd))
            return y + S(8) + h

        # without the class or feat: a friend's version is ticked under "From a friend", the rest waits at the bottom
        hidden = {n for n in BF.BUFFS if not info[n]["ok"] and not info[n]["on"]}
        for grp in BF.GROUPS:
            if grp == BF.FRIENDS:
                y = pet_part(y)
            names = [n for n, (g, _, _) in BF.BUFFS.items() if g == grp]
            on = [n for n in names if n in act]
            shown = [n for n in names if (not q or any(q in x.lower() for x in (n, info[n]["text"], info[n]["from"])))
                     and (not only_ticked or n in act) and n not in hidden]
            if not shown:
                continue
            is_open = bool(q or only_ticked) or grp in self.buff_open
            tail = f"  ({len(on)} on: {', '.join(BF.short_name(n) for n in on[:3])}{'...' if len(on) > 3 else ''})" if on else ""
            y = head(y, ("\u25be " if is_open else "\u25b8 ") + grp + tail, lambda g=grp: self._buff_group_toggle(g))
            sources = grp in ("Arcane", "Divine", "Weapon", "Abilities", "Ioun stone / Skleen")
            if is_open and any(n.startswith(BF.SONG_BY) for n in shown):
                cv.create_window(S(26), y, window=self.song_bar, anchor="nw")
                y += self.song_bar.winfo_reqheight() + S(2)
            for n in shown if is_open else ():
                r = info[n]
                y = row(y, BF.short_name(n), r["on"], r["ok"], lambda n=n: self._buff_ticked(n),
                        r["from"] if sources else "", r["own"], r["text"], r["replaced"], text_x if sources else src_x)
        # what's on the enemy: the same list as the Debuffs window (the user, 2027-01-02, looked for it here)
        rows = [r for r in self.foe_rows if (not only_ticked or r.on) and
                (not q or any(q in x.lower() for x in (r.name, r.about, FOE_BUFFS)))]
        _, ac, ab = DB.saved(self.build)
        other = (ac or ab or not only_ticked) and (not q or q in FOE_BUFFS.lower())
        if self.foe_rows and (rows or other):
            is_open = bool(q or only_ticked) or FOE_BUFFS in self.buff_open
            y = head_info(y, ("\u25be " if is_open else "\u25b8 ") + FOE_BUFFS + (f"  ({self.foe_sum})" if self.foe_sum else ""),
                          lambda: self._buff_group_toggle(FOE_BUFFS), self.foe_info)
            if self.foe_sum and is_open:
                _, h = text(S(28), y, self.foe_eff, OK, self.small, width - S(34))
                y += h + S(4)
            for r in rows if is_open else ():
                y = row(y, r.name, r.on, True, lambda r=r: self._foe_ticked(r.name), "yours" if r.who == "own" else "friend", r.who == "own",
                        f"{DB.words(r.ac, r.ab)}. {r.about[0].upper()}{r.about[1:]}")
            if is_open and other:
                y = row(y, "Anything else\u2026", bool(ac or ab), True, lambda: Debuffs(self, self.buff_nums), x=src_x,
                        words=DB.words(ac, ab) or "something that isn't listed: type in how much it takes off")
        rest = [n for n in BF.BUFFS if n in hidden and n not in BF.SHARED and not only_ticked and
                (not q or any(q in x.lower() for x in (n, info[n]["text"])))]
        if rest:
            is_open = bool(q) or OTHER_BUFFS in self.buff_open
            y = head(y, ("\u25be " if is_open else "\u25b8 ") + OTHER_BUFFS, lambda: self._buff_group_toggle(OTHER_BUFFS))
            for n in rest if is_open else ():
                y = row(y, BF.short_name(n), False, False, None, words=info[n]["text"], x=src_x)
        self.buff_scroll.sized(width, y + S(8))

    def _buffs_fill(self):
        """Show the build's buffs (after opening a build, or a change)."""
        st = self.build.buffs or {}
        self._buff_filling = True
        self.buff_cl.set(str(st.get("cl") or ""))
        for a, v in self.pot_vars.items():
            v.set(str((st.get("potions") or {}).get(a, "") or ""))
        p = R.Planner(self.data, self.build)
        feats = {self.data.feat_name(x) for x in p.owned_all()}
        classes = {self.data.classes[c]["name"] for c in p.classes_up_to(R.MAX_LEVEL)}
        lv = p.last_level() or 1
        auto_cl = BF.best_caster_level(N.Numbers(p, lv)) if p.last_level() else lv
        cl = st.get("cl") or auto_cl
        self.buff_cl_hint.configure(text=f"(blank: your caster level, {auto_cl})")
        act = BF.active(st)
        ticked = [BF.RENAMED.get(x, x) for x in (st.get("active") or [])]
        nums = N.Buffed(p, lv) if p.last_level() else None
        self.buff_hint.configure(text="Tick the buffs that are on." +
                                 (f" Your Use Magic Device: {SP.umd(nums)}" if nums else ""))
        self.pet_rows = CP.buff_rows(self.data, self.build, nums)
        self.buff_nums = nums
        self.foe_rows = DB.listing(self.build, nums) if nums else []
        self.foe_sum = DB.words(*DB.totals(self.build, nums)) if nums else ""
        if self.foe_sum:
            (_, hit, _), (_, guard, _) = DB.effective(self.build, nums)[0]
            self.foe_eff = f"Effective AB {hit.split('/')[0]}, effective AC {guard}"
        song = BF.friend_song(st)
        if self.song_lv.get() != str(song):
            self.song_lv.set(str(song))
        self.buff_info = {}
        for name, (_, _, needs) in BF.BUFFS.items():
            ok = not needs or needs in feats
            txt, replaced = BF.describe(name, cl, lv, feats | classes, song), name in ticked and name not in act
            if replaced:
                txt += "   (replaced by a later one)"
            elif not ok:
                txt = f"needs {needs}"
            kind, short, _ = SP.source(self.data, nums, name, needs) if nums else ("", "", "")
            self.buff_info[name] = {"on": name in ticked, "ok": ok, "text": txt, "replaced": replaced, "from": short, "own": kind == "own"}
        self._buff_filling = False
        self._buffs_layout()

    def _buff_ticked(self, name):
        st = self.build.buffs
        was = [BF.RENAMED.get(x, x) for x in st.get("active", [])]
        act = [x for x in was if x != name]
        if name not in was:
            act.append(name)                  # ticked last = cast last
        st["active"] = act
        self.mark_dirty()

    def _foe_ticked(self, name):
        DB.toggle(self.build, self.buff_nums, name)
        self.mark_dirty()

    def _pet_ticked(self, name, on):
        CP.tick(self.build, name, on)
        self.mark_dirty()

    def _custom_toggle(self, i):
        entry = self.build.buffs["custom"][i]
        entry["on"] = not entry.get("on", True)
        self.mark_dirty()

    @staticmethod
    def _custom_summary(it):
        return BF.custom_summary(it)

    def _buffs_changed(self):
        if getattr(self, "_buff_filling", False):
            return
        st = self.build.buffs
        try:
            st["cl"] = int(self.buff_cl.get()) if self.buff_cl.get().strip() else None
        except ValueError:
            return
        song = self.song_lv.get().strip()
        if song.isdigit() and 1 <= int(song) <= 30:
            if int(song) != BF.friend_song(st):
                st["song_level"] = int(song)
        else:                       # blank or not a level yet: wait for the rest of it
            return
        pots = {}
        for a, v in self.pot_vars.items():
            try:
                n = int(v.get() or 0)
            except ValueError:
                n = 0
            if n:
                pots[a] = n
        st["potions"] = pots
        self.mark_dirty()

    def _buffs_clear(self):
        self.build.buffs = {}
        DB.save(self.build, {})
        self.mark_dirty()

    def _gear_panel(self, f):
        hint = tk.Frame(f, bg=PANEL)
        hint.pack(anchor="w", padx=8, pady=(8, 4))
        self.label(hint, "Paste each item's properties from its item window.", DIM, self.small).pack(side="left")
        self.info(hint, "Copy the properties text from the item's window in game and paste it in. Shorthand works "
                        "too: \"+1 Str, Con, Wis\" or \"+1 AC\".\n\nGear is planned for level 30.").pack(side="left")
        foot = tk.Frame(f, bg=PANEL)
        foot.pack(side="bottom", fill="x", padx=6, pady=(4, 6))
        self.button(foot, "Shopping list…", lambda: ShoppingList(self)).pack(side="left")
        self.label(foot, "what to craft and enchant, to copy or save", DIM, self.small).pack(side="left", padx=8)
        self.sets_menu = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG, activeforeground=TEXT,
                                 relief="flat", font=self.font, postcommand=self._gear_sets_menu)
        self.sets_btn = self.button(foot, "Gear sets ▾", lambda: self.sets_menu.tk_popup(
            self.sets_btn.winfo_rootx(), self.sets_btn.winfo_rooty() - S(10)))
        self.info(foot, "Keep what you're wearing as a set, to swap between sets or to compare them: one for PvE and one for "
                        "PvP, say, or your gear now and the gear you want. Sets are saved with the build.")\
            .pack(side="right")
        self.sets_btn.pack(side="right", padx=(0, 2))
        body = tk.Frame(f, bg=PANEL)
        body.pack(fill="both", expand=True, padx=6)
        self.gear_list = tk.Listbox(body, bg=BG, fg=TEXT, selectbackground=SELECTED_BG, relief="flat", width=14,
                                    highlightthickness=0, font=self.font, activestyle="none", exportselection=False)
        self.gear_list.pack(side="left", fill="y")
        self.gear_list.insert("end", "Overview")       # every item and the totals (user, 2026-11-28)
        for sl in G.SLOTS:
            self.gear_list.insert("end", sl)
        self.gear_list.bind("<<ListboxSelect>>", lambda e: self._gear_show())
        ed = tk.Frame(body, bg=PANEL)
        ed.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.gear_editor = ed
        self.gear_overview = tk.Text(body, bg=BG, fg=TEXT, relief="flat", wrap="word", font=self.small, padx=8, pady=6,
                                     cursor="arrow")
        ST.links_dont_select(self.gear_overview)
        for tag, kw in (("h", dict(font=self.bold, foreground=ACCENT)), ("slot", dict(foreground=ACCENT)),
                        ("dim", dict(foreground=DIM)), ("big", dict(font=self.bold))):
            self.gear_overview.tag_configure(tag, **kw)
        row = tk.Frame(ed, bg=PANEL)
        row.pack(fill="x")
        self.label(row, "Name", DIM, self.small, width=6, anchor="w").pack(side="left")
        self.gear_name = tk.StringVar()
        tk.Entry(row, textvariable=self.gear_name, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat",
                 font=self.font).pack(side="left", fill="x", expand=True, ipady=2)
        row = tk.Frame(ed, bg=PANEL)
        row.pack(fill="x", pady=4)
        self.gear_base_row = row
        self.gear_name_row = ed.winfo_children()[0]
        self.gear_base_lbl = self.label(row, "Type", DIM, self.small, width=6, anchor="w")
        self.gear_base_lbl.pack(side="left")
        self.gear_base = tk.StringVar()
        self.gear_base_cb = ttk.Combobox(row, textvariable=self.gear_base, state="readonly", height=24)
        self.gear_base_cb.pack(side="left", fill="x", expand=True)
        # weapon essences (essences.py): melee weapons in a hand only; they use no motes
        import essences as ES
        self.ess_row = tk.Frame(ed, bg=PANEL)
        self.ess_vars = {}
        self.ess_lines = {}
        for kind in ES.ALL_KINDS:
            line = tk.Frame(self.ess_row, bg=PANEL)
            line.pack(fill="x", pady=(0, 2))
            self.ess_lines[kind] = line
            self.label(line, "Essence" if kind == "permanent" else "", DIM, self.small, width=6,
                       anchor="w").pack(side="left")
            self.label(line, kind.title(), DIM, self.small, width=9, anchor="w").pack(side="left")
            v = tk.StringVar()
            cb = ttk.Combobox(line, textvariable=v, state="readonly", width=16, height=24,
                              values=["(none)"] + ES.options(kind))
            cb.pack(side="left")
            cb.bind("<<ComboboxSelected>>", lambda e: self._gear_save())
            self.ess_vars[kind] = v
        self.ess_warn = self.label(ed, "", WARN, self.small, justify="left", anchor="w")
        ed.bind("<Configure>", lambda e: self.ess_warn.configure(wraplength=max(S(150), e.width - S(10))), add="+")
        self.gear_text = tk.Text(ed, height=12, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="word",
                                 font=self.small, undo=True)
        self.gear_text.pack(fill="both", expand=True)
        self.gear_text.bind("<KeyRelease>", lambda e: self._gear_live())
        self.gear_base_cb.bind("<<ComboboxSelected>>", lambda e: (self._gear_live(), self._ess_show()))
        self.gear_name_entry_bind()
        self.gear_read = self.reading_box(ed)
        top2 = tk.Frame(ed, bg=PANEL)            # two rows: the panel can be narrow
        top2.pack(fill="x", pady=(6, 0))
        bot = tk.Frame(ed, bg=PANEL)
        bot.pack(fill="x", pady=6)
        self.add_prop_btn = self.button(top2, "Add property…", lambda: AddProperty(self, self.gear_text, self._gear_live,
                                                                                 lambda: self.gear_slot or "Main hand"))
        self.add_prop_btn.pack(side="left", padx=(0, 6))
        self.button(top2, "Pick from recipes…", lambda: RecipePicker(self, self.gear_slot)).pack(side="left")
        self.button(top2, "Enchant…", self._open_enchant).pack(side="left", padx=(6, 0))
        self.ammo_btn = self.button(self.gear_base_row, "Create Ammo", self._create_ammo)
        self.button(bot, "Save item", self._gear_save).pack(side="right")
        self.button(bot, "Clear slot", self._gear_clear).pack(side="right", padx=6)
        self.gear_slot = None
        self.gear_list.selection_set(1)
        self._gear_show()

    def _gear_show(self):
        sel = self.gear_list.curselection()
        if not sel:
            return
        if self.__dict__.get("_gear_job"):
            self._gear_autosave()
        if sel[0] == 0:
            self.gear_slot = None
            self.gear_editor.pack_forget()
            self.gear_overview.pack(side="left", fill="both", expand=True, padx=(8, 0))
            self._gear_overview_draw()
            return
        self.gear_overview.pack_forget()
        self.gear_editor.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.gear_slot = G.SLOTS[sel[0] - 1]
        it = self.build.gear.get(self.gear_slot, {})
        self.gear_name.set(it.get("name", ""))
        if self.gear_slot == "Main hand":
            vals, lbl = [""] + sorted(G.weapons()), "Weapon"
        elif self.gear_slot == "Off hand":
            vals, lbl = [""] + list(G.SHIELDS) + sorted(G.weapons()) + list(G.HOLDABLES), "Item"
        elif self.gear_slot == "Armour":
            vals, lbl = [""] + [str(i) for i in range(9)], "Base AC"
        elif self.gear_slot == "Ammo":
            vals, lbl = ["", "Arrow", "Bolt", "Bullet"], "Ammo"
        else:
            vals, lbl = [""], "Type"
        self.gear_base_cb.configure(values=vals, state="readonly")
        self.gear_base_lbl.configure(text=lbl)
        # only weapons, shields and armour need a type
        if len(vals) > 1:
            self.gear_base_row.pack(fill="x", pady=4, after=self.gear_name_row)
        else:
            self.gear_base_row.pack_forget()
        self.gear_base.set(str(it.get("base") or ""))
        if self.gear_slot == "Ammo":
            self.ammo_btn.pack(side="right", padx=(6, 0))
        else:
            self.ammo_btn.pack_forget()
        for kind, v in self.ess_vars.items():
            v.set((it.get("essences") or {}).get(kind) or "(none)")
        self.gear_text.delete("1.0", "end")
        self.gear_text.insert("1.0", it.get("text", ""))
        self._ess_show()
        self._gear_preview(G.Item(self.gear_slot, it.get("text", ""), it.get("name", ""), it.get("base")))

    def _gear_overview_draw(self):
        """Every worn item in one place, and what they add up to (click a slot name to edit it)."""
        t = self.gear_overview
        t.configure(state="normal")
        t.delete("1.0", "end")
        items = []
        t.insert("end", "Your gear\n", "h")
        for i, sl in enumerate(G.SLOTS):
            d = self.build.gear.get(sl)
            tag = f"goto{i}"
            t.tag_configure(tag, underline=False)
            t.tag_bind(tag, "<Button-1>", lambda e, n=i + 1: (self.gear_list.selection_clear(0, "end"),
                                                               self.gear_list.selection_set(n), self._gear_show()))
            t.tag_bind(tag, "<Enter>", lambda e: t.configure(cursor="hand2"))
            t.tag_bind(tag, "<Leave>", lambda e: t.configure(cursor="arrow"))
            t.insert("end", f"{sl}: ", ("slot", tag))
            if not d:
                t.insert("end", "empty\n", "dim")
                continue
            it = G.Item(sl, d.get("text", ""), d.get("name", ""), d.get("base"))
            items.append(it)
            name = it.name or (str(it.base) if it.base else "")
            t.insert("end", (name + " - " if name else ""), "big")
            t.insert("end", ("; ".join(G.item_bits(it)) or "no properties") + "\n")
        groups = G.overview_totals(items)
        t.insert("end", "\nTotals\n", "h")
        if not groups:
            t.insert("end", "Nothing yet: add items in the slots on the left.\n", "dim")
        for g, rows in groups:
            t.insert("end", g + "\n", "big")
            for label, tot, parts in rows:
                t.insert("end", f"  {label} {tot:+d}" if g not in ("Damage immunity",) else f"  {label} {tot}%")
                t.insert("end", "   (" + ", ".join(f"{s} {v:+d}" for s, v in parts) + ")\n", "dim")
        t.insert("end", "\nTotals are the gear's own properties: class, feat and buff bonuses are in Numbers. "
                        "Click a slot name to edit it.", "dim")
        t.configure(state="disabled")

    def gear_name_entry_bind(self):
        for w in self.gear_name_row.winfo_children():
            if isinstance(w, tk.Entry):
                w.bind("<KeyRelease>", lambda e: self._gear_live())

    def reading_box(self, parent, height=7):
        """A read-only box listing each line and what Build Buddy reads it as."""
        t = tk.Text(parent, height=height, bg=PANEL, fg=DIM, relief="flat", wrap="word", font=self.small,
                    highlightthickness=0, bd=0, cursor="arrow")
        t.tag_configure("ok", foreground=READ_OK)
        t.tag_configure("bad", foreground=ERROR)
        t.tag_configure("warn", foreground=WARN)
        t.tag_configure("line", foreground=TEXT)
        t.pack(fill="x", pady=(4, 0))
        t.configure(state="disabled")
        return t

    @staticmethod
    def show_readings(box, rows):
        """rows: [(line, reading or None[, "text"])]. None = not understood; "text" = kept as words only."""
        box.configure(state="normal")
        box.delete("1.0", "end")
        if not rows:
            box.insert("end", "Each line you type shows here with what Build Buddy reads it as.")
        for row in rows:
            line, reading = row[0], row[1]
            if len(row) > 2 and row[2] == "text":
                box.insert("end", "? ", "warn")
                box.insert("end", line, "line")
                box.insert("end", "  →  kept as words only: adds no numbers (a typo? or Add property…)\n", "warn")
            elif reading is None:
                box.insert("end", "\u2717 ", "bad")
                box.insert("end", line, "bad")
                box.insert("end", "  \u2192  not understood (ignored)\n", "bad")
            else:
                box.insert("end", "\u2713 ", "ok")
                box.insert("end", line, "line")
                box.insert("end", f"  \u2192  {reading}\n")
        box.configure(state="disabled")

    def _gear_live(self):
        if not self.gear_slot:
            return
        self._gear_preview(G.Item(self.gear_slot, self.gear_text.get("1.0", "end-1c"), self.gear_name.get(),
                                  self.gear_base.get() or None))
        job = self.__dict__.get("_gear_job")
        if job:
            self.root.after_cancel(job)
        self._gear_job = self.root.after(700, self._gear_autosave)

    def _open_enchant(self):
        """The Enchanter, or the Assembly Template for ammunition and thrown weapons (the basin is there too)."""
        import assembly as AT
        if self.gear_slot:
            self._gear_save()
            base = self.build.gear.get(self.gear_slot, {}).get("base")
            (AssemblyTemplate if AT.applies(self.gear_slot, base) else Enchanter)(self, self.gear_slot)

    def _create_ammo(self):
        """Fill the Ammo slot with what Create Ammunition makes at the build's level, for its launcher."""
        p = R.Planner(self.data, self.build)
        main = G.Gear(self.data, self.build.gear).weapon("Main hand")
        kind = self.gear_base.get() or (G.ammo_for(main["name"]) if main else None)
        if not kind:
            messagebox.showinfo(APP_NAME, "Pick Arrow, Bolt or Bullet (or put a bow, crossbow or sling in the "
                                          "main hand) first.", parent=self.root)
            return
        name, text = G.created_ammo(kind, p.last_level() or 1)
        self.gear_base.set(kind)
        self.gear_name.set(name)
        old = self.gear_text.get("1.0", "end-1c").strip()
        self.gear_text.delete("1.0", "end")
        self.gear_text.insert("1.0", text + ("\n" + old if old and old != text else ""))
        self._gear_save()

    def _gear_fields(self):
        d = {"name": self.gear_name.get().strip(), "base": self.gear_base.get() or None,
             "text": self.gear_text.get("1.0", "end-1c").strip()}
        if self.gear_slot == "Armour" and d["base"] and str(d["base"]).isdigit():
            d["base"] = int(d["base"])
        return {k: v for k, v in d.items() if v not in (None, "")}

    def _gear_autosave(self):
        """Your edits count straight away: the item is saved when you stop typing (if it changed)."""
        self._gear_job = None
        cur = {k: v for k, v in self.build.gear.get(self.gear_slot, {}).items()
               if k not in ("added", "template")} if self.gear_slot else {}
        if self.gear_slot and self._gear_fields() != cur:
            self._gear_save()

    def _gear_preview(self, item):
        rows = []
        for line in item.text.splitlines():
            if not line.strip():
                continue
            one = G.Item(item.slot, line, item.name, item.base)
            bits = G.item_bits(one)
            words_only = bool(one.properties) and len(bits) == 1 and bits[0].startswith("Properties:")
            rows.append((line.strip(), None if one.unread else ("; ".join(bits) or "fine (nothing to add up)"),
                         "text" if words_only and not one.unread else ""))
        self.show_readings(self.gear_read, rows)

    def _gear_save(self):
        if not self.gear_slot:
            return
        job = self.__dict__.get("_gear_job")
        if job:
            self.root.after_cancel(job)
            self._gear_job = None
        d = {"name": self.gear_name.get().strip(), "base": self.gear_base.get() or None,
             "text": self.gear_text.get("1.0", "end-1c").strip()}
        if self.gear_slot == "Armour" and d["base"] and d["base"].isdigit():
            d["base"] = int(d["base"])
        if any(d.values()):
            old = self.build.gear.get(self.gear_slot, {})
            self.build.gear[self.gear_slot] = {k: v for k, v in d.items() if v not in (None, "")}
            kept = [l.strip() for l in d["text"].splitlines()]
            added = [a for a in old.get("added", []) if a.strip() in kept]      # lines you imbued (the Enchanter)
            if added:
                self.build.gear[self.gear_slot]["added"] = added
            ess = {k: v.get() for k, v in self.ess_vars.items() if v.get() and v.get() != "(none)"}
            if ess:
                self.build.gear[self.gear_slot]["essences"] = ess
            tpl = old.get("template")               # the Assembly Template: the lines of it that are still there
            if tpl:
                left = [l for l in tpl.get("lines", []) if l.strip() in kept]
                if left:
                    self.build.gear[self.gear_slot]["template"] = dict(tpl, lines=left)
        else:
            self.build.gear.pop(self.gear_slot, None)
        self._gear_preview(G.Item(self.gear_slot, d["text"], d["name"], d["base"]))
        self._ess_show()
        self.mark_dirty()

    def _ess_show(self):
        """The essence rows: damage essences for a melee weapon in a hand, a defensive one on most items."""
        import essences as ES
        base = self.gear_base.get() or None
        melee = bool(self.gear_slot) and ES.can_take(self.gear_slot, base)
        if melee or ES.can_take_defensive(self.gear_slot, base):
            for kind, line in self.ess_lines.items():
                line.pack_forget()
                if melee or kind == "defensive":
                    line.pack(fill="x", pady=(0, 2))
            # "Essence" goes on the first line shown
            self.ess_lines["defensive"].winfo_children()[0].configure(text="" if melee else "Essence")
            after = self.gear_base_row if self.gear_base_row.winfo_manager() else self.gear_name_row
            if self.ess_row.winfo_manager():
                self.ess_row.pack_forget()
            self.ess_row.pack(fill="x", pady=(0, 4), after=after)
            saved = dict(self.build.gear.get(self.gear_slot) or {}, base=base,
                         essences={k: v.get() for k, v in self.ess_vars.items()})
            item = G.Item(self.gear_slot, self.gear_text.get("1.0", "end-1c"), self.gear_name.get(), base)
            on = (self.build.buffs or {}).get("active", []) if self.buffs_on() else []
            warn = ES.lines(saved, self.gear_slot, item.damage, on)[2]
            self.ess_warn.configure(text="\n".join(warn))
            if warn and not self.ess_warn.winfo_manager():
                self.ess_warn.pack(fill="x", pady=(0, 4), after=self.ess_row)
            elif not warn and self.ess_warn.winfo_manager():
                self.ess_warn.pack_forget()
        else:
            for wdg in (self.ess_row, self.ess_warn):
                if wdg.winfo_manager():
                    wdg.pack_forget()

    # ------------------------------------------------------------ gear sets (Build.gear_sets), Compare
    def _gear_sets_menu(self):
        m, sets = self.sets_menu, self.build.gear_sets
        m.delete(0, "end")
        m.add_command(label="Keep what I'm wearing as a set…", command=self.keep_gear_set,
                      state="normal" if self.build.gear else "disabled")
        if sets:
            m.add_separator()
        for name in sets:
            sub = tk.Menu(m, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG, activeforeground=TEXT, relief="flat",
                          font=self.font)
            sub.add_command(label="Wear it", command=lambda n=name: self.wear_gear_set(n))
            sub.add_command(label="Compare with what I'm wearing", command=lambda n=name: self.compare(("set", n)))
            sub.add_command(label="Delete it", command=lambda n=name: self.delete_gear_set(n))
            m.add_cascade(label=name + ("  ✓" if sets[name] == self.build.gear else ""), menu=sub)

    def _gear_settle(self):
        """Take in a gear edit that's still waiting to be saved."""
        if self.__dict__.get("_gear_job"):
            self._gear_autosave()

    def keep_gear_set(self):
        self._gear_settle()

        def done(name):
            if name in self.build.gear_sets and not messagebox.askyesno(
                    APP_NAME, f"There's already a set called \"{name}\". Replace it?", parent=self.root):
                return
            self.build.gear_sets[name] = json.loads(json.dumps(self.build.gear))
            self.mark_dirty()
        NameBox(self, "Keep a gear set", "A name for this set, like \"PvP\" or \"Final gear\"",
                f"Set {len(self.build.gear_sets) + 1}", done)

    def wear_gear_set(self, name, parent=None):
        self._gear_settle()
        b = self.build
        if b.gear and b.gear not in b.gear_sets.values() and not messagebox.askyesno(
                APP_NAME, f"What you're wearing now isn't kept as a set.\n\nWear \"{name}\" anyway? Undo brings your gear back.",
                parent=parent or self.root):
            return False
        b.gear = json.loads(json.dumps(b.gear_sets[name]))
        self.mark_dirty()
        if self.gear_list.curselection():
            self._gear_show()
        return True

    def delete_gear_set(self, name):
        if messagebox.askyesno(APP_NAME, f"Delete the gear set \"{name}\"? What you're wearing stays.", parent=self.root):
            self.build.gear_sets.pop(name, None)
            self.mark_dirty()

    def compare(self, source=None):
        self._gear_settle()
        Compare(self, source)

    def _gear_clear(self):
        if self.gear_slot:
            self.build.gear.pop(self.gear_slot, None)
            self._gear_show()
            self.mark_dirty()

    def _skill_selected(self, e=None):
        sel = self.skill_tree.selection()
        if not sel or sel[0] not in getattr(self, "skill_totals", {}):
            self.skill_why.configure(text="")
            return
        tot, parts = self.skill_totals[sel[0]]
        use = ARELITH_SKILL_USES.get(sel[0])
        self.skill_why.configure(text=f"{sel[0]} {tot} = " + " + ".join(f"{w} {v}" for w, v in parts).replace("+ -", "- ")
                                 + (f"\nOn Arelith: {use}" if use else ""))

    def _class_link(self, what, text):
        """The clickable line under a class's numbers that opens its picker (classlines.py)."""
        import shapes
        cmd = {"totem": lambda e: ChoicePicker(self, "Totem animal", "totem", ["(none)"] + list(shapes.TOTEMS)),
               "path": lambda e: ChoicePicker(self, "Wizard / Sorcerer path (-path)", "arcane_path",
                                              ["(none)", "Shadow Mage", "Wild Mage"]),
               "blood": lambda e: BloodlinePicker(self), "steed": lambda e: SteedPicker(self)}[what]
        t, tag = self.num_text, what + "link"
        t.tag_configure(tag, foreground=ACCENT, underline=True)
        t.tag_bind(tag, "<Button-1>", cmd)
        t.tag_bind(tag, "<Enter>", lambda e: t.configure(cursor="hand2"))
        t.tag_bind(tag, "<Leave>", lambda e: t.configure(cursor=""))
        t.insert("end", f"   {text}\n\n", tag)

    def _pick_damage(self, key, name):
        """Tick / untick a damage line of a weapon (name None: untick them all). Saved with the build."""
        all_picks = dict(self.build.overrides.get("damage_picks") or {})
        old = list(all_picks.get(key) or [])
        new = [] if name is None else [x for x in old if x != name] if name in old else old + [name]
        if new:
            all_picks[key] = new
        else:
            all_picks.pop(key, None)
        if all_picks:
            self.build.overrides["damage_picks"] = all_picks
        else:
            self.build.overrides.pop("damage_picks", None)
        self.mark_dirty(refresh=False)
        y = self.num_text.yview()[0]
        self.draw_numbers()
        self.num_text.yview_moveto(y)

    def _num_level_picked(self, e=None):
        i = self.num_pick.current()
        self.num_mode = "full" if i == 0 else "table" if i == 1 else i - 1
        self.num_newer = True
        if i in (0, 1):
            self.settings["numbers_level"] = self.num_mode
        self.num_pick.selection_clear()
        self.draw_numbers()

    def _num_level(self, last):
        """The level Numbers shows (0: no classes yet); fills the level picker too."""
        if self.simple:                             # no level picker there: always the whole build
            return last
        if self.num_build is not self.build:        # another build: back to the remembered choice
            self.num_build, self.num_newer = self.build, False
            if isinstance(self.num_mode, int):
                self.num_mode = "table" if self.settings.get("numbers_level") == "table" else "full"
        if isinstance(self.num_mode, int) and self.num_mode > last:     # that level was cleared
            self.num_mode = "table" if self.settings.get("numbers_level") == "table" else "full"
        self.num_pick.configure(values=["Full build" + (f" (level {last})" if last else ""), "Level selected in the table"]
                                + [f"Level {i}" for i in range(1, last + 1)])
        self.num_pick.current({"full": 0, "table": 1}.get(self.num_mode, 1 + self.num_mode if isinstance(self.num_mode, int) else 0))
        return min({"full": last, "table": self.sel_level}.get(self.num_mode, self.num_mode), last)

    def craft_level(self):
        """The level your character enchants at (the user, 2026-12-21: the build ends at 19, the character is 17 now): what
        was picked last, in the Enchanter (saved with the build) or for Numbers."""
        last = R.Planner(self.data, self.build).last_level()
        shown, kept = self._num_level(last), self.build.overrides.get("enchant_level")
        return max(1, min(int(kept), last) if kept and not self.num_newer else shown)

    def set_craft_level(self, lv):
        self.num_newer = False
        self.build.overrides["enchant_level"] = lv
        self.mark_dirty(refresh=False)

    def _draw_pet(self, card):
        """The animal companion's card under the tiles (the user, 2026-12-31): pick yours, see its numbers, or fold it away."""
        for w in self.pet_box.winfo_children():
            w.destroy()
        if not card:
            self.pet_box.configure(height=1)
            return
        is_open = self.settings.get("companion_card", True)
        f = tk.Frame(self.pet_box, bg=BG)
        f.pack(fill="x", pady=(6, 0))
        top = tk.Frame(f, bg=BG)
        top.pack(fill="x", padx=6, pady=4)

        def fold(e=None):
            self.settings["companion_card"] = not is_open
            self._draw_pet(card)
        title = self.label(top, ("\u25be" if is_open else "\u25b8") + "  Animal companion", ACCENT, self.bold)
        title.configure(cursor="hand2")
        title.bind("<Button-1>", fold)
        title.pack(side="left")
        if not is_open:
            self.label(top, card["animal"], DIM, self.small).pack(side="left", padx=8)
            return
        self.button(top, "Compare all nine\u2026", lambda: Companions(self)).pack(side="right")
        pick = ttk.Combobox(top, values=card["animals"], state="readonly", width=12, height=9, font=self.font)
        pick.set(card["animal"] or "Pick yours")
        pick.pack(side="left", padx=8)

        def picked(e):
            CP.save(self.build, animal=pick.get())
            self.root.after_idle(self.mark_dirty)          # it draws this card again: not while the list is still closing
        pick.bind("<<ComboboxSelected>>", picked)
        if card["tiles"]:
            row = tk.Frame(f, bg=BG)
            row.pack(fill="x", padx=6)
            for i, (cap, val) in enumerate(card["tiles"]):
                row.columnconfigure(i, weight=1)
                self.label(row, val, ACCENT, self.bold).grid(row=0, column=i, sticky="w")
                self.label(row, cap, DIM, self.small).grid(row=1, column=i, sticky="w")
        if card["foes"]:
            foes = tk.Frame(f, bg=BG)
            foes.pack(fill="x", padx=6, pady=(4, 0))
            for r, (who, seq, dmg) in enumerate(card["foes"]):
                for c, (words, colour) in enumerate(((who, DIM), (seq, ACCENT), (f"{dmg} damage", ACCENT))):
                    self.label(foes, words, colour, self.small).grid(row=r, column=c, sticky="w", padx=(0, 14))
        say = f"Level {card['level']}" + (f", {card['training']}" if card["training"] else "") + "."
        self.label(f, say, DIM, self.small).pack(anchor="w", padx=6, pady=(2, 0))
        on = self.label(f, card["buffs"] + ("\n" + card["foe_note"] if card["foe_note"] else ""), DIM, self.small, anchor="w", justify="left")
        on.pack(fill="x", padx=6, pady=(0, 0 if card["warning"] else 6))
        on.bind("<Configure>", lambda e: on.configure(wraplength=max(100, e.width - 4)))
        if card["warning"]:
            self.label(f, "Bugged in the game right now: these are its real numbers.", WARN, self.small).pack(anchor="w", padx=6, pady=(0, 6))

    def _draw_summary(self, summary):
        """The tiles above Numbers. Each jumps to its breakdown."""
        t = self.num_text
        for col in range(self.num_sum.grid_size()[0]):        # columns a wider strip used before
            self.num_sum.columnconfigure(col, weight=0, uniform="", minsize=0)
        for col, (cap, val, where) in enumerate(summary):     # equal shares of the width, however narrow
            self.num_sum.columnconfigure(col, weight=1, uniform="tile")
            tile = tk.Frame(self.num_sum, bg=BG, cursor="hand2")
            tile.grid(row=0, column=col, sticky="ew", padx=(0, 4 if col < len(summary) - 1 else 0))
            v = tk.Label(tile, text=val, bg=BG, fg=ACCENT, font=self.bold, cursor="hand2", anchor="w")
            v.pack(fill="x", padx=6, pady=(4, 0))
            c = tk.Label(tile, text=cap, bg=BG, fg=DIM, font=self.small, cursor="hand2", anchor="w")
            c.pack(fill="x", padx=6, pady=(0, 4))

            def jump(e, where=where):
                t.yview(where)
            for w in (tile, v, c):
                w.bind("<Button-1>", jump)
                w.bind("<Enter>", lambda e, tile=tile, v=v, c=c: [x.configure(bg=HOVER_BG) for x in (tile, v, c)])
                w.bind("<Leave>", lambda e, tile=tile, v=v, c=c: [x.configure(bg=BG) for x in (tile, v, c)])

    def draw_numbers(self, p=None):
        p = p or R.Planner(self.data, self.build)
        t = self.num_text
        t.configure(state="normal")
        t.delete("1.0", "end")
        for w in self.num_sum.winfo_children():
            w.destroy()
        summary = []            # (caption, value, where in the text)
        last = p.last_level()
        lv = self._num_level(last)
        if not lv:
            self.num_head.configure(text="Numbers")
            self._draw_pet(None)
            t.insert("end", "Pick classes first.", "dim")
            t.configure(state="disabled")
            return
        n0 = N.Numbers(p, lv)
        buffed = self.buffs_on()
        worn = any(G.Gear(self.data, self.build.gear).worn(sl) for sl in G.SLOTS)
        geared = buffed or worn
        n = N.Buffed(p, lv) if buffed else N.Geared(p, lv) if geared else n0
        self.num_head.configure(text=f"Level {lv}" + (", with your gear and buffs" if buffed and worn else
                                                      ", with your buffs" if buffed else
                                                      ", with your gear" if geared else ", without gear or buffs") +
                                (f" (you've selected level {self.sel_level}, but the build stops at {last})"
                                 if self.num_mode == "table" and self.sel_level > last else ""))
        for name, need in getattr(n, "too_low", []):
            t.insert("end", f"Not worn yet: {name} needs level {need}.\n", "bad")
        if getattr(n, "too_low", []):
            t.insert("end", "\n")

        clicks, simple, folds = [0], self.simple, []        # folds: (line it starts on, its title), for Simple

        def begin(title):
            if simple:
                folds.append((int(t.index("end-1c").split(".")[0]), title))

        def block(title, total, parts, notes=(), raises=None):
            if simple:                                      # one line: the title and the number
                title, total = title.split("   ")[0].replace(" (naked)", ""), str(total).split("   ")[0]
            begin(title)
            t.insert("end", f"{title}\t" if simple else f"{title}  ", "big")
            t.insert("end", f"{total}", "big")
            if raises:
                t.insert("end", "\n   " if simple else "    ")
                link("What could raise this?", INFO, lambda: RaiseNumber(self, raises))
            t.insert("end", "\n")
            for w, v in parts:
                t.insert("end", f"   {v:+d}  {w}\n" if not isinstance(v, str) else f"   {w}: {v}\n")
            for x in notes:
                t.insert("end", f"   {x}\n", "dim")
            t.insert("end", "\n")
        for tag in t.tag_names():
            if tag.startswith("dmgpick"):
                t.tag_delete(tag)

        def link(text, colour, cmd, *tags):
            """Clickable text (brighter under the mouse)."""
            clicks[0] += 1
            tag = f"dmgpick{clicks[0]}"
            t.tag_configure(tag, foreground=colour)
            t.tag_bind(tag, "<Button-1>", lambda e: cmd())
            t.tag_bind(tag, "<Enter>", lambda e: (t.configure(cursor="hand2"), t.tag_configure(tag, foreground=ACCENT)))
            t.tag_bind(tag, "<Leave>", lambda e: (t.configure(cursor=""), t.tag_configure(tag, foreground=colour)))
            t.insert("end", text, (*tags, tag))

        def damage_block(key, wa, vs):
            """A weapon's damage: tick the lines that apply, and they're added to its damage."""
            rows = [("+ ", x) for x in wa["extra"]] + [("", f"Critical {wa['crit']}")] + [("Only ", x) for x in vs] + \
                [("", x) for x in wa["notes"]]
            found = N.damage_lines([x for _, x in rows])
            picked = (self.build.overrides.get("damage_picks") or {}).get(key) or []
            on = [d[0] for d in found if d and d[1] in picked]
            begin(f"Damage {key}")
            t.insert("end", f"Damage\t{wa['damage']}" if simple else f"   Damage  {wa['damage']}", "big")
            if on:
                t.insert("end", f" (+{N.damage_total(wa['damage'], on)[0]})", "big")
            t.insert("end", "\n" * simple + f"   {DM.short(DM.Weapon(n, key, wa, picked))}   ", "dim")
            if on:
                link("Clear", DIM, lambda: self._pick_damage(key, None))
            t.insert("end", "\n")
            for w, v in wa["dparts"]:
                t.insert("end", f"   {v:+d}  {w}\n")
            if not on and any(found):
                t.insert("end", "   Click the lines that apply to add them to your damage:\n", "dim")
            for (lead, x), d in zip(rows, found):
                if d:
                    mark = d[1] in picked
                    box = "\u2611" if mark else "\u2610"        # not inside the f-string: Python before 3.12 can't
                    link(f"   {box} {lead}{x}\n", TEXT if mark else DIM,
                         lambda name=d[1]: self._pick_damage(key, name))
                else:
                    t.insert("end", f"   {lead}{x}\n", "dim")
            t.insert("end", "\n")
        def round_block(n=n):
            """Hit chance and damage per round against the target AC typed in the window."""
            (ac, on), conceal, less = DM.setup(self.build), DM.target_concealment(self.build), DB.totals(self.build, n)[0]
            begin("Damage per round")
            t.insert("end", "Damage per round\t" if simple else "   Damage per round  ", "big")
            if ac:
                r = DM.per_round(self.build, n, ac - less, on, conceal=conceal)
                first = DM.percent(r.attacks[0].hits) if r.attacks else "0%"
                t.insert("end", f"about {int(r.total)}  " if r.damage_known else "", "big")
                t.insert("end", "   " + ("" if simple else "first attack ") + f"hits {first}", "dim")
            # real buttons, so they're easy to spot (the user, 2027-01-02), on a line of their own that never folds away
            t.insert("end", "\n")
            begin("")
            t.insert("end", "" if simple else "   ", "big")
            for text, at in ((f"Target's AC: {ac}" if ac else "Set AC\u2026", False),
                             (f"Concealment: {conceal}%" if ac else "Set concealment\u2026", True)):
                t.window_create("end", window=self.button(t, text, lambda at=at: DamageRound(self, n, at)), padx=3)
            if less or not simple:                         # Simple shows it once it's used: the window has it too
                t.window_create("end", window=self.button(t, f"Debuffs: -{less} AC" if less else "Debuffs\u2026", lambda: Debuffs(self, n)), padx=3)
            t.window_create("end", window=self.button(t, "Raise it\u2026", lambda: RaiseNumber(self, "DPR")), padx=3)
            t.insert("end", "\n\n")
        def hit_block(n):
            """How often an enemy hits you, at the AB typed in the window."""
            ab, less = DM.enemy_ab(self.build), DB.totals(self.build, n)[1]
            begin("How often you're hit")
            t.insert("end", "How often you're hit" + ("\t" if simple else "  "), "big")
            if ab:
                t.insert("end", DM.Taken(n, ab, less).first + "  ", "big")
                t.insert("end", "" if simple else "of first attacks  ", "dim")
            t.window_create("end", window=self.button(t, f"Enemy's AB: {ab}" if ab else "Set enemy's AB\u2026", lambda: EnemyHits(self, n)), padx=3)
            if less or not simple:
                t.window_create("end", window=self.button(t, f"Debuffs: -{less} AB" if less else "Debuffs\u2026", lambda: Debuffs(self, n)), padx=3)
            t.insert("end", "\n\n")
        def effective_block(n):
            """Your AB and AC with the debuffs on the enemy added: one line, folded away until it's clicked (the user, 2027-01-02)."""
            if simple and not any(DB.totals(self.build, n)):       # as with its Debuffs button: once it's used
                return
            title, is_open = DB.EFFECTIVE, DB.EFFECTIVE in self.num_open
            if simple:                                             # Simple folds every number the same way
                begin(title)
                t.insert("end", title + "\n", "big")
            else:
                def flip():
                    self.num_open ^= {title}
                    y = t.yview()[0]
                    self.draw_numbers()
                    t.yview_moveto(y)
                link(("\u25be  " if is_open else "\u25b8  ") + title, ACCENT, flip, "big")
                t.insert("end", "\n")
            if simple or is_open:
                rows, notes = DB.effective(self.build, n)
                for what, total, parts in rows:
                    t.insert("end", f"   {what}  {total}\n", "big")
                    for w, v in parts:
                        t.insert("end", f"   {v:+d}  {w}\n")
                for x in notes:
                    t.insert("end", f"   {x}\n", "dim")
            t.insert("end", "\n")
        goals, full12 = GO.targets(self.build)
        if goals:
            now, weapon = GO.progress_to(self.data, self.build, list(goals), full12)
            met = sum(now[k] >= g for k, g in goals.items())
            t.insert("end", f"Goals  {met} of {len(goals)} reached\n", "big")
            for k, g in goals.items():
                if now[k] >= g:
                    t.insert("end", f"   \u2713 {GO.SHORT[k]} {now[k]}  (goal {g})\n", "good")
                else:
                    t.insert("end", f"   \u2717 {GO.SHORT[k]} {now[k]}: {g - now[k]} short of {g}   ", "bad")
                    link("What could raise this?", INFO, lambda k=k: RaiseNumber(self, k))
                    t.insert("end", "\n")
            if met < len(goals) and len(goals) > 1:
                t.insert("end", "   ")
                link("Find a plan for all of them\u2026\n", INFO, lambda: ReachGoals(self))
            t.insert("end", "   Full build, with your gear and buffs" + (" and +12 to every ability" if full12 else "") +
                     (f". No weapon on the Gear tab: AB counts a plain {weapon}" if weapon else "") + ".\n\n", "dim")
        hp, hp_parts = n.hp()
        summary.append(("HP", str(hp), t.index("end-1c")))
        block("Hit points", f"{hp}" + (f"   (naked {n0.hp()[0]})" if geared else ""), hp_parts,
              (["Temporary: " + ", ".join(n.temp_hp())] if buffed and n.temp_hp() else []))
        if geared:
            calls = [("Main hand", False), ("Off hand", False)]
            mw = n.gear.weapon("Main hand")
            if mw and mw["double"]:
                calls = [("Main hand", False), ("Main hand", True)]
            for slot, dbl in calls:
                wa = n.weapon_attack(slot, double_offhand=dbl)
                if wa:
                    label = "other end" if dbl else slot.lower()
                    if not any(c.startswith("Attack") for c, _, _ in summary):
                        where = t.index("end-1c")
                        summary.append(("Attack", wa["seq"].split("/")[0], where))
                        dw = DM.Weapon(n, slot, wa, (self.build.overrides.get("damage_picks") or {}).get(slot) or [])
                        summary.append(("Hit / crit", f"{int(dw.hit)} / {int(dw.crit)}", where) if dw.lines else
                                       ("Damage", wa["damage"], where))
                    block(f"Attack: {wa['weapon']} ({label})", wa["seq"], wa["parts"],
                          raises="AB" if slot == "Main hand" and not dbl else None)
                    item = n.gear.items[slot]
                    damage_block("Other end" if dbl else slot, wa, item.vs)
            if any(c.startswith("Attack") for c, _, _ in summary):
                round_block()
        ab, ab_parts, seq = n.attack_unarmed()
        armed = any(c.startswith("Attack") for c, _, _ in summary)
        if not armed:
            summary.append(("Unarmed", seq.split("/")[0], t.index("end-1c")))
        fists = None if armed else (n if geared else N.Geared(p, lv)).unarmed_damage()
        # with the damage listed below, these three notes would say it twice
        said = [x for x in n.unarmed_notes() if not fists or not re.search(r"^(Unarmed critical|Pugilist:)|, unarmed damage: ", x)]
        block("Attack (unarmed)", seq, ab_parts, said, None if armed else "AB")
        if fists:
            dw = DM.Weapon(n, "Unarmed", fists, (self.build.overrides.get("damage_picks") or {}).get("Unarmed") or [])
            summary.append(("Hit / crit", f"{int(dw.hit)} / {int(dw.crit)}", t.index("end-1c")))
            damage_block("Unarmed", fists, [])
        if not armed:
            round_block(n if geared else N.Geared(p, lv))
        ac, ac_parts, ac_notes = n.ac()
        summary.append(("AC", str(ac), t.index("end-1c")))
        block("Armour class" + (f"   (naked {n0.ac()[0]})" if geared else " (naked)"), ac, ac_parts, ac_notes, "AC")
        hit_block(n if geared else N.Geared(p, lv))
        effective_block(n if geared else N.Geared(p, lv))
        summary.append(("Fort/Ref/Will", "/".join(str(x[1]) for x in n.saves()), t.index("end-1c")))
        for name, total, parts in n.saves():
            block(name, total, parts, raises={"F": "Fort", "R": "Ref", "W": "Will"}[name[0]])
        vs, vs_parts = n.spell_save_bonus()
        versus = " / ".join(str(x[1] + vs[k]) for x, k in zip(n.saves(), ("Fort", "Ref", "Will")))
        if vs_parts:
            summary.append(("vs spells", versus.replace(" ", ""), t.index("end-1c")))
        block("Saves vs spells", versus, vs_parts,
              [] if vs_parts else ["The same as your saves: nothing adds to them against spells. Every 5 Spellcraft gives +1."],
              "WillS")
        if not simple:
            self._draw_summary(summary)
        CLL.draw(n, block, self._class_link, companion=False)
        self._draw_pet(CP.Table(n, self.build).card())
        if True:        # "Other" shows without gear too (class / gift immunities, saves vs, DR)
            if not geared:
                n = N.Geared(p, lv)
            asf, asf_parts = n.spell_failure()
            if asf_parts:
                block("Arcane spell failure", f"{asf}%", [(w, f"{v:+d}%") for w, v in asf_parts])
            extra = n.other_lines()
            if extra:
                block("Other", "", [], extra)
        self._fold_numbers(folds)
        t.configure(state="disabled")

    def _fold_numbers(self, folds):
        """Simple: each number is one line; click it to open or fold away where it comes from."""
        t = self.num_text
        for tag in t.tag_names():
            if tag.startswith("fold"):
                t.tag_delete(tag)
        ends = [line for line, _ in folds[1:]] + [int(t.index("end-1c").split(".")[0]) + 1]
        for i, ((line, title), end) in enumerate(zip(folds, ends)):
            head, body = f"foldhead{i}", f"foldbody{i}"
            t.tag_configure(head, spacing1=S(3), spacing3=S(3))
            more = bool(t.get(f"{line + 1}.0", f"{end}.0").strip())
            t.insert(f"{line}.0", ("\u25be  " if title in self.num_open else "\u25b8  ") if more else "    ", "big")
            t.tag_add(head, f"{line}.0", f"{line + 1}.0")
            t.tag_add(body, f"{line + 1}.0", f"{end}.0")
            t.tag_configure(body, elide=not more or title not in self.num_open)
            if not more:
                continue

            def flip(e, line=line, title=title, body=body):
                if any(x.startswith("dmgpick") for x in t.tag_names(f"@{e.x},{e.y}")):      # a link on that line
                    return
                self.num_open ^= {title}
                t.configure(state="normal")
                t.delete(f"{line}.0")
                t.insert(f"{line}.0", "\u25be" if title in self.num_open else "\u25b8", t.tag_names(f"{line}.0"))
                t.configure(state="disabled")
                t.tag_configure(body, elide=title not in self.num_open)
            t.tag_bind(head, "<Button-1>", flip)
            t.tag_bind(head, "<Enter>", lambda e, h=head: (t.configure(cursor="hand2"), t.tag_configure(h, background=HOVER_BG)))
            t.tag_bind(head, "<Leave>", lambda e, h=head: (t.configure(cursor=""), t.tag_configure(h, background="")))

    def _problem_selected(self, e=None):
        sel = self.prob_tree.selection()
        if not sel:
            return
        x = self.shown_problems[int(sel[0][1:])]
        at = R.FIX_AT.get(x.where)
        if at == "character":                         # it's in the panel on the left, not on a level
            if self.build.race is None:
                self.race_cb.focus_set()
                self.race_cb.event_generate("<Down>")     # opens the list of races
        elif at:
            self.nb.select(next(t for t in self.nb.tabs() if self.nb.tab(t, "text").startswith(at.title())))
        else:
            self.tree.selection_set(str(x.level))
            self.tree.see(str(x.level))

    def _edit_skill(self, e=None, first=""):
        sel = self.skill_tree.selection()
        if not sel:
            return
        name = sel[0]
        bbox = self.skill_tree.bbox(name, "ranks")
        if not bbox:
            return
        x, y, w, h = bbox
        ent = tk.Entry(self.skill_tree, bg=SELECTED_BG, fg=TEXT, insertbackground=TEXT, relief="flat",
                       justify="center", font=self.font)
        ent.place(x=x, y=y, width=w, height=h)
        ent.insert(0, first or str(self.build.skills.get(name, 0)))
        ent.select_range(0, "end") if not first else ent.icursor("end")
        ent.focus_set()

        def done(e=None, keep=True):
            if keep:
                try:
                    v = max(0, min(99, int(ent.get() or 0)))
                except ValueError:
                    v = self.build.skills.get(name, 0)
                if v:
                    self.build.skills[name] = v
                else:
                    self.build.skills.pop(name, None)
                self.mark_dirty()
            ent.destroy()
        ent.bind("<Return>", done)
        ent.bind("<FocusOut>", done)
        ent.bind("<Escape>", lambda e: done(keep=False))

    def _skill_key(self, e):
        if e.char.isdigit():
            self._edit_skill(first=e.char)

    def do_search(self):
        p = R.Planner(self.data, self.build)
        self.search_hits = p.search_feats(self.search_var.get())[:300]
        self.search_list.delete(0, "end")
        for f, where in self.search_hits:
            self.search_list.insert("end", f["name"])
        self.search_detail.delete("1.0", "end")
        if self.search_var.get().strip() and not self.search_hits:
            self.search_detail.insert("end", "No feat by that name.")

    def _search_pick(self, e=None):
        sel = self.search_list.curselection()
        if not sel:
            return
        f, where = self.search_hits[sel[0]]
        p = R.Planner(self.data, self.build)
        t = self.search_detail
        t.delete("1.0", "end")
        t.insert("end", f["name"] + "\n\n")
        t.insert("end", "Where from:\n" + ("\n".join("  " + w for w in where) if where else "  no class lists it") + "\n\n")
        req = p.describe_requirements(f["id"])
        t.insert("end", "Requires:\n" + ("\n".join("  " + r for r in req) if req else "  nothing") + "\n\n")
        t.insert("end", f["description"])

    # ------------------------------------------------------------ refresh
    def _track(self):
        """Undo: remember the build as it was before each change. Called on every change and refresh; a build that
        was opened, imported or started new starts a fresh history."""
        cur = json.dumps(self.build.to_json(), sort_keys=True)
        if self._undo_build is not self.build:
            self._undo, self._redo, self._undo_build = [], [], self.build
        elif cur != self._last:
            self._undo.append(self._last)
            del self._undo[:-100]               # the last 100 changes
            self._redo.clear()
        self._last = cur
        if hasattr(self, "undo_btn"):
            self.undo_btn.configure(state="normal" if self._undo else "disabled")
            self.redo_btn.configure(state="normal" if self._redo else "disabled")

    def _restore(self, state):
        job = getattr(self, "_gear_job", None)        # a gear edit waiting to be saved would undo the undo
        if job:
            self.root.after_cancel(job)
            self._gear_job = None
        self.build = R.Build.from_json(json.loads(state))
        self.num_build = self.build                             # Numbers stays at its level
        self._undo_build, self._last = self.build, json.dumps(self.build.to_json(), sort_keys=True)
        self.dirty = True
        self._title()
        self.refresh()
        if getattr(self, "gear_list", None) is not None and self.gear_list.curselection():
            self._gear_show()                         # the gear editor shows the item as it is now

    def undo(self):
        self._track()                                 # a change not yet seen
        if self._undo:
            self._redo.append(self._last)
            self._restore(self._undo.pop())

    def redo(self):
        if self._redo:
            self._undo.append(self._last)
            self._restore(self._redo.pop())

    def mark_dirty(self, refresh=True):
        self.dirty = True
        self._track()
        self._title()
        if refresh:
            self.refresh()

    def _title(self):
        name = os.path.basename(self.path) if self.path else "unsaved"
        self.root.title(f"{APP_NAME} {VERSION} — {self.build.name} ({name}){' *' if self.dirty else ''}")

    def refresh(self):
        self._track()
        p = R.Planner(self.data, self.build)
        b = self.build
        # character
        r = p.race()
        tmpl = p.template()
        self.race_var.set(tmpl[0] if tmpl else r["name"] if r else "")
        if tmpl:
            bases = p.template_bases(tmpl[0])
            self.base_cb.configure(values=bases, state="readonly" if len(bases) > 1 else "disabled")
            self.base_var.set(r["name"] if r else "")
            hers = tmpl[1].get("heritages") or {}
            if hers:
                self.her_shown = {}
                for hn, hd in hers.items():
                    self.her_shown[f"{hn}" + (f"  (not {hd['not']})" if hd.get("not") else "")] = hn
                self.her_cb.configure(values=list(self.her_shown))
                cur = (p.heritage() or (None,))[0]
                self.her_var.set(next((k for k, v in self.her_shown.items() if v == cur), ""))
                self.her_lbl.grid(row=1, column=0, sticky="w", padx=(0, 6), pady=1)
                self.her_cb.grid(row=1, column=1, sticky="ew", pady=1)
            else:
                self.her_lbl.grid_forget()
                self.her_cb.grid_forget()
            if not self.tmpl_row.winfo_manager():
                self.tmpl_row.pack(fill="x", after=self.race_info, pady=(0, 8), **self.blood_pad)
        elif self.tmpl_row.winfo_manager():
            self.tmpl_row.pack_forget()
        if r:
            adj = ", ".join(f"{a} {v:+d}" for a, v in p.race_abilities().items() if v)
            allow = p.gift_allowance()
            ecl = (r.get("ecl") or 0) + (p.bloodline() or {}).get("ecl", 0) + (tmpl[1].get("ecl", 0) if tmpl else 0)
            self.race_info.configure(text=(adj or "No ability changes") + (f"   ECL {ecl}" if ecl else "")
                                     + (f" ({p.bloodline_name()})" if p.bloodline() else "")
                                     + (f"\nGifts: {allow[0]} Major + {allow[1]} Minor" if allow else "")
                                     + (f"\nNeeds a {p.race_award()}" if p.race_award() else ""))
        else:
            self.race_info.configure(text="")
        lines = R.RACE_BLOODLINES.get(r["name"]) if r else None
        if lines:
            self.blood_shown = {} if r["name"] in R.RACE_MUST_CHOOSE else {"None": None}
            for name, bl in lines.items():
                bits = [f"{a} {v:+d}" for a, v in bl["abilities"].items()] + ([f"ECL +{bl['ecl']}"] if bl["ecl"] else [])
                self.blood_shown[f"{name} ({', '.join(bits)})"] = name
            self.blood_cb.configure(values=list(self.blood_shown))
            cur = p.bloodline_name()
            self.blood_var.set(next((k for k, v in self.blood_shown.items() if v == cur), ""))
            if not self.blood_row.winfo_manager():
                self.blood_row.pack(fill="x", after=self.race_info, pady=(0, 8), **self.blood_pad)
        elif self.blood_row.winfo_manager():
            self.blood_row.pack_forget()
        self.align_var.set(R.ALIGNMENT_NAMES.get(b.alignment, ""))
        dei = self.data.deities.get(b.deity) if b.deity else None
        self.deity_btn.configure(text=b.deity or "Choose…", fg=TEXT if b.deity else DIM)
        for i, v in enumerate(self.domain_vars):
            v.set(b.domains[i] if i < len(b.domains) else "")
        self.school_var.set(b.school or "")
        self.status_var.set(b.status or "Free")
        lines = []
        if dei:
            lines.append(f"{dei.get('Alignment', '?')} · {dei.get('Aspect1', '')} / {dei.get('Aspect2', '')}"
                         f" · {dei.get('Race', '')}")
            if dei.get("BannedDomains"):
                lines.append("Bans: " + ", ".join(dei["BannedDomains"]))
        for dn in b.domains:
            dd = self.data.domains.get(dn)
            if dd:
                bits = R.domain_short(dd)
                bits = [b if len(b) <= 60 else b[:57].rstrip() + "…" for b in bits]
                if bits:
                    lines.append(f"{dn}: " + "; ".join(bits))
        self.faith_info.configure(text="\n".join(lines))
        mine = p.build_class_names()
        for name, on in (("domains", "Cleric" in mine or any(b.domains)), ("school", "Wizard" in mine or b.school),
                         ("status", (b.status or "Free") != "Free")):
            for w in self.faith_rows[name]:
                w.grid() if on or not self.simple else w.grid_remove()
        if self.simple and not b.notes:
            self.notes_box.pack_forget()
        else:
            self.notes_box.pack(fill="both", expand=True)
        for i, v in enumerate(self.gift_vars):
            v.set(self.gift_shown.get(b.gifts[i], b.gifts[i]) if i < len(b.gifts) else "")
            # only the Gifts the race still has room for (user, PGCC 2026-12-24: an Orog could pick 2 Major here)
            self.gift_cbs[i].configure(values=[""] + [self.gift_shown[g] for g in p.gifts_open(i)])
        warn = p.gift_warning()
        self.gift_warn.configure(text=warn)
        if warn:
            self.gift_warn.pack(anchor="w", before=self.gift_info, **self.blood_pad)
        else:
            self.gift_warn.pack_forget()
        info = {g["name"]: g for g in self.data.gifts.get("gifts", [])}
        self.gift_info.configure(text="\n".join(f"{g}: {info[g]['effect']}" for g in b.gifts if g in info))
        used = p.point_buy_used()
        self.points_lbl.configure(text=f"{used} / {R.POINT_BUY}",
                                  fg=OK if used == R.POINT_BUY else (ERROR if used > R.POINT_BUY else WARN))
        start, end = p.start_abilities(), p.abilities(R.MAX_LEVEL)
        for a, (val, cost, st, en) in self.ab_rows.items():
            val.configure(text=str(b.base[a]))
            cost.configure(text=str(R.POINT_COST.get(b.base[a], "?")))
            st.configure(text=str(start[a]))
            en.configure(text=f"{end[a]} ({R.mod(end[a]):+d})")
        if self.notes.get("1.0", "end-1c") != b.notes:
            self.notes.delete("1.0", "end")
            self.notes.insert("1.0", b.notes)
            self.notes.edit_modified(False)
        if self.name_var.get() != b.name:
            self.name_var.set(b.name)
        # levels
        self._feat_unlink()
        probs = p.problems()
        worst = {}
        rank = {"error": 3, "warning": 2, "info": 1}
        for x in probs:
            if self.simple and x.where in R.FIX_AT:         # the Next line has it: it isn't about this level
                continue
            if rank[x.kind] > rank.get(worst.get(x.level), 0):
                worst[x.level] = x.kind
        colours, simple, end = p.class_colours() if self.colour_var.get() else {}, self.simple, p.last_level()
        self.tree.tag_configure("add", foreground=ACCENT)
        for lv in range(1, R.MAX_LEVEL + 1):
            cid, n = p.class_level_at(lv)
            lvd = b.levels[lv - 1]
            parts, slots = [], FH.level_slots(p, lv)          # [(words, their slot, or None between them)]
            for i, s in enumerate(slots):
                if i:
                    parts.append((", " if s["feat"] else self.FEAT_GAP, None))
                parts.append((s["feat"] or s["ask"], s if s["kind"] else None))
            up = lvd.get("increase")
            if simple and lv in R.ABILITY_INCREASE_LEVELS and cid is not None:      # no column of its own there
                if parts:
                    parts.append((", " if up and slots[-1]["feat"] else self.FEAT_GAP, None))
                parts.append((f"+1 {up}" if up else "+ Raise an ability", {"key": "increase", "kind": "increase", "cid": None}))
            self.lv_feats[lv] = parts
            feats = "".join(w for w, _ in parts)
            mark = KIND_MARK.get(worst.get(lv), "✓" if cid is not None else "")
            tag = worst.get(lv, "empty" if cid is None else "")
            if simple:
                mark = mark if worst.get(lv) == "error" else ""
                if cid is None and tag != "error":
                    tag = "add" if lv == end + 1 else "empty"
            if colours and cid is not None:
                row = CC.row_tint(colours[self.data.classes[cid]["name"]], ST.THEME)
                self.tree.tag_configure(f"row{lv}", background=row,
                                        foreground=CC.readable(KIND_COLOR[tag], row, TEXT) if tag else TEXT)
                tag = f"row{lv}"
            self.tree.item(str(lv), values=(lv, f"{self.data.classes[cid]['name']} {n}" if cid is not None else
                                            "—" if not simple else "+ Add levels" if lv == end + 1 else "",
                                            p.bab(lv) if cid is not None else "",
                                            lvd.get("increase") or ("?" if lv in R.ABILITY_INCREASE_LEVELS and cid is not None else ""),
                                            feats, mark), tags=(tag,) if tag else ())
        self._draw_split(p)
        # problems
        self.prob_tree.delete(*self.prob_tree.get_children())
        self.shown_problems = shown = R.problem_list(probs)
        for i, x in enumerate(shown):
            self.prob_tree.insert("", "end", iid=f"p{i}", values=("" if x.where in R.FIX_AT else x.level, f"{KIND_MARK[x.kind]} {x.text}"), tags=(x.kind,))
        ne = sum(1 for x in shown if x.kind == "error")
        nw = sum(1 for x in shown if x.kind == "warning")
        self.nb.tab(0, text=f"Problems ({ne} ✗, {nw} !)" if probs else "Problems ✓")
        self.fix_btn.configure(state="normal" if R.fix_may_help(probs) else "disabled")
        self._draw_next(p, probs)
        self._show_tabs(p)
        # skills
        total, spent = p.skill_points_total(), p.skill_cost()
        self.skill_head.configure(text=f"Skill points: {spent} spent of {total}  ({total - spent} left)",
                                  fg=ERROR if spent > total else TEXT)
        sel = self.skill_tree.selection()
        self.skill_tree.delete(*self.skill_tree.get_children())
        last = p.last_level()
        self.skill_totals = (N.Buffed(p, R.MAX_LEVEL) if self.buffs_on() else N.Geared(p, R.MAX_LEVEL)).all_skills() \
            if last else {}
        for s in sorted(self.data.skills.values(), key=lambda s: s["name"]):
            cls = p.is_class_skill(s["id"])
            ranks = b.skills.get(s["name"], 0)
            cap = R.SKILL_CAP_CLASS if cls else R.SKILL_CAP_CROSS
            reach = p.reachable_ranks(s["id"], last) if last else 0
            tag = "error" if ranks > min(cap, reach) else ("" if cls else "cross")
            self.skill_tree.insert("", "end", iid=s["name"], values=(
                s["name"], s["ability"] or "", "yes" if cls else "cross", ranks or "",
                ranks * (1 if cls else 2) or "", min(cap, reach) if last else cap,
                self.skill_totals[s["name"]][0] if last else ""), tags=(tag,) if tag else ())
        if sel and self.skill_tree.exists(sel[0]):
            self.skill_tree.selection_set(sel[0])
        self.draw_numbers(p)
        if hasattr(self, "buff_info"):
            self._buffs_fill()
        if hasattr(self, "spell_tree"):
            self._spells_fill()
        if not self.tree.selection():
            self.tree.selection_set(str(self.sel_level))
        else:
            self.draw_editor()
        self._title()

    # ------------------------------------------------------------ files
    def confirm_discard(self):
        if not self.dirty:
            return True
        r = messagebox.askyesnocancel(APP_NAME, "Save the changes to this build first?")
        if r is None:
            return False
        if r:
            return self.save()
        return True

    def new(self):
        if self.confirm_discard():
            self.build, self.path, self.dirty = R.Build(), None, False
            self.sel_level = 1
            self.refresh()

    def builds_dir(self):
        d = self.settings.get("builds_dir") or os.path.join(HERE, "Builds")
        os.makedirs(d, exist_ok=True)
        return d

    def open(self):
        if not self.confirm_discard():
            return
        path = filedialog.askopenfilename(parent=self.root, initialdir=self.builds_dir(), title="Open a build",
                                          filetypes=[("Build Buddy builds", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                self.build = R.Build.from_json(json.load(f))
        except (OSError, ValueError, KeyError) as e:
            messagebox.showerror(APP_NAME, f"Couldn't open that build:\n{e}")
            return
        self.path, self.dirty = path, False
        self.settings["builds_dir"] = os.path.dirname(path)
        self.refresh()

    def save(self):
        if not self.path:
            return self.save_as()
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.build.to_json(), f, ensure_ascii=False, indent=1)
        except OSError as e:
            messagebox.showerror(APP_NAME, f"Couldn't save:\n{e}")
            return False
        self.dirty = False
        self._title()
        return True

    def save_as(self):
        safe = "".join(c for c in self.build.name if c not in '\\/:*?"<>|').strip() or "build"
        path = filedialog.asksaveasfilename(parent=self.root, initialdir=self.builds_dir(), initialfile=safe + ".json",
                                            defaultextension=".json", filetypes=[("Build Buddy builds", "*.json")])
        if not path:
            return False
        self.path = path
        self.settings["builds_dir"] = os.path.dirname(path)
        return self.save()

    def export_sheet(self, parts):
        """Save the build as a spreadsheet (sheetexport.py), for Excel or Google Sheets."""
        import sheetexport as SE
        safe = "".join(c for c in self.build.name if c not in '\\/:*?"<>|').strip() or "build"
        path = filedialog.asksaveasfilename(parent=self.root, title="Export to spreadsheet", initialdir=self.builds_dir(),
                                            initialfile=safe + ".xlsx", defaultextension=".xlsx",
                                            filetypes=[("Spreadsheets", "*.xlsx")])
        if not path:
            return
        try:
            SE.export(self.data, self.build, path, VERSION, parts)
        except OSError as e:
            messagebox.showerror(APP_NAME, "Couldn't save the spreadsheet. If it's open in another program, close it there "
                                 f"and try again.\n\n{e}", parent=self.root)
            return
        if messagebox.askyesno(APP_NAME, f"Saved {os.path.basename(path)}.\n\nIt opens in Excel and LibreOffice. For Google "
                               "Sheets: start a new sheet, then File > Import > Upload.\n\nOpen it now?", parent=self.root):
            try:
                os.startfile(path)
            except (AttributeError, OSError):              # not Windows, or no spreadsheet program
                messagebox.showinfo(APP_NAME, "There's no program here that opens spreadsheets. Google Sheets can: start a "
                                    "new sheet, then File > Import > Upload.", parent=self.root)

    def make_shortcut(self):
        """Desktop and Start menu shortcuts with the Forge Hammer icon (pin either to the taskbar)."""
        try:
            made = shortcuts.create_shortcuts()
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Couldn't make the shortcuts:\n{e}", parent=self.root)
            return
        if made:
            messagebox.showinfo(APP_NAME, "Shortcuts made:\n" + "\n".join(made) + "\n\nTo pin Build Buddy to the taskbar, "
                                "right-click the Desktop shortcut and choose \"Pin to taskbar\" (on Windows 11 it may be "
                                "under \"Show more options\").", parent=self.root)
        else:
            messagebox.showwarning(APP_NAME, "Windows didn't make the shortcuts.", parent=self.root)

    def import_compendium(self):
        if not self.confirm_discard():
            return
        CompendiumPicker(self)

    # ------------------------------------------------------------ window: on screen, full screen
    def keep_on_screen(self, tries=2):
        """Pulls the window inside its screen, above the taskbar, shrinking it if it has to: measured in real pixels,
        so its title bar and buttons can always be reached."""
        r = self.root
        if self.full or r.state() != "normal":
            return
        r.update_idletasks()
        seen, areas, now = SC.window_rect(r), SC.monitor_areas(r), SC.parse(r.geometry())
        if not (seen and areas and now):
            return
        dw, dh, dx, dy = SC.pull_in(seen, areas[0])
        if dw or dh or dx or dy:
            w, h = max(S(300), now[0] - dw), max(S(200), now[1] - dh)
            mw, mh = r.minsize()
            r.minsize(min(mw, w), min(mh, h))
            r.geometry(f"{w}x{h}+{now[2] + dx}+{now[3] + dy}")
            if tries > 1:
                r.after(100, lambda: self.keep_on_screen(tries - 1))

    def toggle_full_screen(self, event=None):
        """F11: the whole screen the window is on, no title bar or taskbar; F11 or Esc again puts it back."""
        if self.full:
            return self.leave_full_screen()
        r = self.root
        state = r.state()
        if state == "zoomed":                   # its size and place before it was maximised, to go back to
            r.state("normal")
            r.update_idletasks()
        self.full = (r.geometry(), state)
        r.attributes("-fullscreen", True)
        return "break"

    def leave_full_screen(self):
        if not self.full:
            return None
        geometry, state = self.full
        self.full = None
        r = self.root
        r.attributes("-fullscreen", False)
        r.state("normal")
        r.geometry(geometry)
        if state == "zoomed":
            r.state("zoomed")
        else:
            r.after(100, self.keep_on_screen)
        return "break"

    # colour options a widget can have, and the names Text, Treeview, Canvas and Menu give theirs
    _COLOUR_OPTIONS = ("bg", "fg", "activebackground", "activeforeground", "insertbackground", "selectcolor",
                       "highlightbackground", "highlightcolor", "disabledforeground", "selectbackground",
                       "selectforeground", "troughcolor", "readonlybackground", "buttonbackground")

    def set_theme(self, name):
        """Change the colours now (themes.py): every open window is recoloured, and what's drawn later uses the new
        ones. Saved for next time."""
        import dialogs
        new = themes.theme(name)
        old = {k: getattr(ST, k) for k in themes.NAMES}
        swap = {}
        for k in themes.NAMES:
            swap.setdefault(old[k].lower(), new[k])
        for mod in (ST, sys.modules[__name__], dialogs):
            for k in themes.NAMES:
                if hasattr(mod, k):
                    setattr(mod, k, new[k])
            if hasattr(mod, "EDGE"):
                mod.EDGE = new["HOVER_BG"]
        ST.KIND_COLOR.update(error=new["ERROR"], warning=new["WARN"], info=new["INFO"])
        ST.THEME = name
        self._recolour(self.root, swap)
        self._style()
        self.settings["theme"] = name
        self.theme_var.set(name)
        self.refresh()

    def _recolour(self, w, swap):
        """A widget and everything in it, in the new colours: each old colour becomes the new one in its place."""
        def new(v):
            return swap.get(str(v).lower())
        for opt in self._COLOUR_OPTIONS:
            try:
                c = new(w.cget(opt))
            except tk.TclError:
                continue
            if c:
                w.configure(**{opt: c})
        try:
            if isinstance(w, tk.Text):
                for tag in w.tag_names():
                    for opt in ("foreground", "background"):
                        c = new(w.tag_cget(tag, opt))
                        if c:
                            w.tag_configure(tag, **{opt: c})
            elif isinstance(w, ttk.Treeview):
                for tag in w.tk.splitlist(w.tk.call(w._w, "tag", "names")):
                    for opt in ("foreground", "background"):
                        c = new(w.tag_configure(tag, opt))
                        if c:
                            w.tag_configure(tag, **{opt: c})
            elif isinstance(w, tk.Canvas):
                for item in w.find_all():
                    for opt in ("fill", "outline"):
                        try:
                            c = new(w.itemcget(item, opt))
                        except tk.TclError:
                            continue
                        if c:
                            w.itemconfigure(item, **{opt: c})
            elif isinstance(w, tk.Menu) and w.index("end") is not None:
                for i in range(w.index("end") + 1):
                    for opt in ("background", "foreground", "activebackground", "activeforeground", "selectcolor"):
                        try:
                            c = new(w.entrycget(i, opt))
                        except tk.TclError:
                            continue
                        if c:
                            w.entryconfigure(i, **{opt: c})
        except tk.TclError:
            pass
        for child in w.winfo_children():
            self._recolour(child, swap)

    def fit_to_screen(self):
        """Fills the screen the window is on, above the taskbar (maximised): for when it's too big or half off."""
        self.leave_full_screen()
        self.root.state("zoomed")

    def quit(self):
        if not self.confirm_discard():
            return
        geometry, state = self.full or (self.root.geometry(), self.root.state())
        self.settings["geometry"], self.settings["maximised"] = geometry, state == "zoomed"
        self.settings["editor_height"] = self.ed_frame.winfo_height()
        save_settings(self.settings)
        self.root.destroy()


def main():
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    shortcuts.set_app_id()              # so a taskbar pin and this window are one icon
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
