"""Build Buddy's rules: what a build is, what each level gives, and whether each pick is legal.

Everything here reads the data files in data\\ (made by tools\\*.py from the game's own tables
and the Arelith wiki). No window code: the planner window (build_buddy.py) and the tests use this.
The PGCC is the final word on legality; this is a planning aid.
"""
import contextlib
import functools
import json
import re
import os
import casting as CA
import classcolours

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
ABILITIES = ("Str", "Dex", "Con", "Int", "Wis", "Cha")
MAX_LEVEL = 30
MAX_CLASSES = 3
MIN_CLASS_RUN = 3                       # a new class is taken for at least 3 levels in a row
POINT_BUY = 30
POINT_COST = {8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 6, 15: 8, 16: 10, 17: 13, 18: 16}
EPIC_LEVEL = 21          # the first epic character level
GENERAL_FEAT_LEVELS = (1,) + tuple(range(3, MAX_LEVEL + 1, 3))
# feats still in the game files that Arelith took out (wiki: Feat changes, Paladin)
ARELITH_REMOVED = {f"Great Smiting {n}": "Great Smiting stops at IV on Arelith" for n in ("V", "VI", "VII", "VIII", "IX", "X")}
ABILITY_INCREASE_LEVELS = tuple(range(4, MAX_LEVEL + 1, 4))
ABILITY_GIFTS = {"Gift of Might": "Str", "Gift of Grace": "Dex", "Gift of Endurance": "Con",
                 "Gift of Learning": "Int", "Gift of Insight": "Wis", "Gift of Confidence": "Cha"}
# Great and Legendary Ability: +1 hard each (Arelith allows only these two)
GREAT_ABILITY = ("Great ", "Legendary ")
# Skill Focus and Epic Skill Focus in Hide / Move Silently and Listen / Spot: taking one grants the other
# (wiki Feat changes page)
FREE_WITH = {f"{e}Skill Focus ({a})": f"{e}Skill Focus ({b})" for e in ("", "Epic ")
             for x, y in (("Hide", "Move Silently"), ("Listen", "Spot")) for a, b in ((x, y), (y, x))}
# Warlock Pacts give feats (each Pact's own text in the game files, "The warlock gains the ... feats", read 2026-12-24).
# Two more need something else as well: see Planner.pact_extras()
PACT_FEATS = {
    "Pact (Abyssal)": ["Darkvision"], "Greater Pact (Abyssal)": ["Devil's Sight"], "Epic Pact (Abyssal)": ["Devil's Sight"],
    "Pact (Unseelie Fey)": ["Wild Shape"], "Greater Pact (Unseelie Fey)": ["Beguiling Influence", "Wild Shape"],
    "Epic Pact (Unseelie Fey)": ["Beguiling Influence", "Wild Shape", "Woodland Stride"],
    "Pact (Night Hag)": ["Darkvision"], "Greater Pact (Night Hag)": ["Deceive Item", "Darkvision"],
    "Epic Pact (Night Hag)": ["Deceive Item", "Darkvision"],
    "Pact (Infernal)": ["Darkvision"], "Greater Pact (Infernal)": ["Devil's Sight"], "Epic Pact (Infernal)": ["Devil's Sight"],
    "Greater Pact (Star)": ["Hex", "See the Unseen"],
    "Epic Pact (Star)": ["Hex", "Hex of Acedia", "Otherworldly Whispers", "See the Unseen"],
}
# Cleric level a domain's power needs: its spell's innate level x 2 (wiki domain pages); Death: Cleric 20
DOMAIN_POWER_LEVEL = {
    "Air": 2, "Animal": 12, "Chaos": 2, "Cold": 18, "Darkness": 4, "Death": 20, "Destruction": 14, "Earth": 16, "Fire": 18,
    "Forge": 2, "Healing": 8, "Illusion": 6, "Knowledge": 6, "Luck": 8, "Magic": 10, "Mind": 6, "Moon": 6, "Ooze": 12,
    "Pestilence": 10, "Plant": 10, "Storm": 12, "Strength": 12, "Suffering": 8, "Sun": 10, "Travel": 6, "Trickery": 4,
    "Undeath": 6, "Vermin": 6, "War": 4, "Water": 12}
SKILL_CAP_CLASS = MAX_LEVEL + 3          # 33
SKILL_CAP_CROSS = (MAX_LEVEL + 3) // 2   # 16


# Award races made from a Human that lose the Human's extras once picked in game, after level 1: level 1 keeps the extra feat
# and skill points, later levels get none. PGCC (user, 2026-12-25): Firbolg, Fighter: no Quick To Master, 4 points at 2 and 3.
# Legal on the game servers too (user, 2026-12-25). (The other races made from Humans have the extras of their own: racialtypes.2da.)
HUMAN_AT_1 = {"Firbolg"}
# The race each award race is made from (wiki race pages, "Base Race"). Level 1 is picked as that race, so the PGCC lets a Firbolg with
# Dex 11 have Dodge (Dex 13), taken as a Human with 13 (user, 2026-12-25). It isn't legal: on the game servers such a character gets
# deleted (an experienced builder, through the user, the same day). So it's an error here, and the error says why.
# The Gnoll isn't here any more: Arelith update 2027-01-02 made it free, picked as itself at creation (racialtypes.2da, AwardBaseRace none).
MADE_FROM = {
    "Aquatic Elf": "Moon Elf", "Avariel": "Moon Elf", "Wild Elf": "Moon Elf", "Arctic Dwarf": "Shield Dwarf", "Derro": "Shield Dwarf",
    "Wild Dwarf": "Shield Dwarf", "Forest Gnome": "Rock Gnome", "Ghostwise Halfling": "Lightfoot Halfling", "Fey": "Lightfoot Halfling",
    "Imp": "Lightfoot Halfling", "Gith": "Half-Elf", "Gloaming": "Half-Elf", "Green Hag": "Half-Elf",
    "Kenku": "Half-Elf", "Minotaur": "Half-Orc", "Ogre": "Half-Orc", "Troglodyte": "Half-Orc",
    "Grodd Goblin": "Goblin", "Snow Goblin": "Goblin", "Firbolg": "Human", "Shadovar": "Human", "Deep Imaskari": "Human",
    **{f"{x} Half-Giant": "Human" for x in ("Cloud", "Fire", "Frost", "Stone", "Storm")}}


def mod(score):
    return (score - 10) // 2


def _load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


# the wiki Gifts page's "Bloodline of ..." Minor Gifts: the race Bloodlines (see RACE_BLOODLINES)
BLOODLINE_GIFTS = {"Bloodline of the Magi": "Pact", "Bloodline of the Moon Seer": "Moon-Seer",
                   "Bloodline of the Priest": "Priest", "Bloodline of the Sage": "Sage",
                   "Bloodline of the Shaman": "Shaman"}
# Arelith has no plain Dwarf, Elf, Gnome or Halfling: a sheet that says one means this subrace (the user, 2026-12-18)
PLAIN_RACES = {"Dwarf": "Shield Dwarf", "Elf": "Moon Elf", "Gnome": "Rock Gnome", "Halfling": "Lightfoot Halfling"}

ALIGNMENTS = ("LG", "NG", "CG", "LN", "TN", "CN", "LE", "NE", "CE")
ALIGNMENT_NAMES = {"LG": "Lawful Good", "NG": "Neutral Good", "CG": "Chaotic Good", "LN": "Lawful Neutral",
                   "TN": "True Neutral", "CN": "Chaotic Neutral", "LE": "Lawful Evil", "NE": "Neutral Evil",
                   "CE": "Chaotic Evil"}
# classes.2da AlignRestrict bits (on the axes AlignRstrctType names: 1 law/chaos, 2 good/evil)
_ALIGN_BIT = {"L": 0x02, "C": 0x04, "N": 0x01, "G": 0x08, "E": 0x10}
WIZARD_SCHOOLS = ("General", "Abjuration", "Conjuration", "Divination", "Enchantment", "Evocation", "Illusion",
                  "Necromancy", "Transmutation")
# religious classes (the wiki's piety list): deity rules apply to these
DIVINE_CLASSES = ("Cleric", "Paladin", "Favored Soul", "Shaman", "Blackguard", "Liberator", "Divine Champion", "Druid")
HERESIES = ("Risen Sun", "Three-Faced Sun", "Dark Moon", "Cult of Shared Suffering", "Harlot's Coin", "Freth Faith")
# which pantheons a race may follow (deity "Race" fields name a race of the pantheon)
RACE_FAMILY = {
    "elf": ("Elf", "Moon Elf", "Sun Elf", "Wood Elf", "Wild Elf", "Aquatic Elf", "Avariel"),
    "dwarf": ("Dwarf", "Shield Dwarf", "Gold Dwarf", "Wild Dwarf", "Arctic Dwarf"),
    "gnome": ("Gnome", "Rock Gnome", "Forest Gnome"),
    "halfling": ("Halfling", "Lightfoot Halfling", "Ghostwise Halfling", "Strongheart Halfling"),
    "human": ("Human", "Deep Imaskari"),
    "orc": ("Orc", "Half-Orc", "Orog"),
}
TWO_PANTHEONS = {"Half-Orc": ("orc", "human"), "Half-Elf": ("human", "elf"), "Lightfoot Halfling": ("halfling", "elf"),
                 "Strongheart Halfling": ("halfling", "dwarf"),
                 "Fey": ("elf",)}            # wiki Category:Race: "Can worship elf deities as patrons"


def alignment_allowed(k, align):
    """May a character of alignment `align` ("LG"...) take class `k` (classes.json row)?"""
    if not align:
        return True
    try:
        mask, kind = int(k.get("align_restrict") or "0", 16), int(k.get("align_type") or "0", 16)
    except ValueError:
        return True
    if not mask or not kind:
        return True
    lc, ge = ("N" if align[0] == "T" else align[0]), align[1]
    hit = ((kind & 1) and (_ALIGN_BIT[lc] & mask)) or ((kind & 2) and (_ALIGN_BIT[ge] & mask))
    return bool(hit) if k.get("align_invert") else not hit


# a race's Bloodline choices (picked at character creation): ability changes on top of the race's own, and extra ECL
# (wiki Category:Race tables, "Other: Bloodline ...", read 2026-12-09). Gith pick -yanki or -zerai (Subrace table).
def _bl(ecl=0, **ab):
    return {"abilities": ab, "ecl": ecl}


RACE_BLOODLINES = {
    "Firbolg": {"Moon-Seer": _bl(1, Str=-2, Wis=2)},
    "Cloud Half-Giant": {"Fog": _bl(1, Dex=2, Cha=-2)},
    "Fire Half-Giant": {"Priest": _bl(1, Wis=2, Str=-2), "Fire Praetor": _bl(1, Cha=4, Wis=2, Str=-2, Dex=-2)},
    "Frost Half-Giant": {"Shaman": _bl(1, Wis=2, Con=-2), "Frost Skald": _bl(1, Cha=4, Dex=-2, Con=-2)},
    "Stone Half-Giant": {"Stone Augur": _bl(1, Con=-2, Wis=2)},
    "Storm Half-Giant": {"Sage": _bl(1, Wis=2, Cha=-2)},
    "Bugbear": {"Skirmisher": _bl(Dex=2, Con=-2)},
    "Grodd Goblin": {"Adept": _bl(Wis=2, Int=-2)},
    "Snow Goblin": {"Warlord": _bl(Cha=2, Con=-2)},
    "Orog": {"Pact": _bl(Cha=2, Str=-2), "Seer": _bl(Int=2, Wis=6, Str=-2, Dex=-2, Con=-2)},
    "Ogre": {"Pact": _bl(1, Cha=6, Str=-4, Dex=-2)},
    "Minotaur": {"Mystic": _bl(1, Wis=4, Str=-2, Dex=-2)},
    "Gith": {"Githyanki": _bl(Str=2), "Githzerai": _bl(Wis=2)},
}
RACE_MUST_CHOOSE = {"Gith": "Githyanki or Githzerai"}       # no "none" for these


# what each Cleric Path grants by Cleric level (wiki Cleric page and the game's feat texts, 2026-11-26)
PATH_GRANTS = {
    "Path of the Cleric": {},
    "Path of the Cloistered": {3: ["Scribe Scroll"], 6: ["Spell Penetration"], 18: ["Greater Spell Penetration"]},
    "Path of the Warpriest": {3: ["Divine Smite"], 6: ["Combat Casting"], 18: ["Improved Combat Casting"],
                              21: ["Divine Synergy"]},
    "Path of the Seeker": {12: ["Uncanny Dodge I"]},
    "Path of the Evangelist": {6: ["Bard Song", "Curse Song"], 20: ["Inspiring Minstrel"]},
    "Path of the Healer": {23: ["Respite"]},
    "Path of the Defiler": {},
}
# Seeker: 2/3 of Cleric (+ Favored Soul) levels count towards these class feats, once you have a level of the class (wiki
# Cleric page, 2026-12-24: 3 Swashbuckler + 9 Seeker or 4 + 6 for Panache, 3 + 12 Luck of Heroes, 3 + 21 Slippery Mind)
SEEKER_CLASS_FEATS = {"Swashbuckler": {8: "Panache!", 11: "Luck of Heroes", 17: "Slippery Mind"},
                      "Rogue": {3: "Uncanny Dodge I", 6: "Uncanny Dodge II", 11: "Uncanny Dodge III",
                                14: "Uncanny Dodge IV", 17: "Uncanny Dodge V", 20: "Uncanny Dodge VI+"}}
SEEKER_SKILLS = {"Spot": 2, "Hide": 2, "Move Silently": 2, "Open Lock": 4, "Disable Trap": 4, "Search": 4}


# Dragon Disciple (wiki page): hard ability increases by class level, hit die by class level, natural AC
RDD_ABILITIES = {2: {"Str": 2}, 4: {"Str": 2}, 7: {"Con": 2}, 9: {"Int": 2}, 10: {"Str": 4, "Cha": 2}}


# the 10 bloodlines (wiki Dragon Disciple page): breath element and the immunity at 10 (Sythoril, silver: immune
# to cold in game though no "Immunity to Cold" feat shows - it's a hidden effect)
RDD_BLOODLINES = {"Gold": "Fire", "Silver": "Cold", "Bronze": "Electrical", "Copper": "Acid", "Brass": "Fire",
                  "Red": "Fire", "Blue": "Electrical", "Green": "Acid", "Black": "Acid", "White": "Cold"}


def rdd_hit_die(n):
    return 6 if n <= 3 else 8 if n <= 5 else 10 if n <= 10 else 12


def rdd_natural_ac(n):
    return sum(1 for x in (1, 5, 8, 10, 15, 20) if n >= x)


