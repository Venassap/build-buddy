"""Animal companions (Ranger, Druid): their numbers, the Ranger's companion training, and which does a job best.

Where it comes from:
- the animals themselves: the base game's creature files (data/companions.json, made by tools/companion_data.py)
- Arelith's changes: the wiki's Animal Companion page (read 2026-12-28, last edited 2026-11-12)
- the training: the feats' texts, the wiki's Ranger page and the Ranger news of 2026-11-05. The feats' own texts say +2 for the
  epic Str / Dex / Con, the menu's text, the wiki and the news +4: counted as +4
Checked against real companions before the Ranger changes (tests): the wiki's level 24 snapshot and a player's level 30 list
(forum, 2026-03-19). The Ranger's own changes and the training aren't checked in game yet.
"""
import json
import os

import bb_numbers as N
import damage as DM

HERE = os.path.dirname(os.path.abspath(__file__))
ANIMALS = json.load(open(os.path.join(HERE, "data", "companions.json"), encoding="utf-8"))

# wiki Animal Companion page: "if the summoning character has ranger levels"
RANGER = {"Badger": {"Str": 4, "Dex": 4, "Con": 4}, "Wolf": {"Dex": 4}, "Brown Bear": {"Str": -6}, "Boar": {"Str": -6},
          "Hawk": {"Dex": 4}, "Panther": {"Dex": 4}, "Giant Spider": {"Str": 6}, "Dire Wolf": {"Dex": 4}, "Dire Rat": {"Dex": 4}}
OWN_FINESSE = ("Hawk", "Panther", "Dire Rat")      # creature files: these scale with Dex and damage, the others Str and AC
GOOD_SAVES = {"Panther": ("Ref",), "Dire Rat": ("Ref",), "Giant Spider": ("Fort",)}     # the others are animals: Fort and Ref
SPECIAL = {
    "Badger": "Regeneration at high levels, and Tumble for AC. Pack Strike: fear (Will save).",
    "Wolf": "Pack Strike: 2d6 bleeding for 2 rounds.",
    "Brown Bear": "Most HP. Pack Strike: knockdown (against Discipline).",
    "Boar": "Pack Strike: knockdown (against Discipline).",
    "Hawk": "Can disarm. Pack Strike: disarm (against Discipline).",
    "Panther": "Sneak attacks: it needs you or a friend to flank with. Pack Strike can sneak attack too.",
    "Giant Spider": "Poison on its bite; immune to poison, disease and mind spells. Pack Strike: Widow's Kiss poison (Fort save).",
    "Dire Wolf": "One big bite. Pack Strike: 2d6 bleeding for 2 rounds.",
    "Dire Rat": "Disease on its bite. Pack Strike: Infestation of Maggots (Fort save).",
}
# training: name -> (epic?, category, what it gives as text)
TRAINING = {
    "Razor Instincts": (False, "Dodge Tank", "Lightning Reflexes, Evasion"),
    "Quickened Beast": (False, "Dodge Tank", "+2 Dex, Dodge"),
    "Iron Hide": (False, "Soak Tank", "Great Fortitude, Toughness"),
    "Hardy Beast": (False, "Soak Tank", "+2 Con, Strong Soul"),
    "Savage Assault": (False, "Weapon Master", "Weapon Specialization, Improved Critical"),
    "Mauling Beast": (False, "Weapon Master", "+2 Str, Cleave"),
    "Bestial Resolve": (False, "Anti Magic", "Iron Will, Still Mind"),
    "Primal Fortune": (False, "Anti Magic", "Luck of Heroes, +2 to all saves"),
    "Untouchable Hunter": (True, "Dodge Tank", "Epic Reflexes, Improved Evasion"),
    "Elusive Beast": (True, "Dodge Tank", "+4 Dex, Defensive Roll"),
    "Titanic Endurance": (True, "Soak Tank", "Epic Fortitude, Armor Skin"),
    "Unbreakable Beast": (True, "Soak Tank", "+4 Con, Epic Toughness I and II"),
    "Executioner's Fang": (True, "Weapon Master", "Epic Weapon Specialization, Overwhelming Critical"),
    "Rampaging Beast": (True, "Weapon Master", "+4 Str, Great Cleave"),
    "Unbroken Instinct": (True, "Anti Magic", "Epic Will, Slippery Mind"),
    "Apex Predator": (True, "", "Epic Prowess"),
}
BONUS = {"Dodge Tank": "Epic Dodge", "Soak Tank": "Epic Damage Reduction 9/-", "Weapon Master": "criticals x3",
         "Anti Magic": "Spellcraft 3 + its level"}
