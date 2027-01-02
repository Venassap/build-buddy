"""Compare two builds, or two gear sets on one build (the user's ideas, 2026-12-18): the final numbers side by side.

rows() gives sections of Rows; why() says where a difference comes from. No tkinter here: the window is
dialogs.Compare."""
import re
from collections import namedtuple

import bb_numbers as N
import buffs as BF
import casting as CA
import damage as DM
import debuffs as DB
import gear as G
import goals as GO
import rules as R
import sheetexport as SE
import sharetext as ST

# what counts: (key, the words for it)
MODES = [("full", "With gear and buffs"), ("gear", "With gear only"), ("naked", "Without gear or buffs")]
SAVES = (("Fort", "Fortitude"), ("Ref", "Reflex"), ("Will", "Will"))

# a, b: what each side shows. diff: b - a, or None when it isn't a number. same: nothing to see. pa, pb: the breakdowns
# [(what, value)], or a text
Row = namedtuple("Row", "label a b diff same pa pb")


def worn(build):
    return any((x or {}).get("text") or (x or {}).get("name") or (x or {}).get("base") for x in (build.gear or {}).values())


def best_mode(a, b):
    """The fullest way to count that's fair: one build with gear against one without says little."""
    if BF.any_on(a.buffs) and BF.any_on(b.buffs) and worn(a) == worn(b):
        return "full"
    if worn(a) and worn(b):
        return "gear"
    return "naked" if worn(a) or worn(b) or BF.any_on(a.buffs) or BF.any_on(b.buffs) else "full"


def dressed(build, mode):
    """A copy with only what counts. Without gear, the weapon in hand stays, as a plain one: AB needs it."""
    b = GO.clone(build)
    if mode != "full":
        b.buffs = {}
    if mode == "naked":
        b.gear = {s: {"name": "", "text": "", "base": x["base"]} for s, x in (b.gear or {}).items()
                  if s in ("Main hand", "Off hand") and (x or {}).get("base") in G.weapons()}
    return b


def with_gear_of(build, other, buffs=True):
    """build, wearing the other's gear (and buffs)."""
    b, o = GO.clone(build), GO.clone(other)
    b.gear = o.gear
    if buffs:
        b.buffs = o.buffs
    return b


class Side:
    def __init__(self, data, build, mode):
        self.d, self.mode, self.b = data, mode, dressed(build, mode)
        self.p = R.Planner(data, self.b)
        self.last = self.p.last_level()
        self.n = self._numbers(self.p)
        armed, self.assumed = GO.prepare(data, self.b, "AB", False)
        self.armed = self._numbers(R.Planner(data, armed)) if self.assumed else self.n

    def _numbers(self, p):
        return N.Buffed(p, self.last) if BF.any_on(self.b.buffs) else N.Geared(p, self.last)

    def short(self, parts):
        return SE.short_parts([x for x in parts if not isinstance(x[1], str)], self.n.gear.items)

    def acx(self):
        """AC in the best Expertise the build has, or None."""
        return GO.measure(self.p, self.last, "ACx")["ACx"] if GO.expertise_mode(self.p, self.last) else None

    def picks(self):
        """{feat: the levels it's picked at}"""
        out = {}
        for lv in range(1, self.last + 1):
            for f in self.b.levels[lv - 1]["feats"].values():
                out.setdefault(self.d.feat_name(f), []).append(lv)
        return out

    def classes(self):
        return " / ".join(f"{c} {k}" for c, k in sorted(self.n.classes.items(), key=lambda x: -x[1]))

    def buffs(self):
        st = self.b.buffs or {}
        out = {ST._buff(x): "\u2713" for x in BF.active(st)}
        out.update({x.get("name") or "Custom buff": "\u2713" for x in BF.custom_on(st)})
        out.update({f"{a} potion": f"+{v}" for a, v in (st.get("potions") or {}).items() if v})
        return out


def _num(label, a, b, pa=(), pb=(), zero=True):
    """A row of numbers. None: that side doesn't have it, which counts as 0 unless zero is False."""
    diff = (b or 0) - (a or 0) if zero or None not in (a, b) else None
    return Row(label, "" if a is None else a, "" if b is None else b, diff, a == b, list(pa), list(pb))


def _text(label, a, b, pa="", pb=""):
    return Row(label, a or "", b or "", None, (a or "") == (b or "") and pa == pb, pa, pb)


