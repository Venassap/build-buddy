"""Share as text: the finished build as a short summary to paste anywhere (the user's idea, 2026-12-18).

It shows off the end result, so only the numbers and skills are in by default. The parts someone needs to copy the build
(abilities, levels, feats, gear, buffs) are there to tick (the user, 2026-12-20). No tkinter here: bots can use it too."""
import rules as R
import bb_numbers as N
import buffs as BF
import casting as CA
import damage as DM
import gear as G

HOME = "https://venassap.github.io/build-buddy/"          # the browser version
GITHUB = "https://github.com/Venassap/build-buddy"
MADE_WITH_AI = ("Claude Code, Anthropic's AI coding tool, wrote all of Build Buddy's code. Venassap runs the project: deciding "
                "what it should do, and testing it against real characters in the PGCC.")

# (key, what the tick box says, on by default)
PARTS = [("numbers", "Numbers", True), ("skills", "Skills", True), ("abilities", "Abilities", False),
         ("levels", "Levels", False), ("feats", "Feats", False), ("gear", "Gear", False), ("buffs", "Buffs", False)]
DEFAULT = [k for k, _, on in PARTS if on]
# where it's going: how that place writes bold
FORMATS = {"Discord": ("**", "**"), "WhatsApp": ("*", "*"), "Forum (BBCode)": ("[b]", "[/b]"), "Plain text": ("", "")}
DISCORD_LIMIT = 2000            # characters in one Discord message, without Nitro


def _buff(name):
    """The buff list's short name; an Ioun stone there is only its colour, as its group says the rest."""
    return f"Ioun stone ({BF.IOUN[name[12:name.index(')')]][0]})" if name.startswith("Ioun stone (") else BF.short_name(name)


def _saves(n, extra=None):
    return "/".join(str(x[1] + (extra or {}).get(k, 0)) for x, k in zip(n.saves(), ("Fort", "Ref", "Will")))


def _weapon_lines(b, n, plain):
    """A line per weapon held, or the unarmed attack. plain: the numbers with gear only, or None."""
    out = []
    calls = [("Main hand", False), ("Off hand", False)]
    w = n.gear.weapon("Main hand")
    if w and w["double"]:
        calls = [("Main hand", False), ("Main hand", True)]
    for slot, double in calls:
        wa = n.weapon_attack(slot, double_offhand=double)
        if not wa:
            continue
        was = plain.weapon_attack(slot, double_offhand=double) if plain else None
        line = wa["weapon"] + (" (other end)" if double else " (off hand)" if slot == "Off hand" else "") + f" {wa['seq']}"
        if was:
            line += f" ({was['seq'].split('/')[0]})"
        line += f", {wa['damage'].replace(' +', '+')}, crit {wa['crit'].split(' (')[0].replace(' / ', '/')}"
        # the damage lines ticked on the Numbers tab
        picked = ((b.overrides or {}).get("damage_picks") or {}).get("Other end" if double else slot) or []
        found = N.damage_lines(list(wa["extra"]) + [f"Critical {wa['crit']}"] + list(n.gear.items[slot].vs) +
                               list(wa["notes"]))
        on = [d[0] for d in found if d and d[1] in picked]
        if on:
            w = DM.Weapon(n, "Other end" if double else slot, wa, picked)
            line += f", about {int(w.hit)} a hit, crits for {int(w.crit)}"
        out.append(line)
    if not out:
        was = f" ({plain.attack_unarmed()[2].split('/')[0]})" if plain else ""
        line = f"Unarmed {n.attack_unarmed()[2]}{was}"
        for w in DM.weapons(b, n) if DM.fights_unarmed(n) else []:
            line += f", {w.wa['damage'].replace(' +', '+')}, crit {w.wa['crit'].split(' (')[0].replace(' / ', '/')}, about " \
                f"{int(w.hit)} a hit, crits for {int(w.crit)}"
        out.append(line)
    return out


def _runs(p, last):
    """["1-3 Bard", "4-7 Paladin", ...]"""
    runs = []
    for lv in range(1, last + 1):
        name = p.d.classes[p.class_level_at(lv)[0]]["name"]
        if runs and runs[-1][0] == name:
            runs[-1][2] = lv
        else:
            runs.append([name, lv, lv])
    return [f"{a}-{z} {c}" if a != z else f"{a} {c}" for c, a, z in runs]


