"""Build Buddy: plan an Arelith build, level by level, with every pick checked against the
game's own tables (and the Arelith wiki). The PGCC stays the final word.

Run: python build_buddy.py
"""
import json
import re
import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as R
import importer as I
import bb_numbers as N
import gear as G
import buffs as BF
import casting as CA
import screens as SC
import shortcuts

APP_NAME = "Build Buddy"
VERSION = "Alpha 1.3.2"
# Arelith Buddy's colours, so the two look like one family
# DIM was #6c7077 (Arelith Buddy's), too faint for small hint text: this one is readable on BG and PANEL (4.5:1+)
BG, PANEL, TEXT, DIM = "#1b1c1e", "#26282b", "#dcdde0", "#8c9099"
READ_OK = "#7fbf7f"
HOVER_BG, SELECTED_BG, EDGE = "#373a3f", "#454950", "#373a3f"
ERROR, WARN, OK, INFO, ACCENT = "#ff5c8a", "#ffd166", "#7bd88f", "#6fb3ff", "#f2a541"
KIND_COLOR = {"error": ERROR, "warning": WARN, "info": INFO}
KIND_MARK = {"error": "✗", "warning": "!", "info": "i"}
SETTINGS = os.path.join(HERE, "build_buddy_settings.json")
# the order of Arelith's character creation window (Wisdom before Intelligence)
SHOWN_ABILITIES = ("Str", "Dex", "Con", "Wis", "Int", "Cha")
SCALE = 1.0          # Windows display scaling (1.0 at 100%, 1.5 at 150%), set when the window opens


def S(n):
    """A size in pixels at 100% scaling, for this screen."""
    return int(round(n * SCALE))


SKILL_SHORT = {"Sleight-of-hand": "SoH", "Move Silently": "MS"}
GIFT_SHORT = {  # gifts whose effect isn't a plain number
    "Gift of Wealth": "gold over time",
    "Gift of Tongues": "4000 language points",
    "Gift of Hardiness": "5% elemental immunity",
    "Gift of Darkness": "Darkness 1/day",
    "Gift of Hiding": "Invisibility",
    "Gift of Light": "Light 1/day",
    "Gift of Craftsmanship": "+10 crafting points",
    "Gift of Devotion": "faith perks",
    "Gift of Greenfingers": "tend plants",
}


def gift_short(g):
    """'+2 Str', '+4 Hide, +4 MS', '-2 Str, +2 Wis'... for showing beside a gift's name."""
    if g["name"] in GIFT_SHORT:
        return GIFT_SHORT[g["name"]]
    parts = [f"{v:+d} {k}" for k, v in g.get("abilities", {}).items()]
    parts += [f"{v:+d} {SKILL_SHORT.get(k, k)}" for k, v in g.get("skills", {}).items()]
    parts += [f"{v:+d} all saves" for k, v in g.get("saves", {}).items()]
    return ", ".join(parts)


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


