"""Build Buddy on a phone: what the screens in mobile/ show and change, as plain JSON. The rules and the maths are the
desktop version's own files (rules.py, bb_numbers.py, gear.py...), run in the browser by Pyodide; this file only puts
them in the shape of a phone screen. No tkinter and no browser in here, so test_rules.py can test it."""
import json
import re

import rules as R
import bb_numbers as N
import buffs as BF
import classlines as CLL
import compendiums as CM
import damage as DM
import essences as ES
import gear as G
import goals as GO
import importer as I
import sharetext as ST
import spells as SP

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

    # ------------------------------------------------------------ the build
    def _p(self):
        return R.Planner(self.d, self.b)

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
        if build is not None and (not isinstance(build, dict) or not isinstance(build.get("levels"), list)):
            raise ValueError("That isn't a Build Buddy build.")
        self.b = R.Build.from_json(build) if build else R.Build()
        self.past, self.future = [], []

    def dump(self):
        return self.b.to_json()

    def head(self):
        p = self._p()
        probs = p.problems()
        return {"name": self.b.name, "undo": bool(self.past), "redo": bool(self.future), "last": p.last_level(),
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
                    bits = [x for x in dd["abilities"] if x not in ("Skill Bonus", "None")][:2] + dd["power"][:1]
                    dom_info.append(f"{dn}: " + "; ".join(bits))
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
        gopts = [["", "None"]] + [[g["name"], g["name"] + (f" ({R.gift_short(g)})" if R.gift_short(g) else "")]
                                  for g in gifts]
        dei = d.deities.get(b.deity) if b.deity else None
        start, end = p.start_abilities(), p.abilities(R.MAX_LEVEL)
        return {"fields": fields, "deity": {"name": b.deity or "", "info": self._deity_line(dei) if dei else ""},
                "gifts": [{"key": f"gift{i}", "label": f"Gift {i + 1}", "value": b.gifts[i] if i < len(b.gifts) else "",
                           "options": gopts, "info": [effect[b.gifts[i]]] if i < len(b.gifts) and b.gifts[i] in effect else []}
                          for i in range(3)],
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
            slots = p.slots_at(lv) if cid is not None else []
            out.append({"lv": lv, "class": f"{self.d.classes[cid]['name']} {n}" if cid is not None else "",
                        "bab": p.bab(lv) if cid is not None else "", "up": row.get("increase") or "",
                        "needs_up": lv in R.ABILITY_INCREASE_LEVELS and cid is not None and not row.get("increase"),
                        "feats": [self.d.feat_name(f) for f in row["feats"].values()],
                        "open": max(0, len(slots) - len(row["feats"])), "mark": worst.get(lv, "")})
        return out

    def level(self, lv):
        p = self._p()
        cid, n = p.class_level_at(lv)
        picks = self.b.levels[lv - 1]["feats"]
        slots, have = [], set()
        for key, kind, scid in p.slots_at(lv) if cid is not None else []:
            have.add(key)
            fid = picks.get(key)
            what = "Race bonus" if key.startswith("race") else "General" if kind == "general" else \
                f"{self.d.classes[scid]['name']} bonus"
            why = self._why_not(p, lv, key, kind, scid, fid) if fid is not None else []
            slots.append({"key": key, "label": what + " feat", "feat": self.d.feat_name(fid) if fid is not None else "",
                          "bad": any(not w.startswith("~") for w in why)})
        slots += [{"key": k, "label": "No slot for this any more", "feat": self.d.feat_name(f), "bad": True, "gone": True}
                  for k, f in picks.items() if k not in have]
        also = []
        for fid in picks.values():
            also += [x for x in p.pick_grants(fid) if x not in also]
        return {"lv": lv, "class": self.d.classes[cid]["name"] if cid is not None else "", "n": n,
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

    def feats(self, lv, key, q="", every=False):
        """The feats for one slot: the ones that fit, or all of them with why not."""
        p, q = self._p(), (q or "").lower().strip()
        kind, cid = self._slot(p, lv, key)
        owned, rows = p.owned_for_pick(lv, key), []
        for f in self.d.feats.values():
            if (q and q not in f["name"].lower()) or (f["requires"].get("spell_level") or 0) >= 100:
                continue
            fits = p.slot_allows(kind, cid, f["id"], lv)[0]
            nobody = kind == "general" and not f["all_classes"] and f["id"] not in self.d.feat_classes   # DM tools
            if not fits and (not every or nobody):
                continue
            rs = self._why_not(p, lv, key, kind, cid, f["id"], owned)
            hard = any(not x.startswith("~") for x in rs)
            if hard and not every:
                continue
            rows.append({"id": f["id"], "name": f["name"], "bad": rs if hard else [], "warn": bool(rs) and not hard})
        return sorted(rows, key=lambda r: (bool(r["bad"]), r["name"]))

    def feat(self, lv, key, fid):
        p, f = self._p(), self.d.feats[fid]
        kind, cid = self._slot(p, lv, key)
        return {"id": fid, "name": f["name"], "why": [x.lstrip("~") for x in self._why_not(p, lv, key, kind, cid, fid)],
                "requires": "; ".join(p.describe_requirements(fid)) or "nothing", "text": f["description"]}

    def do_feat(self, lv, key, fid):
        if fid is None:
            self.b.levels[lv - 1]["feats"].pop(key, None)
        else:
            self.b.levels[lv - 1]["feats"][key] = fid

    def problems(self):
        return [{"lv": x.level, "kind": x.kind, "text": x.text}
                for x in sorted(self._p().problems(), key=lambda x: (-RANK[x.kind], x.level))]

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
                  goals=[{"name": GO.SHORT[k], "now": now[k], "goal": g} for k, g in goals.items()])
        hp, parts = n.hp()
        chips.append(["HP", hp])
        block("Hit points", f"{hp}" + (f" (naked {n0.hp()[0]})" if more else ""), parts,
              ["Temporary: " + ", ".join(n.temp_hp())] if buffed and n.temp_hp() else [])

        picks = self.b.overrides.get("damage_picks") or {}
        armed = False
        for key, slot, double in DM.slots(n):
            wa = n.weapon_attack(slot, double_offhand=double)
            if not wa:
                continue
            block(f"{wa['weapon']} ({'other end' if double else slot.lower()})", wa["seq"], wa["parts"],
                  damage=self._damage(n, key, wa, n.gear.items[slot].vs, picks))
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
        block("Unarmed attack", seq, parts, said)
        if not armed:
            chips.append(["Unarmed", seq.split("/")[0]])
            if fists:
                blocks[-1]["damage"] = self._damage(n, "Unarmed", fists, [], picks)
                w = DM.Weapon(n, "Unarmed", fists, picks.get("Unarmed") or [])
                chips.append(["Hit / crit", f"{int(w.hit)} / {int(w.crit)}"])
            blocks.append(self._round(n))

        ac, parts, notes = n.ac()
        chips.append(["AC", ac])
        block("Armour class", f"{ac}" + (f" (naked {n0.ac()[0]})" if more else ""), parts, notes)
        chips.append(["Fort / Ref / Will", " / ".join(str(x[1]) for x in n.saves())])
        for name, total, parts in n.saves():
            block(name, total, parts)
        vs, parts = n.spell_save_bonus()
        block("Saves vs spells", " / ".join(str(x[1] + vs[k]) for x, k in zip(n.saves(), ("Fort", "Ref", "Will"))), parts,
              [] if parts else ["The same as your saves. Every 5 Spellcraft gives +1."])
        CLL.draw(n, block, lambda what, text: blocks[-1].update(choice=what, choice_text=text))
        asf, parts = n.spell_failure()
        if parts:
            block("Arcane spell failure", f"{asf}%", [(w, f"{v:+d}%") for w, v in parts])
        other = n.other_lines()
        if other:
            block("Other", "", [], other)
        return {"last": self._p().last_level(), "lv": n.level, "chips": chips, "blocks": blocks,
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
        ac, on = DM.setup(self.b)
        rd = {"ac": ac, "modes": [{"name": m, "less": v, "on": m in on} for m, v in DM.modes(n).items()], "attacks": []}
        out = {"title": "Damage per round", "total": "", "parts": [], "notes": [], "round": rd}
        if ac:
            r = DM.per_round(self.b, n, ac, on)
            out["total"] = (f"about {int(r.total)} " if r.damage_known else "") + f"against AC {ac}"
            rd["attacks"] = [[a.what, f"{a.ab:+d}", DM.percent(a.hits), DM.percent(a.crits),
                              f"{a.average:.1f}" if r.damage_known else ""] for a in r.attacks]
            out["notes"] = list(r.notes)
        return out

    def do_pick_damage(self, key, name):
        picks = dict(self.b.overrides.get("damage_picks") or {})
        old = list(picks.get(key) or [])
        picks[key] = [x for x in old if x != name] if name in old else old + [name]
        self._override("damage_picks", {k: v for k, v in picks.items() if v})

    def do_round(self, ac, on):
        if ac:
            DM.save_setup(self.b, max(0, min(200, int(ac))), on)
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
        return {"slots": slots,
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
        groups = {g: [] for g in BF.GROUPS}
        for name, (grp, _, needs) in BF.BUFFS.items():
            can = not needs or needs in feats
            kind, short, _ = SP.source(self.d, nums, name, needs) if nums else ("", "", "")
            groups[grp].append({
                "name": name, "label": BF.short_name(name), "on": name in ticked, "can": can, "own": kind == "own",
                "from": short, "replaced": name in ticked and name not in act,
                "text": BF.describe(name, cl, last or 1, feats | classes) if can else f"needs {needs}"})
        return {"cl": st.get("cl") or "", "auto": auto,
                "potions": [[a, (st.get("potions") or {}).get(a, 0)] for a in SHOWN_ABILITIES],
                "groups": [{"name": g, "rows": rows} for g, rows in groups.items() if rows],
                "custom": [{"name": e.get("name") or "Custom buff", "text": e.get("text") or "", "on": e.get("on", True)}
                           for e in st.get("custom") or []]}

    def do_buff(self, name, on):
        if name not in BF.BUFFS:
            raise ValueError(name)
        act = [x for x in (BF.RENAMED.get(x, x) for x in self.b.buffs.get("active", [])) if x != name]
        self.b.buffs["active"] = act + ([name] if on else [])           # ticked last = cast last

    def do_buff_level(self, cl):
        self.b.buffs["cl"] = max(1, min(40, int(cl))) if cl else None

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
        """Open a compendium build (as the desktop's CompendiumPicker.take())."""
        label, rows, link, title = self._compendium(key)[i]
        group, tab = CM.split_label(label)
        name = (f"{title} ({tab})" if key == "top" else title) if re.search(r"\d", title or "") else label
        b, _ = I.from_rows(self.d, rows, name, tab=tab)
        old = CM.outdated(label)
        b.notes = ((f"This build is {old}: some of it may no longer work.\n\n" if old else "") +
                   (b.notes + "\n\n" if b.notes else "") + f"Imported from {group} ({tab}): {link}")
        self.load(b.to_json())

    def share_text(self, parts=None, fmt="Discord"):
        return {"parts": SHARE_PARTS, "default": sorted(ST.DEFAULT), "text": ST.text(self._p(), parts, fmt)}


SHARE_PARTS = [[key, label] for key, label, _ in ST.PARTS]
READS = ("load", "dump", "undo", "redo", "head", "character", "deities", "levels", "level", "feats", "feat", "problems",
         "numbers", "choice", "skills", "skill", "gear", "item", "read_lines", "buffs", "compendium", "from_compendium",
         "share_text")


def call(phone, name, args):
    """What the page asks for: one of READS, or "do:..." for an edit. JSON in, JSON out."""
    args = json.loads(args)
    if name.startswith("do:"):
        return json.dumps(phone.change(name[3:], args))
    if name not in READS:
        raise ValueError(name)
    return json.dumps(getattr(phone, name)(*args))
