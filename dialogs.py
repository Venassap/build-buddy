"""Build Buddy's dialogs: the feat, deity, steed and bloodline pickers, the Enchanter, recipes, assembly
templates, custom buffs, item properties, the shopping list and the build importers. The main window is
build_buddy.py; the shared look is bb_style.py."""
import json
import re
import os
import sys
import tkinter as tk
from tkinter import colorchooser, ttk, filedialog, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as R
import importer as I
import bb_numbers as N
import gear as G
import buffs as BF
import classcolours as CC
import screens as SC
import themes
from sharetext import GITHUB, HOME, MADE_WITH_AI
import bb_style as ST
from bb_style import APP_NAME, BG, PANEL, TEXT, DIM, HOVER_BG, SELECTED_BG, ERROR, WARN, OK, INFO, ACCENT, S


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
        w, h, x, y = SC.fit(w, h, SC.area_at(r, *centre, ST.SCALE), centre, SC.frame_size(ST.SCALE))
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
        self.list_text = SH.text(app.build, N.Geared(p, app.craft_level()))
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


class LevelGuide(Dialog):
    """The build as the steps you click in the PGCC (levelguide.py): creation, after spawning in, then each level.
    Tick off the steps as you go; where you're up to is saved with the build (user's idea, 2026-12-18: a -relevel
    now needs a token, so getting each level right matters)."""

    def __init__(self, app):
        super().__init__(app, "Level-up guide", "860x640")
        import levelguide as LG
        self.grab_release()                     # keep it open beside the game and the main window
        p = R.Planner(app.data, app.build)
        self.steps = LG.steps(p)
        self.all_text = LG.as_text(p)
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=10, pady=8)
        self.done_btn = app.button(bar, "✓ Done: next step", self.tick)
        self.done_btn.pack(side="left")
        app.button(bar, "Undo tick", self.untick).pack(side="left", padx=6)
        app.button(bar, "Copy all", self.copy).pack(side="left", padx=(12, 0))
        app.button(bar, "Save as…", self.save).pack(side="left", padx=6)
        app.button(bar, "Close", self.destroy).pack(side="right")
        line = tk.Frame(self, bg=PANEL)
        line.pack(fill="x", padx=10)
        app.label(line, "The steps in the game's order. Tick each one off as you take it in game.", DIM,
                  app.small).pack(side="left")
        app.info(line, "Creation: race, alignment, class, ability scores, then level 1's skills and feats. Award "
                       "races, Gifts and Bloodlines come in a dialogue after you spawn in.\n\nA level-up: class, "
                       "ability increase (every 4th level), skills, then feats - so a feat's skill ranks can be "
                       "bought on the same level. Unspent skill points are saved for later.\n\nSkills: your build "
                       "has only its final ranks, so the guide plans each level: what feats and prestige classes "
                       "need first, then class skills (1 point a rank). A skill that's cross-class now waits for a "
                       "class that has it, if that can still reach your ranks.\n\nSpells: for classes that learn a set number (Sorcerer, Bard...), in the "
                       "order you picked them on the Spells tab.")\
            .pack(side="left", padx=6)
        self.msg = app.label(line, "", DIM, app.small)
        self.msg.pack(side="right")
        body = tk.Frame(self, bg=PANEL)
        body.pack(fill="both", expand=True, padx=10, pady=(6, 10))
        self.lst = tk.Listbox(body, bg=BG, fg=TEXT, selectbackground=SELECTED_BG, selectforeground=TEXT,
                              highlightthickness=0, relief="flat", activestyle="none", font=app.small,
                              width=26, exportselection=False)
        self.lst.pack(side="left", fill="y")
        self.lst.bind("<<ListboxSelect>>", lambda e: self.show())
        self.box = tk.Text(body, bg=BG, fg=TEXT, relief="flat", wrap="word", font=("Consolas", app.small[1]),
                           padx=12, pady=10)
        self.box.tag_configure("warn", foreground=WARN)
        self.box.tag_configure("head", foreground=ACCENT)
        sb = ttk.Scrollbar(body, orient="vertical", command=self.box.yview)
        self.box.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.box.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.fill()
        at = min(self.done(), len(self.steps) - 1)
        self.lst.selection_set(at)
        self.lst.see(at)
        self.show()

    def done(self):
        return int((self.app.build.overrides or {}).get("guide_done", 0) or 0)

    def fill(self):
        self.lst.delete(0, "end")
        n = self.done()
        for i, (key, title, lines, warn) in enumerate(self.steps):
            self.lst.insert("end", ("✓ " if i < n else "   ") + title.replace("  ·  ", " · "))
            if i < n:
                self.lst.itemconfigure(i, foreground=DIM)
        self.msg.configure(text=f"{min(n, len(self.steps))} of {len(self.steps)} done")

    def show(self):
        sel = self.lst.curselection()
        if not sel:
            return
        key, title, lines, warn = self.steps[sel[0]]
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert("end", title + "\n\n", "head")
        if warn:
            self.box.insert("end", "⚠ " + warn + "\n\n", "warn")
        for l in lines:
            self.box.insert("end", l + "\n", "head" if l.endswith(":") and not l.startswith(" ") else ())
        self.box.configure(state="disabled")

    def _set(self, n):
        ov = self.app.build.overrides
        if n:
            ov["guide_done"] = n
        else:
            ov.pop("guide_done", None)
        self.app.mark_dirty(refresh=False)
        self.fill()
        at = min(n, len(self.steps) - 1)
        self.lst.selection_clear(0, "end")
        self.lst.selection_set(at)
        self.lst.see(at)
        self.show()

    def tick(self):
        """Everything up to the selected step is done."""
        sel = self.lst.curselection()
        self._set(min(len(self.steps), (sel[0] if sel else self.done()) + 1))

    def untick(self):
        self._set(max(0, self.done() - 1))

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.all_text)
        self.msg.configure(text="Copied the whole guide")

    def save(self):
        safe = "".join(c for c in self.app.build.name if c not in '\\/:*?"<>|').strip() or "build"
        path = filedialog.asksaveasfilename(parent=self, initialdir=self.app.builds_dir(),
                                            initialfile=safe + " - level-up guide.txt", defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.all_text + "\n")
            self.msg.configure(text="Saved: " + os.path.basename(path))


class ShareText(Dialog):
    """The finished build as a short text to paste anywhere (sharetext.py): the end results, plus the parts you tick
    (user, 2026-12-20). What you ticked is remembered for next time."""

    def __init__(self, app):
        super().__init__(app, "Share as text", "720x680")
        import sharetext as ST_
        self.ST = ST_
        self.p = R.Planner(app.data, app.build)
        was = app.settings.get("share_text") or {}
        on = was.get("parts", ST_.DEFAULT)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 2))
        app.label(top, "Show", DIM, app.small).pack(side="left", padx=(0, 4))
        self.parts = {}
        for key, name, _ in ST_.PARTS:
            v = self.parts[key] = tk.BooleanVar(value=key in on)
            tk.Checkbutton(top, text=name, variable=v, command=self.fill, bg=PANEL, fg=TEXT, selectcolor=BG,
                           activebackground=PANEL, activeforeground=TEXT, font=app.small).pack(side="left", padx=(0, 4))
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(2, 6))
        app.label(row, "Paste into", DIM, app.small).pack(side="left", padx=(0, 6))
        fmt = was.get("format")
        self.fmt = tk.StringVar(value=fmt if fmt in ST_.FORMATS else "Discord")
        cb = ttk.Combobox(row, textvariable=self.fmt, state="readonly", width=16, values=list(ST_.FORMATS), font=app.small)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: (cb.selection_clear(), self.fill()))
        app.info(row, "A summary of your build for a chat or a forum: nobody needs Build Buddy to read it. The numbers are "
                      "for the whole build, with the gear and buffs you've put in.\n\nPaste into only changes how the "
                      "headings are made bold.\n\nTick the other parts to show how it's built. To give someone the "
                      "build itself, use Share, Export to spreadsheet: it opens in Excel or Google Sheets, and Build "
                      "Buddy can import it.")\
            .pack(side="left", padx=6)
        self.count = app.label(row, "", DIM, app.small)
        self.count.pack(side="right")
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=(0, 12))
        self.copy_btn = app.button(bar, "Copy", self.copy)
        self.copy_btn.pack(side="left")
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.msg = app.label(bar, "", OK, app.small)
        self.msg.pack(side="left", padx=10)
        self.box = tk.Text(self, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.font, padx=12, pady=10)
        self.box.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.keep_at_bottom(bar)
        self.fill()

    def fill(self):
        parts = [k for k, v in self.parts.items() if v.get()]
        self.app.settings["share_text"] = {"parts": parts, "format": self.fmt.get()}
        self.text = self.ST.text(self.p, parts, self.fmt.get())
        n, limit = len(self.text), self.ST.DISCORD_LIMIT
        long = self.fmt.get() == "Discord" and n > limit
        self.count.configure(text=f"{n:,} characters" + (f": over Discord's {limit:,} for one message" if long else ""),
                             fg=WARN if long else DIM)
        self.msg.configure(text="")
        self.copy_btn.configure(state="normal" if self.text else "disabled")
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert("end", self.text or "Pick classes first.")
        self.box.configure(state="disabled")

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.text)
        self.msg.configure(text="Copied: paste it where you like")


class ExportSheet(Dialog):
    """What goes in the exported spreadsheet (sheetexport.py). The ticks are remembered for next time."""

    def __init__(self, app):
        super().__init__(app, "Export to spreadsheet", "560x470")
        import sheetexport as SE
        self.ready = bool(R.Planner(app.data, app.build).last_level())
        on = app.settings.get("export_sheet", SE.DEFAULT)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 0))
        app.label(top, "The build itself is always in, laid out like the Build Compendium.", DIM, app.small).pack(side="left")
        app.info(top, "Opens in Excel, LibreOffice and Google Sheets, and Build Buddy can import it again with its gear and "
                      "buffs: the whole build is kept in a hidden tab.\n\nGear lists only what changes a number: "
                      "spells an item casts, its weight and who can use it are left out.\n\nRunes counts the ones you "
                      "added. Runes an item comes with don't count.\n\nThe breakdowns are for your armour class and your main "
                      "weapon's attack. The Numbers tab has every number's, in full.\n\nLeave Notes unticked to keep your notes out of "
                      "the file.").pack(side="left", padx=6)
        self.vars = {}

        def ticks(title, parts):
            app.label(self, title).pack(anchor="w", padx=14, pady=(12, 2))
            for key, name, _ in parts:
                v = self.vars[key] = tk.BooleanVar(value=key in on)
                row = tk.Frame(self, bg=PANEL)
                row.pack(anchor="w", padx=24)
                cb = tk.Checkbutton(row, text=name, variable=v, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                                    activeforeground=TEXT, disabledforeground=DIM, font=app.small)
                cb.pack(side="left")
                why = SE.nothing_for(app.build, key)
                if why:
                    app.label(row, why, DIM, app.small).pack(side="left", padx=6)
        ticks("On the Build tab", [x for x in SE.PARTS if x[0] in SE.ON_BUILD_TAB])
        ticks("More tabs", [x for x in SE.PARTS if x[0] not in SE.ON_BUILD_TAB])
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=12)
        self.save_btn = app.button(bar, "Save spreadsheet…", self.save)
        self.save_btn.pack(side="left")
        if not self.ready:
            self.save_btn.configure(state="disabled")
            app.label(bar, "Pick classes first.", DIM, app.small).pack(side="left", padx=8)
        app.button(bar, "Cancel", self.destroy).pack(side="right")
        self.keep_at_bottom(bar)

    def save(self):
        parts = [k for k, v in self.vars.items() if v.get()]
        self.app.settings["export_sheet"] = parts
        self.destroy()
        self.app.export_sheet(parts)


class NameBox(Dialog):
    """Ask for a short name; done(name) gets it."""

    def __init__(self, app, title, ask, name, done):
        super().__init__(app, title, "420x150")
        self.done = done
        app.label(self, ask, DIM, app.small).pack(anchor="w", padx=14, pady=(14, 4))
        self.var = tk.StringVar(value=name)
        e = tk.Entry(self, textvariable=self.var, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(fill="x", padx=14, ipady=3)
        e.bind("<Return>", lambda ev: self.save())
        e.focus_set()
        e.select_range(0, "end")
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=12)
        app.button(bar, "Save", self.save).pack(side="left")
        app.button(bar, "Cancel", self.destroy).pack(side="right")
        self.keep_at_bottom(bar)

    def save(self):
        name = self.var.get().strip()
        if name:
            self.destroy()
            self.done(name)


