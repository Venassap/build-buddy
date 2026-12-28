"""Build Buddy stage 3, part 2: gear. Each slot holds an item's properties as Arelith's item window
writes them (paste them in), or shorthand like "+1 Str, +1 AC". This file reads them and adds them up
with Arelith's stacking rules (checked against the user's PGCC test builds):

- AC by type: armour = base + the best armour enhancement; shield = shield base + enhancement, or Parry
  (hard Parry ranks / 5) when the hands allow it, whichever is higher; natural, deflection: the best
  one counts (Armor Skin's natural +2 stacks); dodge adds up, capped at +20.
- An "AC Bonus" with no type takes the slot's type: armour, shield, boots = dodge, amulet = natural,
  anything else = deflection (a weapon's AC bonus, e.g. the Arcane Focus's, is deflection).
- Ability bonuses are soft: at most +12 over the hard score (Fighter's soft +1s count too).
- Skill bonuses are soft (cap +50); save bonuses soft (cap +20).
"""
import json
import os
import re
import rules as R

SLOTS = ("Helmet", "Armour", "Cloak", "Amulet", "Ring 1", "Ring 2", "Gloves", "Belt", "Boots", "Main hand", "Off hand",
         "Ammo")
# ammunition: what fires it, and its damage type (Create Ammunition writes "Damage Bonus: Piercing 5 Damage")
AMMO_FOR = {"Arrow": ("Longbow", "Shortbow"), "Bolt": ("Light Crossbow", "Heavy Crossbow"), "Bullet": ("Sling",)}
AMMO_DAMAGE = {"Arrow": "Piercing", "Bolt": "Piercing", "Bullet": "Bludgeoning"}
# wiki Create Ammunition (missile): the tier and its damage by character level
CREATE_AMMO = ((5, "Bronze", 0), (10, "Iron", 1), (15, "Steel", 2), (20, "Masterly Steel", 3), (25, "Damask", 4),
               (30, "Masterly Damask", 5))


_DMG_TYPES = {}


def weapon_damage_type(name):
    """'Slashing', 'Piercing', 'Bludgeoning' (or 'Piercing/Slashing'...) from the base item's weapon type."""
    if not _DMG_TYPES:
        try:
            with open(os.path.join(R.DATA, "base_items.json"), encoding="utf-8") as f:
                d = json.load(f)
            items = d["items"] if isinstance(d, dict) and "items" in d else d
            names = {1: "Piercing", 2: "Bludgeoning", 3: "Slashing", 4: "Piercing/Slashing", 5: "Bludgeoning/Piercing"}
            for it in (items.values() if isinstance(items, dict) else items):
                if it.get("weapon_type") in names:
                    _DMG_TYPES[it["name"]] = names[it["weapon_type"]]
        except (OSError, ValueError, KeyError):
            _DMG_TYPES[""] = ""
    # the weapon table's names differ from the game's for a few ("*Pike", "Warmace", "Light Mace")
    alias = {"Mace (Light Mace)": "Light Mace", "War Mace": "Warmace", "Lance (Small)": "Short Lance",
             "Throwing Dagger": "Dart"}.get(name, name)
    return _DMG_TYPES.get(alias) or _DMG_TYPES.get("*" + alias) or "Physical"


_RECIPES = []


def recipes():
    """The gear recipes copied from Arelith Buddy (tools/recipe_data.py), loaded once. Each: n (name), type, slots,
    pr (properties, ";"-separated), base, lv, craft, group."""
    if not _RECIPES:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "recipes.json"),
                      encoding="utf-8") as f:
                _RECIPES.extend(json.load(f)["recipes"])
        except (OSError, ValueError):
            pass
    return _RECIPES


def recipe_item(r):
    """{"name", "text", "base"}: what a recipe puts in a gear slot."""
    d = {"name": r["n"], "text": "\n".join(x.strip() for x in (r.get("pr") or "").split(";") if x.strip())}
    if r.get("base") is not None:
        d["base"] = r["base"]
    return d


def ammo_for(weapon_name):
    return next((a for a, ws in AMMO_FOR.items() if weapon_name in ws), None)


def created_ammo(kind, level):
    """(name, text) of what Create Ammunition makes at this level: ("Arrow (Masterly Damask)",
    "Damage Bonus: Piercing 5 Damage")."""
    tier, dmg = next(((t, d) for top, t, d in CREATE_AMMO if level <= top), CREATE_AMMO[-1][1:])
    return f"{kind} ({tier})", (f"Damage Bonus: {AMMO_DAMAGE[kind]} {dmg} Damage" if dmg else "")
SHIELDS = {"Small Shield": 1, "Large Shield": 2, "Tower Shield": 3}
SPECIAL_OFFHAND = ("Swordbreaker", "Main Gauche")       # Parry still works (half) with these in the off-hand
ABILITY_CAP, SKILL_CAP, SAVE_CAP = 12, 50, 20
# dodge AC caps at 20 (PGCC, user 2026-11-26: Paladin 6 / Bard 24 with 9 dodge, AC 21; + Divine Shield 14 -> 32, not
# 35). A Druid shape's AC is outside the cap (Bear totem: 22 dodge, AC 46 on the sheet and in combat)
DODGE_CAP = 20
# NWN max Dex by armour base AC (Arelith's studded leather 3 -> 4 and padded 1 -> 8 matched the PGCC)
MAX_DEX = {0: 99, 1: 8, 2: 6, 3: 4, 4: 4, 5: 2, 6: 1, 7: 1, 8: 1}
# NWN arcane spell failure by armour base AC, and by shield (Arelith's studded leather 3 -> 20% matched)
ARMOUR_ASF = {0: 0, 1: 5, 2: 10, 3: 20, 4: 20, 5: 30, 6: 40, 7: 40, 8: 45}
SHIELD_ASF = {"Small Shield": 5, "Large Shield": 15, "Tower Shield": 50}
# NWN armour check penalty (PGCC: studded -1, large shield -2, tower shield -10)
ARMOUR_ACP = {0: 0, 1: 0, 2: 0, 3: -1, 4: -2, 5: -5, 6: -7, 7: -7, 8: -8}
SHIELD_ACP = {"Small Shield": -1, "Large Shield": -2, "Tower Shield": -10}
# Arelith (wiki Feat changes): Automatic Still Spell I -5%, II -10% of the total; not cumulative
AUTO_STILL = {"Automatic Still Spell I": 5, "Automatic Still Spell II": 10, "Automatic Still Spell III": 10}
ABIL_WORDS = {"strenght": "Str", "strength": "Str", "dexterity": "Dex", "constitution": "Con", "intelligence": "Int", "wisdom": "Wis",
              "charisma": "Cha", "str": "Str", "dex": "Dex", "con": "Con", "int": "Int", "wis": "Wis", "cha": "Cha"}
AC_TYPES = {"armor": "armour", "armour": "armour", "deflection": "deflection", "dodge": "dodge",
            "natural": "natural", "shield": "shield"}
SLOT_AC = {"Armour": "armour", "Off hand": "shield", "Boots": "dodge", "Amulet": "natural"}
# off-hand holdables (wiki Art Crafting / Carpentry / Tailoring "Holdable" sections, 2026-11-28): all count as the
# "Torch" item category for feats and Dweomercraft; enchanted AC on them is shield AC (user)
HOLDABLES = ("Torch", "Alchemical Lantern", "Angler's Lantern", "Crypt Lantern", "Forge Lantern", "Bone Fetish",
             "Copper Calling Bell", "Dark Calling Bell", "Golden Calling Bell", "Silver Calling Bell",
             "Copper Temple Bell", "Dark Temple Bell", "Golden Temple Bell", "Silver Temple Bell",
             "Copper Censer", "Dark Censer", "Golden Censer", "Iron Censer", "Silver Censer",
             "Eldritch Skullcandle", "Ruby Skullhook", "Verdant Candle",
             "Glass Goblet", "Golden Goblet", "Iron Goblet", "Silver Goblet", "Wooden Goblet",
             "Alchemy Tome", "Humanoid Sketch Tome", "Ledger Tome", "Monster Sketch Tome", "Necromancy Tome",
             "Scenic Sketch Tome", "Spell Tome", "Story Tome", "Fiddle", "Harp", "Lute",
             "Blue Poppet", "Brown Poppet", "Dark Poppet", "Rust Poppet")

SAVE_WORDS = {"fortitude": "Fort", "fort": "Fort", "reflex": "Ref", "will": "Will", "universal": "all", "all": "all"}
IGNORE = re.compile(r"^(material|quality|use:|charges|weight|gold value|mundane$|"
                    r"base item|feats required|on hit|visual effect|cast spell|light|"
                    r"special properties|properties|identified)", re.I)

_WEAPONS = None


def numbers_text(it, feats=()):
    """What an item adds to the numbers, short: "Wis +2, Spot +2, 5% Fire immunity". Spells it casts, who can use it, its
    weight and the like are left out. feats: the item's bonus feats that change a number."""
    out = [f"{a} {it.abilities[a]:+d}" for a in ("Str", "Dex", "Con", "Int", "Wis", "Cha") if it.abilities.get(a)]
    if it.slot == "Armour" and str(it.base or "").isdigit():
        out.insert(0, f"{it.base} base AC")
    out += [f"{v:+d} {t} AC" for t, v in it.ac]
    out += [f"{v:+d} {t} AC vs {who}" for who, t, v in it.ac_vs]
    out += [f"Enhancement +{it.enhancement}"] if it.enhancement else []
    out += [f"Attack +{it.attack}"] if it.attack else []
    out += list(it.damage) + list(it.vs) + (["Keen"] if it.keen else [])
    out += [f"Massive criticals {it.massive}"] if it.massive else []
    out += [f"Mighty +{it.mighty}"] if it.mighty else []
    out += [f"Sure Striking +{it.sure_strike}"] if it.sure_strike else []
    sv = it.saves
    if sv["Fort"] and len(set(sv.values())) == 1:
        out.append(f"All saves {sv['Fort']:+d}")
    else:
        out += [f"{k} {v:+d}" for k, v in sv.items() if v]
    out += [f"Saves {x}" for x in it.saves_vs]
    out += [f"{s} {v:+d}" for s, v in sorted(it.skills.items(), key=lambda x: (-x[1], x[0])) if v]
    out += [f"Spell resistance {it.sr}"] if it.sr else []
    out += [f"{x.rsplit(' ', 1)[1]} {x.rsplit(' ', 1)[0]} immunity" if x.endswith("%") else f"Immune: {x}" for x in it.immunities]
    out += [f"{x} resistance" for x in it.resist] + [f"{x} damage reduction" for x in it.dr]
    out += [f"{x} vulnerability" for x in it.vulnerable]
    out += [f"Concealment {it.concealment}%"] if it.concealment else []
    out += [f"Regeneration +{it.regen}"] if it.regen else []
    out += [f"Vampiric regeneration +{it.vampiric}"] if it.vampiric else []
    out += [f"Spell failure {it.asf:+d}%"] if it.asf else []
    slots = [re.sub(r"\s+", " ", re.sub(r"(?i)\bspell slots?\s*:?|\blevel\b", "", x)).strip() for x in it.spell_slots]
    out += ["Spell slots: " + ", ".join(slots)] if slots else []
    return ", ".join(out + list(feats))