class App:
    def __init__(self, root):
        self.root = root
        self.data = R.GameData()
        self.build = R.Build()
        self.path = None
        self.dirty = False
        self.settings = load_settings()
        self.sel_level = 1
        global SCALE
        try:
            SCALE = max(1.0, root.winfo_fpixels("1i") / 96.0)
        except tk.TclError:
            SCALE = 1.0
        self._style()
        root.title(f"{APP_NAME} {VERSION}")
        root.configure(bg=BG)
        # where it was last time, or centred: always inside a screen and above its taskbar
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        was = SC.parse(self.settings.get("geometry"))
        w, h = was[:2] if was else (S(1400), S(860))
        frame = SC.frame_size(SCALE)
        centre = SC.centre_of(*was, frame) if was else (sw // 2, sh // 2)
        area = SC.area_at(root, *centre, SCALE)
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
        from tkinter import font as tkfont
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

    def label(self, parent, text="", fg=TEXT, font=None, **kw):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=fg, font=font or self.font, **kw)

    # ------------------------------------------------------------ toolbar
    def _toolbar(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=8, pady=8)
        for text, cmd in (("New", self.new), ("Open…", self.open), ("Save", self.save),
                          ("Save as…", self.save_as), ("Import build…", self.import_compendium)):
            self.button(bar, text, cmd).pack(side="left", padx=(0, 6))
        # the rarely used ones in a menu on the right (packed before the note so a narrow window squeezes the note)
        self.more_menu = m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG,
                                     activeforeground=TEXT, relief="flat", font=self.font)
        m.add_command(label="Fit to screen", command=self.fit_to_screen)
        m.add_command(label="Full screen", accelerator="F11", command=self.toggle_full_screen)
        m.add_separator()
        m.add_command(label="Make shortcut (Desktop and Start menu)", command=self.make_shortcut)
        self.more_btn = self.button(bar, "☰", lambda: m.tk_popup(self.more_btn.winfo_rootx(),
                                                                 self.more_btn.winfo_rooty() + self.more_btn.winfo_height()))
        self.more_btn.pack(side="right", padx=(6, 0))
        self.label(bar, "Build name", DIM).pack(side="left", padx=(14, 4))
        self.name_var = tk.StringVar(value=self.build.name)
        e = tk.Entry(bar, textvariable=self.name_var, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat",
                     width=34, font=self.font)
        e.pack(side="left", ipady=3)
        self.name_var.trace_add("write", lambda *a: self._set_name())
        note = self.label(bar, "Planning aid: the PGCC is the final word on what's legal.", DIM, self.small)
        note.pack(side="right")

        def room(e):                        # the note only when there's room for it beside the buttons
            others = sum(w.winfo_reqwidth() + S(6) for w in bar.pack_slaves() if w is not note) + S(20)
            if bar.winfo_width() >= others + note.winfo_reqwidth():
                if not note.winfo_ismapped():
                    note.pack(side="right")
            elif note.winfo_ismapped():
                note.pack_forget()
        bar.bind("<Configure>", room)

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
        self.race_names = sorted(self.data.race_by_name)
        self.race_var = tk.StringVar()
        cb = ttk.Combobox(f, textvariable=self.race_var, values=self.race_names, state="readonly", height=24)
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
        self.blood_shown = {}               # what the drop-down shows -> the Bloodline's name (None: no Bloodline)

        faith = tk.Frame(f, bg=PANEL)
        faith.pack(fill="x", pady=(0, 8), **pad)
        faith.columnconfigure(1, weight=1)
        faith.columnconfigure(2, weight=1)
        self.label(faith, "Alignment", DIM, self.small).grid(row=0, column=0, sticky="w", pady=1)
        self.align_var = tk.StringVar()
        al = ttk.Combobox(faith, textvariable=self.align_var, state="readonly", height=10,
                          values=[""] + [R.ALIGNMENT_NAMES[a] for a in R.ALIGNMENTS])
        al.grid(row=0, column=1, columnspan=2, sticky="ew", pady=1)
        al.bind("<<ComboboxSelected>>", lambda e: self.set_alignment())
        self.label(faith, "Deity", DIM, self.small).grid(row=1, column=0, sticky="w", pady=1)
        self.deity_btn = self.button(faith, "Choose…", lambda: DeityPicker(self), anchor="w")
        self.deity_btn.grid(row=1, column=1, columnspan=2, sticky="ew", pady=1)
        self.label(faith, "Domains", DIM, self.small).grid(row=2, column=0, sticky="w", pady=1, padx=(0, 6))
        self.domain_vars = []
        for i in range(2):
            v = tk.StringVar()
            d = ttk.Combobox(faith, textvariable=v, state="readonly", height=20, width=10,
                             values=[""] + sorted(self.data.domains))
            d.grid(row=2, column=1 + i, sticky="ew", pady=1, padx=(0 if i == 0 else 2, 0))
            d.bind("<<ComboboxSelected>>", lambda e: self.set_domains())
            self.domain_vars.append(v)
        self.label(faith, "School", DIM, self.small).grid(row=3, column=0, sticky="w", pady=1)
        self.school_var = tk.StringVar()
        sc = ttk.Combobox(faith, textvariable=self.school_var, state="readonly", values=("",) + R.WIZARD_SCHOOLS)
        sc.grid(row=3, column=1, columnspan=2, sticky="ew", pady=1)
        sc.bind("<<ComboboxSelected>>", lambda e: self.set_school())
        self.label(faith, "Status", DIM, self.small).grid(row=4, column=0, sticky="w", pady=1)
        self.status_var = tk.StringVar()
        st = ttk.Combobox(faith, textvariable=self.status_var, state="readonly", values=("Free", "Slave", "Outcast"))
        st.grid(row=4, column=1, columnspan=2, sticky="ew", pady=1)
        st.bind("<<ComboboxSelected>>", lambda e: self.set_status())
        self.faith_info = self.label(f, "", DIM, self.small, justify="left", wraplength=S(250))
        self.faith_info.pack(anchor="w", pady=(0, 8), **pad)

        self.label(f, "Gifts", DIM, self.small).pack(anchor="w", **pad)
        gifts = self.data.gifts.get("gifts", [])
        # the list shows what each gift gives: "Gift of Might   (+2 Str)"
        self.gift_shown = {g["name"]: f"{g['name']}   ({gift_short(g)})" if gift_short(g) else g["name"] for g in gifts}
        self.gift_from_shown = {v: k for k, v in self.gift_shown.items()}
        self.gift_names = [""] + list(self.gift_shown.values())
        self.gift_vars = []
        for i in range(3):
            v = tk.StringVar()
            g = ttk.Combobox(f, textvariable=v, values=self.gift_names, state="readonly", height=20)
            g.pack(fill="x", pady=1, **pad)
            g.bind("<<ComboboxSelected>>", lambda e: self.set_gifts())
            self.gift_vars.append(v)
        self.gift_info = self.label(f, "", DIM, self.small, justify="left", wraplength=S(250))
        self.gift_info.pack(anchor="w", pady=(2, 8), **pad)

        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", **pad)
        self.label(top, "Abilities", DIM, self.small).pack(side="left")
        self.points_lbl = self.label(top, "", font=self.bold)
        self.points_lbl.pack(side="right")
        grid = tk.Frame(f, bg=PANEL)
        grid.pack(fill="x", pady=(2, 8), **pad)
        for c, h in enumerate(("", "Buy", "Cost", "Start", "Lvl 30")):
            self.label(grid, h, DIM, self.small).grid(row=0, column=c, sticky="e" if c else "w", padx=3)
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
        self.label(f, "Start = point buy + race + Gifts. Lvl 30 = start + ability increases\n"
                      "+ Great/Legendary Ability (hard scores; gear and buffs come later).",
                   DIM, self.small, justify="left").pack(anchor="w", **pad)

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
        r = self.data.race_by_name.get(self.race_var.get())
        if (r["id"] if r else None) != self.build.race:      # another race: its Bloodline goes
            self.build.overrides.pop("bloodline", None)
            self.build.overrides.pop("bloodline_pact", None)
        self.build.race = r["id"] if r else None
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
        self.split_lbl = self.label(head, "", ACCENT, self.bold)
        self.split_lbl.pack(side="left", padx=12)
        self.compact_var = tk.BooleanVar(value=bool(self.settings.get("compact_rows")))
        tk.Checkbutton(head, text="Compact rows", variable=self.compact_var, command=self.set_compact,
                       bg=BG, fg=DIM, selectcolor=BG, activebackground=BG, activeforeground=TEXT,
                       font=self.small, bd=0, highlightthickness=0).pack(side="right")
        self.label(head, "drag the bar under the list to resize", DIM, self.small).pack(side="right", padx=10)
        cols = ("lvl", "class", "bab", "inc", "feats", "ok")
        # the list and the level editor share the height; the bar between them drags
        self.lv_pane = tk.PanedWindow(f, orient="vertical", bg=EDGE, sashwidth=S(6), bd=0, sashrelief="flat",
                                      sashcursor="sb_v_double_arrow")
        self.lv_pane.pack(fill="both", expand=True, pady=(4, 0))
        frame = tk.Frame(self.lv_pane, bg=BG)
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse", height=18)
        for c, h, w, anchor in (("lvl", "Lvl", 40, "center"), ("class", "Class", 150, "w"),
                                ("bab", "BAB", 44, "center"), ("inc", "+1", 44, "center"),
                                ("feats", "Feats (picked; granted in grey below)", 320, "w"),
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
        self.label(row, "for", DIM).pack(side="left", padx=(10, 4))
        count = tk.Spinbox(row, from_=1, to=R.MAX_LEVEL, width=4, bg=BG, fg=TEXT, buttonbackground=HOVER_BG,
                           relief="flat", insertbackground=TEXT)
        count.delete(0, "end")
        count.insert(0, "1")
        count.pack(side="left")
        self.label(row, "level(s)", DIM).pack(side="left", padx=4)
        self.button(row, "Set", lambda: self.set_class(lv, cv.get(), count.get())).pack(side="left", padx=6)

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
        for key, kind, scid in slots:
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
        if granted:
            self.label(f, "Granted: " + ", ".join(self.data.feat_name(x) for x in granted), DIM, self.small,
                       justify="left", wraplength=S(600)).pack(anchor="w", pady=(4, 0), **pad)
        also = []
        for fid in picks.values():
            for n in p.pick_grants(fid):
                if n not in also:
                    also.append(n)
        if also:
            self.label(f, "Your picks here also give (once the level-up is done): " + ", ".join(also), DIM,
                       self.small, justify="left", wraplength=S(600)).pack(anchor="w", **pad)
        probs = [x for x in p.problems() if x.level == lv]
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
        self.label(pf, "Click a problem to jump to its level.", DIM, self.small).pack(anchor="w", padx=8, pady=(0, 6))
        # skills
        sf = tk.Frame(nb, bg=PANEL)
        nb.add(sf, text="Skills")
        self.skill_head = self.label(sf, "", font=self.bold)
        self.skill_head.pack(anchor="w", padx=8, pady=(8, 2))
        self.label(sf, "Ranks at level 30. A skill costs 1 point a rank if any of your classes has it\n"
                       "(save points for a later class), 2 if none do. Max 33 ranks, 16 cross-class.\n"
                       "Double-click a skill (or select it and type a number) to set its ranks.",
                   DIM, self.small, justify="left").pack(anchor="w", padx=8)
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
        nr = tk.Frame(nf, bg=PANEL)
        nr.pack(fill="x", padx=8, pady=(8, 2))
        self.label(nr, "Show numbers for", DIM, self.small).pack(side="left")
        self.num_pick = ttk.Combobox(nr, state="readonly", width=30, height=16)
        self.num_pick.pack(side="left", padx=8)
        self.num_pick.bind("<<ComboboxSelected>>", self._num_level_picked)
        self.num_head = self.label(nf, "", font=self.bold, justify="left", wraplength=S(420))
        self.num_head.pack(anchor="w", padx=8)
        self.num_text = tk.Text(nf, bg=BG, fg=TEXT, relief="flat", wrap="word", font=self.small, padx=8, pady=6)
        self.num_text.pack(fill="both", expand=True, padx=6, pady=6)
        self.num_text.tag_configure("big", font=self.bold, foreground=ACCENT)
        self.num_text.tag_configure("dim", foreground=DIM)
        self.num_text.tag_configure("bad", foreground=ERROR)
        # gear
        gf = tk.Frame(nb, bg=PANEL)
        nb.insert(2, gf, text="Gear")
        self._gear_panel(gf)
        # buffs
        bf = tk.Frame(nb, bg=PANEL)
        nb.insert(3, bf, text="Buffs")
        self._buffs_panel(bf)
        # feat search
        ff = tk.Frame(nb, bg=PANEL)
        nb.add(ff, text="Feat search")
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

    def buffs_on(self):
        st = self.build.buffs or {}
        return bool(st.get("active") or any((st.get("potions") or {}).values()))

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
        self.label(f, "Tick what's on. Two of a kind (War Cry and Battletide, Mage Armor and Greater Mage Armor, two\n"
                      "weapon enchantments) don't stack: the one ticked last counts, like the last one cast.",
                   DIM, self.small, justify="left").pack(anchor="w", padx=8, pady=(4, 2))
        flt = tk.Frame(f, bg=PANEL)
        flt.pack(fill="x", padx=8, pady=(2, 2))
        self.label(flt, "Search", DIM, self.small).pack(side="left")
        self.buff_q = tk.StringVar()
        q = tk.Entry(flt, textvariable=self.buff_q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", width=18,
                     font=self.font)
        q.pack(side="left", padx=(4, 10), ipady=2)
        self.buff_q.trace_add("write", lambda *a: self._buffs_layout())
        self.buff_can = tk.BooleanVar(value=self.settings.get("buffs_can_use", True))
        self.buff_ticked_only = tk.BooleanVar(value=False)
        for text, var in (("Usable only", self.buff_can), ("Ticked only", self.buff_ticked_only)):
            tk.Checkbutton(flt, text=text, variable=var, command=self._buffs_filter_changed, bg=PANEL, fg=TEXT,
                           selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=self.small
                           ).pack(side="left", padx=(0, 8))
        outer = tk.Frame(f, bg=PANEL)
        outer.pack(fill="both", expand=True, padx=6, pady=4)
        cv = tk.Canvas(outer, bg=PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        self.buff_box = tk.Frame(cv, bg=PANEL)
        win = cv.create_window(0, 0, window=self.buff_box, anchor="nw")
        self.buff_box.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        cv.bind("<Enter>", lambda e: cv.bind_all("<MouseWheel>", lambda ev: cv.yview_scroll(int(-ev.delta / 120), "units")))
        cv.bind("<Leave>", lambda e: cv.unbind_all("<MouseWheel>"))
        self.buff_vars, self.buff_desc = {}, {}
        cus = tk.Frame(self.buff_box, bg=PANEL)
        cus.pack(fill="x", pady=(6, 0))
        self.label(cus, "Custom buffs", ACCENT, self.bold).pack(side="left")
        self.button(cus, "Add…", lambda: CustomBuff(self, None)).pack(side="left", padx=8)
        self.label(self.buff_box, "Anything not listed, or a buff whose numbers differ for you: write its effects like\n"
                                  "item properties (\"+2 Attack Bonus\", \"+4 dodge AC\", \"Str +4\", \"Saving Throw Bonus: +2 Will\").",
                   DIM, self.small, justify="left").pack(anchor="w")
        self.custom_box = tk.Frame(self.buff_box, bg=PANEL)
        self.custom_box.pack(fill="x")
        self.buff_groups, self.buff_rows = {}, {}
        opened = self.settings.get("buff_groups_open")
        self.buff_open = set(BF.GROUPS if opened is None else opened)
        for grp in BF.GROUPS:
            head = self.label(self.buff_box, grp, ACCENT, self.bold, cursor="hand2", anchor="w")
            head.bind("<Button-1>", lambda e, g=grp: self._buff_group_toggle(g))
            body = tk.Frame(self.buff_box, bg=PANEL)
            self.buff_groups[grp] = (head, body)
            for name, (g, excl, needs) in BF.BUFFS.items():
                if g != grp:
                    continue
                row = tk.Frame(body, bg=PANEL)
                self.buff_rows[name] = row
                v = tk.BooleanVar()
                cb = tk.Checkbutton(row, text=BF.short_name(name), variable=v, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                                    activeforeground=TEXT, font=self.font, anchor="w", width=24,
                                    command=lambda n=name, v=v: self._buff_ticked(n, v))
                cb.pack(side="left")
                d = self.label(row, "", DIM, self.small, anchor="w")
                d.pack(side="left", fill="x")
                self.buff_vars[name] = (v, cb, needs)
                self.buff_desc[name] = d
        self.buff_usable = set(BF.BUFFS)
        self._buffs_fill()

    def _buff_group_toggle(self, grp):
        if grp in self.buff_open:
            self.buff_open.discard(grp)
        else:
            self.buff_open.add(grp)
        self.settings["buff_groups_open"] = sorted(self.buff_open)
        self._buffs_layout()

    def _buffs_filter_changed(self):
        self.settings["buffs_can_use"] = bool(self.buff_can.get())
        self._buffs_layout()

    def _buffs_layout(self):
        """Show the groups and rows the search and filters leave, with each group's ticked buffs in its header.
        A search or 'Ticked only' opens every group that has a match."""
        q = self.buff_q.get().strip().lower()
        only_ticked = self.buff_ticked_only.get()
        can_use = self.buff_can.get()
        act = BF.active(self.build.buffs or {})
        for grp, (head, body) in self.buff_groups.items():
            names = [n for n, (g, _, _) in BF.BUFFS.items() if g == grp]
            on = [n for n in names if n in act]
            shown = [n for n in names if (not q or q in n.lower() or q in self.buff_desc[n].cget("text").lower())
                     and (not only_ticked or n in act) and (not can_use or n in self.buff_usable or n in act)]
            head.pack_forget()
            body.pack_forget()
            if not shown:
                continue
            forced = bool(q or only_ticked)
            is_open = forced or grp in self.buff_open
            short = BF.short_name
            tail = (f"  ({len(on)} on: {', '.join(short(n) for n in on[:3])}{'...' if len(on) > 3 else ''})" if on else "")
            head.configure(text=("\u25be " if is_open else "\u25b8 ") + grp + tail)
            head.pack(anchor="w", fill="x", pady=(6, 0))
            for n in names:
                self.buff_rows[n].pack_forget()
            if is_open:
                for n in shown:
                    self.buff_rows[n].pack(fill="x")
                body.pack(fill="x")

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
        self.buff_usable = set()
        for name, (v, cb, needs) in self.buff_vars.items():
            v.set(name in ticked)
            ok = not needs or needs in feats
            if ok:
                self.buff_usable.add(name)
            cb.configure(state="normal" if ok else "disabled")
            txt = BF.describe(name, cl, lv, feats | classes)
            if name in ticked and name not in act:
                txt += "   (replaced by a later one)"
            elif not ok:
                txt = f"needs {needs}"
            self.buff_desc[name].configure(text=txt, fg=WARN if "replaced" in txt else DIM)
        for w in self.custom_box.winfo_children():
            w.destroy()
        for i, entry in enumerate(st.get("custom") or []):
            row = tk.Frame(self.custom_box, bg=PANEL)
            row.pack(fill="x")
            v = tk.BooleanVar(value=entry.get("on", True))
            tk.Checkbutton(row, text=entry.get("name") or "Custom buff", variable=v, bg=PANEL, fg=TEXT, selectcolor=BG,
                           activebackground=PANEL, activeforeground=TEXT, font=self.font, anchor="w", width=24,
                           command=lambda i=i, v=v: self._custom_toggle(i, v)).pack(side="left")
            it = BF.custom_item(entry)
            self.label(row, self._custom_summary(it), DIM, self.small, anchor="w").pack(side="left")
            self.button(row, "Edit", lambda i=i: CustomBuff(self, i)).pack(side="right")
        self._buff_filling = False
        self._buffs_layout()

    def _buff_ticked(self, name, var):
        st = self.build.buffs
        act = [BF.RENAMED.get(x, x) for x in st.get("active", [])]
        act = [x for x in act if x != name]
        if var.get():
            act.append(name)                  # ticked last = cast last
        st["active"] = act
        self.mark_dirty()

    def _custom_toggle(self, i, v):
        self.build.buffs.setdefault("custom", [])[i]["on"] = bool(v.get())
        self.mark_dirty()

    @staticmethod
    def _custom_summary(it):
        bits = []
        if it.ab_bonus:
            bits.append(f"{it.ab_bonus:+d} AB")
        bits += [f"{v:+d} {t} AC" for t, v in it.ac]
        bits += [f"{a} {v:+d}" for a, v in it.abilities.items()]
        bits += [f"{k} {v:+d}" for k, v in it.saves.items() if v]
        if it.weapon_enh:
            bits.append(f"weapon +{it.weapon_enh}")
        bits += it.dmg_bonus
        if it.skills:
            bits.append(f"{len(it.skills)} skill(s)")
        bits += [f"'{x}' (no numbers)" for x in it.properties]
        return ", ".join(bits) + ("   (some lines not understood)" if it.unread else "")

    def _buffs_changed(self):
        if getattr(self, "_buff_filling", False):
            return
        st = self.build.buffs
        try:
            st["cl"] = int(self.buff_cl.get()) if self.buff_cl.get().strip() else None
        except ValueError:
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
        self.mark_dirty()

    def _gear_panel(self, f):
        self.label(f, "Paste each item's properties from its item window (or type shorthand like\n"
                      "\"+1 Str, Con, Wis\" or \"+1 AC\"). Gear is planned for level 30.", DIM, self.small,
                   justify="left").pack(anchor="w", padx=8, pady=(8, 4))
        foot = tk.Frame(f, bg=PANEL)
        foot.pack(side="bottom", fill="x", padx=6, pady=(4, 6))
        self.button(foot, "Shopping list…", lambda: ShoppingList(self)).pack(side="left")
        self.label(foot, "what to craft and enchant, to copy or save", DIM, self.small).pack(side="left", padx=8)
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
        for kind in ES.KINDS:
            line = tk.Frame(self.ess_row, bg=PANEL)
            line.pack(fill="x", pady=(0, 2))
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
            t.insert("end", ("; ".join(self.item_bits(it)) or "no properties") + "\n")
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
            bits = self.item_bits(one)
            words_only = bool(one.properties) and len(bits) == 1 and bits[0].startswith("Properties:")
            rows.append((line.strip(), None if one.unread else ("; ".join(bits) or "fine (nothing to add up)"),
                         "text" if words_only and not one.unread else ""))
        self.show_readings(self.gear_read, rows)

    @staticmethod
    def item_bits(item):
        bits = []
        if item.ac:
            bits.append("AC: " + ", ".join(f"+{v} {t}" for t, v in item.ac))
        for against, t, v in item.ac_vs:
            bits.append(f"AC vs {against}: +{v} {t}")
        if item.abilities:
            bits.append("Abilities: " + ", ".join(f"{a} {v:+d}" for a, v in item.abilities.items()))
        if item.skills:
            bits.append("Skills: " + ", ".join(f"{a} {v:+d}" for a, v in item.skills.items()))
        sv = {k: v for k, v in item.saves.items() if v}
        if sv:
            bits.append("Saves: " + ", ".join(f"{k} {v:+d}" for k, v in sv.items()))
        bits += item.saves_vs
        if item.sr:
            bits.append(f"Spell resistance {item.sr}")
        if item.concealment:
            bits.append(f"Concealment {item.concealment}%")
        if item.acp:
            bits.append(f"Armour check {item.acp}")
        if item.asf_base is not None:
            bits.append(f"Spell failure {item.asf_base}%")
        if item.asf:
            bits.append(f"Spell failure {item.asf:+d}%")
        if item.immunities:
            bits.append("Immunity: " + ", ".join(item.immunities))
        if item.slot == "Armour":
            base = item.base_ac if item.base_ac is not None else (int(item.base) if str(item.base).isdigit() else None)
            if base is not None:
                md = item.max_dex if item.max_dex is not None else G.MAX_DEX.get(base, 99)
                bits.append(f"Base AC {base}, max Dex {('+' + str(md)) if md < 99 else 'no limit'}"
                            + ("" if item.max_dex is not None else " (from base AC)"))
        if item.enhancement or item.attack:
            bits.append(f"Weapon +{max(item.enhancement, item.attack)}")
        if item.damage:
            bits.append("Damage: " + ", ".join(item.damage))
        if item.keen:
            bits.append("Keen")
        if item.runes:
            bits.append("Rune: " + ", ".join(item.runes))
        if item.runic is not None:
            bits.append(f"Runic properties {item.runic:+d}")
        if item.feats:
            bits.append("Bonus feat: " + ", ".join(item.feats))
        if item.needs:
            bits.append("Needs: " + ", ".join((f"level {v}" if k == "level" else f"base {k} {v}") for k, v in item.needs.items()))
        if item.only_by:
            bits.append("Only usable by: " + " or ".join(item.only_by))
        bits += item.vs
        if item.regen:
            bits.append(f"Regeneration +{item.regen}")
        if item.vampiric:
            bits.append(f"Vampiric regeneration +{item.vampiric}")
        if item.resist:
            bits.append("Damage resistance: " + ", ".join(item.resist))
        if item.dr:
            bits.append("Damage reduction: " + ", ".join(item.dr))
        if item.vulnerable:
            bits.append("Vulnerable: " + ", ".join(item.vulnerable))
        if item.mighty:
            bits.append(f"Mighty +{item.mighty}")
        if item.massive:
            bits.append(f"Massive criticals {item.massive}")
        if item.spell_slots:
            bits.append("Bonus spell slots: " + ", ".join(item.spell_slots))
        sneak = [p for p in item.properties if re.fullmatch(r"sneak attack\s*:?\s*\+?\d+d6", p.strip().lower())]
        dice_rx = re.compile(r"(\d+d6)")
        bits += ["Sneak attack +" + dice_rx.search(p.lower()).group(1) for p in sneak]
        other = [p for p in item.properties if p not in sneak]
        if other:
            bits.append("Properties: " + ", ".join(other))
        for x in item.notes:
            bits.append("Note: " + x)
        if item.umd:
            bits.append(f"UMD {item.umd} to get round that")
        if item.sure_strike:
            bits.append(f"Beats damage reduction up to +{item.sure_strike}")
        return bits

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
            if ess and self.gear_slot in ("Main hand", "Off hand"):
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
        """The essence row for a melee weapon in a hand, and what to watch out for."""
        import essences as ES
        base = self.gear_base.get() or None
        if self.gear_slot and ES.can_take(self.gear_slot, base):
            if not self.ess_row.winfo_manager():
                self.ess_row.pack(fill="x", pady=(0, 4), after=self.gear_base_row)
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

    def _draw_cavalier(self, n, block):
        """Spirited Charge tier, mounts, bull rush (cavalier.py)."""
        import cavalier as CV
        cls = n.classes
        cav = cls.get("Cavalier", 0)
        t = CV.tier(cav)
        race = (n.p.race() or {}).get("name", "")
        armour = n.gear.armour_base() if hasattr(n, "gear") and n.gear.worn("Armour") else 0
        lines = [("Spirited Charge", f"tier {[1, 4, 7, 10].index(t[0]) + 1}: mounted +{t[1]} AB, on foot +{t[2]} AB and "
                                     f"+40% speed, non-cavalry weapons +{t[3]} AB; daze / stun / bull rush {t[4]:g} s")]
        mt = CV.mount_tier(cls)
        ov = getattr(n.p.b, "overrides", None) or {}
        steed = CV.summon_mount(race, R.race_family(race) or "", cls, armour)
        if steed:
            shown = ov.get("mount") or steed
            lines.append(("Summon Mount", f"{shown} ({['', 'Common, 120%', 'Rare, 130%', 'Unique, 140%'][mt]} speed; "
                                          f"{CV.armour_kind(armour)}); cooldown {CV.mount_cooldown(cav)} min"
                                          + (f" - your pick (Build Buddy: {steed})" if ov.get("mount") else "")))
        sp = CV.special_steed(race, cls, getattr(n.p.b, "alignment", None))
        if sp or ov.get("special_steed"):
            shown = ov.get("special_steed") or sp
            lines.append(("Special Steed", shown + (f" - your pick (Build Buddy: {sp or 'none'})"
                                                    if ov.get("special_steed") else "")))
        if hasattr(n, "gear"):
            lines.append(("Bull rush", f"{CV.bull_rush(n.mods['Str'], n.size, armour, cav)} vs the target's "
                                       "Str mod + size + armour + 1d20"))
        block("Cavalier", cav, lines, ["Spirited Charge damage is on each weapon (Gear / Numbers). "
                                       "Charge damage tested in game; mounts from the wiki."])
        t = self.num_text
        t.tag_configure("steedlink", foreground=ACCENT, underline=True)
        t.tag_bind("steedlink", "<Button-1>", lambda e: SteedPicker(self))
        t.tag_bind("steedlink", "<Enter>", lambda e: t.configure(cursor="hand2"))
        t.tag_bind("steedlink", "<Leave>", lambda e: t.configure(cursor=""))
        t.insert("end", "   Wrong steed? Pick your own...\n\n", "steedlink")

    def _draw_knight(self, n, block):
        """Knight abilities by tradition (wiki Knight page): cooldowns, Fear DC and penalties, Heroic Shield, Final Stand."""
        kn = n.classes.get("Knight", 0)
        path = next((p for p in ("Valiant", "Protector", "Vanguard") if f"Knight {p}" in n.feats), None)
        fast = {"Valiant": "Rallying Cry", "Protector": "Inspire Courage", "Vanguard": "Fear"}.get(path)
        cds = []
        for ab, lv in (("Heroic Shield", 1), ("Rallying Cry", 1), ("Inspire Courage", 2), ("Fear", 3),
                       ("Oath of Wrath", 4), ("Final Stand", 5)):
            if kn >= lv:
                cds.append(f"{ab} {5 if ab == 'Heroic Shield' else 1.5 if ab == fast else 3:g}")
        lines = [("Tradition", (f"Knight {path}" if path else "none picked yet") + " - all Knight abilities are "
                               "extraordinary: they can't be dispelled"),
                 ("Cooldowns (minutes)", ", ".join(cds))]
        lines.append(("Heroic Shield", f"your Ward: {5 + kn // 2}% immunity to all damage types, 1/+1 DR (4 hours)"))
        if kn >= 3:
            best = max(n.skill("Leadership")[0], n.skill("Intimidate")[0])
            pen = (2 if kn >= 8 else 1) * (2 if path == "Vanguard" and kn >= 7 else 1)
            lines.append(("Fear", f"Will DC {10 + kn + best // 3} (10 + Knight + best of Leadership / Intimidate {best} / 3); "
                                  f"failed: -{pen} AC, AB and saves, {5 * (kn // 4)}% spell failure"))
        if kn >= 5:
            extra = {"Valiant": "; Valiant 10: +10 regeneration 1 turn",
                     "Protector": "; Protector 10: 20% elemental immunity, 5/+10 DR 1 turn",
                     "Vanguard": "; Vanguard 10: enemies immobilized 1 round, no save"}.get(path, "") if kn >= 10 else ""
            lines.append(("Final Stand", f"allies healed {kn}d8 + 1d8 per 5% missing HP (Ward x1.5){extra}"))
        block("Knight", kn, lines, ["Rallying Cry, Inspire Courage, Oath of Wrath, Heroic Shield and Final Stand "
                                    "are in Buffs."])

    def _draw_casting(self, n, block):
        """Caster level per spellbook, the highest spell level each class can cast, and song levels."""
        cls, feats = n.classes, n.feats
        for k, (cl, parts, notes) in CA.all_caster_levels(cls, feats).items():
            block(f"Caster level: {k} spells", cl, parts, notes)
        sl = CA.spell_levels(cls, n.ab)
        if sl:
            lines = []
            for k, by_level, a, score, best in sl:
                if best < 0:
                    lines.append((k, f"none: {a} {score}, needs {a} {10 + max(0, by_level)} for level {max(0, by_level)} spells"))
                elif best < by_level:
                    lines.append((k, f"up to level {best} (level {by_level} by class level; {a} {score}, "
                                     f"needs {a} {10 + by_level} for level {by_level})"))
                else:
                    lines.append((k, f"up to level {best}" + (f" ({a} {score})" if by_level else "")))
            block("Highest spell level", "", lines, ["Casting a level N spell needs the casting ability at 10 + N."])
        aq, aq_parts = CA.arcane_quiver(cls)
        if aq:
            hard_mods = {a: R.mod(v) for a, v in n.hard.items()}
            block("Arcane Quiver level", aq, aq_parts, CA.arrows(aq, hard_mods) +
                  [f"Arrow recharge: {5 * max(0, hard_mods['Int'])}% faster (5% per hard Int modifier)."])
        if cls.get("Cavalier"):
            self._draw_cavalier(n, block)
        if cls.get("Knight"):
            self._draw_knight(n, block)
        if n.warlock_lines():
            block("Warlock", cls.get("Warlock", 0), n.warlock_lines(), ["Pact passives and Eldritch Carapace are in Other."])
        if n.swashbuckler_lines():
            block("Swashbuckler", cls.get("Swashbuckler", 0), n.swashbuckler_lines(),
                  ["Grace, Swashbuckler Dodge, Elegant / Insightful Strike and Panache are in saves, AC, attacks and skills."])
        if n.spellsword_lines():
            block("Spellsword", cls.get("Spellsword", 0), n.spellsword_lines(),
                  ["Weave Affinity, Bladesinger shield AC and spell failure are in AB / AC; imbues are in Buffs."])
        if n.specialist_lines():
            block("Specialist", cls.get("Specialist", 0), n.specialist_lines(), ["Every skill is a class skill."])
        if n.wizard_lines():
            block("Wizard", cls.get("Wizard", 0), n.wizard_lines(), ["The epic caster level (+3 at 21-27) is in the caster level above."])
        if n.sorcerer_lines():
            block("Sorcerer", cls.get("Sorcerer", 0), n.sorcerer_lines(),
                  ["Inficasting, Shadow Mage and Dragon Disciple caster levels are in the caster level above."])
        if n.shifter_lines():
            block("Shifter", cls.get("Shifter", 0), n.shifter_lines(), ["Needs a DM token."])
        if n.shadowdancer_lines():
            block("Shadowdancer", cls.get("Shadowdancer", 0), n.shadowdancer_lines(),
                  ["One With Shadow is in Hide / Move Silently; Shadow Evade is in Buffs."])
        if n.rogue_lines():
            block("Rogue", cls.get("Rogue", 0), n.rogue_lines(),
                  ["Sneak attack, Lightly Armored AC, specialty AB and the leaving-stealth AB are in attacks and AC."])
        if n.ranger_lines():
            block("Ranger", cls.get("Ranger", 0), n.ranger_lines(),
                  ["The Great Ranger Migration (news post, 2026-11-05). Skirmisher shield AC is in AC; Marksman +2 in damage."])
        if n.pale_master_lines():
            block("Pale Master", cls.get("Pale Master", 0), n.pale_master_lines(),
                  ["Caster level: Pale Master / 2 (necromancy in full) is in the caster level above."])
        if n.paladin_lines():
            block("Paladin", cls.get("Paladin", 0), n.paladin_lines(),
                  ["Oath AB, divine damage and skill are in the attacks and skills; Divine Smite is on each weapon."])
        if n.monk_lines():
            block("Monk", cls.get("Monk", 0), n.monk_lines(),
                  ["Ki Barrier, Ki Strike, Martial AB, soft saves, Spirit Shield SR, Bone / Skin / Flesh and Mental "
                   "Fortress are in AC, attacks, saves and Other."])
        if n.loremaster_lines():
            block("Loremaster", cls.get("Loremaster", 0), n.loremaster_lines(),
                  ["Caster level +1 at Loremaster 3, 4 and 5 is in the caster level above (it counts vs dispels too)."])
        sl, bk = n.scroll_lore()
        if bk:
            block("Lore for scrolls", sl, [("Lore", sl + bk - bk // 2), ("Bardic Knowledge counts half", -(bk - bk // 2))])
        fi = cls.get("Fighter", 0)
        if fi >= 2:
            con = max(0, n.mods["Con"])
            lines = [("Second Wind", f"heals {fi * con} HP (Fighter {fi} x Con {con}), every 10 minutes")]
            if fi >= 10:
                lines.append(("Field Maintenance", f"{fi // 10} durability back on weapon, shield, armour, helmet, bracers per rest"))
            lines.append(("Armored Vigil", "rest in heavy armour" if fi >= 10 else "rest in medium armour" if fi >= 3 else "-"))
            block("Fighter", fi, lines)
        if cls.get("Druid"):
            import shapes
            totem = (getattr(n.p.b, "overrides", None) or {}).get("totem")
            boon = shapes.TOTEMS.get(totem, {})
            desc = ", ".join([f"{k} {v:+d}" for k, v in list(boon.get("hard", {}).items()) + list(boon.get("soft", {}).items())]
                             + [f"{k} +{v}" for k, v in boon.get("skills", {}).items()] + boon.get("notes", []))
            lines = [("Totem", f"{totem}: Str, Dex, Con -4; {desc}" if totem else "none (a Totem Druid's bargain: optional)")]
            if totem and shapes.totem_shape(cls["Druid"]):
                s, ac, hp = shapes.totem_shape(cls["Druid"])
                lines.append(("Totem shape", f"Str / Dex / Con {s}, +{ac} dodge AC, {hp} temporary HP (Buffs)"))
            block("Druid", cls["Druid"], lines, ["Shapes are in Buffs: Totem, Elemental (Huge 16, Elder 20, Monolithic 28 "
                                                 "pure Druid) and Plant (Epic Plant Shape)."])
            t = self.num_text
            t.tag_configure("totemlink", foreground=ACCENT, underline=True)
            t.tag_bind("totemlink", "<Button-1>", lambda e: ChoicePicker(
                self, "Totem animal", "totem", ["(none)"] + list(shapes.TOTEMS)))
            t.tag_bind("totemlink", "<Enter>", lambda e: t.configure(cursor="hand2"))
            t.tag_bind("totemlink", "<Leave>", lambda e: t.configure(cursor=""))
            t.insert("end", "   " + ("Change totem..." if totem else "Totem Druid? Pick your totem...") + "\n\n", "totemlink")
        if cls.get("Wizard") or cls.get("Sorcerer"):
            ap = (getattr(n.p.b, "overrides", None) or {}).get("arcane_path")
            t = self.num_text
            t.tag_configure("pathlink", foreground=ACCENT, underline=True)
            t.tag_bind("pathlink", "<Button-1>", lambda e: ChoicePicker(
                self, "Wizard / Sorcerer path (-path)", "arcane_path", ["(none)", "Shadow Mage", "Wild Mage"]))
            t.tag_bind("pathlink", "<Enter>", lambda e: t.configure(cursor="hand2"))
            t.tag_bind("pathlink", "<Leave>", lambda e: t.configure(cursor=""))
            t.insert("end", "   " + (f"Path: {ap}" + (" (Shadow Magic at 2)" if ap == "Shadow Mage" else "") + ". Change..."
                                    if ap else "Shadow Mage / Wild Mage path? Pick it...") + "\n\n", "pathlink")
        dd = cls.get("Dragon Disciple", 0)
        if dd:
            blood = (getattr(n.p.b, "overrides", None) or {}).get("dd_bloodline")
            elem = R.RDD_BLOODLINES.get(blood, "")
            lines = [("Bloodline", f"{blood} ({elem})" if blood else "not picked yet")]
            if dd >= 3:
                lines.append(("Dragon Breath", f"{15 * dd + dd}-{15 * dd + 4 * dd} {elem + ' ' if elem else ''}damage "
                                               f"({dd} x 15 + {dd}d4), "
                                               f"DC {10 + dd + n.mods['Cha']} (10 + level + Cha modifier); every 10 min"))
            lines.append(("Draconic armour", f"+{R.rdd_natural_ac(dd)} AC (stacks with Barkskin and everything)"))
            if dd >= 9:          # Sythoril (user): sheet Climb 12, "Your current skill is: 41" = 12 + Dex -1 + 30
                climb = n.skill("Climb")[0] + n.mods["Dex"] + n.level
                lines.append(("Winged", f"climbing at {climb} in Arelith's climb checks (Climb {n.skill('Climb')[0]} + Dex "
                                        f"{n.mods['Dex']:+d} + {n.level} hit dice; the sheet shows only the Climb)"))
            if dd >= 10:
                lines.append(("Half-dragon", f"immune to {elem.lower() if elem else 'your bloodline element'}, "
                                             "paralysis and sleep; darkvision"))
            block("Dragon Disciple", dd, lines,
                  ["Needs a Major Award at creation (Kobolds: 30 RPB and an NPC in the Underdark instead).",
                   "Pick your bloodline (-path) before level 2. 9+ levels must be kept on a relevel."])
            t = self.num_text
            t.tag_configure("bloodlink", foreground=ACCENT, underline=True)
            t.tag_bind("bloodlink", "<Button-1>", lambda e: BloodlinePicker(self))
            t.tag_bind("bloodlink", "<Enter>", lambda e: t.configure(cursor="hand2"))
            t.tag_bind("bloodlink", "<Leave>", lambda e: t.configure(cursor=""))
            t.insert("end", "   " + ("Change bloodline..." if blood else "Pick your bloodline...") + "\n\n", "bloodlink")
        if cls.get("Bard") or "Bard Song" in feats:
            lvl, parts, _ = CA.song_level(cls, feats)
            rounds = CA.song_rounds(lvl, feats)
            bonus = [f"{s}: level {CA.song_with_bonus(s, cls, feats)[0]} ({c} levels count)"
                     for s, c in CA.SONG_CLASS.items() if cls.get(c) and CA.song_with_bonus(s, cls, feats)[0] > lvl]
            uses, uparts = CA.song_charges(cls, feats)
            use_txt = f"{uses} uses (" + ", ".join(f"{w} {v}" for w, v in uparts) + ")"
            block("Bard Song level", lvl, parts,
                  [f"Lasts {rounds} rounds ({rounds * 6 // 60} min {rounds * 6 % 60} s)", use_txt,
                   f"One use comes back every {CA.mins(CA.song_cooldown(lvl, feats))}"
                   + ("" if any(f in feats for f in CA.COOLDOWN_FEATS) else
                      " (Extra Music, Skill Focus (Perform) or Artist: 3 min less)")] + bonus
                  + (["Song of the Heart: every song one tier stronger (in the Buffs list)"] if "Song of the Heart" in feats else []))
            clvl, cparts, _ = CA.song_level(cls, feats, curse=True)
            cbonus = [f"{s}: level {CA.song_with_bonus(s, cls, feats, True)[0]} ({c} levels count)"
                      for s, c in CA.CURSE_CLASS.items() if cls.get(c) and CA.song_with_bonus(s, cls, feats, True)[0] > clvl]
            cuses, cuparts = CA.song_charges(cls, feats, curse=True)
            perform = n.skill("Perform")[0] if "Perform" in n.d.skill_by_name else 0
            block("Curse Song level", clvl, cparts,
                  ["The game's debug line shows only the Bard part; the curse acts at this level (tested).",
                   f"{cuses} uses (" + ", ".join(f"{w} {v}" for w, v in cuparts) + "), one back every "
                   + CA.mins(CA.song_cooldown(clvl, feats, curse=True, classes=cls)),
                   f"Lich Lyrics DC {CA.lich_lyrics_dc(clvl, R.mod(n.ab['Cha']), perform)} "
                   f"(level / 2 + Cha modifier / 2 + Perform {perform} / 5)"] + cbonus
                  + ([f"Memento Mori: +{cls['Dirgesinger']}d4 Entropy on every target ({cls['Dirgesinger']}d6 vs undead)"]
                     if cls.get("Dirgesinger", 0) >= 2 else []))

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
        if i in (0, 1):
            self.settings["numbers_level"] = self.num_mode
        self.num_pick.selection_clear()
        self.draw_numbers()

    def _num_level(self, last):
        """The level Numbers shows (0: no classes yet); fills the level picker too."""
        if self.num_build is not self.build:        # another build: back to the remembered choice
            self.num_build = self.build
            if isinstance(self.num_mode, int):
                self.num_mode = "table" if self.settings.get("numbers_level") == "table" else "full"
        if isinstance(self.num_mode, int) and self.num_mode > last:     # that level was cleared
            self.num_mode = "table" if self.settings.get("numbers_level") == "table" else "full"
        self.num_pick.configure(values=["Full build" + (f" (level {last})" if last else ""), "Level selected in the table"]
                                + [f"Level {i}" for i in range(1, last + 1)])
        self.num_pick.current({"full": 0, "table": 1}.get(self.num_mode, 1 + self.num_mode if isinstance(self.num_mode, int) else 0))
        return min({"full": last, "table": self.sel_level}.get(self.num_mode, self.num_mode), last)

    def draw_numbers(self, p=None):
        p = p or R.Planner(self.data, self.build)
        t = self.num_text
        t.configure(state="normal")
        t.delete("1.0", "end")
        last = p.last_level()
        lv = self._num_level(last)
        if not lv:
            self.num_head.configure(text="Numbers")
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

        def block(title, total, parts, notes=()):
            t.insert("end", f"{title}  ", "big")
            t.insert("end", f"{total}\n", "big")
            for w, v in parts:
                t.insert("end", f"   {v:+d}  {w}\n" if not isinstance(v, str) else f"   {w}: {v}\n")
            for x in notes:
                t.insert("end", f"   {x}\n", "dim")
            t.insert("end", "\n")
        for tag in t.tag_names():
            if tag.startswith("dmgpick"):
                t.tag_delete(tag)
        clicks = [0]

        def link(text, colour, cmd):
            """Clickable text (brighter under the mouse)."""
            clicks[0] += 1
            tag = f"dmgpick{clicks[0]}"
            t.tag_configure(tag, foreground=colour)
            t.tag_bind(tag, "<Button-1>", lambda e: cmd())
            t.tag_bind(tag, "<Enter>", lambda e: (t.configure(cursor="hand2"), t.tag_configure(tag, foreground=ACCENT)))
            t.tag_bind(tag, "<Leave>", lambda e: (t.configure(cursor=""), t.tag_configure(tag, foreground=colour)))
            t.insert("end", text, tag)

        def damage_block(key, wa, vs):
            """A weapon's damage: tick the lines that apply, and they're added to its damage."""
            rows = [("+ ", x) for x in wa["extra"]] + [("", f"Critical {wa['crit']}")] + [("Only ", x) for x in vs] + \
                [("", x) for x in wa["notes"]]
            found = N.damage_lines([x for _, x in rows])
            picked = (self.build.overrides.get("damage_picks") or {}).get(key) or []
            on = [d[0] for d in found if d and d[1] in picked]
            t.insert("end", f"   Damage  {wa['damage']}", "big")
            if on:
                extra, hit = N.damage_total(wa["damage"], on)
                t.insert("end", f" (+{extra})", "big")
                t.insert("end", f"   about {hit} a normal hit   ", "dim")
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
        hp, hp_parts = n.hp()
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
                    block(f"Attack: {wa['weapon']} ({label})", wa["seq"], wa["parts"])
                    item = n.gear.items[slot]
                    damage_block("Other end" if dbl else slot, wa, item.vs)
        ab, ab_parts, seq = n.attack_unarmed()
        block("Attack (unarmed)", seq, ab_parts, n.unarmed_notes())
        ac, ac_parts, ac_notes = n.ac()
        block("Armour class" + (f"   (naked {n0.ac()[0]})" if geared else " (naked)"), ac, ac_parts, ac_notes)
        for name, total, parts in n.saves():
            block(name, total, parts)
        self._draw_casting(n, block)
        if True:        # "Other" shows without gear too (class / gift immunities, saves vs, DR)
            if not geared:
                n = N.Geared(p, lv)
            sr = n.spell_resistance()
            cc = n.concealment()
            asf, asf_parts = n.spell_failure()
            if asf_parts:
                block("Arcane spell failure", f"{asf}%", [(w, f"{v:+d}%") for w, v in asf_parts])
            regen = [f"Regeneration +{it.regen} ({it.name or it.slot})" for it in n.gear.all_items() if it.regen] + \
                [f"Vampiric regeneration +{it.vampiric} ({it.name or it.slot})" for it in n.gear.all_items() if it.vampiric]
            resist = [f"Damage resistance {x} ({it.name or it.slot})" for it in n.gear.all_items() for x in it.resist]
            resist += [f"Damage reduction {x} ({it.name or it.slot})" for it in n.gear.all_items() for x in it.dr]
            if n.barbarian_dr():
                resist.insert(0, f"Damage reduction {n.barbarian_dr()}/- (Barbarian)")
            resist = [f"Damage resistance {x}" for x in n.feat_resistances()] + resist
            if n.earthkin_dr():
                resist.insert(0, f"Damage reduction {n.earthkin_dr()}/+20 (Earthkin Defender)")   # PGCC: "13/+20"
            resist += [f"Damage {'resistance' if '/-' in x else 'reduction'} {x} ({w})" for x, w in n.monk_dr()]
            resist += [f"{x} ({it.name})" for it in n.gear.all_items() if it.slot == "Buff" for x in it.notes
                       if "movement speed" in x or x in ("Ultravision", "See Invisibility")]
            extra = ([f"Spell resistance {sr[0]} ({sr[1]})"] if sr[0] else []) + regen + resist + \
                ([f"Concealment {cc[0]}% ({cc[1]})"] if cc[0] else []) + n.saves_vs() + \
                ["Immunity: " + x for x in n.immunities()] +                 [f"Immunity total: " + ", ".join(f"{k} {v}%" for k, v in sorted(n.immunity_totals().items()))
                 for _ in [0] if len(n.immunities()) > len(n.immunity_totals())]
            if extra:
                block("Other", "", [], extra)
        t.configure(state="disabled")

    def _problem_selected(self, e=None):
        sel = self.prob_tree.selection()
        if sel:
            lv = int(self.prob_tree.item(sel[0], "values")[0])
            self.tree.selection_set(str(lv))
            self.tree.see(str(lv))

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
    def mark_dirty(self, refresh=True):
        self.dirty = True
        self._title()
        if refresh:
            self.refresh()

    def _title(self):
        name = os.path.basename(self.path) if self.path else "unsaved"
        self.root.title(f"{APP_NAME} {VERSION} — {self.build.name} ({name}){' *' if self.dirty else ''}")

    def refresh(self):
        p = R.Planner(self.data, self.build)
        b = self.build
        # character
        r = p.race()
        self.race_var.set(r["name"] if r else "")
        if r:
            adj = ", ".join(f"{a} {v:+d}" for a, v in p.race_abilities().items() if v)
            allow = p.gift_allowance()
            ecl = (r.get("ecl") or 0) + (p.bloodline() or {}).get("ecl", 0)
            self.race_info.configure(text=(adj or "No ability changes") + (f"   ECL {ecl}" if ecl else "")
                                     + (f" ({p.bloodline_name()})" if p.bloodline() else "")
                                     + (f"\nGifts: {allow[0]} Major + {allow[1]} Minor" if allow else ""))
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
                bits = [x for x in dd["abilities"] if x not in ("Skill Bonus", "None")][:2] + dd["power"][:1]
                bits = [b if len(b) <= 60 else b[:57].rstrip() + "…" for b in bits]
                if bits:
                    lines.append(f"{dn}: " + "; ".join(bits))
        self.faith_info.configure(text="\n".join(lines))
        for i, v in enumerate(self.gift_vars):
            v.set(self.gift_shown.get(b.gifts[i], b.gifts[i]) if i < len(b.gifts) else "")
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
        probs = p.problems()
        worst = {}
        rank = {"error": 3, "warning": 2, "info": 1}
        for x in probs:
            if rank[x.kind] > rank.get(worst.get(x.level), 0):
                worst[x.level] = x.kind
        for lv in range(1, R.MAX_LEVEL + 1):
            cid, n = p.class_level_at(lv)
            lvd = b.levels[lv - 1]
            picks = [self.data.feat_name(fid) for fid in lvd["feats"].values()]
            nslots = len(p.slots_at(lv)) if cid is not None else 0
            feats = ", ".join(picks) + ("  " if picks else "") + ("· " * max(0, nslots - len(picks))).strip()
            mark = KIND_MARK.get(worst.get(lv), "✓" if cid is not None else "")
            tag = worst.get(lv, "empty" if cid is None else "")
            self.tree.item(str(lv), values=(lv, f"{self.data.classes[cid]['name']} {n}" if cid is not None else "—",
                                            p.bab(lv) if cid is not None else "",
                                            lvd.get("increase") or ("?" if lv in R.ABILITY_INCREASE_LEVELS and cid is not None else ""),
                                            feats, mark), tags=(tag,) if tag else ())
        split = p.classes_up_to(R.MAX_LEVEL)
        self.split_lbl.configure(text=" / ".join(f"{self.data.classes[c]['name']} {n}" for c, n in split.items()))
        # problems
        self.prob_tree.delete(*self.prob_tree.get_children())
        order = sorted(probs, key=lambda x: (-rank[x.kind], x.level))
        for i, x in enumerate(order):
            self.prob_tree.insert("", "end", iid=f"p{i}", values=(x.level, f"{KIND_MARK[x.kind]} {x.text}"), tags=(x.kind,))
        ne = sum(1 for x in probs if x.kind == "error")
        nw = sum(1 for x in probs if x.kind == "warning")
        self.nb.tab(0, text=f"Problems ({ne} ✗, {nw} !)" if probs else "Problems ✓")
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
        if hasattr(self, "buff_vars"):
            self._buffs_fill()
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


class Dialog(tk.Toplevel):
    def __init__(self, app, title, size):
        super().__init__(app.root)
        self.app = app
        self.title(title)
        self.configure(bg=PANEL)
        # over the main window, but never off its screen or under the taskbar
        w, h = (S(int(x)) for x in size.split("x"))
        r = app.root
        centre = (r.winfo_rootx() + r.winfo_width() // 2, r.winfo_rooty() + r.winfo_height() // 2)
        w, h, x, y = SC.fit(w, h, SC.area_at(r, *centre, SCALE), centre, SC.frame_size(SCALE))
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.transient(app.root)
        self.grab_set()
        self.bind("<Escape>", lambda e: self.destroy())

    def keep_at_bottom(self, *rows):
        """These rows (lowest first) always get their space: in a short window the rest shrinks, not the buttons."""
        for row in reversed(rows):
            first = next((x for x in self.pack_slaves() if x not in rows), None)
            row.pack_configure(side="bottom", **({"before": first} if first else {}))
        for low, above in zip(rows, rows[1:]):
            above.pack_configure(after=low)


class ShoppingList(Dialog):
    """The gear as a shopping list (shopping.py): what to craft, what to enchant onto what, motes and gold. Copy it or
    save it as a text file (user, 2026-12-10)."""

    def __init__(self, app):
        super().__init__(app, "Gear shopping list", "720x640")
        import shopping as SH
        p = R.Planner(app.data, app.build)
        last = p.last_level() or 1
        lv = app.num_mode if isinstance(getattr(app, "num_mode", None), int) and app.num_mode <= last else last
        self.list_text = SH.text(app.build, N.Geared(p, lv))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=10, pady=8)
        app.button(bar, "Copy", self.copy).pack(side="left")
        app.button(bar, "Save as…", self.save).pack(side="left", padx=6)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.msg = app.label(bar, "", DIM, app.small)
        self.msg.pack(side="left", padx=8)
        box = tk.Text(self, bg=BG, fg=TEXT, relief="flat", wrap="none", font=("Consolas", app.small[1]),
                      padx=10, pady=8)
        sb = ttk.Scrollbar(self, orient="vertical", command=box.yview)
        box.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        box.pack(fill="both", expand=True, padx=(10, 0), pady=(0, 10))
        box.insert("1.0", self.list_text)
        box.configure(state="disabled")

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.list_text)
        self.msg.configure(text="Copied: paste it into Discord, Notepad...")

    def save(self):
        safe = "".join(c for c in self.app.build.name if c not in '\\/:*?"<>|').strip() or "build"
        path = filedialog.asksaveasfilename(parent=self, initialdir=self.app.builds_dir(),
                                            initialfile=safe + " - shopping list.txt", defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.list_text + "\n")
            self.msg.configure(text="Saved: " + os.path.basename(path))


class ChoicePicker(Dialog):
    """Pick one value for build.overrides[key] (the first option clears it)."""

    def __init__(self, app, title, key, options):
        super().__init__(app, title, "380x150")
        self.key, self.options = key, options
        app.label(self, title, DIM).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.var = tk.StringVar(value=app.build.overrides.get(key) or options[0])
        ttk.Combobox(self, textvariable=self.var, state="readonly", width=22, height=14,
                     values=options).grid(row=0, column=1, padx=12, pady=12)
        ttk.Button(self, text="Save", command=self.save).grid(row=1, column=1, sticky="e", padx=12, pady=12)

    def save(self):
        v = self.var.get()
        if v == self.options[0]:
            self.app.build.overrides.pop(self.key, None)
        else:
            self.app.build.overrides[self.key] = v
        self.destroy()
        self.app.mark_dirty()


class BloodlinePicker(Dialog):
    """The Dragon Disciple's bloodline (-path): breath element and the immunity at 10, saved in the build."""

    def __init__(self, app):
        super().__init__(app, "Dragon bloodline", "380x150")
        cur = app.build.overrides.get("dd_bloodline")
        app.label(self, "Bloodline", DIM).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.var = tk.StringVar(value=f"{cur} ({R.RDD_BLOODLINES[cur]})" if cur else "")
        ttk.Combobox(self, textvariable=self.var, state="readonly", width=22, height=12,
                     values=[f"{k} ({v})" for k, v in R.RDD_BLOODLINES.items()]).grid(row=0, column=1, padx=12, pady=12)
        ttk.Button(self, text="Save", command=self.save).grid(row=1, column=1, sticky="e", padx=12, pady=12)

    def save(self):
        v = self.var.get().split(" (")[0]
        if v:
            self.app.build.overrides["dd_bloodline"] = v
        self.destroy()
        self.app.mark_dirty()


# what a skill does on Arelith beyond the sheet (the game's skill panels, double-clicked; user, 2026-11-26)
ARELITH_SKILL_USES = {
    "Bluff": "your disguise skill (Arelith's disguises are Bluff against Spot).",
    "Spot": "also your skill for breaking disguises.",
    "Lore": "also for using scrolls - Bardic Knowledge counts only half there (see Lore for scrolls in Numbers).",
    "Climb": "Arelith's climb checks add your Dex modifier too (and +1 per hit die with Winged Character).",
}


class SteedPicker(Dialog):
    """Correct Build Buddy's mount: the Summon Mount steed and the Special Steed (saved in the build)."""

    def __init__(self, app):
        import cavalier as CV
        super().__init__(app, "Your steed", "440x200")
        ov = app.build.overrides
        auto = "(Build Buddy's choice)"
        self.vars = {}
        for i, (key, label) in enumerate((("mount", "Summon Mount"), ("special_steed", "Special Steed"))):
            app.label(self, label, DIM).grid(row=i, column=0, sticky="w", padx=12, pady=10)
            v = tk.StringVar(value=ov.get(key) or auto)
            ttk.Combobox(self, textvariable=v, values=(auto,) + CV.ALL_MOUNTS, state="readonly", width=28,
                         height=26).grid(row=i, column=1, sticky="we", padx=12, pady=10)
            self.vars[key] = v
        app.label(self, "Mounts can be missing from the wiki: pick what the game gives you.", DIM).grid(
            row=2, column=0, columnspan=2, sticky="w", padx=12)
        ttk.Button(self, text="Save", command=self.save).grid(row=3, column=1, sticky="e", padx=12, pady=12)
        self.columnconfigure(1, weight=1)

    def save(self):
        for key, v in self.vars.items():
            val = v.get()
            if val.startswith("("):
                self.app.build.overrides.pop(key, None)
            else:
                self.app.build.overrides[key] = val
        self.destroy()
        self.app.mark_dirty()


class FeatPicker(Dialog):
    """Choose a feat for one slot: legal ones first, the rest with the reason they don't fit."""

    def __init__(self, app, level, key, kind, cid):
        what = "general" if kind == "general" else f"{app.data.classes[cid]['name']} bonus"
        super().__init__(app, f"Level {level}: {what} feat", "820x600")
        self.level, self.key, self.kind, self.cid = level, key, kind, cid
        self.p = R.Planner(app.data, app.build)
        self.owned = self.p.owned_for_pick(level, key)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=10, pady=10)
        app.label(top, "Search", DIM).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(side="left", fill="x", expand=True, padx=8, ipady=3)
        e.focus_set()
        self.show_all = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Show feats I can't take here", variable=self.show_all,
                        command=self.fill).pack(side="left")
        body = tk.PanedWindow(self, orient="horizontal", bg=PANEL, sashwidth=5, bd=0)
        body.pack(fill="both", expand=True, padx=10)
        lf = tk.Frame(body, bg=PANEL)
        self.lst = ttk.Treeview(lf, columns=("name",), show="headings", selectmode="browse")
        self.lst.heading("name", text="Feat")
        self.lst.tag_configure("bad", foreground=DIM)
        self.lst.tag_configure("warn", foreground=WARN)
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.lst.yview)
        self.lst.configure(yscrollcommand=sb.set)
        self.lst.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.detail = tk.Text(body, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.small)
        self.detail.tag_configure("bad", foreground=ERROR)
        self.detail.tag_configure("head", font=app.bold)
        body.add(lf, width=S(330))
        body.add(self.detail)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=10, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Take this feat", self.take).pack(side="right")
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        self.lst.bind("<<TreeviewSelect>>", self.show)
        self.lst.bind("<Double-1>", lambda e: self.take())
        self.q.trace_add("write", lambda *a: self.fill())
        # what fits the slot (before requirements), once
        self.candidates = []
        for f in app.data.feats.values():
            if (f["requires"].get("spell_level") or 0) >= 100:
                continue
            ok, why = self.p.slot_allows(kind, cid, f["id"], level)
            if not ok and kind == "general" and not f["all_classes"] and f["id"] not in app.data.feat_classes:
                continue        # never takeable by anyone (DM tools and the like)
            self.candidates.append((f, ok, why))
        self.fill()

    def reasons(self, f, ok, why):
        r = [] if ok else [why]
        r += self.p.check_feat(f["id"], self.level, self.owned)
        return r

    def fill(self):
        q = self.q.get().lower().strip()
        self.lst.delete(*self.lst.get_children())
        rows = []
        for f, ok, why in self.candidates:
            if q and q not in f["name"].lower():
                continue
            rs = self.reasons(f, ok, why)
            hard = [x for x in rs if not x.startswith("~")]
            if hard and not self.show_all.get():
                continue
            rows.append((bool(hard), f["name"], f, rs))
        for hard, name, f, rs in sorted(rows, key=lambda r: (r[0], r[1])):
            tag = "bad" if hard else ("warn" if rs else "")
            self.lst.insert("", "end", iid=str(f["id"]), values=(name,), tags=(tag,) if tag else ())
        cur = self.app.build.levels[self.level - 1]["feats"].get(self.key)
        if cur is not None and self.lst.exists(str(cur)):
            self.lst.selection_set(str(cur))
            self.lst.see(str(cur))

    def show(self, e=None):
        sel = self.lst.selection()
        if not sel:
            return
        f = self.app.data.feats[int(sel[0])]
        ok, why = self.p.slot_allows(self.kind, self.cid, f["id"], self.level)
        rs = self.reasons(f, ok, why)
        t = self.detail
        t.delete("1.0", "end")
        t.insert("end", f["name"] + "\n", "head")
        for r in rs:
            t.insert("end", ("! " + r[1:] if r.startswith("~") else "✗ " + r) + "\n", "bad")
        req = self.p.describe_requirements(f["id"])
        t.insert("end", "\nRequires: " + ("; ".join(req) if req else "nothing") + "\n\n")
        t.insert("end", f["description"])

    def take(self):
        sel = self.lst.selection()
        if not sel:
            return
        self.app.build.levels[self.level - 1]["feats"][self.key] = int(sel[0])
        self.destroy()
        self.app.mark_dirty()


class DeityPicker(Dialog):
    """Choose a deity: searchable, with the ones your build can follow first."""

    def __init__(self, app):
        super().__init__(app, "Choose a deity", "860x600")
        self.p = R.Planner(app.data, app.build)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=10, pady=10)
        app.label(top, "Search", DIM).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(side="left", fill="x", expand=True, padx=8, ipady=3)
        e.focus_set()
        self.only = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="Only ones this build can follow", variable=self.only,
                        command=self.fill).pack(side="left")
        body = tk.PanedWindow(self, orient="horizontal", bg=PANEL, sashwidth=5, bd=0)
        body.pack(fill="both", expand=True, padx=10)
        lf = tk.Frame(body, bg=PANEL)
        self.lst = ttk.Treeview(lf, columns=("name", "al", "race"), show="headings", selectmode="browse")
        for c, h, w in (("name", "Deity", 190), ("al", "Alignment", 70), ("race", "Race", 110)):
            self.lst.heading(c, text=h)
            self.lst.column(c, width=S(w), anchor="w")
        self.lst.tag_configure("bad", foreground=DIM)
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.lst.yview)
        self.lst.configure(yscrollcommand=sb.set)
        self.lst.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.detail = tk.Text(body, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.small)
        self.detail.tag_configure("bad", foreground=ERROR)
        self.detail.tag_configure("head", font=app.bold)
        body.add(lf, width=S(400))
        body.add(self.detail)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=10, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Choose this deity", self.take).pack(side="right")
        app.button(bot, "No deity", self.clear).pack(side="right", padx=8)
        app.button(bot, "Cancel", self.destroy).pack(side="right")
        self.lst.bind("<<TreeviewSelect>>", self.show)
        self.lst.bind("<Double-1>", lambda e: self.take())
        self.q.trace_add("write", lambda *a: self.fill())
        self.fill()

    def reasons(self, name):
        """What the faith checks would say with this deity."""
        old = self.app.build.deity
        self.app.build.deity = name
        try:
            return [x.text for x in self.p.faith_problems() if x.kind == "error" and x.where in ("deity", "domains")]
        finally:
            self.app.build.deity = old

    def fill(self):
        q = self.q.get().lower().strip()
        self.lst.delete(*self.lst.get_children())
        rows = []
        for name, dd in self.app.data.deities.items():
            if q and q not in name.lower() and q not in (dd.get("Aspect1", "") + dd.get("Aspect2", "")).lower():
                continue
            bad = bool(self.reasons(name))
            if bad and self.only.get():
                continue
            rows.append((bad, name, dd))
        for bad, name, dd in sorted(rows, key=lambda r: (r[0], r[1].lower())):
            self.lst.insert("", "end", iid=name, values=(name, dd.get("Alignment", ""), dd.get("Race", "")),
                            tags=("bad",) if bad else ())
        cur = self.app.build.deity
        if cur and self.lst.exists(cur):
            self.lst.selection_set(cur)
            self.lst.see(cur)

    def show(self, e=None):
        sel = self.lst.selection()
        if not sel:
            return
        dd = self.app.data.deities[sel[0]]
        t = self.detail
        t.delete("1.0", "end")
        t.insert("end", dd["Name"] + "\n", "head")
        for r in self.reasons(dd["Name"]):
            t.insert("end", "✗ " + r + "\n", "bad")
        t.insert("end", f"\nAlignment: {dd.get('Alignment', '?')}\nClerics may be: {dd.get('ClericAlign', '?')}\n"
                        f"Aspects: {dd.get('Aspect1', '')}, {dd.get('Aspect2', '')}\nRace: {dd.get('Race', '')}\n"
                        f"Banned domains: {', '.join(dd.get('BannedDomains') or []) or 'none'}\n"
                        f"Shadow Weave: {'yes' if dd.get('ShadowMagic') else 'no'}\n\n")
        t.insert("end", "\n".join(dd.get("Portfolio") or []))

    def take(self):
        sel = self.lst.selection()
        if not sel:
            return
        self.app.build.deity = sel[0]
        self.destroy()
        self.app.mark_dirty()

    def clear(self):
        self.app.build.deity = None
        self.destroy()
        self.app.mark_dirty()


