"""Arelith's spells: which of the build's classes cast a spell, and where each buff on the Buffs tab can come from.

data/spells.json is made from the game's own tables by tools/spell_data.py. Nothing here forbids a buff: many custom
items in Arelith cast spells for anyone with enough Use Magic Device (the user, 2026-12-19: a book with Haste, Mass
Haste, Prayer and Bless at UMD 35+), so a spell the build can't cast is labelled, never locked.
"""
import re

import buffs as BF
import casting as CA

# buffs on the Buffs tab whose spell has another name
SPELL_OF = {"Barkskin (spell)": "Barkskin", "Magic Vestment (armour)": "Magic Vestment",
            "Magic Vestment (shield)": "Magic Vestment", "Bless Weapon (Paladin)": "Bless Weapon",
            "Endurance": "Bear's Endurance"}
# the same spell, made different by a Cleric domain
DOMAIN_BUFFS = {"Bless Weapon (Sun domain)": ("Bless Weapon", "Sun"),
                "Bless Weapon (Moon domain)": ("Bless Weapon", "Moon")}
ITEM_BUFFS = ("Barkskin (wand, +4)", "Barkskin (potion, +3)", "Bless Weapon (scroll, +3)")
FRIEND_BUFFS = {"Heroic Shield (you're a Knight 10's Ward)": "from a Knight friend",
                **{n: f"from a friend who's {'an' if who[0] == 'E' else 'a'} {who}" for n, (_, who, _) in BF.FRIEND.items()}}