def overview_totals(items):
    """Totals across worn items for the Gear overview: [(group, [(label, total, [(slot, value)])])]. Abilities, skills
    and saves add up (capped in Numbers: abilities +12, skills +50, saves +20); AC: the best of each type, dodge adds
    up; immunities add up; resistances and regeneration: the best counts."""
    abil, skills, saves, ac, imm, res, other = {}, {}, {}, {}, {}, {}, {}

    def add(d, k, v, slot):
        d.setdefault(k, []).append((slot, v))

    for it in items:
        s = it.name or it.slot
        for a, v in it.abilities.items():
            add(abil, a, v, s)
        for k, v in it.skills.items():
            add(skills, k, v, s)
        for k, v in it.saves.items():
            if v:
                add(saves, {"Fort": "Fortitude", "Ref": "Reflex"}.get(k, k), v, s)
        for t, v in it.ac:
            add(ac, t, v, s)
        for x in it.immunities:
            m = re.match(r"(.+?) (\d+)%", x)
            if m:
                add(imm, m.group(1), int(m.group(2)), s)
        for x in it.resist:
            m = re.match(r"(.+?) (\d+)/-", x)
            if m:
                add(res, m.group(1), int(m.group(2)), s)
        if it.regen:
            add(other, "Regeneration", it.regen, s)
        if it.sr:
            add(other, "Spell resistance", it.sr, s)
        if it.concealment:
            add(other, "Concealment %", it.concealment, s)

    def summed(d, cap=None):
        out = []
        for k in sorted(d, key=lambda k: (-sum(v for _, v in d[k]), k)):
            tot = sum(v for _, v in d[k])
            out.append((k + (f" (counts up to +{cap})" if cap and tot > cap else ""), tot, d[k]))
        return out

    def best(d, stack=()):
        out = []
        for k in sorted(d):
            vals = d[k]
            tot = sum(v for _, v in vals) if k in stack else max(v for _, v in vals)
            out.append((k + ("" if k in stack or len(vals) == 1 else " (the best counts)"), tot, vals))
        return out

    ab_order = ["Str", "Dex", "Con", "Int", "Wis", "Cha"]
    groups = [("Abilities", [(a + (f" (counts up to +{ABILITY_CAP} with other soft bonuses)" if sum(v for _, v in abil[a])
                                   > ABILITY_CAP else ""), sum(v for _, v in abil[a]), abil[a]) for a in ab_order if a in abil]),
              ("Skills", summed(skills, SKILL_CAP)), ("Saves", summed(saves, SAVE_CAP)),
              ("AC", best(ac, stack=("dodge",))), ("Damage immunity", summed(imm)),
              ("Damage resistance", best(res)), ("Other", best(other))]
    return [(g, rows) for g, rows in groups if rows]


def weapons():
    global _WEAPONS
    if _WEAPONS is None:
        try:
            with open(os.path.join(R.DATA, "wiki", "weapons.json"), encoding="utf-8") as f:
                _WEAPONS = {w["name"]: w for w in json.load(f)["weapons"]}
            # the item window (user, 2026-11-29): "Base Item: Dart", "Weapon Size: Tiny" (the wiki table says small)
            if "Throwing Dagger" in _WEAPONS:
                _WEAPONS["Throwing Dagger"]["size"] = 1
            # every throwing axe on the PGCC is 1d6 (user, 2026-11-29); the wiki and the game data say 1d8. The live
            # server isn't checked
            # PGCC (user, 2026-11-29): Weapon Focus (Concussion) and (One-Handed Edged) each work alone on a Dire Maca;
            # its window says "Edged or Two-Handed" and the game data and the wiki have Two-Handed
            if "Dire Maca" in _WEAPONS:
                _WEAPONS["Dire Maca"]["groups"] = ["Concussion", "One-Handed Edged", "Two-Handed"]
            if "Throwing Axe" in _WEAPONS:
                _WEAPONS["Throwing Axe"]["damage"] = "1d6"
            # the Ogre's Giant Armament is its own weapon type in the game data (base item 243, with its own Weapon
            # of Choice); the wiki's weapon table leaves it out. 3d6, 20 / x2, Two-Handed group, simple or primitive
            _WEAPONS.setdefault("Giant Armament", {
                "name": "Giant Armament", "finesse": [], "size": 5, "damage": "3d6", "threat": 20, "mult": 2,
                "proficiency": ["Simple", "Primitive"], "groups": ["Two-Handed"], "double": False})
        except OSError:
            _WEAPONS = {}
    return _WEAPONS