_RECIPES = []


def gear_recipes():
    """The gear recipes copied from Arelith Buddy (tools\\recipe_data.py), loaded once."""
    if not _RECIPES:
        try:
            with open(os.path.join(R.DATA, "recipes.json"), encoding="utf-8") as f:
                _RECIPES.extend(json.load(f)["recipes"])
        except (OSError, ValueError):
            pass
    return _RECIPES


class Enchanter(Dialog):
    """Dweomercraft an item (wiki Dweomercraft page): pick aspects within the item's free motes, see the gold, and
    imbue them - the lines are added to the item's text, so Numbers and the Overview read them like any property."""

    def __init__(self, app, slot):
        super().__init__(app, f"Enchant: {slot}", "760x660")
        import enchant as EN
        self.EN, self.slot = EN, slot
        app._gear_save()
        p = R.Planner(app.data, app.build)
        self.level = p.last_level() or 1
        self.nums = N.Numbers(p, self.level)
        self.tier, self.kind, self.tier_parts = EN.tier(self.nums)
        d = app.build.gear.get(slot, {})
        self.base_text = d.get("text", "")
        self.added = [a for a in d.get("added", []) if a.strip() in [l.strip() for l in self.base_text.splitlines()]]
        self.item = G.Item(slot, self.base_text, d.get("name", ""), d.get("base"))
        self.weapon = G.weapons().get(self.item.base) if slot in ("Main hand", "Off hand") and self.item.base else None
        self.prepared = []          # [(label, aspect, choice, motes, line)]
        import assembly as AT
        self.stacks = AT.applies(slot, self.item.base)      # ammunition and thrown weapons: gold for each one
        self.stack = tk.StringVar(value="1" if not self.stacks else "500" if slot == "Ammo" else "50")
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=12, pady=(10, 4))
        app.label(top, f"{self.item.name or slot}", ACCENT, app.bold).pack(anchor="w")
        why = ", ".join(f"{w}: {v} tier{'s' if v > 1 else ''}" for w, v in self.tier_parts)
        app.label(top, (f"Your Dweomercraft tier: {self.tier} ({self.kind}: {why})" if self.tier else
                        "Your Dweomercraft tier: 0 (caster levels, crafting feats or 10 Craft Mastery hard ranks give one)")
                  + f" - at level {self.level}", DIM, app.small, justify="left", wraplength=S(720)).pack(anchor="w")
        # someone else can do the enchanting: their level, tier and rune languages count (saved with the build)
        c = app.build.overrides.get("crafter") or {}
        self.other = tk.BooleanVar(value=bool(c.get("on")))
        self.c_level, self.c_tier = tk.StringVar(value=str(c.get("level", 30))), tk.StringVar(value=str(c.get("tier", 3)))
        self.c_improved = tk.BooleanVar(value=bool(c.get("improved")))
        ttk.Checkbutton(top, text="Someone else enchants it", variable=self.other,
                        command=self._crafter_changed).pack(anchor="w")
        self.c_box = tk.Frame(top, bg=PANEL)            # shown when it's ticked (c_row inside it)
        self.c_box.pack(fill="x")
        tk.Frame(self.c_box, bg=PANEL, height=1).pack()      # or it keeps its height once its rows are hidden
        self.c_row = tk.Frame(self.c_box, bg=PANEL)
        app.label(self.c_row, "Their level", DIM, app.small).pack(side="left")
        tk.Spinbox(self.c_row, from_=1, to=30, textvariable=self.c_level, width=4, bg=BG, fg=TEXT, relief="flat",
                   buttonbackground=HOVER_BG, insertbackground=TEXT, font=app.small).pack(side="left", padx=(6, 12))
        app.label(self.c_row, "Dweomercraft tier", DIM, app.small).pack(side="left")
        ccb = ttk.Combobox(self.c_row, textvariable=self.c_tier, values=["0", "1", "2", "3"], state="readonly", width=3)
        ccb.pack(side="left", padx=(6, 12))
        ccb.bind("<<ComboboxSelected>>", lambda e: self._crafter_changed())
        ttk.Checkbutton(self.c_row, text="Improved Dweomercrafting (reads every rune)", variable=self.c_improved,
                        command=self._crafter_changed).pack(side="left")
        self.c_level.trace_add("write", lambda *a: self._crafter_changed())
        self.c_note = app.label(self.c_box, "", WARN, app.small)
        self.cap_lbl = app.label(top, "", TEXT, app.small, justify="left", wraplength=S(720))
        self.cap_lbl.pack(anchor="w", pady=(4, 0))
        self.hint_lbl = app.label(top, "", WARN, app.small, justify="left", wraplength=S(720))
        self.hint_lbl.pack(anchor="w")
        # rune
        rt, nat = EN.rune(self.item)
        rf = tk.Frame(self, bg=PANEL)
        rf.pack(fill="x", padx=12, pady=4)
        self.rune = tk.StringVar(value="")
        self.script = EN.script(self.item) if rt else ""
        self.knows = tk.BooleanVar(value=self.script in self._scripts())
        self.rune_box = tk.Frame(self, bg=PANEL)        # the rune language tick box and the level warning
        self.rune_box.pack(fill="x", padx=12)
        self.know_box = tk.Frame(self.rune_box, bg=PANEL)
        self.know_box.pack(fill="x")
        tk.Frame(self.know_box, bg=PANEL, height=1).pack()      # or it keeps its height once its rows are hidden
        self.know_row = tk.Frame(self.know_box, bg=PANEL)
        self.ilr_lbl = app.label(self.rune_box, "", WARN, app.small, justify="left", wraplength=S(720))
        if rt:
            kind = ("naturally runic" if nat else "crafted") + (f", {self.script}" if self.script else "")
            app.label(rf, f"Rune: Tier {rt} ({kind})", DIM, app.small).pack(side="left")
            if not EN.reads(self.script):
                langs = ", ".join(EN.data()["runic_scripts"][self.script])
                self.know_cb = ttk.Checkbutton(self.know_row, variable=self.knows, command=self._script_known)
                self.know_cb.pack(anchor="w")
                app.label(self.know_row, f"Without one, the rune gives no motes. Any of: {langs}.", DIM, app.small,
                          justify="left", wraplength=S(720)).pack(anchor="w")
        else:
            app.label(rf, "Add a crafted rune", DIM, app.small).pack(side="left")
            # "Tier 2: Greater rune ..." (what players call them; the wiki's Flickering): Tier N stays first
            runes = ["(none)"] + [f"Tier {t}: {EN.RUNE_GRADES[int(t)]} rune: +{v['crafted']} motes, needs level "
                                  f"{v['ilr']}" for t, v in EN.data()["mote_cap"]["rune"].items()]
            cb = ttk.Combobox(rf, textvariable=self.rune, values=runes, state="readonly", width=44)
            kind = EN.rune_kind(self.slot, self.item.base)
            app.label(rf, f"({'a ' + kind + ' Rune' if kind else 'Woven, Forged, Etched, Blade or Bejeweled'})",
                      DIM, app.small).pack(side="right")
            cb.pack(side="left", padx=8)
            self.rune.set(runes[0])
            cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        if self.stacks:
            sf = tk.Frame(self, bg=PANEL)
            sf.pack(fill="x", padx=12, pady=4)
            app.label(sf, "How many in the stack", DIM, app.small).pack(side="left")
            tk.Spinbox(sf, from_=1, to=9999, textvariable=self.stack, width=6, bg=BG, fg=TEXT, relief="flat",
                       buttonbackground=HOVER_BG, insertbackground=TEXT, font=app.small).pack(side="left", padx=8)
            app.label(sf, "The basin charges the gold for every one of them.", WARN, app.small).pack(side="left")
            self.stack.trace_add("write", lambda *a: self.refresh())
        # picker
        pf = tk.Frame(self, bg=PANEL)
        pf.pack(fill="x", padx=12, pady=4)
        self.aspects = EN.aspects(slot, self.weapon)
        self.asp = tk.StringVar()
        self.choice = tk.StringVar()
        app.label(pf, "Aspect", DIM, app.small).grid(row=0, column=0, sticky="w")
        acb = ttk.Combobox(pf, textvariable=self.asp, state="readonly", width=34, height=26,
                           values=[f"{lbl}  ({EN.aspect_motes(a, self.weapon)} motes)" for lbl, a in self.aspects])
        acb.grid(row=0, column=1, sticky="w", padx=8, pady=2)
        acb.bind("<<ComboboxSelected>>", lambda e: self._aspect_changed())
        app.label(pf, "Which", DIM, app.small).grid(row=1, column=0, sticky="w")
        self.ccb = ttk.Combobox(pf, textvariable=self.choice, state="readonly", width=34, height=26)
        self.ccb.grid(row=1, column=1, sticky="w", padx=8, pady=2)
        self.ccb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        app.button(pf, "Add to the list", self.add).grid(row=0, column=2, rowspan=2, padx=8)
        self.note = app.label(self, "", DIM, app.small, justify="left", wraplength=S(720))
        self.note.pack(anchor="w", padx=12)
        # prepared list
        lf = tk.Frame(self, bg=PANEL)
        lf.pack(fill="both", expand=True, padx=12, pady=6)
        self.lst = ttk.Treeview(lf, columns=("aspect", "motes", "gold"), show="headings", height=4, selectmode="browse")
        for c, h, w in (("aspect", "Prepared aspects", 420), ("motes", "Motes", 70), ("gold", "Gold", 100)):
            self.lst.heading(c, text=h)
            self.lst.column(c, width=S(w), anchor="w" if c == "aspect" else "e")
        self.lst.pack(fill="both", expand=True)
        self.tot_lbl = app.label(self, "", TEXT, app.bold)
        self.tot_lbl.pack(anchor="w", padx=12)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=12, pady=10)
        self.keep_at_bottom(bot, self.tot_lbl)
        app.button(bot, "Close", self.destroy).pack(side="right")
        self.imbue_btn = app.button(bot, "Imbue Dweomers", self.imbue)
        self.imbue_btn.pack(side="right", padx=8)
        app.button(bot, "Remove", self.remove).pack(side="left")
        app.label(bot, "Imbue adds the lines to the item's text; edit or delete them there like any other.", DIM,
                  app.small).pack(side="left", padx=8)
        if self.aspects:
            acb.current(0)
            self._aspect_changed()
        self.refresh()

    def _scripts(self):
        """The rune scripts whoever enchants it can read (saved with the build: yours, and the other crafter's)."""
        ov = self.app.build.overrides
        return list(((ov.get("crafter") or {}).get("scripts") if self.other.get() else ov.get("rune_scripts")) or [])

    def _script_known(self):
        known = [s for s in self._scripts() if s != self.script] + ([self.script] if self.knows.get() else [])
        ov = self.app.build.overrides
        if self.other.get():
            ov["crafter"] = dict(ov.get("crafter") or {}, scripts=known)
        elif known:
            ov["rune_scripts"] = known
        else:
            ov.pop("rune_scripts", None)
        self.app.mark_dirty(refresh=False)
        self.refresh()

    def _crafter(self):
        """(level, tier, feats) of whoever enchants it."""
        if not self.other.get():
            return self.level, self.tier, self.nums.feats
        n = self.c_level.get().strip()
        lv = min(30, max(1, int(n))) if n.isdigit() else 1
        return lv, min(int(self.c_tier.get()), self.EN.tier_cap(lv)), {"Improved Dweomercrafting"} if self.c_improved.get() else set()

    def _crafter_changed(self):
        if self.c_level.get().strip().isdigit():        # not while the level is being retyped
            old = self.app.build.overrides.get("crafter")
            new = dict(old or {}, on=self.other.get(), level=min(30, max(1, int(self.c_level.get()))),
                       tier=int(self.c_tier.get()), improved=self.c_improved.get())
            if new != old:
                self.app.build.overrides["crafter"] = new
                self.app.mark_dirty(refresh=False)
        self.knows.set(self.script in self._scripts())
        self.refresh()

    def _draw_crafter(self):
        """Show the rows that fit who's enchanting, and warn about a rune this build's character can't wear yet."""
        lv, tier_n, feats = self._crafter()
        if self.other.get():
            self.c_row.pack(anchor="w", padx=(16, 0))
        else:
            self.c_row.pack_forget()
        low = self.other.get() and tier_n < int(self.c_tier.get())
        self.c_note.configure(text=f"At level {lv} the highest tier is {tier_n}, so that's what counts." if low else "")
        if low:
            self.c_note.pack(anchor="w", padx=(16, 0))
        else:
            self.c_note.pack_forget()
        if self.script and not self.EN.reads(self.script, feats):
            self.know_cb.configure(text=f"{'The crafter' if self.other.get() else 'My character'} knows a {self.script} language")
            self.know_row.pack(fill="x")
        else:
            self.know_row.pack_forget()
        rt, nat = self.EN.rune(self._cap()[1])
        need = self.EN.rune_level(rt, nat)
        if need > self.level:
            self.ilr_lbl.configure(text=f"A crafted Tier {rt} rune makes the item need level {need}, and your build is level "
                                        f"{self.level}. You can still add it, but your character can't use the item until then.")
            self.ilr_lbl.pack(anchor="w")
        else:
            self.ilr_lbl.pack_forget()

    def _base(self):
        """The item's text as it'll be, without the lines the prepared aspects replace."""
        text = self.base_text
        for p in self.prepared:
            gone = self.EN.replaced(text, p[1], p[2], self.slot)
            text = "\n".join(l for l in text.splitlines() if l not in gone)
        return text

    def _added(self):
        kept = [l.strip() for l in self._base().splitlines()]
        return [a for a in self.added if a.strip() in kept]

    def _cap(self):
        EN = self.EN
        it = G.Item(self.slot, self._base(), self.item.name, self.item.base)
        r = self.rune.get()
        if r and r != "(none)":
            t = r.split()[1].rstrip(":")
            it = G.Item(self.slot, self._base() + f"\nTier {t} Rune (crafted, Thorass)", self.item.name, self.item.base)
        lv, tier_n, _ = self._crafter()
        return EN.capacity(lv, tier_n, it, self.weapon, self._added(), self._reads()), it

    def _reads(self):
        return self.EN.reads(self.script, self._crafter()[2], [self.script] if self.knows.get() else [])

    def _current(self):
        i = next((n for n, (lbl, a) in enumerate(self.aspects) if self.asp.get().startswith(lbl + "  (")), None)
        return self.aspects[i] if i is not None else (None, None)

    def _aspect_changed(self):
        lbl, a = self._current()
        ch = self.EN.choices(a, self.nums) if a else []
        self.ccb.configure(values=ch, state="readonly" if ch else "disabled")
        self.choice.set(ch[0] if ch else "")
        self.refresh()

    def _with_prepared(self):
        text = self._base() + "".join("\n" + p[4] for p in self.prepared)
        return G.Item(self.slot, text, self.item.name, self.item.base)

    def add(self):
        lbl, a = self._current()
        if not a:
            return
        choice = self.choice.get()
        why = self.EN.clash(self._with_prepared(), a, choice)
        if why:
            self.note.configure(text="Can't add: " + why + ".", fg=ERROR)
            return
        key = self.EN.replace_key(a, choice)
        if key and any(self.EN.replace_key(p[1], p[2]) == key for p in self.prepared):
            self.note.configure(text="Can't add: only one of these fits on an item, and it's already on the list.", fg=ERROR)
            return
        line = self.EN.aspect_line(a, choice, self.slot)
        gone = self.EN.replaced(self.base_text, a, choice, self.slot)
        if line in [l.strip() for l in gone]:
            self.note.configure(text="Can't add: the item already has exactly this.", fg=ERROR)
            return
        self.prepared.append((lbl + (f" - {choice}" if choice else ""), a, choice, self.EN.aspect_motes(a, self.weapon), line))
        self.refresh()
        if gone:
            self.note.configure(text="This replaces what the item has, even if that's better: " +
                                "; ".join(l.strip() for l in gone) +
                                ("." if a["group"] in self.EN.REPLACE_TESTED else " (not tested in game for this property)."),
                                fg=WARN)

    def remove(self):
        sel = self.lst.selection()
        if sel:
            del self.prepared[int(sel[0])]
            self.refresh()

    def _stack(self):
        n = self.stack.get().strip()
        return max(1, int(n)) if self.stacks and n.isdigit() else 1

    def refresh(self):
        EN = self.EN
        self._draw_crafter()
        cap, _ = self._cap()
        used_lines = ", ".join(f"{w}: {v}" for w, v in cap["parts"]) or "nothing"
        self.cap_lbl.configure(text=f"Cap: level {cap['level']} + tier {cap['tier']}" +
                               (f" + moteful {cap['moteful']}" if cap["moteful"] else "") +
                               f", built in {cap['native']}" + (f", you added {cap['added']}" if cap["added"] else "") +
                               f" ({used_lines})" +
                               (f"; rune +{cap['rune']} on top" if cap["rune"] else "") + f"  ->  free: {cap['free']}")
        # built in and added properties cost the same. It only matters which is which on a naturally runic item past its
        # cap: the part before the rune stops at 0 for what it came with, but what you added comes off the rune's motes
        self.hint_lbl.configure(text="Already enchanted this item in game? It's naturally runic and over its cap, so what "
                                     "you added counts differently from what it came with, and the free motes can be "
                                     "wrong. Delete the lines you added from the item's text, then add them here."
                                if cap["floored"] else "")
        for r in self.lst.get_children():
            self.lst.delete(r)
        # the gold goes by the motes before anything is replaced (the basin, user 2026-11-29: a dagger with 18 motes,
        # AB +2 -> +1: 8,278 for motes 19-22)
        run = EN.capacity(*self._crafter()[:2], self.item, self.weapon, self.added)["used"]
        total_m = total_g = 0
        for i, (lbl, a, ch, m, line) in enumerate(self.prepared):
            g = EN.gold(run, m, self._stack()) if m else \
                (300 * self._stack() if len(self.prepared) == 1 and a["group"] == "Light" else 0)
            run += m
            total_m += m
            total_g += g
            self.lst.insert("", "end", iid=str(i), values=(f"{lbl}   ->  {line}", m, f"{g:,}"))
        over = total_m > max(0, cap["free"])    # the cap can be below 0 (the basin shows it too): a rune can still go on
        room = f" of {cap['free']} free motes" if cap["free"] >= 0 else f" motes (the item is {-cap['free']} over its cap)"
        self.tot_lbl.configure(text=f"Prepared: {total_m}{room}, {total_g:,} gold" +
                               (f" for {self._stack():,}" if self.stacks else "") +
                               ("  - too many motes for this item" if over else ""), fg=ERROR if over else TEXT)
        self.imbue_btn.configure(state="disabled" if over or not self.prepared and not self._rune_added() else "normal")
        lbl, a = self._current()
        if a is not None:
            n = a.get("note", "") if a else ""
            self.note.configure(text=(f"{lbl}: {n}" if n else ""), fg=DIM)

    def _rune_added(self):
        r = self.rune.get()
        return bool(r and r != "(none)")

    def imbue(self):
        if sum(p[3] for p in self.prepared) > max(0, self._cap()[0]["free"]):
            return
        lines = [p[4] for p in self.prepared]
        if self._rune_added():
            t = self.rune.get().split()[1].rstrip(":")
            lines.insert(0, f"Tier {t} Rune (crafted, Thorass)")
        d = self.app.build.gear.setdefault(self.slot, {})
        d["text"] = (self._base().rstrip() + "\n" + "\n".join(lines)).strip()
        d["added"] = self._added() + [l for l in lines if not l.startswith("Tier ")]     # what you imbued (the cap)
        self.app.mark_dirty()
        self.app._gear_show()
        self.destroy()