def highest(data, cls, classes, score):
    """The highest spell level a class casts (-1: none), by the game's slot table and the casting ability: 10 + the
    spell level to cast it, and where the table says 0 slots, a bonus slot (ability modifier of the spell level)."""
    table = data.spells.get("slots", {}).get(cls)
    if not table or not classes.get(cls):
        return -1
    row = table[min(len(table), classes[cls] + CA.slot_bonus(cls, classes)) - 1]
    best = -1
    for lv, n in enumerate(row):
        if score >= 10 + lv and (n or (score - 10) // 2 >= lv):
            best = lv
    return best


def casters(data, nums, spell, domain=None):
    """[(class, spell level, why not)] for the build's classes with this spell; why not is "" when they cast it.
    `domain`: only as that Cleric domain's spell."""
    s = data.spell_by_name.get(spell)
    out = []
    b = nums.p.b
    for cls in nums.classes:
        lv = None if domain or not s else s["levels"].get(cls)
        if cls == "Cleric":                                 # a domain adds its spells to the Cleric's
            for dom in b.domains:
                if domain and dom != domain:
                    continue
                for k, name in data.spells.get("domains", {}).get(dom, {}).items():
                    if name == spell and (lv is None or int(k) < lv):
                        lv = int(k)
        if lv is None:
            continue
        a = CA.CASTERS[cls]
        why = ""
        opposed = nums.WIZ_SCHOOLS.get(b.school or "", ("",))[0]
        if cls == "Wizard" and s and opposed and s["school"] == opposed:
            why = f"{opposed} is barred"                    # wiki Wizard page: not even from scrolls or wands
        elif highest(data, cls, nums.classes, nums.ab[a]) < lv:
            if highest(data, cls, nums.classes, 40) < lv:
                why = "more levels"
            else:
                need = next(x for x in range(10, 41) if highest(data, cls, nums.classes, x) >= lv)
                why = f"{a} {need}"
        out.append((cls, lv, why))
    return sorted(out, key=lambda x: (bool(x[2]), x[1]))


def source(data, nums, buff, needs=None):
    """Where a buff comes from: (kind, short label, sentence). Kinds: "own" the build casts it, "outside" an item or a
    friend, "" for feats, class abilities and modes (they say what they need already)."""
    if buff in FRIEND_BUFFS:
        return "outside", "friend", FRIEND_BUFFS[buff]
    if buff in ITEM_BUFFS or buff.startswith("Ioun stone"):
        return "outside", "item", "from an item"
    spell, domain = DOMAIN_BUFFS.get(buff, (SPELL_OF.get(buff, buff), None))
    s = data.spell_by_name.get(spell)
    if needs or not s:
        return "", "", ""
    who = casters(data, nums, spell, domain)
    if who and not who[0][2]:
        cls, lv, _ = who[0]
        return "own", f"{cls} {lv}", f"your {cls} {verb(data, nums.p.b, cls, spell)} (spell level {lv})"
    if s["self_only"]:
        short, text = "item", "only from an item that casts it on you"
    else:
        short, text = "item / friend", "from an item or a friend"
    if who:
        cls, lv, why = who[0]
        text += f" ({cls}: {why})" if "barred" in why else f" (your {cls} needs {why} to cast it)"
    return "outside", short, text


def verb(data, build, cls, spell):
    """"casts it", or for a class that learns a set number of spells: "knows it" when it's picked."""
    if cls not in data.spells.get("learns", []):
        return "casts it"
    return "knows it" if any(spell in x for x in (build.spells_known.get(cls) or {}).values()) else "can learn it"


def umd(nums):
    return nums.skill("Use Magic Device")[0] if "Use Magic Device" in nums.d.skill_by_name else 0


# ------------------------------------------------------------------ the Spells tab
def item_slots(items, cls):
    """{spell level: extra slots} for a class from worn items: "Paladin Level 1", "Cleric 5, Druid 7",
    "Cleric Spell Slot: 3 x2, 4"."""
    out = {}
    names = "|".join(sorted(CA.CASTERS, key=len, reverse=True))
    for it in items:
        for line in it.spell_slots:
            now = None
            for m in re.finditer(rf"({names})|(?<![\dx])(\d)(?!\d)(?:\s*x\s*(\d))?", line, re.I):
                if m.group(1):
                    now = m.group(1).lower()
                elif now == cls.lower():
                    out[int(m.group(2))] = out.get(int(m.group(2)), 0) + int(m.group(3) or 1)
    return out


def slots(data, nums, cls):
    """{spell level: (slots a day, [(why, n)])}. `nums`: the Geared numbers. Item Charisma and the like give bonus
    slots; spells and potions aren't counted (the NWN rule; not checked in the PGCC)."""
    table = data.spells.get("slots", {}).get(cls)
    if not table:
        return {}
    n = nums.classes[cls]
    extra = CA.slot_bonus(cls, nums.classes)
    row = table[min(len(table), n + extra) - 1]
    a = CA.CASTERS[cls]
    m = (nums.ab[a] - 10) // 2
    worn = item_slots(nums.gear.all_items(), cls)
    school = nums.p.b.school
    out = {}
    for lv, base in enumerate(row):
        if nums.ab[a] < 10 + lv:
            out[lv] = (0, [(f"needs {a} {10 + lv}", 0)])
            continue
        parts = [(f"{cls} {n}" + (f" + {extra} from Arcane Archer" if extra else ""), base)]
        if lv and m >= lv:
            parts.append((f"{a} {nums.ab[a]}", (m - lv) // 4 + 1))     # NWN's bonus spells table
        if cls == "Wizard" and school and school != "General":
            parts.append((f"{school} specialist", 1))                  # wiki Wizard page: one more per spell level
        if worn.get(lv):
            parts.append(("items", worn[lv]))
        out[lv] = (sum(v for _, v in parts), parts)
    return out


def why_not(data, nums, cls, lv, school=""):
    """What stops the class from casting a spell of this level ("" when it can)."""
    opposed = nums.WIZ_SCHOOLS.get(nums.p.b.school or "", ("",))[0]
    if cls == "Wizard" and opposed and school == opposed:
        return f"barred: you're {'an' if nums.p.b.school[0] in 'AEI' else 'a'} {nums.p.b.school} specialist"
    a = CA.CASTERS[cls]
    if highest(data, cls, nums.classes, nums.ab[a]) >= lv:
        return ""
    bits = []
    table = data.spells["slots"][cls]
    if highest(data, cls, nums.classes, 40) < lv:
        at = next((i + 1 for i, row in enumerate(table) if len(row) > lv), None)
        bits.append(f"at {cls} {at}" if at else "never")
    if nums.ab[a] < 10 + lv:
        bits.append(f"needs {a} {10 + lv}")
    elif not bits:
        bits.append(f"needs {a} {10 + 2 * lv} for a slot")              # the table gives 0: only bonus slots
    return ", ".join(bits)


def spellbook(data, buffed, geared):
    """[{"class", "learns", "slots", "levels": {spell level: [(spell, why not, domain)]}}] for the build's casting
    classes, the one with the most levels first. Spells the class will never reach at this split are in it too."""
    out = []
    for cls, n in sorted(buffed.classes.items(), key=lambda x: -x[1]):
        if cls not in data.spells.get("slots", {}):
            continue
        levels = {}
        for s in data.spells["spells"]:
            lv = s["levels"].get(cls)
            if lv is not None:
                levels.setdefault(lv, []).append((s, why_not(data, buffed, cls, lv, s["school"]), ""))
        if cls == "Cleric":
            for dom in buffed.p.b.domains:
                for k, name in data.spells.get("domains", {}).get(dom, {}).items():
                    s, lv = data.spell_by_name.get(name), int(k)
                    if s and s["levels"].get(cls) != lv:
                        levels.setdefault(lv, []).append((s, why_not(data, buffed, cls, lv), dom))
        out.append({"class": cls, "learns": cls in data.spells.get("learns", []), "slots": slots(data, geared, cls),
                    "levels": {lv: sorted(levels[lv], key=lambda x: x[0]["name"]) for lv in sorted(levels)}})
    return out


def buffs_for(spell):
    """The buffs on the Buffs tab that are this spell."""
    return [n for n, (grp, _, needs) in BF.BUFFS.items() if not needs and grp in ("Arcane", "Divine", "Weapon", "Abilities")
            and (DOMAIN_BUFFS.get(n, (SPELL_OF.get(n, n),))[0] == spell or (n in ITEM_BUFFS and n.startswith(spell + " (")))]


def text_parts(text):
    """(what the spell does, its details: range, duration...) from the game's text, which has the details first. Empty
    details are left out."""
    head, _, body = text.partition("\n\n")
    if not body or ":" not in head.split("\n")[0]:
        return text, ""
    return body.strip(), "\n".join(x for x in head.split("\n") if not x.rstrip().endswith(":"))