class Item:
    """One slot's item, read from its text."""

    def slot_ac(self):
        """The AC type a plain "+N AC" gives in this slot (an off-hand weapon: deflection, like the main hand)."""
        if self.slot == "Off hand" and self.base and self.base not in SHIELDS and self.base not in HOLDABLES:
            return "deflection"
        return SLOT_AC.get(self.slot, "deflection")

    def __init__(self, slot, text="", name="", base=None):
        self.slot, self.text, self.name, self.base = slot, text or "", name or "", base
        self.ac = []                 # [(type, value)]
        self.abilities, self.skills = {}, {}
        self.saves = {"Fort": 0, "Ref": 0, "Will": 0}
        self.saves_vs = []           # "+3 vs Fear"
        self.sr = 0
        self.immunities = []
        self.base_ac = None
        self.max_dex = None
        self.enhancement = 0         # weapon enhancement (AB and damage)
        self.attack = 0              # weapon attack bonus (AB only)
        self.damage = []             # extra damage lines, e.g. "1d6 Fire"
        self.keen = False
        self.massive = ""
        self.runes = []              # "Tier 3 Rune (Thorass)": room for Dweomercraft
        self.only_by = []            # "Only Usable By: Cavalier" / "Good" / "Half-Orc" (sorted out by Gear)
        self.umd = None              # UMD needed when the restrictions aren't met
        self.feats = []              # "Bonus Feat: Alertness"
        self.runic = None            # "Runic Properties -1" (Dweomercraft)
        self.needs = {}              # {"level": 21, "Str": 16}
        self.concealment = 0         # "Passive Concealment 30%"
        self.notes = []              # "Divine Shield is ineffective while wearing this armour."
        self.ac_vs = []              # [(against, type, value)]: "Armor Bonus vs.: Evil +5 (AC Armor Modifier)"
        self.spell_slots = []        # "Bonus Spell Slot: Paladin Level 1"
        self.properties = []         # one-word properties: "Darkvision", "Haste", "True Seeing"
        self.asf_base = None         # the item's own spell failure ("Arcane Spell Failure: 20%" in its header)
        self.asf = 0                 # increases / reductions ("Arcane Spell Failure: -15%", "20% reduced")
        self.acp = None              # "Armor Check Penalty: -1"
        self.vs = []                 # conditional bonuses as text: "Attack +5 vs Dwarf", "1d6 Piercing vs Aberration"
        self.regen, self.vampiric = 0, 0
        self.resist = []             # "Fire 10/-"
        self.dr = []                 # "5/+1"
        self.vulnerable = []         # "Cold 25%"
        self.mighty = 0              # ranged: Str bonus to damage allowed
        self.race_no_umd = False     # "The racial restriction cannot be bypassed with UMD"
        # buffs only (buffs.py): bonuses to every attack, damage lines, weapon enhancement, keen, fighter BAB...
        self.ab_bonus, self.dmg_bonus, self.weapon_enh, self.weapon_keen = 0, [], 0, False
        self.bab_fighter, self.str_to, self.temp_hp = False, 0, None
        self.raise_abil = None       # Divine Power: (("Str", "Dex"), "18or2") etc.
        self.shape_abil = None       # a Druid shape: {"Str": 38, ...} replaces the score
        self.shape_size = None       # ...and its size: "Large" (shapes.SIZE)
        self.own_weapon = False      # the shape fights with claws or a staff, not fists: unarmed feats don't count
        self.weapon_massive = ""     # Keen Edge's massive criticals
        self.sure_strike = 0         # "Sure Striking +4": beats DR up to +4, no AB
        self.weapon_attack = 0       # an AB put on the weapon (Keen Edge, Elemental Weapon, Darkfire): like Attack Bonus
        self.custom = False
        self.unread = []
        if self.text.strip():
            self._read_once()

    _READ = {}

    def _read_once(self):
        """Reads the text, or copies what the same text gave before: the goal searches ask for the same gear again and
        again. (The skills' names are only known once a Gear was made, so they're part of the key.)"""
        key = (self.slot, self.text, self.name, self.base, len(SKILLS))
        own = lambda d: {k: v.copy() if isinstance(v, (list, dict)) else v for k, v in d.items()}
        kept = Item._READ.get(key)                 # one look: the PC's searches run beside the window
        if kept:
            self.__dict__.update(own(kept))
            return
        self._read()
        if len(Item._READ) > 500:
            Item._READ.clear()
        Item._READ[key] = own(self.__dict__)

    @staticmethod
    def merged(items, name):
        """The gear a shape keeps, as one item (wiki Druid page: "All the items get merged onto one item", so only the
        highest of each bonus counts, and every AC bonus becomes deflection)."""
        out = Item("Merged", "", name)
        best = lambda vals: max(vals) if max(vals) > 0 else min(vals)
        for attr in ("abilities", "skills", "saves"):
            got = {}
            for it in items:
                for k, v in getattr(it, attr).items():
                    got.setdefault(k, []).append(v)
            setattr(out, attr, {k: best(v) for k, v in got.items()})
        out.saves = {k: out.saves.get(k, 0) for k in ("Fort", "Ref", "Will")}
        ac = [v for it in items for _, v in it.ac]
        out.ac = [("deflection", max(ac))] if ac else []
        out.ac_vs = [(who, "deflection", v) for it in items for who, _, v in it.ac_vs]
        for attr in ("sr", "concealment", "regen", "vampiric"):
            setattr(out, attr, max([getattr(it, attr) for it in items] + [0]))
        for attr in ("immunities", "vulnerable"):
            kept = {}
            for it in items:
                for x in getattr(it, attr):
                    m = re.match(r"(.+?) (\d+)%$", x)
                    k, v = (m.group(1), int(m.group(2))) if m else (x, 0)
                    if k not in kept or v > kept[k][0]:
                        kept[k] = (v, x)
            setattr(out, attr, [x for _, x in kept.values()])
        for attr in ("saves_vs", "resist", "dr", "feats", "properties"):
            setattr(out, attr, list(dict.fromkeys(x for it in items for x in getattr(it, attr))))
        return out

    def is_magical(self):
        """Has the item any property at all? ("Restricted" weapon enchantments need a non-magical weapon.)"""
        return bool(self.enhancement or self.attack or self.damage or self.keen or self.massive or self.ac or
                    self.abilities or self.skills or any(self.saves.values()) or self.vs or self.immunities or
                    self.feats or self.regen or self.vampiric)

    def _read(self):
        for raw in re.split(r"[\n;]+", self.text):
            for line in self._split_shorthand(raw.strip()):
                if line:
                    self._line(line)

    @staticmethod
    def _split_shorthand(line):
        """"+1 AC, Str, Con" -> ["+1 AC", "+1 Str", "+1 Con"]; ordinary lines pass through."""
        m = re.match(r"^\+(\d+)\s+(.+)$", line)
        if m and "," in m.group(2):
            return [f"+{m.group(1)} {x.strip()}" for x in m.group(2).split(",")]
        if "," in line and re.match(r"^[+-]\d", line):
            return [x.strip() for x in line.split(",")]
        return [line]

    def _line(self, line):
        line = re.sub(r"\s+:", ":", line).replace("::", ":").strip()      # "Skill Bonus : Hide +2", "Slot::"
        low = line.lower()
        if IGNORE.match(low) or LATER_IGNORE.match(low):
            return
        if self._more2(line, low) or self._more(line, low):
            return
        m = re.match(r"base armou?r class:\s*\+?(\d+)", low)     # shields show "+3" (user's screenshot)
        if m:
            self.base_ac = int(m.group(1))
            return
        m = re.match(r"maximum dexterity bonus:\s*(\d+)", low)
        if m:
            self.max_dex = int(m.group(1))
            return
        m = re.match(r"armou?r check penalty\s*:?\s*(-?\d+)", low)
        if m:
            self.acp = -abs(int(m.group(1)))
            return
        # spell failure, every wording seen: "Arcane Spell Failure 20% increased", "[-20%]", "+15%", ": -05%",
        # ": 25% increased", ": 20% reduced". With no sign or word it's the item's own (base) value.
        m = re.match(r"arcane spell failure\s*:?\s*\[?\s*([+-]?)\s*(\d+)\s*%\s*\]?\s*(increased|reduced|decreased)?", low)
        if m:
            v = int(m.group(2))
            if m.group(1) == "-" or m.group(3) in ("reduced", "decreased"):
                self.asf -= v
            elif m.group(1) == "+" or m.group(3) == "increased":
                self.asf += v
            else:
                self.asf_base = v
            return
        # conditional AC: "Armor Bonus vs.: Evil +5 (AC Armor Modifier)", "AC Bonus vs. Alignment Group: Evil +2"
        m = re.match(r"(?:armou?r bonus|ac bonus|dodge bonus|deflection bonus|natural bonus|shield bonus)\s*vs\.?\s*:?\s*"
                     r"(?:[a-z ]+group\s*:\s*)?([a-z' ,-]+?)\s*\+(\d+)"
                     r"(?:\s*\((?:ac\s*)?(\w+)\s*modifier\)?)?", low)
        if m:
            t = AC_TYPES.get((m.group(3) or "").lower()) or self.slot_ac()
            self.ac_vs.append((m.group(1).strip().title(), t, int(m.group(2))))
            return
        # AC named by its type: "Deflection Bonus +2", "Dodge Bonus: +1", "Natural Armor Bonus +3"
        m = re.match(r"(deflection|dodge|natural(?: armou?r)?|shield) bonus\s*:?\s*\+(\d+)$", low)
        if m:
            self.ac.append((AC_TYPES.get(m.group(1).split()[0], "deflection"), int(m.group(2))))
            return
        # AC: "Armor Bonus: +6 (AC Armor Modifier)", "AC Bonus +3", "+1 AC"
        m = re.match(r"(?:armou?r bonus|ac bonus)\s*:?\s*\+?(\d+)(?:\s*\((?:ac\s*)?(\w+)\s*modifier\))?", low) or \
            re.match(r"\+(\d+)\s+ac(?:\s+\((\w+)\))?$", low)
        if m:
            t = AC_TYPES.get((m.group(2) or "").lower()) or self.slot_ac()
            self.ac.append((t, int(m.group(1))))
            return
        # restrictions: "Only Usable By: Cavalier", "Only Useable By: Chaotic Neutral"
        m = re.match(r"only us(?:e)?able by\s*:\s*(.+)$", low)
        if m:     # "Blackguard OR Divine Champion OR Fighter" on one line, or one per line
            self.only_by += [x.strip() for x in re.split(r"\s+or\s+|,", line.split(":", 1)[1], flags=re.I) if x.strip()]
            return
        m = re.match(r"bonus feat\s*:\s*(.+)$", line, re.I)
        if m:
            self.feats.append(m.group(1).strip())
            return
        m = re.match(r"runic properties\s*([+-]?\d+)", low)
        if m:
            self.runic = int(m.group(1))
            return
        m = re.match(r"(?:item )?level requirement\s*[:(]?\s*(\d+)", low)
        if m:
            self.needs["level"] = int(m.group(1))
            return
        m = re.match(r"base (strength|dexterity|constitution|intelligence|wisdom|charisma)\s*(\d+)\+?\s*requirement", low)
        if m:
            self.needs[ABIL_WORDS[m.group(1)]] = int(m.group(2))
            return
        # "18+ Hard Dexterity Requirement"
        m = re.match(r"(\d+)\+?\s*(?:hard|base)\s+(strength|dexterity|constitution|intelligence|wisdom|charisma)\s+requirement", low)
        if m:
            self.needs[ABIL_WORDS[m.group(2)]] = int(m.group(1))
            return
        m = re.match(r"(?:passive )?concealment\s*:?\s*(\d+)%", low)
        if m:
            self.concealment = max(self.concealment, int(m.group(1)))
            return
        if low.startswith(("weight increase", "weight reduction")):
            return
        # "Special: Counts as Light Armor for ...", "DEV Note: ...": a rule worth keeping
        m = re.match(r"(special|dev note|note)\s*:\s*(.+)$", line, re.I)
        if m:
            self.notes.append(m.group(2).strip().rstrip("."))
            return
        # UMD to get past them: "Increased UMD Requirement (45)", "Additional Property: Use Magic Device - 55"
        m = re.search(r"umd requirement\s*:?\s*\(?\s*(\d+)|additional property\s*:\s*use magic device\s*-?\s*\+?(\d+)"
                      r"|^use magic device\s*-\s*\+?(\d+)", low)
        if m:
            self.umd = max(self.umd or 0, int(m.group(1) or m.group(2) or m.group(3)))
            return
        if re.match(r"launcher\s*:", low):                 # "Launcher: Sling" (what fires the ammo)
            return
        if low.startswith("additional property"):
            return
        # ability penalties: "Ability Score Penalty: Charisma -3", "Decreased Ability Score: Str -2"
        m = re.match(r"(?:ability score penalty|decreased ability score|ability penalty)\s*:\s*(\w+)\s*-\s*(\d+)", low)
        if m and m.group(1) in ABIL_WORDS:
            k = ABIL_WORDS[m.group(1)]
            self.abilities[k] = self.abilities.get(k, 0) - int(m.group(2))
            return
        m = re.match(r"(strength|dexterity|constitution|intelligence|wisdom|charisma|str|dex|con|int|wis|cha)\s*-\s*(\d+)$", low)
        if m:
            k = ABIL_WORDS[m.group(1)]
            self.abilities[k] = self.abilities.get(k, 0) - int(m.group(2))
            return
        # runes: "Tier 3 Rune (Thorass)"
        m = re.match(r"tier\s*(\d+)\s*rune\s*(?:\((.+)\))?", low)
        if m:
            self.runes.append(f"Tier {m.group(1)}" + (f" ({line[line.find('(') + 1:line.rfind(')')]})" if m.group(2) else ""))
            return
        # abilities: "Enhancement Bonus: Dexterity +2", "Ability Bonus: Intelligence +2", "+1 Str", "Str +1"
        m = re.match(r"(?:enhancement bonus|ability bonus)\s*:\s*(\w+)\s*\+(\d+)", low) or \
            re.match(r"\+(\d+)\s+(strength|dexterity|constitution|intelligence|wisdom|charisma|str|dex|con|int|wis|cha)$", low) or \
            re.match(r"(strength|dexterity|constitution|intelligence|wisdom|charisma|str|dex|con|int|wis|cha)\s*\+(\d+)$", low)
        if m:
            a, v = (m.group(1), m.group(2)) if not m.group(1).isdigit() else (m.group(2), m.group(1))
            if a.lower() in ABIL_WORDS:
                k = ABIL_WORDS[a.lower()]
                self.abilities[k] = self.abilities.get(k, 0) + int(v)
                return
        # weapon enhancement / attack bonus
        m = re.match(r"enhancement bonus\s*:?\s*\+(\d+)$", low)
        if m:
            self.enhancement = max(self.enhancement, int(m.group(1)))
            return
        m = re.match(r"attack bonus\s*:?\s*\+(\d+)$", low)
        if m:
            self.attack = max(self.attack, int(m.group(1)))
            return
        m = re.match(r"damage bonus\s*:?\s*(\w+)\s+(\S+)\s*damage", low)
        if m:
            self.damage.append(f"{m.group(2)} {m.group(1).title()}")
            return
        if low == "keen":
            self.keen = True
            return
        m = re.match(r"massive criticals?\s*:?\s*(\S+)", low)
        if m:
            self.massive = m.group(1)
            return
        # skills: "Skill Bonus: Discipline +3", "+3 Discipline", "Discipline +3"
        line2 = re.sub(r"^(?:bonus skill|skill bonus)\s*:\s*", "", line, flags=re.I)   # "Bonus Skill: +5 Hide"
        m = re.match(r"skill bonus\s*:\s*(.+?)\s*\+(\d+)$", line, re.I) or re.match(r"\+(\d+)\s+(.+)$", line2) or \
            re.match(r"(.+?)\s*\+(\d+)$", line2)
        if m:
            a, v = (m.group(1), m.group(2)) if not m.group(1).isdigit() else (m.group(2), m.group(1))
            sk = self._skill(a)
            if sk:
                self.skills[sk] = self.skills.get(sk, 0) + int(v)
                return
        # saves: "Improved Saving Throws: Fear +3", "Saving Throw Bonus: Will +2", "Reduced Saving Throws: Reflex -1"
        m = re.match(r"(improved|reduced|decreased)?\s*saving throws?(?: bonus)?\s*:\s*(.+?)\s*([+-]\d+)$", low)
        if m:
            v = int(m.group(3))
            if m.group(1) in ("reduced", "decreased") and v > 0:
                v = -v
            what = m.group(2).strip()
            k = SAVE_WORDS.get(what)
            if k == "all":
                for s in self.saves:
                    self.saves[s] += v
            elif k:
                self.saves[k] += v
            else:
                self.saves_vs.append(f"{v:+d} vs {what.title()}")
            return
        m = re.match(r"spell resistance\s*:?\s*(\d+)", low)
        if m:
            self.sr = max(self.sr, int(m.group(1)))
            return
        m = re.match(r"(?:damage immunity|immunity\s*:?\s*damage type)\s*:\s*([a-z][a-z ]*?)\s*\[?\s*(\d+)\s*%\s*\]?", low)
        if m:
            self.immunities.append(f"{m.group(1).title()} {m.group(2)}%")
            return
        # "Damage Immunity: 5% Bludgeoning" (the percentage first)
        m = re.match(r"(?:damage immunity|immunity\s*:?\s*damage type)\s*:\s*\[?\s*(\d+)\s*%\s*\]?\s*([a-z][a-z ]*[a-z])", low)
        if m:
            self.immunities.append(f"{re.sub(r'(immunity|bonus)', '', m.group(2)).strip().title()} {m.group(1)}%")
            return
        m = re.match(r"bonus spell slot\s*:\s*(.+)$", line, re.I)
        if m:
            self.spell_slots.append(m.group(1).strip())
            return
        # a line that's just a name: a feat ("Darkvision") or a property ("Haste", "True Seeing")
        if re.fullmatch(r"[A-Za-z][A-Za-z' -]{2,40}", line.strip()) and not re.search(r"\d", line):
            name = line.strip()
            # item properties that are effects, not feats (Haste on an item is the haste effect)
            if name.lower() in ("haste", "true seeing", "freedom of movement", "see invisibility", "improved evasion",
                                "regeneration", "holy avenger", "light"):
                self.properties.append(name)
            elif any(name.lower() == f.lower() for f in FEAT_NAMES()):
                self.feats.append(next(f for f in FEAT_NAMES() if f.lower() == name.lower()))
            else:
                self.properties.append(name)
            return
        # a sentence with a special rule ("X is ineffective while wearing this armour")
        if re.search(r"\b(ineffective|while wearing|while equipped|does not stack|cannot be used)\b", low):
            self.notes.append(line.rstrip("."))
            return
        self.unread.append(line)

    def _more2(self, line, low):
        """Wordings seen on the wiki's Ranged_Weapons and Armor pages (2026-11-22). True if handled."""
        # damage "vs" something at the END ("Damage bonus: 2d6 slashing vs good"): only against them
        m = re.match(r"(?:damage bonus|damage)\s*:?\s*(.+?)\s+vs\.?\s+(.+)$", low)
        if m and parse_damage(m.group(1)):
            self.vs.append(f"{parse_damage(m.group(1))} vs {m.group(2).strip().title()}")
            return True
        # spell uses and charges: "Charm Person (10) 3 uses/day", "Cure Light Wound (2) 1 Charge/use", "50 Charges"
        if re.search(r"\buses?\s*/\s*day|\buses? per|charges?\s*/\s*use|^\d+\s+charges?$", low):
            return True
        if re.match(r"\d+ charge item", low):
            self.notes.append(line.rstrip("."))
            return True
        # "The racial restriction cannot be bypassed with UMD"
        if re.search(r"restriction cannot be bypassed", low):
            self.race_no_umd = True
            self.notes.append(line.rstrip("."))
            return True
        # "Alignment Restriction: Evil", "Race Restriction: Elf, Half-Elf", "Usable by Chaotic and Barbarian"
        m = re.match(r"(?:alignment|race|class) restriction\s*:\s*(.+)$", line, re.I) or \
            re.match(r"usable by\s*:?\s*(.+)$", line, re.I)
        if m:
            parts = [x.strip() for x in re.split(r"\s+or\s+|\s+and\s+|,", m.group(1), flags=re.I) if x.strip()]
            self.only_by += [restriction_name(x) for x in parts]
            return True
        if re.match(r"only craftable by", low):
            self.notes.append(line)
            return True
        # Sure Striking (Arelith patch notes): beats damage reduction up to its value, whatever the weapon's
        # Attack / Enhancement Bonus. No AB. ("Enhancement Bonus: Sure Strike +4", "Sure Striking +4")
        m = re.match(r"(?:enhancement bonus\s*:\s*)?sure strik(?:e|ing)\s*:?\s*\+(\d+)$", low)
        if m:
            self.sure_strike = max(self.sure_strike, int(m.group(1)))
            return True
        # attack: "+1 Attack Bonus", "+3 AB"
        m = re.match(r"\+(\d+)\s*(?:attack bonus|ab)$", low)
        if m:
            self.attack = max(self.attack, int(m.group(1)))
            return True
        # damage: "+4 Bludgeoning Damage", "+2 Negative Energy Damage", "Bludgeoning Damage +3"
        m = re.match(r"\+?(\d+(?:d\d+)?)\s+([a-z ]+?)\s+damage$", low) or re.match(r"([a-z ]+?)\s+damage\s*\+(\d+(?:d\d+)?)$", low) \
            or re.match(r"([a-z ]+?)\s+(\d+(?:d\d+)?)\s+damage$", low)            # "Bludgeoning 3 damage"
        if m:
            d = parse_damage(line)
            if d:
                self.damage.append(d)
                return True
        # saves: "+1 Fortitude Saves vs Disease", "Increased Saving Throw: Fortitude +1", "Saving Throw Bonus: Specific: Fortitude +3",
        # "Improved Saving Throw: Death +1" (singular), "Decreased Saving Throw: Cold -1"
        m = re.match(r"([+-]\d+)\s+(fortitude|reflex|will)\s+saves?\s+vs\.?\s+(.+)$", low)
        if m:
            self.saves_vs.append(f"{int(m.group(1)):+d} {m.group(2).title()} vs {m.group(3).title()}")
            return True
        m = re.match(r"(improved|increased|reduced|decreased)?\s*saving throws?(?: bonus)?\s*:\s*(?:specific\s*:\s*)?(.+?)\s*([+-]\d+)$", low)
        if m:
            v = int(m.group(3))
            if m.group(1) in ("reduced", "decreased") and v > 0:
                v = -v
            what = m.group(2).strip()
            k = SAVE_WORDS.get(what)
            if k == "all":
                for x in self.saves:
                    self.saves[x] += v
            elif k:
                self.saves[k] += v
            else:
                self.saves_vs.append(f"{v:+d} vs {what.title()}")
            return True
        # "+4 dodge AC", "+2 Deflection AC"
        m = re.match(r"\+(\d+)\s+(armou?r|deflection|dodge|natural|shield)\s+ac$", low)
        if m:
            self.ac.append((AC_TYPES[m.group(2)], int(m.group(1))))
            return True
        # negative AC: "Decreased AC: AC Armor -1", "-3 Dodge AC"
        m = re.match(r"decreased ac\s*:\s*(?:ac\s*)?(\w+)\s*-(\d+)", low) or re.match(r"-(\d+)\s+(\w+)\s+ac$", low)
        if m:
            t, v = (m.group(1), m.group(2)) if not m.group(1).isdigit() else (m.group(2), m.group(1))
            self.ac.append((AC_TYPES.get(t, self.slot_ac()), -int(v)))
            return True
        # "Armor Bonus: +3 vs. Undead (AC Armor Modifier)", "Armor Bonus: +5 AC vs Outsiders (AC Deflection Modifier)"
        m = re.match(r"(?:armou?r bonus|ac bonus)\s*:\s*\+(\d+)\s*(?:ac\s*)?vs\.?\s*([a-z' ,-]+?)\s*(?:\((?:ac\s*)?(\w+)\s*modifier\)?)?$", low)
        if m:
            t = AC_TYPES.get((m.group(3) or "").lower()) or self.slot_ac()
            self.ac_vs.append((m.group(2).strip().title(), t, int(m.group(1))))
            return True
        # 1, 2: a missing ")" and "+1 AC (Shield Modifier)"
        m = re.match(r"(?:armou?r bonus|ac bonus)\s*:?\s*\+(\d+)\s*(?:ac\s*)?\((?:ac\s*)?(\w+)\s*modifier\)?$", low)
        if m:
            self.ac.append((AC_TYPES.get(m.group(2), self.slot_ac()), int(m.group(1))))
            return True
        # "Armor Bonus: AC Natural Modifier +3 (AC Natural Modifier)"; "Armor Bonus vs.: Aberration: +4 (AC Deflection Modifier)"
        m = re.match(r"armou?r bonus\s*:\s*ac (\w+) modifier\s*\+(\d+)", low)
        if m:
            self.ac.append((AC_TYPES.get(m.group(1), "deflection"), int(m.group(2))))
            return True
        m = re.match(r"(?:armou?r bonus|ac bonus)\s*vs\.?\s*:?\s*([a-z' ,-]+?)\s*:\s*\+(\d+)(?:\s*\((?:ac\s*)?(\w+)\s*modifier)?", low)
        if m:
            t = AC_TYPES.get((m.group(3) or "").lower()) or self.slot_ac()
            self.ac_vs.append((m.group(1).strip().title(), t, int(m.group(2))))
            return True
        # skills: "Concentration: +3", "Decreased Skill Modif(i)er: Hide -2"
        m = re.match(r"(?:decreased skill modifi?er|skill penalty)\s*:\s*(.+?)\s*-(\d+)$", line, re.I)
        if m and self._skill(m.group(1)):
            sk = self._skill(m.group(1))
            self.skills[sk] = self.skills.get(sk, 0) - int(m.group(2))
            return True
        m = re.match(r"(.+?)\s*:\s*\+(\d+)$", line)
        if m and self._skill(m.group(1)):
            sk = self._skill(m.group(1))
            self.skills[sk] = self.skills.get(sk, 0) + int(m.group(2))
            return True
        # abilities: "Enchantment Bonus: Constitution +2" (sic)
        m = re.match(r"enchantment bonus\s*:\s*(\w+)\s*\+(\d+)$", low)
        if m and m.group(1) in ABIL_WORDS:
            k = ABIL_WORDS[m.group(1)]
            self.abilities[k] = self.abilities.get(k, 0) + int(m.group(2))
            return True
        # "Base (Hard) Strength 20+ Requirement"
        m = re.match(r"base\s*\(hard\)\s*(strength|dexterity|constitution|intelligence|wisdom|charisma)\s*(\d+)\+?\s*requirement", low)
        if m:
            self.needs[ABIL_WORDS[m.group(1)]] = int(m.group(2))
            return True
        m = re.match(r"increased umd requirements?\s*\(?\s*(\d+)", low)
        if m:
            self.umd = max(self.umd or 0, int(m.group(1)))
            return True
        # immunities: several types on one line, "(25% Immunity Bonus)", "Immunity: Slashing 10%", "Piercing: 5%"
        m = re.match(r"(?:damage immunity|immunity(?:\s*:?\s*damage type)?)\s*:\s*([a-z][a-z ,]*?)\s*:?\s*[\[(]?\s*(\d+)\s*%", low)
        if m:
            for t in [x.strip() for x in m.group(1).split(",") if x.strip()]:
                t = re.sub(r"\s*(immunity|bonus)\b", "", t).strip()
                self.immunities.append(f"{t.title()} {m.group(2)}%")
            return True
        m = re.match(r"damage vulnerability\s*:\s*(\d+)\s*%\s*([a-z ]+)$", low) or \
            re.match(r"damage vulnerability\s*:\s*([a-z ]+?)\s*(\d+)\s*%", low)
        if m:
            pct, t = (m.group(1), m.group(2)) if m.group(1).isdigit() else (m.group(2), m.group(1))
            self.vulnerable.append(f"{t.strip().title()} {pct}%")
            return True
        # resistance and reduction: "Damage Resist: Acid 10/-", "Damage Resistance: Cold (Resist 10/-)", "Damage Reduction: 5/+1"
        m = re.match(r"damage resist(?:ance)?\s*:\s*([a-z][a-z ]*?)\s*\(?\s*(?:resist(?:ance)?)?\s*(\d+)\s*/\s*-", low)
        if m:
            self.resist.append(f"{m.group(1).title()} {m.group(2)}/-")
            return True
        m = re.match(r"damage reduction\s*:\s*(\d+)\s*/\s*\+?(\d+)", low)
        if m:
            self.dr.append(f"{m.group(1)}/+{m.group(2)}")
            return True
        m = re.match(r"damage reduction\s*:\s*(\d+)\s*/\s*-$", low)
        if m:
            self.dr.append(f"{m.group(1)}/-")
            return True
        # ranged: "Mighty +6", "Mighty: +2", "Unlimited Ammo: ...", "Sneak Attack 3d6"
        m = re.match(r"mighty\s*:?\s*\+(\d+)", low)
        if m:
            self.mighty = max(self.mighty, int(m.group(1)))
            return True
        if re.match(r"(unlimited ammo|sneak attack|damage shield|cooldown reduction|cannot be repaired|runic$|mundane item$)", low):
            if not re.match(r"(runic$|mundane item$)", low):
                self.properties.append(line)
            return True
        # "-1 Dex Bonus": unclear (ability or max Dex?), so a note rather than a guess
        if re.match(r"[+-]\d+ dex bonus$", low):
            self.notes.append(line + " (unclear: Dexterity or maximum Dex bonus? not counted)")
            return True
        # sentences: rules, "Cannot use ... whilst wearing", firearm notes, APR remarks
        if re.search(r"\b(whilst|cannot use|gains? \+\d+ apr|firearm)\b", low) or (
                len(low) > 60 and ":" not in low[:28] and " " in low and not re.search(r"[+-]\d+\s*$", low)
                and not re.search(r"\bvs\b", low)):
            self.notes.append(line.rstrip("."))
            return True
        return False

    def _more(self, line, low):
        """Wordings seen on the wiki's Melee Weapons page (2026-11-22). True if handled."""
        # restrictions, every layout: "Class Requirement: A, B", "Race Requirement: Elf (any)", "Requirement: X",
        # "Alignment Requirement: Non-Evil", "Use Limitation (Class): A", "Use Limitation: Alignment Group: Evil",
        # "Only Usable by Evil" (no colon), "Only Usable While Mounted" (a rule, kept as a note)
        if re.match(r"only us(?:e)?able while", low):
            self.notes.append(line)
            return True
        m = re.match(r"(?:(?:class|race|alignment)\s+)?requirement\s*:\s*(.+)$", line, re.I) or \
            re.match(r"use limitation\s*(?:\([a-z ]+\))?\s*:\s*(?:(?:alignment group|alignment|class|race|racial type)\s*:\s*)?(.+)$",
                     line, re.I) or re.match(r"only us(?:e)?able by\s*:?\s*(.+)$", line, re.I)
        if m and not re.match(r"(level|umd|item level)", low):
            parts = [x.strip() for x in re.split(r"\s+or\s+|,|\band\b", m.group(1), flags=re.I) if x.strip()]
            self.only_by += [restriction_name(x) for x in parts]
            return True
        # a bare list under "Restricted:": "Cleric, Druid, Favored Soul", "Evil, CN, TN, LN", "Warlock OR Harbinger"
        parts = [x.strip() for x in re.split(r"\s+or\s+|,", line, flags=re.I) if x.strip()]
        if parts and all(is_restriction_word(x) for x in parts) and not any(
                x.lower() in ("haste", "darkvision") for x in parts):
            self.only_by += [restriction_name(x) for x in parts]
            return True
        # ability requirements: "Base Strength of 22 Required", "CHARISMA REQUIREMENT 18+"
        m = re.match(r"base (strength|dexterity|constitution|intelligence|wisdom|charisma) of (\d+)\+?\s*required", low) or \
            re.match(r"(strength|dexterity|constitution|intelligence|wisdom|charisma) requirement\s*:?\s*(\d+)\+?", low)
        if m:
            self.needs[ABIL_WORDS[m.group(1)]] = int(m.group(2))
            return True
        m = re.match(r"ilr\s*:?\s*(\d+)", low)
        if m:
            self.needs["level"] = int(m.group(1))
            return True
        # abilities written number-first or with a colon: "Ability Bonus: +1 Charisma", "Strength: +1"
        m = re.match(r"(?:ability bonus|enhancement bonus)\s*:\s*\+(\d+)\s+(\w+)$", low) or \
            re.match(r"(strength|dexterity|constitution|intelligence|wisdom|charisma)\s*:\s*\+(\d+)$", low)
        if m:
            a, v = (m.group(2), m.group(1)) if m.group(1).isdigit() else (m.group(1), m.group(2))
            if a in ABIL_WORDS:
                self.abilities[ABIL_WORDS[a]] = self.abilities.get(ABIL_WORDS[a], 0) + int(v)
                return True
        # skills: "Concentration Skill: +2", "Skill Penalty: -2 Concentration", "All except Craft Mastery +1"
        m = re.match(r"(.+?) skill\s*:\s*\+(\d+)$", line, re.I)
        if m and self._skill(m.group(1)):
            sk = self._skill(m.group(1))
            self.skills[sk] = self.skills.get(sk, 0) + int(m.group(2))
            return True
        m = re.match(r"skill penalty\s*:\s*-(\d+)\s+(.+)$", line, re.I)
        if m and self._skill(m.group(2)):
            sk = self._skill(m.group(2))
            self.skills[sk] = self.skills.get(sk, 0) - int(m.group(1))
            return True
        m = re.match(r"all(?: skills)? except (.+?)\s*\+(\d+)$", line, re.I)
        if m:
            skip = self._skill(m.group(1))
            self._skill("Lore")
            for sk in SKILLS:
                if sk != skip:
                    self.skills[sk] = self.skills.get(sk, 0) + int(m.group(2))
            return True
        # saves: "Saving Throw Bonus: +1 Will", "+1 vs Fear", "Saving Throw: Universal +1", "Improved Saving Throws: +5 vs Fear"
        m = re.match(r"(improved |reduced |decreased )?saving throws?(?: bonus)?\s*:\s*([+-]\d+)\s*(?:vs\.?\s*)?(.+)$", low)
        if m:
            v = int(m.group(2))
            if m.group(1) and m.group(1).strip() in ("reduced", "decreased") and v > 0:
                v = -v
            what = m.group(3).strip()
            k = SAVE_WORDS.get(what)
            if k == "all":
                for x in self.saves:
                    self.saves[x] += v
            elif k:
                self.saves[k] += v
            else:
                self.saves_vs.append(f"{v:+d} vs {what.title()}")
            return True
        # weapon: "Enhancement: +4", "Enchantment Bonus: +1" (sic); "Sure Striking +5" / "+5 Sure Striking" (DR only)
        m = re.match(r"(?:enhancement|enchantment bonus)\s*:?\s*\+(\d+)$", low)
        if m:
            self.enhancement = max(self.enhancement, int(m.group(1)))
            return True
        m = re.match(r"(?:sure striking\s*\+(\d+)|\+(\d+)\s*sure striking)$", low)
        if m:
            self.sure_strike = max(self.sure_strike, int(m.group(1) or m.group(2)))     # DR bypass only, no AB
            return True
        # anything "vs.": attack, enhancement, damage. Kept as conditional (not in the normal totals)
        m = re.match(r"(attack bonus|enhancement bonus|damage bonus|damage)\s*:?\s*(\+\d+)?\s*vs\.?\s*:?\s*"
                     r"(?:(?:racial|alignment) group\s*:\s*)?(.+)$", low)
        if m:
            kind, pre, rest = m.group(1), m.group(2), m.group(3).strip()
            if ":" in rest:                       # "vs Dwarf: +5", "vs Abberation: Force 1d6"
                against, value = [x.strip() for x in rest.split(":", 1)]
            elif pre:                             # "Attack Bonus: +5 vs Dragon"
                against, value = rest, pre
            else:                                 # "vs Aberration +5", "vs.: Aberration 1d6 Damage Piercing"
                mm = re.match(r"(.+?)\s+([+-]?\d.*|(?:%s).*)$" % "|".join(DAMAGE_TYPES), rest)
                against, value = (mm.group(1), mm.group(2)) if mm else (rest, "")
            against = against.strip(" ,").title()
            if kind in ("attack bonus", "enhancement bonus"):
                n = re.search(r"(\d+)", value)
                self.vs.append(f"{'Attack' if kind == 'attack bonus' else 'Enhancement'} +{n.group(1) if n else '?'} vs {against}")
            else:
                self.vs.append(f"{parse_damage(value) or value} vs {against}")
            return True
        # damage, every layout: "Damage Bonus: +2 Piercing", "1d10 Acid", "Divine 1d4 Damage", "Bleeding Damage: 1d6",
        # "Unique Power: +2d6 (Random Elemental Damage)", "Extra Melee Damage Type: Bludgeoning"
        m = re.match(r"(?:damage bonus|bleeding damage|unique power)\s*:?\s*(.+)$", low)
        if m:
            rest = ("bleeding " + m.group(1)) if low.startswith("bleeding") else m.group(1)
            d = parse_damage(rest)
            if d:
                self.damage.append(d)
                return True
        if re.match(r"(skill bonus|ability bonus)\s*:?\s*$", low):        # an empty line left on the wiki
            return True
        m = re.match(r"extra (?:melee )?damage(?: type)?\s*:\s*(\w+)", low)
        if m:
            self.notes.append(f"Also deals {m.group(1)} damage")
            return True
        if low == "no damage":
            self.notes.append("No damage")
            return True
        # "Mass Critical: 2d8", "Massive Critical 1d12", "Massive Criticals: 2 Damage"
        m = re.match(r"mass(?:ive)? criticals?\s*:?\s*\+?(\d+(?:d\d+)?)", low)
        if m:
            self.massive = m.group(1)
            return True
        # regeneration: "Regeneration +1", "Vampiric Regeneration: 3", "+3 Vampiric Regeneration", "Vampiric Regen: +5"
        m = re.match(r"(?:\+(\d+)\s*)?(vampiric )?regen(?:eration)?\s*:?\s*\+?(\d+)?$", low)
        if m and (m.group(1) or m.group(3)):
            v = int(m.group(1) or m.group(3))
            if m.group(2):
                self.vampiric = max(self.vampiric, v)
            else:
                self.regen = max(self.regen, v)
            return True
        # "Damage Resistance: Fire Resist 10 / -", "Psychic 10/-"
        m = re.match(r"damage resistance\s*:\s*([a-z][a-z ]*?)\s*(?:resist(?:ance)?)?\s*(\d+)\s*/\s*-", low)
        if m:
            self.resist.append(f"{m.group(1).title()} {m.group(2)}/-")
            return True
        # spell slots, many layouts: "Cleric Spell Slot: 3 x2, 4", "Spell Slot: Cleric 5, Druid 7", "...of Level: ..."
        if re.search(r"spell slot", low):
            self.spell_slots.append(re.sub(r"^bonus spell slot(?: of level)?\s*:\s*", "", line, flags=re.I))
            return True
        # "Fiendish Rune, Tier 3"
        m = re.match(r"(\w+) rune,?\s*tier\s*(\d+)", low)
        if m:
            self.runes.append(f"Tier {m.group(2)} ({m.group(1).title()})")
            return True
        # "Bonus Feat: Spell Focus Necromancy", "Feat: Spell Focus Divination"
        m = re.match(r"(?:bonus )?feat\s*:\s*(.+)$", line, re.I)
        if m:
            self.feats.append(feat_name(m.group(1).strip()))
            return True
        # sentences about stacking etc., and the wiki's own comments
        if re.search(r"\b(stacks?|confirmed|bug|feature)\b", low) and len(low) > 25:
            self.notes.append(line.rstrip("."))
            return True
        return False

    @staticmethod
    def _skill(text):
        if not SKILLS:
            try:
                with open(os.path.join(R.DATA, "skills.json"), encoding="utf-8") as f:
                    SKILLS.extend(x["name"] for x in json.load(f)["skills"] if not x.get("hidden"))
            except OSError:
                pass
        t = text.strip().lower()
        alias = {"disarm trap": "Disable Trap", "disable traps": "Disable Trap", "open locks": "Open Lock",
                 "set trap": "Use Traps", "persuade": "Leadership",
                 "pick pocket": "Sleight-of-hand", "sleight of hand": "Sleight-of-hand", "umd": "Use Magic Device"}
        if t in alias:
            return alias[t]
        for s in SKILLS:
            if s.lower() == t:
                return s
        return None