class AssemblyTemplate(Dialog):
    """Ammunition and thrown weapons: what an Assembly Template puts on them (assembly.py). Applying it again swaps the
    template's lines; the item's own stay. The basin is one button away."""

    def __init__(self, app, slot):
        super().__init__(app, f"Assembly Template: {slot}", "760x600")
        import assembly as AT
        self.AT, self.slot = AT, slot
        app._gear_save()
        d = app.build.gear.get(slot, {})
        saved = d.get("template") or {}
        self.own = AT.without(d.get("text", ""), saved.get("lines", []))
        p = R.Planner(app.data, app.build)
        self.classes = N.Numbers(p, p.last_level() or 1).classes
        main = G.Gear(app.data, app.build.gear).weapon("Main hand")
        self.base = d.get("base") or (G.ammo_for(main["name"]) if slot == "Ammo" and main else None)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=12, pady=(10, 4))
        app.label(top, d.get("name") or self.base or slot, ACCENT, app.bold).pack(anchor="w")
        app.label(top, "Essences and weapon spells stored on a template, put on a bundle of ammunition or thrown "
                       "weapons. From the wiki, partly tested in game.", DIM, app.small, justify="left",
                  wraplength=S(720)).pack(anchor="w")
        names = [t["name"] for t in AT.data()["templates"]]
        self.tpl = tk.StringVar(value=saved.get("name") if saved.get("name") in names else "Stable")
        self.lv = tk.StringVar(value=str(saved.get("level") or p.last_level() or 1))
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=12, pady=4)
        app.label(row, "Template", DIM, app.small).pack(side="left")
        cb = ttk.Combobox(row, textvariable=self.tpl, values=names, state="readonly", width=12)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self._slots([v.get() for v in self.vars]))
        app.label(row, "Caster's character level", DIM, app.small).pack(side="left", padx=(12, 0))
        tk.Spinbox(row, from_=1, to=30, textvariable=self.lv, width=4, bg=BG, fg=TEXT, relief="flat",
                   buttonbackground=HOVER_BG, insertbackground=TEXT, font=app.small).pack(side="left", padx=8)
        app.label(row, "(a wand's or scroll's caster level, if it's higher)", DIM, app.small).pack(side="left")
        self.info = app.label(self, "", DIM, app.small, justify="left", wraplength=S(720))
        self.info.pack(anchor="w", padx=12)
        self.slot_frame = tk.Frame(self, bg=PANEL)
        self.slot_frame.pack(fill="x", padx=12, pady=4)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(side="bottom", fill="x", padx=12, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Close", self.destroy).pack(side="right")
        self.apply_btn = app.button(bot, "Put it on the item", self.apply)
        self.apply_btn.pack(side="right", padx=8)
        app.button(bot, "Use the basin instead…", self.basin).pack(side="left")
        self.out = tk.Text(self, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.small, height=12, padx=8, pady=6)
        self.out.pack(fill="both", expand=True, padx=12, pady=6)
        for tag, col in (("warn", WARN), ("bad", ERROR), ("dim", DIM)):
            self.out.tag_configure(tag, foreground=col)
        self.out.tag_configure("head", font=app.bold)
        self.vars = []
        self._slots(saved.get("slots", []))
        self.lv.trace_add("write", lambda *a: self.refresh())

    def _slots(self, old):
        """The template's slots, keeping what was picked where it still fits."""
        for w in self.slot_frame.winfo_children():
            w.destroy()
        self.vars = []
        old = [o for o in old if o != self.AT.EMPTY]
        for i, kind in enumerate(self.AT.slot_kinds(self.tpl.get())):
            opts = self.AT.options(kind)
            keep = next((o for o in old if o in opts), self.AT.EMPTY)
            if keep in old:
                old.remove(keep)
            v = tk.StringVar(value=keep)
            self.app.label(self.slot_frame, f"{kind} slot", DIM, self.app.small).grid(row=i, column=0, sticky="w")
            cb = ttk.Combobox(self.slot_frame, textvariable=v, values=opts, state="readonly", width=40, height=24)
            cb.grid(row=i, column=1, sticky="w", padx=8, pady=2)
            cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
            self.vars.append(v)
        self.refresh()

    def _level(self):
        n = self.lv.get().strip()
        return min(30, max(1, int(n))) if n.isdigit() else 1

    def refresh(self):
        AT, picks = self.AT, [v.get() for v in self.vars]
        t = AT.template(self.tpl.get())
        self.info.configure(text=f"Crafting DC {t['dc']}. Condition: {t['condition']}. {AT.data()['use']}")
        self.lines, notes = AT.result(picks, self._level(), self.base, self.own) if self.base else ([], [])
        bad = AT.problems(picks, self.base, self._level()) if self.base else \
            ["Pick Arrow, Bolt or Bullet for this slot first (or put a bow, crossbow or sling in the main hand)"]
        o = self.out
        o.configure(state="normal")
        o.delete("1.0", "end")
        for b in bad:
            o.insert("end", b + ".\n", "bad")
        o.insert("end", "Added to the item\n", "head")
        o.insert("end", "\n".join(self.lines) + "\n" if self.lines else "Nothing\n", "" if self.lines else "dim")
        for n in notes:
            o.insert("end", n + ".\n", "warn")
        for text, warn in AT.sources(picks, self.classes):
            o.insert("end", text + ".\n", "warn" if warn else "dim")
        o.configure(state="disabled")
        self.apply_btn.configure(state="disabled" if bad else "normal")

    def apply(self):
        d = self.app.build.gear.setdefault(self.slot, {})
        d["text"] = "\n".join(x for x in [self.own] + self.lines if x)
        d["base"] = self.base
        if self.lines:
            d["template"] = {"name": self.tpl.get(), "level": self._level(), "slots": [v.get() for v in self.vars],
                             "lines": list(self.lines)}
        else:
            d.pop("template", None)
        self.app.mark_dirty()
        self.app._gear_show()
        self.destroy()

    def basin(self):
        self.destroy()
        Enchanter(self.app, self.slot)


class RecipePicker(Dialog):
    """Pick an item for a gear slot from the Arelith wiki's recipes (as Arelith Buddy has them): its name, type and
    properties fill the slot, ready to tweak (add Dweomercraft properties, a custom enchantment...)."""

    def __init__(self, app, slot):
        super().__init__(app, f"Recipes for {slot}", "900x600")
        self.slot = slot
        self.all = [r for r in gear_recipes() if slot in r.get("slots", [])]
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=10, pady=10)
        app.label(top, "Search", DIM).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(side="left", fill="x", expand=True, padx=8, ipady=3)
        e.focus_set()
        app.label(top, "Type", DIM).pack(side="left")
        self.type = tk.StringVar(value="All")
        types = ["All"] + sorted({r["type"] for r in self.all})
        cb = ttk.Combobox(top, textvariable=self.type, values=types, state="readonly", width=22, height=25)
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda ev: self.fill())
        self.magic = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="Only with properties", variable=self.magic, command=self.fill).pack(side="left")
        body = tk.PanedWindow(self, orient="horizontal", bg=PANEL, sashwidth=5, bd=0)
        body.pack(fill="both", expand=True, padx=10)
        lf = tk.Frame(body, bg=PANEL)
        self.lst = ttk.Treeview(lf, columns=("name", "type", "lv"), show="headings", selectmode="browse")
        for c, h, w in (("name", "Item", 250), ("type", "Type", 130), ("lv", "Level", 50)):
            self.lst.heading(c, text=h)
            self.lst.column(c, width=S(w), anchor="w" if c != "lv" else "center")
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.lst.yview)
        self.lst.configure(yscrollcommand=sb.set)
        self.lst.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.detail = tk.Text(body, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.small)
        self.detail.tag_configure("head", font=app.bold)
        body.add(lf, width=S(470))
        body.add(self.detail)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=10, pady=10)
        self.keep_at_bottom(bot)
        app.label(bot, f"{len(self.all)} recipes fit this slot (Arelith wiki, via Arelith Buddy's crafting data).",
                  DIM, app.small).pack(side="left")
        app.button(bot, "Use this item", self.take).pack(side="right")
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        self.lst.bind("<<TreeviewSelect>>", self.show)
        self.lst.bind("<Double-1>", lambda ev: self.take())
        self.q.trace_add("write", lambda *a: self.fill())
        self.fill()

    def fill(self):
        q = self.q.get().lower().strip()
        t = self.type.get()
        self.lst.delete(*self.lst.get_children())
        self.shown = {}
        for i, r in enumerate(self.all):
            if t != "All" and r["type"] != t:
                continue
            if self.magic.get() and not r.get("pr"):
                continue
            if q and q not in (r["n"] + " " + r.get("pr", "")).lower():
                continue
            iid = str(i)
            self.shown[iid] = r
            self.lst.insert("", "end", iid=iid, values=(r["n"], r["type"], r.get("lv") or ""))

    def show(self, e=None):
        sel = self.lst.selection()
        if not sel:
            return
        r = self.shown[sel[0]]
        t = self.detail
        t.delete("1.0", "end")
        t.insert("end", r["n"] + "\n", "head")
        base = r.get("base")
        t.insert("end", f"{r['type']}" + (f"  (base AC {base})" if r.get("group") == "Armour" and base is not None else "")
                 + (f"  ·  {r['craft']}" if r.get("craft") else "") + (f"  ·  level {r['lv']}" if r.get("lv") else "") + "\n\n")
        t.insert("end", "\n".join(x.strip() for x in (r.get("pr") or "No properties (a mundane item).").split(";")))
        it = G.Item(self.slot, (r.get("pr") or "").replace(";", "\n"), r["n"], base)
        if it.unread:
            t.insert("end", "\n\nBuild Buddy doesn't understand: " + "; ".join(it.unread))

    def take(self):
        sel = self.lst.selection()
        if not sel:
            return
        r = self.shown[sel[0]]
        d = {"name": r["n"], "text": "\n".join(x.strip() for x in (r.get("pr") or "").split(";") if x.strip())}
        if r.get("base") is not None:
            d["base"] = r["base"]
        self.app.build.gear[self.slot] = d
        self.destroy()
        self.app._gear_show()
        self.app.mark_dirty()