def rows(data, build_a, build_b, mode="full"):
    """[(section, [Row])]. Both builds need at least one level."""
    a, b = Side(data, build_a, mode), Side(data, build_b, mode)
    na, nb = a.n, b.n
    out = []

    # ---- the numbers
    sec = [_num("Hit points", na.hp()[0], nb.hp()[0], a.short(na.hp()[1]), b.short(nb.hp()[1])),
           _num("Armour class", na.ac()[0], nb.ac()[0], a.short(na.ac()[1]), b.short(nb.ac()[1]))]
    xa, xb = a.acx(), b.acx()
    if xa is not None or xb is not None:
        sec.append(_num("AC in Expertise", xa, xb, zero=False))
    wa, wb = a.armed.weapon_attack("Main hand"), b.armed.weapon_attack("Main hand")
    ua, ub = na.attack_unarmed(), nb.attack_unarmed()
    sec.append(_num("Attack bonus", wa["ab"] if wa else ua[0], wb["ab"] if wb else ub[0],
                    a.short(wa["parts"] if wa else ua[1]), b.short(wb["parts"] if wb else ub[1])))
    sec.append(_text("Attacks", wa["seq"] if wa else ua[2], wb["seq"] if wb else ub[2]))
    sec.append(_text("Weapon", *[f"{w['weapon']}{' (plain)' if s.assumed or mode == 'naked' else ''}" if w else "Unarmed"
                                 for s, w in ((a, wa), (b, wb))]))
    # no weapon: the fists
    wa, wb = wa or a.armed.unarmed_damage(), wb or b.armed.unarmed_damage()
    if wa or wb:
        sec.append(_text("Damage", wa and wa["damage"], wb and wb["damage"]))
        xa, xb = (list(w["extra"]) if w else [] for w in (wa, wb))
        if xa or xb:                        # only the lines that differ, without their explanations (those are in why())
            ca, cb = ([x for x in p if x not in q] or (["the same"] if p == q else []) for p, q in ((xa, xb), (xb, xa)))
            sec.append(_text("Bonus damage", *[", ".join(re.sub(r"(:| \().*", "", x) for x in c) for c in (ca, cb)],
                             "; ".join(xa), "; ".join(xb)))
        sec.append(_text("Critical", wa and wa["crit"], wb and wb["crit"]))
        # every damage line that always counts, on both sides: each build's own ticks wouldn't be a fair match
        ha, hb = (DM.weapons(s.b, s.armed, ticks=False)[0] if w else None for s, w in ((a, wa), (b, wb)))
        for label, k in (("Average hit", "hit"), ("Average critical", "crit")):
            sec.append(_num(label, ha and int(getattr(ha, k)), hb and int(getattr(hb, k))))
    oa, ob = na.weapon_attack("Off hand"), nb.weapon_attack("Off hand")
    if oa or ob:
        sec.append(_num("Off-hand attack bonus", oa and oa["ab"], ob and ob["ab"], a.short(oa["parts"]) if oa else (),
                        b.short(ob["parts"]) if ob else ()))
    sec.append(_num("Base attack bonus", a.p.bab(a.last), b.p.bab(b.last)))
    out.append(("Numbers", sec))

    # ---- saves
    sec = []
    (va, pva), (vb, pvb) = na.spell_save_bonus(), nb.spell_save_bonus()
    for (k, name), x, y in zip(SAVES, na.saves(), nb.saves()):
        sec.append(_num(name, x[1], y[1], a.short(x[2]), b.short(y[2])))
    for (k, name), x, y in zip(SAVES, na.saves(), nb.saves()):
        if va[k] or vb[k]:
            sec.append(_num(f"{name} vs spells", x[1] + va[k], y[1] + vb[k], a.short(x[2] + pva), b.short(y[2] + pvb)))
    out.append(("Saves", sec))

    # ---- defences
    sec = []
    for name, f in (("Spell resistance", lambda m: m.spell_resistance()[0]), ("Concealment %", lambda m: m.concealment()[0])):
        if f(na) or f(nb):
            sec.append(_num(name, f(na) or None, f(nb) or None))
    foe = DM.enemy_ab(a.b)
    if foe:
        sec.append(_num(f"AB {foe}: first attack hits you %", *[round(100 * DM.Taken(m, foe, DB.totals(a.b, m)[1]).rows[0][1]) for m in (na, nb)]))
    ia, ib = na.immunity_totals(), nb.immunity_totals()
    sec += [_num(f"{t} immunity %", ia.get(t), ib.get(t)) for t in sorted(set(ia) | set(ib))]
    if sec:
        out.append(("Defences", sec))

    # ---- spells
    sec = []
    ca, cb = CA.all_caster_levels(na.classes, na.feats), CA.all_caster_levels(nb.classes, nb.feats)
    la, lb = ({x[0]: x[4] for x in CA.spell_levels(m.classes, m.ab)} for m in (na, nb))
    for c in sorted(set(ca) | set(cb)):
        sec.append(_num(f"{c} caster level", ca[c][0] if c in ca else None, cb[c][0] if c in cb else None, zero=False))
    for c in sorted(set(la) | set(lb)):
        if (la.get(c) or 0) > 0 or (lb.get(c) or 0) > 0:
            sec.append(_num(f"{c}: highest spell level", la.get(c), lb.get(c), zero=False))
    if sec:
        out.append(("Spells", sec))

    out.append(("Abilities", [_num(x, na.ab[x], nb.ab[x]) for x in R.ABILITIES]))

    # ---- skills: the ones either has ranks in
    ska, skb = na.all_skills(), nb.all_skills()
    sec = [_num(s, ska[s][0], skb[s][0], a.short(ska[s][1]), b.short(skb[s][1])) for s in sorted(ska)
           if a.b.skills.get(s) or b.b.skills.get(s)]
    if sec:
        out.append(("Skills", sec))

    # ---- what they're made of
    split = a.classes() == b.classes()
    out.append(("Character", [_text("Classes", a.classes(), b.classes()),
                              _text("Race", a.p.race_label() if a.p.race() else "", b.p.race_label() if b.p.race() else ""),
                              _text("Gifts", *[", ".join(sorted(g.replace("Gift of ", "") for g in s.b.gifts)) for s in (a, b)])]))
    pa, pb = a.picks(), b.picks()
    sec = []
    for f in sorted(set(pa) | set(pb), key=lambda f: (min(pa.get(f, []) + pb.get(f, [])), f)):
        # a feat one side picks and the other gets free is on both sides
        cells = [f"level {', '.join(map(str, p[f]))}" if f in p else "free" if f in s.n.feats else "" for p, s in ((pa, a), (pb, b))]
        same = all(cells) and (cells[0] == cells[1] or not split)
        sec.append(Row(f, cells[0], cells[1], None, same, "", ""))
    if sec:
        out.append(("Feats picked", sec))

    if mode != "naked" and (worn(a.b) or worn(b.b)):
        ga, gb = ({s: (name, adds) for s, name, adds in SE.Maker(data, x.b).gear_rows()} for x in (a, b))
        sec = []
        for s in G.SLOTS:
            x, y = ga.get(s, ("", "")), gb.get(s, ("", ""))
            if x[0] or y[0]:
                sec.append(_text(s, x[0], y[0] + (" (changed)" if x[0] == y[0] and x[1] != y[1] else ""), x[1], y[1]))
        out.append(("Gear", sec))
    if mode == "full":
        ba, bb = a.buffs(), b.buffs()
        if ba or bb:
            out.append(("Buffs", [_text(x, ba.get(x), bb.get(x)) for x in list(ba) + [x for x in bb if x not in ba]]))
    return out


