"""Export to spreadsheet (the user's idea, 2026-12-20): the build as an .xlsx file for Excel or Google Sheets.

Builders share builds as sheets, but typing one in is work, so most hold only classes, feats and a few numbers. Build
Buddy knows the rest. The first tab keeps the Build Compendium's layout (so people know it, and importer.py reads it);
the others have the numbers with their breakdowns, every level, the skills, gear, buffs and spells.

A hidden tab holds the whole build, so importing the file gives it back with its gear and buffs. If someone has changed
the first tab since, importer.from_export reads the changes from there and keeps the rest. No tkinter here."""
import re
import textwrap

import rules as R
import bb_numbers as N
import buffs as BF
import casting as CA
import classlines as CLL
import damage as DM
import enchant as EN
import essences as ES
import gear as G
import importer as I
import levelguide as LG
import shopping as SH
import spells as SP
import xlsxwrite as X
from sharetext import HOME

DARK, MID, PALE, DIM, RED = "1F3A4D", "E3EBF1", "F6F8FA", "6B7785", "B3261E"
# a colour per class of the build, the most levels first
CLASS_FILLS = ["CFE2F3", "FCE5CD", "D9EAD3", "EAD1DC", "FFF2CC", "D9D2E9"]
HEADER = dict(bold=True, colour="FFFFFF", fill=DARK, align="center", wrap=True)
SAVES = ("Fort", "Ref", "Will")


def _title(sh, text, sub=""):
    sh.put(0, 1, text, bold=True, size=16, colour=DARK)
    sh.heights[0] = 26
    if sub:
        sh.put(1, 1, sub, colour=DIM)


# (key, what the tick box says, on by default). ON_BUILD_TAB go on the Build tab (the user, 2026-12-20)
PARTS = [("gear_list", "Gear: what each slot uses and adds", False), ("runes", "Runes you added to your gear", False),
         ("breakdowns", "AC and AB breakdowns: what each number is made of", False),
         ("numbers", "Numbers", True), ("levels", "Level by level", True), ("skills", "Skills", True), ("gear", "Gear", True),
         ("buffs", "Buffs", True), ("spells", "Spells", True), ("notes", "Notes", True)]
ON_BUILD_TAB = ("gear_list", "runes", "breakdowns")
DEFAULT = [k for k, _, on in PARTS if on]


def short_parts(parts, items):
    """A breakdown as builders write one: [("Boots (dodge)", 1), ("Haste (dodge)", 4), ("Tumble", 6)]. Worn items go by
    their slot, the same source twice is added up, and zeroes are left out. The Numbers tab has the full wording."""
    slots = {}
    for s in G.SLOTS:
        name = items[s].name
        if name and "hand" not in s:
            slots[name] = "Rings" if slots.get(name) == "Ring 1" else s
    out = {}
    for what, v in parts:
        m = re.match(r"(Armour bonus|Shield|Deflection|Natural|Dodge) \((.+)\)$", what)
        if m and slots.get(m.group(2)) == "Armour" and m.group(1) == "Armour bonus":
            what = "Armour bonus"
        elif m:
            who = slots.get(m.group(2)) or re.sub(r" \(.*|: \+\d.*", "", m.group(2))
            what = f"{who} ({m.group(1).split()[0].lower()})"
        elif what == "Base attack bonus":
            what = "BAB"
        elif what == "Attack bonus":
            what = "Weapon attack bonus"
        elif not re.search(r"\((armour max \d+|natural|shield|ranged|Weapon Finesse|melee)\)$", what):
            name = re.sub(r" \(.*", "", what)
            what = slots.get(name, name)
        out[what] = out.get(what, 0) + v
    return [(k, v) for k, v in out.items() if v]