class CustomBuff(Dialog):
    """Add or edit a custom buff: a name and its effects, written like item properties."""

    def __init__(self, app, index):
        super().__init__(app, "Custom buff", "560x420")
        self.index = index
        entry = (app.build.buffs.get("custom") or [])[index] if index is not None else {"name": "", "text": "", "on": True}
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=10, pady=(10, 4))
        app.label(row, "Name", DIM).pack(side="left")
        self.name = tk.StringVar(value=entry.get("name", ""))
        tk.Entry(row, textvariable=self.name, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat",
                 font=app.font).pack(side="left", fill="x", expand=True, padx=8, ipady=2)
        app.label(self, "Effects, one per line (e.g. +2 Attack Bonus / +4 dodge AC / Str +4 / Damage Bonus: +2 Fire)",
                  DIM, app.small).pack(anchor="w", padx=10)
        self.text = tk.Text(self, height=10, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="word",
                            font=app.small)
        self.text.pack(fill="both", expand=True, padx=10, pady=4)
        self.text.insert("1.0", entry.get("text", ""))
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill="x", padx=10)
        self.read = app.reading_box(box, height=6)
        self.text.bind("<KeyRelease>", lambda e: self.preview())
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=10, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Save", self.save).pack(side="right")
        app.button(bot, "Add property…", lambda: AddProperty(app, self.text, self.preview, lambda: "Buff",
                                                              buff=True)).pack(side="left", padx=(0, 6))
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        if index is not None:
            app.button(bot, "Remove", self.remove).pack(side="left")
        self.preview()

    def preview(self):
        rows = []
        for line in self.text.get("1.0", "end-1c").splitlines():
            if line.strip():
                it = BF.custom_item({"name": "", "text": line})
                summ = self.app._custom_summary(it)
                words_only = bool(it.properties) and summ == ", ".join(f"'{x}' (no numbers)" for x in it.properties)
                rows.append((line.strip(), None if it.unread else (summ or "fine (nothing to add up)"),
                             "text" if words_only and not it.unread else ""))
        self.app.show_readings(self.read, rows)

    def save(self):
        cl = self.app.build.buffs.setdefault("custom", [])
        entry = {"name": self.name.get().strip() or "Custom buff", "text": self.text.get("1.0", "end-1c").strip(), "on": True}
        if self.index is None:
            cl.append(entry)
        else:
            entry["on"] = cl[self.index].get("on", True)
            cl[self.index] = entry
        self.destroy()
        self.app.mark_dirty()

    def remove(self):
        del self.app.build.buffs.setdefault("custom", [])[self.index]
        self.destroy()
        self.app.mark_dirty()