# ready-made training, the most useful first: at lower levels the first ones that fit are taken
STYLES = {
    "Weapon Master": ["Savage Assault", "Mauling Beast", "Quickened Beast", "Executioner's Fang", "Rampaging Beast", "Apex Predator", "Elusive Beast"],
    "Soak Tank": ["Hardy Beast", "Iron Hide", "Quickened Beast", "Unbreakable Beast", "Titanic Endurance", "Apex Predator", "Elusive Beast"],
    "Dodge Tank": ["Quickened Beast", "Razor Instincts", "Hardy Beast", "Elusive Beast", "Untouchable Hunter", "Apex Predator", "Unbreakable Beast"],
    "Anti Magic": ["Primal Fortune", "Bestial Resolve", "Hardy Beast", "Unbroken Instinct", "Apex Predator", "Unbreakable Beast", "Titanic Endurance"],
}
OWN, NONE = "My own picks", "No training"
DEFAULTS = {"style": "Weapon Master", "own": [], "ac": 40, "ab": 45, "flank": False, "marked": False}
ENEMY_ATTACKS, ENEMY_HIT = 4, 30        # "how long it lasts": four attacks a round, 5 AB apart, 30 damage each
LASTS = (f"Damage is the average a round. \"Lasts\" is how many rounds it stands against one enemy making {ENEMY_ATTACKS} attacks a round "
         f"for {ENEMY_HIT} each.")
NOTES = ("Damage and AC are without any spells on it. Pack Strike and poison aren't counted. The animals and their growth match real "
         "companions; the Ranger's changes (November 2026) are from the wiki, and neither they nor the training were checked in game yet.")


def level_of(classes):
    """The companion's level: Ranger and Druid levels together (KenC's patch); a Ranger gets one at 4."""
    r, d = classes.get("Ranger", 0), classes.get("Druid", 0)
    return min(30, r + d) if d or r >= 4 else 0


def tokens(ranger):
    """(training, epic training) picks at this Ranger level (wiki Ranger page)."""
    return sum(ranger >= x for x in (7, 13, 19)), sum(ranger >= x for x in (21, 24, 27, 30))


def picks(names, ranger):
    """The first of these that this Ranger level has tokens for."""
    out, left = [], list(tokens(ranger))
    for n in names:
        if n in TRAINING and n not in out and left[TRAINING[n][0]]:
            left[TRAINING[n][0]] -= 1
            out.append(n)
    return out