class About(Dialog):
    """Where to send a problem, the browser version, newer versions and the credits."""

    def __init__(self, app):
        super().__init__(app, "About Build Buddy", "600x620")
        app.label(self, f"This is Build Buddy {sys.modules[type(app).__module__].VERSION}.", TEXT, app.font).pack(anchor="w", padx=14, pady=(14, 0))
        for title, text, links in (
                ("Something not right?",
                 "Report it on GitHub (needs a free GitHub account). Please send your build (its .json file, in the Builds folder), what Build Buddy "
                 "says, and what the PGCC or the game says, ideally with a screenshot of the character sheet. For an item "
                 "that isn't read right, send its properties text.", (("Report on GitHub", GITHUB + "/issues"),)),
                ("In your browser", "Build Buddy also runs on a web page, on a computer or a phone. It opens the same build "
                 "files.", (("Open the browser version", HOME),)),
                ("Newer versions", "The newest download is on GitHub.", (("Open the downloads", GITHUB + "/releases/latest"),)),
                ("Made with AI", MADE_WITH_AI, ()),
                ("Credits", "Rules and data: Arelith's game files, and the Arelith wiki and its editors. Builds: the Build "
                 "Compendium Revamped, the Arelith Discord Build Compendium and the builders who wrote them. Item recipes: "
                 "the Arelith wiki, via Arelith Buddy.\n\nBuild Buddy is a fan-made planning aid, not an official Arelith "
                 "tool. The PGCC is the final word on what's legal.", ())):
            app.label(self, title, ACCENT, app.bold).pack(anchor="w", padx=14, pady=(12, 2))
            app.label(self, text, TEXT, app.small, justify="left", wraplength=S(565)).pack(anchor="w", padx=14)
            if links:
                row = tk.Frame(self, bg=PANEL)
                row.pack(anchor="w", padx=14, pady=(6, 0))
                for button, url in links:
                    app.button(row, button, lambda u=url: self.go(u)).pack(side="left", padx=(0, 6))

    @staticmethod
    def go(url):
        import webbrowser
        webbrowser.open(url)


class Compare(Dialog):
    """Your build beside another one, or beside itself in other gear (compare.py; the user's ideas, 2026-12-18).
    app.compared remembers what it was compared with, to change something and look again."""

    def __init__(self, app, source=None):
        super().__init__(app, "Compare", "1000x720")
        import compare as CO
        self.CO, self.note = CO, ""
        self.kept = app.settings.get("compare") or {}
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 4))
        app.label(top, (app.build.name or "Your build").strip(), ACCENT, app.bold).pack(side="left")
        app.label(top, "with").pack(side="left", padx=6)
        self.menu = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=SELECTED_BG, activeforeground=TEXT,
                            relief="flat", font=app.font, postcommand=self.fill_menu)
        self.pick_btn = app.button(top, "Choose… ▾", lambda: self.menu.tk_popup(
            self.pick_btn.winfo_rootx(), self.pick_btn.winfo_rooty() + self.pick_btn.winfo_height()))
        self.pick_btn.pack(side="left")
        app.info(top, "Green: the other one is higher. Red: it's lower. Click a line to see where the difference comes "
                      "from.\n\nTo compare gear: on the Gear tab, use Gear sets to keep what you're wearing as a set. Then "
                      "change your gear and compare with the set.\n\nBuilds from the Compendium have no gear or buffs in "
                      "them. Tick \"Same gear and buffs on both\" to compare the builds themselves.").pack(side="left", padx=6)
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(2, 4))
        app.label(row, "Count", DIM, app.small).pack(side="left", padx=(0, 6))
        self.words = {w: k for k, w in CO.MODES}
        self.mode = tk.StringVar(value=CO.MODES[0][1])
        self.mode_cb = ttk.Combobox(row, textvariable=self.mode, state="readonly", width=24, values=list(self.words), font=app.small)
        self.mode_cb.pack(side="left")
        self.mode_cb.bind("<<ComboboxSelected>>", lambda e: (self.mode_cb.selection_clear(), self.fill()))
        self.mine = tk.BooleanVar(value=False)
        self.only = tk.BooleanVar(value=self.kept.get("only", True))

        def tick(text, var, cmd):
            c = tk.Checkbutton(row, text=text, variable=var, command=cmd, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                               activeforeground=TEXT, disabledforeground=DIM, font=app.small)
            c.pack(side="left", padx=(12, 0))
            return c
        self.mine_cb = tick("Same gear and buffs on both (yours)", self.mine, lambda: self.fill(guess=True))
        tick("Only what differs", self.only, self.draw)
        self.say = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(960))
        self.say.pack(fill="x", padx=14)
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill="both", expand=True, padx=14, pady=(4, 0))
        self.tree = ttk.Treeview(box, columns=("a", "b", "diff"), show="tree headings", selectmode="browse", height=8)
        for c, w in (("#0", 250), ("a", 290), ("b", 290), ("diff", 90)):
            self.tree.column(c, width=S(w), anchor="w", stretch=c != "diff")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        for tag, colour in (("up", OK), ("down", ERROR), ("other", TEXT), ("same", DIM)):
            self.tree.tag_configure(tag, foreground=colour)
        self.tree.tag_configure("group", foreground=ACCENT, font=app.bold)
        self.tree.bind("<<TreeviewSelect>>", self.show)
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        self.copy_btn = app.button(bar, "Copy as text", self.copy, state="disabled")
        self.copy_btn.pack(side="left")
        self.graph_btn = app.button(bar, "Graphs…", lambda: DamageGraph(app, self), state="disabled")
        self.graph_btn.pack(side="left", padx=(8, 0))
        self.wear_btn = app.button(bar, "Wear this set", self.wear)
        self.msg = app.label(bar, "", OK, app.small)
        self.msg.pack(side="left", padx=10)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.detail = app.label(self, "", TEXT, app.small, anchor="nw", justify="left", wraplength=S(960), height=4)
        self.detail.pack(fill="x", padx=14, pady=(8, 0))
        self.keep_at_bottom(bar, self.detail)
        self.sections, self.rows, self.other = [], {}, None
        self.choose(source or getattr(app, "compared", None))

    def fill_menu(self):
        m, app = self.menu, self.app
        m.delete(0, "end")
        m.add_command(label="A saved build…", command=self.open_build)
        m.add_command(label="A build from the Compendium…", command=lambda: CompendiumPicker(app, self.picked))
        if app.path and os.path.exists(app.path):
            m.add_command(label="This build as you last saved it", command=lambda: self.choose(("saved",)))
        if app.build.gear_sets:
            m.add_separator()
            for s in app.build.gear_sets:
                m.add_command(label=f"This build in gear set: {s}", command=lambda s=s: self.choose(("set", s)))

    def picked(self, b, name):
        self.grab_set()
        self.lift()
        self.choose(("build", b, name))

    def read(self, path):
        try:
            with open(path, encoding="utf-8") as f:
                return R.Build.from_json(json.load(f))
        except (OSError, ValueError, KeyError, AttributeError, TypeError) as e:
            messagebox.showerror(APP_NAME, f"Couldn't open that build:\n{e}", parent=self)

    def open_build(self):
        path = filedialog.askopenfilename(parent=self, initialdir=self.app.builds_dir(), title="Compare with a saved build",
                                          filetypes=[("Build Buddy builds", "*.json"), ("All files", "*.*")])
        b = self.read(path) if path else None
        if b:
            self.choose(("build", b, (b.name or "").strip() or os.path.splitext(os.path.basename(path))[0]))

    def choose(self, source):
        """source: ("build", build, name), ("set", gear set) or ("saved",)."""
        app, b, name = self.app, None, ""
        if source and source[0] == "build":
            b, name = source[1:]
        elif source and source[0] == "set" and source[1] in app.build.gear_sets:
            b, name = self.CO.in_set(app.build, source[1]), f"Gear set: {source[1]}"
        elif source and source[0] == "saved" and app.path and os.path.exists(app.path):
            b, name = self.read(app.path), "Last saved"
        self.wear_btn.pack_forget()
        if b is None:
            app.compared = None
            self.mode_cb.configure(state="disabled")
            self.mine_cb.configure(state="disabled")
            self.say.configure(text="Choose what to compare with: another build, or this one in other gear.")
            return
        app.compared = source
        if source[0] == "set":
            self.wear_btn.pack(side="left", padx=(8, 0), after=self.graph_btn)
        self.other, self.source = (b, name), source
        self.pick_btn.configure(text=f"{name if len(name) < 60 else name[:58] + '…'} ▾")
        self.mode_cb.configure(state="readonly")
        self.mine_cb.configure(state="normal" if source[0] == "build" else "disabled")
        self.mine.set(False)
        self.fill(guess=True)

    def fill(self, guess=False):
        CO, app = self.CO, self.app
        b, name = self.other
        self.sections = []
        self.copy_btn.configure(state="disabled")
        self.graph_btn.configure(state="disabled")
        if not all(R.Planner(app.data, x).last_level() for x in (app.build, b)):
            self.say.configure(text=CO.remarks(app.data, app.build, b, name, "naked"))
            self.draw()
            return
        if self.mine.get():
            b = CO.with_gear_of(b, app.build)
        if guess:
            self.mode.set(dict(CO.MODES)[CO.best_mode(app.build, b)])
        mode = self.words[self.mode.get()]
        self.sections = CO.rows(app.data, app.build, b, mode)
        self.shown = (b, name, mode)
        self.copy_btn.configure(state="normal")
        self.graph_btn.configure(state="normal")
        self.say.configure(text=CO.remarks(app.data, app.build, b, name, mode))
        self.draw()

    def draw(self):
        self.app.settings["compare"] = {"only": self.only.get()}
        t, only = self.tree, self.only.get()
        t.delete(*t.get_children())
        self.rows = {}
        self.detail.configure(text="Click a line to see where the difference comes from." if self.sections else "", fg=DIM)
        self.msg.configure(text="")
        name = self.other[1] if self.other else ""
        t.heading("#0", text="", anchor="w")
        t.heading("a", text=(self.app.build.name or "Your build").strip(), anchor="w")
        t.heading("b", text=name, anchor="w")
        t.heading("diff", text="Difference", anchor="w")
        for title, rs in self.sections:
            rs = [r for r in rs if not (only and r.same)]
            if not rs:
                continue
            g = t.insert("", "end", text=title, open=True, tags=("group",))
            for r in rs:
                tag = "same" if r.same else "up" if (r.diff or 0) > 0 else "down" if (r.diff or 0) < 0 else "other"
                iid = t.insert(g, "end", text=r.label, values=(r.a, r.b, f"{r.diff:+d}" if r.diff else ""), tags=(tag,))
                self.rows[iid] = r
        if self.sections and not self.rows:
            t.insert("", "end", text="No differences", tags=("group",))

    def show(self, e=None):
        sel = self.tree.selection()
        r = self.rows.get(sel[0]) if sel else None
        self.detail.configure(text=self.CO.explain(r, self.other[1]) if r else "", fg=TEXT)

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.CO.text(self.sections, (self.app.build.name or "My build").strip(), self.other[1],
                                           self.words[self.mode.get()], self.only.get()))
        self.msg.configure(text="Copied: paste it where you like")

    def wear(self):
        if self.app.wear_gear_set(self.source[1], parent=self):
            self.destroy()