class AddProperty(Dialog):
    """Pick a property from Build Buddy's own lists; it's written into the text in the wording it reads."""

    def __init__(self, app, text, changed, slot, buff=False):
        super().__init__(app, "Add property", "560x270")
        self.app, self.target, self.changed, self.slot, self.buff = app, text, changed, slot, buff
        f = tk.Frame(self, bg=PANEL)
        f.pack(fill="x", padx=12, pady=(12, 4))
        kinds = list(G.PROPERTY_KINDS)
        if buff:                                # weapon-only kinds make no sense on a buff
            kinds = [k for k in kinds if k not in ("Keen", "Massive criticals", "Mighty (bows, slings)",
                                                   "Sure Striking (beats DR)", "Bonus feat")]
        self.kind, self.detail, self.amount, self.vs = (tk.StringVar() for _ in range(4))
        rows = (("Kind", self.kind, kinds, 26), ("Which", self.detail, [], 30), ("Amount", self.amount, [], 8),
                ("Only vs", self.vs, ("",) + G.VS_TARGETS, 18))
        self.boxes = {}
        for i, (lbl, var, vals, w) in enumerate(rows):
            app.label(f, lbl, DIM, app.small).grid(row=i, column=0, sticky="w", pady=3)
            cb = ttk.Combobox(f, textvariable=var, values=vals, width=w, height=20,
                              state="readonly" if lbl != "Which" else "normal")
            cb.grid(row=i, column=1, sticky="w", pady=3, padx=8)
            cb.bind("<<ComboboxSelected>>", lambda e: self.update())
            self.boxes[lbl] = cb
        self.boxes["Which"].bind("<KeyRelease>", lambda e: self._filter())
        self.hint = app.label(f, "", DIM, app.small)
        self.hint.grid(row=1, column=2, sticky="w")
        self.vs_note = app.label(f, "(blank = always)", DIM, app.small)
        self.vs_note.grid(row=3, column=2, sticky="w")
        self.line = app.label(self, "", TEXT, app.bold, justify="left", wraplength=S(520))
        self.line.pack(anchor="w", padx=12, pady=(10, 2))
        self.read = app.label(self, "", DIM, app.small, justify="left", wraplength=S(520))
        self.read.pack(anchor="w", padx=12)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", side="bottom", padx=12, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Close", self.destroy).pack(side="right")
        self.add_btn = app.button(bot, "Add", self.add)
        self.add_btn.pack(side="right", padx=8)
        app.label(bot, "Add puts the line at the end of the text; add as many as you like.", DIM, app.small).pack(side="left")
        self.kind.set(kinds[0])
        self.update(kind_changed=True)

    def _filter(self):
        """Typing in 'Which' narrows the list (feats, skills)."""
        q = self.detail.get().lower()
        allv = G.property_details(self.kind.get())
        self.boxes["Which"].configure(values=[v for v in allv if q in v.lower()] or allv)
        self._show()

    def update(self, kind_changed=False):
        k = self.kind.get()
        dets, amts, _, takes_vs = G.PROPERTY_KINDS[k]
        allv = G.property_details(k)
        if kind_changed or self.boxes["Which"].cget("values") == "" or self._kind_was != k:
            self._kind_was = k
            self.boxes["Which"].configure(values=allv, state="normal" if allv else "disabled")
            self.detail.set(allv[0] if allv and k != "Bonus feat" else "")
            self.boxes["Amount"].configure(values=amts or (), state="readonly" if amts else "disabled")
            self.amount.set((amts[1] if len(amts) > 1 and k not in ("Spell resistance",) else amts[0]) if amts else "")
            self.boxes["Only vs"].configure(state="readonly" if takes_vs else "disabled")
            if not takes_vs:
                self.vs.set("")
            self.hint.configure(text="type to search" if len(allv) > 40 else "")
        self._show()

    _kind_was = None

    def current(self):
        k = self.kind.get()
        allv = G.property_details(k)
        d = self.detail.get().strip()
        if allv:
            exact = next((v for v in allv if v.lower() == d.lower()), None)
            if not exact:
                return None
            d = exact
        return G.property_line(k, d, self.amount.get(), self.vs.get())

    def _show(self):
        line = self.current()
        if not line:
            self.line.configure(text="Pick one from the 'Which' list.", fg=DIM)
            self.read.configure(text="")
            self.add_btn.configure(state="disabled")
            return
        self.add_btn.configure(state="normal")
        self.line.configure(text=line, fg=TEXT)
        if self.buff:
            it = BF.custom_item({"name": "", "text": line})
            reading = self.app._custom_summary(it)
        else:
            reading = "; ".join(self.app.item_bits(G.Item(self.slot(), line)))
        self.read.configure(text="Reads as: " + (reading or "fine"))

    def add(self):
        line = self.current()
        if not line:
            return
        t = self.target
        cur = t.get("1.0", "end-1c")
        t.insert("end", ("\n" if cur and not cur.endswith("\n") else "") + line)
        t.see("end")
        self.changed()


