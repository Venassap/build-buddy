"""Assembly Templates: how ammunition and thrown weapons are enchanted on Arelith. The basin charges gold for every item
in the stack (user, 2026-11-29: 50 throwing axes, 8 motes = 120,000 gold), so nobody uses it for these. Rules in
data/wiki/assembly_template.json (wiki Assembly Template page). PGCC (user, 2026-11-29): Darkfire, Greater Magic Weapon
and Deafening Clang as the wiki says, Blade Thirst isn't; throwing daggers work."""
import json
import os
import re

import gear as G

EMPTY = "(empty)"
_D = None


def data():
    global _D
    if _D is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "wiki", "assembly_template.json"),
                  encoding="utf-8") as f:
            _D = json.load(f)
    return _D


def is_thrown(base):
    """A thrown weapon (darts, shuriken, throwing axes / daggers). A sling is a launcher, though it's in both groups."""
    w = G.weapons().get(base) if base else None
    return bool(w) and set(w["groups"]) == {"Thrown"}


def applies(slot, base):
    return slot == "Ammo" or slot in ("Main hand", "Off hand") and is_thrown(base)


def template(name):
    return next((t for t in data()["templates"] if t["name"] == name), None)


def slot_kinds(name):
    """["Stable", "Stable", "Unstable"] for the Stable template."""
    t = template(name)
    return ["Stable"] * t["stable"] + ["Unstable"] * t["unstable"] if t else []


def options(kind):
    """What goes in a slot. Stable: permanent essences. Unstable: temporary essences and weapon spells."""
    key = "permanent" if kind == "Stable" else "temporary"
    e = data()[key]
    out = [EMPTY] + [f"{key.title()} essence: {a} {t}" for t in e["types"] for a in e["amounts"]]
    if kind != "Stable":
        for s in data()["spells"]:
            out += [f"{s['name']} ({c})" for c in s["choices"]] if s.get("choices") else [s["name"]]
    return out


def spell(option):
    name = re.sub(r" \(.+\)$", "", option or "")
    return next((s for s in data()["spells"] if s["name"] == name), None)


def physical_type(base):
    """The damage the physical spells add: Slashing on piercing ammunition (throwing daggers too: PGCC), Piercing on
    slashing or bludgeoning."""
    own = G.AMMO_DAMAGE.get(base) or G.weapon_damage_type(base or "")
    return "Piercing" if own in ("Slashing", "Bludgeoning") else "Slashing"


def effects(option, level, base):
    """{"damage": [(amount, type, only vs or "")], "wounding": DC} of one slot."""
    out = {"damage": [], "wounding": 0}
    m = re.match(r"(?:Permanent|Temporary) essence: (\S+) (\w+)$", option or "")
    if m:
        out["damage"].append((m.group(1), m.group(2), ""))
        return out
    s = spell(option)
    if not s:
        return out
    step = [e for lv, e in s["steps"] if lv <= max(1, level)][-1]
    pick = re.search(r"\((.+)\)$", option)
    for d in step["damage"]:
        t = physical_type(base) if d[1] == "Physical" else pick.group(1) if d[1] == "*" and pick else d[1]
        out["damage"].append((d[0], t, d[2] if len(d) > 2 else ""))
    out["wounding"] = step.get("wounding", 0)
    return out


def average(amount):
    m = re.match(r"(\d+)d(\d+)$", amount)
    return int(m.group(1)) * (int(m.group(2)) + 1) / 2 if m else float(amount)