class DamageGraph(Dialog):
    """Average damage a round against every AC, for the two builds in the Compare window (the user, 2026-12-28; the idea is from
    The Figure's Character Planner), or how often each is hit by every AB (the user, 2027-01-02). The numbers and words are
    compare.graph()'s and compare.hit_graph()'s."""

    def __init__(self, app, compare):
        super().__init__(app, "Graphs", "900x680")
        self.CO, self.at = compare.CO, None
        self.other, name, self.count = compare.shown
        self.lines = themes.LINES[themes.theme(ST.THEME)["LIGHT"]]
        self.names = [(app.build.name or "Your build").strip(), name]
        g = self.g = self.CO.graph(app.data, app.build, self.other, self.count)
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(12, 0))
        self.hits = tk.BooleanVar(value=False)
        for text, v in (("Damage you do", False), ("How often you're hit", True)):
            tk.Radiobutton(row, text=text, variable=self.hits, value=v, command=self.fill, bg=PANEL, fg=TEXT, selectcolor=BG,
                           activebackground=PANEL, activeforeground=TEXT, font=app.bold).pack(side="left", padx=(0, 14))
        self.named = []
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(6, 0))
        for i, dash in enumerate(((), (6, 4))):
            row = tk.Frame(top, bg=PANEL)
            row.pack(fill="x")
            c = tk.Canvas(row, width=S(34), height=S(18), bg=PANEL, highlightthickness=0)
            c.create_line(0, S(9), S(30), S(9), fill=self.lines[i], width=S(2), dash=dash)
            c.pack(side="left")
            self.named.append(app.label(row, "", TEXT, app.font))
            self.named[i].pack(side="left", padx=4)
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(4, 0))
        app.label(row, dict(self.CO.MODES)[self.count] + ".", DIM, app.small).pack(side="left")
        import damage as DM
        self.levels = {t: c for c, t in DM.CONCEALMENT}
        self.conceal = tk.StringVar(value=dict(DM.CONCEALMENT).get(g["conceal"], DM.CONCEALMENT[0][1]))
        self.sneak, self.seen = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        app.info(row, lambda: self.g["note"]).pack(side="left", padx=8)
        box = tk.Frame(self, bg=PANEL)                     # what each graph can count: one of these two rows shows
        box.pack(fill="x", padx=14, pady=(6, 0))
        self.choices = [tk.Frame(box, bg=PANEL) for _ in range(2)]
        def tick(parent, text, var):
            tk.Checkbutton(parent, text=text, variable=var, command=self.fill, bg=PANEL, fg=TEXT, selectcolor=BG,
                           activebackground=PANEL, activeforeground=TEXT, font=app.small).pack(side="left", padx=(0, 12))
        tick(self.choices[1], "The enemy has Blind-Fight (it only matters when you have concealment)", self.seen)
        row = self.choices[0]
        app.label(row, "Target's concealment", TEXT, app.small).pack(side="left")
        cb = ttk.Combobox(row, textvariable=self.conceal, state="readonly", width=38, values=[t for _, t in DM.CONCEALMENT], font=app.small)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self.fill())
        if g["sneaks"]:
            tick(row, "Every hit is a sneak attack", self.sneak)
        self.blind = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(860))
        self.blind.pack(fill="x", padx=14, pady=(2, 0))
        self.say = app.label(self, "", TEXT, app.bold, anchor="w", justify="left", wraplength=S(860))
        self.say.pack(fill="x", padx=14, pady=(6, 0))
        self.guess = app.label(self, "", WARN, app.small, anchor="w", justify="left", wraplength=S(860))
        self.guess.pack(fill="x", padx=14)
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.read = app.label(bar, "", TEXT, app.font, anchor="w", justify="left")
        self.read.pack(side="left")
        table = self.table = tk.Frame(self, bg=PANEL)
        table.pack(fill="x", padx=14, pady=(4, 0))
        self.keep_at_bottom(bar, table)
        self.cv = tk.Canvas(self, bg=PANEL, highlightthickness=0, height=S(200))
        self.cv.pack(fill="both", expand=True, padx=14, pady=(6, 0))
        self.cv.bind("<Configure>", lambda e: self.draw())
        self.cv.bind("<Motion>", lambda e: self.point(e.x))
        self.cv.bind("<Leave>", lambda e: self.point(None))
        self.fill()

    def fill(self):
        app = self.app
        hits = self.hits.get()
        if hits:
            g = self.g = self.CO.hit_graph(app.data, app.build, self.other, self.count, self.seen.get())
        else:
            g = self.g = self.CO.graph(app.data, app.build, self.other, self.count, self.sneak.get(), self.levels[self.conceal.get()])
        self.choices[not hits].pack_forget()
        self.choices[hits].pack(fill="x")
        for lbl, n, what in zip(self.named, self.names, g["weapons"]):
            lbl.configure(text=f"{n if len(n) < 70 else n[:68] + '…'}: {what}")
        self.blind.configure(text="" if hits else g["blind"])
        self.say.configure(text=g["say"])
        self.guess.configure(text=g["guess"])
        for w in self.table.winfo_children():
            w.destroy()
        some = range(0, len(g["acs"]), 10)                 # the same numbers without a mouse
        for r, (head, vals) in enumerate(((g["x"], g["acs"]), ("Yours", g["a"]), ("The other one", g["b"]))):
            app.label(self.table, head, DIM, app.small).grid(row=r, column=0, sticky="w", padx=(0, 14))
            for c, i in enumerate(some):
                app.label(self.table, f"{vals[i]:.0f}{g['unit'] if r else ''}" if vals else "-", TEXT if r else DIM, app.small).grid(row=r, column=c + 1, sticky="e", padx=S(14))
        self.draw()
        self.point(None)

    def spot(self, ac, y=0):
        """Where an AC and a damage number are on the canvas."""
        acs, top = self.g["acs"], self.g["ticks"][-1]
        left, right, up, down = S(48), self.cv.winfo_width() - S(12), S(12), self.cv.winfo_height() - S(42)
        return left + (ac - acs[0]) / (acs[-1] - acs[0]) * (right - left), down - y / top * (down - up)

    def draw(self):
        cv, g, small = self.cv, self.g, self.app.small
        cv.delete("all")
        if cv.winfo_width() < S(120) or cv.winfo_height() < S(90):
            return
        acs = g["acs"]
        for t in g["ticks"]:
            x0, y = self.spot(acs[0], t)
            cv.create_line(x0, y, self.spot(acs[-1])[0], y, fill=SELECTED_BG if t == 0 else HOVER_BG)
            cv.create_text(x0 - S(8), y, text=t, anchor="e", fill=DIM, font=small)
        for ac in acs[::10]:
            x, y = self.spot(ac)
            cv.create_text(x, y + S(12), text=ac, fill=DIM, font=small)
        cv.create_text(self.spot((acs[0] + acs[-1]) / 2)[0], self.spot(0)[1] + S(30), text=f"{g['axis']}   (up the side: {g['side']})",
                       fill=DIM, font=small)
        for k, colour, dash in (("a", self.lines[0], ()), ("b", self.lines[1], (6, 4))):
            if g[k]:
                cv.create_line(*[v for ac, y in zip(acs, g[k]) for v in self.spot(ac, y)], fill=colour, width=S(2), dash=dash)

    def point(self, x):
        """The numbers at the AC under the mouse."""
        cv, g = self.cv, self.g
        cv.delete("at")
        if x is None:
            self.read.configure(text=f"Point at the graph to see the numbers at one {g['x']}.", fg=DIM)
            return
        acs = g["acs"]
        i = min(range(len(acs)), key=lambda i: abs(self.spot(acs[i])[0] - x))
        px, y0 = self.spot(acs[i])
        cv.create_line(px, y0, px, S(12), fill=DIM, tags="at")
        said = []
        for k, who, colour in (("a", "yours", self.lines[0]), ("b", "the other one", self.lines[1])):
            if g[k]:
                y, r = self.spot(acs[i], g[k][i])[1], S(4)
                cv.create_oval(px - r, y - r, px + r, y + r, fill=colour, outline=PANEL, width=S(2), tags="at")
                said.append(f"{who} {g[k][i]:.0f}{g['unit']}")
        self.read.configure(text=f"Against {g['x']} {acs[i]}: {', '.join(said)}{g['after']}", fg=TEXT)


class FixPreview(Dialog):
    """"Find me a legal fix" (the user's idea, 2026-12-18): shows what importer.fix_build would change, and applies it
    as one change, so Undo puts it all back."""

    def __init__(self, app):
        fixed, self.changes, before, after = I.fix_build(app.data, app.build)
        self.fixed = fixed
        super().__init__(app, "Find me a legal fix", "640x420")
        wrap = S(600)
        if not self.changes:
            app.label(self, "No automatic fix found.", TEXT, app.font).pack(anchor="w", padx=14, pady=(14, 6))
            app.label(self, "What's left needs your choice: a different feat, more of a score, another class split. "
                            "Click a problem in the list to jump to its level.", DIM, app.small, justify="left",
                      wraplength=wrap).pack(anchor="w", padx=14)
            app.button(self, "Close", self.destroy).pack(side="bottom", anchor="e", padx=14, pady=12)
            return
        left = f"{after} left" if after else "none left"
        app.label(self, f"Errors: {before} now, {left} after these changes:", TEXT, app.font)\
            .pack(anchor="w", padx=14, pady=(14, 6))
        box = tk.Text(self, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.small, padx=10, pady=8, height=10)
        box.pack(fill="both", expand=True, padx=14)
        for c in self.changes:
            box.insert("end", "•  " + c + "\n")
        box.configure(state="disabled")
        if after:
            app.label(self, "The rest need your choice.", DIM, app.small).pack(anchor="w", padx=14, pady=(6, 0))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=12)
        app.button(bar, "Apply these changes", self.apply).pack(side="left")
        app.label(bar, "Undo (Ctrl+Z) puts it all back.", DIM, app.small).pack(side="left", padx=8)
        app.button(bar, "Cancel", self.destroy).pack(side="right")

    def apply(self):
        b = self.app.build                      # the same build, so Undo has the step before
        b.levels, b.skills, b.overrides = self.fixed.levels, self.fixed.skills, self.fixed.overrides
        self.app.mark_dirty()
        self.destroy()


class Goals(Dialog):
    """The build's goals (the user's idea, 2026-12-18: "AB 50+", "AC 60 with/without Expertise", saves, saves vs
    spells): saved with the build and shown green or red on Numbers."""

    def __init__(self, app):
        import goals as GO
        super().__init__(app, "Goals", "520x520")
        self.GO = GO
        goals, full = GO.targets(app.build)
        app.label(self, "Type the numbers you want at the end of the build. Leave the rest blank.", DIM, app.small)\
            .pack(anchor="w", padx=14, pady=(12, 6))
        grid = tk.Frame(self, bg=PANEL)
        grid.pack(fill="x", padx=14)
        for c, t in enumerate(("Number", "Goal", "Now")):
            app.label(grid, t, DIM, app.small).grid(row=0, column=c, sticky="w", padx=(0, 18))
        self.vars, self.now = {}, {}
        for i, k in enumerate(GO.METRICS, 1):
            app.label(grid, GO.NAMES[k][0].upper() + GO.NAMES[k][1:]).grid(row=i, column=0, sticky="w", padx=(0, 18), pady=2)
            v = tk.StringVar(value=str(goals.get(k) or ""))
            e = tk.Entry(grid, textvariable=v, width=6, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font,
                         justify="center")
            e.grid(row=i, column=1, sticky="w", padx=(0, 18), pady=2, ipady=2)
            e.bind("<Return>", lambda ev: self.save())
            v.trace_add("write", lambda *a: self.colour())
            self.vars[k] = v
            self.now[k] = app.label(grid, "", TEXT)
            self.now[k].grid(row=i, column=2, sticky="w", pady=2)
            if i == 1:
                e.focus_set()
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(8, 0))
        worn = any((v or {}).get("text") for v in (app.build.gear or {}).values())
        self.full = tk.BooleanVar(value=full if goals else not worn and not app.buffs_on())
        tk.Checkbutton(row, text="Assume +12 to every ability from gear and buffs", variable=self.full,
                       command=self.measure, bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                       activeforeground=TEXT, font=app.small).pack(side="left")
        app.info(row, "Goals are checked on the full build, with the gear and buffs you've put in. Tick this to plan before "
                      "you've typed your gear in: every ability counts as +12, the most gear and buffs can give.\n\n"
                      "AC in Expertise uses Improved Expertise if the build has it. It costs AB while it's on: -5 for "
                      "Expertise, -10 for Improved.\n\n"
                      "The saves vs spells add +1 per 5 of your total Spellcraft (ranks, Int, gear, everything), Hardiness vs. Spells, "
                      "and gear and buffs that say so.").pack(side="left", padx=4)
        self.note = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(490))
        self.note.pack(fill="x", padx=14, pady=(4, 0))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=12)
        app.button(bar, "Save goals", self.save).pack(side="left")
        app.button(bar, "Save and find a plan\u2026", lambda: self.save() and ReachGoals(self.app)).pack(side="left", padx=8)
        app.button(bar, "Clear all", lambda: [v.set("") for v in self.vars.values()]).pack(side="left")
        app.button(bar, "Cancel", self.destroy).pack(side="right")
        self.keep_at_bottom(bar)
        self.measure()

    def goal(self, k):
        t = self.vars[k].get().strip().rstrip("+").lstrip("+")      # "50+" is how people write it
        return int(t) if t.isdigit() else None

    def measure(self):
        GO, app = self.GO, self.app
        self.values, weapon = GO.progress_to(app.data, app.build, GO.METRICS, self.full.get())
        if not self.values:
            self.note.configure(text="Pick classes to see where the build is now.")
        elif weapon:
            self.note.configure(text=f"No weapon on the Gear tab, so AB counts a plain {weapon}.")
        self.colour()

    def colour(self):
        for k, lbl in self.now.items():
            v, g = getattr(self, "values", {}).get(k), self.goal(k)
            if v is None:
                lbl.configure(text="")
            elif g is None:
                bad = self.vars[k].get().strip()
                lbl.configure(text=f"{v}" + ("   (a whole number, please)" if bad else ""), fg=WARN if bad else DIM)
            else:
                lbl.configure(text=f"{v}   " + ("\u2713" if v >= g else f"{g - v} short"), fg=OK if v >= g else ERROR)

    def save(self):
        if any(self.vars[k].get().strip() and self.goal(k) is None for k in self.vars):
            self.note.configure(text="Goals are whole numbers, like 50.", fg=WARN)
            return False
        self.GO.set_targets(self.app.build, {k: self.goal(k) for k in self.vars}, self.full.get())
        self.destroy()
        self.app.mark_dirty()
        return bool(self.GO.targets(self.app.build)[0])