def text(p, parts=None, fmt="Discord"):
    """The build as text, with the PARTS asked for. "" while it has no classes."""
    b, d = p.b, p.d
    parts = set(DEFAULT if parts is None else parts)
    left, right = FORMATS[fmt]
    last = p.last_level()
    if not last:
        return ""

    def head(title, note=""):
        return ["", f"{left}{title}{right}" + (f" ({note})" if note else "")]

    st = b.buffs or {}
    buffed = BF.any_on(st)
    worn = any(G.Gear(d, b.gear).worn(s) for s in G.SLOTS)
    geared = N.Geared(p, last)
    n = N.Buffed(p, last) if buffed else geared
    plain = geared if buffed and worn else None             # shown in brackets
    total = "buffed" if buffed else "with gear" if worn else "naked"

    name = (b.name or "My build").strip()
    classes = sorted(n.classes.items(), key=lambda x: -x[1])
    out = [f"{left}{name}{right}", " / ".join(f"{c} {k}" for c, k in classes) + (f" (level {last})" if last < R.MAX_LEVEL else "")]
    who = [p.race_label() if p.race() else "", R.ALIGNMENT_NAMES.get(b.alignment, "") if b.alignment else "", b.deity or ""]
    if any(who):
        out.append(", ".join(x for x in who if x))
    if b.domains and "Cleric" in n.classes:
        out.append("Domains: " + ", ".join(b.domains))
    if b.gifts:
        out.append("Gifts: " + ", ".join(g[8:] if g.startswith("Gift of ") else g for g in b.gifts))

    if "numbers" in parts:
        def both(f):
            return str(f(n)) + (f" ({f(plain)})" if plain else "")
        out += head("Numbers, " + (total if total != "naked" else "without gear or buffs"), "gear only in brackets" if plain else "")
        out.append(f"HP {both(lambda m: m.hp()[0])} | AC {both(lambda m: m.ac()[0])}")
        out.append(f"Fort/Ref/Will {both(_saves)}")
        vs = n.spell_save_bonus()[0]
        if any(vs.values()):
            out.append(f"Against spells {_saves(n, vs)}")
        out += _weapon_lines(b, n, plain)
        levels = CA.all_caster_levels(n.classes, n.feats)
        for cls, _, _, _, best in CA.spell_levels(n.classes, n.ab):
            if best > 0 and n.classes.get(cls, 0) >= 10:        # a dip's few spells aren't worth a line
                cl = f", caster level {levels[cls][0]}" if cls in levels else ""
                out.append(f"{cls} spells up to level {best}{cl}")
        if n.spell_resistance()[0]:
            out.append(f"Spell resistance {n.spell_resistance()[0]}")
        if n.concealment()[0]:
            out.append(f"Concealment {n.concealment()[0]}%")
    if "skills" in parts and b.skills:
        out += head("Skills", {"buffed": "ranks, then the buffed total", "with gear": "ranks, then the total with gear"}.get(total, "ranks, then the total"))
        out.append(", ".join(f"{s} {r} ({n.skill(s)[0]})" for s, r in sorted(b.skills.items()) if s in d.skill_by_name))
    if "abilities" in parts:
        start, soft = p.start_abilities(), buffed or worn
        out += head("Abilities", f"start > level {last}" + (f" > {total}" if soft else ""))
        out.append(" | ".join(f"{a} {start[a]} > {n.hard[a]}" + (f" > {n.ab[a]}" if soft else "") for a in R.ABILITIES))
    if "levels" in parts:
        out += head("Levels") + [", ".join(_runs(p, last))]
        up = [lv.get("increase") for lv in b.levels[:last]]
        if any(up):
            out.append("Ability increases: " + ", ".join(f"{a} +{up.count(a)}" for a in R.ABILITIES if a in up))
    if "feats" in parts:
        rows = [f"{i}: " + ", ".join(d.feat_name(f) for f in lv["feats"].values())
                for i, lv in enumerate(b.levels[:last], 1) if lv["feats"]]
        if rows:
            out += head("Feats") + rows
    if "gear" in parts and worn:
        rows = []
        for s in G.SLOTS:
            it = (b.gear or {}).get(s) or {}
            if it.get("name") or it.get("text") or it.get("base"):
                base = it.get("base") if isinstance(it.get("base"), str) else None
                rows.append(f"{s}: {it.get('name') or base or 'custom'}")
        out += head("Gear") + rows
    if "buffs" in parts and buffed:
        rows = [_buff(x) for x in BF.active(st)] + [x.get("name") or "Custom buff" for x in BF.custom_on(st)]
        rows += [f"{a} potion +{v}" for a, v in (st.get("potions") or {}).items() if v]
        out += head("Buffs") + [", ".join(rows)]
    return "\n".join(out + ["", f"Made with Build Buddy: {HOME}"])
