"""Arelith's spells: which of the build's classes cast a spell, and where each buff on the Buffs tab can come from.

data/spells.json is made from the game's own tables by tools/spell_data.py. Nothing here forbids a buff: many custom
items in Arelith cast spells for anyone with enough Use Magic Device (the user, 2026-12-19: a book with Haste, Mass
Haste, Prayer and Bless at UMD 35+), so a spell the build can't cast is labelled, never locked.
"""
import casting as CA

# buffs on the Buffs tab whose spell has another name
SPELL_OF = {"Barkskin (spell)": "Barkskin", "Magic Vestment (armour)": "Magic Vestment",
            "Magic Vestment (shield)": "Magic Vestment", "Bless Weapon (Paladin)": "Bless Weapon",
            "Endurance": "Bear's Endurance"}
# the same spell, made different by a Cleric domain
DOMAIN_BUFFS = {"Bless Weapon (Sun domain)": ("Bless Weapon", "Sun"),
                "Bless Weapon (Moon domain)": ("Bless Weapon", "Moon")}
ITEM_BUFFS = ("Barkskin (wand, +4)", "Barkskin (potion, +3)", "Bless Weapon (scroll, +3)")
FRIEND_BUFFS = {"Heroic Shield (you're a Knight 10's Ward)": "from a Knight friend"}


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
        learns = cls in data.spells.get("learns", [])
        return "own", f"{cls} {lv}", f"your {cls} {'can learn it' if learns else 'casts it'} (spell level {lv})"
    if s["self_only"]:
        short, text = "item", "only from an item that casts it on you"
    else:
        short, text = "item / friend", "from an item or a friend"
    if who:
        cls, lv, why = who[0]
        text += f" ({cls}: {why})" if "barred" in why else f" (your {cls} needs {why} to cast it)"
    return "outside", short, text


def umd(nums):
    return nums.skill("Use Magic Device")[0] if "Use Magic Device" in nums.d.skill_by_name else 0