# ---------------------------------------------------------------- the damage graph (the user, 2026-12-28; the idea is from
# The Figure's Character Planner)
GRAPH_NOTE = ("Only damage that always applies is counted, not damage against one kind of enemy or what you've ticked on the Numbers "
              "tab. Rapid Shot and Flurry of Blows are used where they help. " + DM.NOT_COUNTED)


HIT_NOTE = ("This is their first attack of a round. Each one after it is 5 AB lower: look 5 to the left. Epic Dodge isn't drawn: it avoids "
            "the first hit of a round. ")
# what each graph's axis is called, and how a point on it reads: "AC 45: yours 120, the other one 90 damage a round"
DAMAGE_AXIS = {"x": "AC", "axis": "Target's AC", "side": "average damage a round", "unit": "", "after": " damage a round"}
HIT_AXIS = {"x": "AB", "axis": "Enemy's AB", "side": "how often their first attack hits, in %", "unit": "%", "after": " of first attacks hit"}
# overtakes()'s words: which way is better, and how to say it
DAMAGE_WORDS = ("AC", 1, "do about the same damage", "does more damage", "does the same or more damage", "does more")
HIT_WORDS = ("AB", -1, "are hit about equally often", "is hit less often", "is hit as often or less", "is hit less")


def graph_acs(*levels):
    """The ACs worth showing: 20 to 80, or lower ones for low-level characters."""
    lo = 20 if max(levels) > 15 else 10
    return list(range(lo, lo + (61 if lo == 20 else 41)))