SKILLS = []
_FEATS = []
_RECIPE_LEVELS = {}


def recipe_level(name):
    """The level a crafted item needs (the wiki recipe tables' Level column), found by the item's name."""
    if not _RECIPE_LEVELS:
        try:
            with open(os.path.join(R.DATA, "recipes.json"), encoding="utf-8") as f:
                d = json.load(f)
            for r in (d["recipes"] if isinstance(d, dict) else d):
                if r.get("lv"):
                    _RECIPE_LEVELS[r["n"].strip().lower()] = int(r["lv"])
        except (OSError, ValueError, KeyError):
            _RECIPE_LEVELS[""] = 0
    return _RECIPE_LEVELS.get((name or "").strip().lower())
LATER_IGNORE = re.compile(r"^(light\b|mote(ful|less)\b|visual effect|sequencer|spell:|restricted:?$|weigh(t)? reduction|carry weight|"
                          r"base item weight|base weight|restoration \(|this has not been|base damage( type)?\s*:|"
                          r"base critical threat\s*:|ammunitions\s*:|weapon size\s*:|finesse size\s*:|proficiency required\s*:|weapon focus\s*:)", re.I)
ALIGN_CODES = {"lg": "Lawful Good", "ng": "Neutral Good", "cg": "Chaotic Good", "ln": "Lawful Neutral",
               "tn": "True Neutral", "n": "True Neutral", "cn": "Chaotic Neutral", "le": "Lawful Evil",
               "ne": "Neutral Evil", "ce": "Chaotic Evil"}