class ReachGoals(Dialog):
    """A plan for all the goals at once, and what clashes (goals.reach). The search runs in the background; "Use this plan"
    applies it as one undoable change."""

    def __init__(self, app):
        import goals as GO
        super().__init__(app, "Reach your goals together", "900x640")
        self.GO, self.run, self.plan = GO, 0, None
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 4))
        app.label(top, "May change").pack(side="left")
        self.uses = {}
        for k, text, on, _ in GO.USES:
            v = self.uses[k] = tk.BooleanVar(value=on)
            tk.Checkbutton(top, text=text, variable=v, command=self.search, bg=PANEL, fg=TEXT, selectcolor=BG,
                           activebackground=PANEL, activeforeground=TEXT, font=app.small).pack(side="left", padx=(8, 0))
        app.info(top, "Build Buddy changes a copy of your build one step at a time. Each step is the legal change that brings "
                      "all your goals closest together, for the least cost. Raising one goal by dropping another below its "
                      "target doesn't count as progress.\n\n"
                      "It's a good plan, not the only one: there may be a better one it didn't find. If goals can't all be "
                      "reached, it shows what stands in the way.\n\n" + GO.NOT_COVERED).pack(side="left", padx=4)
        self.head = app.label(self, "", TEXT, app.bold, anchor="w", justify="left", wraplength=S(860))
        self.head.pack(fill="x", padx=14, pady=(4, 0))
        self.sub = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(860))
        self.sub.pack(fill="x", padx=14, pady=(0, 6))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        self.use_btn = app.button(bar, "Use this plan", self.apply, state="disabled")
        self.use_btn.pack(side="left")
        app.label(bar, "Undo (Ctrl+Z in the main window) puts it back.", DIM, app.small).pack(side="left", padx=8)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.keep_at_bottom(bar)
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill="both", expand=True, padx=14)
        self.text = tk.Text(box, bg=BG, fg=TEXT, font=app.font, relief="flat", wrap="word", padx=10, pady=8, height=10,
                            highlightthickness=0, state="disabled", cursor="")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        for tag, kw in (("title", {"foreground": ACCENT, "font": app.bold}), ("good", {"foreground": OK}),
                        ("bad", {"foreground": ERROR}), ("dim", {"foreground": DIM})):
            self.text.tag_configure(tag, **kw)
        self.search()

    def destroy(self):
        self.run += 1                                  # stops a search that's still going
        super().destroy()

    def search(self):
        import threading
        self.run += 1
        run, GO, data = self.run, self.GO, self.app.data
        build = GO.clone(self.app.build)               # the search never touches the build on screen
        goals, full = GO.targets(build)
        uses = [k for k, v in self.uses.items() if v.get()]
        self.plan = None
        self.use_btn.configure(state="disabled")
        self.write([])
        if not R.Planner(data, build).last_level():
            self.head.configure(text="Pick classes first.")
            return
        self.head.configure(text="Looking for a plan\u2026")
        self.sub.configure(text="This can take up to a minute, longer with class levels.")
        box = {"say": ""}

        def work():
            try:
                box["found"] = GO.reach(data, build, goals, full, uses, lambda t: box.update(say=t),
                                        lambda: self.run != run)
            except GO.Stopped:
                pass
            except Exception as e:                      # say so, rather than "Looking" for ever
                box["error"] = f"{type(e).__name__}: {e}"

        t = threading.Thread(target=work, daemon=True)

        def wait():
            if self.run != run:
                return
            if t.is_alive():
                if box["say"]:
                    self.head.configure(text="Looking for a plan\u2026   " + box["say"])
                self.after(150, wait)
            elif "error" in box:
                self.head.configure(text="Something went wrong. Please report it:")
                self.sub.configure(text=box["error"])
            else:
                self.show(box["found"], full)
        t.start()
        self.after(150, wait)

    def write(self, bits):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for text, tag in bits:
            self.text.insert("end", text, tag)
        self.text.configure(state="disabled")

    def show(self, plan, full):
        GO = self.GO
        self.plan = plan
        n = len(plan.goals)
        already = all(plan.before[k] >= g for k, g in plan.goals.items())
        self.head.configure(text="Your build already reaches every goal." if already else
                            f"This plan reaches all {n} goals." if plan.met == n and n > 1 else "This plan reaches your goal."
                            if plan.met == n else f"The closest it found: {plan.met} of {n} goals reached." if plan.steps
                            else "Nothing found that brings the goals closer together.")
        self.sub.configure(text="Full build, with your gear and buffs" + (" and +12 to every ability" if full else "") +
                           (f". No weapon on the Gear tab, so AB counts a plain {plan.weapon}" if plan.weapon else "") + ".")
        bits = [("Your goals\n", "title")]
        for k, g in plan.goals.items():
            was, now = plan.before[k], plan.after[k]
            ok = now >= g
            bits.append(("   \u2713 " if ok else "   \u2717 ", "good" if ok else "bad"))
            bits.append((f"{GO.SHORT[k]}: {was}" + (f" \u2192 {now}" if now != was else ""), ""))
            bits.append((f"   goal {g}" + ("" if ok else f", {g - now} short") + "\n", "dim"))
        if plan.steps:
            bits.append(("\nThe plan\n", "title"))
            for i, o in enumerate(plan.steps, 1):
                bits += [(f"   {i}. {o.title}\n", ""), (f"        {o.cost[0].upper() + o.cost[1:]}. Changes {o.others_text()}."
                                                        + (f" Note: {'; '.join(o.notes)}." if o.notes else "") + "\n", "dim")]
        if plan.clashes:
            bits.append(("\nWhat stands in the way\n", "title"))
            for k, short, lines in plan.clashes:
                bits.append((f"   {GO.SHORT[k]} is {short} short\n", "bad"))
                for x in lines:
                    bits.append((f"        {x}\n", ""))
                if not lines:
                    bits.append(("        Nothing Build Buddy tries raises it any further. Better gear, or more boxes ticked "
                                 "above, might.\n", "dim"))
        self.write(bits)
        self.use_btn.configure(state="normal" if plan.steps else "disabled")

    def apply(self):
        if not self.plan:
            return
        b = self.app.build                             # the same build, so Undo has the step before
        for k in ("gifts", "base", "levels", "skills", "gear", "buffs"):
            setattr(b, k, getattr(self.plan.build, k))
        self.destroy()
        self.app.mark_dirty()


class Companions(Dialog):
    """The nine animal companions beside each other (companions.py): training, a target, and who does which job best."""
    COLS = (("dmg", "Damage a round", 120), ("lasts", "Rounds it lasts", 120), ("ac", "AC", 60), ("hp", "HP", 60), ("ab", "Attack", 150))

    def __init__(self, app):
        import companions as CP
        super().__init__(app, "Animal companions", "980x760")
        self.CP, s = CP, CP.setup(app.build)
        self.own = list(s["own"])
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 4))
        self.vars = {}
        app.label(top, "Training").pack(side="left")
        self.style = tk.StringVar(value=s["style"])
        self.style_box = ttk.Combobox(top, textvariable=self.style, values=CP.styles(), state="readonly", width=16, font=app.font)
        self.style_box.pack(side="left", padx=(8, 14))
        for key, text in (("ac", "Target's AC"), ("ab", "Attacker's AB")):
            app.label(top, text).pack(side="left")
            v = self.vars[key] = tk.StringVar(value=str(s[key]))
            tk.Entry(top, textvariable=v, width=5, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font,
                     justify="center").pack(side="left", padx=(8, 14), ipady=2)
        app.info(top, CP.LASTS + "\n\n" + CP.NOTES).pack(side="left")
        ticks = tk.Frame(self, bg=PANEL)
        ticks.pack(fill="x", padx=14)
        app.label(ticks, "Fighting", font=app.small).pack(side="left")
        self.foe = ttk.Combobox(ticks, values=list(CP.FOES.values()), state="readonly", width=20, font=app.small)
        self.foe.set(CP.FOES[s["foe"]])
        self.foe.pack(side="left", padx=(8, 4))
        self.foe_note = app.label(ticks, "", DIM, app.small)
        self.foe_note.pack(side="left", padx=(0, 12))
        self.foe.bind("<<ComboboxSelected>>", lambda e: (self.foe.selection_clear(), self.draw()))
        for key, text in (("flank", "It's flanking (sneak attacks count)"),):
            v = self.vars[key] = tk.BooleanVar(value=s[key])
            b = tk.Checkbutton(ticks, text=text, variable=v, command=self.draw, bg=PANEL, fg=TEXT, selectcolor=BG,
                               activebackground=PANEL, activeforeground=TEXT, disabledforeground=DIM, font=app.small)
            b.pack(side="left", padx=(0, 12))
        self.about = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(940))
        self.about.pack(fill="x", padx=14, pady=(4, 0))
        self.warning = app.label(self, "", WARN, app.small, anchor="w", justify="left", wraplength=S(940))
        self.warning.pack(fill="x", padx=14)
        self.picks = tk.Frame(self, bg=PANEL)
        self.picks.pack(fill="x", padx=14)
        self.best = app.label(self, "", TEXT, app.bold, anchor="w", justify="left", wraplength=S(940))
        self.best.pack(fill="x", padx=14, pady=8)
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        app.button(bar, "Save with the build", self.save).pack(side="left")
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.more = app.label(self, "", TEXT, app.small, anchor="nw", justify="left", wraplength=S(940))
        self.more.pack(fill="x", padx=14, pady=(8, 0))
        self.keep_at_bottom(bar, self.more)
        self.tree = ttk.Treeview(self, columns=[c for c, _, _ in self.COLS], show="tree headings", selectmode="browse", height=9)
        for c, t, w in (("#0", "Animal", 180),) + self.COLS:
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=S(w), anchor="w", stretch=c == "#0")
        self.tree.pack(fill="both", expand=True, padx=14)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show())
        self.style_box.bind("<<ComboboxSelected>>", lambda e: (self.style_box.selection_clear(), self.draw_picks(), self.draw()))
        for key in ("ac", "ab"):
            self.vars[key].trace_add("write", lambda *a: self.draw())
        p = R.Planner(app.data, app.build)
        self.nums = N.Buffed(p, p.last_level()) if p.last_level() else None      # Call of the Wild counts your Con with buffs
        self.draw_picks()
        self.draw()

    def now(self):
        """What's on screen, or None while a number isn't one."""
        out = {"style": self.style.get(), "own": self.own, "flank": self.vars["flank"].get(), "animal": self.CP.setup(self.app.build)["animal"],
               "foe": next(k for k, x in self.CP.FOES.items() if x == self.foe.get())}
        for key in ("ac", "ab"):
            t = self.vars[key].get().strip()
            if not t.isdigit() or not 0 < int(t) <= 200:
                return None
            out[key] = int(t)
        return out

    def draw_picks(self):
        """The training feats to tick, for "My own picks"."""
        for w in self.picks.winfo_children():
            w.destroy()
        self.picks.configure(height=1)
        if self.style.get() != self.CP.OWN:
            return
        for i, (n, (epic, cat, text)) in enumerate(self.CP.TRAINING.items()):
            v = tk.BooleanVar(value=n in self.own)
            c = tk.Checkbutton(self.picks, text=f"{n}{' (epic)' if epic else ''}: {text}", variable=v, bg=PANEL, fg=TEXT,
                               selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=self.app.small, anchor="w",
                               command=lambda n=n: self.toggle(n))
            c.var = v
            c.grid(row=i % 8, column=i // 8, sticky="w", padx=(0, 16))

    def toggle(self, n):
        if n in self.own:
            self.own.remove(n)
        elif n in self.CP.picks(self.own + [n], self.nums.classes.get("Ranger", 0) if self.nums else 0):
            self.own.append(n)
        else:
            messagebox.showinfo(APP_NAME, "You have no training pick left for that one: untick another first.", parent=self)
            self.draw_picks()
        self.draw()

    def draw(self):
        s, CP = self.now(), self.CP
        self.tree.delete(*self.tree.get_children())
        self.more.configure(text="")
        if s is None:
            self.best.configure(text="Type whole numbers for the AC and the attack bonus, like 40.")
            return
        import copy
        b = copy.copy(self.app.build)
        b.overrides = dict(b.overrides, companion=s)
        self.t = t = CP.Table(self.nums, b) if self.nums else None
        if not t or not t.level:
            self.best.configure(text="Animal companions are for Druids, and Rangers from level 4. Pick your classes on the Build tab first.")
            return
        self.foe.configure(state="readonly" if t.beast else "disabled")
        self.foe_note.configure(text="" if t.beast else "(the bonuses are for Beast-Masters)")
        self.about.configure(text=t.about() + (f"  Training: {', '.join(t.training)}." if t.training and s["style"] != CP.OWN else "") + "  " + t.buffed("Badger"))
        self.warning.configure(text=t.warning)
        self.best.configure(text="\n".join(f"{job}: {who}, {why}" for job, who, why in t.best()))
        for c, dmg, lasts in t.rows:
            self.tree.insert("", "end", iid=c.animal, text=c.animal, values=(f"{dmg:.0f}", f"{lasts:.1f}", c.ac, c.hp, dict(c.lines())["Attack"].split(",")[0]))
        self.more.configure(text="Click an animal for its numbers.")

    def show(self):
        c = next((r[0] for r in self.t.rows if r[0].animal in self.tree.selection()), None)
        if c:
            self.more.configure(text=c.animal + "\n" + "\n".join(f"{a}: {b}" for a, b in c.lines()))

    def save(self):
        s = self.now()
        if s:
            self.CP.save(self.app.build, **s)
            self.destroy()
            self.app.mark_dirty()


class DamageRound(Dialog):
    """Hit chance and damage per round against a target's AC (the user's idea, 2026-12-18). The maths is damage.py; the
    damage lines are the ones ticked on the Numbers tab."""

    def __init__(self, app, numbers, concealment=False):
        """concealment: start on the concealment list instead of the AC."""
        import damage as DM
        super().__init__(app, "Damage per round", "820x600")
        self.DM, self.n = DM, numbers
        ac, on = DM.setup(app.build)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 4))
        app.label(top, "Target's AC").pack(side="left")
        self.ac = tk.StringVar(value=str(ac or 50))
        e = tk.Entry(top, textvariable=self.ac, width=6, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font,
                     justify="center")
        e.pack(side="left", padx=8, ipady=2)
        e.focus_set()
        e.select_range(0, "end")
        e.bind("<Return>", lambda ev: self.save())
        self.modes = {}
        for m, less in DM.modes(numbers).items():
            v = self.modes[m] = tk.BooleanVar(value=m in on)
            tk.Checkbutton(top, text=f"{m} ({less} AB, +1 attack)", variable=v, command=self.draw, bg=PANEL, fg=TEXT,
                           selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=app.small)\
                .pack(side="left", padx=(8, 0))
        app.info(top, "How it's worked out: a 1 always misses and a 20 always hits. A roll in your critical range needs a "
                      "second roll that reaches the target's AC.\n\n"
                      "Concealment is a separate roll on every attack, even a 20. With Blind-Fight you get a second try at it.\n\n"
                      "On a critical, your weapon's damage and its bonuses multiply, elemental damage too. Sneak attack and "
                      "massive criticals are added once.\n\n" + DM.NOT_COUNTED).pack(side="left", padx=8)
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(2, 0))
        app.label(row, "Target's concealment").pack(side="left")
        self.levels = {t: c for c, t in DM.CONCEALMENT}
        self.conceal = tk.StringVar(value=dict(DM.CONCEALMENT).get(DM.target_concealment(app.build), DM.CONCEALMENT[0][1]))
        cb = ttk.Combobox(row, textvariable=self.conceal, state="readonly", width=38, values=[t for _, t in DM.CONCEALMENT], font=app.small)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda ev: self.draw())
        if concealment:
            cb.focus_set()
        self.weak = app.button(row, "", lambda: Debuffs(app, numbers, self.draw))
        self.weak.pack(side="left", padx=8)
        self.head = app.label(self, "", TEXT, app.bold, anchor="w", justify="left", wraplength=S(780))
        self.head.pack(fill="x", padx=14, pady=(6, 0))
        self.blind = app.label(self, "", TEXT, app.small, anchor="w", justify="left", wraplength=S(780))
        self.blind.pack(fill="x", padx=14)
        self.sub = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(780))
        self.sub.pack(fill="x", padx=14, pady=(0, 6))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        app.button(bar, "Save with the build", self.save).pack(side="left")
        app.label(bar, "Shows it on the Numbers tab.", DIM, app.small).pack(side="left", padx=8)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.notes = app.label(self, "", DIM, app.small, anchor="nw", justify="left", wraplength=S(780))
        self.notes.pack(fill="x", padx=14, pady=(6, 0))
        self.other = app.label(self, "", TEXT, app.font, anchor="w", justify="left", wraplength=S(780))
        self.other.pack(fill="x", padx=14, pady=(8, 0))
        self.keep_at_bottom(bar, self.notes, self.other)
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill="both", expand=True, padx=14)
        self.tree = ttk.Treeview(box, columns=("ab", "hit", "crit", "avg"), show="tree headings", selectmode="none", height=6)
        for c, t, w in (("#0", "Attack", 360), ("ab", "AB", 70), ("hit", "Hits", 80), ("crit", "Criticals", 90),
                        ("avg", "Average damage", 130)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=S(w), anchor="w", stretch=c == "#0")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.ac.trace_add("write", lambda *a: self.draw())
        self.draw()

    def target(self):
        t = self.ac.get().strip()
        return int(t) if t.isdigit() and 0 < int(t) < 1000 else None

    def on(self):
        return [m for m, v in self.modes.items() if v.get()]

    def draw(self):
        import debuffs as DB
        DM, b, ac = self.DM, self.app.build, self.target()
        less = DB.totals(b, self.n)[0]
        self.weak.configure(text=f"Debuffs: -{less} AC" if less else "Debuffs…")
        self.tree.delete(*self.tree.get_children())
        if ac is None:
            self.head.configure(text="Type the target's AC: a whole number, like 50.")
            for w in (self.sub, self.notes, self.other, self.blind):
                w.configure(text="")
            return
        conceal = self.levels[self.conceal.get()]
        r = DM.per_round(b, self.n, ac - less, self.on(), conceal=conceal)
        self.head.configure(text=f"About {int(r.total)} damage a round {DM.against(ac, conceal, less)}" if r.damage_known else
                            f"Your chance to hit {DM.against(ac, conceal, less)}")
        self.blind.configure(text=DM.about_concealment(self.n, conceal))
        held = DM.weapons(b, self.n)
        said = [f"{w.name}{'' if w.slot in ('Main hand', 'Unarmed') else ' (' + w.slot.lower() + ')'}: {DM.short(w)}" for w in held]
        if held and not any(w.ticked for w in held):
            said.append("No damage lines ticked on the Numbers tab, so this is the weapon alone: tick the ones that apply to count them")
        self.sub.configure(text=". ".join(said) + ("." if said else ""))
        for a in r.attacks:
            self.tree.insert("", "end", text=a.what, values=(f"{a.ab:+d}", DM.percent(a.hits), DM.percent(a.crits),
                                                             f"{a.average:.1f}" if r.damage_known else "-"))
        near = [x for x in range(ac - 10, ac + 11, 5) if x > 0]
        if r.damage_known:
            self.other.configure(text="Other ACs:   " + "     ".join(
                f"{x}: {int(DM.per_round(b, self.n, x - less, self.on(), conceal=conceal).total)}" for x in near))
        self.notes.configure(text=" ".join(dict.fromkeys([x for x in (DM.about_size(self.n, "AB"),) if x] + r.notes + [DM.NOT_COUNTED])))

    def save(self):
        ac = self.target()
        if ac is None:
            return
        self.DM.save_setup(self.app.build, ac, self.on(), self.levels[self.conceal.get()])
        self.destroy()
        self.app.mark_dirty()