class Maker:
    def __init__(self, data, build, version="", parts=None):
        self.parts = set(DEFAULT if parts is None else parts)
        if "notes" not in self.parts and build.notes:          # left out means left out: of the hidden tab too
            build = R.Build.from_json(build.to_json())
            build.notes = ""
        self.d, self.b, self.version = data, build, version
        p = self.p = R.Planner(data, build)
        self.last = p.last_level()
        self.naked, self.geared = N.Numbers(p, self.last), N.Geared(p, self.last)
        self.buffed_on = BF.any_on(build.buffs)
        self.worn = any(self.geared.gear.worn(s) for s in G.SLOTS)
        self.n = N.Buffed(p, self.last) if self.buffed_on else self.geared
        self.total = "buffed" if self.buffed_on else "with gear" if self.worn else "naked"
        self.how = {"buffed": "With gear and buffs" if self.worn else "With buffs", "with gear": "With gear",
                    "naked": "Without gear or buffs"}[self.total]
        self.classes = sorted(self.n.classes.items(), key=lambda x: -x[1])
        self.fills = {c: CLASS_FILLS[i % len(CLASS_FILLS)] for i, (c, _) in enumerate(self.classes)}

    def class_at(self, lv):
        cid, n = self.p.class_level_at(lv)
        return self.d.classes[cid]["name"], n

    # ------------------------------------------------------------ the Compendium's layout
    def build_tab(self):
        """Columns B-F (level, class, feats, feats, ability), H-I (skill, points) and M-O (starting stats) are where the
        importer looks (importer.EXPORT_COLUMNS): keep them there."""
        p, b, n = self.p, self.b, self.n
        sh = X.Sheet("Build", [2, 7, 20, 34, 34, 9, 2, 20, 9, 8, 9, 2, 17, 9, 8, 10, 12, 2, 22, 24], freeze=3, colour=DARK)
        who = [" / ".join(f"{c} {k}" for c, k in self.classes), p.race_label() if p.race() else "",
               R.ALIGNMENT_NAMES.get(b.alignment, "") if b.alignment else "", b.deity or ""]
        _title(sh, (b.name or "My build").strip(), "  ·  ".join(x for x in who if x))
        sh.row(2, 1, ["Level", "Class", "Feats", "Bonus feats", "Ability"], **HEADER)
        sh.row(2, 7, [f"Skillpoints: {p.skill_points_total()}", "Points", "Ranks", "Total"], **HEADER)
        sh.row(2, 12, ["Starting Stats", "Start", "", f"Level {self.last}", self.total.capitalize()], **HEADER)
        sh.row(2, 18, ["Numbers", self.how], **HEADER)
        for i in range(1, self.last + 1):
            r, lv = i + 2, b.levels[i - 1]
            cls, _ = self.class_at(i)
            kinds = {k: kind for k, kind, _ in p.slots_at(i)}

            def names(bonus):
                return " + ".join(self.d.feat_name(f) for k, f in lv["feats"].items() if (kinds.get(k) == "bonus") == bonus)
            sh.put(r, 1, i, align="center", box=True, fill=PALE)
            sh.put(r, 2, cls, box=True, fill=self.fills[cls])
            sh.put(r, 3, names(False), box=True, wrap=True)
            sh.put(r, 4, names(True), box=True, wrap=True)
            sh.put(r, 5, lv.get("increase") or "", box=True, align="center", bold=True)
        r = 3
        for s, ranks in sorted(b.skills.items()):
            sk = self.d.skill_by_name.get(s)
            if sk and ranks:
                sh.put(r, 7, s, box=True)
                sh.row(r, 8, [ranks * (1 if p.is_class_skill(sk["id"]) else 2), ranks], box=True, align="center")
                sh.put(r, 10, n.skill(s)[0], box=True, align="center", bold=True)
                r += 1
        start = p.start_abilities()
        gifted = {a for g, a in R.ABILITY_GIFTS.items() if g in b.gifts}
        long = {v: k.title() for k, v in I.ABILITY_WORDS.items() if len(k) > 3}
        for i, a in enumerate(R.ABILITIES):
            sh.put(3 + i, 12, long[a], box=True)
            sh.row(3 + i, 13, [start[a], "Gift" if a in gifted else "", n.hard[a]], box=True, align="center")
            sh.put(3 + i, 16, n.ab[a], box=True, align="center", bold=True)
        r = 10
        for what, rows in (("Gifts", b.gifts), ("Domains", b.domains if "Cleric" in n.classes else []),
                           ("School", [b.school] if b.school and "Wizard" in n.classes else []),
                           ("Status", [b.status] if b.status and b.status != "Free" else [])):
            if rows:
                sh.put(r, 12, what, bold=True, colour=DARK)
                for i, x in enumerate(rows):
                    sh.put(r + 1 + i, 12, x)
                r += len(rows) + 2
        bad = sum(1 for x in p.problems() if x.kind == "error")
        sh.put(r, 12, f"Made with Build Buddy {self.version}".strip() + f": {HOME}", italic=True, colour=DIM)
        sh.put(r + 1, 12, f"{bad} rule problem{'s' if bad != 1 else ''} left to fix" if bad else "No rule problems found",
               italic=True, colour=RED if bad else DIM)
        sh.put(r + 2, 12, "The PGCC has the final word.", italic=True, colour=DIM)
        for i, (k, v) in enumerate(self.main_numbers()):
            sh.put(3 + i, 18, k, box=True)
            sh.put(3 + i, 19, v, box=True, align="center", bold=True)
        # compact, in the room under the skills, stats and numbers: nothing is to the right, so long lines show in full
        r = max(r for r, row in sh.cells.items() if max(row) > 5) + 2
        if "gear_list" in self.parts and self.worn:
            sh.row(r, 7, ["Gear", "Item"] + [""] * 3 + ["What it adds"] + [""] * 7, **dict(HEADER, align="left", wrap=False))
            for s, name, adds in self.gear_rows():
                r += 1
                sh.put(r, 7, s)
                sh.put(r, 8, name, bold=True)
                lines = [x.replace("_", " ") for x in textwrap.wrap(adds.replace(" ", "_").replace(",_", ", "), 115,
                                                                    break_on_hyphens=False)] or [""]   # long: on in the next row
                sh.put(r, 12, lines[0])
                for more in lines[1:]:
                    r += 1
                    sh.put(r, 12, more)
            r += 2
        runes = EN.runes_added(b.gear) if "runes" in self.parts else {}
        if runes:
            sh.put(r, 7, "Runes added", bold=True, colour=DARK)
            sh.put(r, 8, ", ".join(f"{k} {x}{'s' if k > 1 else ''}" for x, k in runes.items()))
        if "breakdowns" in self.parts:                         # beside the Numbers
            sh.widths += [2, 30, 8, 2, 30, 8]
            wa = n.weapon_attack("Main hand")
            for c, what, (total, parts) in ((21, "AC", n.ac()[:2]),
                                            (24, "AB", (wa["ab"], wa["parts"]) if wa else n.attack_unarmed()[:2])):
                sh.row(2, c, [f"{what} Breakdown", ""], **HEADER)
                r = 3
                for label, v in self.short_parts(parts):
                    sh.put(r, c, label, box=True)
                    sh.put(r, c + 1, v, box=True, align="center")
                    r += 1
                sh.put(r, c, "Total", box=True, bold=True, fill=MID)
                sh.put(r, c + 1, X.Sum((3, c + 1), (r - 1, c + 1), total), box=True, bold=True, fill=MID, align="center")
        return sh

    def short_parts(self, parts):
        return short_parts(parts, self.geared.gear.items)

    def gear_rows(self):
        """[(slot, item, what it adds to the numbers)] for what's worn."""
        items, out = G.Gear(self.d, self.b.gear).items, []
        for s in G.SLOTS:
            it = items[s]
            if not (it.name or it.text.strip() or it.base):
                continue
            adds = G.numbers_text(it, [f for f in it.feats if self.feat_counts(s, f)])
            saved = (self.b.gear or {}).get(s) or {}
            extra = [f"{v} (essence)" for k, v in ES.of(saved, s).items() if v and k != "defensive"]
            kind = it.base if isinstance(it.base, str) and not it.base.isdigit() else ""
            name = it.name if it.name and it.name != s else kind or "Custom"
            if kind and kind.lower() not in name.lower() and len(name) + len(kind) < 30:      # only if it fits
                name += f" ({kind})"
            out.append((s, name, ", ".join([x for x in [adds] if x] + extra)))
        return out

    def feat_counts(self, slot, feat):
        """Does an item's bonus feat change a number? (Combat Casting doesn't; Toughness does.)"""
        def numbers(gear):
            m = N.Geared(self.p, self.last, gear)
            wa = [m.weapon_attack(s) or {} for s in ("Main hand", "Off hand")]
            return (m.hp()[0], m.ac()[0], [x[1] for x in m.saves()], m.spell_save_bonus()[0], m.attack_unarmed()[0],
                    [(x.get("seq"), x.get("damage"), x.get("crit")) for x in wa], [v for v, _ in m.all_skills().values()])
        full, less = G.Gear(self.d, self.b.gear), G.Gear(self.d, self.b.gear)
        less.items[slot].feats = [f for f in less.items[slot].feats if f != feat]
        return numbers(full) != numbers(less)

    def main_numbers(self):
        n = self.n
        wa = n.weapon_attack("Main hand")
        ab = sum(v for _, v in wa["parts"]) if wa else n.attack_unarmed()[0]
        out = [("HP", n.hp()[0]), ("AB", ab), ("AC", n.ac()[0]), ("Attacks", wa["seq"] if wa else n.attack_unarmed()[2])]
        if wa:
            out += [("Weapon", wa["weapon"]), ("Damage", wa["damage"]), ("Critical", wa["crit"])]
        else:
            fists = n.unarmed_damage() if hasattr(n, "gear") and DM.fights_unarmed(n) else None
            if fists:
                out += [("Weapon", "Unarmed"), ("Damage", fists["damage"]), ("Critical", fists["crit"])]
        for w in (DM.weapons(self.b, n, "auto") if wa or (hasattr(n, "gear") and DM.fights_unarmed(n)) else [])[:1]:
            out.append(("Average hit / critical", f"{int(w.hit)} / {int(w.crit)}"))
        vs = n.spell_save_bonus()[0]
        for (name, v, _), k in zip(n.saves(), SAVES):
            out.append((f"{name} (vs spells)" if vs[k] else name, f"{v} ({v + vs[k]})" if vs[k] else v))
        out.append(("BAB", self.p.bab(self.last)))
        for cls, (cl, _, _) in CA.all_caster_levels(n.classes, n.feats).items():
            out.append((f"{cls} caster level", cl))
        if n.spell_resistance()[0]:
            out.append(("Spell resistance", n.spell_resistance()[0]))
        if n.concealment()[0]:
            out.append(("Concealment", f"{n.concealment()[0]}%"))
        return out

    # ------------------------------------------------------------ every number with its breakdown
    def blocks(self):
        """[(title, total, [(what, value)], [notes])]: what the Numbers tab shows."""
        n, out = self.n, []

        def block(title, total, parts, notes=()):
            out.append((title, total, list(parts), list(notes)))
        block("Hit points", *n.hp())
        w = n.gear.weapon("Main hand")
        calls = [("Main hand", False), ("Main hand", True)] if w and w["double"] else [("Main hand", False), ("Off hand", False)]
        for slot, double in calls:
            wa = n.weapon_attack(slot, double_offhand=double)
            if wa:
                where = "other end" if double else slot.lower()
                block(f"Attack: {wa['weapon']} ({where})", sum(v for _, v in wa["parts"]), wa["parts"],
                      [f"Attacks: {wa['seq']}"])
                block(f"Damage: {wa['weapon']} ({where})", wa["damage"], wa["dparts"],
                      [f"+ {x}" for x in wa["extra"]] + [f"Critical {wa['crit']}"] +
                      [f"Only {x}" for x in n.gear.items[slot].vs] + list(wa["notes"]))
        ab, parts, seq = n.attack_unarmed()
        block("Attack: unarmed", ab, parts, [f"Attacks: {seq}"] + list(n.unarmed_notes()))
        fists = n.unarmed_damage() if hasattr(n, "gear") and not n.gear.weapon("Main hand") else None
        if fists:
            block("Damage: unarmed", fists["damage"], fists["dparts"],
                  [f"+ {x}" for x in fists["extra"]] + [f"Critical {fists['crit']}"] + list(fists["notes"]))
        block("Armour class", *n.ac())
        for name, v, parts in n.saves():
            block(name, v, parts)
        vs, parts = n.spell_save_bonus()
        if parts:
            block("Saves vs spells", " / ".join(str(x[1] + vs[k]) for x, k in zip(n.saves(), SAVES)), parts)
        CLL.draw(n, block)
        asf, parts = n.spell_failure()
        if parts:
            block("Arcane spell failure (%)", asf, parts)
        if n.other_lines():
            block("Other", "", [], n.other_lines())
        return out

    @staticmethod
    def attack(m):
        wa = m.weapon_attack("Main hand") if isinstance(m, N.Geared) else None
        return sum(v for _, v in wa["parts"]) if wa else ""

    def numbers_tab(self):
        sh = X.Sheet("Numbers", [2, 54, 16, 16, 20, 60], colour="3D85C6")
        _title(sh, "Numbers", f"At level {self.last}. The breakdowns are {self.how[0].lower() + self.how[1:]}. Most totals are "
                              "live sums, so you can try other amounts.")
        cols = [("Naked", self.naked)] + ([("With gear", self.geared)] if self.worn else []) + \
            ([(self.how, self.n)] if self.buffed_on else [])
        sh.row(3, 1, [""] + [c for c, _ in cols], **HEADER)
        rows = [("Hit points", lambda m: m.hp()[0]), ("Armour class", lambda m: m.ac()[0]),
                ("Attack with your weapon", self.attack), ("Attack unarmed", lambda m: m.attack_unarmed()[0])]
        rows += [(x[0], lambda m, i=i: m.saves()[i][1]) for i, x in enumerate(self.n.saves())]
        rows += [(f"{x[0]} vs spells", lambda m, i=i: m.saves()[i][1] + m.spell_save_bonus()[0][SAVES[i]])
                 for i, x in enumerate(self.n.saves())]
        r = 4
        for name, f in rows:
            vals = [f(m) for _, m in cols]
            if any(v != "" for v in vals):
                sh.put(r, 1, name, box=True)
                sh.row(r, 2, vals, box=True, align="center")
                r += 1
        r += 1
        for title, total, parts, notes in self.blocks():
            nums = [v for _, v in parts if not isinstance(v, str)]
            live = isinstance(total, int) and len(nums) == len(parts) > 0 and sum(nums) == total
            sh.row(r, 1, [title, X.Sum((r + 1, 2), (r + len(parts), 2), total) if live else total, "", "", ""],
                   bold=True, fill=MID)
            sh.put(r, 2, sh.cells[r][2][0], bold=True, fill=MID, align="left" if len(str(total)) > 15 else "center")
            r += 1
            for what, v in parts:
                sh.put(r, 1, what, wrap=True, valign="top")
                sh.put(r, 2, v, **({} if isinstance(v, str) else {"align": "center", "fmt": "+0;-0;0"}))
                r += 1
            for x in notes:
                sh.put(r, 1, x, colour=DIM)
                r += 1
            r += 1
        return sh

    # ------------------------------------------------------------ level by level
    def levels_tab(self):
        p, d = self.p, self.d
        sh = X.Sheet("Level by level", [2, 7, 20, 8, 9, 36, 44, 7, 8, 7, 7, 7, 9, 44, 44], freeze=3, colour="6AA84F")
        _title(sh, "Level by level", "What to pick at each level. BAB, hit points and saves are without gear or buffs.")
        sh.row(2, 1, ["Level", "Class", "Class level", "Ability", "Feats to pick", "Feats you get", "BAB", "HP", "Fort", "Ref",
                      "Will", "Skill points", "Skills to buy (and the ranks you'll have)", "Spells to learn"], **HEADER)
        buys, saved, _ = LG.plan_skills(p)
        for i in range(1, self.last + 1):
            lv = self.b.levels[i - 1]
            cls, k = self.class_at(i)
            m = N.Numbers(p, i)
            skills = ", ".join(f"{s} +{v} ({t})" for s, v, t in buys.get(i, []))
            if saved.get(i):
                skills += ("; " if skills else "") + (f"{saved[i]} left over" if i == self.last else f"save {saved[i]}")
            spells = "; ".join(f"{'Cantrips' if j == 0 else f'Level {j}'}: {', '.join(names) or f'{v} to pick'}"
                               for j, v, names in p.spells_learned(i))
            vals = [i, cls, k, lv.get("increase") or "", ", ".join(d.feat_name(f) for f in lv["feats"].values()),
                    ", ".join(d.feat_name(f) for f in LG.new_feats(p, i)), p.bab(i), m.hp()[0]] + \
                   [x[1] for x in m.saves()] + [p.skill_points_at(i), skills, spells]
            for c, v in enumerate(vals):
                wide = c in (4, 5, 12, 13)
                st = dict(box=True, valign="top", wrap=wide, align="left" if wide or c == 1 else "center")
                if c == 1:
                    st["fill"] = self.fills[cls]
                sh.put(i + 2, c + 1, v, **st)
        return sh

    def skills_tab(self):
        sh = X.Sheet("Skills", [2, 20, 10, 9, 9, 10, 12, 10, 90], freeze=3, colour="E69138")
        _title(sh, "Skills", f"{self.how}. Change a rank and the total follows.")
        sh.row(2, 1, ["Skill", "Class skill", "Points", "Ranks", "Ability", "Everything else", "Total", "Where it comes from"],
               **HEADER)
        for r, (s, (total, parts)) in enumerate(self.n.all_skills().items(), 3):
            sk = self.d.skill_by_name[s]
            mine, ranks = self.p.is_class_skill(sk["id"]), self.b.skills.get(s, 0)
            abil = sum(v for w, v in parts if w == sk["ability"])
            st = dict(box=True, align="center", valign="top", colour="222222" if ranks else DIM)
            sh.put(r, 1, s, **dict(st, align="left", bold=bool(ranks)))
            sh.row(r, 2, ["yes" if mine else "", ranks * (1 if mine else 2), ranks, abil, total - ranks - abil], **st)
            sh.put(r, 7, X.Sum((r, 4), (r, 6), total), **dict(st, bold=True))
            sh.put(r, 8, ", ".join(f"{w} {v:+d}" for w, v in parts if v), **dict(st, align="left", wrap=True))
        return sh

    def gear_tab(self):
        sh = X.Sheet("Gear", [2, 12, 28, 18, 56, 50, 9, 11], freeze=3, colour="A64D79")
        level, tier = SH.crafter(self.n, self.b)
        _title(sh, "Gear", f"Motes and gold are for the enchanting, by a level {level} crafter at Dweomercraft tier {tier}.")
        sh.row(2, 1, ["Slot", "Item", "Type", "Properties", "How to get it", "Motes", "Gold"], **HEADER)
        made = {e["slot"]: e for e in SH.entries(self.b, level, tier)}
        r = 3
        for s in G.SLOTS:
            it = (self.b.gear or {}).get(s) or {}
            base = it.get("base")
            if not (it.get("name") or it.get("text") or base):
                continue
            e, how = made.get(s), []
            if e:
                how = [e["how"]] + ([f"Rune: {e['rune']}"] if e["rune"] else []) + \
                    (["Enchant: " + "; ".join(e["get"])] if e["get"] else []) + \
                    [f"{k.title()} essence: {v}" for k, v in e["essences"].items()]
            kind = f"Armour, base AC {base}" if s == "Armour" and str(base).isdigit() else base or ""
            vals = [s, it.get("name") or "", kind, (it.get("text") or "").strip(), "\n".join(how),
                    e["motes"] if e else "", e["gold"] if e else ""]
            for c, v in enumerate(vals):
                sh.put(r, c + 1, v, box=True, valign="top", wrap=c in (1, 2, 3, 4), bold=c == 1,
                       align="center" if c > 4 else "left", **({"fmt": "#,##0"} if c == 6 else {}))
            r += 1
        if made:
            sh.put(r, 5, "Total", bold=True, align="right")
            for c, k in ((6, "motes"), (7, "gold")):
                sh.put(r, c, X.Sum((3, c), (r - 1, c), sum(e[k] for e in made.values())), bold=True, align="center", fmt="#,##0")
        return sh

    def buffs_tab(self):
        sh = X.Sheet("Buffs", [2, 44, 80, 18], freeze=3, colour="8E7CC3")
        _title(sh, "Buffs", "The buffs the numbers count.")
        sh.row(2, 1, ["Buff", "What it gives", "Where from"], **HEADER)
        st, n = self.b.buffs or {}, self.n
        cl = st.get("cl") or BF.best_caster_level(self.naked)
        rows = [(x, BF.describe(x, cl, self.last, n.feats | set(n.classes)), SP.source(self.d, n, x, BF.BUFFS[x][2])[1])
                for x in BF.active(st)]
        rows += [(e.get("name") or "Custom buff", "; ".join(x.strip() for x in e["text"].splitlines() if x.strip()), "custom")
                 for e in BF.custom_on(st)]
        rows += [(f"{a} from potions and the like", f"+{v} {a}", "") for a, v in (st.get("potions") or {}).items() if v]
        for i, row in enumerate(rows):
            for c, v in enumerate(row):
                sh.put(3 + i, 1 + c, v, box=True, wrap=True, valign="top", align="center" if c == 2 else "left")
        return sh

    def spells_tab(self, books):
        sh = X.Sheet("Spells", [2, 12, 12, 120], colour="45818E")
        _title(sh, "Spells", "How many spells a class knows is from the wiki.")
        r = 3
        for bk in books:
            cls = bk["class"]
            sh.put(r, 1, f"{cls} {self.n.classes[cls]}", bold=True, size=13, colour=DARK)
            sh.row(r + 1, 1, ["Spell level", "Slots a day", "Spells you picked" if bk["learns"] else "Spells you can cast"],
                   **HEADER)
            r += 2
            for lv, spells in bk["levels"].items():
                slots = bk["slots"].get(lv, (0, []))[0]
                if bk["learns"]:
                    names = self.p.spells_picked(cls, lv)
                    text = ", ".join(names) or ("(none picked yet)" if slots else "")
                else:
                    text = ", ".join(s["name"] + (f" ({dom} domain)" if dom else "") for s, why, dom in spells if not why)
                if text:
                    sh.row(r, 1, ["Cantrips" if lv == 0 else lv, slots], box=True, align="center", valign="top")
                    sh.put(r, 3, text, box=True, wrap=True, valign="top")
                    r += 1
            r += 1
        return sh

    def notes_tab(self):
        sh = X.Sheet("Notes", [2, 110], colour="999999")
        _title(sh, "Notes")
        for i, line in enumerate(self.b.notes.strip().splitlines()):
            sh.put(2 + i, 1, line, wrap=True, valign="top")
        return sh

    def data_tab(self, first):
        sh = X.Sheet(I.DATA_TAB, [100], hidden=True)
        sh.put(0, 0, "Build Buddy reads this tab when you import the spreadsheet: it's the whole build, gear and buffs "
                     "included. Leave it as it is.")
        sh.put(1, 0, I.DATA_MARK)
        sh.put(2, 0, "#" + I.fingerprint(rows_of(first)))
        for i, x in enumerate(I.pack_build(self.b)):
            sh.put(3 + i, 0, x)
        return sh

    def tabs(self):
        first = self.build_tab()
        out = [first] + [tab() for k, tab in (("numbers", self.numbers_tab), ("levels", self.levels_tab),
                                             ("skills", self.skills_tab)) if k in self.parts]
        if self.worn and "gear" in self.parts:
            out.append(self.gear_tab())
        if self.buffed_on and "buffs" in self.parts:
            out.append(self.buffs_tab())
        books = SP.spellbook(self.d, self.n, self.geared) if "spells" in self.parts else []
        if any(s for bk in books for s, _ in bk["slots"].values()):
            out.append(self.spells_tab(books))
        if (self.b.notes or "").strip():
            out.append(self.notes_tab())
        return out + [self.data_tab(first)]


def rows_of(sh):
    """A sheet's cells as the importer sees them: rows of text."""
    out = []
    for r in range(max(sh.cells) + 1):
        row = {c: v.value if isinstance(v, X.Sum) else "" if v is None else v for c, (v, _) in sh.cells.get(r, {}).items()}
        out.append([str(row.get(c, "")) for c in range(max(row) + 1)] if row else [])
    return out


def nothing_for(build, key):
    """Why ticking a part adds nothing to this build's spreadsheet, or ""."""
    if key in ("gear_list", "gear") and not any((v or {}).get("text") or (v or {}).get("name") or (v or {}).get("base")
                                                for v in (build.gear or {}).values()):
        return "nothing on the Gear tab yet"
    return "none added to your gear" if key == "runes" and not EN.runes_added(build.gear) else ""


def export(data, build, path, version="", parts=None):
    """Write the build to an .xlsx file, with the PARTS asked for. Raises ValueError when it has no classes yet, OSError when it can't be written."""
    if not R.Planner(data, build).last_level():
        raise ValueError("pick classes first")
    X.save(path, Maker(data, build, version, parts).tabs())
