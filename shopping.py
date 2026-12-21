"""The build's gear as a shopping list: for every slot, how to get the item (a crafting recipe, or a base item to
enchant) and what has to be enchanted onto it, with the motes and gold. Plain text, to read, copy or save."""
import re

import enchant as EN
import essences as ES
import gear as G

_RECIPES = {}


def recipe(name):
    """The crafting recipe with this item's name ({n, type, craft, lv, pr, ...}), or None."""
    if not _RECIPES:
        import json
        import os
        import rules as R
        try:
            with open(os.path.join(R.DATA, "recipes.json"), encoding="utf-8") as f:
                d = json.load(f)
            for r in (d["recipes"] if isinstance(d, dict) else d):
                _RECIPES.setdefault(r["n"].strip().lower(), r)
        except (OSError, ValueError, KeyError):
            _RECIPES[""] = None
    return _RECIPES.get((name or "").strip().lower())


def _key(line):
    return re.sub(r"[\s()]+", " ", line.lower()).strip()


# lines that aren't properties to get (they come with the item, or only describe it)
_SKIP = re.compile(r"^(mundane item|weight reduction|weight\b|base item|only use?able by|tier \d+ rune)", re.I)


def _lines(text):
    return [l.strip() for l in (text or "").splitlines() if l.strip()]


def slot_entry(slot, saved, level, tier_n):
    """One slot's line on the list: {slot, name, how, base, get: [lines to enchant], motes, gold, over, has}."""
    name = (saved.get("name") or "").strip()
    text = saved.get("text") or ""
    base = saved.get("base")
    weapon = G.weapons().get(base) if slot in ("Main hand", "Off hand") and base else None
    rec = recipe(name)
    lines = _lines(text)
    if rec:
        built_in = [l.strip() for l in (rec.get("pr") or "").split(";") if l.strip()]
        have = {_key(l) for l in built_in}
        extra = [l for l in lines if _key(l) not in have]
        how = f"Craft: {rec['craft']}" + (f", recipe level {rec['lv']}" if rec.get("lv") else "") + \
              (f" ({rec['type']})" if rec.get("type") else "")
        native_text = "\n".join(l for l in lines if _key(l) in have)
    else:
        extra = list(lines)
        kind = base if isinstance(base, str) and base else ("Armour" if slot == "Armour" else slot.rstrip(" 12"))
        if slot == "Armour" and str(base).isdigit():
            kind = f"armour, base AC {base}"
        how = f"Base item: {kind} (craft or buy a plain one)"
        native_text = ""
        built_in = []
    for a in saved.get("added") or []:
        if a.strip() and _key(a) not in {_key(x) for x in extra}:
            extra.append(a.strip())
    get = [l for l in extra if not _SKIP.match(l)]
    item = G.Item(slot, text, name, base)
    native = G.Item(slot, native_text, name, base)
    used, _ = EN.item_motes(native, weapon)
    motes, _ = EN.added_motes(get, item, weapon)
    gold = EN.gold(used, motes) if motes else 0
    cap = EN.capacity(level, tier_n, item, weapon, get)
    return {"slot": slot, "name": name or slot, "how": how, "get": get, "motes": motes, "gold": gold,
            # a recipe item comes over its cap with what it has; only what you add has to fit
            "over": bool(get) and cap["free"] < 0, "free": cap["free"], "recipe": rec, "built_in": built_in,
            "essences": dict({k: v for k, v in ES.of(saved, slot).items() if v},
                             **({"defensive": ES.defensive(saved, slot) + " resistance"} if ES.defensive(saved, slot) else {})),
            "rune": next((EN.rune_item(int(m.group(1)), slot, base, name) + f" (tier {m.group(1)})"
                          for m in (re.match(r"Tier (\d) Rune \(crafted", l, re.I) for l in lines) if m), None),
            "essence_warn": ES.lines(saved, slot, item.damage)[2]}


def entries(build, level, tier_n):
    out = []
    for slot in G.SLOTS:
        saved = (build.gear or {}).get(slot) or {}
        if (saved.get("name") or "").strip() or (saved.get("text") or "").strip():
            out.append(slot_entry(slot, saved, level, tier_n))
    return out


def crafter(nums, build):
    """(level, tier) of whoever enchants: the build itself (at the level nums is for), or the other crafter set in the Enchanter."""
    c = (getattr(build, "overrides", None) or {}).get("crafter") or {}
    if c.get("on"):
        lv = int(c.get("level") or 1)
        return lv, min(int(c.get("tier") or 0), EN.tier_cap(lv))
    return nums.level, EN.tier(nums)[0]


def text(build, nums):
    """The shopping list as plain text."""
    level, tier_n = crafter(nums, build)
    es = entries(build, level, tier_n)
    title = f"{build.name or 'Build'} - gear shopping list"
    out = [title, "=" * len(title), f"For character level {nums.level}. Enchanting worked out for a level {level} "
           f"crafter, Dweomercraft tier {tier_n}.", ""]
    if not es:
        return "\n".join(out + ["No gear yet: fill in the Gear tab first."])
    w = max(len(e["slot"]) for e in es)
    crafted = [e for e in es if e["recipe"]]
    custom = [e for e in es if not e["recipe"]]

    def block(e):
        rows = [f"[ ] {e['slot']:<{w}}  {e['name']}", f"    {'':<{w}}  {e['how']}"]
        if e["rune"]:
            rows.append(f"    {'':<{w}}  Rune to add: {e['rune']}")
        if e["get"]:
            rows.append(f"    {'':<{w}}  Enchant on ({e['motes']} motes, {e['gold']:,} gold):")
            rows += [f"    {'':<{w}}    - {l}" for l in e["get"]]
        elif e["recipe"] and not e["essences"]:
            rows.append(f"    {'':<{w}}  Nothing to enchant: the recipe has it all.")
        if e["essences"]:
            rows.append(f"    {'':<{w}}  Essences (no motes):")
            rows += [f"    {'':<{w}}    - {k.title()}: {v}" for k, v in e["essences"].items()]
            rows += [f"    {'':<{w}}  ! {x}" for x in e["essence_warn"]]
        if e["over"]:
            rows.append(f"    {'':<{w}}  ! {-e['free']} motes over this item's cap: needs a rune, a higher tier or level.")
        return rows + [""]

    if crafted:
        out += ["CRAFTED FROM RECIPES", "--------------------"]
        for e in crafted:
            out += block(e)
    if custom:
        out += ["MADE FROM A PLAIN BASE ITEM", "---------------------------"]
        for e in custom:
            out += block(e)
    skills = {}
    for e in crafted:
        r = e["recipe"]
        skills[r["craft"]] = max(skills.get(r["craft"], 0), r.get("lv") or 0)
    gold = sum(e["gold"] for e in es)
    motes = sum(e["motes"] for e in es)
    out += ["TOTALS", "------"]
    if skills:
        out.append("Crafting: " + ", ".join(f"{k} (highest recipe level {v})" if v else k
                                            for k, v in sorted(skills.items())))
    out.append(f"Enchanting: {motes} motes, {gold:,} gold")
    if any(e["over"] for e in es):
        out.append("! Some items are over their mote cap (marked above).")
    out += ["", "Gold is the Dweomercraft mote price from the wiki; materials and base items aren't included. "
                "The PGCC is the final word."]
    return "\n".join(out)