CLASS_ABBR = {"fvs": "Favored Soul", "favoured soul": "Favored Soul", "rdd": "Red Dragon Disciple", "pm": "Pale Master"}
DAMAGE_TYPES = ("negative energy", "positive energy", "bludgeoning", "piercing", "slashing", "physical", "electrical",
                "electricity", "magical", "magic", "divine", "sonic", "fire", "cold", "acid", "force", "psychic",
                "bleeding", "bleed", "random elemental", "negative", "electric", "lightning", "entropy", "poison",
                "positive")
_NAMES = {}


def _names():
    """Class and race names (loaded once), to read restriction lists."""
    if not _NAMES:
        try:
            with open(os.path.join(R.DATA, "classes.json"), encoding="utf-8") as f:
                _NAMES["class"] = {k["name"].lower(): k["name"] for k in json.load(f)["classes"]}
            with open(os.path.join(R.DATA, "race_feats.json"), encoding="utf-8") as f:
                _NAMES["race"] = {r["name"].lower(): r["name"] for r in json.load(f)["races"]}
        except OSError:
            _NAMES.update({"class": {}, "race": {}})
    return _NAMES


def restriction_name(word):
    """Tidy one restriction word: "FvS" -> "Favored Soul", "CN" -> "Chaotic Neutral", "Non-Evil" -> "not Evil",
    "Elf (any)" -> "Elf", "Half-elf" -> "Half-Elf"."""
    w = re.sub(r"\s*\(any\)", "", word.strip()).strip()
    lw = w.lower()
    m = re.match(r"non-?\s*(\w+)", lw)
    if m:
        return "not " + m.group(1).title()
    if lw in ALIGN_CODES:
        return ALIGN_CODES[lw]
    if lw in CLASS_ABBR:
        return CLASS_ABBR[lw]
    n = _names()
    for kind in ("class", "race"):
        if lw in n[kind]:
            return n[kind][lw]
    if lw.endswith("s") and lw[:-1] in n["race"]:      # "Half-Orcs"
        return n["race"][lw[:-1]]
    return " ".join(x.capitalize() if x.islower() else x for x in w.split())


