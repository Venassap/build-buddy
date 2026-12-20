"""Dweomercraft ("enchanting") for Build Buddy: the crafter's tier, an item's mote cap and what it already uses, the
aspects that can be added and their gold. Rules in data/wiki/dweomercraft.json (wiki Dweomercraft page) plus what the
user's screenshots showed (2026-11-21): built-in properties use up the level + tier part of the cap, a rune's motes
are free on top of it."""
import json
import os
import re

import gear as G
import rules as R
from assembly import without

_D = None


def data():
    global _D
    if _D is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "wiki", "dweomercraft.json"),
                  encoding="utf-8") as f:
            _D = json.load(f)
    return _D


PRIMARY = ("Cleric", "Druid", "Elementalist", "Favored Soul", "Hemomancer", "Shaman", "Sorcerer", "Warlock", "Wizard")
HYBRID = ("Bard", "Dirgesinger", "Harbinger", "Paladin", "Ranger", "Spellsword")
ADDED = ("Pale Master", "Harper Scout", "Harper Paragon", "Harper Priest", "Harper Mage", "Master Harper",
         "Zhentarim Operative", "Zhentarim Enforcer", "Zhentarim Naug-adar", "Zhentarim Fear Speaker")


def tier_cap(level):
    """The highest Dweomercraft tier at this character level (2 from 12, 3 from 21)."""
    return 1 + (level >= 12) + (level >= 21)


def rune_level(rune_tier, natural=False):
    """The character level a crafted rune needs to wear the item (16 / 21 / 26), or 0: a natural rune adds none."""
    return data()["mote_cap"]["rune"][str(rune_tier)]["ilr"] if rune_tier and not natural else 0