class EnemyHits(Dialog):
    """How often an enemy hits you, by their AB (the user, 2027-01-02). The maths is damage.Taken."""

    def __init__(self, app, numbers):
        import damage as DM
        super().__init__(app, "How often you're hit", "720x440")
        self.DM, self.n = DM, numbers
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 4))
        app.label(top, "Enemy's AB").pack(side="left")
        self.ab = tk.StringVar(value=str(DM.enemy_ab(app.build) or 50))
        e = tk.Entry(top, textvariable=self.ab, width=6, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font, justify="center")
        e.pack(side="left", padx=8, ipady=2)
        e.focus_set()
        e.select_range(0, "end")
        e.bind("<Return>", lambda ev: self.save())
        app.info(top, "An enemy hits when a d20 roll plus their AB reaches your AC. A 1 always misses and a 20 always hits. Each of their "
                      "attacks in a round is 5 AB lower than the last.\n\nConcealment is a separate roll on every attack, even a 20. "
                      "An enemy with Blind-Fight gets a second try at it.\n\n" + DM.TAKEN_NOT_COUNTED).pack(side="left", padx=8)
        self.weak = app.button(top, "", lambda: Debuffs(app, numbers, self.draw))
        self.weak.pack(side="left", padx=8)
        self.head = app.label(self, "", TEXT, app.bold, anchor="w", justify="left", wraplength=S(680))
        self.head.pack(fill="x", padx=14, pady=(6, 6))
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        app.button(bar, "Save with the build", self.save).pack(side="left")
        app.label(bar, "Shows it on the Numbers tab.", DIM, app.small).pack(side="left", padx=8)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.notes = app.label(self, "", TEXT, app.small, anchor="nw", justify="left", wraplength=S(680))
        self.notes.pack(fill="x", padx=14, pady=(8, 0))
        self.keep_at_bottom(bar, self.notes)
        self.tree = ttk.Treeview(self, columns=("ab", "hit", "blind"), show="tree headings", selectmode="none", height=4)
        for c, t, w in (("#0", "Their attack", 160), ("ab", "AB", 70), ("hit", "Hits you", 110), ("blind", "Hits you, with Blind-Fight", 240)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=S(w), anchor="w", stretch=c == "#0")
        self.tree.pack(fill="both", expand=True, padx=14)
        self.ab.trace_add("write", lambda *a: self.draw())
        self.draw()

    def enemy(self):
        t = self.ab.get().strip().lstrip("+")
        return int(t) if t.isdigit() and 0 < int(t) < 1000 else None

    def draw(self):
        import debuffs as DB
        DM, ab, less = self.DM, self.enemy(), DB.totals(self.app.build, self.n)[1]
        self.weak.configure(text=f"Debuffs: -{less} AB" if less else "Debuffs…")
        self.tree.delete(*self.tree.get_children())
        if ab is None:
            self.head.configure(text="Type the enemy's AB: a whole number, like 50.")
            self.notes.configure(text="")
            return
        hits = DM.Taken(self.n, ab, less)
        self.head.configure(text=hits.round_text())
        for name, row in zip(("First", "Second", "Third", "Fourth"), hits.rows):
            self.tree.insert("", "end", text=name, values=(f"{row[0]:+d}", DM.percent(row[1]), DM.percent(row[2])))
        self.notes.configure(text="\n".join(hits.lines()))

    def save(self):
        ab = self.enemy()
        if ab is None:
            return
        self.DM.save_enemy_ab(self.app.build, ab)
        self.destroy()
        self.app.mark_dirty()