def is_restriction_word(word):
    w = re.sub(r"\s*\(any\)", "", word.strip()).lower()
    n = _names()
    return bool(w) and (w in n["class"] or w in n["race"] or w in ALIGN_CODES or w in CLASS_ABBR or
                        w in ("good", "evil", "lawful", "chaotic", "neutral") or
                        w in {v.lower() for v in ALIGN_CODES.values()} or bool(re.match(r"non-?\s*(good|evil|lawful|chaotic)$", w)))


def parse_damage(text):
    """"+2 Piercing", "1d10 Acid", "Divine 1d4 Damage", "Force 1d6", "Aberration 1d6 Damage Piercing",
    "Cold 2 Damage", "+2d6 (Random Elemental Damage)" -> "1d10 Acid" style, or None."""
    t = text.lower()
    amt = re.search(r"(\d+d\d+|\d+)", t)
    typ = next((d for d in DAMAGE_TYPES if d in t), None)
    if not amt or not typ:
        return None
    nice = {"magic": "Magical", "electricity": "Electrical", "bleed": "Bleeding", "negative": "Negative Energy",
            "electric": "Electrical", "lightning": "Electrical"}.get(typ, typ.title())
    return f"{amt.group(1)} {nice}"


# typos in Arelith's own item texts
FEAT_TYPOS = {"mounted archer": "Mounted Archery"}    # Scourge of Wind (Tuigan Horse Mounted Archer Shortbow)