def hit_abs(*acs):
    """The ABs worth showing for these ACs, in whole tens: from where the lower one is hit only on a 20 to where the higher one is
    always hit (but for a 1)."""
    lo, hi = max(0, (min(acs) - 20) // 10 * 10), -(-max(acs) // 10) * 10
    return list(range(lo, max(hi, lo + 30) + 1))


def graph(data, build_a, build_b, mode="full", sneak=False, conceal=0):
    """{"acs", "a", "b": the damage at each AC, or None when it isn't known, "weapons": what each fights with, "say": who's ahead
    where, "ticks": the numbers up the side, "sneaks": has either sneak attack, "guess": whose weapon
    is made up, "note", "conceal", "blind": what concealment does to each}. sneak: count it on every hit. conceal: the target's
    concealment in %."""
    conceal = int(conceal)
    a, b = Side(data, build_a, mode), Side(data, build_b, mode)
    acs = graph_acs(a.last, b.last)
    ya, yb = (DM.best_rounds(s.b, s.armed, acs, sneak, conceal) for s in (a, b))
    held = [DM.weapons(s.b, s.armed, ticks=False) for s in (a, b)]
    names = []
    for s, ws in zip((a, b), held):
        name = " and ".join(dict.fromkeys(w.name for w in ws)) or "Unarmed"
        names.append(name + (" (plain)" if name != "Unarmed" and (s.assumed or mode == "naked") else ""))
    return {"acs": acs, "a": ya, "b": yb, "weapons": names, "say": overtakes(acs, ya, yb), "ticks": scale(max((ya or [0]) + (yb or [0]))),
            "guess": " ".join(f"{who} has no weapon in it, so it's drawn with a plain {ws[0].name} and nothing in the off hand."
                              for who, s, ws in zip(("Your build", "The other build"), (a, b), held) if s.assumed and ws),
            "sneaks": any(w.sneaks for ws in held for w in ws), "note": GRAPH_NOTE, **DAMAGE_AXIS,
            "conceal": conceal, "blind": blind_fight(a.armed, b.armed) if conceal else ""}


def hit_graph(data, build_a, build_b, mode="full", blind=False):
    """How often an enemy's first attack hits you, for every AB: graph()'s keys, with "acs" the enemy's AB and "a" and "b" the
    chance in %. blind: the enemy has Blind-Fight. (the user, 2027-01-02)"""
    a, b = Side(data, build_a, mode), Side(data, build_b, mode)
    abs_ = hit_abs(a.n.ac()[0], b.n.ac()[0])
    ya, yb = ([round(100 * DM.Taken(s.n, ab).rows[0][1 + bool(blind)], 1) for ab in abs_] for s in (a, b))
    hides = [s.n.concealment()[0] for s in (a, b)]
    return {"acs": abs_, "a": ya, "b": yb, "weapons": [f"AC {s.n.ac()[0]}" + (f", {c}% concealment" if c else "") for s, c in zip((a, b), hides)],
            "say": overtakes(abs_, ya, yb, HIT_WORDS), "ticks": [0, 20, 40, 60, 80, 100], "guess": "", "hides": any(hides), "blind": bool(blind),
            "note": HIT_NOTE + DM.TAKEN_NOT_COUNTED, **HIT_AXIS}


def blind_fight(a, b):
    """Who has Blind-Fight, in words: it decides how much of the target's concealment counts."""
    return {(True, True): "Both have Blind-Fight, which rerolls concealment once.", (False, False): "Neither has Blind-Fight, which rerolls concealment once.",
            (True, False): "Yours has Blind-Fight, which rerolls concealment once. The other one doesn't.",
            (False, True): "The other one has Blind-Fight, which rerolls concealment once. Yours doesn't."}[
                a.has("Blind-Fight"), b.has("Blind-Fight")]


def scale(top):
    """Round numbers for the side of a graph, from 0 to at least top: at most 6 steps."""
    size = 1
    while True:
        for k in (1, 2, 5):
            if top <= 6 * k * size:
                step = k * size
                return list(range(0, step * max(1, -int(-top // step)) + 1, step))
        size *= 10


def overtakes(acs, a, b, words=DAMAGE_WORDS):
    """Who does better at which ACs (or ABs), in words. Less than 1 point of difference counts as the same."""
    what, way, even, better, as_good, short = words
    if a is None or b is None:
        return " and ".join(w for w, y in (("Yours", a), ("The other one", b)) if y is None) + \
            " can't be drawn: that shape's damage isn't covered yet."
    runs = []                                              # [who, first AC, last AC]; "" is about the same
    for ac, x, y in zip(acs, a, b):
        who = "" if abs(x - y) < 1 else "a" if (x - y) * way > 0 else "b"
        if runs and runs[-1][0] == who:
            runs[-1][2] = ac
        else:
            runs.append([who, ac, ac])
    ahead = {w for w, _, _ in runs if w}
    name = {"a": "yours", "b": "the other one", "": "they're about the same"}
    if not ahead:
        return f"They {even} at every {what} shown."
    if len(ahead) == 1:
        who = name[ahead.pop()]
        same = sum(z - y + 1 for w, y, z in runs if not w)
        return f"{who.capitalize()} {as_good if same else better} at every {what} shown."
    if len(runs) > 5:
        total = {k: sum(z - y + 1 for w, y, z in runs if w == k) for k in "ab"}
        more = max(total, key=total.get)
        return f"They swap places several times. {name[more].capitalize()} {short} at {total[more]} of the {len(acs)} {what}s shown."
    bits = []
    for w, y, z in runs:
        where = f"{what} {y}" if y == z else f"{what} {y} to {z}"
        bits.append(f"{where}: {name[w]}{' ' + short if w else ''}")
    return ". ".join(bits) + "."


def why(row, name_a="A", name_b="B"):
    """Where a row's difference comes from: "Boots (dodge) 1 > 3, Haste (dodge) 4 > 0", or what each side's text is."""
    if isinstance(row.pa, str):
        return "\n".join(f"{n}: {x or 'nothing'}" for n, x in ((name_a, row.pa), (name_b, row.pb)) if row.pa or row.pb)
    sums = []
    for parts in (row.pa, row.pb):
        tot = {}
        for what, v in parts:
            tot[what] = tot.get(what, 0) + v
        sums.append(tot)
    x, y = sums
    diff = [k for k in list(x) + [k for k in y if k not in x] if x.get(k, 0) != y.get(k, 0)]
    return ", ".join(f"{k} {x.get(k, 0)} \u2192 {y.get(k, 0)}" for k in diff)


def in_set(build, name):
    """A copy of the build in one of its gear sets."""
    b = GO.clone(build)
    b.gear = GO.copy.deepcopy(build.gear_sets[name])
    return b


def remarks(data, mine, other, name, mode):
    """What to know before reading the numbers, as one text: nothing to compare, other levels, no gear or buffs in one."""
    a_last, b_last = (R.Planner(data, x).last_level() for x in (mine, other))
    if not a_last or not b_last:
        return f"{'Your build' if not a_last else name} has no classes yet, so there's nothing to compare."
    say = []
    if a_last != b_last:
        say.append(f"Your build is at level {a_last}, the other at level {b_last}.")
    if mode != "naked":
        for who, x, y in (("Your build", mine, other), ("The other build", other, mine)):
            missing = [w for w, has in (("gear", worn(x)), ("buffs", mode != "full" or BF.any_on(x.buffs))) if not has]
            if missing and (worn(y) or BF.any_on(y.buffs)):
                say.append(f"{who} has no {' or '.join(missing)} in it, so its numbers are lower.")
    elif worn(mine) != worn(other):
        say.append("Only one of them has gear, so gear and buffs are left out.")
    return " ".join(say)


def explain(row, name):
    """The text under a row that's picked."""
    got = why(row, "Yours", name)
    if isinstance(row.pa, str):
        return got or "\n".join(f"{w}: {x}" for w, x in (("Yours", row.a), (name, row.b)) if x)
    return f"{row.label}, yours \u2192 the other: {got}" if got else ""


def text(sections, name_a, name_b, mode="full", changed=True):
    """The comparison as plain text, to paste anywhere. changed: only the rows that differ."""
    out = [f"{name_a} vs {name_b}", dict(MODES)[mode]]
    for title, rs in sections:
        rs = [r for r in rs if not (changed and r.same)]
        if rs:
            out += ["", title]
            for r in rs:
                d = f" ({r.diff:+d})" if r.diff else ""
                out.append(f"{r.label}: {r.a if r.a != '' else '-'} | {r.b if r.b != '' else '-'}{d}")
    return "\n".join(out)