def tier(nums):
    """(tier 0-3, "magic" / "mundane" / "", [(why, tiers)]): magic and mundane don't stack; the best counts, capped by
    level (tier 2 from 12, tier 3 from 21)."""
    c, f = nums.classes, nums.feats
    prim = sum(c.get(k, 0) for k in PRIMARY)
    hyb = sum(c.get(k, 0) for k in HYBRID)
    extra = sum(c.get(k, 0) for k in ADDED)
    if extra:                       # Pale Master, Harper and Zhentarim levels go to the majority kind
        if prim >= hyb:
            prim += extra
        else:
            hyb += extra
    magic = []
    if prim >= 12:
        magic.append((f"primary caster levels {prim}", (prim >= 12) + (prim >= 24)))
    if hyb >= 21:
        magic.append((f"hybrid caster levels {hyb}", (hyb >= 21) + (hyb >= 28)))
    craft = [(x, 1) for x in ("Scribe Scroll", "Brew Potion", "Craft Wand", "Skill Focus (Craft Mastery)",
                              "Epic Skill Focus (Craft Mastery)") if x in f]
    if "Improved Dweomercrafting" in f:
        craft.append(("Improved Dweomercrafting", 2))
    magic += [(x, v) for x, v in craft]
    if "Forge" in (getattr(nums.p.b, "domains", None) or []) and c.get("Cleric"):
        magic.append(("Forge domain", 1))
    ranks = nums.hard_ranks("Craft Mastery")
    mundane = ([(f"Craft Mastery {ranks} hard ranks", ranks // 10)] if ranks >= 10 else []) + \
        [(x, v) for x, v in craft if x in ("Skill Focus (Craft Mastery)", "Epic Skill Focus (Craft Mastery)",
                                           "Improved Dweomercrafting")]
    cap = tier_cap(nums.level)
    m, u = min(cap, sum(v for _, v in magic)), min(cap, sum(v for _, v in mundane))
    if not m and not u:
        return 0, "", []
    return (m, "magic", magic) if m >= u else (u, "mundane", mundane)


# what the rune items are called in game (user, 2026-12-15): Lesser / Greater / Masterwork for tiers 1 / 2 / 3, and
# Woven (Tailoring), Forged (Smithing), Etched (Carpentry), Blade (melee weapons) or Bejeweled (jewellery)
RUNE_GRADES = {1: "Lesser", 2: "Greater", 3: "Masterwork"}
RUNE_KINDS = ("Woven", "Forged", "Etched", "Blade", "Bejeweled")


def rune_kind(slot, base=None):
    """The kind of rune item for this slot, when it's clear: Bejeweled for rings and amulets, Blade for a melee
    weapon. None otherwise (it goes by what the item is made of)."""
    if slot in ("Ring 1", "Ring 2", "Amulet"):
        return "Bejeweled"
    w = G.weapons().get(base) if slot in ("Main hand", "Off hand") and base else None
    if w and not ({"Missile", "Thrown"} & set(w["groups"])):
        return "Blade"
    return None


_TYPE_CRAFT = {}
CRAFT_RUNES = {"Tailoring": "Woven", "Smithing": "Forged", "Carpentry": "Etched", "Art Crafting": "Bejeweled"}


def item_rune_kind(slot, base=None, name=""):
    """The kind of rune an item takes, from what it's made with: its own recipe, else the craft most items of its type
    use (RUNE_KINDS: the user, 2026-12-15; leather armour takes a Woven one, 2026-12-20). None when it isn't clear."""
    import shopping as SH
    rec = SH.recipe(name)
    if not _TYPE_CRAFT:
        count = {}
        for r in SH._RECIPES.values():
            if r and r.get("type"):
                per = count.setdefault(r["type"].lower(), {})
                per[r.get("craft")] = per.get(r.get("craft"), 0) + 1
        _TYPE_CRAFT.update({k: max(v, key=v.get) for k, v in count.items()} or {"": None})
    craft = (rec or {}).get("craft")
    if craft == "Tailoring":
        return "Woven"                    # a whip too: the wiki's Variable Whip takes a Masterwork Woven rune
    if rune_kind(slot, base):
        return rune_kind(slot, base)
    if not craft:
        low = (name or "").lower()
        if slot == "Armour":
            craft = ("Smithing" if int(base) >= 4 else "Tailoring") if str(base or "").isdigit() else None
        elif slot == "Gloves":
            craft = "Smithing" if "bracer" in low else "Tailoring"
        elif slot in ("Cloak", "Belt", "Boots"):
            craft = "Tailoring"
        elif base in G.SHIELDS:
            craft = "Smithing"
        else:
            craft = _TYPE_CRAFT.get(str(base or "").lower())
    return CRAFT_RUNES.get(craft)


def runes_added(gear):
    """{"Greater Woven Rune": how many} the player put on their gear. Runes an item is made with don't count."""
    out = {}
    for slot in G.SLOTS:
        saved = (gear or {}).get(slot) or {}
        item = G.Item(slot, saved.get("text") or "", saved.get("name") or "", saved.get("base"))
        tiers = [int(m.group(1)) for m in (re.match(r"Tier (\d).*crafted", r, re.I) for r in item.runes) if m]
        if tiers:
            kind = item_rune_kind(slot, item.base, item.name)
            name = " ".join(x for x in (RUNE_GRADES.get(max(tiers), ""), kind, "Rune") if x)
            out[name] = out.get(name, 0) + 1
    return out


def rune_item(tier_n, slot=None, base=None, name=""):
    """ "Greater Bejeweled Rune", or every kind when it isn't clear which the item takes."""
    kind = item_rune_kind(slot, base, name) if slot else None
    kinds = kind or "Woven, Forged, Etched, Blade or Bejeweled"
    return f"{RUNE_GRADES.get(tier_n, '')} {kinds} Rune".strip()


def rune(item):
    """(tier, natural) or (0, False). A crafted rune is written "Tier N Rune (crafted, Script)"."""
    best = (0, False)
    for r in item.runes:
        m = re.match(r"Tier (\d)", r)
        if m:
            best = max(best, (int(m.group(1)), "crafted" not in r.lower()))
    # a naturally runic item's description: "inscribed with potent Thorass runes that glow with magic power" (user's
    # Headband of Protection, 2026-11-28: Tier 3, its 8 motes) - glow 3 / flicker 2 / inscribed 1
    m = re.search(r"inscribed with .*?runes(?: that (glow|flicker))?", item.text, re.I)
    if m and not best[0]:
        best = ({"glow": 3, "flicker": 2}.get((m.group(1) or "").lower(), 1), True)
    return best


def script(item):
    """The script of the item's rune ("Fiendish"), or "" if it doesn't say."""
    m = re.search(r"inscribed with (?:\w+ )?([\w']+) runes", item.text, re.I)
    names = {k.lower(): k for k, v in data()["runic_scripts"].items() if isinstance(v, list)}
    if m and m.group(1).lower() in names:
        return names[m.group(1).lower()]
    for r in item.runes:
        m = re.search(r"([\w']+)\)$", r)
        if m and m.group(1).lower() in names:
            return names[m.group(1).lower()]
    return ""


def reads(script_name, feats=(), known=()):
    """Can this crafter use a rune in this script? Thorass: anyone. Others: know one of its languages, or have Improved
    Dweomercrafting (wiki). Avernus' Rebuttal (Fiendish) gives a Paladin without Infernal none of its motes (user)."""
    return script_name in ("", "Thorass") or "Improved Dweomercrafting" in feats or script_name in known


def _avg(dice):
    """The average, rounded down as in the basin (1d4 2, 1d8 4: user, 2026-11-29)."""
    m = re.match(r"(\d+)d(\d+)", dice or "")
    if m:
        return int(m.group(1)) * (int(m.group(2)) + 1) // 2
    m = re.match(r"(\d+)", dice or "")
    return int(m.group(1)) if m else 0


PHYSICAL = ("Bludgeoning", "Piercing", "Slashing", "Physical")
SLOT_MOTES = {"1": 1, "2": 2, "3": 3, "4": 6, "5": 8, "6": 10, "7": 14, "8": 16, "9": 18}


def item_motes(item, weapon=None):
    """(motes, [(what, motes)]) the properties the item came with use (wiki "Mote cost" tables; unlisted ones are
    free). What you imbued: added_motes."""
    parts = []
    add = parts.append
    for a, v in item.abilities.items():
        if v > 0:
            add((f"{a} +{v}", 8 * v))
    for t, v in item.ac:
        add((f"AC +{v} {t}", 6 * v))
    for against, t, v in item.ac_vs:
        add((f"AC +{v} vs {against}", 3 * v))
    if item.enhancement:
        # the basin (user, 2026-11-29): +1 = 10, +4 = 22 (not the wiki's 6 per +1): the same as that much attack bonus
        # (2 x 4 + 2) and damage (2 x 4 + 4) together
        add((f"Enhancement +{item.enhancement}", 4 * item.enhancement + 6))
    if item.attack:
        # the basin: +1 = 4, +2 = 6 (not the wiki's 4 per +1)
        add((f"Attack bonus +{item.attack}", 2 * item.attack + 2))
    for x in item.vs:       # the basin: 1 vs Chaotic = 2, 1d4 vs Good = 4; attack / enhancement vs: the wiki's 2 / 4 per +1
        m = re.match(r"(Attack|Enhancement) \+(\d+) vs ", x)
        n = re.match(r"(\d+(?:d\d+)?) \w.* vs ", x)
        if m:
            add((x, (2 if m.group(1) == "Attack" else 4) * int(m.group(2))))
        elif n:
            add((f"Damage {x}", 2 * _avg(n.group(1))))
    for k, v in item.skills.items():
        if v > 0:
            add((f"{k} +{v}", v))
    sv = item.saves
    if sv["Fort"] and sv["Fort"] == sv["Ref"] == sv["Will"]:
        add((f"Universal saves +{sv['Fort']}", 6 * sv["Fort"]))
    else:
        for k in ("Fort", "Ref", "Will"):
            if sv[k] > 0:
                add((f"{k} +{sv[k]}", 2 * sv[k]))
    for x in item.saves_vs:
        m = re.match(r"\+(\d+) vs (.+)", x)
        if m:
            n, what = int(m.group(1)), m.group(2)
            # the basin (user, 2026-11-29): Death +2 and Mind +2 are 2 motes each (the wiki: 2 per +1, so 4); adding
            # +1 costs 2 (basin, same day). At least 2 fits both; +3 and up isn't tested
            add((x, max(2, n) if re.match(r"(death|mind)", what, re.I) else n))
    # the basin: SR 16 = 6 motes, SR 10 = 2 (user, 2026-11-29), not the wiki's SR - 8
    if item.sr:
        add((f"Spell resistance {item.sr}", max(2, item.sr - 10)))
    for x in item.immunities:
        m = re.match(r"(.+?) (\d+)%", x)
        if m:
            add((f"Immunity {x}", (2 if m.group(1) in PHYSICAL else 5) * (int(m.group(2)) // 5)))
    for x in item.resist:
        m = re.match(r".+? (\d+)/-", x)
        if m:
            add((f"Resistance {x}", 2 * (int(m.group(1)) // 5)))
    for x in item.dr:
        m = re.match(r"(\d+)/\+(\d+)", x)
        if m:
            add((f"Damage reduction {x}", int(m.group(1)) // 5 * int(m.group(2))))
    if item.regen:
        add((f"Regeneration +{item.regen}", 4 * item.regen))
    if item.vampiric:
        add((f"Vampiric regeneration +{item.vampiric}", 4 * item.vampiric))
    if item.mighty:
        add((f"Mighty +{item.mighty}", 2 * item.mighty))
    if item.keen:
        add(("Keen", keen_motes(weapon)))
    if item.massive:
        add((f"Massive criticals {item.massive}", 2 * _avg(item.massive)))
    for x in item.damage:
        dice = x.split(" ")[0]
        add((f"Damage {x}", 2 * _avg(dice) + 4))
    for x in item.spell_slots:
        m = re.search(r"(\d)\)?\s*$", x)
        if m:
            add((f"Spell slot {x}", SLOT_MOTES.get(m.group(1), 0)))
    costs = data()["feat_costs"]
    for f in item.feats:
        if f == "Darkvision":
            add(("Darkvision", 2))
            continue
        base = re.sub(r"\s*\(.*\)$", "", f)
        v = costs.get(f, costs.get(base))
        m = re.search(r"\+(\d+)d6", f)
        if isinstance(v, str) and m:
            v = 2 * int(m.group(1))
        if isinstance(v, int) and v:
            add((f"Bonus feat {f}", v))
    for line in item.text.splitlines():
        m = re.match(r"\s*weight reduction\s*:?\s*(\d+)%", line, re.I)
        if m:
            add((f"Weight reduction {m.group(1)}%", {"20": 1, "10": 2}.get(m.group(1), 0)))
    return sum(v for _, v in parts), [p for p in parts if p[1]]


def moteful(item):
    """Extra cap from Moteful (+) / Moteless (-) lines."""
    n = 0
    for line in item.text.splitlines():
        m = re.match(r"\s*mote(ful|less)\s*:?\s*([+-]?\d+)", line, re.I)
        if m:
            n += abs(int(m.group(2))) * (1 if m.group(1).lower() == "ful" else -1)
    return n


def keen_motes(weapon):
    """4 / 6 / 8 by the weapon's critical (20 x2 / 19-20 x2 / 18-20 x2 or 20 x3)."""
    if not weapon:
        return 4
    width, mult = 21 - weapon.get("threat", 20), weapon.get("mult", 2)
    return 8 if width >= 3 or mult >= 3 else 6 if width == 2 else 4


def added_motes(lines, item, weapon=None):
    """(motes, [(what, motes)]) of the lines you imbued: always what they cost to add, also after taking the item out
    and putting it back (user, 2026-11-29: enhancement +1 on gauntlets stays 10, cap 26 -> 16)."""
    costs = {aspect_line(a, ch, item.slot): aspect_motes(a, weapon)
             for _, a in aspects(item.slot, weapon) for ch in choices(a) or [""]}
    parts = []
    for line in lines:
        n, native = item_motes(G.Item(item.slot, line, item.name, item.base), weapon)
        parts.append((native[0][0] if len(native) == 1 else line, costs.get(line, n)))
    return sum(v for _, v in parts), [p for p in parts if p[1]]


def capacity(level, tier_n, item, weapon=None, added=(), can_read=True):
    """{free, used, ...}: free = level part + tier part + moteful - the motes the item came with + rune motes - the
    motes you added. On a naturally runic item the part before the rune can't go below 0, so its rune's motes are
    always there (none if you can't read its script). The basin: Headband of Protection (naturally runic T3, user 2026-11-28) 33 built in -> 8 free; its
    AC +2 swapped for an added AC +1 -> 21 built in, 6 added -> 5 + 8 - 6 = 7. Warded Leather Suit (no rune, user
    2026-11-29) 30 built in -> "Motes Cap: -4", and 2 with a crafted T3 rune. Avernus' Rebuttal (naturally runic,
    in a script the crafter can't read) 50 built in -> 0. `added`: the lines you imbued (build.gear[slot]["added"])."""
    lv_part = min(20, level) // 2 * 2
    t_part = 2 * tier_n
    added = [a.strip() for a in added if a.strip()]
    native = G.Item(item.slot, without(item.text, added), item.name, item.base)
    used, parts = item_motes(native, weapon)
    add_used, add_parts = added_motes(added, item, weapon)
    rt, nat = rune(item)
    rm = data()["mote_cap"]["rune"][str(rt)]["natural" if nat else "crafted"] if rt and can_read else 0
    mf = moteful(item)
    left = lv_part + t_part + mf - used
    floored = nat and left < 0
    if floored:
        left = 0
    return {"level": lv_part, "tier": t_part, "rune": rm, "moteful": mf, "used": used + add_used, "native": used,
            "added": add_used, "parts": parts + [(f"{w} (added)", v) for w, v in add_parts],
            "free": left + rm - add_used, "rune_tier": rt, "natural": nat,
            "floored": floored}


def gold(used_before, motes, stack=1):
    """Gold for `motes` more motes on an item already using `used_before` (per-mote price by the running total), for
    every item in the stack (the basin, user 2026-11-29: 50 throwing axes, 8 motes = 120,000; one axe 2,400)."""
    table = data()["gold_per_mote"]["per_mote"]
    price = {int(k): v for k, v in table.items() if k.isdigit()}
    total = 0
    for n in range(used_before + 1, used_before + motes + 1):
        total += 300 if n <= 13 else price.get(n, 2500)
    return total * max(1, stack)


def is_plain_ac(line, slot):
    """Is this item line a plain (not "vs") AC property? Adding the Armor aspect replaces those (the basin, user
    2026-11-28: a Headband of Protection's +2 deflection became +1)."""
    it = G.Item(slot, line, "x")
    return bool(it.ac) and not it.ac_vs


def without_ac(text, slot):
    return "\n".join(l for l in text.splitlines() if not is_plain_ac(l, slot))


# only one of these on an item (per save, damage type or class): a new one replaces what's there, even a better one. In
# game: AC (+2 -> +1), attack bonus (+2 -> +1) and Will (+3 -> +1), user, 2026-11-28 / 29; spell slots: wiki; the rest
# are taken to work the same
REPLACES = ("Armor", "Attack Bonus", "Enhancement", "General Saving Throws", "Specific Saving Throws", "Spell Resistance",
            "Damage Immunity", "Vampiric Regeneration", "Massive Critical", "Bonus spell slots")
REPLACE_TESTED = ("Armor", "Attack Bonus", "General Saving Throws")


def replace_key(a, choice):
    """What an aspect replaces ("Attack Bonus", ""), or None if it doesn't replace anything."""
    if a["group"] not in REPLACES or a["name"].startswith("Universal"):
        return None
    return a["group"], choice


def _is_replaced(line, a, choice, slot):
    if a["group"] == "Armor":
        return is_plain_ac(line, slot)
    it, g = G.Item(slot, line, "x"), a["group"]
    plain = re.sub(r"[^a-z]", "", choice.lower())
    hit = {"Attack Bonus": it.attack, "Enhancement": it.enhancement, "Spell Resistance": it.sr,
           "Vampiric Regeneration": it.vampiric, "Massive Critical": it.massive}.get(g)
    if g == "General Saving Throws":
        key = {"Fortitude": "Fort", "Reflex": "Ref", "Will": "Will"}.get(choice)
        hit = [k for k, v in it.saves.items() if v > 0] == [key]
    elif g == "Specific Saving Throws":
        hit = any(re.sub(r"[^a-z]", "", x.split(" vs ")[-1].lower()) == plain for x in it.saves_vs)
    elif g == "Damage Immunity":
        hit = any(x.startswith(choice + " ") for x in it.immunities)
    elif g == "Bonus spell slots":
        hit = any(x.lower().startswith(choice.lower()) for x in it.spell_slots)
    return bool(hit) and len(item_motes(it)[1]) <= 1        # a line that says several things stays


def replaced(text, a, choice, slot):
    """The item's lines this aspect replaces."""
    return [l for l in text.splitlines() if replace_key(a, choice) and _is_replaced(l, a, choice, slot)]


def aspects(slot, weapon=None):
    """The aspects this slot can take: [(label, aspect dict)]. Gloves take every weapon aspect (the basin, user
    2026-11-29, a blank gauntlet: enhancement 10, AB 4, damage 2 / 1d4 8, keen 4, massive criticals 4 / 1d8 8, vampiric
    4); bracers work the same. Thrown weapons don't take damage, but arrows do."""
    out = []
    gloves = slot == "Gloves"
    melee = gloves or weapon is not None and not set(weapon.get("groups", [])) <= {"Missile", "Thrown"}
    is_weapon = gloves or weapon is not None
    for a in data()["aspects"]:
        on = "any" if slot == "Ammo" and a["group"] == "Damage" else a["on"]
        if on == "weapon" and not is_weapon or on == "melee" and not melee:
            continue
        if on == "not containers" and slot == "Ammo":
            continue
        out.append((f"{a['group']}: {a['name']}", a))
    return out


def aspect_motes(a, weapon=None):
    return keen_motes(weapon) if a["group"] == "Keen" else int(a["motes"])


SAVE_NAMES = {"Fortitude": "Fortitude", "Reflex": "Reflex", "Will": "Will"}


def aspect_line(a, choice, slot):
    """The property line the aspect adds, in the wording Build Buddy reads."""
    g, n = a["group"], a["name"]
    if g == "Ability":
        return G.property_line("Ability", dict(zip(("Str", "Dex", "Con", "Int", "Wis", "Cha"), G.ABILITY_NAMES)).get(choice, choice), "1")
    if g == "Armor":
        return f"+1 AC"
    if g == "Enhancement":
        return "Enhancement Bonus: +1"
    if g == "Weight Reduction":
        return f"Weight Reduction: {n}"
    if g == "Bonus spell slots":
        return f"Bonus Spell Slot: {choice} {n}"
    if g == "Damage":
        return G.property_line("Damage", choice, "1d4" if n == "1d4" else "2")
    if g == "Damage Immunity":
        return G.property_line("Damage immunity", choice, "5")
    if g == "Darkvision":
        return "Darkvision"
    if g == "Spell Resistance":
        return "Spell Resistance: 10"
    if g == "Specific Saving Throws":
        if n.startswith("Universal"):
            return "Saving Throw Bonus: Universal +1"
        return f"Saving Throw Bonus: +1 vs {choice}"
    if g == "General Saving Throws":
        return f"Saving Throw Bonus: {choice} +1"
    if g == "Keen":
        return "Keen"
    if g == "Light":
        return f"Light: {choice}"
    if g == "Skills":
        return G.property_line("Skill", choice, n.strip("+"))
    if g == "Attack Bonus":
        return "Attack Bonus: +1"
    if g == "Vampiric Regeneration":
        return "Vampiric Regeneration: +1"
    if g == "Massive Critical":
        return f"Massive Criticals: {n}"
    return f"{g}: {n}"


def choices(a, nums=None):
    """What the aspect asks for (an ability, skill, element, class...), or []."""
    g = a["group"]
    if a.get("choices"):
        return list(a["choices"])
    if g == "Skills":
        return [s for s in sorted(G.SKILLS or []) if s not in ("Appraise", "Linguistics", "Craft Mastery")]
    if g == "Bonus spell slots":
        casters = ["Bard", "Cleric", "Druid", "Favored Soul", "Paladin", "Ranger", "Shaman", "Sorcerer", "Wizard",
                   "Warlock", "Spellsword", "Harbinger", "Elementalist", "Hemomancer"]
        if nums is not None:
            mine = [c for c in casters if c in nums.classes]
            casters = mine or casters
        if a["name"] == "Level 4":
            casters = [c for c in casters if c in ("Cleric", "Druid", "Favored Soul", "Shaman", "Sorcerer", "Wizard",
                                                   "Warlock", "Spellsword")]
        return casters
    if g == "Light":
        return [f"{b} {c}" for b in ("Dim (5m)", "Low (10m)", "Normal (15m)", "Bright (20m)")
                for c in ("Blue", "Yellow", "Purple", "Red", "Green", "Orange", "White")]
    return []


def clash(item, a, choice):
    """Why this aspect can't go on this item, or None: the same ability / skill twice doesn't stack, +2 and 1d4 of one
    damage type can't both be there, a universal save doesn't stack with other saves on the item."""
    g = a["group"]
    if g == "Ability" and item.abilities.get(choice, 0) > 0:
        return f"the item already has {choice}: the same ability twice on one item doesn't stack"
    if g == "Skills" and item.skills.get(choice, 0) > 0:
        return f"the item already has {choice}: the same skill twice doesn't stack"
    if g == "Damage" and any(x.endswith(" " + choice) for x in item.damage):
        return f"the item already has {choice} damage (not +2 and 1d4 of one type)"
    sv = item.saves
    has_saves = any(sv.values()) or item.saves_vs
    if g == "Specific Saving Throws" and a["name"].startswith("Universal") and has_saves:
        return "a universal save doesn't stack with other saves on the same item"
    if g in ("General Saving Throws", "Specific Saving Throws") and not a["name"].startswith("Universal") and \
            sv["Fort"] and sv["Fort"] == sv["Ref"] == sv["Will"]:
        return "the item has a universal save: other saves on it don't stack"
    if g == "Keen" and item.keen:
        return "already keen"
    if g == "Darkvision" and "Darkvision" in item.feats:
        return "already has darkvision"
    return None


class Workbench:
    """One item at the basin: what's prepared for it, the motes and gold, and imbuing it. The Enchanter window and the phone
    version both work through this. `who`: (level, tier) of whoever enchants; `can_read`: can they read its rune?"""

    def __init__(self, build, slot):
        d = build.gear.get(slot) or {}
        self.slot, self.text = slot, d.get("text", "")
        mine = [l.strip() for l in self.text.splitlines()]
        self.added = [a for a in d.get("added", []) if a.strip() in mine]
        self.item = G.Item(slot, self.text, d.get("name", ""), d.get("base"))
        self.weapon = G.weapons().get(self.item.base) if slot in ("Main hand", "Off hand") and self.item.base else None
        self.prepared = []                       # [(label, aspect, choice, motes, line)]
        self.rune_tier = 0                       # a crafted rune to put on
        self.stack = 1                           # ammunition and thrown weapons: the gold is for each one
        self.who, self.can_read = (30, 3), True

    def base(self):
        """The item's text as it'll be, without the lines the prepared aspects replace."""
        text = self.text
        for p in self.prepared:
            gone = replaced(text, p[1], p[2], self.slot)
            text = "\n".join(l for l in text.splitlines() if l not in gone)
        return text

    def kept(self):
        """The lines imbued earlier that stay."""
        left = [l.strip() for l in self.base().splitlines()]
        return [a for a in self.added if a.strip() in left]

    def rune_line(self):
        return f"Tier {self.rune_tier} Rune (crafted, Thorass)"

    def runed(self):
        """The item as it'll be before the prepared aspects, with the rune put on it."""
        return G.Item(self.slot, self.base() + ("\n" + self.rune_line() if self.rune_tier else ""), self.item.name, self.item.base)

    def cap(self):
        return capacity(*self.who, self.runed(), self.weapon, self.kept(), self.can_read)

    def refuse(self, a, choice):
        """(why this can't be added or None, the item's lines it replaces)."""
        text = self.base() + "".join("\n" + p[4] for p in self.prepared)
        why = clash(G.Item(self.slot, text, self.item.name, self.item.base), a, choice)
        if why:
            return why, []
        key = replace_key(a, choice)
        if key and any(replace_key(p[1], p[2]) == key for p in self.prepared):
            return "only one of these fits on an item, and it's already on the list", []
        gone = replaced(self.text, a, choice, self.slot)
        if aspect_line(a, choice, self.slot) in [l.strip() for l in gone]:
            return "the item already has exactly this", []
        return None, gone

    def put(self, label, a, choice):
        self.prepared.append((label + (f" - {choice}" if choice else ""), a, choice, aspect_motes(a, self.weapon),
                              aspect_line(a, choice, self.slot)))

    def costs(self):
        """(motes, gold, [gold of each prepared aspect], too many motes?)."""
        # the gold goes by the motes before anything is replaced (the basin, user 2026-11-29: a dagger with 18 motes,
        # AB +2 -> +1: 8,278 for motes 19-22)
        run = capacity(*self.who, self.item, self.weapon, self.added)["used"]
        each, motes = [], 0
        for _, a, _, m, _ in self.prepared:
            each.append(gold(run, m, self.stack) if m else
                        300 * self.stack if len(self.prepared) == 1 and a["group"] == "Light" else 0)
            run += m
            motes += m
        # the cap can be below 0 (the basin shows it too): a rune can still go on
        return motes, sum(each), each, motes > max(0, self.cap()["free"])

    def imbue(self, build):
        """Add the lines to the item's text. False when there's nothing to add, or too many motes."""
        if self.costs()[3] or not self.prepared and not self.rune_tier:
            return False
        lines = [p[4] for p in self.prepared]
        d = build.gear.setdefault(self.slot, {})
        d["text"] = (self.base().rstrip() + "\n" + "\n".join([self.rune_line()] * bool(self.rune_tier) + lines)).strip()
        d["added"] = self.kept() + lines                                # what you imbued (the cap)
        return True