class Debuffs(Dialog):
    """What you and your friends put on the enemy to lower their AC and AB (the user, 2027-01-02). The list and the numbers are
    debuffs.py's. done: called once it's saved, for the window this was opened from."""

    def __init__(self, app, numbers, done=None):
        import debuffs as DB
        super().__init__(app, "Debuffs on the enemy", "860x680")
        self.DB, self.done, self.rows = DB, done, {}
        picks, ac, ab = DB.saved(app.build)
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 6))
        app.label(top, "Click what the enemy has on them.", TEXT, app.font).pack(side="left")
        app.info(top, "Lower AC makes you hit more often, and lower AB makes them hit you less. Your own AC and AB don't change.\n\n" +
                 DB.STACKS).pack(side="left", padx=8)
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        app.button(bar, "Save with the build", self.save).pack(side="left")
        app.button(bar, "Clear all", self.clear).pack(side="left", padx=8)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.sum = app.label(self, "", TEXT, app.bold, anchor="w")
        self.sum.pack(fill="x", padx=14, pady=(8, 0))
        more = tk.Frame(self, bg=PANEL)
        more.pack(fill="x", padx=14, pady=(8, 0))
        app.label(more, "Anything else:", TEXT, app.small).pack(side="left")
        self.more = []
        for v, text in ((ac, "off their AC"), (ab, "off their AB")):
            var = tk.StringVar(value=str(v or ""))
            tk.Entry(more, textvariable=var, width=4, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font,
                     justify="center").pack(side="left", padx=(12, 4), ipady=2)
            app.label(more, text, TEXT, app.small).pack(side="left")
            var.trace_add("write", lambda *a: self.add_up())
            self.more.append(var)
        self.keep_at_bottom(bar, self.sum, more)
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill="both", expand=True, padx=14)
        t = self.tree = ttk.Treeview(box, columns=("ac", "ab", "about"), show="tree headings", selectmode="browse", height=8)
        for c, text, w in (("#0", "Debuff", 250), ("ac", "AC", 50), ("ab", "AB", 50), ("about", "What can stop it", 320)):
            t.heading(c, text=text, anchor="w")
            t.column(c, width=S(w), anchor="w", stretch=c == "about")
        sb = ttk.Scrollbar(box, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        t.tag_configure("group", foreground=ACCENT, font=app.bold)
        t.tag_configure("on", foreground=OK)
        groups = {}
        for r in DB.listing(app.build, numbers):
            if r.who not in groups:
                groups[r.who] = t.insert("", "end", text="From your build, at this level" if r.who == "own" else "From a friend, at their best", open=True, tags=("group",))
            iid = t.insert(groups[r.who], "end", values=(f"-{r.ac}" if r.ac else "", f"-{r.ab}" if r.ab else "", r.about))
            self.rows[iid] = r
            self.show(iid)
        t.bind("<Button-1>", lambda e: self.toggle(t.identify_row(e.y)))
        t.bind("<space>", lambda e: self.toggle(t.focus()))
        self.add_up()

    def show(self, iid):
        r = self.rows[iid]
        self.tree.item(iid, text=("\u2611 " if r.on else "\u2610 ") + r.name, tags=("on",) if r.on else ())

    def toggle(self, iid):
        if iid in self.rows:
            r = self.rows[iid]
            r.on = not r.on
            self.show(iid)
            for other, x in self.rows.items():             # the same ability from another Knight: one or the other
                if r.on and x.on and x.name == self.DB.PAIRS.get(r.name):
                    x.on = False
                    self.show(other)
            self.add_up()

    def clear(self):
        for iid, r in self.rows.items():
            r.on = False
            self.show(iid)
        for v in self.more:
            v.set("")

    def extra(self):
        return [min(50, int(v.get())) if v.get().strip().isdigit() else 0 for v in self.more]

    def add_up(self):
        on = [r for r in self.rows.values() if r.on]
        ac, ab = self.extra()
        said = self.DB.words(ac + sum(r.ac for r in on), ab + sum(r.ab for r in on))
        self.sum.configure(text=f"Together: {said}" if said else "Nothing on the enemy yet.")

    def save(self):
        self.DB.save(self.app.build, {r.name: r.who for r in self.rows.values() if r.on}, *self.extra())
        self.destroy()
        self.app.mark_dirty()
        if self.done:
            self.done()


class RaiseNumber(Dialog):
    """"What could raise this?" (the user's idea, 2026-12-18): every legal change goals.py finds that raises AB, AC or a
    save, with what it costs. The search runs in the background; "Try it" applies one as an undoable change."""

    def __init__(self, app, key="AB"):
        import goals as GO
        super().__init__(app, "What could raise this?", "900x620")
        self.GO, self.run, self.options = GO, 0, {}
        self.info_lbl = None
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(12, 4))
        app.label(top, "Raise").pack(side="left")
        self.keys = {GO.NAMES[k][0].upper() + GO.NAMES[k][1:]: k for k in GO.RAISES}
        self.which = tk.StringVar(value=next(t for t, k in self.keys.items() if k == key))
        cb = ttk.Combobox(top, textvariable=self.which, state="readonly", width=22, values=list(self.keys))
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: (cb.selection_clear(), self.search()))
        # with no gear typed in, plan for the usual +12 (the user: "Assume +12 ability scores from buffs/gear")
        worn = any((v or {}).get("text") for v in (app.build.gear or {}).values())
        goals, full = GO.targets(app.build)                # the same footing as the build's goals, when it has some
        self.full = tk.BooleanVar(value=full if goals else not worn and not app.buffs_on())
        tk.Checkbutton(top, text="Assume +12 to every ability from gear and buffs", variable=self.full, command=self.search,
                       bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL, activeforeground=TEXT,
                       font=app.small).pack(side="left", padx=(8, 0))
        app.info(top, "Build Buddy tries changes on a copy of your full build: feats, abilities, Gifts, skills, buffs and "
                      "class levels. It keeps the ones that raise the number and don't break a rule.\n\n"
                      "Each gain is for that change alone, on top of the build as it is now. They don't all add up: "
                      "many buffs don't stack with each other, and two feats can want the same slot.\n\n"
                      + GO.NOT_COVERED).pack(side="left", padx=4)
        import damage as DM
        self.DM, self.target = DM, tk.Frame(self, bg=PANEL)          # only for damage per round
        app.label(self.target, "Target's AC").pack(side="left")
        self.ac = tk.StringVar(value=str(DM.setup(app.build)[0] or GO.DEFAULT_AC))
        e = tk.Entry(self.target, textvariable=self.ac, width=6, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font, justify="center")
        e.pack(side="left", padx=8, ipady=2)
        app.label(self.target, "Concealment").pack(side="left")
        self.levels = {t: c for c, t in DM.CONCEALMENT}
        self.conceal = tk.StringVar(value=dict(DM.CONCEALMENT).get(DM.target_concealment(app.build), DM.CONCEALMENT[0][1]))
        cc = ttk.Combobox(self.target, textvariable=self.conceal, state="readonly", width=38, values=list(self.levels), font=app.small)
        cc.pack(side="left", padx=8)
        cc.bind("<<ComboboxSelected>>", lambda ev: self.search())
        app.button(self.target, "Search", self.search).pack(side="left")
        e.bind("<Return>", lambda ev: self.search())
        self.head = app.label(self, "", TEXT, app.bold, anchor="w", justify="left", wraplength=S(860))
        self.head.pack(fill="x", padx=14, pady=(4, 0))
        self.sub = app.label(self, "", DIM, app.small, anchor="w", justify="left", wraplength=S(860))
        self.sub.pack(fill="x", padx=14, pady=(0, 6))
        box = tk.Frame(self, bg=PANEL)
        box.pack(fill="both", expand=True, padx=14)
        self.tree = ttk.Treeview(box, columns=("gain", "cost", "others"), show="tree headings", selectmode="browse",
                                 height=8)
        for c, t, w in (("#0", "Change", 270), ("gain", "Gain", 50), ("cost", "What it takes", 330),
                        ("others", "Also changes", 180)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=S(w), anchor="w", stretch=c in ("#0", "cost"))
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.tag_configure("group", foreground=ACCENT, font=app.bold)
        self.tree.tag_configure("enough", foreground=OK)
        self.tree.bind("<<TreeviewSelect>>", self.show)
        self.tree.bind("<Double-1>", lambda e: self.tree.identify_row(e.y) in self.options and self.apply())
        bar = tk.Frame(self, bg=PANEL)
        bar.pack(fill="x", padx=14, pady=10)
        self.try_btn = app.button(bar, "Try it", self.apply, state="disabled")
        self.try_btn.pack(side="left")
        self.done_lbl = app.label(bar, "Undo (Ctrl+Z in the main window) puts it back.", DIM, app.small)
        self.done_lbl.pack(side="left", padx=8)
        app.button(bar, "Close", self.destroy).pack(side="right")
        self.detail = app.label(self, "", TEXT, app.small, anchor="nw", justify="left", wraplength=S(860), height=4)
        self.detail.pack(fill="x", padx=14, pady=(8, 0))
        self.keep_at_bottom(bar, self.detail)
        self.search()

    def destroy(self):
        self.run += 1                                  # stops a search that's still going
        super().destroy()

    def search(self):
        import threading
        self.run += 1
        run, GO = self.run, self.GO
        key = self.keys[self.which.get()]
        build = GO.clone(self.app.build)               # the search never touches the build on screen
        full, data = self.full.get(), self.app.data
        self.target.pack_forget()
        if key == "DPR":
            self.target.pack(fill="x", padx=14, pady=4, before=self.head)
            ac = self.ac.get().strip()
            if not ac.isdigit() or not 0 < int(ac) < 1000:
                self.ac.set(str(GO.DEFAULT_AC))
            self.DM.save_setup(build, int(self.ac.get()), [], self.levels[self.conceal.get()])
        self.options = {}
        self.tree.delete(*self.tree.get_children())
        self.try_btn.configure(state="disabled")
        self.detail.configure(text="")
        self.head.configure(text="Trying changes…")
        self.sub.configure(text="This takes a few seconds, longer for saves.")
        box = {"say": ""}

        def work():
            try:
                box["found"] = GO.raise_options(data, build, key, lambda t: box.update(say=t),
                                                lambda: self.run != run, full)
            except GO.Stopped:
                pass
            except Exception as e:                      # say so, rather than "Trying changes" for ever
                box["error"] = f"{type(e).__name__}: {e}"

        t = threading.Thread(target=work, daemon=True)

        def wait():
            if self.run != run:
                return
            if t.is_alive():
                if box["say"]:
                    self.head.configure(text="Trying changes…   " + box["say"])
                self.after(150, wait)
            elif "error" in box:
                self.head.configure(text="Something went wrong. Please report it:")
                self.sub.configure(text=box["error"])
            else:
                self.fill(key, full, *box["found"])
        t.start()
        self.after(150, wait)

    def fill(self, key, full, options, now, weapon):
        GO = self.GO
        name = GO.NAMES[key]
        self.head.configure(text=f"{name[0].upper() + name[1:]} now: {now}" if options or now else "Pick classes first.")
        goal = GO.targets(self.app.build)[0].get(key)
        short = goal - now if goal else 0
        if goal and now:
            self.head.configure(text=self.head.cget("text") + f"   Goal: {goal} " +
                                (f"({short} short)" if short > 0 else "\u2713"))
        said = ["Full build, with your gear and buffs"]
        if full:
            said[0] += " and +12 to every ability"
        if weapon:
            said.append(f"no weapon on the Gear tab, so it counts a plain {weapon}")
        if key in ("AC", "ACx") and not (self.app.build.gear.get("Armour") or {}).get("text") and \
                not (self.app.build.gear.get("Armour") or {}).get("base"):
            said.append("no armour on the Gear tab: armour limits how much Dex counts")
        if key == "DPR":
            said.append(GO.DPR_COUNTS)
            if not self.levels[self.conceal.get()]:
                said.append(GO.TRY_CONCEALMENT)
            if not now and not options:
                said.append("this shape's damage isn't covered yet")
        self.sub.configure(text=". ".join(x[0].upper() + x[1:] for x in said) + ".")
        for g in GO.GROUPS:
            mine = [o for o in options if o.group == g]
            if not mine:
                continue
            top = self.tree.insert("", "end", text=f"{g} ({len(mine)})", open=True, tags=("group",))
            for o in mine:
                iid = self.tree.insert(top, "end", text=o.title, values=(f"{o.gain:+g}", o.cost, o.others_text()),
                                       tags=("enough",) if 0 < short <= o.gain else ())
                self.options[iid] = o
        if not options and now:
            self.detail.configure(text="Nothing found that raises it without breaking a rule.")
        elif options:
            self.detail.configure(text="Click a line for the details. Each gain is for that change alone." +
                                  (f"\nGreen lines reach your goal of {goal} on their own."
                                   if any(0 < short <= o.gain for o in options) else ""))

    def show(self, e=None):
        o = self.options.get((self.tree.selection() or ("",))[0])
        self.try_btn.configure(state="normal" if o else "disabled")
        if not o:
            return
        lines = [f"{o.gain:+g}  {o.title}", f"Takes: {o.cost}." ]
        if o.others:
            lines.append(f"Also changes: {o.others_text()}.")
        if o.notes:
            lines.append("Note: " + "; ".join(o.notes) + ".")
        self.detail.configure(text="\n".join(lines))

    def apply(self):
        o = self.options.get((self.tree.selection() or ("",))[0])
        if not o:
            return
        b = self.app.build                             # the same build, so Undo has the step before
        for k in ("gifts", "base", "levels", "skills", "gear", "buffs"):
            setattr(b, k, getattr(o.build, k))
        self.app.mark_dirty()
        self.done_lbl.configure(text=f"Applied: {o.title}. Undo (Ctrl+Z in the main window) puts it back.", fg=OK)
        self.search()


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