class CompendiumPicker(Dialog):
    """Load one of the Build Compendium's sheets (saved in data\\builds) as a new build."""

    def __init__(self, app):
        super().__init__(app, "Import a build", "760x520")
        try:
            with open(os.path.join(R.DATA, "builds", "arelith_build_compendium.json"), encoding="utf-8") as f:
                comp = json.load(f)
        except (OSError, ValueError):
            app.label(self, "The compendium file (data\\builds\\arelith_build_compendium.json) is missing.", ERROR
                      ).pack(padx=12, pady=12)
            return
        self.items = []
        for s in comp.get("sheets", {}).values():
            for t in s.get("tabs", []):
                if t.get("rows"):
                    self.items.append((f"{s['title']}  ·  {t['name']}", t["rows"]))
        self.items.sort(key=lambda x: x[0].lower())
        app.label(self, "From the Arelith Discord's Build Compendium, or \"My own spreadsheet…\" at the bottom.",
                  font=app.font).pack(anchor="w", padx=12, pady=(10, 0))
        app.label(self, "Pick a build. Its levels, classes, feats and ability increases come in; set race, point buy,\n"
                        "Gifts and skills yourself (sheets write those many different ways). Anything the importer\n"
                        "couldn't match goes in the build's notes. Builders' sheets can be out of date: check the Problems.",
                  DIM, app.small, justify="left").pack(anchor="w", padx=12, pady=(10, 4))
        self.q = tk.StringVar()
        e = tk.Entry(self, textvariable=self.q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(fill="x", padx=12, pady=4, ipady=3)
        e.focus_set()
        self.lst = tk.Listbox(self, bg=BG, fg=TEXT, selectbackground=SELECTED_BG, relief="flat", highlightthickness=0,
                              font=app.font, activestyle="none")
        self.lst.pack(fill="both", expand=True, padx=12, pady=4)
        self.lst.bind("<Double-1>", lambda e: self.take())
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=12, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Import", self.take).pack(side="right")
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        app.button(bot, "My own spreadsheet…", self.own_sheet).pack(side="left")
        self.q.trace_add("write", lambda *a: self.fill())
        self.fill()

    def fill(self):
        q = self.q.get().lower()
        self.shown = [it for it in self.items if q in it[0].lower()]
        self.lst.delete(0, "end")
        for name, rows in self.shown:
            self.lst.insert("end", name)

    def own_sheet(self):
        app = self.app
        self.destroy()
        SheetImport(app)

    def take(self):
        sel = self.lst.curselection()
        if not sel:
            return
        name, rows = self.shown[sel[0]]
        b, notes = I.from_rows(self.app.data, rows, name.split("  ·  ")[0])
        self.app.build, self.app.path, self.app.dirty = b, None, True
        self.app.sel_level = 1
        self.destroy()
        self.app.refresh()


class SheetImport(Dialog):
    """A build from the player's own spreadsheet: cells pasted from Google Sheets / Excel, or a .xlsx / .csv file."""

    def __init__(self, app):
        super().__init__(app, "Import my own spreadsheet", "720x560")
        self.tabs, self.file = [], None
        app.label(self, "Copy your build's cells in Google Sheets or Excel (select them all, Ctrl+C) and paste them\n"
                        "below with Ctrl+V. Or open the sheet saved as a file: .xlsx (Google Sheets: File > Download >\n"
                        "Microsoft Excel) or .csv.", font=app.font, justify="left").pack(anchor="w", padx=12, pady=(10, 2))
        app.label(self, "Build Buddy reads rows laid out like the Build Compendium's: level | class | feats | ability\n"
                        "increase. Set race, point buy, Gifts and skills yourself. Anything it can't read goes in the\n"
                        "build's Notes for you to check.", DIM, app.small, justify="left").pack(anchor="w", padx=12, pady=(0, 6))
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=12, pady=2)
        app.button(top, "Open file…", self.open_file).pack(side="left")
        self.file_lbl = app.label(top, "", DIM, app.small)
        self.file_lbl.pack(side="left", padx=8)
        self.tab_var = tk.StringVar()
        self.tab_box = ttk.Combobox(top, textvariable=self.tab_var, state="readonly", width=28)
        self.text = tk.Text(self, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="none", font=app.small,
                            height=12, undo=True)
        self.text.pack(fill="both", expand=True, padx=12, pady=6)
        self.text.bind("<<Modified>>", self._typed)
        self.text.focus_set()
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=12, pady=10)
        self.keep_at_bottom(bot)
        app.button(bot, "Import", self.take).pack(side="right")
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        app.button(bot, "Back to the compendium", self.back).pack(side="left")

    def back(self):
        app = self.app
        self.destroy()
        CompendiumPicker(app)

    def _typed(self, e=None):
        """Pasting or typing replaces a file picked before."""
        if self.text.edit_modified():
            self.text.edit_modified(False)
            if self.file and self.text.get("1.0", "end-1c").strip():
                self.file, self.tabs = None, []
                self.file_lbl.config(text="")
                self.tab_box.pack_forget()

    def open_file(self):
        path = filedialog.askopenfilename(parent=self, title="Open your build's spreadsheet",
                                          filetypes=[("Spreadsheets", "*.xlsx *.csv *.tsv *.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            tabs = I.tabs_from_file(path)
        except (ValueError, OSError) as e:
            messagebox.showwarning(APP_NAME, f"Build Buddy couldn't read that file: {e}", parent=self)
            return
        # the tabs that look like a build first
        tabs = sorted(tabs, key=lambda t: -I.level_rows(self.app.data, t[1]))
        self.file, self.tabs = path, tabs
        self.text.delete("1.0", "end")
        self.text.edit_modified(False)
        self.file_lbl.config(text=os.path.basename(path))
        if len(tabs) > 1:
            self.tab_box.config(values=[t[0] for t in tabs])
            self.tab_var.set(tabs[0][0])
            self.tab_box.pack(side="right")
        else:
            self.tab_box.pack_forget()

    def rows(self):
        """(name, rows) to import: the picked file's tab, or the pasted text."""
        if self.file:
            for name, rows in self.tabs:
                if name == self.tab_var.get() or len(self.tabs) == 1:
                    return I.sheet_title(rows, os.path.splitext(os.path.basename(self.file))[0]), rows
            return None, []
        rows = I.rows_from_text(self.text.get("1.0", "end-1c"))
        return I.sheet_title(rows), rows

    def take(self):
        name, rows = self.rows()
        found = I.level_rows(self.app.data, rows)
        if not found:
            messagebox.showwarning(APP_NAME, "No levels found. Build Buddy looks for rows that start with a level number "
                                   "(1 to 30) followed by a class name, like the Build Compendium's sheets:\n\n"
                                   "1    Fighter    Power Attack    Cleave\n2    Fighter    Dodge\n...\n\n"
                                   "Copy those rows (with the columns after them) and try again.", parent=self)
            return
        b, notes = I.from_rows(self.app.data, rows, name)
        app = self.app
        app.build, app.path, app.dirty = b, None, True
        app.sel_level = 1
        self.destroy()
        app.refresh()
        messagebox.showinfo(APP_NAME, f"Imported \"{name}\": {found} levels read."
                            + (f"\n\n{len(notes)} thing(s) to check are in the build's Notes (bottom left)."
                               if notes else "") + "\n\nCheck the Problems tab: sheets can be out of date.",
                            parent=app.root)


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