# Paladin Oaths (wiki Paladin page): what each tier gives, by Paladin + Harper Priest + Harper Paragon levels (6 = with
# the Oath; Greater at 16, Epic at 26). (feat, needed feat) pairs are given only with the needed feat.
OATH_GRANTS = {
    "Oath of Inquisition": {6: ["Improved Turning"],
                            16: ["Greater Oath of Inquisition", "Planar Turning",
                                 ("Greater Spell Focus (Abjuration)", "Spell Focus (Abjuration)")],
                            26: ["Epic Oath of Inquisition"]},
    "Oath of Perseverance": {16: ["Greater Oath of Perseverance", ("Divine Might", "Divine Shield"),
                                  ("Divine Shield", "Divine Might")],
                             26: ["Epic Oath of Perseverance", "Inspire Courage"]},
    "Oath of Reckoning": {6: ["Heroic Shield"], 16: ["Greater Oath of Reckoning", ("Divine Shield", "Power Attack")],
                          26: ["Epic Oath of Reckoning"]},
    "Oath of Vengeance": {6: ["Extra Smiting"],
                          16: ["Greater Oath of Vengeance", "Great Smiting I", ("Divine Might", "Power Attack")],
                          26: ["Epic Oath of Vengeance"]},
    "Oath of the Ancients": {6: ["Woodland Stride"], 16: ["Greater Oath of the Ancients", ("Improved Expertise", "Expertise")],
                             26: ["Epic Oath of the Ancients", "Nature Sense"]},
}
OATH_CLASSES = ("Paladin", "Harper Priest", "Harper Paragon")

# Ranger Paths (the Great Ranger Migration news post, 2026-11-05): feats by Ranger level
RANGER_PATH_GRANTS = {
    "Ranger Path: Marksman": {2: ["Rapid Shot", "Rapid Reload", "Point Blank Shot"], 9: ["Called Shot"],
                              21: ["Manyshot"]},         # PGCC (user, 2026-12-25): in a Ranger 28 Marksman's feat list
    "Ranger Path: Skirmisher": {2: ["Dual-Wield"], 9: ["Improved Two-Weapon Fighting"], 16: ["Greater Two-Weapon Fighting"],
                                28: ["Dual Wield Mastery"]},
    "Ranger Path: Highlander": {2: ["Power Attack"], 9: ["Improved Power Attack"]},
    "Ranger Path: Warden": {9: ["Alertness"]},
}

# Spellsword paths (wiki Spellsword page): feats by Spellsword level (12 = with the path)
SPELLSWORD_PATH_GRANTS = {
    "Path of the Abjurant Champion": {14: ["Automatic Still Spell I"], 21: ["Automatic Still Spell II"],
                                      28: ["Epic Spell Focus (Abjuration)"]},
    "Path of the Arcane Marauder": {21: ["Power Attack"]},       # + Weapon Specialization 14, Epic WS 28 (its weapon)
    "Path of the Bladesinger": {12: ["Deflect Arrows"], 14: ["Automatic Quicken Spell I"], 21: ["Automatic Quicken Spell II"],
                                28: ["Ki Critical", "Weapon of Choice (longsword)", "Weapon of Choice (rapier)"]},
}

# Vigilante Causes (wiki Vigilante page; the Cause feats' own text agrees): feats by Vigilante level (3 = with the Cause)
VIGILANTE_CAUSE_GRANTS = {
    "Cause of Vigilance": {3: ["Ki Barrier", "Zen Archery"], 5: ["Method: Signature Weapon"], 8: ["Still Mind"],
                           12: ["Slippery Mind"], 15: ["Improved Method: Signature Weapon Mastery"], 18: ["Keen Sense"]},
    "Cause of Freedom": {3: ["Evasion", "Uncanny Dodge I"], 5: ["Method: Gruesome Technique", "Use Poison"],
                         8: ["Uncanny Dodge II"], 10: ["Improved Evasion"], 13: ["Uncanny Dodge III"], 16: ["Defensive Roll"],
                         19: ["Uncanny Dodge IV"]},
    "Cause of Vindication": {3: ["Use Poison"], 5: ["Method: Skirmish Maneuver"], 12: ["Improved Method: Guerilla Warfare"],
                             15: ["Crippling Strike"]},
}

# Monk discipline tiers need Monk levels (wiki Monk page; scripted - the game data only has "needs the tier before"):
# Novice 2, Practitioner 7, Adept 13, Master 21, Ascension 25 (user, 2026-11-28: Body (Practitioner) was offered at Monk 2)
MONK_TIER_LEVEL = {"Novice": 2, "Practitioner": 7, "Adept": 13, "Master": 21}


def monk_tier_level(name):
    m = re.fullmatch(r"Discipline: \w+ \((\w+)\)", name)
    if m and m.group(1) in MONK_TIER_LEVEL:
        return MONK_TIER_LEVEL[m.group(1)]
    return 25 if name.startswith("Ascension of Discipline") else None


def feat_requires(d, f):
    """A feat's requirements, with the scripted ones the game data leaves out (Monk discipline levels)."""
    req = f["requires"]
    lv = monk_tier_level(f["name"])
    if lv and not req.get("level") and "Monk" in d.class_by_name:
        req = dict(req, level=lv, level_class=d.class_by_name["Monk"]["id"])
    return req


# Harbinger Curse Empowerments (Rumors of War feats, wiki Harbinger page): feats they give, by Harbinger level
# (0 = when taken)
HARB_GRANTS = {
    "Eldritch Patronage": {21: ["Improved Combat Casting"]},
    "Lurker in Darkness": {0: ["Uncanny Dodge I", "Trackless Step"], 21: ["Uncanny Dodge II", "Method: Hidden Persona"]},
    "Divine Patronage": {0: ["Turn Undead"], 26: ["Dark Blessing"]},
    "Eternal Hunter": {0: ["Fearless +4"], 21: ["Keen Sense"]},
    "Knight of Dragon Down": {0: ["Mounted Combat"]},
    "Herald of the Grave": {0: ["Skill Focus (Perform)"], 21: ["Extra Music"]},
    "Mortality Undone": {23: ["Epic Toughness I"], 28: ["Epic Toughness II"]},
    "Elusive Shadow": {0: ["Mobility"]},                     # the feat's own text in the game
    "Cursed Armaments": {0: ["Armor Proficiency (heavy)", "Weapon Proficiency (exotic)"]},
    "Misfortune Favor (Epic)": {0: ["Evasion"]},
}


def race_family(race_name):
    for fam, names in RACE_FAMILY.items():
        if race_name in names:
            return fam
    return None


SKILL_SHORT = {"Sleight-of-hand": "SoH", "Move Silently": "MS"}
GIFT_SHORT = {  # gifts whose effect isn't a plain number
    "Gift of Wealth": "gold over time",
    "Gift of Tongues": "4000 language points",
    "Gift of Hardiness": "5% elemental immunity",
    "Gift of Darkness": "Darkness 1/day",
    "Gift of Hiding": "Invisibility",
    "Gift of Light": "Light 1/day",
    "Gift of Craftsmanship": "+10 crafting points",
    "Gift of Devotion": "faith perks",
    "Gift of Greenfingers": "tend plants",
}


def gift_short(g):
    """'+2 Str', '+4 Hide, +4 MS', '-2 Str, +2 Wis'... for showing beside a gift's name."""
    if g["name"] in GIFT_SHORT:
        return GIFT_SHORT[g["name"]]
    parts = [f"{v:+d} {k}" for k, v in g.get("abilities", {}).items()]
    parts += [f"{v:+d} {SKILL_SHORT.get(k, k)}" for k, v in g.get("skills", {}).items()]
    parts += [f"{v:+d} all saves" for k, v in g.get("saves", {}).items()]
    return ", ".join(parts)


def domain_short(x):
    """What a Cleric domain gives, in a few bits. The wiki lists some twice ("+3 Climb +3 Sail", then "+3 Climb")."""
    gives = []
    for a in x["abilities"]:
        if a not in ("Skill Bonus", "None") and not any(a in b for b in gives):
            gives.append(a)
    return gives[:2] + x["power"][:1]


class GameData:
    """All the tables a build is checked against, loaded once."""

    def __init__(self):
        self.scripted = {}                  # Planner.scripted_grants()'s answers: they only depend on the data
        self.skill_parse = {}               # the same for Numbers._parse_skill_bonus()
        c = _load("classes.json")
        self.classes = {k["id"]: k for k in c["classes"]}
        self.class_by_name = {k["name"]: k for k in c["classes"]}
        f = _load("feats.json")
        self.feats = {x["id"]: x for x in f["feats"]}
        self.feat_by_name = {}
        for x in f["feats"]:
            self.feat_by_name.setdefault(x["name"], x)
        # Race stand-ins: "Ambidexterity (Half-Orc)" is a character-creation placeholder that the game
        # swaps for the real Ambidexterity when you leave the entry area ("satisfies feat
        # requirements as if it were the Ambidexterity feat"). Treat it as the real feat.
        self.stand_in = {}
        for x in f["feats"]:
            if "as if it were" in x["description"] and " (" in x["name"]:
                real = self.feat_by_name.get(x["name"].split(" (")[0])
                if real:
                    self.stand_in[x["id"]] = real["id"]
        sk = _load("skills.json")["skills"]
        self.skills = {s["id"]: s for s in sk if not s.get("hidden")}
        self.skill_by_name = {s["name"]: s for s in self.skills.values()}
        rf = _load("race_feats.json")["races"]
        self.races = {r["id"]: r for r in rf}
        self.race_by_name = {r["name"]: r for r in rf}
        # the races a character can be: Arelith has no plain Dwarf / Elf / Gnome / Halfling, only their subraces (the
        # user, 2026-12-18); the plain ones stay in the data as base races
        self.playable_race_names = sorted(n for n in self.race_by_name if n not in PLAIN_RACES)
        try:
            self.gifts = _load(os.path.join("wiki", "gifts.json"))
            # the wiki Gifts page lists the Bloodlines as Minor Gifts, but they're picked under Race and don't use a
            # Gift: PGCC test 2026-12-18 (the user), a Moon-Seer Firbolg could still take its 1 Minor Gift
            self.gifts["gifts"] = [g for g in self.gifts.get("gifts", []) if g["name"] not in BLOODLINE_GIFTS]
        except OSError:
            self.gifts = {}
        try:
            self.templates = _load(os.path.join("wiki", "race_templates.json"))
        except OSError:
            self.templates = {"templates": {}, "planetouched_bases": []}
        try:
            self.race_traits = _load(os.path.join("wiki", "race_traits.json"))["races"]
        except OSError:
            self.race_traits = {}
        try:
            self.auto = _load(os.path.join("wiki", "auto_granted.json"))
        except OSError:
            self.auto = {}
        try:
            self.deities = {x["Name"]: x for x in _load(os.path.join("wiki", "arelith_deities.json"))["deities"]}
            self.deity_rules = _load(os.path.join("wiki", "deity_rules.json"))
        except OSError:
            self.deities, self.deity_rules = {}, {}
        try:
            self.race_rules = _load(os.path.join("wiki", "race_rules.json"))["races"]
        except OSError:
            self.race_rules = {}
        try:
            self.domains = {x["name"]: x for x in _load(os.path.join("wiki", "domains.json"))["domains"]}
        except OSError:
            self.domains = {}
        try:
            self.spells = _load("spells.json")             # see spells.py
        except OSError:
            self.spells = {}
        self.spell_by_name = {s["name"]: s for s in self.spells.get("spells", [])}
        # class feat lists by feat id: {class id: (how, level)}
        # A class-table entry at level 99 is how Arelith marks a feat its scripts hand out
        # (Possess Creature, Player Tools, domain powers...): never a pick, so kept apart.
        self.feat_classes, self.script_granted = {}, {}
        for k in self.classes.values():
            for x in k["feats"]:
                if (x["level"] or 0) >= 99:
                    self.script_granted.setdefault(x["id"], []).append(k["id"])
                    continue
                self.feat_classes.setdefault(x["id"], {})[k["id"]] = (x["how"], x["level"])

    def class_list(self):
        return sorted(self.classes.values(), key=lambda k: k["name"])

    def feat_name(self, fid):
        f = self.feats.get(fid)
        return f["name"] if f else f"feat {fid}"


class Build:
    """A build as saved in a .json file."""

    def __init__(self):
        self.name = "New build"
        self.race = None                    # race id (racialtypes row)
        self.gifts = []                     # gift names
        self.base = {a: 8 for a in ABILITIES}   # point-buy scores, before race and gifts
        self.levels = [{"class": None, "increase": None, "feats": {}} for _ in range(MAX_LEVEL)]
        self.skills = {}                    # skill name -> ranks at level 30
        self.notes = ""
        self.alignment = None               # "LG" ... "CE" ("TN" = true neutral)
        self.deity = None                   # deity name
        self.domains = []                   # Cleric domains (2)
        self.school = None                  # Wizard school
        self.spells_known = {}              # class -> {"spell level": [spell names, in the order they're learned]}
        self.status = "Free"                # Free / Slave / Outcast (slaves: Fort +1, Will -1)
        self.gear = {}                      # slot -> {"name", "base", "text"} (see gear.py)
        self.gear_sets = {}                 # other gear kept with the build: name -> a whole self.gear
        self.buffs = {}                     # {"active": [buff names], "cl": caster level, "potions": {abil: n}}
        self.overrides = {}                 # the user's corrections, e.g. {"mount": "Destrier"}
        self.class_colours = {}             # class name -> "#rrggbb", the ones picked by hand (see classcolours.py)

    def clear_levels(self, first, last):
        """Empty these levels: class, feats and ability increase."""
        for lv in range(first, last + 1):
            self.levels[lv - 1] = {"class": None, "increase": None, "feats": {}}

    def last_filled(self):
        """The last level with anything in it, also past an empty one (Planner.last_level() stops there)."""
        return max((i for i, x in enumerate(self.levels, 1) if x["class"] is not None or x["feats"] or x.get("increase")), default=0)

    def to_json(self):
        return {"format": "Build Buddy build", "version": 1, "name": self.name, "race": self.race,
                "gifts": self.gifts, "base_abilities": self.base, "levels": self.levels,
                "skills": self.skills, "notes": self.notes, "alignment": self.alignment, "deity": self.deity,
                "domains": self.domains, "school": self.school, "spells_known": self.spells_known,
                "status": self.status,
                "gear": self.gear, "buffs": self.buffs, "overrides": self.overrides,
                **({"gear_sets": self.gear_sets} if self.gear_sets else {}),
                **({"class_colours": self.class_colours} if self.class_colours else {})}

    @classmethod
    def from_json(cls, d):
        b = cls()
        b.name = d.get("name", b.name)
        b.race = d.get("race")
        b.gifts = list(d.get("gifts", []))
        b.base.update(d.get("base_abilities", {}))
        for i, lv in enumerate(d.get("levels", [])[:MAX_LEVEL]):
            b.levels[i] = {"class": lv.get("class"), "increase": lv.get("increase"),
                           "feats": {k: v for k, v in (lv.get("feats") or {}).items() if v is not None}}
        b.skills = {k: int(v) for k, v in (d.get("skills") or {}).items() if v}
        b.notes = d.get("notes", "")
        b.alignment = d.get("alignment")
        b.deity = d.get("deity")
        b.domains = list(d.get("domains") or [])
        b.school = d.get("school")
        b.spells_known = {c: {str(k): list(v) for k, v in (per or {}).items() if v}
                          for c, per in (d.get("spells_known") or {}).items()}
        b.status = d.get("status") or "Free"
        b.gear = dict(d.get("gear") or {})
        b.gear_sets = {k: dict(v or {}) for k, v in (d.get("gear_sets") or {}).items()}
        b.buffs = dict(d.get("buffs") or {})
        b.overrides = dict(d.get("overrides") or {})
        b.class_colours = classcolours.clean(d.get("class_colours"))
        # a Bloodline saved as a Gift (Build Buddy 1.5 and older offered both): it's the race's Bloodline
        for g in [g for g in b.gifts if g in BLOODLINE_GIFTS]:
            b.gifts.remove(g)
            b.overrides.setdefault("bloodline", BLOODLINE_GIFTS[g])
        return b


