"""Build Buddy on a phone: what the screens in mobile/ show and change, as plain JSON. The rules and the maths are the
desktop version's own files (rules.py, bb_numbers.py, gear.py...), run in the browser by Pyodide; this file only puts
them in the shape of a phone screen. No tkinter and no browser in here, so test_rules.py can test it."""
import base64
import io
import json
import re

import rules as R
import bb_numbers as N
import assembly as AT
import buffs as BF
import classlines as CLL
import companions as CP
import compare as CO
import compendiums as CM
import damage as DM
import debuffs as DB
import enchant as EN
import essences as ES
import feathelp as FH
import classcolours as CC
import gear as G
import goals as GO
import importer as I
import levelguide as LG
import sharetext as ST
import sheetexport as SE
import spells as SP
import themes

SHOWN_ABILITIES = ("Str", "Dex", "Con", "Wis", "Int", "Cha")       # the order of Arelith's creation window
RANK = {"error": 3, "warning": 2, "info": 1}
UNDO_STEPS = 60


class Phone:
    """One open build. Every method returns something json can write."""

    def __init__(self):
        self.d = R.GameData()
        self.b = R.Build()
        self.past, self.future = [], []
        self._comp = {}
        self.say = lambda text: None             # how far a search is (worker.js shows it)
        self._found = []                         # the builds the last search found

    # ------------------------------------------------------------ the build
    def _p(self):
        p = R.Planner(self.d, self.b)
        p._answers = {}                          # as Planner.still(): no screen changes the build while it's drawn
        return p

    def _state(self):
        return json.dumps(self.b.to_json())

    def change(self, name, args):
        """Run an edit; what it changed can be undone."""
        before = self._state()
        out = getattr(self, "do_" + name)(*args)
        if self._state() != before:
            self.past = (self.past + [before])[-UNDO_STEPS:]
            self.future = []
        return out

    def undo(self):
        return self._step(self.past, self.future)

    def redo(self):
        return self._step(self.future, self.past)

    def _step(self, take, give):
        if take:
            give.append(self._state())
            self.b = R.Build.from_json(json.loads(take.pop()))

    def load(self, build=None):
        """Open a build (its json), or a new one (None)."""
        self.b = R.Build() if build is None else self._read_build(build)
        self.past, self.future = [], []

    @staticmethod
    def _read_build(build):
        if not isinstance(build, dict) or not isinstance(build.get("levels"), list):
            raise ValueError("That isn't a Build Buddy build.")
        return R.Build.from_json(build)

    def dump(self):
        return self.b.to_json()

    def head(self):
        p = self._p()
        probs = R.problem_list(p.problems())
        return {"name": self.b.name, "undo": bool(self.past), "redo": bool(self.future), "last": p.last_level(),
                "casts": any(self.d.classes[c]["name"] in self.d.spells.get("slots", {}) for c in p.classes_up_to(R.MAX_LEVEL)),
                "classes": " / ".join(f"{self.d.classes[c]['name']} {n}" for c, n in p.classes_up_to(R.MAX_LEVEL).items()),
                "errors": sum(x.kind == "error" for x in probs), "warnings": sum(x.kind == "warning" for x in probs)}

    # ------------------------------------------------------------ character
    def character(self):
        p, b, d = self._p(), self.b, self.d
        r, tmpl = p.race(), p.template()
        fields = [{"key": "race", "label": "Race", "value": tmpl[0] if tmpl else r["name"] if r else "",
                   "options": [""] + sorted(d.playable_race_names + list(d.templates["templates"]))}]
        info = []
        if r:
            adj = ", ".join(f"{a} {v:+d}" for a, v in p.race_abilities().items() if v) or "No ability changes"
            ecl = (r.get("ecl") or 0) + (p.bloodline() or {}).get("ecl", 0) + (tmpl[1].get("ecl", 0) if tmpl else 0)
            info.append(adj + (f", ECL {ecl}" if ecl else "") + (f" ({p.bloodline_name()})" if p.bloodline() else ""))
            allow = p.gift_allowance()
            if allow:
                info.append(f"Gifts: {allow[0]} Major + {allow[1]} Minor")
            if p.race_award():
                info.append(f"Needs a {p.race_award()}")
        fields[0]["info"] = info
        if tmpl:
            fields.append({"key": "made_from", "label": "Made from", "value": r["name"] if r else "",
                           "options": p.template_bases(tmpl[0])})
            hers = tmpl[1].get("heritages") or {}
            if hers:
                fields.append({"key": "heritage", "label": "Heritage", "value": (p.heritage() or ("",))[0],
                               "options": [["", ""]] + [[h, h + (f" (not {x['not']})" if x.get("not") else "")]
                                                        for h, x in hers.items()]})
        lines = R.RACE_BLOODLINES.get(r["name"]) if r else None
        if lines:
            opts = [["", ""]] if r["name"] in R.RACE_MUST_CHOOSE else [["", "None"]]
            for name, bl in lines.items():
                bits = [f"{a} {v:+d}" for a, v in bl["abilities"].items()] + ([f"ECL +{bl['ecl']}"] if bl["ecl"] else [])
                opts.append([name, f"{name} ({', '.join(bits)})"])
            fields.append({"key": "bloodline", "label": "Bloodline", "value": p.bloodline_name() or "", "options": opts})
        fields.append({"key": "alignment", "label": "Alignment", "value": b.alignment or "",
                       "options": [["", ""]] + [[a, R.ALIGNMENT_NAMES[a]] for a in R.ALIGNMENTS]})
        classes = {d.classes[c]["name"] for c in p.classes_up_to(R.MAX_LEVEL)}
        if "Cleric" in classes or b.domains:
            dom_info = []
            for dn in b.domains:
                dd = d.domains.get(dn)
                if dd:
                    dom_info.append(f"{dn}: " + "; ".join(R.domain_short(dd)))
            for i in range(2):
                fields.append({"key": f"domain{i}", "label": f"Domain {i + 1}",
                               "value": b.domains[i] if i < len(b.domains) else "",
                               "options": [""] + sorted(d.domains), "info": dom_info if i == 1 else []})
        if "Wizard" in classes or b.school:
            fields.append({"key": "school", "label": "School", "value": b.school or "",
                           "options": [""] + list(R.WIZARD_SCHOOLS)})
        fields.append({"key": "status", "label": "Status", "value": b.status or "Free",
                       "options": ["Free", "Slave", "Outcast"]})
        gifts = d.gifts.get("gifts", [])
        effect = {g["name"]: g["effect"] for g in gifts}
        gname = {g["name"]: g["name"] + (f" ({R.gift_short(g)})" if R.gift_short(g) else "") for g in gifts}

        def gopts(i):       # what the race still has room for, and what's picked now
            now = b.gifts[i] if i < len(b.gifts) else None
            names = p.gifts_open(i)
            return [["", "None"]] + [[g, gname.get(g, g)] for g in ([now] if now and now not in names else []) + names]
        dei = d.deities.get(b.deity) if b.deity else None
        start, end = p.start_abilities(), p.abilities(R.MAX_LEVEL)
        return {"fields": fields, "deity": {"name": b.deity or "", "info": self._deity_line(dei) if dei else ""},
                "gifts": [{"key": f"gift{i}", "label": f"Gift {i + 1}", "value": b.gifts[i] if i < len(b.gifts) else "",
                           "options": gopts(i), "info": [effect[b.gifts[i]]] if i < len(b.gifts) and b.gifts[i] in effect else []}
                          for i in range(3)],
                "gift_warning": p.gift_warning(),
                "points": [p.point_buy_used(), R.POINT_BUY],
                "abilities": [{"name": a, "buy": b.base[a], "cost": R.POINT_COST.get(b.base[a], 0), "start": start[a],
                               "end": end[a], "mod": R.mod(end[a])} for a in SHOWN_ABILITIES],
                "notes": b.notes}

    def do_set(self, key, value):
        b, ov = self.b, self.b.overrides
        value = value or None
        if key in ("alignment", "school", "deity"):
            setattr(b, key, value)
        elif key == "status":
            b.status = value or "Free"
        elif key in ("name", "notes"):
            setattr(b, key, value or ("New build" if key == "name" else ""))
        elif key.startswith("domain"):
            b.domains = self._pick(b.domains, int(key[-1]), value)
        elif key.startswith("gift"):
            b.gifts = self._pick(b.gifts, int(key[-1]), value)
        elif key == "race":
            self._set_race(value)
        elif key == "made_from":
            r = self.d.race_by_name.get(value)
            if r and r["id"] != b.race:
                ov.pop("bloodline", None)
                b.race = r["id"]
        elif key in ("heritage", "bloodline"):
            if key == "bloodline":
                ov.pop("bloodline_pact", None)
            self._override(key, value)
        else:
            raise ValueError(key)

    @staticmethod
    def _pick(old, i, value):
        """Change pick i of a short list; empty places close up."""
        new = list(old) + [None] * (i + 1 - len(old))
        new[i] = value
        return [x for x in new if x]

    def _override(self, key, value):
        if value:
            self.b.overrides[key] = value
        else:
            self.b.overrides.pop(key, None)

    def _set_race(self, name):
        """As the desktop's set_race(): an award subrace keeps the base race if it can be made from it."""
        b, ov = self.b, self.b.overrides
        if name in self.d.templates["templates"]:
            p = self._p()
            bases, cur = p.template_bases(name), p.race()
            if ov.get("template") != name:
                ov.pop("heritage", None)
            ov["template"] = name
            r = cur if cur and cur["name"] in bases else \
                self.d.race_by_name.get("Human" if "Human" in bases else bases[0])
        else:
            r = self.d.race_by_name.get(name)
            ov.pop("template", None)
            ov.pop("heritage", None)
        if (r["id"] if r else None) != b.race:
            ov.pop("bloodline", None)
            ov.pop("bloodline_pact", None)
        b.race = r["id"] if r else None

    def do_bump(self, ability, by):
        v = self.b.base[ability] + by
        if 8 <= v <= 18:
            self.b.base[ability] = v

    @staticmethod
    def _deity_line(x):
        aspects = " / ".join(a for a in (x.get("Aspect1"), x.get("Aspect2")) if a)
        return " · ".join(s for s in (x.get("Alignment", ""), aspects, x.get("Race", "")) if s)

    def deities(self, q="", every=False):
        q = (q or "").lower().strip()
        p, old, rows = self._p(), self.b.deity, []
        try:
            for name, x in self.d.deities.items():
                if q and q not in name.lower() and q not in (x.get("Aspect1", "") + x.get("Aspect2", "")).lower():
                    continue
                self.b.deity = name
                why = [y.text for y in p.faith_problems() if y.kind == "error" and y.where in ("deity", "domains")]
                if why and not every:
                    continue
                rows.append({"id": name, "name": name, "info": self._deity_line(x), "bad": why})
        finally:
            self.b.deity = old
        return sorted(rows, key=lambda r: (bool(r["bad"]), r["name"].lower()))

    # ------------------------------------------------------------ levels and feats
    def levels(self):
        p, worst = self._p(), {}
        for x in p.problems():
            if RANK[x.kind] > RANK.get(worst.get(x.level), 0):
                worst[x.level] = x.kind
        out = []
        for lv in range(1, R.MAX_LEVEL + 1):
            cid, n = p.class_level_at(lv)
            row = self.b.levels[lv - 1]
            out.append({"lv": lv, "cls": self.d.classes[cid]["name"] if cid is not None else "", "class": f"{self.d.classes[cid]['name']} {n}" if cid is not None else "",
                        "bab": p.bab(lv) if cid is not None else "", "up": row.get("increase") or "",
                        "needs_up": lv in R.ABILITY_INCREASE_LEVELS and cid is not None and not row.get("increase"),
                        "slots": [{k: s[k] for k in ("key", "label", "ask", "feat")} for s in FH.level_slots(p, lv)], "mark": worst.get(lv, "")})
        return out

    def colours(self):
        """The build's classes with their colours (classcolours.py), and how a row looks in each theme."""
        p = self._p()
        n = {self.d.classes[c]["name"]: k for c, k in p.classes_up_to(R.MAX_LEVEL).items()}
        return {"palette": list(CC.PALETTE.items()),
                "classes": [{"name": c, "n": n[c], "colour": x, "picked": c in self.b.class_colours,
                             "tint": {t: CC.row_tint(x, t, "PANEL") for t in themes.THEMES}} for c, x in p.class_colours().items()]}

    def do_colour(self, cls, colour):
        """A class's colour; None lets Build Buddy pick it."""
        self.b.class_colours.pop(cls, None)
        self.b.class_colours.update(CC.clean({cls: colour}))

    def level(self, lv):
        p = self._p()
        cid, n = p.class_level_at(lv)
        picks = self.b.levels[lv - 1]["feats"]
        slots, have = [], set()
        names = {s["key"]: s["label"] for s in FH.level_slots(p, lv)}
        for key, kind, scid in p.slots_at(lv) if cid is not None else []:
            have.add(key)
            fid = picks.get(key)
            why = self._why_not(p, lv, key, kind, scid, fid) if fid is not None else []
            slots.append({"key": key, "label": names[key], "feat": self.d.feat_name(fid) if fid is not None else "",
                          "bad": any(not w.startswith("~") for w in why)})
        slots += [{"key": k, "label": "No slot for this any more", "feat": self.d.feat_name(f), "bad": True, "gone": True}
                  for k, f in picks.items() if k not in have]
        also = []
        for fid in picks.values():
            also += [x for x in p.pick_grants(fid) if x not in also]
        return {"lv": lv, "end": self.b.last_filled(), "filled": bool(cid is not None or picks or self.b.levels[lv - 1].get("increase")), "class": self.d.classes[cid]["name"] if cid is not None else "", "n": n,
                "classes": [""] + [k["name"] for k in self.d.class_list()],
                "increase": (self.b.levels[lv - 1].get("increase") or "") if lv in R.ABILITY_INCREASE_LEVELS else None,
                "abilities": [""] + list(SHOWN_ABILITIES), "slots": slots,
                "granted": [self.d.feat_name(x) for x in p.granted_at(lv)], "also": also,
                "problems": [{"kind": x.kind, "text": x.text} for x in p.problems() if x.level == lv]}

    def do_class(self, lv, name, count):
        """The message to show when a class can't change yet, or None."""
        k = self.d.class_by_name.get(name)
        before = [x["class"] for x in self.b.levels]
        for i in range(lv, min(R.MAX_LEVEL, lv + max(1, int(count)) - 1) + 1):
            self.b.levels[i - 1]["class"] = k["id"] if k else None
        breaks = self._p().run_breaks()
        if breaks:
            for i, c in enumerate(before):
                self.b.levels[i]["class"] = c
            first, cid, run = breaks[0]
            cn = self.d.classes[cid]["name"]
            return (f"{cn} was first taken at level {first}, so it must be taken for {R.MIN_CLASS_RUN} levels in a row. "
                    f"Take {R.MIN_CLASS_RUN - run} more {cn} level(s) before picking another class.")

    def do_clear(self, first, last):
        self.b.clear_levels(int(first), int(last))

    def do_increase(self, lv, ability):
        self.b.levels[lv - 1]["increase"] = ability or None

    @staticmethod
    def _slot(p, lv, key):
        return next((kind, cid) for k, kind, cid in p.slots_at(lv) if k == key)

    @staticmethod
    def _why_not(p, lv, key, kind, cid, fid, owned=None):
        """Why a feat doesn't fit a slot; reasons that start with ~ are only worth a look."""
        ok, why = p.slot_allows(kind, cid, fid, lv)
        return ([] if ok else [why]) + p.check_feat(fid, lv, p.owned_for_pick(lv, key) if owned is None else owned)

    def feats(self, lv, key, q="", every=False, grouped=True):
        """The feats for one slot under headings (feathelp.py): the ones that fit, or all of them with why not."""
        return [{"group": g, "rows": rows} for g, rows in self._feat_slot(lv, key).rows(q or "", every, grouped)]

    def feat(self, lv, key, fid):
        return self._feat_slot(lv, key).about(fid)

    def _feat_slot(self, lv, key):
        p = self._p()
        return FH.Slot(p, lv, key, *self._slot(p, lv, key))

    def do_feat(self, lv, key, fid):
        if fid is None:
            self.b.levels[lv - 1]["feats"].pop(key, None)
        else:
            self.b.levels[lv - 1]["feats"][key] = fid

    def problems(self):
        """go: the tab a problem is put right on, when it isn't on its level. fix: "Find me a legal fix" could help."""
        probs = self._p().problems()
        fix = R.fix_may_help(probs)
        return [{"lv": x.level, "kind": x.kind, "text": x.text, "go": R.FIX_AT.get(x.where), "fix": fix}
                for x in R.problem_list(probs)]

    def next(self):
        """The one thing to do next (rules.next_step); go: the tab it's on, slot: the feat slot to pick for."""
        p = self._p()
        x = R.next_step(p, p.problems())
        slot = next((s for s in FH.level_slots(p, x["level"]) if s["key"] == x["where"] and s["kind"] and not s["feat"]), None)
        return {**x, "go": "spells" if x["where"] == "spells" else R.FIX_AT.get(x["where"]),
                "slot": {k: slot[k] for k in ("key", "label")} if slot else None}

    # ------------------------------------------------------------ numbers
    def _nums(self, lv=None):
        """(Numbers with gear and buffs, naked Numbers, gear worn?, buffs on?), or None without classes."""
        p = self._p()
        lv = min(lv or R.MAX_LEVEL, p.last_level())
        if not lv:
            return None
        buffed = BF.any_on(self.b.buffs)
        worn = any(G.Gear(self.d, self.b.gear).worn(s) for s in G.SLOTS)
        return (N.Buffed(p, lv) if buffed else N.Geared(p, lv)), N.Numbers(p, lv), worn, buffed

    def numbers(self, lv=None):
        """The Numbers tab, in the order of the desktop's draw_numbers(): {"chips", "blocks"}."""
        found = self._nums(lv)
        if not found:
            return {"last": 0, "chips": [], "blocks": []}
        n, n0, worn, buffed = found
        more = worn or buffed
        blocks, chips = [], []

        def block(title, total, parts, notes=(), **kw):
            blocks.append({"title": title, "total": str(total), "notes": list(notes),
                           "parts": [[w, v if isinstance(v, str) else f"{v:+d}"] for w, v in parts], **kw})

        goals, full12 = GO.targets(self.b)
        if goals:
            now, weapon = GO.progress_to(self.d, self.b, list(goals), full12)
            block("Goals", f"{sum(now[k] >= g for k, g in goals.items())} of {len(goals)} reached", [],
                  ["Full build, with your gear and buffs" + (" and +12 to every ability" if full12 else "") +
                   (f". No weapon on: AB counts a plain {weapon}" if weapon else "") + "."],
                  goals=[{"key": k, "name": GO.SHORT[k], "now": now[k], "goal": g} for k, g in goals.items()])
        hp, parts = n.hp()
        chips.append(["HP", hp])
        block("Hit points", f"{hp}" + (f" (naked {n0.hp()[0]})" if more else ""), parts,
              ["Temporary: " + ", ".join(n.temp_hp())] if buffed and n.temp_hp() else [], raises="HP")

        picks = self.b.overrides.get("damage_picks") or {}
        armed = False
        for key, slot, double in DM.slots(n):
            wa = n.weapon_attack(slot, double_offhand=double)
            if not wa:
                continue
            block(f"{wa['weapon']} ({'other end' if double else slot.lower()})", wa["seq"], wa["parts"],
                  damage=self._damage(n, key, wa, n.gear.items[slot].vs, picks), raises=None if armed else "AB")
            if not armed:
                w = DM.Weapon(n, key, wa, picks.get(key) or [])
                chips += [["Attack", wa["seq"].split("/")[0]], ["Hit / crit", f"{int(w.hit)} / {int(w.crit)}"]]
            armed = True
        _, parts, seq = n.attack_unarmed()
        fists = None if armed else n.unarmed_damage()
        # with the damage listed below, these notes would say it twice (as on the desktop)
        said = [x for x in n.unarmed_notes()
                if not fists or not re.search(r"^(Unarmed critical|Pugilist:)|, unarmed damage: ", x)]
        if armed:
            blocks.append(self._round(n))
        block("Unarmed attack", seq, parts, said, raises=None if armed else "AB")
        if not armed:
            chips.append(["Unarmed", seq.split("/")[0]])
            if fists:
                blocks[-1]["damage"] = self._damage(n, "Unarmed", fists, [], picks)
                w = DM.Weapon(n, "Unarmed", fists, picks.get("Unarmed") or [])
                chips.append(["Hit / crit", f"{int(w.hit)} / {int(w.crit)}"])
            blocks.append(self._round(n))

        ac, parts, notes = n.ac()
        chips.append(["AC", ac])
        block("Armour class", f"{ac}" + (f" (naked {n0.ac()[0]})" if more else ""), parts, notes, raises="AC")
        blocks.append(self._hits(n))
        rows, said = DB.effective(self.b, n)
        block(DB.EFFECTIVE, "", [], said, groups=[[a, b, [[w, f"{v:+d}"] for w, v in parts]] for a, b, parts in rows])
        chips.append(["Fort / Ref / Will", " / ".join(str(x[1]) for x in n.saves())])
        for name, total, parts in n.saves():
            block(name, total, parts, raises={"F": "Fort", "R": "Ref", "W": "Will"}[name[0]])
        vs, parts = n.spell_save_bonus()
        block("Saves vs spells", " / ".join(str(x[1] + vs[k]) for x, k in zip(n.saves(), ("Fort", "Ref", "Will"))), parts,
              [] if parts else ["The same as your saves. Every 5 Spellcraft gives +1."], raises="FortS")
        CLL.draw(n, block, lambda what, text: blocks[-1].update(choice=what, choice_text=text), companion=False)
        asf, parts = n.spell_failure()
        if parts:
            block("Arcane spell failure", f"{asf}%", [(w, f"{v:+d}%") for w, v in parts])
        other = n.other_lines()
        if other:
            block("Other", "", [], other)
        return {"last": self._p().last_level(), "lv": n.level, "chips": chips, "blocks": blocks, "companion": CP.Table(n, self.b).card(),
                "with": "with your gear and buffs" if worn and buffed else "with your buffs" if buffed else
                "with your gear" if worn else "without gear or buffs",
                "not_worn": [f"{x} needs level {need}" for x, need in getattr(n, "too_low", [])]}

    @staticmethod
    def _damage(n, key, wa, vs, picks):
        """A weapon's damage, with the lines to tick."""
        rows = [("+ ", x) for x in wa["extra"]] + [("", f"Critical {wa['crit']}")] + [("Only ", x) for x in vs] + \
            [("", x) for x in wa["notes"]]
        found, on = N.damage_lines([x for _, x in rows]), picks.get(key) or []
        return {"key": key, "dice": wa["damage"], "average": DM.short(DM.Weapon(n, key, wa, on)),
                "parts": [[w, f"{v:+d}"] for w, v in wa["dparts"]],
                "lines": [{"text": lead + x, "tick": d[1] if d else None, "on": bool(d) and d[1] in on}
                          for (lead, x), d in zip(rows, found)]}

    def _round(self, n):
        (ac, on), conceal, less = DM.setup(self.b), DM.target_concealment(self.b), DB.totals(self.b, n)[0]
        rd = {"ac": ac, "debuffs": DB.words(less, 0), "conceal": conceal, "levels": DM.CONCEALMENT, "blind": DM.about_concealment(n, conceal) if ac else "",
              "modes": [{"name": m, "less": v, "on": m in on} for m, v in DM.modes(n).items()], "attacks": []}
        out = {"title": "Damage per round", "total": "", "parts": [], "notes": [], "round": rd, "raises": "DPR"}
        if ac:
            r = DM.per_round(self.b, n, ac - less, on, conceal=conceal)
            out["total"] = (f"about {int(r.total)} " if r.damage_known else "") + DM.against(ac, conceal, less)
            rd["attacks"] = [[a.what, f"{a.ab:+d}", DM.percent(a.hits), DM.percent(a.crits),
                              f"{a.average:.1f}" if r.damage_known else ""] for a in r.attacks]
            out["notes"] = [x for x in (DM.about_size(n, "AB"),) if x] + r.notes
        return out

    def _hits(self, n):
        """How often an enemy hits you, as the desktop's EnemyHits."""
        ab, less = DM.enemy_ab(self.b), DB.totals(self.b, n)[1]
        out = {"title": "How often you're hit", "total": "", "parts": [], "notes": [], "foe": {"ab": ab, "rows": [], "debuffs": DB.words(0, less)}}
        if ab:
            hits = DM.Taken(n, ab, less)
            out["total"] = f"{hits.first} of first attacks at AB {ab}"
            out["notes"] = [hits.round_text()] + hits.lines() + [DM.TAKEN_NOT_COUNTED]
            out["foe"]["rows"] = [[f"{a:+d}", DM.percent(x), DM.percent(y)] for a, x, y in hits.rows]
        return out

    def debuffs(self, level=None):
        """The Debuffs sheet: what the enemy can have on them, yours first."""
        n = self._nums(level)[0]
        _, ac, ab = DB.saved(self.b)
        rows = [{"name": r.name, "worth": DB.words(r.ac, r.ab), "about": r.about, "own": r.who == "own", "on": r.on} for r in DB.listing(self.b, n)]
        return {"rows": rows, "ac": ac, "ab": ab, "sum": DB.words(*DB.totals(self.b, n)), "note": DB.STACKS}

    def do_debuff(self, name, level=None):
        DB.toggle(self.b, self._nums(level)[0], name)

    def do_debuff_extra(self, ac, ab):
        DB.save(self.b, DB.saved(self.b)[0], ac, ab)

    def do_enemy_ab(self, ab):
        DM.save_enemy_ab(self.b, max(0, min(200, int(ab or 0))))

    def do_pick_damage(self, key, name):
        picks = dict(self.b.overrides.get("damage_picks") or {})
        old = list(picks.get(key) or [])
        picks[key] = [x for x in old if x != name] if name in old else old + [name]
        self._override("damage_picks", {k: v for k, v in picks.items() if v})

    def do_round(self, ac, on, conceal=0):
        if ac:
            DM.save_setup(self.b, max(0, min(200, int(ac))), on, max(0, min(100, int(conceal))))
        else:
            self.b.overrides.pop("round", None)

    CHOICES = ("totem", "arcane_path", "dd_bloodline", "mount", "special_steed")

    def choice(self, what):
        """The pickers some classes' numbers offer (classlines.py): [{"key", "label", "value", "options"}]."""
        import cavalier as CV
        import shapes
        steeds = [x for x in CV.ALL_MOUNTS]
        rows = {"totem": [("totem", "Totem animal", list(shapes.TOTEMS), "None")],
                "path": [("arcane_path", "Wizard / Sorcerer path", ["Shadow Mage", "Wild Mage"], "None")],
                "blood": [("dd_bloodline", "Dragon bloodline",
                           [[k, f"{k} ({v})"] for k, v in R.RDD_BLOODLINES.items()], "None")],
                "steed": [("mount", "Summon Mount", steeds, "Build Buddy's choice"),
                          ("special_steed", "Special Steed", steeds, "Build Buddy's choice")]}[what]
        return [{"key": k, "label": label, "value": self.b.overrides.get(k) or "", "options": [["", none]] + opts}
                for k, label, opts, none in rows]

    def do_choice(self, key, value):
        if key not in self.CHOICES:
            raise ValueError(key)
        self._override(key, value)

    # ------------------------------------------------------------ goals
    def _full12(self):
        """Count +12 to every ability? As the goals say, or only while no gear and no buffs are in (as on the desktop)."""
        goals, full = GO.targets(self.b)
        return full if goals else not any((v or {}).get("text") for v in (self.b.gear or {}).values()) and \
            not BF.any_on(self.b.buffs)

    def goals(self, full=None):
        full = self._full12() if full is None else bool(full)
        goals, _ = GO.targets(self.b)
        now, weapon = GO.progress_to(self.d, self.b, GO.METRICS, full)
        return {"full": full, "weapon": weapon, "ready": bool(now),
                "rows": [{"key": k, "name": GO.NAMES[k][0].upper() + GO.NAMES[k][1:], "goal": goals.get(k), "now": now.get(k)}
                         for k in GO.METRICS],
                "raises": [[k, GO.NAMES[k][0].upper() + GO.NAMES[k][1:]] for k in GO.RAISES],
                "ac": DM.setup(self.b)[0] or GO.DEFAULT_AC, "conceal": DM.target_concealment(self.b), "levels": DM.CONCEALMENT,
                "uses": [[k, text, on] for k, text, on, _ in GO.USES], "not_covered": GO.NOT_COVERED}

    def do_goals(self, goals, full):
        GO.set_targets(self.b, {k: max(0, min(9999, int(v or 0))) for k, v in goals.items() if k in GO.METRICS}, full)

    @staticmethod
    def _footing(full, weapon):
        return "Full build, with your gear and buffs" + (" and +12 to every ability" if full else "") + \
            (f". No weapon on, so AB counts a plain {weapon}" if weapon else "") + "."

    def _option(self, o):
        return {"title": o.title, "gain": o.gain, "cost": o.cost[0].upper() + o.cost[1:], "others": o.others_text(),
                "notes": "; ".join(o.notes)}

    def raising(self, key, full, ac=None, conceal=0):
        """"What could raise this?": {"now", "goal", "about", "groups": [[name, [option]]]}. Each option's "i" is for found().
        ac, conceal: the target, for damage per round."""
        if key not in GO.RAISES:
            raise ValueError(key)
        b = GO.clone(self.b)
        if key == "DPR":
            DM.save_setup(b, max(1, min(200, int(ac or GO.DEFAULT_AC))), [], max(0, min(100, int(conceal or 0))))
        options, now, weapon = GO.raise_options(self.d, b, key, self.say, None, bool(full))
        self._found = [o.build for o in options]
        goal = GO.targets(self.b)[0].get(key)
        armour = self.b.gear.get("Armour") or {}
        about = self._footing(full, weapon if key in ("AB", "DPR") else None)
        if key == "DPR":
            about += f" {GO.DPR_COUNTS}." + ("" if DM.target_concealment(b) else f" {GO.TRY_CONCEALMENT}.") + ("" if now or options else " This shape's damage isn't covered yet.")
        if key in ("AC", "ACx") and not armour.get("text") and not armour.get("base"):
            about += " No armour on the Gear tab: armour limits how much Dex counts."
        groups = []
        for g in GO.GROUPS:
            rows = [dict(self._option(o), i=i, enough=bool(goal) and now < goal <= now + o.gain)
                    for i, o in enumerate(options) if o.group == g]
            if rows:
                groups.append([g, rows])
        return {"name": GO.NAMES[key][0].upper() + GO.NAMES[key][1:], "now": now, "goal": goal, "about": about, "groups": groups}

    def reach(self, uses):
        """A plan for all the goals together (goals.reach); found(0) is the build with all of it."""
        goals, full = GO.targets(self.b)
        if not goals or not self._p().last_level():
            raise ValueError("Pick classes and set a goal first.")
        plan = GO.reach(self.d, self.b, goals, full, [k for k, *_ in GO.USES if k in uses], self.say)
        self._found = [plan.build]
        return {"met": plan.met, "already": all(plan.before[k] >= g for k, g in goals.items()),
                "about": self._footing(full, plan.weapon),
                "goals": [{"name": GO.SHORT[k], "was": plan.before[k], "now": plan.after[k], "goal": g} for k, g in goals.items()],
                "steps": [self._option(o) for o in plan.steps],
                "clashes": [{"name": GO.SHORT[k], "short": short, "lines": lines} for k, short, lines in plan.clashes]}

    def found(self, i):
        return self._found[i].to_json()

    def do_apply(self, build):
        """Take what a search found: only the parts a search changes."""
        new = R.Build.from_json(build)
        for k in ("gifts", "base", "levels", "skills", "gear", "buffs"):
            setattr(self.b, k, getattr(new, k))

    # ------------------------------------------------------------ spells
    def spells(self, q="", school="", can=False, mine=False):
        """The Spells tab, as the desktop's _spells_fill()."""
        p, q = self._p(), (q or "").lower().strip()
        lv = p.last_level()
        out = []
        for book in SP.spellbook(self.d, N.Buffed(p, lv), N.Geared(p, lv)) if lv else []:
            cls = book["class"]
            n = p.classes_up_to(lv)[self.d.class_by_name[cls]["id"]]
            know = p.spells_to_know(cls, n) if book["learns"] else {}
            levels = []
            for k, spells in book["levels"].items():
                picks = p.spells_picked(cls, k)
                rows = [(s, why, dom) for s, why, dom in spells if (not q or q in s["name"].lower() or q in s["text"].lower())
                        and (not school or s["school"] == school) and (not can or not why) and (not mine or s["name"] in picks)]
                if not rows:
                    continue
                rows.sort(key=lambda x: (bool(q) and q not in x[0]["name"].lower(), x[0]["name"]))
                able, slots = any(not why for _, why, _ in spells), book["slots"].get(k)
                note = f"{slots[0]} a day" if slots and able else "" if able else \
                    next(why for _, why, _ in spells if not why.startswith("barred")).split(",")[0]
                levels.append({"k": k, "can": able, "note": note, "know": know.get(k, 0), "picked": len(picks),
                               "slots": ", ".join(f"{v:+d} {w}" if v else w for w, v in slots[1]) if slots and able else "",
                               "rows": [{"name": s["name"], "school": s["school"], "domain": dom, "why": why, "on": s["name"] in picks,
                                         "note": re.split("[:,]", why)[0] or (f"{dom} domain" if dom else "") or
                                         self._learned(p, cls, k, s["name"], picks)} for s, why, dom in rows]})
            out.append({"class": cls, "n": n, "learns": book["learns"], "know": sum(know.values()),
                        "picked": sum(len(p.spells_picked(cls, k)) for k in book["levels"]), "levels": levels})
        return {"books": out, "schools": sorted({s["school"] for s in self.d.spells["spells"] if s["school"]})}

    @staticmethod
    def _learned(p, cls, k, name, picks):
        if name not in picks:
            return ""
        at = p.spell_learned_at(cls, k, name)
        return f"learned at {cls} {at}" if at else "one too many"

    def spell(self, cls, k, name, domain=""):
        p, s = self._p(), self.d.spell_by_name[name]
        nums, picks = N.Buffed(p, p.last_level()), p.spells_picked(cls, k)
        why = SP.why_not(self.d, nums, cls, k, "" if domain else s["school"])
        does, facts = SP.text_parts(s["text"])
        on = BF.active(self.b.buffs or {})
        return {"name": name, "can": not why, "learns": cls in self.d.spells.get("learns", []), "on": name in picks,
                "sooner": name in picks[1:], "when": self._learned(p, cls, k, name, picks),
                "status": f"{cls} level {k}: {why}" if why else
                f"Your {cls} {SP.verb(self.d, self.b, cls, name)} (level {k}" + (f", {domain} domain" if domain else "") + ")",
                "others": ", ".join(f"{c} {v}" for c, v in s["levels"].items() if c != cls), "self_only": bool(s["self_only"]),
                "does": does, "facts": facts, "buffs": [[x, BF.short_name(x), x in on] for x in SP.buffs_for(name)]}

    def do_spell(self, cls, k, name, on):
        """Learn or forget a spell; the message to show when there's no room for it."""
        if cls not in self.d.spells.get("learns", []) or name not in self.d.spell_by_name:
            raise ValueError(name)
        p = self._p()
        if not p.pick_spell(cls, k, name, on):
            most = p.spells_to_know(cls, p.learning_classes().get(cls, 0)).get(k, 0)
            what = "cantrips" if k == 0 else f"level {k} spells"
            return f"Your {cls} knows {most} {what}, and you've picked them all. Forget one first." if most else \
                f"Your {cls} doesn't learn {what} at this many levels."

    def do_spell_sooner(self, cls, k, name):
        picks = (self.b.spells_known.get(cls) or {}).get(str(k)) or []
        i = picks.index(name) if name in picks else 0
        if i:
            picks[i - 1], picks[i] = picks[i], picks[i - 1]

    # ------------------------------------------------------------ skills
    def skills(self):
        p = self._p()
        last = p.last_level()
        totals = self._nums()[0].all_skills() if last else {}
        rows = []
        for s in sorted(self.d.skills.values(), key=lambda s: s["name"]):
            cls, ranks = p.is_class_skill(s["id"]), self.b.skills.get(s["name"], 0)
            cap = R.SKILL_CAP_CLASS if cls else R.SKILL_CAP_CROSS
            top = min(cap, p.reachable_ranks(s["id"], last)) if last else cap
            rows.append({"name": s["name"], "ability": s["ability"] or "", "class": bool(cls), "ranks": ranks, "max": top,
                         "total": totals[s["name"]][0] if last else None, "bad": ranks > top})
        return {"spent": p.skill_cost(), "points": p.skill_points_total(), "rows": rows}

    def skill(self, name):
        found = self._nums()
        parts = found[0].skill(name)[1] if found else []
        return {"name": name, "parts": [[w, v if isinstance(v, str) else f"{v:+d}"] for w, v in parts],
                **{k: v for k, v in next(x for x in self.skills()["rows"] if x["name"] == name).items() if k != "name"}}

    def do_skill(self, name, ranks):
        if name not in self.d.skill_by_name:
            raise ValueError(name)
        v = max(0, min(99, int(ranks or 0)))
        if v:
            self.b.skills[name] = v
        else:
            self.b.skills.pop(name, None)

    # ------------------------------------------------------------ gear
    def gear(self):
        slots, items = [], []
        for s in G.SLOTS:
            g = self.b.gear.get(s)
            if not g:
                slots.append({"slot": s, "name": "", "info": ""})
                continue
            it = G.Item(s, g.get("text", ""), g.get("name", ""), g.get("base"))
            items.append(it)
            slots.append({"slot": s, "name": it.name or (str(it.base) if it.base else "Item"),
                          "info": "; ".join(G.item_bits(it))})
        return {"slots": slots, "sets": len(self.b.gear_sets),
                "totals": [{"group": g, "rows": [[label, f"{t}%" if g == "Damage immunity" else f"{t:+d}"] for label, t, _ in rows]}
                           for g, rows in G.overview_totals(items)]}

    def item(self, slot):
        g = self.b.gear.get(slot) or {}
        label, bases = {"Main hand": ("Weapon", sorted(G.weapons())),
                        "Off hand": ("Item", list(G.SHIELDS) + sorted(G.weapons()) + list(G.HOLDABLES)),
                        "Armour": ("Base AC", [str(i) for i in range(9)]),
                        "Ammo": ("Ammo", ["Arrow", "Bolt", "Bullet"])}.get(slot, ("", []))
        base = str(g["base"]) if g.get("base") is not None else ""
        can = [k for k in ES.ALL_KINDS if (ES.can_take_defensive if k == "defensive" else ES.can_take)(slot, base or None)]
        read = G.Item(slot, g.get("text", ""), g.get("name", ""), g.get("base"))
        return {"slot": slot, "name": g.get("name", ""), "base": base, "base_label": label,
                "bases": [""] + bases if bases else [], "text": g.get("text", ""),
                "lines": self.read_lines(slot, base, g.get("text", "")),
                "essences": [{"key": k, "label": f"{k.title()} essence", "value": (g.get("essences") or {}).get(k, ""),
                              "options": [["", "None"]] + ES.options(k)} for k in can],
                "warnings": ES.lines(g, slot, read.damage, BF.active(self.b.buffs or {}))[2] if g else []}

    def read_lines(self, slot, base, text):
        """Each line and what Build Buddy reads it as: [line, reading, "ok" / "words" / "bad"]."""
        out = []
        for line in (text or "").splitlines():
            if not line.strip():
                continue
            one = G.Item(slot, line, "", base or None)
            bits = G.item_bits(one)
            words = bool(one.properties) and len(bits) == 1 and bits[0].startswith("Properties:")
            out.append([line.strip(), "not understood (ignored)" if one.unread else
                        "kept as words only: adds no numbers" if words else "; ".join(bits) or "fine (nothing to add up)",
                        "bad" if one.unread else "words" if words else "ok"])
        return out

    def do_item(self, slot, name, base, text, essences):
        """As the desktop's _gear_save(): the Enchanter's and the Assembly Template's marks stay on lines still there."""
        if slot not in G.SLOTS:
            raise ValueError(slot)
        d = {"name": (name or "").strip(), "base": base or None, "text": (text or "").strip()}
        if slot == "Armour" and d["base"]:
            d["base"] = int(d["base"])
        new = {k: v for k, v in d.items() if v not in (None, "")}
        if not new:
            self.b.gear.pop(slot, None)
            return
        old = self.b.gear.get(slot) or {}
        kept = [x.strip() for x in d["text"].splitlines()]
        added = [a for a in old.get("added", []) if a.strip() in kept]
        if added:
            new["added"] = added
        ess = {k: v for k, v in (essences or {}).items() if v and k in ES.ALL_KINDS}
        if ess:
            new["essences"] = ess
        left = [x for x in (old.get("template") or {}).get("lines", []) if x.strip() in kept]
        if left:
            new["template"] = dict(old["template"], lines=left)
        self.b.gear[slot] = new

    # ------------------------------------------------------------ gear sets
    def gear_sets(self):
        b = self.b
        return {"any": bool(b.gear), "kept": not b.gear or b.gear in b.gear_sets.values(), "name": f"Set {len(b.gear_sets) + 1}",
                "sets": [{"name": k, "worn": v == b.gear, "info": ", ".join(x["name"] for x in v.values() if x.get("name"))}
                         for k, v in b.gear_sets.items()]}

    def do_keep_set(self, name):
        name = str(name).strip()[:60]
        if not name:
            raise ValueError("Give the set a name first.")
        if self.b.gear:
            self.b.gear_sets[name] = json.loads(json.dumps(self.b.gear))

    def do_wear_set(self, name):
        self.b.gear = json.loads(json.dumps(self.b.gear_sets[name]))

    def do_delete_set(self, name):
        self.b.gear_sets.pop(name, None)

    # ------------------------------------------------------------ animal companions (companions.py)
    def companions(self):
        p = self._p()
        last = p.last_level()
        t = CP.Table(N.Buffed(p, last), self.b) if last else None
        if not t or not t.level:
            return {"rows": []}
        return {"setup": t.s, "styles": CP.styles(), "own": CP.OWN, "beast": t.beast, "foes": list(CP.FOES.items()), "about": t.about() + " " + t.buffed("Badger"), "warning": t.warning, "training": t.training,
                "tokens": t.tokens, "best": t.best(), "notes": CP.NOTES, "lasts": CP.LASTS,
                "feats": [[n, epic, cat, text] for n, (epic, cat, text) in CP.TRAINING.items()],
                "rows": [{"name": c.animal, "damage": f"{d:.0f}", "lasts": f"{r:.1f}", "ac": c.ac, "hp": c.hp, "lines": c.lines()}
                         for c, d, r in t.rows]}

    def do_companion(self, changes):
        CP.save(self.b, **changes)

    # ------------------------------------------------------------ Compare (compare.py)
    def compare(self, source, mode=None, mine=False, sneak=False, conceal=0, blind=False):
        """Beside another build. source: ["set", gear set], ["build", its json] or ["top" / "other", number in the Compendium].
        mode None: the fullest way that's fair. mine: both in this build's gear and buffs. sneak: for the damage graph, every hit is
        a sneak attack; conceal, the target's concealment. blind: for the other graph, the enemy has Blind-Fight."""
        if source[0] == "set":
            b, name = CO.in_set(self.b, source[1]), f"Gear set: {source[1]}"
        else:
            b = self._read_build(source[1]) if source[0] == "build" else self._compendium_build(*source)
            name = (b.name or "").strip() or "The other build"
        if mine:
            b = CO.with_gear_of(b, self.b)
        if mode not in dict(CO.MODES):
            mode = CO.best_mode(self.b, b)
        mine_name, sections, graph, hits = (self.b.name or "").strip() or "My build", [], None, None
        if all(R.Planner(self.d, x).last_level() for x in (self.b, b)):
            sections = CO.rows(self.d, self.b, b, mode)
            graph = CO.graph(self.d, self.b, b, mode, bool(sneak), conceal)
            graph["levels"] = DM.CONCEALMENT
            hits = CO.hit_graph(self.d, self.b, b, mode, bool(blind))
        return {"name": name, "graph": graph, "hits": hits, "mode": mode, "modes": CO.MODES, "say": CO.remarks(self.d, self.b, b, name, mode),
                "worn": source[0] == "set" and self.b.gear == b.gear,
                "text": [CO.text(sections, mine_name, name, mode, only) for only in (False, True)],
                "sections": [{"title": t, "rows": [{"label": r.label, "a": str(r.a), "b": str(r.b), "diff": r.diff or 0, "same": r.same,
                                                    "words": any(isinstance(x, str) and x for x in (r.a, r.b)),
                                                    "why": "" if r.same else CO.explain(r, name)} for r in rs]} for t, rs in sections]}

    # ------------------------------------------------------------ the level-up guide (levelguide.py)
    def guide(self):
        p = self._p()
        if not p.last_level():
            return {"steps": [], "done": 0, "text": ""}
        steps = LG.steps(p)
        return {"done": min(len(steps), int(self.b.overrides.get("guide_done", 0) or 0)), "text": LG.as_text(p),
                "steps": [{"title": t.replace("  ·  ", " · "), "lines": lines, "warn": warn} for _, t, lines, warn in steps]}

    def do_guide_done(self, n):
        """The first n steps are taken (saved with the build)."""
        self._override("guide_done", max(0, int(n)))

    # ------------------------------------------------------------ the Enchanter
    def _bench(self, slot, rune=0, prepared=(), stack=1, level=None):
        """(enchant.Workbench, Numbers) with the prepared [[aspect label, choice]] on it. The page keeps the list. level: your
        character's now, or None for the one kept with the build."""
        if slot not in G.SLOTS:
            raise ValueError(slot)
        G.Gear(self.d, {})                            # it loads the skills' names
        p = self._p()
        last = p.last_level() or 1
        nums = N.Numbers(p, max(1, min(last, int(level or self.b.overrides.get("enchant_level") or last))))
        w, ov, c = EN.Workbench(self.b, slot), self.b.overrides, self._crafter()
        if not EN.rune(w.item)[0]:
            w.rune_tier = int(rune) if str(rune) in EN.data()["mote_cap"]["rune"] else 0
        w.stack = max(1, min(9999, int(stack or 1))) if AT.applies(slot, w.item.base) else 1
        w.who = (c["level"], min(c["tier"], EN.tier_cap(c["level"]))) if c["on"] else (nums.level, EN.tier(nums)[0])
        feats = ({"Improved Dweomercrafting"} if c["improved"] else ()) if c["on"] else nums.feats
        w.script = EN.script(w.item) if EN.rune(w.item)[0] else ""
        known = (c["scripts"] if c["on"] else ov.get("rune_scripts")) or []
        w.can_read, w.must_know = EN.reads(w.script, feats, known), not EN.reads(w.script, feats)
        mine = dict(EN.aspects(slot, w.weapon))
        for label, choice in prepared:
            a = mine[label]
            if choice not in (EN.choices(a) or [""]):
                raise ValueError(choice)
            why = w.refuse(a, choice)[0]
            if why:
                raise ValueError(f"Can't add {label}: {why}.")
            w.put(label, a, choice)
        return w, nums

    def _crafter(self):
        c = self.b.overrides.get("crafter") or {}
        return {"on": bool(c.get("on")), "level": min(30, max(1, int(c.get("level", 30)))), "tier": int(c.get("tier", 3)),
                "improved": bool(c.get("improved")), "scripts": c.get("scripts") or []}

    def enchanting(self, slot, rune=0, prepared=(), stack=1, level=None):
        w, nums = self._bench(slot, rune, prepared, stack, level)
        tier, kind, parts = EN.tier(nums)
        cap, (motes, gold, each, over), c = w.cap(), w.costs(), self._crafter()
        own, _ = EN.rune(w.item)
        rt, nat = EN.rune(w.runed())
        need, warn = EN.rune_level(rt, nat), []
        if need > nums.level:
            warn.append(f"A crafted Tier {rt} rune makes the item need level {need}, and your character is level {nums.level}. "
                        "You can still add it, but your character can't use the item until then.")
        if cap["floored"]:
            warn.append("Already enchanted this item in game? It's naturally runic and over its cap, so what you added counts "
                        "differently from what it came with, and the free motes can be wrong. Delete the lines you added from "
                        "the item's text, then add them here.")
        kinds = EN.rune_kind(slot, w.item.base)
        made = [["Level", cap["level"]], ["Dweomercraft tier", cap["tier"]], ["Moteful", cap["moteful"]], ["Rune", cap["rune"]]] + \
            [[what, -v] for what, v in cap["parts"]]
        return {"level": nums.level, "last": self._p().last_level() or 1, "name": w.item.name or slot, "free": cap["free"], "cap": [[a, f"{v:+d}"] for a, v in made if v], "warnings": warn,
                "who": dict(c, max=EN.tier_cap(c["level"]), you=f"Dweomercraft tier {tier} ({kind})" if tier else
                            "Dweomercraft tier 0: caster levels, crafting feats or 10 Craft Mastery hard ranks give one",
                            why=[[a, f"{v:+d}"] for a, v in parts]),
                "rune": {"has": f"Tier {own}, {'naturally runic' if EN.rune(w.item)[1] else 'crafted'}" +
                         (f", {w.script}" if w.script else "") if own else "", "tier": w.rune_tier,
                         "kind": f"a {kinds} Rune" if kinds else "Woven, Forged, Etched, Blade or Bejeweled, by what the item is made of",
                         "options": [["0", "None"]] + [[t, f"{EN.RUNE_GRADES[int(t)]} (tier {t}): +{v['crafted']}, level {v['ilr']}"]
                                                       for t, v in EN.data()["mote_cap"]["rune"].items()]},
                "script": {"name": w.script, "known": w.can_read, "langs": ", ".join(EN.data()["runic_scripts"][w.script])}
                if w.must_know else None,
                "stack": w.stack if AT.applies(slot, w.item.base) else None, "motes": motes, "gold": gold, "over": over,
                "ready": not over and bool(w.prepared or w.rune_tier),
                "prepared": [{"label": x[0], "line": x[4], "motes": x[3], "gold": g} for x, g in zip(w.prepared, each)]}

    def aspects(self, slot, rune=0, prepared=(), stack=1, level=None):
        """What can be added: [{"group", "note", "motes", "rows": [{"what", "picks": [{"label", "choice", "name", "motes", "bad",
        "warn"}]}]}], and the motes left."""
        w, nums = self._bench(slot, rune, prepared, stack, level)
        groups = {}
        for label, a in EN.aspects(slot, w.weapon):
            g = groups.setdefault(a["group"], {"group": a["group"], "notes": [], "motes": [], "rows": {}})
            m = EN.aspect_motes(a, w.weapon)
            g["motes"].append(m)
            if a.get("note"):
                g["notes"].append(a["note"])
            for choice in EN.choices(a, nums) or [""]:
                why, gone = w.refuse(a, choice)
                g["rows"].setdefault(choice or a["name"], []).append({
                    "label": label, "choice": choice, "name": a["name"], "motes": m, "bad": why or "",
                    "warn": "This replaces what the item has, even if that's better: " + "; ".join(x.strip() for x in gone) +
                    ("." if a["group"] in EN.REPLACE_TESTED else " (not tested in game for this property).") if gone else ""})
        return {"left": w.cap()["free"] - w.costs()[0],
                "groups": [{"group": g["group"], "note": "; ".join(g["notes"]), "motes": sorted(set(g["motes"])),
                            "rows": [{"what": k, "picks": v} for k, v in g["rows"].items()]} for g in groups.values()]}

    def do_crafter(self, on, level, tier, improved):
        self.b.overrides["crafter"] = dict(self.b.overrides.get("crafter") or {}, on=bool(on), tier=max(0, min(3, int(tier))),
                                           level=max(1, min(30, int(level or 1))), improved=bool(improved))

    def do_enchant_level(self, lv):
        """Your character's level now, for the Enchanter."""
        self.b.overrides["enchant_level"] = max(1, min(R.MAX_LEVEL, int(lv)))

    def do_reads_rune(self, script, on):
        """Whoever enchants knows a language of this script (kept for you and for the other crafter apart)."""
        if script not in EN.data()["runic_scripts"]:
            raise ValueError(script)
        ov, c = self.b.overrides, self._crafter()
        known = [s for s in (c["scripts"] if c["on"] else ov.get("rune_scripts") or []) if s != script] + [script] * bool(on)
        if c["on"]:
            ov["crafter"] = dict(ov["crafter"], scripts=known)
        else:
            self._override("rune_scripts", known)

    def do_enchant(self, slot, rune, prepared, stack=1, level=None):
        if not self._bench(slot, rune, prepared, stack, level)[0].imbue(self.b):
            return "That's too many motes for this item."

    # ------------------------------------------------------------ buffs
    def buffs(self):
        p, st = self._p(), self.b.buffs or {}
        last = p.last_level()
        nums = N.Buffed(p, last) if last else None
        feats = {self.d.feat_name(x) for x in p.owned_all()}
        classes = {self.d.classes[c]["name"] for c in p.classes_up_to(R.MAX_LEVEL)}
        auto = BF.best_caster_level(N.Numbers(p, last)) if last else 1
        cl, act = st.get("cl") or auto, BF.active(st)
        ticked = [BF.RENAMED.get(x, x) for x in st.get("active") or []]
        song = BF.friend_song(st)
        groups, rest = {g: [] for g in BF.GROUPS}, []
        for name, (grp, _, needs) in BF.BUFFS.items():
            can = not needs or needs in feats
            kind, short, _ = SP.source(self.d, nums, name, needs) if nums else ("", "", "")
            if not can and name not in ticked:             # as on the desktop: a friend's version is under "From a friend"
                if name not in BF.SHARED:
                    rest.append({"name": name, "label": BF.short_name(name), "on": False, "can": False, "text": f"needs {needs}"})
                continue
            groups[grp].append({
                "name": name, "label": BF.short_name(name), "on": name in ticked, "can": can, "own": kind == "own",
                "from": short, "replaced": name in ticked and name not in act,
                "text": BF.describe(name, cl, last or 1, feats | classes, song) if can else f"needs {needs}"})
        foe = None
        if nums:
            less = DB.words(*DB.totals(self.b, nums))
            (_, hit, _), (_, guard, _) = DB.effective(self.b, nums)[0]
            _, ac, ab = DB.saved(self.b)
            foe = {"sum": less, "effective": f"Effective AB {hit.split('/')[0]}, effective AC {guard}" if less else "", "other": DB.words(ac, ab),
                   "note": DB.STACKS, "rows": [{"name": r.name, "on": r.on, "own": r.who == "own", "from": "yours" if r.who == "own" else "friend",
                                                "text": f"{DB.words(r.ac, r.ab)}. {r.about[0].upper()}{r.about[1:]}"} for r in DB.listing(self.b, nums)]}
        return {"cl": st.get("cl") or "", "auto": auto, "song": song, "friends": BF.FRIENDS, "rest": rest, "foe": foe,
                "potions": [[a, (st.get("potions") or {}).get(a, 0)] for a in SHOWN_ABILITIES],
                "groups": [{"name": g, "rows": rows} for g, rows in groups.items() if rows],
                "companion": CP.buff_rows(self.d, self.b, nums), "companion_notes": CP.BUFF_NOTES,
                "custom": [{"name": e.get("name") or "Custom buff", "text": e.get("text") or "", "on": e.get("on", True)}
                           for e in st.get("custom") or []]}

    def do_buff(self, name, on):
        if name not in BF.BUFFS:
            raise ValueError(name)
        act = [x for x in (BF.RENAMED.get(x, x) for x in self.b.buffs.get("active", [])) if x != name]
        self.b.buffs["active"] = act + ([name] if on else [])           # ticked last = cast last

    def do_companion_buff(self, name, on):
        CP.tick(self.b, name, on)

    def do_buff_level(self, cl):
        self.b.buffs["cl"] = max(1, min(40, int(cl))) if cl else None

    def do_song_level(self, level):
        self.b.buffs["song_level"] = BF.friend_song({"song_level": level})

    def do_potion(self, ability, n):
        pots = dict(self.b.buffs.get("potions") or {})
        pots[ability] = max(0, min(12, int(n or 0)))
        self.b.buffs["potions"] = {a: v for a, v in pots.items() if v}

    def do_custom(self, i, name, text, on):
        """Change custom buff i (None: add one). No name and no text: remove it."""
        rows = self.b.buffs.setdefault("custom", [])
        new = {"name": (name or "").strip(), "text": (text or "").strip(), "on": bool(on)}
        if not new["name"] and not new["text"]:
            if i is not None:
                rows.pop(i)
        elif i is None:
            rows.append(new)
        else:
            rows[i] = dict(rows[i], **new)

    def do_no_buffs(self):
        self.b.buffs = {}
        DB.save(self.b, {})

    # ------------------------------------------------------------ more gear: shopping list, recipes, properties, ammo, templates
    def _level_now(self, level=None):
        """The level your character is now: the one picked, else the Enchanter's (kept with the build), else the last."""
        last = self._p().last_level() or 1
        return max(1, min(last, int(level or self.b.overrides.get("enchant_level") or last)))

    def shopping(self, level=None):
        """The desktop's Shopping list: what to craft and enchant, motes and gold, as text."""
        import shopping as SH
        return SH.text(self.b, N.Geared(self._p(), self._level_now(level)))

    def recipes(self, slot):
        """The Arelith wiki's recipes for a slot: [{"i", "n", "type", "lv", "pr"}] (i: the place in gear.recipes())."""
        return [{"i": i, "n": r["n"], "type": r["type"], "lv": r.get("lv") or "", "pr": r.get("pr") or ""}
                for i, r in enumerate(G.recipes()) if slot in r.get("slots", [])]

    def recipe(self, slot, i):
        """One recipe, as the desktop's RecipePicker shows it."""
        r = G.recipes()[i]
        base = r.get("base")
        it = G.Item(slot, (r.get("pr") or "").replace(";", "\n"), r["n"], base)
        return {"n": r["n"], "info": r["type"] + (f" (base AC {base})" if r.get("group") == "Armour" and base is not None else "")
                + (f" · {r['craft']}" if r.get("craft") else "") + (f" · level {r['lv']}" if r.get("lv") else ""),
                "lines": [x.strip() for x in (r.get("pr") or "").split(";") if x.strip()], "unread": it.unread}

    def do_recipe(self, slot, i):
        r = G.recipes()[i]
        if slot not in r.get("slots", []):
            raise ValueError(slot)
        self.b.gear[slot] = G.recipe_item(r)

    BUFF_NOT = ("Keen", "Massive criticals", "Mighty (bows, slings)", "Sure Striking (beats DR)", "Bonus feat")

    def properties(self, buff=False):
        """The desktop's Add property lists: {kind: {"which": [...], "amounts": [...], "vs": bool, "amount": default}}."""
        out = {}
        for k, (_, amts, _, takes_vs) in G.PROPERTY_KINDS.items():
            if buff and k in self.BUFF_NOT:
                continue
            amts = list(amts or ())
            out[k] = {"which": list(G.property_details(k)), "amounts": amts, "vs": takes_vs,
                      "amount": (amts[1] if len(amts) > 1 and k != "Spell resistance" else amts[0]) if amts else ""}
        return {"kinds": out, "vs": list(G.VS_TARGETS)}

    def property(self, kind, which, amount, vs, slot):
        """{"line", "reads"}: one property's wording, and what Build Buddy reads it as. slot "Buff": a custom buff."""
        allv = G.property_details(kind)
        if allv:
            which = next((v for v in allv if v.lower() == (which or "").strip().lower()), None)
            if not which:
                return {"line": "", "reads": ""}
        line = G.property_line(kind, which or "", amount or "", vs or "")
        reads = BF.custom_summary(BF.custom_item({"name": "", "text": line})) if slot == "Buff" else \
            "; ".join(G.item_bits(G.Item(slot, line)))
        return {"line": line, "reads": reads or "fine"}

    def custom_lines(self, text):
        """A custom buff's lines and what each reads as: [line, reading, "ok" / "words" / "bad"]."""
        out = []
        for line in (text or "").splitlines():
            if line.strip():
                it = BF.custom_item({"name": "", "text": line})
                summ = BF.custom_summary(it)
                words = bool(it.properties) and summ == ", ".join(f"'{x}' (no numbers)" for x in it.properties)
                out.append([line.strip(), "not understood (ignored)" if it.unread else
                            "kept as words only: adds no numbers" if words else summ or "fine (nothing to add up)",
                            "bad" if it.unread else "words" if words else "ok"])
        return out

    def ammo(self, slot, base):
        """What the item sheet offers for ammunition and thrown weapons: Create Ammunition, the Assembly Template."""
        main = G.Gear(self.d, self.b.gear).weapon("Main hand")
        kind = base or (G.ammo_for(main["name"]) if main and slot == "Ammo" else None)
        return {"create": slot == "Ammo", "kind": kind or "", "template": AT.applies(slot, base or kind)}

    def do_ammo(self):
        """As the desktop's Create Ammo: what Create Ammunition makes at the build's level, for its launcher."""
        g = dict(self.b.gear.get("Ammo") or {})
        kind = self.ammo("Ammo", g.get("base"))["kind"]
        if not kind:
            raise ValueError("Pick Arrow, Bolt or Bullet (or put a bow, crossbow or sling in the main hand) first.")
        name, text = G.created_ammo(kind, self._p().last_level() or 1)
        old = (g.get("text") or "").strip()
        g.update(base=kind, name=name, text=text + ("\n" + old if old and old != text else ""))
        self.b.gear["Ammo"] = g

    def _template(self, slot, name, level, picks):
        d = self.b.gear.get(slot) or {}
        saved = d.get("template") or {}
        own = AT.without(d.get("text", ""), saved.get("lines", []))
        main = G.Gear(self.d, self.b.gear).weapon("Main hand")
        base = d.get("base") or (G.ammo_for(main["name"]) if slot == "Ammo" and main else None)
        names = [t["name"] for t in AT.data()["templates"]]
        name = name if name in names else saved.get("name") if saved.get("name") in names else "Stable"
        level = max(1, min(30, int(level or saved.get("level") or self._level_now())))
        old = [o for o in (saved.get("slots", []) if picks is None else picks) if o != AT.EMPTY]
        slots = []
        for kind in AT.slot_kinds(name):                    # what was picked stays where it still fits
            opts = AT.options(kind)
            keep = next((o for o in old if o in opts), AT.EMPTY)
            if keep in old:
                old.remove(keep)
            slots.append((kind, opts, keep))
        return d, own, base, names, name, level, slots

    def template(self, slot, name=None, level=None, picks=None):
        """The desktop's Assembly Template: the template, the caster's level, its slots and what it puts on the item."""
        d, own, base, names, name, level, slots = self._template(slot, name, level, picks)
        chosen = [k for _, _, k in slots]
        lines, notes = AT.result(chosen, level, base, own) if base else ([], [])
        bad = AT.problems(chosen, base, level) if base else \
            ["Pick Arrow, Bolt or Bullet for this slot first (or put a bow, crossbow or sling in the main hand)"]
        t = AT.template(name)
        p = self._p()
        return {"item": d.get("name") or base or slot, "names": names, "name": name, "level": level,
                "info": f"Crafting DC {t['dc']}. Condition: {t['condition']}. {AT.data()['use']}",
                "slots": [{"kind": k, "options": o, "value": v} for k, o, v in slots], "lines": lines,
                "notes": notes, "bad": bad,
                "sources": [[x, w] for x, w in AT.sources(chosen, N.Numbers(p, p.last_level() or 1).classes)]}

    def do_template(self, slot, name, level, picks):
        """As the desktop's "Put it on the item": the template's lines replace the ones it put there before."""
        d, own, base, names, name, level, slots = self._template(slot, name, level, picks)
        chosen = [k for _, _, k in slots]
        if not base or AT.problems(chosen, base, level):
            raise ValueError("That template can't go on the item yet: see what it says in red.")
        lines, _ = AT.result(chosen, level, base, own)
        d = self.b.gear.setdefault(slot, {})
        d["text"], d["base"] = "\n".join(x for x in [own] + lines if x), base
        if lines:
            d["template"] = {"name": name, "level": level, "slots": chosen, "lines": list(lines)}
        else:
            d.pop("template", None)

    # ------------------------------------------------------------ Find me a legal fix (importer.fix_build)
    def legal_fix(self):
        """{"changes", "before", "after"}: what the desktop's Find me a legal fix would change."""
        _, changes, before, after = I.fix_build(self.d, self.b)
        return {"changes": changes, "before": before, "after": after}

    def do_legal_fix(self):
        fixed, changes, _, _ = I.fix_build(self.d, self.b)
        if changes:
            self.b.levels, self.b.skills, self.b.overrides = fixed.levels, fixed.skills, fixed.overrides

    # ------------------------------------------------------------ builds to start from, and sharing
    def _compendium(self, key):
        if key not in self._comp:
            self._comp[key] = [(label, rows, link, I.sheet_title(rows, "")) for label, rows, link in CM.load(key, self.d)]
        return self._comp[key]

    def compendium(self, key="top", q=""):
        words = (q or "").lower().split()
        return [{"i": i, "name": label, "info": title if title and title not in label else ""}
                for i, (label, _, _, title) in enumerate(self._compendium(key))
                if all(w in f"{label} {title}".lower() for w in words)]

    def from_compendium(self, key, i):
        self.load(self._compendium_build(key, i).to_json())

    def _compendium_build(self, key, i):
        """As the desktop's CompendiumPicker.take()."""
        label, rows, link, title = self._compendium(key)[i]
        group, tab = CM.split_label(label)
        name = (f"{title} ({tab})" if key == "top" else title) if re.search(r"\d", title or "") else label
        b, _ = I.from_rows(self.d, rows, name, tab=tab)
        old = CM.outdated(label)
        b.notes = ((f"This build is {old}: some of it may no longer work.\n\n" if old else "") +
                   (b.notes + "\n\n" if b.notes else "") + f"Imported from {group} ({tab}): {link}")
        return b

    def share_text(self, parts=None, fmt="Discord"):
        return {"parts": SHARE_PARTS, "default": sorted(ST.DEFAULT), "text": ST.text(self._p(), parts, fmt)}

    # ------------------------------------------------------------ spreadsheets (sheetexport.py, importer.py)
    def sheet_parts(self):
        return {"default": SE.DEFAULT, "ready": bool(self._p().last_level()),
                "parts": [{"key": k, "label": label, "first": k in SE.ON_BUILD_TAB, "empty": SE.nothing_for(self.b, k)} for k, label, _ in SE.PARTS]}

    def make_sheet(self, parts):
        """The PC's .xlsx, as base64."""
        out = io.BytesIO()
        SE.export(self.d, self.b, out, "(phone version)", [k for k, *_ in SE.PARTS if k in parts])
        return base64.b64encode(out.getvalue()).decode("ascii")

    def read_sheet(self, name, data):
        """The builds in a spreadsheet file (base64): [its tab, levels read]. sheet_build() makes one of them."""
        try:
            tabs = I.tabs_from_file(name, base64.b64decode(data))
        except ValueError as e:
            raise ValueError(f"Build Buddy couldn't read that file: {e}")
        self._sheet = name, tabs, []
        if I.from_export(self.d, tabs):
            return [["Build", 0]]                            # Build Buddy's own: nothing to choose
        found = [(I.level_rows(self.d, rows), i) for i, (_, rows) in enumerate(tabs)]
        found = sorted((x for x in found if x[0]), key=lambda x: -x[0])
        if not found:
            raise ValueError("No levels found in that spreadsheet. Build Buddy looks for rows that start with a level number (1 to 30) "
                             "followed by a class name, like the Build Compendium's sheets.")
        self._sheet[2].extend(i for _, i in found)
        return [[tabs[i][0], n] for n, i in found]

    def read_pasted(self, text):
        """Cells copied out of Google Sheets or Excel and pasted: as read_sheet()."""
        return self.read_sheet("Pasted cells.txt", base64.b64encode((text or "").encode("utf-8")).decode())

    def sheet_url(self, link):
        """Where a Google Sheets link downloads from (the page fetches it, then hands it to read_sheet())."""
        return CM.export_url((link or "").strip())

    # the Top-Rated builds, downloaded again from Google Sheets (the page fetches each sheet)
    def top_links(self, data):
        """[[label, sheet id, url]] of the class sheets in the build directory (an .xlsx, base64)."""
        self._top_new = {}
        links = CM._directory_links(io.BytesIO(base64.b64decode(data)))
        if not links:
            raise ValueError("The build directory has no class links (has its layout changed?)")
        return [[label, sid, f"https://docs.google.com/spreadsheets/d/{sid}/export?format=xlsx"] for label, sid in links]

    def top_add(self, label, sid, data):
        self._top_new[sid] = CM.top_sheet(label, io.BytesIO(base64.b64decode(data)), self.d)

    def top_finish(self):
        """Save what came down over the old Top-Rated builds: [sheets, builds, the saved file's text (the page keeps it)]."""
        builds = CM.save_top_rated(self._top_new)
        self._comp.pop("top", None)
        with open(CM.path(CM.COMPENDIUMS[0]), encoding="utf-8") as f:
            return [len(self._top_new), builds, f.read()]

    def top_restore(self, text):
        """The Top-Rated builds the page downloaded before (top_finish()), back in place after a restart."""
        json.loads(text)
        with open(CM.path(CM.COMPENDIUMS[0]), "w", encoding="utf-8") as f:
            f.write(text)
        self._comp.pop("top", None)

    def top_saved(self):
        """{"saved": when the Top-Rated builds were saved, "directory": where the build directory downloads from}."""
        return {"saved": CM.saved_on("top") or "", "directory": CM.export_url(CM.sheet_link(CM.TOP_DIRECTORY))}

    def sheet_build(self, i):
        """{"build", "say"}: one of read_sheet()'s builds, and what to check about it."""
        name, tabs, found = self._sheet
        mine = None if found else I.from_export(self.d, tabs)
        if mine:
            b, notes, edited = mine
            say = "Opened with its gear and buffs."
            if edited:
                say += (" Its Build tab was changed after it was exported, so the levels, feats, skills and starting stats were "
                        "read from there. Check them, and the problems at the top.")
        else:
            rows = tabs[found[i]][1]
            b, notes = I.from_rows(self.d, rows, I.sheet_title(rows, re.sub(r"\.\w+$", "", name)))
            say = (f"{I.level_rows(self.d, rows)} levels read. Check it against the sheet: race, starting stats, Gifts and skills are "
                   "the parts most likely to be missed or misread.")
        return {"build": b.to_json(), "say": say + (f" {len(notes)} thing{'s' if len(notes) > 1 else ''} to check: see the build's Notes."
                                                    if notes else "")}


SHARE_PARTS = [[key, label] for key, label, _ in ST.PARTS]
READS = ("load", "dump", "undo", "redo", "head", "character", "deities", "levels", "colours", "level", "feats", "feat", "problems", "next",
         "numbers", "debuffs", "choice", "goals", "raising", "reach", "found", "spells", "spell", "skills", "skill", "gear", "item", "read_lines", "enchanting", "aspects",
         "gear_sets", "companions", "compare", "guide", "buffs", "compendium", "from_compendium",
         "share_text", "sheet_parts", "make_sheet", "read_sheet", "sheet_build", "shopping", "recipes", "recipe",
         "properties", "property", "custom_lines", "ammo", "template", "legal_fix", "read_pasted", "sheet_url",
         "top_links", "top_add", "top_finish", "top_restore", "top_saved")


def call(phone, name, args):
    """What the page asks for: one of READS, or "do:..." for an edit. JSON in, JSON out."""
    args = json.loads(args)
    if name.startswith("do:"):
        return json.dumps(phone.change(name[3:], args))
    if name not in READS:
        raise ValueError(name)
    return json.dumps(getattr(phone, name)(*args))