def feat_name(text):
    """A feat named loosely ("Spell Focus Necromancy") -> the game's name ("Spell Focus (Necromancy)") if one fits."""
    names = FEAT_NAMES()
    if text.strip().lower() in FEAT_TYPOS:
        return FEAT_TYPOS[text.strip().lower()]
    text = re.sub(r":\s*(\w+)$", r" \1", text)            # "Spell Focus: Necromancy"
    for f in names:
        if f.lower() == text.lower():
            return f
    m = re.match(r"(.+?)\s+(\w+)$", text)
    if m:
        cand = f"{m.group(1)} ({m.group(2)})"
        for f in names:
            if f.lower() == cand.lower():
                return f
    return text


def FEAT_NAMES():
    """Every feat name (loaded once), to spot item lines that are just a feat ("Darkvision")."""
    if not _FEATS:
        try:
            with open(os.path.join(R.DATA, "feats.json"), encoding="utf-8") as f:
                _FEATS.extend(x["name"] for x in json.load(f)["feats"])
        except OSError:
            pass
    return _FEATS



# ---------------------------------------------------------------- "Add property…" picker
# Each kind: (details shown in the second list, or a function giving them; amounts; how the line is written).
# The line is the wording Build Buddy reads (test_rules checks every one reads back).
ABILITY_NAMES = ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")
DAMAGE_NAMES = ("Acid", "Bludgeoning", "Cold", "Divine", "Electrical", "Entropy", "Fire", "Magical", "Negative Energy",
                "Physical", "Piercing", "Poison", "Positive Energy", "Psychic", "Slashing", "Sonic")
DICE = ("1", "2", "3", "4", "5", "1d4", "1d6", "1d8", "1d10", "1d12", "2d4", "2d6", "2d8", "2d10", "2d12", "3d6", "4d6")
VS_TARGETS = ("Good", "Evil", "Lawful", "Chaotic", "Neutral", "Aberration", "Animal", "Beast", "Construct", "Dragon",
              "Dwarf", "Elemental", "Elf", "Fey", "Giant", "Gnome", "Goblinoid", "Half-Elf", "Half-Orc", "Halfling",
              "Human", "Magical Beast", "Monstrous", "Orc", "Outsider", "Reptilian", "Shapechanger", "Undead", "Vermin")
SAVE_VS = ("Acid", "Cold", "Death", "Disease", "Divine", "Electrical", "Fear", "Fire", "Mind-Affecting", "Negative",
           "Poison", "Positive", "Sonic", "Spells", "Traps")


def _n(lo, hi, step=1):
    return tuple(str(x) for x in range(lo, hi + 1, step))


def _skills():
    return tuple(sorted(SKILLS)) if SKILLS else ()


def _feats():
    return tuple(sorted(set(FEAT_NAMES())))


PROPERTY_KINDS = {
    # kind: (details, amounts, line(detail, amount, vs) , takes "vs")
    "Ability": (ABILITY_NAMES, _n(1, 12), lambda d, n, vs: f"Enhancement Bonus: {d} +{n}", False),
    "Ability penalty": (ABILITY_NAMES, _n(1, 10), lambda d, n, vs: f"Decreased Ability Score: {d} -{n}", False),
    "Skill": (_skills, _n(1, 50), lambda d, n, vs: f"Skill Bonus: {d} +{n}", False),
    # "(this slot's type)" first: boots dodge, amulet natural, armour armour, shield / holdable shield, others
    # deflection (user, 2026-11-28: boots AC came out as armour when "Armour" was the default)
    "Armour class": (("(this slot's type)", "Armour", "Deflection", "Dodge", "Natural", "Shield"), _n(1, 20),
                     lambda d, n, vs: ((f"AC Bonus vs.: {vs} +{n}" if vs else f"+{n} AC") if d.startswith("(") else
                                       f"{'Armor' if d == 'Armour' else d} Bonus vs.: {vs} +{n} (AC {'Armor' if d == 'Armour' else d} Modifier)"
                                       if vs else f"+{n} {d} AC"), True),
    "Attack bonus": (None, _n(1, 20), lambda d, n, vs: f"Attack Bonus vs. {vs}: +{n}" if vs else f"Attack Bonus: +{n}", True),
    "Enhancement (weapon)": (None, _n(1, 20), lambda d, n, vs: f"Enhancement Bonus vs. {vs}: +{n}" if vs else f"Enhancement Bonus: +{n}", True),
    "Damage": (DAMAGE_NAMES, DICE, lambda d, n, vs: f"Damage Bonus vs. {vs}: {n} {d}" if vs else f"Damage Bonus: {d} {n}", True),
    "Saving throw": (("Fortitude", "Reflex", "Will", "Universal"), _n(1, 20), lambda d, n, vs: f"Saving Throw Bonus: {d} +{n}", False),
    "Saving throw vs": (SAVE_VS, _n(1, 20), lambda d, n, vs: f"Saving Throw Bonus: +{n} vs {d}", False),
    "Spell resistance": (None, _n(10, 40, 2), lambda d, n, vs: f"Spell Resistance: {n}", False),
    "Damage resistance": (DAMAGE_NAMES, _n(5, 50, 5), lambda d, n, vs: f"Damage Resistance: {d} Resist {n}/-", False),
    "Damage immunity": (DAMAGE_NAMES, _n(5, 100, 5), lambda d, n, vs: f"Damage Immunity: {d} {n}% Immunity Bonus", False),
    "Damage vulnerability": (DAMAGE_NAMES, _n(5, 100, 5), lambda d, n, vs: f"Damage Vulnerability: {d} {n}%", False),
    "Damage reduction": (("-",) + tuple(f"+{x}" for x in range(1, 21)), _n(5, 50, 5),
                         lambda d, n, vs: f"Damage Reduction: {n}/{d}", False),
    "Regeneration": (None, _n(1, 20), lambda d, n, vs: f"Regeneration: +{n}", False),
    "Vampiric regeneration": (None, _n(1, 10), lambda d, n, vs: f"Vampiric Regeneration: +{n}", False),
    "Concealment": (None, _n(5, 50, 5), lambda d, n, vs: f"Passive Concealment {n}%", False),
    "Arcane spell failure": (("reduced", "increased"), _n(5, 50, 5),
                             lambda d, n, vs: f"Arcane Spell Failure: {'-' if d == 'reduced' else '+'}{n}%", False),
    "Bonus feat": (_feats, None, lambda d, n, vs: f"Bonus Feat: {d}", False),
    "Keen": (None, None, lambda d, n, vs: "Keen", False),
    "Massive criticals": (None, DICE[5:], lambda d, n, vs: f"Massive Criticals: {n}", False),
    "Mighty (bows, slings)": (None, _n(1, 20), lambda d, n, vs: f"Mighty: +{n}", False),
    "Sure Striking (beats DR)": (None, _n(1, 20), lambda d, n, vs: f"Sure Striking +{n}", False),
}


def property_details(kind):
    d = PROPERTY_KINDS[kind][0]
    return tuple(d()) if callable(d) else tuple(d or ())


def property_line(kind, detail="", amount="", vs=""):
    """The wording for one property, as Build Buddy reads it: property_line("Ability", "Charisma", "1")
    -> "Enhancement Bonus: Charisma +1"."""
    return PROPERTY_KINDS[kind][2](detail, amount, vs if PROPERTY_KINDS[kind][3] else "")