class Problem:
    """Something wrong (error) or worth a look (warning / info) with a build."""

    def __init__(self, level, kind, text, where=None):
        self.level, self.kind, self.text, self.where = level, kind, text, where

    def __repr__(self):
        return f"{self.kind} L{self.level}: {self.text}"


# where a problem is put right, when that isn't on a level: Problem.where -> the part of the window
FIX_AT = {**dict.fromkeys(("race", "abilities", "alignment", "deity", "domains", "school", "gifts", "status"), "character"),
          "skills": "skills", "gear": "gear"}
PROBLEM_ORDER = {"error": 0, "warning": 1, "info": 2}


def problem_list(problems):
    """Problems as the windows list them: the worst first, and what's still to pick in one line each, so a new build
    isn't a wall of warnings (user, 2026-12-27)."""
    out, feats, ups = [], [], []
    for x in problems:
        (feats if x.text.startswith("Empty ") and x.text.endswith(" feat slot.") else
         ups if x.where == "increase" else out).append(x)
    for picks, one, many in ((feats, "feat", "feats"), (ups, "ability increase", "ability increases")):
        if picks:
            at = sorted({x.level for x in picks})
            out.append(Problem(at[0], "warning", f"{len(picks)} {one if len(picks) == 1 else many} still to pick: level"
                               f"{'s' if len(at) > 1 else ''} {', '.join(map(str, at[:6]))}{'...' if len(at) > 6 else ''}",
                               picks[0].where))
    return sorted(out, key=lambda x: (PROBLEM_ORDER[x.kind], x.level))


def next_step(planner, problems):
    """The one thing to do next, for new players (the "Next" line): {"kind", "text", "level", "where", "more"}. kind is
    "error" (against the rules), "step" (still to pick), "look" (all filled in, but worth checking) or "done"; where says
    what to open (a Problem's where, a feat slot's key, "class", "skills"...); more counts the steps after this one."""
    p, b, d, last, steps = planner, planner.b, planner.d, planner.last_level(), []

    def add(rank, text, level=1, where=None, kind="step"):
        steps.append((rank, level, {"kind": kind, "text": text, "level": level, "where": where}))
    for x in problems:
        on_level = x.where not in FIX_AT and x.where != "spells"
        if p.race() is None and x.where == "race" and x.kind == "error":
            add(0, "Pick your race", where="race")
        elif x.kind == "error":
            add(1, (f"Level {x.level}: " if on_level else "") + x.text.rstrip("."), x.level, x.where, "error")
        elif x.where == "abilities":
            left = POINT_BUY - p.point_buy_used()
            add(3, f"Spend your ability points: {left} left", where="abilities")
        elif x.where in ("alignment", "deity", "domains", "school") and x.text.startswith("Pick "):
            add(4, x.text.rstrip("."), where=x.where)
        elif x.where == "increase":
            add(6, f"Pick an ability to raise at level {x.level}", x.level, "increase")
        elif x.text.startswith("Empty ") and x.text.endswith(" feat slot."):
            kind, cid = next((k, c) for key, k, c in p.slots_at(x.level) if key == x.where)
            what = "your race's bonus feat" if x.where.startswith("race") else \
                f"a {d.classes[cid]['name']} bonus feat" if kind == "bonus" and cid is not None else "a feat"
            add(6, f"Pick {what} at level {x.level}", x.level, x.where)
        elif x.where == "class" and x.kind == "warning" and x.level > last:
            add(6, x.text.rstrip("."), x.level, "class")
        elif x.where == "spells" and x.kind == "info":
            add(9, x.text.rstrip("."), x.level, "spells")
        elif x.kind == "warning":
            add(10, x.text.rstrip("."), x.level, x.where, "look")
    if p.race() is not None and sum(p.gift_allowance() or ()) and not b.gifts:
        add(5, "Pick your Gifts", where="gifts")
    if not any(s[2]["where"] == "class" and s[1] == last + 1 for s in steps) and last < MAX_LEVEL:
        add(7 if last else 2, f"Pick a class for level {last + 1}", last + 1, "class")
    left = p.skill_points_total() - p.skill_cost() if last else 0
    if left > 0:
        add(8, f"Spend your skill points: {left} left", where="skills")
    if not steps:
        return {"kind": "done", "text": "Your build is complete", "level": 1, "where": None, "more": 0}
    steps.sort(key=lambda s: s[:2])
    return {**steps[0][2], "more": sum(s[2]["kind"] != "look" for s in steps[1:]) if last else 0}


def fix_may_help(problems):
    """Whether "Find me a legal fix" has something to try: it moves feats and skill points, so not for a missing race."""
    return any(x.kind == "error" and FIX_AT.get(x.where) != "character" for x in problems)


def _kept(fn):
    """Inside Planner.still(), an answer is worked out once and kept. Callers get their own copy, so they can change it."""
    name = fn.__name__

    @functools.wraps(fn)
    def ask(self, *args, **kw):
        if self._answers is None or kw:
            return fn(self, *args, **kw)
        key = (name, args, self._in_warpriest, self._in_oath)
        if key not in self._answers:
            self._answers[key] = fn(self, *args)
        out = self._answers[key]
        return out.copy() if isinstance(out, (list, dict, set)) else out
    return ask