class ClassColour(Dialog):
    """A class's colour on the Levels list (classcolours.py). A click shows it straight away."""

    def __init__(self, app, cls):
        super().__init__(app, f"{cls}'s colour", "380x250")
        self.cls = cls
        app.label(self, f"Pick a colour for your {cls} levels", TEXT, app.bold).pack(anchor="w", padx=14, pady=(12, 2))
        app.label(self, "It's saved with the build. The rows get a soft shade of it.", DIM, app.small).pack(anchor="w", padx=14)
        grid = tk.Frame(self, bg=PANEL)
        grid.pack(anchor="w", padx=10, pady=8)
        self.boxes = {}
        for i, (name, colour) in enumerate(CC.PALETTE.items()):
            edge = tk.Frame(grid, bg=PANEL, padx=S(3), pady=S(3))
            edge.grid(row=i // 6, column=i % 6, padx=S(2), pady=S(2))
            b = tk.Button(edge, bg=colour, activebackground=colour, relief="flat", bd=0, width=4, cursor="hand2",
                          command=lambda c=colour: self.pick(c))
            b.pack()
            self.boxes[colour] = edge
        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x", padx=14)
        app.button(row, "Custom…", self.custom).pack(side="left")
        app.button(row, "Automatic", lambda: self.pick(None)).pack(side="left", padx=6)
        low = tk.Frame(self, bg=PANEL)
        low.pack(fill="x", padx=14, pady=10)
        tk.Checkbutton(low, text="Show class colours", variable=app.colour_var, command=app.set_class_colours, bg=PANEL,
                       fg=TEXT, selectcolor=BG, activebackground=PANEL, activeforeground=TEXT, font=app.font, bd=0,
                       highlightthickness=0).pack(side="left")
        app.button(low, "Close", self.destroy).pack(side="right")
        self.mark()

    def now(self):
        return R.Planner(self.app.data, self.app.build).class_colours().get(self.cls)

    def mark(self):
        for colour, edge in self.boxes.items():
            edge.configure(bg=TEXT if colour == self.now() else PANEL)

    def pick(self, colour):
        """None: Build Buddy picks."""
        self.app.build.class_colours.pop(self.cls, None)
        self.app.build.class_colours.update(CC.clean({self.cls: colour}))
        if colour and not self.app.colour_var.get():         # picking one says you want to see it
            self.app.colour_var.set(True)
            self.app.set_class_colours()
        self.app.mark_dirty()
        self.mark()

    def custom(self):
        colour = colorchooser.askcolor(self.now(), parent=self, title=f"{self.cls}'s colour")[1]
        if colour:
            self.pick(colour)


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
    """Choose a feat for one slot (feathelp.py): the feats under headings on the left, and what the one you point at does on the
    right. Three switches, remembered: headings, feats you can't take here, descriptions (agreed with the user, 2026-12-30)."""

    def __init__(self, app, level, key, kind, cid):
        import feathelp
        what = "general" if kind == "general" else f"{app.data.classes[cid]['name']} bonus"
        super().__init__(app, f"Level {level}: {what} feat", "940x660")
        self.level, self.key = level, key
        self.slot = feathelp.Slot(R.Planner(app.data, app.build), level, key, kind, cid)
        self.rows, self.shut, self.shown, self.more = {}, set(), None, False
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=10, pady=(10, 4))
        app.label(top, "Search", DIM).pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(top, textvariable=self.q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(side="left", fill="x", expand=True, padx=8, ipady=3)
        e.focus_set()
        ticks = tk.Frame(self, bg=PANEL)
        ticks.pack(fill="x", padx=10, pady=(0, 6))
        self.vars = {}
        for name, text, start in (("feat_groups", "In groups", True), ("feat_all", "Also feats I can't take here", False),
                                  ("feat_text", "Descriptions", True)):
            v = self.vars[name] = tk.BooleanVar(value=app.settings.get(name, start))
            ttk.Checkbutton(ticks, text=text, variable=v, command=lambda n=name: self.switch(n)).pack(side="left", padx=(0, 16))
        self.pane = tk.PanedWindow(self, orient="horizontal", bg=PANEL, sashwidth=5, bd=0)
        self.pane.pack(fill="both", expand=True, padx=10)
        lf = tk.Frame(self.pane, bg=PANEL)
        self.lst = ttk.Treeview(lf, show="tree", selectmode="browse")
        self.lst.tag_configure("head", foreground=ACCENT, font=app.bold)
        self.lst.tag_configure("bad", foreground=DIM)
        self.lst.tag_configure("warn", foreground=WARN)
        self.lst.tag_configure("point", background=HOVER_BG)
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.lst.yview)
        self.lst.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.lst.pack(side="left", fill="both", expand=True)
        self.pane.add(lf, width=S(380), minsize=S(220), stretch="always")
        self.detail = tk.Text(self.pane, bg=BG, fg=TEXT, relief="flat", wrap="word", font=app.font, padx=S(12), pady=S(8), cursor="arrow")
        ST.links_dont_select(self.detail)
        self.detail.tag_configure("bad", foreground=ERROR)
        self.detail.tag_configure("dim", foreground=DIM, font=app.small)
        self.detail.tag_configure("small", font=app.small)
        self.detail.tag_configure("head", font=app.big, foreground=ACCENT, spacing3=S(6))
        self.detail.tag_configure("link", foreground=INFO)
        self.detail.tag_bind("link", "<Button-1>", lambda e: self.toggle_more())
        self.detail.tag_bind("link", "<Enter>", lambda e: self.detail.configure(cursor="hand2"))
        self.detail.tag_bind("link", "<Leave>", lambda e: self.detail.configure(cursor="arrow"))
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=10, pady=10)
        self.keep_at_bottom(bot)
        self.go = app.button(bot, "Take this feat", self.take)
        self.go.pack(side="right")
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        self.hint = app.label(bot, "", DIM, app.small)
        self.hint.pack(side="left")
        self.lst.bind("<<TreeviewSelect>>", self.picked)
        self.lst.bind("<Motion>", self.point)
        self.lst.bind("<Leave>", lambda e: self.light(""))
        self.lst.bind("<ButtonRelease-1>", self.fold)
        self.lst.bind("<Double-1>", lambda e: self.take() if self.lst.identify_row(e.y) in self.rows else None)
        self.lst.bind("<Return>", lambda e: self.take())
        e.bind("<Return>", self.first)
        e.bind("<Down>", self.first)
        self.q.trace_add("write", lambda *a: self.fill())
        self.layout()
        self.fill()

    def switch(self, name):
        self.app.settings[name] = bool(self.vars[name].get())
        if name == "feat_text":
            self.layout()
        else:
            self.fill()

    def layout(self):
        if self.vars["feat_text"].get():
            self.pane.add(self.detail, minsize=S(240), stretch="always")
        else:
            self.pane.forget(self.detail)
        self.hint.configure(text="Point at a feat to see what it does. Double-click to take it." if self.vars["feat_text"].get()
                            else "Double-click a feat to take it.")

    def fill(self):
        t, q = self.lst, self.q.get().strip()
        keep = (self.selected() or self.app.build.levels[self.level - 1]["feats"].get(self.key))
        t.delete(*t.get_children())
        self.rows = {}

        def add(under, r):
            missing = ("   " + "; ".join(r["why"])) if not r["can"] else ""
            i = t.insert(under, "end", iid=str(r["id"]), text=(r["label"] if under.startswith("family") else r["name"]) + missing,
                         tags=("bad",) if not r["can"] else ("warn",) if r["warn"] else ())
            self.rows[i] = r
        groups = self.slot.rows(q, self.vars["feat_all"].get(), self.vars["feat_groups"].get())
        for g, rows in groups:
            top = t.insert("", "end", iid="group " + g, text=g, open="group " + g not in self.shut, tags=("head",)) if g else ""
            for r in rows:
                if "family" in r:
                    fam = t.insert(top, "end", iid="family " + r["family"], text=f"{r['family']}  ({len(r['rows'])} to choose from)",
                                   open="open family " + r["family"] in self.shut, tags=() if r["can"] else ("bad",))
                    for x in r["rows"]:
                        add(fam, x)
                else:
                    add(top, r)
        if not groups:
            t.insert("", "end", iid="none", text="Nothing found." if q else "No feat fits here yet.", tags=("bad",))
        if keep is not None and t.exists(str(keep)):
            t.selection_set(str(keep))
            t.see(str(keep))
        else:
            self.picked()

    def fold(self, e):
        """A click anywhere on a heading folds it, not only on its little arrow; and folded stays folded while you search."""
        i = self.lst.identify_row(e.y)
        if not i or i in self.rows or i == "none":
            return
        if "indicator" not in str(self.lst.identify_element(e.x, e.y)):
            self.lst.item(i, open=not self.lst.item(i, "open"))
        is_open = bool(self.lst.item(i, "open"))
        mark, on = (i, not is_open) if i.startswith("group") else ("open " + i, is_open)
        (self.shut.add if on else self.shut.discard)(mark)
        self.lst.selection_remove(i)

    def selected(self):
        sel = self.lst.selection()
        return int(sel[0]) if sel and sel[0] in self.rows else None

    def first(self, e=None):
        """Enter or Down in the search box: on to the first feat found."""
        i = next(iter(self.rows), None)
        if i:
            self.lst.focus_set()
            self.lst.selection_set(i)
            self.lst.focus(i)
            self.lst.see(i)
        return "break"

    def point(self, e):
        i = self.lst.identify_row(e.y)
        self.light(i)
        if i:
            self.lst.configure(cursor="hand2")
            self.show(i)

    def light(self, i):
        """Light up the row under the mouse. (tkinter has no method for a tree's tag add / remove.)"""
        t = self.lst
        t.tk.call(t, "tag", "remove", "point")
        if i:
            t.tk.call(t, "tag", "add", "point", (i,))

    def picked(self, e=None):
        fid = self.selected()
        name = self.app.data.feat_name(fid) if fid is not None else ""
        self.go.configure(text=f"Take {name}" if name else "Take this feat", state="normal" if name else "disabled")
        if fid is not None:
            self.show(str(fid))
        elif self.shown is None:
            self.write([("Point at a feat to see what it does.", "dim")])

    def toggle_more(self):
        self.more = not self.more
        was, self.shown = self.shown, None
        self.show(was)

    def show(self, i):
        """What the feat (or family, or heading) at this row does."""
        if i == self.shown or i is None:
            return
        if i.startswith("family "):
            name = i[7:]
            import feathelp
            words = feathelp.SHORT.get(name, "")
            self.shown = i
            return self.write([(name + "\n", "head"), (words + "\n\n" if words else "", ""), ("Click it to see them all.", "dim")])
        if i not in self.rows:
            return
        self.shown = i
        a = self.slot.about(int(i))
        out = [(a["name"] + "\n", "head")]
        out += [(("\u2717 " if not a["can"] else "! ") + r + "\n", "bad") for r in a["why"]]
        out += [("\n", "")] * bool(a["why"])
        if a["short"]:
            out.append((a["short"] + "\n\n", ""))
        out.append(("Needs: " + a["requires"] + "\n\n", "dim"))
        if a["short"]:
            out.append(("Less" if self.more else "More\u2026", "link"))
            if self.more:
                out += [("\n\nThe game's own words:\n", "dim"), (a["text"], "small")]
        else:
            out.append((a["text"], "small"))
        self.write(out)

    def write(self, parts):
        t = self.detail
        t.configure(state="normal")
        t.delete("1.0", "end")
        for words, tag in parts:
            t.insert("end", words, tag)
        t.configure(state="disabled")

    def take(self):
        fid = self.selected()
        if fid is None:
            return
        self.app.build.levels[self.level - 1]["feats"][self.key] = fid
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


def gear_recipes():
    """The gear recipes copied from Arelith Buddy (gear.recipes())."""
    return G.recipes()