def item_bits(item):
    """What Build Buddy reads an item (or one line of it) as, in words."""
    bits = []
    if item.ac:
        bits.append("AC: " + ", ".join(f"+{v} {t}" for t, v in item.ac))
    for against, t, v in item.ac_vs:
        bits.append(f"AC vs {against}: +{v} {t}")
    if item.abilities:
        bits.append("Abilities: " + ", ".join(f"{a} {v:+d}" for a, v in item.abilities.items()))
    if item.skills:
        bits.append("Skills: " + ", ".join(f"{a} {v:+d}" for a, v in item.skills.items()))
    sv = {k: v for k, v in item.saves.items() if v}
    if sv:
        bits.append("Saves: " + ", ".join(f"{k} {v:+d}" for k, v in sv.items()))
    bits += item.saves_vs
    if item.sr:
        bits.append(f"Spell resistance {item.sr}")
    if item.concealment:
        bits.append(f"Concealment {item.concealment}%")
    if item.acp:
        bits.append(f"Armour check {item.acp}")
    if item.asf_base is not None:
        bits.append(f"Spell failure {item.asf_base}%")
    if item.asf:
        bits.append(f"Spell failure {item.asf:+d}%")
    if item.immunities:
        bits.append("Immunity: " + ", ".join(item.immunities))
    if item.slot == "Armour":
        base = item.base_ac if item.base_ac is not None else (int(item.base) if str(item.base).isdigit() else None)
        if base is not None:
            md = item.max_dex if item.max_dex is not None else MAX_DEX.get(base, 99)
            bits.append(f"Base AC {base}, max Dex {('+' + str(md)) if md < 99 else 'no limit'}"
                        + ("" if item.max_dex is not None else " (from base AC)"))
    if item.enhancement or item.attack:
        bits.append(f"Weapon +{max(item.enhancement, item.attack)}")
    if item.damage:
        bits.append("Damage: " + ", ".join(item.damage))
    if item.keen:
        bits.append("Keen")
    if item.runes:
        bits.append("Rune: " + ", ".join(item.runes))
    if item.runic is not None:
        bits.append(f"Runic properties {item.runic:+d}")
    if item.feats:
        bits.append("Bonus feat: " + ", ".join(item.feats))
    if item.needs:
        bits.append("Needs: " + ", ".join((f"level {v}" if k == "level" else f"base {k} {v}") for k, v in item.needs.items()))
    if item.only_by:
        bits.append("Only usable by: " + " or ".join(item.only_by))
    bits += item.vs
    if item.regen:
        bits.append(f"Regeneration +{item.regen}")
    if item.vampiric:
        bits.append(f"Vampiric regeneration +{item.vampiric}")
    if item.resist:
        bits.append("Damage resistance: " + ", ".join(item.resist))
    if item.dr:
        bits.append("Damage reduction: " + ", ".join(item.dr))
    if item.vulnerable:
        bits.append("Vulnerable: " + ", ".join(item.vulnerable))
    if item.mighty:
        bits.append(f"Mighty +{item.mighty}")
    if item.massive:
        bits.append(f"Massive criticals {item.massive}")
    if item.spell_slots:
        bits.append("Bonus spell slots: " + ", ".join(item.spell_slots))
    sneak = [p for p in item.properties if re.fullmatch(r"sneak attack\s*:?\s*\+?\d+d6", p.strip().lower())]
    dice_rx = re.compile(r"(\d+d6)")
    bits += ["Sneak attack +" + dice_rx.search(p.lower()).group(1) for p in sneak]
    other = [p for p in item.properties if p not in sneak]
    if other:
        bits.append("Properties: " + ", ".join(other))
    for x in item.notes:
        bits.append("Note: " + x)
    if item.umd:
        bits.append(f"UMD {item.umd} to get round that")
    if item.sure_strike:
        bits.append(f"Beats damage reduction up to +{item.sure_strike}")
    return bits


class Gear:
    """The build's gear: {slot: {"name", "text", "base"}} as saved in the build file."""

    def __init__(self, data, saved):
        global SKILLS
        if not SKILLS:
            SKILLS.extend(data.skill_by_name)
        self.d = data
        self.items = {s: Item(s, **{k: v for k, v in (saved or {}).get(s, {}).items() if k in ("text", "name", "base")})
                      for s in SLOTS}
        import essences as ES                    # a defensive essence: 5/- resistance, no motes
        for s, it in self.items.items():
            r = ES.defensive((saved or {}).get(s), s)
            if r:
                it.resist.append(r)
        for it in self.items.values():          # a recipe item needs its recipe's level
            if not it.needs.get("level") and recipe_level(it.name):
                it.needs["level"] = recipe_level(it.name)

    def worn(self, slot):
        it = self.items[slot]
        return bool(it.text.strip() or it.name.strip() or it.base)

    def weapon(self, slot="Main hand"):
        it = self.items[slot]
        return weapons().get(it.base) if it.base else None

    def shield(self):
        it = self.items["Off hand"]
        return it.base if it.base in SHIELDS else None

    def armour_base(self):
        it = self.items["Armour"]
        return it.base_ac if it.base_ac is not None else (int(it.base) if str(it.base).isdigit() else None)

    def max_dex(self):
        it = self.items["Armour"]
        if not self.worn("Armour"):
            return 99
        if it.max_dex is not None:
            return it.max_dex
        b = self.armour_base()
        return MAX_DEX.get(b, 99) if b is not None else 99

    def all_items(self):
        """What's worn and counts all the time (ammunition only counts on the shots it's fired with)."""
        return [self.items[s] for s in SLOTS if s != "Ammo" and self.worn(s)]

    def ammo(self):
        return self.items["Ammo"] if self.worn("Ammo") else None

    def armour_check(self):
        """(total, [(what, value)]): the armour's and shield's check penalty (from their text, or the game's table)."""
        parts = []
        if self.worn("Armour"):
            a = self.items["Armour"]
            v = a.acp if a.acp is not None else ARMOUR_ACP.get(self.armour_base() or 0, 0)
            if v:
                parts.append((a.name or "Armour", v))
        sh = self.shield()
        if sh:
            o = self.items["Off hand"]
            v = o.acp if o.acp is not None else SHIELD_ACP.get(sh, 0)
            if v:
                parts.append((o.name or sh, v))
        return sum(v for _, v in parts), parts

    def spell_failure(self, feats=()):
        """(total %, [(what, %)]): armour and shield base, every item's increase/reduction, and the best
        Automatic Still Spell. Never below 0."""
        parts = []
        if self.worn("Armour"):
            a = self.items["Armour"]
            base = a.asf_base if a.asf_base is not None else ARMOUR_ASF.get(self.armour_base() or 0, 0)
            if base:
                parts.append((f"Armour ({a.name or 'base AC ' + str(self.armour_base() or 0)})", base))
        sh = self.shield()
        if sh:
            o = self.items["Off hand"]
            base = o.asf_base if o.asf_base is not None else SHIELD_ASF.get(sh, 0)
            if base:
                parts.append((f"Shield ({o.name or sh})", base))
        for it in self.all_items():
            if it.asf:
                parts.append((f"{it.name or it.slot} property", it.asf))
        still = max([v for f, v in AUTO_STILL.items() if f in feats] + [0])
        if still:
            parts.append(("Automatic Still Spell", -still))
        return max(0, sum(v for _, v in parts)), parts

    # ------------------------------------------------------------ use restrictions
    def sort_restrictions(self, item):
        """{"class": [...], "race": [...], "alignment": [...], "unknown": [...]} from its 'Only Usable By' lines."""
        out = {"class": [], "race": [], "alignment": [], "unknown": []}
        for x in item.only_by:
            lx = x.lower()
            if lx.startswith("not ") or lx in ("good", "evil", "lawful", "chaotic", "neutral") or lx in {
                    v.lower() for v in R.ALIGNMENT_NAMES.values()}:
                out["alignment"].append(x)
            elif any(k["name"].lower() == lx for k in self.d.classes.values()):
                out["class"].append(x)
            elif any(r.lower() == lx for r in self.d.race_by_name) or R.race_family(x) or lx.rstrip("s") in R.RACE_FAMILY:
                out["race"].append(x)
            else:
                out["unknown"].append(x)
        return out

    def requirements_met(self, item, planner, level=None):
        """[why not] for an item's level and base ability requirements (UMD doesn't help with these)."""
        out = []
        lv = min(level, planner.last_level()) if level else planner.last_level()
        if item.needs.get("level") and lv < item.needs["level"]:
            out.append(f"needs level {item.needs['level']}")
        hard = planner.abilities(lv or 1)
        for a in R.ABILITIES:
            if item.needs.get(a) and hard[a] < item.needs[a]:
                out.append(f"needs base {a} {item.needs[a]} (you'd have {hard[a]})")
        return out

    def race_blocked(self, item, planner):
        """True when the item's race restriction fails and UMD can't get round it."""
        if not item.race_no_umd:
            return False
        rs = self.sort_restrictions(item)
        return bool(rs["race"]) and not self.can_use(item, planner)[0] and any("only " + ", ".join(rs["race"]) in w
                                                                               for w in [self.can_use(item, planner)[1]])

    def can_use(self, item, planner):
        """(True, "") or (False, why) for this build, before Use Magic Device."""
        rs = self.sort_restrictions(item)
        why = []
        if rs["class"]:
            mine = {self.d.classes[c]["name"].lower() for c in planner.classes_up_to(R.MAX_LEVEL)}
            if not any(c.lower() in mine for c in rs["class"]):
                why.append("only " + ", ".join(rs["class"]))
        if rs["race"]:
            r = (planner.race() or {}).get("name", "")
            fam = R.race_family(r)
            tmpl = (planner.template() or ("",))[0].lower()       # an Aasimar Human is an Aasimar (and a Human)
            if not any(x.lower() == r.lower() or (tmpl and x.lower() == tmpl) or
                       (fam and (R.race_family(x) == fam or x.lower().rstrip("s") == fam)) for x in rs["race"]):
                why.append("only " + ", ".join(rs["race"]))
        if rs["alignment"]:
            al = planner.b.alignment
            if not al:
                why.append("only " + ", ".join(rs["alignment"]) + " (no alignment picked)")
            else:
                full = R.ALIGNMENT_NAMES[al].lower()
                lc = {"L": "lawful", "C": "chaotic"}.get(al[0], "neutral")
                ge = {"G": "good", "E": "evil"}.get(al[1], "neutral")
                mine = (full, lc, ge)
                nots = [x[4:].lower() for x in rs["alignment"] if x.lower().startswith("not ")]
                oks = [x.lower() for x in rs["alignment"] if not x.lower().startswith("not ")]
                if any(x in mine for x in nots) or (oks and not any(x in mine for x in oks)):
                    why.append("only " + ", ".join(rs["alignment"]))
        return (not why), "; ".join(why)