class Planner:
    """Works out everything a build gives, level by level, and what's wrong with it."""

    def __init__(self, data, build):
        self.d, self.b = data, build
        self._answers = None                     # see still()
        self._in_warpriest = self._in_oath = False

    @contextlib.contextmanager
    def still(self):
        """While the build's race, abilities, levels, feats and choices don't change: the answers everything asks for again
        and again (classes, owned feats, abilities) are kept. "What could raise this?" tries hundreds of changes, so
        this makes it many times faster. Never change the build inside it (gear, skills and buffs are fine)."""
        if self._answers is not None:
            yield
            return
        self._answers = {}
        try:
            yield
        finally:
            self._answers = None

    # ------------------------------------------------------------ levels and classes
    @_kept
    def classes_up_to(self, level):
        """{class id: class levels} after character level `level`."""
        out = {}
        for lv in self.b.levels[:level]:
            if lv["class"] is not None:
                out[lv["class"]] = out.get(lv["class"], 0) + 1
        return out

    def class_colours(self):
        """{class name: "#rrggbb"} for the build's classes, in the order they're taken (classcolours.py)."""
        return classcolours.colours([self.d.classes[c]["name"] for c in self.classes_up_to(MAX_LEVEL)], self.b.class_colours)

    @_kept
    def class_level_at(self, level):
        """(class id, its class level) of character level `level` (1-based)."""
        cid = self.b.levels[level - 1]["class"]
        if cid is None:
            return None, 0
        return cid, self.classes_up_to(level)[cid]

    @_kept
    def last_level(self):
        n = 0
        for i, lv in enumerate(self.b.levels):
            if lv["class"] is None:
                break
            n = i + 1
        return n

    def run_breaks(self):
        """[(first level, class id, levels in a row)] for each class first taken but followed by another
        class before 3 levels in a row."""
        out, seen, last = [], set(), self.last_level()
        for lv in range(1, last + 1):
            cid = self.b.levels[lv - 1]["class"]
            if cid in seen:
                continue
            seen.add(cid)
            run = 0
            while lv + run <= last and self.b.levels[lv + run - 1]["class"] == cid and run < MIN_CLASS_RUN:
                run += 1
            if run < MIN_CLASS_RUN and lv + run <= last:
                out.append((lv, cid, run))
        return out

    def bab(self, level):
        """Base attack bonus at character level `level`: the class tables for the first 20
        levels, then +1 per 2 levels after 20 (Arelith, confirmed in the PGCC)."""
        total = 0
        for cid, n in self.classes_up_to(min(level, 20)).items():
            t = self.d.classes[cid]["bab"]
            total += t[n - 1] if n <= len(t) else 0
        if level > 20:
            total += (level - 19) // 2
        return total

    def base_saves(self, level):
        f = r = w = 0
        for cid, n in self.classes_up_to(min(level, 20)).items():
            t = self.d.classes[cid]["saves"]
            if n <= len(t):
                f, r, w = f + t[n - 1][0], r + t[n - 1][1], w + t[n - 1][2]
        if level > 20:       # epic: +1 to all saves at 22, 24 ... 30 (user's PGCC sheet at 25: +2, not +3)
            e = (level - 20) // 2
            f, r, w = f + e, r + e, w + e
        return f, r, w

    # ------------------------------------------------------------ abilities
    def race(self):
        return self.d.races.get(self.b.race)

    def point_buy_used(self):
        return sum(POINT_COST.get(v, 99) for v in self.b.base.values())

    def bloodline_name(self):
        """The race's Bloodline the build took ("Pact", "Moon-Seer", "Githyanki"...), or None."""
        r = self.race()
        ov = getattr(self.b, "overrides", None) or {}
        name = ov.get("bloodline") or ("Pact" if ov.get("bloodline_pact") else None)    # 1.3.1 dev builds: a tick
        return name if r and name in RACE_BLOODLINES.get(r["name"], {}) else None

    def bloodline(self):
        """The Bloodline's {"abilities": ..., "ecl": ...}, or None."""
        name = self.bloodline_name()
        return RACE_BLOODLINES[self.race()["name"]][name] if name else None

    @_kept
    def made_from(self):
        """The race the character is at level 1, before an award race or subrace is picked in game; None if it's the same."""
        r = self.race()
        if self.template():
            return r
        return self.d.race_by_name.get(MADE_FROM.get((r or {}).get("name")))

    def race_abilities(self):
        """The race's ability changes, its Bloodline Pact and award subrace (Rakshasa...) included."""
        r = self.race()
        out = {a: (r["abilities"].get(a, 0) if r else 0) for a in ABILITIES}
        for a, v in (self.bloodline() or {}).get("abilities", {}).items():
            out[a] += v
        for a, v in ((self.template() or (None, {}))[1].get("abilities") or {}).items():
            out[a] += v
        return out

    # ---- award subraces on a base race: Aasimar, Tiefling, Genasi, Rakshasa... (data/wiki/race_templates.json)
    def template_bases(self, name):
        """The base races an award subrace can be made from."""
        t = self.d.templates["templates"].get(name) or {}
        return t.get("bases") or self.d.templates.get("planetouched_bases", [])

    def race_traits(self):
        """[data] of what the race itself gives beyond its feats: resistances, spell resistance... (data/wiki/
        race_traits.json), its Bloodline's part (Githyanki, Githzerai) included."""
        t = self.d.race_traits.get((self.race() or {}).get("name"))
        if not t:
            return []
        bl = (t.get("bloodlines") or {}).get(self.bloodline_name())
        return [t] + ([bl] if bl else [])

    def race_award(self):
        """"Minor Award (40,000 points)" if the race needs an award, else None (an award subrace says its own)."""
        t = self.template()
        return t[1].get("award") if t else next((x["award"] for x in self.race_traits() if x.get("award")), None)

    def template(self):
        """(name, data) of the build's award subrace, or None."""
        name = (getattr(self.b, "overrides", None) or {}).get("template")
        t = self.d.templates["templates"].get(name) if name else None
        return (name, t) if t else None

    def heritage(self):
        """(name, data) of an Aasimar's or Tiefling's Heritage, or None."""
        t = self.template()
        h = (getattr(self.b, "overrides", None) or {}).get("heritage")
        if t and h in (t[1].get("heritages") or {}):
            return h, t[1]["heritages"][h]
        return None

    def race_label(self):
        """The race as players say it: "Aasimar (Human, Aasimon Heritage)", "Moon Elf"."""
        r = self.race()
        if not r:
            return ""
        t, h = self.template(), self.heritage()
        if not t:
            return r["name"]
        return f"{t[0]} ({r['name']}" + (f", {h[0]} Heritage" if h else "") + ")"

    @_kept
    def start_abilities(self):
        """Scores at level 1: point buy + race (and its Bloodline Pact) + ability Gifts (hard)."""
        out = dict(self.b.base)
        race = self.race_abilities()
        for a in ABILITIES:
            out[a] += race[a]
        for g in self.b.gifts:
            if g in ABILITY_GIFTS:
                out[ABILITY_GIFTS[g]] += 2
        return out

    @_kept
    def abilities(self, level):
        """Hard scores at character level `level` (increases and Great/Legendary Ability
        taken up to and including that level)."""
        out = self.start_abilities()
        totem = (getattr(self.b, "overrides", None) or {}).get("totem")
        if totem and self.classes_up_to(MAX_LEVEL).get(self.d.class_by_name.get("Druid", {}).get("id")):
            import shapes                       # Totem Druid: -4 Str / Dex / Con, the totem's mental boons (hard)
            for a, v in list(shapes.TOTEM_LOSS.items()) + list(shapes.TOTEMS[totem].get("hard", {}).items()):
                out[a] += v
        dd = self.classes_up_to(level).get(self.d.class_by_name.get("Dragon Disciple", {}).get("id"), 0)
        for at, gains in RDD_ABILITIES.items():        # Dragon Disciple's hard ability increases (wiki table)
            if dd >= at:
                for a, v in gains.items():
                    out[a] += v
        for i, lv in enumerate(self.b.levels[:level]):
            if lv.get("increase") in out and (i + 1) in ABILITY_INCREASE_LEVELS:
                out[lv["increase"]] += 1
            for fid in lv["feats"].values():
                n = self.d.feat_name(fid)
                for p in GREAT_ABILITY:
                    if n.startswith(p):
                        a = n[len(p):][:3].title()
                        if a in out:
                            out[a] += 1
        return out

    # ------------------------------------------------------------ feats
    def _warpriest_specializations(self, level):
        """Warpriest: a real Weapon Specialization for every Weapon Focus once Cleric (+ Favored Soul) reaches 12 -
        the ones you have then (wiki Cleric page), and each one taken later, at any class's level (PGCC, user
        2026-12-09). Real feats, so Epic Weapon Specialization can follow."""
        if self.cleric_path(level) != "Path of the Warpriest":
            return []
        ids = [self.d.class_by_name[k]["id"] for k in ("Cleric", "Favored Soul") if k in self.d.class_by_name]
        eff = sum(self.classes_up_to(level).get(i, 0) for i in ids)
        before = sum(self.classes_up_to(level - 1).get(i, 0) for i in ids) if level > 1 else 0
        if eff < 12:
            return []
        first = before < 12 or self.cleric_path(level - 1) != "Path of the Warpriest"
        out = []
        for lv in (range(1, level + 1) if first else [level]):
            # free Weapon Focus feats count too (a Minotaur's Two-Handed at 1; bug report, user 2026-12-15)
            self._in_warpriest = True
            try:
                free = self.granted_at(lv)
            finally:
                self._in_warpriest = False
            for fid in list(self.b.levels[lv - 1]["feats"].values()) + free:
                nm = self.d.feat_name(fid)
                ws = self.d.feat_by_name.get(nm.replace("Weapon Focus (", "Weapon Specialization (", 1))
                if nm.startswith("Weapon Focus (") and ws:
                    out.append(ws["id"])
        return out

    @_kept
    def cleric_path(self, level=MAX_LEVEL):
        """The Cleric Path picked at or before `level`, or None."""
        for lv in range(1, min(level, MAX_LEVEL) + 1):
            for fid in self.b.levels[lv - 1]["feats"].values():
                name = self.d.feat_name(fid)
                if name in PATH_GRANTS:
                    return name
        return None

    def cleric_path_level(self, level, *paths):
        """Cleric + Favored Soul levels at `level` if the Cleric Path is one of `paths`, else 0."""
        if self.cleric_path(level) not in paths:
            return 0
        have = self.classes_up_to(level)
        return sum(have.get(self.d.class_by_name[k]["id"], 0) for k in ("Cleric", "Favored Soul") if k in self.d.class_by_name)

    @_kept
    def oath(self, level=MAX_LEVEL):
        """The Paladin Oath picked at or before `level`, or None."""
        for lv in range(1, min(level, MAX_LEVEL) + 1):
            for fid in self.b.levels[lv - 1]["feats"].values():
                if self.d.feat_name(fid) in OATH_GRANTS:
                    return self.d.feat_name(fid)
        return None

    @_kept
    def granted_at(self, level):
        """Feats this character level grants: class feats at that class level, race feats at 1."""
        # the class table gives every Ranger Dual-Wield at 1. PGCC (user, 2026-12-25): it's in a Ranger 28 Highlander's feat list
        # but not in a Marksman's. (It only works for Skirmishers: wiki Ranger page, see bb_numbers.)
        out, dual = self._granted_at(level), self.d.feat_by_name.get("Dual-Wield")
        if dual and dual["id"] in out and any(self.d.feat_name(f) == "Ranger Path: Marksman"
                                              for lv in self.b.levels for f in lv["feats"].values()):
            out = [f for f in out if f != dual["id"]]
        return out

    def _granted_at(self, level):
        out = []
        cid, n = self.class_level_at(level)
        if cid is not None and self.d.classes[cid]["name"] == "Wizard":
            school = self.b.school or "General"
            ap = (getattr(self.b, "overrides", None) or {}).get("arcane_path")
            if n == 10 and school != "General" and f"Arcane Defense ({school})" in self.d.feat_by_name:
                out.append(self.d.feat_by_name[f"Arcane Defense ({school})"]["id"])     # wiki: specialists, free at 10
            if n == 21 and (school == "General" or ap == "Shadow Mage") and ap != "Wild Mage" and \
                    "Spell Clutch" in self.d.feat_by_name:
                out.append(self.d.feat_by_name["Spell Clutch"]["id"])     # generalists (and Shadow Mages) at 21
        if cid is not None and self.d.classes[cid]["name"] in ("Wizard", "Sorcerer") and \
                (getattr(self.b, "overrides", None) or {}).get("arcane_path") == "Shadow Mage":
            ids = [self.d.class_by_name[k]["id"] for k in ("Wizard", "Sorcerer")]
            now = sum(self.classes_up_to(level).get(i, 0) for i in ids)
            sm = self.d.feat_by_name.get("Shadow Magic")
            picked = {f for lv in self.b.levels[:level] for f in lv["feats"].values()}
            if now == 2 and sm and sm["id"] not in picked:      # wiki Shadow Mage page: Shadow Magic free at 2
                out.append(sm["id"])
        if cid is not None and self.d.classes[cid]["name"] == "Vigilante":
            cause = next((self.d.feat_name(f) for lv in self.b.levels[:level] for f in lv["feats"].values()
                          if self.d.feat_name(f) in VIGILANTE_CAUSE_GRANTS), None)
            if cause:
                first = not any(self.d.feat_name(f) == cause for lv in self.b.levels[:level - 1] for f in lv["feats"].values())
                for at, names in VIGILANTE_CAUSE_GRANTS[cause].items():
                    if at == n or (first and at <= n):
                        out += [self.d.feat_by_name[x]["id"] for x in names if x in self.d.feat_by_name]
        if cid is not None and self.d.classes[cid]["name"] == "Spellsword":
            path = next((self.d.feat_name(f) for lv in self.b.levels[:level] for f in lv["feats"].values()
                         if self.d.feat_name(f) in SPELLSWORD_PATH_GRANTS), None)
            if path:
                first = not any(self.d.feat_name(f) == path for lv in self.b.levels[:level - 1] for f in lv["feats"].values())
                for at, names in SPELLSWORD_PATH_GRANTS[path].items():
                    if at == n or (first and at <= n):
                        out += [self.d.feat_by_name[x]["id"] for x in names if x in self.d.feat_by_name]
        if cid is not None and self.d.classes[cid]["name"] in ("Rogue", "Swashbuckler", "Cleric", "Favored Soul") and \
                self.cleric_path(level) == "Path of the Seeker":
            for cname, feats in SEEKER_CLASS_FEATS.items():
                kid = self.d.class_by_name[cname]["id"]
                own = self.classes_up_to(level).get(kid, 0)
                if not own:
                    continue
                now = own + self.cleric_path_level(level, "Path of the Seeker") * 2 // 3
                was = self.classes_up_to(level - 1).get(kid, 0) if level > 1 else 0
                before = was + self.cleric_path_level(level - 1, "Path of the Seeker") * 2 // 3 if was else 0
                out += [self.d.feat_by_name[x]["id"] for at, x in feats.items()
                        if before < at <= now and own < at and x in self.d.feat_by_name]
        if cid is not None and self.d.classes[cid]["name"] in ("Ranger", "Shaman", "Cleric", "Favored Soul"):
            # the Ranger level for the path: + 2/3 of Shaman levels (wiki Shaman page; PGCC, user 2026-11-27: Shaman 21 /
            # Ranger 3 Skirmisher had Improved and Greater Two-Weapon Fighting and Woodland Stride - Ranger 17)
            rid, sid = self.d.class_by_name["Ranger"]["id"], self.d.class_by_name["Shaman"]["id"]
            # ... and + 2/3 of a Seeker's or Warpriest's Cleric levels (wiki Ranger and Cleric pages, 2026-12-24; the
            # Warpriest was 1/3 on the wiki before, 2/3 in the game's text)
            eff = lambda lv: (lambda c: c.get(rid, 0) + c.get(sid, 0) * 2 // 3 + self.cleric_path_level(
                lv, "Path of the Seeker", "Path of the Warpriest") * 2 // 3 if c.get(rid) else 0)(self.classes_up_to(lv))
            now, before = eff(level), eff(level - 1) if level > 1 else 0
            path = next((self.d.feat_name(f) for lv in self.b.levels[:level] for f in lv["feats"].values()
                         if self.d.feat_name(f) in RANGER_PATH_GRANTS), None)
            if path:
                first = not any(self.d.feat_name(f) == path for lv in self.b.levels[:level - 1] for f in lv["feats"].values())
                for at, names in RANGER_PATH_GRANTS[path].items():
                    if before < at <= now or (first and at <= now):
                        out += [self.d.feat_by_name[x]["id"] for x in names if x in self.d.feat_by_name]
            ranger_lv = self.classes_up_to(level).get(rid, 0)
            if self.classes_up_to(level).get(sid) and before < 7 <= now and ranger_lv < 7 and "Woodland Stride" in self.d.feat_by_name:
                out.append(self.d.feat_by_name["Woodland Stride"]["id"])
        if cid is not None and self.d.classes[cid]["name"] in OATH_CLASSES and self.oath(level) and \
                not self._in_oath:
            oath = self.oath(level)
            ids = [self.d.class_by_name[k]["id"] for k in OATH_CLASSES if k in self.d.class_by_name]
            eff = sum(self.classes_up_to(level).get(i, 0) for i in ids)
            before = sum(self.classes_up_to(level - 1).get(i, 0) for i in ids) if level > 1 else 0
            first = self.oath(level - 1) is None if level > 1 else True
            picked = {self.d.feat_name(f) for lv in self.b.levels[:level] for f in lv["feats"].values()}
            free_done = False
            for at, names in OATH_GRANTS[oath].items():
                if before < at <= eff or (first and at <= eff):
                    for x in names:
                        if isinstance(x, tuple) and not free_done:
                            # free feats count as having the needed one (an Orog's or Gnoll's Power Attack)
                            self._in_oath, free = True, set()
                            try:
                                for lv in range(1, level + 1):
                                    free.update(self.d.feat_name(f) for f in self.granted_at(lv))
                            finally:
                                self._in_oath = False
                            picked |= free
                            free_done = True
                        if isinstance(x, tuple):
                            x = x[0] if x[1] in picked and x[0] not in picked else None
                        if x and x in self.d.feat_by_name:
                            out.append(self.d.feat_by_name[x]["id"])
        if cid is not None and self.d.classes[cid]["name"] in ("Rogue", "Harper Scout", "Zhentarim Operative"):
            # Rogue + Harper Scout / Zhentarim Operative levels together (Rogue levels needed): Keen Sense at 10, Sharp
            # Alertness at 14, Wary Alertness at 24 (wiki Harper page "Rogue Alertness")
            ids = [self.d.class_by_name[k]["id"] for k in ("Rogue", "Harper Scout", "Zhentarim Operative") if k in self.d.class_by_name]
            now = sum(self.classes_up_to(level).get(i, 0) for i in ids)
            if self.classes_up_to(level).get(self.d.class_by_name["Rogue"]["id"], 0):   # pure Rogues too (PGCC Rogue 25:
                # +5 Spot / Listen = Wary Alertness)
                for at, name in ((10, "Keen Sense"), (14, "Sharp Alertness"), (24, "Wary Alertness")):
                    if now == at and name in self.d.feat_by_name:
                        out.append(self.d.feat_by_name[name]["id"])
        now = self.pact_extras(level)
        if now:
            had = self.pact_extras(level - 1)
            out += [self.d.feat_by_name[x]["id"] for x in now if x not in had and x in self.d.feat_by_name]
        if cid is not None and self.d.classes[cid]["name"] == "Harbinger":
            for lv in range(1, level + 1):                 # Curse Empowerments picked by now
                for fid in self.b.levels[lv - 1]["feats"].values():
                    for at, names in HARB_GRANTS.get(self.d.feat_name(fid), {}).items():
                        if (lv == level and at <= n) or (lv < level and at == n):
                            out += [self.d.feat_by_name[x]["id"] for x in names if x in self.d.feat_by_name]
        if cid is not None and self.d.classes[cid]["name"] == "Pale Master" and n in (10, 13, 16):
            # wiki Pale Master page: Epic Spell Focus (Necromancy) at 10 with Greater Spell Focus (Necromancy);
            # Mummy Dust at 13 and Dragon Knight at 16 with Int or Cha 20 (and the spells' other requirements)
            picked = {self.d.feat_name(f) for lv in self.b.levels[:level] for f in lv["feats"].values()}
            ab = self.abilities(level)
            want = {10: ("Epic Spell Focus (Necromancy)", "Greater Spell Focus (Necromancy)" in picked),
                    13: ("Epic Spell: Mummy Dust", max(ab["Int"], ab["Cha"]) >= 20),
                    16: ("Epic Spell: Dragon Knight", max(ab["Int"], ab["Cha"]) >= 20)}[n]
            if want[1] and want[0] in self.d.feat_by_name:
                out.append(self.d.feat_by_name[want[0]]["id"])
        if cid is not None and self.d.classes[cid]["name"] == "Dirgesinger" and n == 10:
            gsf = self.d.feat_by_name.get("Greater Spell Focus (Necromancy)")
            esf = self.d.feat_by_name.get("Epic Spell Focus (Necromancy)")
            picked = {f for lv in self.b.levels[:level] for f in lv["feats"].values()}
            if gsf and esf and gsf["id"] in picked:      # Dirgesinger page: free Epic Spell Focus at 10
                out.append(esf["id"])
        if cid is not None and self.d.classes[cid]["name"] in ("Cleric", "Favored Soul") and self.cleric_path(level):
            # the Path's own feats by effective Cleric level: Favored Soul levels count towards Path progression
            # (wiki Cleric page); grants below the Path's level (3) come with the Path
            path = self.cleric_path(level)
            ids = [self.d.class_by_name[k]["id"] for k in ("Cleric", "Favored Soul") if k in self.d.class_by_name]
            eff = sum(self.classes_up_to(level).get(i, 0) for i in ids)
            before = sum(self.classes_up_to(level - 1).get(i, 0) for i in ids) if level > 1 else 0
            first = self.cleric_path(level - 1) is None if level > 1 else True
            for at, names in (PATH_GRANTS.get(path) or {}).items():
                if before < at <= eff or (first and at <= eff):
                    out += [self.d.feat_by_name[x]["id"] for x in names if x in self.d.feat_by_name]
        if not self._in_warpriest:
            out += self._warpriest_specializations(level)
        if cid is not None and self.d.classes[cid]["name"] == "Cleric" and n >= 3:
            path = self.cleric_path(level)
            if path == "Path of the Cloistered" and n == 3:
                crafty = sum(1 for d in ("Magic", "Knowledge", "Forge") if d in self.b.domains)
                # PGCC (user, 2026-11-26): Knowledge gave Craft Wand; Knowledge + Magic Craft Wand and Brew Potion
                # (the wiki is right, the game's feat text has them the other way round)
                for x in (["Craft Wand"] if crafty >= 1 else []) + (["Brew Potion"] if crafty >= 2 else []):
                    if x in self.d.feat_by_name:
                        out.append(self.d.feat_by_name[x]["id"])
        if cid is not None:
            for x in self.d.classes[cid]["feats"]:
                if x["how"] == "granted" and x["level"] == n:
                    out.append(x["id"])
        if level == 1 and self.race():
            out.extend(self.d.stand_in.get(x, x) for x in self.race()["feats"])
            extra = list((self.template() or (None, {}))[1].get("feats", [])) + \
                list((self.heritage() or (None, {}))[1].get("feats", []))
            extra += [x for t in self.race_traits() for x in t.get("feats", [])]       # Githyanki, Githzerai...
            have = set(out)
            for n in extra:                                 # the award subrace's feats (Darkvision, Skill Affinity...)
                f = self.d.feat_by_name.get(n)
                if f and f["id"] not in have:
                    out.append(f["id"])
                    have.add(f["id"])
        if cid is not None and n == 1 and self.d.classes[cid]["name"] == "Cleric" and "War" in self.b.domains:
            # War domain: "proficient with all weapons in the Martial category" (wiki)
            wp = self.d.feat_by_name.get("Weapon Proficiency (martial)")
            if wp:
                out.append(wp["id"])
        if cid is not None and n == 1 and self.d.classes[cid]["name"] == "Cleric":
            for dn in self.b.domains:              # each domain's "Domain Power - X" (domains.2da)
                gf = self.d.domains.get(dn, {}).get("granted_feat")
                if gf is not None:
                    out.append(gf)
        if cid is not None and self.d.classes[cid]["name"] == "Dragon Disciple" and n == 10:
            # the class table's "Immunity to Fire" is the red default; other bloodlines don't get the feat
            blood = (getattr(self.b, "overrides", None) or {}).get("dd_bloodline")
            fire = self.d.feat_by_name.get("Immunity to Fire")
            if blood and RDD_BLOODLINES.get(blood) != "Fire" and fire and fire["id"] in out:
                out.remove(fire["id"])
        if cid is not None:                 # the wiki's "Automatically granted by: Druid 1, Ranger 4..."
            cname = self.d.classes[cid]["name"]
            for fname, c, at in self.d.auto.get("by_class", []):
                if c == cname and at == n and fname in self.d.feat_by_name:
                    out.append(self.d.feat_by_name[fname]["id"])
        return out

    def pick_grants(self, fid):
        """Names of what a picked feat gives through Arelith's scripts (feats or abilities)."""
        name = self.d.feat_name(fid)
        out = list(self.d.auto.get("by_feat", {}).get(name, []))
        m = re.match(r"Discipline: (\w+) \((\w+)\)$", name)
        if m:
            out += self.d.auto.get("disciplines", {}).get(m.group(1), {}).get(m.group(2), [])
        out += [self.d.feat_name(x) for x in self.scripted_grants(fid, auto=False)]
        return out

    def slots_at(self, level):
        """[(slot key, slot kind, class id or None)] this level can fill."""
        out = []
        if level in GENERAL_FEAT_LEVELS:
            out.append(("general", "general", None))
        r = self.race()
        extra = r and (r.get("extra_feat_at_1") or (r["name"] in HUMAN_AT_1))
        if level == 1 and extra:
            for i in range(int(extra)):
                out.append((f"race{i + 1}", "general", None))
        cid, n = self.class_level_at(level)
        if cid is not None and n in self.d.classes[cid]["bonus_feat_levels"]:
            out.append(("bonus", "bonus", cid))
        return out

    @_kept
    def owned_before(self, level):
        """Feat ids owned when picking at `level`: what this and earlier levels grant (a path
        token granted at 3 is used at 3) plus the picks of earlier levels (a feat picked at a
        level, e.g. a Path giving weapon proficiencies, can't be a requirement at that level)."""
        if level < 1:
            return set()
        out = self.owned_before(level - 1)
        if level <= MAX_LEVEL:
            out.update(self.granted_at(level))
        for fid in self.b.levels[level - 2]["feats"].values() if level > 1 else ():
            out.add(fid)
            out.update(self.scripted_grants(fid))
            other = FREE_WITH.get(self.d.feat_name(fid))
            if other and other in self.d.feat_by_name:
                out.add(self.d.feat_by_name[other]["id"])
        return out

    @_kept
    def owned_at(self, level):
        """Feat ids a character of `level` has: grants and picks up to and including that level (owned_before(level
        + 1) also counted the next level's grants - Numbers at 13 showed a feat granted at 14)."""
        out = self.owned_before(level + 1)
        if level < MAX_LEVEL:
            earlier = set()
            for lv in range(1, level + 1):
                earlier.update(self.granted_at(lv))
            out -= set(self.granted_at(level + 1)) - earlier
        return out

    def pact_extras(self, level):
        """What an Epic Pact gives only together with something else, by `level` (the Pacts' own texts): Undying with Pale
        Master 10+: Deathless Mastery; Abyssal / Infernal with Eldritch Summon: Greater Eldritch Summon."""
        if level < 1:
            return []
        picked = {self.d.feat_name(f) for lv in self.b.levels[:level] for f in lv["feats"].values()}
        out = []
        if "Epic Pact (Undying)" in picked and \
                self.classes_up_to(level).get(self.d.class_by_name["Pale Master"]["id"], 0) >= 10:
            out.append("Deathless Mastery")
        if "Eldritch Summon" in picked and picked & {"Epic Pact (Abyssal)", "Epic Pact (Infernal)"}:
            out.append("Greater Eldritch Summon")
        return out

    def scripted_grants(self, fid, auto=True):
        """Feats a picked feat gives through Arelith's scripts once the level-up is done, read from
        its description ("Weapon Proficiency: Simple", "Armor Proficiency: Light, Medium, Shield").
        Path of the Cleric is the default path: the Cleric's usual simple weapons, all armour, shields."""
        kept = self.d.scripted
        if (fid, auto) not in kept:
            kept[fid, auto] = self._scripted_grants(fid, auto)
        return list(kept[fid, auto])

    def _scripted_grants(self, fid, auto):
        f = self.d.feats.get(fid)
        if not f:
            return []
        text = f["description"]
        if f["name"] == "Path of the Cleric":
            text += "\nWeapon Proficiency: Simple\nArmor Proficiency: Light, Medium, Heavy, Shield"
        elif f["name"] == "Path of the Cloistered":       # the game's text leaves these out (wiki Cleric page)
            text += "\nWeapon Proficiency: Simple\nArmor Proficiency: Light"
        elif f["name"] == "Path of the Healer":           # "limited to simple" (wiki: Simple)
            text += "\nWeapon Proficiency: Simple"
        out = []
        for kind, items in re.findall(r"(Weapon|Armor) Proficiency:\s*([^\n.]+)", text):
            for it in re.split(r",\s*|\s+and\s+", items):
                it = it.strip().lower()
                if not it:
                    continue
                name = "Shield Proficiency" if it == "shield" else f"{kind} Proficiency ({it})"
                if name in self.d.feat_by_name:
                    out.append(self.d.feat_by_name[name]["id"])
        out += [self.d.feat_by_name[n]["id"] for n in PACT_FEATS.get(f["name"], ()) if n in self.d.feat_by_name]
        if auto:       # the wiki's feat triggers and the Monk discipline tiers
            for n in self.pick_grants(fid):
                if n in self.d.feat_by_name:
                    out.append(self.d.feat_by_name[n]["id"])
        return out

    def owned_for_pick(self, level, key):
        """What counts as owned for the pick in slot `key` at `level`: owned_before plus the
        level's other picks (a Human can take Expertise and Improved Expertise at 1)."""
        out = self.owned_before(level)
        for k, fid in self.b.levels[level - 1]["feats"].items():
            if k != key:
                out.add(fid)
        return out

    def owned_all(self):
        return self.owned_before(self.last_level() + 1)

    # bonus picks the PGCC offers that the game's tables don't list (PGCC, the user 2026-12-16: Rogue 3 / Fighter 2's
    # Fighter bonus feat offered Ambidexterity and Dirty Fighting)
    PGCC_BONUS = {"Fighter": {"Ambidexterity", "Dirty Fighting"}}

    def slot_allows(self, kind, cid, fid, level):
        """Is this feat the right kind for this slot (before its requirements)?"""
        f = self.d.feats.get(fid)
        if not f:
            return False, "unknown feat"
        lists = self.d.feat_classes.get(fid, {})
        if kind == "bonus":
            at = self.classes_up_to(level).get(cid, 0)
            only = self.path_only_slot(cid, at)
            if only is not None and fid not in only:
                return False, f"{self.d.classes[cid]['name']} {at}'s bonus feat is its path, nothing else"
            how = lists.get(cid, (None,))[0]
            if how in ("general or bonus", "bonus only"):
                return True, ""
            if f["name"] in self.PGCC_BONUS.get(self.d.classes[cid]["name"], ()):
                return True, ""
            return False, f"not on the {self.d.classes[cid]['name']} bonus feat list"
        if f["all_classes"]:
            return True, ""
        mine = self.classes_up_to(level)
        for c in mine:
            if lists.get(c, (None,))[0] in ("general", "general or bonus"):
                return True, ""
        if any(lists.get(c, (None,))[0] == "bonus only" for c in mine):
            return False, "a bonus-feat-only pick (needs a class bonus slot)"
        return False, "not open to your classes"

    @_kept
    def _points_by_level(self):
        """[(class id, skill points)] for each level that has a class."""
        return [(self.b.levels[lv - 1]["class"], self.skill_points_at(lv)) for lv in range(1, self.last_level() + 1)]

    def reachable_ranks(self, skill_id, level):
        """The most ranks this skill could have at `level` if every point went there,
        given each level's class (class skill: level + 3 cap, 1 point; cross-class: half, 2 points)."""
        ranks, pool = 0, 0
        for lv, (cid, points) in enumerate(self._points_by_level()[:level], 1):
            pool += points
            is_class = skill_id in self.d.classes[cid]["class_skill_ids"]
            cap = lv + 3 if is_class else (lv + 3) // 2
            cost = 1 if is_class else 2
            while ranks < cap and pool >= cost:
                ranks += 1
                pool -= cost
        return ranks

    # one path per class: once you have one, the others aren't offered
    PATH_GROUPS = (
        ("Knight Valiant", "Knight Protector", "Knight Vanguard"),
        ("Cause of Freedom", "Cause of Vigilance", "Cause of Vindication", "Cause of the Divine Heart (Deprecated)",
         "Cause of the Elder Earth (Deprecated)"),
        ("Fervent Cause of Freedom", "Fervent Cause of Vigilance", "Fervent Cause of Vindication",
         "Fervent Cause of the Divine Heart (Deprecated)", "Fervent Cause of the Elder Earth (Deprecated)"),
        ("Path of the Cleric", "Path of the Cloistered", "Path of the Defiler", "Path of the Evangelist",
         "Path of the Healer", "Path of the Seeker", "Path of the Warpriest"),
        ("Path of the Abjurant Champion", "Path of the Arcane Marauder", "Path of the Bladesinger"),
    )

    # path tokens: the class grants one, and its paths need it. "error": the path must be picked at that very level
    # (in game a level-up without it is undone: Knight 1 - wiki, a builder's test; Ranger 2 and 12 - tested in the
    # PGCC 2026-12-06). "slot": the same, and the game offers nothing but the paths there (Cleric 3, PGCC).
    # "warning": a reminder to pick one. The Spellsword Path Token isn't here: its paths are optional (PGCC).
    PATH_TOKENS = {"Knightly Tradition (Path Token)": "error", "Cleric Path Token": "slot",
                   "Ranger Path Token": "error", "Ranger Specialization Token": "error"}

    def token_paths(self, tname):
        """The path feats a token unlocks, as ids."""
        cache = self.d.__dict__.setdefault("_token_paths", {})
        if tname not in cache:
            tok = self.d.feat_by_name.get(tname)
            cache[tname] = [f["id"] for f in self.d.feats.values()
                            if tok and tok["id"] in feat_requires(self.d, f).get("feats", [])]
        return cache[tname]

    def path_only_slot(self, cid, n):
        """The path feats a class's bonus slot at class level n is limited to (Cleric 3), or None."""
        for tname, kind in self.PATH_TOKENS.items():
            tok = self.d.feat_by_name.get(tname)
            if kind == "slot" and tok and self.d.feat_classes.get(tok["id"], {}).get(cid) == ("granted", n):
                return self.token_paths(tname)
        return None

    def path_token_problems(self):
        out = []
        d, b, last = self.d, self.b, self.last_level()
        for tname, kind in self.PATH_TOKENS.items():
            tok = d.feat_by_name.get(tname)
            if not tok:
                continue
            paths = self.token_paths(tname)
            for cid, (how, at) in d.feat_classes.get(tok["id"], {}).items():
                if how != "granted" or not at:
                    continue
                lv = next((x for x in range(1, last + 1) if b.levels[x - 1]["class"] == cid
                           and self.classes_up_to(x)[cid] == at), None)
                if lv is None:
                    continue
                cname = d.classes[cid]["name"]
                names = [d.feat_name(x) for x in paths]
                choice = ", ".join(names[:-1]) + " or " + names[-1] if len(names) > 1 else "".join(names)
                picked = lambda x: set(b.levels[x - 1]["feats"].values()) & set(paths)
                if kind in ("error", "slot"):
                    pick = b.levels[lv - 1]["feats"].get("bonus")
                    if not picked(lv):
                        what = (f"{d.feat_name(pick)} won't do: " if pick else "")
                        out.append(Problem(lv, "error", f"{what}{cname} {at} must pick its path here ({choice}). "
                                                        f"In game the level-up is undone without it.", "bonus"))
                elif not any(picked(x) for x in range(lv, last + 1)):
                    out.append(Problem(lv, "warning", f"{tname} at {cname} {at}: no path picked yet ({choice}).",
                                       "bonus"))
        return out

    def check_feat(self, fid, level, owned=None):
        """Reasons this feat can't be taken at `level` ([] = fine). Warnings are prefixed '~'."""
        f = self.d.feats.get(fid)
        if not f:
            return ["unknown feat"]
        req = feat_requires(self.d, f)
        owned = self.owned_before(level) if owned is None else owned
        why = []
        if fid in owned and fid not in self.granted_at(level):
            why.append("already have it")
        name = f["name"]
        if name in ARELITH_REMOVED:
            return [f"not available on Arelith ({ARELITH_REMOVED[name]})"]
        for group in self.PATH_GROUPS:
            if name in group:
                other = sorted({self.d.feat_name(o) for o in owned} & set(group) - {name})
                if other:
                    why.append(f"you already follow {other[0]} (one path only)")
        for p in req.get("feats", []):
            if self.d.stand_in.get(p, p) not in owned:
                why.append(f"needs {self.d.feat_name(self.d.stand_in.get(p, p))}")
        anyf = list(dict.fromkeys(self.d.stand_in.get(p, p) for p in req.get("any_feat", [])))
        if anyf and not any(p in owned for p in anyf):
            why.append(("needs " if len(anyf) == 1 else "needs one of ") + ", ".join(self.d.feat_name(p) for p in anyf))
        if req.get("bab") and self.bab(level) < req["bab"]:
            why.append(f"needs BAB {req['bab']} (you'd have {self.bab(level)})")
        ab = self.abilities(level)
        first = self.made_from() if level == 1 else None
        now = self.race_abilities()
        for a, v in req.get("abilities", {}).items():
            if ab[a] < v:
                why.append(f"needs {a} {v} (you'd have {ab[a]} hard)")
                if first and ab[a] - now[a] + first["abilities"].get(a, 0) >= v:
                    why[-1] += (f". The PGCC lets you take it at level 1, while you're still a {first['name']}, but on the game "
                                "servers it's illegal and the character can be deleted")
        for sid, rk in req.get("skills", []):
            if rk and self.reachable_ranks(sid, level) < rk:
                sk = self.d.skills.get(sid, {}).get("name", f"skill {sid}")
                why.append(f"needs {rk} ranks of {sk} (at most {self.reachable_ranks(sid, level)} by this level)")
        if req.get("level"):
            if req.get("level_class") is not None:
                have = self.classes_up_to(level).get(req["level_class"], 0)
                if have < req["level"]:
                    cn = self.d.classes.get(req["level_class"], {}).get("name", "?")
                    why.append(f"needs {cn} level {req['level']}")
            elif level < req["level"]:
                why.append(f"needs character level {req['level']}")
        if req.get("max_level") and level > req["max_level"]:
            why.append(f"only up to level {req['max_level']}")
        if req.get("fort") and self.base_saves(level)[0] < req["fort"]:
            why.append(f"needs base Fortitude {req['fort']}")
        if req.get("epic") and level < 21:
            why.append("epic feat (level 21+)")
        if (req.get("spell_level") or 0) >= 100:
            return ["not available on Arelith (replaced, e.g. by the weapon-group feats)"]
        if req.get("spell_level"):
            have = self.spell_level(level)
            if have is None:
                why.append(f"~needs spell level {req['spell_level']} (not checked for these classes: see the PGCC)")
            elif have < req["spell_level"]:
                why.append(f"needs spell level {req['spell_level']} (you'd cast up to {have})")
        return why

    # rough highest spell level by class level (Wizard-like, Sorcerer-like, Bard-like, half casters)
    # one table for the rules and the casting maths (casting.py: from the wiki class tables)
    SPELL_LEVEL = CA.SPELL_LEVEL

    def arcane_caster_levels(self, level):
        """The most levels in one arcane spellcasting class by `level` (Wizard, Sorcerer, Bard...), or None if none."""
        have = self.classes_up_to(level) if level > 0 else {}
        got = [n for cid, n in have.items() if self.d.classes[cid].get("arcane") and self.d.classes[cid].get("caster")]
        return max(got) if got else None

    def arcane_spell_level(self, level):
        """Highest arcane spell level by class level at `level` (Bard, Sorcerer, Wizard), or None if no class known."""
        have = self.classes_up_to(level) if level > 0 else {}
        best, known = 0, False
        for cid, n in have.items():
            k = self.d.classes[cid]
            f = self.SPELL_LEVEL.get(k["name"])
            if f and k.get("arcane"):
                known = True
                best = max(best, f(n))
        if not known and any(self.d.classes[c].get("arcane") and self.d.classes[c].get("caster") for c in have):
            return None                 # an arcane caster whose spell table isn't known (Warlock, Invokers...)
        return best if known else 0

    def spell_level(self, level):
        """Highest spell level castable at `level` (estimate), or None if no class here is known.
        Prestige classes that add caster levels (ArcSpellLvlMod / DivSpellLvlMod) raise the best
        arcane / divine class."""
        have = self.classes_up_to(level)
        best, known = 0, False
        arc_bonus = div_bonus = 0
        for cid, n in have.items():
            k = self.d.classes[cid]
            if k.get("arcane_cl_mod"):
                arc_bonus += n // k["arcane_cl_mod"] if k["arcane_cl_mod"] > 0 else 0
            if k.get("divine_cl_mod"):
                div_bonus += n // k["divine_cl_mod"] if k["divine_cl_mod"] > 0 else 0
        for cid, n in have.items():
            k = self.d.classes[cid]
            f = self.SPELL_LEVEL.get(k["name"])
            if f:
                known = True
                extra = arc_bonus if k.get("arcane") else div_bonus
                best = max(best, f(n + extra))
        return best if known else None

    # ------------------------------------------------------------ skills
    @_kept
    def skill_points_at(self, level):
        cid, _ = self.class_level_at(level)
        if cid is None:
            return 0
        k = self.d.classes[cid]
        r = self.race() or {}
        per = max(1, k["skill_points"] + mod(self.abilities(level)["Int"])) + (r.get("extra_skill_points") or 0)
        if level == 1 and r.get("name") in HUMAN_AT_1:
            per += 1
        if k["name"] == "Cleric":
            # Paths: Seeker +2, Cloistered +1 skill points per Cleric level. PGCC (user, 2026-11-26), Cloistered,
            # Int +0: levels 1-3 16 / 20 / 24 (the Path is picked after the skill window at 3), 4: 33 (+9), 5: 38
            # (+5). So it starts at Cleric 4, which also gets a one-time 4 x the bonus (level 1's x4, it seems)
            bonus = {"Path of the Seeker": 2, "Path of the Cloistered": 1}.get(self.cleric_path(level), 0)
            n = self.classes_up_to(level).get(cid, 0)
            if bonus and n >= 4:
                per += bonus + (4 * bonus if n == 4 else 0)
        return per * (r.get("first_level_skill_mult") or 4) if level == 1 else per

    def skill_points_total(self):
        return sum(self.skill_points_at(lv) for lv in range(1, self.last_level() + 1))

    def is_class_skill(self, skill_id):
        """A skill costs 1 point if any of the build's classes has it (players save points)."""
        return any(skill_id in self.d.classes[c]["class_skill_ids"] for c in self.classes_up_to(MAX_LEVEL))

    def skill_cost(self):
        used = 0
        for name, ranks in self.b.skills.items():
            s = self.d.skill_by_name.get(name)
            if s:
                used += ranks * (1 if self.is_class_skill(s["id"]) else 2)
        return used

    # ------------------------------------------------------------ the whole build
    # ------------------------------------------------------------ spells known (Sorcerer, Bard...)
    def learning_classes(self):
        """{class name: class levels} for the build's classes that learn a set number of spells."""
        known = self.d.spells.get("known", {})
        return {self.d.classes[c]["name"]: n for c, n in self.classes_up_to(self.last_level()).items()
                if self.d.classes[c]["name"] in known}

    def spells_to_know(self, cls, n):
        """{spell level: how many spells} the class knows at class level n. Never more than its list has (an
        Elementalist knows 7 cantrips, the list has 6)."""
        if n < 1:
            return {}
        rows = self.d.spells.get("known", {}).get(cls) or [[]]
        out = {}
        for k, v in enumerate(rows[min(n, len(rows)) - 1]):
            out[k] = min(v, sum(1 for s in self.d.spells["spells"] if s["levels"].get(cls) == k))
        return out

    def spells_picked(self, cls, k):
        return list((self.b.spells_known.get(cls) or {}).get(str(k)) or [])

    def spell_learned_at(self, cls, k, name):
        """The class level that learns a picked spell: the picks fill the class's new spells in order. None when there
        are more picks than the class ever knows, or it isn't picked."""
        picks = self.spells_picked(cls, k)
        if name in picks:
            for n in range(1, self.learning_classes().get(cls, 0) + 1):
                if self.spells_to_know(cls, n).get(k, 0) > picks.index(name):
                    return n
        return None

    def spells_learned(self, lv):
        """[(spell level, how many new, [picked names])] learned at character level lv."""
        cid, n = self.class_level_at(lv)
        cls = self.d.classes[cid]["name"] if cid is not None else None
        if cls not in self.d.spells.get("known", {}):
            return []
        before, now = self.spells_to_know(cls, n - 1), self.spells_to_know(cls, n)
        return [(k, v - before.get(k, 0), self.spells_picked(cls, k)[before.get(k, 0):v])
                for k, v in now.items() if v > before.get(k, 0)]

    def pick_spell(self, cls, k, name, on=True):
        """Learn or forget a spell. A full spell level takes no more: returns False."""
        per = self.b.spells_known.setdefault(cls, {})
        picks = per.setdefault(str(k), [])
        ok = True
        if not on:
            if name in picks:
                picks.remove(name)
        elif name not in picks:
            ok = len(picks) < self.spells_to_know(cls, self.learning_classes().get(cls, 0)).get(k, 0)
            if ok:
                picks.append(name)
        if not picks:
            del per[str(k)]
        if not per:
            del self.b.spells_known[cls]
        return ok

    def spell_problems(self):
        """Picked spells that no longer fit. Warnings, so "What could raise this?" still offers class levels that
        cost you a spell. A build that hasn't picked any says nothing."""
        out = []
        for cls, n in self.learning_classes().items():
            per = self.b.spells_known.get(cls)
            if not per:
                continue
            can = self.spells_to_know(cls, n)
            left = 0
            for k in sorted(set(can) | {int(x) for x in per}):
                picks, most = self.spells_picked(cls, k), can.get(k, 0)
                what = "cantrips" if k == 0 else f"level {k} spells"
                if len(picks) > most:
                    out.append(Problem(self.last_level(), "warning", f"{cls} {n} knows {most} {what}, but you picked "
                                                                     f"{len(picks)} (Spells tab).", "spells"))
                left += max(0, most - len(picks))
                wrong = [x for x in picks if (self.d.spell_by_name.get(x) or {"levels": {}})["levels"].get(cls) != k]
                if wrong:
                    out.append(Problem(self.last_level(), "warning", f"Not {cls} {what}: {', '.join(wrong)} "
                                                                     "(Spells tab).", "spells"))
            if left:
                out.append(Problem(self.last_level(), "info", f"{left} {cls} spell{'s' if left != 1 else ''} still to "
                                                              "pick (Spells tab).", "spells"))
        return out

    def problems(self):
        with self.still():
            return self._problems()

    def _problems(self):
        out = []
        d, b = self.d, self.b
        last = self.last_level()
        if self.race() is None:
            out.append(Problem(1, "error", "Pick a race.", "race"))
        used = self.point_buy_used()
        if used != POINT_BUY:
            out.append(Problem(1, "error" if used > POINT_BUY else "warning",
                               f"Point buy uses {used} of {POINT_BUY} points.", "abilities"))
        for a, v in b.base.items():
            if not 8 <= v <= 18:
                out.append(Problem(1, "error", f"{a} {v}: point buy goes from 8 to 18.", "abilities"))
        out.extend(self.gift_problems())
        out.extend(self.faith_problems())
        out.extend(self.race_alignment_problems())
        out.extend(self.starting_caster_problems())
        out.extend(self.path_token_problems())
        out.extend(self.spell_problems())
        r = self.race()
        if r and r["name"] in RACE_MUST_CHOOSE and not self.bloodline_name():
            out.append(Problem(1, "warning", f"{r['name']}: pick {RACE_MUST_CHOOSE[r['name']]} (under Race).", "race"))
        # classes: at most 3, each run at least 3 levels, prestige requirements, class max level
        seen, order = {}, []
        for lv in range(1, last + 1):
            cid = b.levels[lv - 1]["class"]
            if cid not in seen:
                seen[cid] = lv
                order.append(cid)
                run = 0
                for x in range(lv, min(lv + MIN_CLASS_RUN, last + 1)):
                    if b.levels[x - 1]["class"] == cid:
                        run += 1
                    else:
                        break
                if run < MIN_CLASS_RUN and lv + run <= last:        # another class came too soon
                    out.append(Problem(lv + run, "error", f"{d.classes[cid]['name']} was first taken at level {lv}: "
                                                          f"take {MIN_CLASS_RUN - run} more {d.classes[cid]['name']} "
                                                          f"level(s) before another class ({MIN_CLASS_RUN} in a row).",
                                       "class"))
                elif run < MIN_CLASS_RUN:                             # the build simply ends here for now
                    out.append(Problem(lv + run, "warning", f"{d.classes[cid]['name']} needs {MIN_CLASS_RUN - run} more "
                                                            f"level(s) in a row ({MIN_CLASS_RUN} when first taken).",
                                       "class"))
                out.extend(self._class_requirements(cid, lv))
            n = self.classes_up_to(lv)[cid]
            mx = d.classes[cid]["max_level"]
            if mx and n > mx:
                out.append(Problem(lv, "error", f"{d.classes[cid]['name']} only goes to level {mx}.", "class"))
            # prestige classes stop at their epic level (10) until the character is epic (wiki: their level
            # tables split at 11 under "Epic ..."; the game's EpicLevel)
            el = d.classes[cid].get("epic_level") or 0
            if 0 < el and n == el + 1 and lv < EPIC_LEVEL and not (mx and mx <= el):     # Knight: 10 at most anyway
                out.append(Problem(lv, "error", f"{d.classes[cid]['name']} {n} needs an epic character (level "
                                                f"{EPIC_LEVEL}+): before that {d.classes[cid]['name']} stops at {el}.",
                                   "class"))
        if len(order) > MAX_CLASSES:
            out.append(Problem(seen[order[MAX_CLASSES]], "error", f"At most {MAX_CLASSES} classes.", "class"))
        if any(x["class"] is not None for x in b.levels[last:]):
            out.append(Problem(last + 1, "warning", f"Level {last + 1} has no class, so the levels after it don't count.", "class"))
        elif last < MAX_LEVEL:
            out.append(Problem(last + 1, "info", f"Levels {last + 1}-{MAX_LEVEL} have no class yet.", "class"))
        # ability increases
        for lv in ABILITY_INCREASE_LEVELS:
            if lv <= last and b.levels[lv - 1].get("increase") not in ABILITIES:
                out.append(Problem(lv, "warning", "Choose an ability increase.", "increase"))
        # feats: every slot filled, every pick legal
        for lv in range(1, last + 1):
            owned = self.owned_before(lv)
            slots = {k: (kind, cid) for k, kind, cid in self.slots_at(lv)}
            picks = b.levels[lv - 1]["feats"]
            for key, fid in picks.items():
                if key not in slots:
                    out.append(Problem(lv, "error", f"{d.feat_name(fid)}: this level has no such feat slot.", key))
                    continue
                ok, why = self.slot_allows(slots[key][0], slots[key][1], fid, lv)
                if not ok:
                    out.append(Problem(lv, "error", f"{d.feat_name(fid)}: {why}.", key))
                for w in self.check_feat(fid, lv, self.owned_for_pick(lv, key)):
                    if w.startswith("~"):
                        out.append(Problem(lv, "warning", f"{d.feat_name(fid)}: {w[1:]}.", key))
                    else:
                        out.append(Problem(lv, "error", f"{d.feat_name(fid)}: {w}.", key))
            # two picks of the same feat at one level
            vals = list(picks.values())
            for fid in set(v for v in vals if vals.count(v) > 1):
                out.append(Problem(lv, "error", f"{d.feat_name(fid)} picked twice.", None))
            for key in slots:
                if key not in picks:
                    out.append(Problem(lv, "warning", f"Empty {('bonus' if slots[key][0] == 'bonus' else 'general')} "
                                                      "feat slot.", key))
        # skills
        total, used = self.skill_points_total(), self.skill_cost()
        if used > total:
            out.append(Problem(MAX_LEVEL, "error", f"Skills use {used} points; the build has {total}.", "skills"))
        out.extend(self.skill_requirement_problems())
        if any((v or {}).get("text") or (v or {}).get("name") or (v or {}).get("base") for v in (b.gear or {}).values()) and last:
            import bb_numbers as N                      # gear: restrictions and Use Magic Device
            for kind, text in N.Geared(self, MAX_LEVEL).gear_problems():
                out.append(Problem(MAX_LEVEL, kind, text, "gear"))
        for name, ranks in b.skills.items():
            s = d.skill_by_name.get(name)
            if not s:
                out.append(Problem(MAX_LEVEL, "warning", f"Unknown skill {name}.", "skills"))
                continue
            cap = SKILL_CAP_CLASS if self.is_class_skill(s["id"]) else SKILL_CAP_CROSS
            if ranks > cap:
                out.append(Problem(MAX_LEVEL, "error", f"{name} {ranks}: at most {cap} ranks.", "skills"))
            if ranks > self.reachable_ranks(s["id"], last):
                out.append(Problem(MAX_LEVEL, "error", f"{name} {ranks}: more than the levels allow "
                                                       f"({self.reachable_ranks(s['id'], last)}).", "skills"))
        return out

    def skill_requirements(self):
        """Every skill-rank requirement in the build: [(due level, skill id, ranks, what needs it)].
        A feat taken at level L needs the ranks at L (skills are spent before feats in a level-up);
        a prestige class first taken at L needs them by L - 1."""
        out = []
        last = self.last_level()
        for lv in range(1, last + 1):
            for fid in self.b.levels[lv - 1]["feats"].values():
                f = self.d.feats.get(fid)
                for sid, rk in (f or {}).get("requires", {}).get("skills", []):
                    if rk:
                        out.append((lv, sid, rk, f["name"]))
        seen = set()
        for lv in range(1, last + 1):
            cid = self.b.levels[lv - 1]["class"]
            if cid in seen:
                continue
            seen.add(cid)
            for r in self.d.classes[cid].get("requires", []):
                if r.get("type") == "SKILL":
                    try:
                        sid, rk = int(r["a"]), int(r.get("b") or 0)
                    except (TypeError, ValueError):
                        continue
                    if rk:
                        out.append((max(1, lv - 1), sid, rk, self.d.classes[cid]["name"]))
        return out

    def skill_requirement_problems(self):
        """Can the levels pay for all the skill requirements together, each by its level? (Earliest
        deadline first, with each level's own rank cap and class-skill cost.) And do the planned
        level-30 skills keep at least those ranks?"""
        out = []
        reqs = self.skill_requirements()
        if not reqs:
            return out
        need = {}                                  # skill -> [(due, ranks, what)]
        for due, sid, rk, what in reqs:
            need.setdefault(sid, []).append((due, rk, what))
        ranks = {sid: 0 for sid in need}
        pool = 0
        last = self.last_level()
        reported = set()
        for lv in range(1, last + 1):
            cid, _ = self.class_level_at(lv)
            pool += self.skill_points_at(lv)
            k = self.d.classes[cid]
            pending = sorted(((due, rk, sid) for sid, lst in need.items() for due, rk, what in lst
                              if due >= lv and ranks[sid] < rk), key=lambda x: x[0])
            for due, rk, sid in pending:
                is_class = sid in k["class_skill_ids"]
                cap, cost = (lv + 3, 1) if is_class else ((lv + 3) // 2, 2)
                while ranks[sid] < min(rk, cap) and pool >= cost:
                    ranks[sid] += 1
                    pool -= cost
            for sid, lst in need.items():
                for due, rk, what in lst:
                    # one that's impossible even alone is already reported with the feat / class
                    if due == lv and ranks[sid] < rk and (sid, due) not in reported                             and self.reachable_ranks(sid, due) >= rk:
                        reported.add((sid, due))
                        sk = self.d.skills.get(sid, {}).get("name", f"skill {sid}")
                        out.append(Problem(lv, "error", f"{what}: needs {rk} ranks of {sk} by level {due}, but "
                                           "together with your other skill requirements the levels can't pay "
                                           f"for it (at most {ranks[sid]}).", "skills"))
        if self.b.skills:
            for sid, lst in need.items():
                sk = self.d.skills.get(sid, {}).get("name", f"skill {sid}")
                most = max(lst, key=lambda x: x[1])
                have = self.b.skills.get(sk, 0)
                if have < most[1]:
                    out.append(Problem(most[0], "error", f"{most[2]} needs {most[1]} ranks of {sk}; your skills "
                                                         f"plan has {have}.", "skills"))
        else:
            out.append(Problem(MAX_LEVEL, "info", "Enter your skills on the Skills tab to check them against "
                                                  "the skill ranks your feats and classes need.", "skills"))
        return out

    def build_class_names(self):
        return {self.d.classes[c]["name"] for c in self.classes_up_to(MAX_LEVEL)}

    def deity_race_ok(self, deity):
        """Can this race follow the deity? (The wiki: no race restriction, or the deity is of your race;
        Half-Orcs, Half-Elves and two halfling races have two pantheons; Gift of Devotion lifts it.)"""
        r = self.race()
        if not r or not deity or deity.get("Race") in (None, "", "All Races"):
            return True
        if "Gift of Devotion" in self.b.gifts:
            return True
        dr = deity["Race"]
        if dr == r["name"]:
            return True
        mine = set(TWO_PANTHEONS.get(r["name"], ())) | {race_family(r["name"])}
        return race_family(dr) is not None and race_family(dr) in mine

    STARTING_CASTER_MIN = 11

    def starting_caster_problems(self):
        """Character creation won't let a caster class at level 1 start below 11 in its casting ability
        (10 + spell level 1: Bard, Sorcerer, Paladin... Cha; Cleric, Druid, Ranger, Shaman Wis; Wizard,
        Spellsword Int). Taking the class later, by multiclassing, has no such floor (builder, 2026-11-22)."""
        cid = self.b.levels[0]["class"]
        k = self.d.classes.get(cid) if cid is not None else None
        if not k or not k.get("caster") or not k.get("casting_ability"):
            return []
        a = k["casting_ability"]
        r = self.race()
        have = self.b.base[a] + ((r or {}).get("abilities") or {}).get(a, 0)
        if have >= self.STARTING_CASTER_MIN:
            return []
        need = self.STARTING_CASTER_MIN - ((r or {}).get("abilities") or {}).get(a, 0)
        return [Problem(1, "error", f"{k['name']} at level 1: character creation sets {a} to at least "
                                    f"{self.STARTING_CASTER_MIN} (you'd have {have}). Point buy {a} {need} or more "
                                    f"(multiclassing into {k['name']} later has no such limit).", "abilities")]

    def race_alignment_problems(self):
        """The race's alignment rule and which races may start as a Slave or an Outcast
        (wiki race pages: Alignment and Start Location; Outcasts are non-good)."""
        out = []
        r = self.race()
        al = self.b.alignment
        rule = self.d.race_rules.get(r["name"]) if r else None
        if rule and al and al not in rule["alignments"]:
            paladin_one = r["name"] == "Avariel" and self.b.levels[0]["class"] is not None and \
                self.d.classes[self.b.levels[0]["class"]]["name"] == "Paladin"
            if not paladin_one:
                note = f" ({rule['note']})" if rule.get("note") else ""
                out.append(Problem(1, "error", f"{r['name']} can't be {ALIGNMENT_NAMES[al]}: the wiki says "
                                               f"{rule['wiki']}{note}.", "alignment"))
        # Gith by their Heritage (wiki). PGCC (user, 2026-12-25): a Lawful Evil one was offered only Githyanki; Lawful Neutral took Githzerai
        gith = {"Githyanki": ("can't be Good", "G"), "Githzerai": ("must be Neutral on at least one side", "N")}.get(self.bloodline_name())
        if gith and al and ((gith[1] in al) if gith[1] == "G" else ("N" not in al)):
            out.append(Problem(1, "error", f"A {self.bloodline_name()} {gith[0]}, so not {ALIGNMENT_NAMES[al]}.", "alignment"))
        status = self.b.status or "Free"
        if rule and status in ("Slave", "Outcast") and not rule[status.lower()]:
            who = ", ".join(k for k, v in self.d.race_rules.items() if v[status.lower()])
            out.append(Problem(1, "error", f"{r['name']} can't start as {'a ' if status == 'Slave' else 'an '}"
                                           f"{status} (the wiki lists: {who}).", "status"))
        if status == "Outcast" and al and al[1] == "G":
            out.append(Problem(1, "error", "Outcasts must be non-good.", "status"))
        return out

    def faith_problems(self):
        """Alignment against each class, and the deity rules for religious classes (wiki Deity Basics)."""
        out = []
        al = self.b.alignment
        names = self.build_class_names()
        firsts = {}
        for lv in range(1, self.last_level() + 1):
            firsts.setdefault(self.b.levels[lv - 1]["class"], lv)
        if not al and any(self.d.classes[c].get("align_restrict") not in (None, "0x00") for c in firsts):
            out.append(Problem(1, "warning", "Pick an alignment: some of your classes have alignment rules.",
                               "alignment"))
        for cid, lv in firsts.items():
            k = self.d.classes[cid]
            if al and not alignment_allowed(k, al):
                out.append(Problem(lv, "error", f"{k['name']} can't be {ALIGNMENT_NAMES[al]}.", "alignment"))
            elif al and k["name"] == "Pale Master" and al[1] == "N":
                out.append(Problem(lv, "warning", "A neutral Pale Master costs a Normal award (offered at the first "
                                   "Pale Master level; not if an award was spent at creation).", "alignment"))
        religious = [n for n in names if n in DIVINE_CLASSES]
        deity = self.d.deities.get(self.b.deity) if self.b.deity else None
        if religious and not deity:
            out.append(Problem(1, "warning", f"Pick a deity ({', '.join(sorted(religious))} follow one).", "deity"))
        if deity and religious:
            ca = [x.strip() for x in (deity.get("ClericAlign") or "").split(",") if x.strip()]
            bound = [n for n in religious if n in ("Cleric", "Paladin", "Druid")]
            if al and ca and bound and al not in ca:
                out.append(Problem(1, "error", f"{deity['Name']} accepts {', '.join(ca)} "
                                               f"{'/'.join(bound)}s, not {al}.", "deity"))
            if not self.deity_race_ok(deity) and any(n in ("Cleric", "Paladin", "Druid", "Blackguard")
                                                     for n in religious):
                out.append(Problem(1, "error", f"{deity['Name']} is a {deity['Race']} deity (Gift of Devotion "
                                               "would lift this). Check the wiki if your race counts.", "deity"))
            if "Paladin" in names and deity["Name"] not in self.d.deity_rules.get("paladin", []):
                out.append(Problem(1, "error", f"Paladins must follow a Paladin deity; {deity['Name']} isn't one.",
                                   "deity"))
            if "Druid" in names and deity["Name"] not in self.d.deity_rules.get("druid", []):
                out.append(Problem(1, "warning", f"{deity['Name']} isn't a Druid deity: without one a Druid "
                                                 "can't cast all their spells.", "deity"))
            if deity["Name"] in HERESIES and "Gift of Devotion" not in self.b.gifts and not (
                    deity["Name"] == "Freth Faith" and (self.race() or {}).get("name") == "Drow"):
                out.append(Problem(1, "error", f"{deity['Name']} is a heresy: religious classes need Gift of "
                                               "Devotion.", "deity"))
        if "Cleric" in names:
            doms = [x for x in self.b.domains if x]
            if len(doms) < 2:
                out.append(Problem(1, "warning", "Pick two Cleric domains.", "domains"))
            if len(set(doms)) != len(doms):
                out.append(Problem(1, "error", "The same domain twice.", "domains"))
            banned = set(deity.get("BannedDomains") or []) if deity else set()
            for x in doms:
                if x in banned:
                    out.append(Problem(1, "error", f"{deity['Name']} bans the {x} domain: the game replaces it "
                                                   "with a random one.", "domains"))
        # wiki Category:Race: a Shadovar can't be a Druid or a Wild Mage (PGCC, user, 2026-12-26: a True Neutral Human Druid isn't offered it)
        for t in self.race_traits():
            path = (getattr(self.b, "overrides", None) or {}).get("arcane_path")
            for x in [c for c in t.get("no_class", []) if c in names] + [c for c in t.get("no_path", []) if c == path]:
                out.append(Problem(1, "error", f"A {self.race()['name']} can't be a {x}.", "class"))
        if (self.race() or {}).get("name") == "Arctic Dwarf" and deity and race_family(deity.get("Race")) == "dwarf" and \
                any(c in DIVINE_CLASSES for c in names):
            # wiki Arctic Dwarf page: "Cannot worship the Mordinsamman if Divine Classes are present". The PGCC allows it (user,
            # 2026-12-26: a Shield Dwarf Cleric of Moradin was offered Arctic Dwarf), but the live servers are stricter about gods: a warning, so it can be picked (the user's choice)
            out.append(Problem(1, "warning", "An Arctic Dwarf with a divine class can't follow the dwarven gods (the Mordinsamman), says "
                                             "the wiki. The PGCC lets you, but the game servers may refuse it.", "deity"))
        if (getattr(self.b, "overrides", None) or {}).get("arcane_path") == "Shadow Mage":
            # wiki Shadow Mage page: a Wizard (not an Evoker) or Sorcerer path; non-good; no Druid; a Shadow Weave deity
            if not ({"Wizard", "Sorcerer"} & set(names)):
                out.append(Problem(1, "error", "The Shadow Mage path needs Wizard or Sorcerer levels.", "class"))
            if self.b.alignment and self.b.alignment[1] == "G":
                out.append(Problem(1, "error", "A Shadow Mage can't be good.", "alignment"))
            if "Druid" in names:
                out.append(Problem(1, "error", "A Shadow Mage can't take Druid levels.", "class"))
            if (self.b.school or "").startswith("Evoc"):
                out.append(Problem(1, "error", "An Evoker can't be a Shadow Mage (Evocation is barred).", "school"))
            dd = self.d.deities.get(self.b.deity) if self.b.deity else None
            if dd is not None and not dd.get("ShadowMagic"):
                out.append(Problem(1, "warning", f"{self.b.deity} doesn't grant the Shadow Weave: a Shadow Mage needs a "
                                                 "Shadow Weave patron (or to attune to one) to cast.", "deity"))
        if (getattr(self.b, "overrides", None) or {}).get("arcane_path") == "Wild Mage":
            # wiki Wild Mage page: a Wizard path, General school only; Wizard must be the main casting class
            if "Wizard" not in names:
                out.append(Problem(1, "error", "The Wild Mage path needs Wizard levels.", "class"))
            elif self.b.school and self.b.school != "General":
                out.append(Problem(1, "error", "A Wild Mage can't be a specialist (General school only).", "school"))
            cw = self.classes_up_to(MAX_LEVEL).get(self.d.class_by_name["Wizard"]["id"], 0)
            if cw and 2 * cw <= self.last_level():
                out.append(Problem(1, "warning", "Wild Mage abilities need Wizard as the main class (most levels).", "class"))
        if "Wizard" in names and not self.b.school:
            out.append(Problem(1, "info", "Pick a Wizard school (General if none).", "school"))
        return out

    def gift_allowance(self):
        """(major, minor) Gifts this race may take (wiki Gifts page, by base ECL), or None if unknown."""
        r = self.race()
        if not r:
            return None
        t = self.template()
        names = ([t[0]] if t else []) + [r["name"]]       # an award subrace has its own row (Aasimar, Rakshasa...)
        for want in names:
            for row in self.d.gifts.get("allowance", []):
                for name in row["races"]:
                    if name == want or (name in want and name.startswith("Half-")):
                        return row["major"], row["minor"]
        return None

    def gifts_open(self, i):
        """Names of the Gifts that pick i (0-2) can be, next to the other picks; every Gift if the race isn't known."""
        gifts = self.d.gifts.get("gifts", [])
        allow = self.gift_allowance()
        major = {g["name"] for g in gifts if g.get("major")}
        others = [g for k, g in enumerate(self.b.gifts) if k != i]
        room = allow is None or len(others) < sum(allow)
        room_major = room and (allow is None or sum(g in major for g in others) < allow[0])
        return [g["name"] for g in gifts if g["name"] not in others and (room_major if g.get("major") else room)]

    def gift_warning(self):
        """What's wrong with the Gifts picked, to show beside them ("" if nothing)."""
        return " ".join(x.text for x in self.gift_problems() if x.where == "gifts" and x.kind == "error")

    def template_problems(self):
        out = []
        ov = getattr(self.b, "overrides", None) or {}
        name = ov.get("template")
        if not name:
            return out
        t = self.d.templates["templates"].get(name)
        r = self.race()
        if not t or not r:
            return out
        if r["name"] not in self.template_bases(name):
            out.append(Problem(1, "error", f"{name} can't be made from a {r['name']}: pick one of "
                                           f"{', '.join(self.template_bases(name))}.", "race"))
        al = self.b.alignment
        if t.get("alignment") and al and al not in t["alignment"]:
            if len(t["alignment"]) == 6:        # Fey'ri: non-good (wiki)
                out.append(Problem(1, "error", f"A {name} can't be Good, so not {ALIGNMENT_NAMES[al]}.", "alignment"))
            else:
                out.append(Problem(1, "error", f"{name} must be " +
                                   " or ".join(ALIGNMENT_NAMES[a] for a in t["alignment"]) + ".", "alignment"))
        if t.get("heritages"):
            h = self.heritage()
            if not h:
                out.append(Problem(1, "warning", f"{name}: pick a Heritage (under Race).", "race"))
            elif h[1].get("not") and al and h[1]["not"] in ALIGNMENT_NAMES.get(al, ""):
                out.append(Problem(1, "error", f"The {h[0]} Heritage can't be {h[1]['not']}.", "alignment"))
        if t.get("award"):
            out.append(Problem(1, "info", f"{name}: needs a {t['award']}.", "race"))
        for what in [t] + ([self.heritage()[1]] if self.heritage() else []):
            if what.get("unchecked"):
                out.append(Problem(1, "info", f"{name}: {what['unchecked']}, not checked in game yet.", "race"))
                break
        return out

    def gift_problems(self):
        out = self.template_problems()
        r = self.race()
        if r and r["name"] in PLAIN_RACES:
            out.append(Problem(1, "error", f"Arelith has no plain {r['name']}: pick a subrace (for example "
                                           f"{PLAIN_RACES[r['name']]}).", "race"))
        info = {g["name"]: g for g in self.d.gifts.get("gifts", [])}
        majors = [g for g in self.b.gifts if info.get(g, {}).get("major")]
        minors = [g for g in self.b.gifts if g in info and not info[g].get("major")]
        if len(set(self.b.gifts)) != len(self.b.gifts):
            out.append(Problem(1, "error", "The same Gift twice.", "gifts"))
        allow = self.gift_allowance()
        if allow:
            mj, mn = allow
            if len(majors) > mj:
                out.append(Problem(1, "error", f"Too many Major Gifts: this race takes {mj} Major and {mn} Minor.", "gifts"))
            elif len(minors) > mn + (mj - len(majors)):
                out.append(Problem(1, "error", f"Too many Gifts: this race takes {mj} Major and {mn} Minor "
                                               "(a Minor may replace a Major).", "gifts"))
        return out

    def describe_requirements(self, fid):
        """A feat's requirements as short lines of text."""
        f = self.d.feats.get(fid)
        if not f:
            return []
        req, out = feat_requires(self.d, f), []
        if req.get("feats"):
            out.append("Feats: " + ", ".join(self.d.feat_name(x) for x in req["feats"]))
        anyf = list(dict.fromkeys(self.d.stand_in.get(x, x) for x in req.get("any_feat", [])))
        if len(anyf) == 1:
            out.append("Feat: " + self.d.feat_name(anyf[0]))
        elif anyf:
            out.append("One of: " + ", ".join(self.d.feat_name(x) for x in anyf))
        if req.get("bab"):
            out.append(f"Base attack bonus {req['bab']}")
        for a, v in req.get("abilities", {}).items():
            out.append(f"{a} {v}")
        for sid, rk in req.get("skills", []):
            sk = self.d.skills.get(sid, {}).get("name", f"skill {sid}")
            out.append(f"{sk} {rk} ranks" if rk else f"{sk} (trained)")
        if req.get("level"):
            cn = self.d.classes.get(req.get("level_class"), {}).get("name") if req.get("level_class") is not None else None
            out.append(f"{cn} level {req['level']}" if cn else f"Character level {req['level']}")
        if req.get("fort"):
            out.append(f"Base Fortitude {req['fort']}")
        if req.get("spell_level") and req["spell_level"] < 100:
            out.append(f"Spell level {req['spell_level']}")
        if req.get("epic"):
            out.append("Epic (level 21+)")
        return out

    # the base race a subrace counts as for class race requirements (RACIAL_TYPE_ELF = 1 ...): the Arcane Archer
    # wiki lists moon, sun, wood, wild elves and drow as elves
    BASE_RACE_IDS = {"Dwarf": 0, "Elf": 1, "Gnome": 2, "Halfling": 3, "Half-Elf": 4, "Half-Orc": 5, "Human": 6}

    def base_race_id(self):
        r = self.race()
        if not r:
            return None
        n = r["name"]
        if n in self.BASE_RACE_IDS:
            return self.BASE_RACE_IDS[n]
        if "Half-Elf" in n:
            return 4
        if "Elf" in n or n in ("Drow", "Avariel"):
            return 1
        if "Dwarf" in n or n == "Duergar":
            return 0
        if "Gnome" in n or n == "Svirfneblin":
            return 2
        if "Halfling" in n:
            return 3
        return r["id"]

    def _class_requirements(self, cid, level):
        """A class's requirements, checked when it's first taken at `level`: feats, BAB, skills, and (from the
        game's class tables) classes it can't be mixed with, classes it needs levels in, races, spell level."""
        out = []
        k = self.d.classes[cid]
        owned = self.owned_before(level)
        name = k["name"]
        feat_or, feat_or_label = [], None
        before = self.classes_up_to(level - 1) if level > 1 else {}
        class_or, races = [], []
        cname = lambda i: self.d.classes.get(i, {}).get("name", f"class {i}")
        if name == "Commoner" and level > 1:      # wiki Commoner page: "must be taken at level 1"
            out.append(Problem(level, "error", "Commoner must be your level 1 class (only Specialist can be added "
                                               "later; Harper / Zhentarim classes by DM application).", "class"))
        for r in k.get("requires", []):
            t, a, bb = r.get("type"), r.get("a"), r.get("b")
            try:
                ai = int(a) if a is not None else None
            except ValueError:
                ai = None
            if t == "FEAT" and ai is not None and ai not in owned:
                out.append(Problem(level, "error", f"{name} needs {self.d.feat_name(ai)} first.", "class"))
            elif t == "FEATOR" and ai is not None:
                feat_or.append(ai)
            elif t == "CLASSNOT" and ai is not None and before.get(ai):
                out.append(Problem(level, "error", f"{name} can't be taken with {cname(ai)}.", "class"))
            elif t == "CLASSOR" and ai is not None:
                class_or.append(ai)
            elif t == "RACE" and ai is not None:
                races.append(ai)
            elif t == "ARCSPELL" and ai is not None and self.arcane_caster_levels(level - 1) is not None:
                # PGCC (the user, 2026-12-16): Pale Master's "Arcane Spellcasting: Level 3" is taken at character
                # level 4 after Wizard 3 (2nd level spells), so it counts levels in an arcane casting class
                have = self.arcane_caster_levels(level - 1)
                if have < ai:
                    out.append(Problem(level, "error", f"{name} needs {ai} levels in an arcane spellcasting class "
                                                       f"first (you'd have {have}).", "class"))
            elif t in ("ARCSPELL", "SPELL") and ai is not None:
                have = self.arcane_spell_level(level - 1) if t == "ARCSPELL" else self.spell_level(level - 1)
                kind = "arcane " if t == "ARCSPELL" else ""
                if have is None:
                    out.append(Problem(level, "info", f"{name} needs {kind}spells of level {ai}: check your "
                                                      f"casting class can cast them by then.", "class"))
                elif have < ai:
                    out.append(Problem(level, "error", f"{name} needs {kind}spells of level {ai} first "
                                                       f"(you'd cast up to {have}).", "class"))
            elif t == "BAB" and ai is not None and self.bab(level - 1) < ai:
                out.append(Problem(level, "error", f"{name} needs BAB {ai} first.", "class"))
            elif t == "SKILL" and ai is not None:
                need = int(bb or 0)
                if self.reachable_ranks(ai, level - 1) < need:
                    sk = self.d.skills.get(ai, {}).get("name", f"skill {ai}")
                    out.append(Problem(level, "error", f"{name} needs {need} ranks of {sk} first.", "class"))
            elif t == "VAR":
                label = r.get("label") or ""
                if label == "ScriptVar" or r.get("a") == "2da_allowcom":
                    continue        # the module's on/off switch for the class, not a player requirement
                                    # (Commoner's switch is mislabelled CLASS_TYPE_FIGHTER in its table)
                if label == "IntelligenceCheck":      # Loremaster: base Intelligence 16 (wiki)
                    have = self.abilities(level - 1 if level > 1 else 1)["Int"]
                    if have < 16:
                        out.append(Problem(level, "error", f"{name} needs base Intelligence 16 "
                                                           f"(you'd have {have}).", "class"))
                    continue
                out.append(Problem(level, "info", f"{name} also has a server-checked requirement "
                                                  f"({label or a}): see the wiki and the PGCC.", "class"))
        if name == "Specialist" and level <= 20:
            # wiki Specialist page: 20 character levels first (an epic-only class)
            out.append(Problem(level, "error", "Specialist needs 20 character levels first (it's epic only).", "class"))
        if name == "Shifter":
            # wiki Shifter page: a Prestige Class token from the DMs (an Astrolabe request; 40 / 50 RPR can ask directly)
            out.append(Problem(level, "info", "Shifter needs a Prestige Class token from the DMs (Astrolabe request; "
                                              "heavily monitored).", "class"))
        if name == "Shadowdancer":
            # the game's class text / wiki: Dodge, Mobility, Hide 10, Move Silently 8, Tumble 5 - OR the Shadow Magic
            # feat (Shadow Mage 2); classes.json only has the script switch
            if not any(self.d.feat_name(f) == "Shadow Magic" for f in owned):
                miss = [f for f in ("Dodge", "Mobility") if not any(self.d.feat_name(x) == f for x in owned)]
                for sk, need in (("Hide", 10), ("Move Silently", 8), ("Tumble", 5)):
                    s = self.d.skill_by_name.get(sk)
                    if s and (self.reachable_ranks(s["id"], level - 1) < need or self.b.skills.get(sk, 0) < need):
                        miss.append(f"{need} ranks of {sk}")
                if miss:
                    out.append(Problem(level, "error", f"Shadowdancer needs {', '.join(miss)} first (or the Shadow "
                                                       "Magic feat).", "class"))
        if class_or and not any(before.get(c) for c in class_or):
            out.append(Problem(level, "error", f"{name} needs levels in one of: " +
                               ", ".join(cname(c) for c in class_or) + ".", "class"))
        if races and self.race() and self.base_race_id() not in races:
            rn = {v: n for n, v in self.BASE_RACE_IDS.items()}
            out.append(Problem(level, "error", f"{name} is only for " +
                               " / ".join(rn.get(r, f"race {r}") for r in races) + " (and their subraces).", "class"))
        if feat_or and not any(f in owned for f in feat_or):
            out.append(Problem(level, "error", f"{name} needs one of: " +
                               ", ".join(self.d.feat_name(f) for f in feat_or[:6]) +
                               (" ..." if len(feat_or) > 6 else ""), "class"))
        return out

    # ------------------------------------------------------------ search
    def search_feats(self, text):
        """Feats whose name contains `text`, with where each comes from."""
        t = text.lower().strip()
        out = []
        if not t:
            return out
        for f in self.d.feats.values():
            if t in f["name"].lower():
                where = []
                for cid, (how, lvl) in sorted(self.d.feat_classes.get(f["id"], {}).items(),
                                              key=lambda x: self.d.classes[x[0]]["name"]):
                    cn = self.d.classes[cid]["name"]
                    where.append(f"{cn}: granted at {lvl}" if how == "granted" and lvl else f"{cn}: {how}")
                if f["all_classes"]:
                    where.insert(0, "anyone (general)")
                if f["name"] in ARELITH_REMOVED:
                    where = [f"not on Arelith: {ARELITH_REMOVED[f['name']]}"]
                if f["id"] in self.d.script_granted and not where:
                    where.append("given by Arelith's scripts (not a pick): see the wiki for when")
                out.append((f, where))
        return sorted(out, key=lambda x: x[0]["name"])