class Enchanter(Dialog):
    """Dweomercraft an item (wiki Dweomercraft page): pick aspects within the item's free motes, see the gold, and
    imbue them - the lines are added to the item's text, so Numbers and the Overview read them like any property."""

    def __init__(self, app, slot):
        super().__init__(app, f"Enchant: {slot}", "760x660")
        import enchant as EN
        self.EN, self.slot = EN, slot
        app._gear_save()
        p = R.Planner(app.data, app.build)
        self.p = p
        self.bench = EN.Workbench(app.build, slot)
        self.item, self.weapon, self.prepared = self.bench.item, self.bench.weapon, self.bench.prepared
        import assembly as AT
        self.stacks = AT.applies(slot, self.item.base)      # ammunition and thrown weapons: gold for each one
        self.stack = tk.StringVar(value="1" if not self.stacks else "500" if slot == "Ammo" else "50")
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=12, pady=(10, 4))
        app.label(top, f"{self.item.name or slot}", ACCENT, app.bold).pack(anchor="w")
        lr = tk.Frame(top, bg=PANEL)
        lr.pack(anchor="w", pady=(2, 2))
        app.label(lr, "Your level now", DIM, app.small).pack(side="left")
        lcb = ttk.Combobox(lr, values=[str(i) for i in range(1, (p.last_level() or 1) + 1)], state="readonly", width=4, height=16)
        lcb.pack(side="left", padx=(6, 6))
        app.info(lr, "Higher levels give more motes and Dweomercraft tiers. Not at the build's last level yet? Pick the level your "
                     "character is in game, to see what you can enchant now. It's saved with the build, and starts at the level you "
                     "picked on the Numbers tab.").pack(side="left")
        self.tier_lbl = app.label(top, "", DIM, app.small, justify="left", wraplength=S(720))
        self.tier_lbl.pack(anchor="w")
        self._at_level(app.craft_level())
        lcb.set(str(self.level))
        lcb.bind("<<ComboboxSelected>>", lambda e: (lcb.selection_clear(), app.set_craft_level(int(lcb.get())),
                                                    self._at_level(int(lcb.get())), self._aspect_changed()))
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

    def _at_level(self, lv):
        """Everything here is for your character at this level."""
        self.level, self.nums = lv, N.Numbers(self.p, lv)
        self.tier, self.kind, parts = self.EN.tier(self.nums)
        why = ", ".join(f"{w}: {v} tier{'s' if v > 1 else ''}" for w, v in parts)
        self.tier_lbl.configure(text=f"Your Dweomercraft tier: {self.tier} ({self.kind}: {why})" if self.tier else
                                "Your Dweomercraft tier: 0 (caster levels, crafting feats or 10 Craft Mastery hard ranks give one)")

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
            self.ilr_lbl.configure(text=f"A crafted Tier {rt} rune makes the item need level {need}, and your character is level "
                                        f"{self.level}. You can still add it, but your character can't use the item until then.")
            self.ilr_lbl.pack(anchor="w")
        else:
            self.ilr_lbl.pack_forget()

    def _cap(self):
        r = self.rune.get()
        self.bench.rune_tier = int(r.split()[1].rstrip(":")) if r and r != "(none)" else 0
        self.bench.who, self.bench.can_read, self.bench.stack = self._crafter()[:2], self._reads(), self._stack()
        return self.bench.cap(), self.bench.runed()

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

    def add(self):
        lbl, a = self._current()
        if not a:
            return
        choice = self.choice.get()
        why, gone = self.bench.refuse(a, choice)
        if why:
            self.note.configure(text="Can't add: " + why + ".", fg=ERROR)
            return
        self.bench.put(lbl, a, choice)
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
        total_m, total_g, each, over = self.bench.costs()
        for i, ((lbl, _, _, m, line), g) in enumerate(zip(self.prepared, each)):
            self.lst.insert("", "end", iid=str(i), values=(f"{lbl}   ->  {line}", m, f"{g:,}"))
        room = f" of {cap['free']} free motes" if cap["free"] >= 0 else f" motes (the item is {-cap['free']} over its cap)"
        self.tot_lbl.configure(text=f"Prepared: {total_m}{room}, {total_g:,} gold" +
                               (f" for {self._stack():,}" if self.stacks else "") +
                               ("  - too many motes for this item" if over else ""), fg=ERROR if over else TEXT)
        self.imbue_btn.configure(state="disabled" if over or not self.prepared and not self.bench.rune_tier else "normal")
        lbl, a = self._current()
        if a is not None:
            n = a.get("note", "") if a else ""
            self.note.configure(text=(f"{lbl}: {n}" if n else ""), fg=DIM)

    def imbue(self):
        self._cap()                                    # the workbench hears who's enchanting
        if not self.bench.imbue(self.app.build):
            return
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
        line = tk.Frame(top, bg=PANEL)
        line.pack(anchor="w")
        app.label(line, "Essences and weapon spells stored on a template.", DIM, app.small).pack(side="left")
        app.info(line, "An assembly template holds essences and weapon spells, and goes on a bundle of ammunition or "
                       "thrown weapons.\n\nFrom the Arelith wiki, partly tested in game.").pack(side="left")
        names = [t["name"] for t in AT.data()["templates"]]
        self.tpl = tk.StringVar(value=saved.get("name") if saved.get("name") in names else "Stable")
        self.lv = tk.StringVar(value=str(saved.get("level") or app.craft_level()))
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
        app.label(bot, f"{len(self.all)} recipes fit this slot.", DIM, app.small).pack(side="left")
        app.info(bot, "Recipes from the Arelith wiki, via Arelith Buddy's crafting data.").pack(side="left")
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
        self.app.build.gear[self.slot] = G.recipe_item(self.shown[sel[0]])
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
            reading = "; ".join(G.item_bits(G.Item(self.slot(), line)))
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
    """Load a build from the Top-Rated builds or the older Build Compendium (both saved in data\\builds)."""
    last = "top"                     # the list shown last time

    def __init__(self, app, pick=None):
        """pick(build, name): hand the chosen build over instead of importing it (Compare)."""
        super().__init__(app, "Compare with a build" if pick else "Import a build", "820x600")
        self.pick = pick
        import compendiums as C
        self.C = C
        self.which = CompendiumPicker.last
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x", padx=12, pady=(10, 0))
        self.tabs = {}
        for c in C.COMPENDIUMS:
            b = app.button(top, ("\u2b50 " if c["key"] == "top" else "") + c["label"],
                           lambda k=c["key"]: self.show(k))
            b.pack(side="left", padx=(0, 6))
            self.tabs[c["key"]] = b
        self.about = app.label(self, "", DIM, app.small, justify="left")
        self.about.pack(anchor="w", padx=12, pady=(6, 0))
        hint = tk.Frame(self, bg=PANEL)
        hint.pack(anchor="w", padx=12, pady=(6, 4))
        app.label(hint, "Double-click a build to compare with it. Sheets can be out of date." if pick else
                  "Double-click a build to import it. Sheets can be out of date: check the Problems tab after.",
                  DIM, app.small).pack(side="left")
        app.info(hint, "A build's levels, classes, feats, starting stats, Gifts and skills come in.\n\nThe build's "
                       "Notes get the builder's own notes, what the importer changed or had to guess, and the "
                       "sheet's own HP / AB / AC, to compare with the Numbers tab.").pack(side="left")
        self.q = tk.StringVar()
        e = tk.Entry(self, textvariable=self.q, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat", font=app.font)
        e.pack(fill="x", padx=12, pady=4, ipady=3)
        e.focus_set()
        self.lst = tk.Listbox(self, bg=BG, fg=TEXT, selectbackground=SELECTED_BG, relief="flat", highlightthickness=0,
                              font=app.font, activestyle="none")
        self.lst.pack(fill="both", expand=True, padx=12, pady=4)
        self.lst.bind("<Double-1>", lambda e: self.take())
        self.status = app.label(self, "", DIM, app.small)
        bot = tk.Frame(self, bg=PANEL)
        bot.pack(fill="x", padx=12, pady=10)
        self.status.pack(anchor="w", padx=12)
        self.keep_at_bottom(bot, self.status)
        app.button(bot, "Compare" if pick else "Import", self.take).pack(side="right")
        app.button(bot, "Cancel", self.destroy).pack(side="right", padx=8)
        app.button(bot, "Open sheet", self.open_sheet).pack(side="right")
        if not pick:
            app.button(bot, "My own spreadsheet…", self.own_sheet).pack(side="left")
        self.update_btn = app.button(bot, "Update from Google Sheets", self.update_top)
        self.q.trace_add("write", lambda *a: self.fill())
        self.show(self.which)

    def show(self, key):
        self.which = CompendiumPicker.last = key
        c = next(x for x in self.C.COMPENDIUMS if x["key"] == key)
        for k, b in self.tabs.items():
            b.configure(bg=SELECTED_BG if k == key else HOVER_BG, fg=ACCENT if k == key else TEXT)
        self.items = [(label, rows, link, I.sheet_title(rows, "")) for label, rows, link in self.C.load(key, self.app.data)]
        when = self.C.saved_on(key)
        self.about.configure(text=f"{c['about']}: {len(self.items)} builds" + (f", saved {when}." if when else ".") +
                             ("" if self.items else "\nNot downloaded yet: click Update from Google Sheets."
                              if key == "top" else ""))
        if key == "top":
            self.update_btn.pack(side="left", padx=8)
        else:
            self.update_btn.pack_forget()
        self.fill()

    def fill(self):
        q = self.q.get().lower()
        self.shown = [it for it in self.items if q in (it[0] + " " + it[3]).lower()]
        self.lst.delete(0, "end")
        for label, rows, link, title in self.shown:
            self.lst.insert("end", label + (f"   \u2014   {title}" if title and title not in label else ""))

    def own_sheet(self):
        app = self.app
        self.destroy()
        SheetImport(app)

    def open_sheet(self):
        sel = self.lst.curselection()
        if sel:
            import webbrowser
            webbrowser.open(self.shown[sel[0]][2])

    def update_top(self):
        """Download the Top-Rated builds again, in the background (the window stays usable)."""
        import queue
        import threading
        q = queue.Queue()
        self.update_btn.configure(state="disabled")

        def work():
            try:
                q.put(("done", self.C.update_top_rated(lambda t: q.put(("say", t)))))
            except Exception as e:           # no internet, a sheet no longer public, a changed layout...
                q.put(("fail", str(e)))
        threading.Thread(target=work, daemon=True).start()

        def poll():
            if not self.winfo_exists():
                return
            try:
                while True:
                    kind, what = q.get_nowait()
                    if kind == "say":
                        self.status.configure(text=what, fg=DIM)
                    elif kind == "done":
                        self.status.configure(text=f"Updated: {what[1]} builds from {what[0]} class sheets.", fg=OK)
                        self.update_btn.configure(state="normal")
                        self.show("top")
                        return
                    else:
                        self.status.configure(text=f"Couldn't update: {what}. The saved builds are unchanged.",
                                              fg=ERROR)
                        self.update_btn.configure(state="normal")
                        return
            except queue.Empty:
                pass
            self.after(150, poll)
        poll()

    def take(self):
        sel = self.lst.curselection()
        if not sel:
            return
        label, rows, link, title = self.shown[sel[0]]
        group, tab = self.C.split_label(label)
        name = (f"{title} ({tab})" if self.which == "top" else title) if re.search(r"\d", title or "") else label
        b, notes = I.from_rows(self.app.data, rows, name, tab=tab)
        if self.pick:
            self.destroy()
            self.pick(b, name)
            return
        old = self.C.outdated(label)
        b.notes = ((f"This build is {old}: some of it may no longer work.\n\n" if old else "") +
                   (b.notes + "\n\n" if b.notes else "") + f"Imported from {group} ({tab}): {link}")
        self.app.build, self.app.path, self.app.dirty = b, None, True
        self.app.sel_level = 1
        self.destroy()
        self.app.refresh()


class SheetImport(Dialog):
    """A build from the player's own spreadsheet: cells pasted from Google Sheets / Excel, or a .xlsx / .csv file."""

    def __init__(self, app):
        super().__init__(app, "Import my own spreadsheet", "720x560")
        self.tabs, self.file = [], None
        app.label(self, "Paste a Google Sheets link, or copy the build's cells (select them all, Ctrl+C) and paste\n"
                        "them in the box below with Ctrl+V. Or open the sheet saved as a file: .xlsx or .csv.",
                  font=app.font, justify="left").pack(anchor="w", padx=12, pady=(10, 2))
        hint = tk.Frame(self, bg=PANEL)
        hint.pack(anchor="w", padx=12, pady=(0, 6))
        app.label(hint, "Every builder lays out their sheet differently, so this is best effort: an unusual\n"
                        "layout may come in with gaps or mistakes. Anything Build Buddy can't read goes in\n"
                        "the build's Notes. Always check the result against the sheet.", DIM, app.small,
                  justify="left").pack(side="left")
        app.info(hint, "Build Buddy reads sheets laid out like the Build Compendium's: a row per level with its "
                       "class, feats and ability increase. It also reads the race, starting stats, Gifts and skills "
                       "when the sheet has them in the Compendium's places; otherwise set those yourself.").pack(side="left")
        linkrow = tk.Frame(self, bg=PANEL)
        linkrow.pack(fill="x", padx=12, pady=(2, 4))
        app.label(linkrow, "Link", DIM, app.small).pack(side="left", padx=(0, 6))
        self.link = tk.StringVar()
        ent = tk.Entry(linkrow, textvariable=self.link, bg=BG, fg=TEXT, insertbackground=TEXT, relief="flat",
                       font=app.small)
        ent.pack(side="left", fill="x", expand=True, ipady=3)
        ent.bind("<Return>", lambda e: self.fetch())
        self.fetch_btn = app.button(linkrow, "Fetch", self.fetch)
        self.fetch_btn.pack(side="left", padx=(6, 0))
        app.info(linkrow, "A Google Sheets link someone shared (the sheet must be shared as \"Anyone with the link\"). "
                          "Build Buddy downloads the whole sheet; pick the tab with the build if it has several.\n\n"
                          "Only a screenshot? Ask the builder for the link: it imports the real sheet.")\
            .pack(side="left", padx=4)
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

    def fetch(self):
        """Download the linked Google Sheet (in the background, so the window doesn't freeze)."""
        import threading
        import tempfile
        import compendiums as CM
        link = self.link.get().strip()
        if not CM.sheet_from_link(link):
            messagebox.showwarning(APP_NAME, "That isn't a Google Sheets link. They look like\n"
                                   "https://docs.google.com/spreadsheets/d/...", parent=self)
            return
        self.fetch_btn.config(state="disabled")
        self.file_lbl.config(text="Fetching the sheet…")
        box = {}

        def work():
            try:
                box["path"] = CM.download_link(link, tempfile.mkdtemp(prefix="bb_sheet_"))
            except (OSError, ValueError) as e:
                box["error"] = str(e)

        def wait():
            if t.is_alive():
                self.after(200, wait)
                return
            if not self.winfo_exists():
                return
            self.fetch_btn.config(state="normal")
            if "error" in box:
                self.file_lbl.config(text="")
                messagebox.showwarning(APP_NAME, "Build Buddy couldn't fetch that sheet.\n\n" + box["error"], parent=self)
                return
            self.open_file(box["path"], shown="Google Sheet")

        t = threading.Thread(target=work, daemon=True)
        t.start()
        self.after(200, wait)

    def open_file(self, path=None, shown=None):
        path = path or filedialog.askopenfilename(parent=self, title="Open your build's spreadsheet",
                                                  filetypes=[("Spreadsheets", "*.xlsx *.csv *.tsv *.txt"),
                                                             ("All files", "*.*")])
        if not path:
            return
        self.shown = shown
        try:
            tabs = I.tabs_from_file(path)
        except (ValueError, OSError) as e:
            messagebox.showwarning(APP_NAME, f"Build Buddy couldn't read that file: {e}", parent=self)
            return
        # the tabs that look like a build first
        tabs = sorted(tabs, key=lambda t: -I.level_rows(self.app.data, t[1]))
        if I.from_export(self.app.data, tabs):                 # Build Buddy's own: nothing to choose
            tabs = [t for t in tabs if t[0] in ("Build", I.DATA_TAB)]
        self.file, self.tabs = path, tabs
        self.text.delete("1.0", "end")
        self.text.edit_modified(False)
        self.file_lbl.config(text=shown or os.path.basename(path))
        if len(tabs) > 1 and not any(t[0] == I.DATA_TAB for t in tabs):
            self.tab_box.config(values=[t[0] for t in tabs])
            self.tab_var.set(tabs[0][0])
            self.tab_box.pack(side="right")
        else:
            self.tab_box.pack_forget()

    def rows(self):
        """(name, rows) to import: the picked file's tab, or the pasted text."""
        if self.file:
            for name, rows in self.tabs:
                if name == self.tab_var.get() or len(self.tabs) == 1 or self.tabs[-1][0] == I.DATA_TAB:
                    return I.sheet_title(rows, getattr(self, "shown", None) or
                                         os.path.splitext(os.path.basename(self.file))[0]), rows
            return None, []
        rows = I.rows_from_text(self.text.get("1.0", "end-1c"))
        return I.sheet_title(rows), rows

    def take(self):
        import compendiums as CM
        pasted = self.text.get("1.0", "end-1c").strip()
        if not self.file and CM.sheet_from_link(pasted) and "\n" not in pasted:     # a link in the big box
            self.link.set(pasted)
            self.text.delete("1.0", "end")
            self.fetch()
            return
        if not self.file and not pasted and CM.sheet_from_link(self.link.get()):    # a link not fetched yet
            self.fetch()
            return
        name, rows = self.rows()
        mine = I.from_export(self.app.data, self.tabs) if self.file else None
        if mine:
            b, notes, edited = mine
            app = self.app
            app.build, app.path, app.dirty = b, None, True
            app.sel_level = 1
            self.destroy()
            app.refresh()
            messagebox.showinfo(APP_NAME, f"Imported \"{b.name}\" from a Build Buddy spreadsheet, with its gear and buffs." +
                                ("\n\nIts Build tab was changed after it was exported, so the levels, feats, skills and "
                                 "starting stats were read from there. Check them, and the Problems tab." if edited else "") +
                                (f"\n\n{len(notes)} thing(s) to check are in the build's Notes (bottom left)." if notes else ""),
                                parent=app.root)
            return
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
                               if notes else "") + "\n\nCheck it against the sheet: race, starting stats, Gifts and skills are the parts most "
                            "likely to be missed or misread. The Problems tab shows anything that breaks the rules "
                            "(sheets can be out of date).",
                            parent=app.root)