class Companion:
    """One animal at one level. ranger: the summoner's Ranger levels (0 for a Druid)."""

    def __init__(self, animal, level, ranger=0, training=(), fe=0, bane=False):
        self.animal, self.level, self.training = animal, level, list(training)
        row, t = ANIMALS[animal][level - 1], set(training)
        self.row, self.finesse = row, animal in OWN_FINESSE
        ab = dict(zip(("Str", "Dex", "Con", "Wis"), row["abil"]))
        ab["Dex" if self.finesse else "Str"] += level // 3             # wiki: +1 per 3 levels
        for a, v in (RANGER[animal] if ranger else {}).items():
            ab[a] += v
        for n, a, v in (("Mauling Beast", "Str", 2), ("Quickened Beast", "Dex", 2), ("Hardy Beast", "Con", 2),
                        ("Rampaging Beast", "Str", 4), ("Elusive Beast", "Dex", 4), ("Unbreakable Beast", "Con", 4)):
            ab[a] += v * (n in t)
        self.ab, self.mods = ab, {a: N.R.mod(v) for a, v in ab.items()}
        self.bonuses = [k for k in BONUS if "Apex Predator" in t and all(n in t for n, x in TRAINING.items() if x[1] == k)]
        hd, feats = row["hd"], set(row["feats"])
        self.hd = hd
        if "Iron Hide" in t:
            feats.add("Toughness")
        if "Unbreakable Beast" in t:
            feats |= {"Epic Toughness I", "Epic Toughness II"}
        # wiki: maximized hit points (d8 for every one of them, the lists say)
        self.hp = hd * max(1, 8 + self.mods["Con"] + ("Toughness" in feats)) + 20 * sum(f.startswith("Epic") for f in feats)
        # only the badger's file has Tumble, from 22 on, and Arelith maximizes its skills: AC 25 at 24, 27 at 30
        tumble = (hd + 3) // 5 if animal == "Badger" and level >= 22 else 0
        self.ac = 10 + self.mods["Dex"] + row["ac"] + (0 if self.finesse else level // 6) + tumble + 2 * ("Titanic Endurance" in t)
        low, epic = min(hd, 20), max(0, hd - 20)
        self.base_attacks = low * 3 // 4
        self.bab = self.base_attacks + (epic + 1) // 2
        good = GOOD_SAVES.get(animal, ("Fort", "Ref"))
        luck = 3 * ("Primal Fortune" in t)
        more = {"Fort": 2 * ("Iron Hide" in t) + ("Hardy Beast" in t) + 4 * ("Titanic Endurance" in t),
                "Ref": 2 * ("Razor Instincts" in t) + 4 * ("Untouchable Hunter" in t),
                "Will": 2 * ("Bestial Resolve" in t) + ("Hardy Beast" in t) + 4 * ("Unbroken Instinct" in t)}
        self.saves = {k: (2 + low // 2 if k in good else low // 3) + epic // 2 + self.mods[a] + luck + more[k]
                      for k, a in (("Fort", "Con"), ("Ref", "Dex"), ("Will", "Wis"))}
        self.attacks = max(1, min(4, -(-self.base_attacks // 5)))
        # all of them have Weapon Finesse now (wiki). The bite's and claws' enhancement counts in combat, not on the sheet
        self.sheet_ab = self.bab + max(self.mods["Str"], self.mods["Dex"]) + ("Apex Predator" in t)
        self.attack = self.sheet_ab + row["enh"]
        self.magic = level // 6 if self.finesse else 0          # wiki: +1 damage per 6 levels (magical, the lists say)
        self.flat = self.mods["Str"] + row["enh"] + self.magic + 2 * ("Savage Assault" in t) + 4 * ("Executioner's Fang" in t)
        self.threat = 19 if "Savage Assault" in t else 20
        self.mult = 3 if "Weapon Master" in self.bonuses else 2
        self.over = 3.5 * (self.mult - 1) if "Executioner's Fang" in t else 0
        self.fe, self.bane = fe // 2, bane               # Beast-Master: half the Favored Enemy and Bane of Enemies bonuses

    def dice(self, i):
        """The attack's weapon: claw, claw, bite in turn."""
        return self.row["weapons"][i % len(self.row["weapons"])]

    def damage(self, ac, flank=False, marked=False):
        """Average damage a round against this AC."""
        total, once = 0, (3.5 * self.row["sneak"] if flank else 0) + (3.5 if marked and self.bane else 0)
        for i in range(self.attacks):
            hits, crits = DM.chances(self.attack - 5 * i + (marked and self.bane), ac, self.threat)
            hit = max(1, N.dice_average(self.dice(i)) + self.flat + (self.fe if marked else 0))
            total += hits * (hit + once) + crits * (hit * (self.mult - 1) + self.over)
        return total

    def lasts(self, ab):
        """Rounds it stands against one enemy with this attack bonus (ENEMY_ATTACKS, ENEMY_HIT)."""
        p = [min(19, max(1, 21 + ab - 5 * i - self.ac)) / 20 for i in range(ENEMY_ATTACKS)]
        hits = sum(p)
        if "Dodge Tank" in self.bonuses:                 # Epic Dodge: the first attack that would hit is avoided
            miss = 1
            for x in p:
                miss *= 1 - x
            hits -= 1 - miss
        taken = hits * (ENEMY_HIT - 9 * ("Soak Tank" in self.bonuses)) - self.row["regen"]
        return self.hp / max(taken, 0.1)

    def lines(self):
        """[(what, value)] for the details."""
        seq = "/".join(f"{self.sheet_ab - 5 * i:+d}" for i in range(self.attacks))
        say, enh, sneak = self.ab, self.row["enh"], self.row["sneak"]
        weapons = list(dict.fromkeys(self.row["weapons"]))
        out = [("Str / Dex / Con", f"{say['Str']} / {say['Dex']} / {say['Con']}"), ("HP", str(self.hp)), ("AC", str(self.ac)),
               ("Attack", seq + (f", and +{enh} in combat from its weapon" if enh else "")),
               ("A hit", " or ".join(weapons) + f" {self.flat:+d}" + (f", plus {sneak}d6 sneak attack" if sneak else "")),
               ("Criticals", f"{'19-20' if self.threat == 19 else '20'} / x{self.mult}"),
               ("Fort / Ref / Will", " / ".join(str(v) for v in self.saves.values()))]
        if self.row["regen"]:
            out.append(("Regeneration", f"+{self.row['regen']}"))
        if self.training:
            out.append(("Training", ", ".join(self.training)))
        if self.bonuses:
            out.append(("Completion bonus", ", ".join(BONUS[k] for k in self.bonuses)))
        return out + [("Good to know", SPECIAL[self.animal])]


def setup(build):
    """What's kept with the build, on top of the defaults."""
    kept = (getattr(build, "overrides", None) or {}).get("companion")
    return dict(DEFAULTS, **{k: v for k, v in (kept if isinstance(kept, dict) else {}).items() if k in DEFAULTS})


def save(build, **changes):
    """Keep a change with the build. Numbers out of reason and unknown training are refused."""
    s = setup(build)
    s.update({k: v for k, v in changes.items() if k in DEFAULTS})
    if s["style"] not in styles():
        raise ValueError(s["style"])
    s["own"] = [x for x in s["own"] if x in TRAINING]
    for k in ("ac", "ab"):
        s[k] = min(200, max(1, int(s[k])))
    build.overrides["companion"] = s


def styles():
    return list(STYLES) + [OWN, NONE]


class Table:
    """All nine for a build, at a character level."""

    def __init__(self, nums, build):
        self.s = s = setup(build)
        cls = nums.classes
        self.ranger, self.level = cls.get("Ranger", 0), level_of(cls)
        self.beast = self.ranger > 0 and nums.has("Ranger Spec: Beast-Master")
        self.tokens = tokens(self.ranger)
        want = s["own"] if s["style"] == OWN else STYLES.get(s["style"], [])
        self.training = picks(want, self.ranger)
        self.rows = []
        if not self.level:
            return
        for a in ANIMALS:
            c = Companion(a, self.level, self.ranger, self.training, nums.fe_bonus() if self.beast else 0,
                          self.beast and nums.has("Bane of Enemies"))
            self.rows.append((c, c.damage(s["ac"], s["flank"], s["marked"] and self.beast), c.lasts(s["ab"])))
        self.rows.sort(key=lambda x: -x[1])

    def best(self):
        """[(job, animal, why)]: the winner of each, with any as good as level with it (within 3%)."""
        out = []
        for job, key, say, near in (("Most damage", lambda r: r[1], "about {:.0f} a round", 0.97),
                                    ("Lasts longest", lambda r: r[2], "about {:.1f} rounds", 0.97),
                                    ("Highest AC", lambda r: r[0].ac, "AC {}", 1), ("Most HP", lambda r: r[0].hp, "{} HP", 1)):
            rows = sorted(self.rows, key=key, reverse=True)
            top = key(rows[0])
            out.append((job, " and ".join(r[0].animal for r in rows if key(r) >= top * near), say.format(top)))
        return out

    def about(self):
        a, b = self.tokens
        what = f"Level {self.level} companions" + (f", with {a} training" + (f" and {b} epic training picks" if b else
                                                   f" pick{'s' * (a > 1)}") if a else "")
        return what + "." + ("" if self.ranger else " Companion training is for Rangers.")