def problems(slots, base, level=30):
    """Why these can't go on one template: [text]. Each damage type fits once (PGCC, user, 2026-11-29: "This template
    already has an essence of that energy type" for Keen Edge on Greater Magic Weapon, a cold essence on Elemental
    Weapon (cold), and sonic with Deafening Clang). The exceptions (PGCC too): Darkfire can join fire and negative
    essences, and "only vs" divine damage (Bless Weapon, Holy Sword) can join a divine essence."""
    out, seen = [], {}
    for s in slots:
        if not s or s == EMPTY:
            continue
        if s == "Darkfire":
            keys = [("Darkfire", "")]
        elif (spell(s) or {}).get("physical"):
            keys = [("Physical", "")]
        else:
            keys = list(dict.fromkeys((kind, vs) for _, kind, vs in effects(s, level, base)["damage"]))
        hit = next((k for k in keys if k in seen), None)
        if hit:
            kind = hit[0] + (f" vs {hit[1]}" if hit[1] else "")
            out.append(f"{s} can't go on: the template already has {kind} ({seen[hit]})")
        for k in keys:
            seen.setdefault(k, s)
    return out


def without(text, lines):
    """The item's text without the lines a template added: one line each, from the end (the item can have its own line
    that reads the same)."""
    rows = text.splitlines()
    for line in lines:
        for i in range(len(rows) - 1, -1, -1):
            if rows[i].strip() == line.strip():
                del rows[i]
                break
    return "\n".join(rows).strip()


def _line(amount, kind, vs):
    if not vs:
        return G.property_line("Damage", kind, amount)
    group = "Alignment Group" if vs == "Evil" else "Racial Group"
    return f"Damage Bonus vs. {group}: {vs} {kind} {amount} Damage"


def result(slots, level, base, own_text=""):
    """(lines, notes): the property lines the template puts on the ammunition. Damage of one type doesn't add up: the
    highest counts (wiki). own_text: the ammunition's own properties."""
    best, order, dropped = {}, [], []
    wound = 0
    for s in slots:
        e = effects(s, level, base)
        wound = max(wound, e["wounding"])
        for amount, kind, vs in e["damage"]:
            key = (kind, vs)
            if key not in best:
                order.append(key)
                best[key] = (amount, s)
            else:
                low = (amount, s)
                if average(amount) > average(best[key][0]):
                    low, best[key] = best[key], (amount, s)
                dropped.append(f"{low[0]} {kind}{' vs ' + vs if vs else ''} ({low[1]}) doesn't count: only the highest "
                               f"{kind} damage does")
    notes = list(dropped)
    own = {}
    for d in G.Item("Ammo", own_text, "own").damage:
        m = re.match(r"(\d+(?:d\d+)?) (\w+)", d)
        if m:
            own[m.group(2)] = max(own.get(m.group(2), 0), average(m.group(1)))
    lines = []
    for kind, vs in order:
        amount = best[(kind, vs)][0]
        if not vs and kind in own:
            if own[kind] >= average(amount):
                notes.append(f"{amount} {kind} doesn't count: the item's own {kind} damage is at least as high")
                continue
            notes.append(f"The item's own {kind} damage is lower, so only the template's {amount} counts in game. "
                         f"Numbers lists both: delete the item's own {kind} line")
        lines.append(_line(amount, kind, vs))
    if ("Divine", "") in best:      # in game: against those targets only the higher divine damage counts
        always = best[("Divine", "")][0]
        for k, vs in order:
            if k == "Divine" and vs:
                top = max(always, best[(k, vs)][0], key=average)
                notes.append(f"Against {vs} only the higher divine damage counts ({top}), not both")
    if wound:
        lines.append(f"On Hit: Bleeding Wound DC={wound}")      # as the game words it
    return lines, notes


def sources(slots, classes=()):
    """Where the chosen spells come from: [(text, warn)]."""
    out, seen = [], set()
    for o in slots:
        s = spell(o)
        if not s or s["name"] in seen:
            continue
        seen.add(s["name"])
        mine = any(c in classes for c in s["classes"])
        text = f"{s['name']}: cast by a {' / '.join(s['classes'])}" + (f", or from a {s['item']}" if s["item"] else
                                                                        " (there's no wand or scroll)")
        if not mine and not s["item"]:
            text += " - your build has none of these classes"
        if s.get("note"):
            text += f"; {s['note']}"
        out.append((text, not mine and not s["item"]))
    return out
