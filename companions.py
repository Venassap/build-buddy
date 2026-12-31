"""Animal companions (Ranger, Druid): their numbers, the Ranger's companion training, and which does a job best.

Where it comes from:
- the animals themselves: the base game's creature files (data/companions.json, made by tools/companion_data.py)
- Arelith's changes: the wiki's Animal Companion page (read 2026-12-28, last edited 2026-11-12)
- the training: the feats' texts, the wiki's Ranger page and the Ranger news of 2026-11-05. The feats' own texts say +2 for the
  epic Str / Dex / Con, the menu's text, the wiki and the news +4: counted as +4
- what the live game really does: PGCC tests 2026-12-29, all nine animals with a Ranger 30, a Boar from level 4 to 30, four full
  sets of training, Beast-Master, and a Druid 30's Boar, Giant Spider and Dire Wolf. A Druid's match the wiki; a Ranger's are
  bugged. The user wants the live game's numbers, bugs and all (2026-12-31): live=False gives what the wiki describes.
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
# PGCC 2026-12-29: the game adds those twice, but gives the Panther nothing, and both wolves lose 20 Dex instead of gaining 4.
# The wolves were only seen at 30: that the loss grows with their level, as their Dex does, is a guess
WOLVES_LOSE = 20
NOTHING = ("Panther",)
# creature size: attack and AC in a fight (the log), not on the sheet. PGCC 2026-12-29; the Hawk's AC wasn't pinned down
SIZE = {"Brown Bear": -1, "Dire Wolf": -1, "Giant Spider": -1, "Dire Rat": 1, "Hawk": 1, "Badger": 2}
OWN_FINESSE = ("Hawk", "Panther", "Dire Rat")      # creature files: these scale with Dex and damage, the others Str and AC
GOOD_SAVES = {"Panther": ("Ref",), "Dire Rat": ("Ref",), "Giant Spider": ("Fort",)}     # the others are animals: Fort and Ref
SPECIAL = {
    "Badger": "In a fight it rages by itself: +9 Str and Con (tick it on the Buffs tab to count it). About 20 damage reduction at level 30 "
              "against the bears it was tested on, and regeneration. Pack Strike: fear (Will save).",
    "Wolf": "It howls to frighten enemies, and keeps howling instead of biting while they aren't afraid. Pack Strike: 2d6 bleeding for 2 rounds.",
    "Brown Bear": "Most HP. Pack Strike: knockdown (against Discipline).",
    "Boar": "Sometimes turns ferocious by itself: +3 attack. Pack Strike: knockdown (against Discipline).",
    "Hawk": "Can disarm, and has some damage reduction. Pack Strike: disarm (against Discipline).",
    "Panther": "Sneak attacks while the enemy is busy with you or a friend: they stop once it turns on the Panther. Pack Strike can sneak attack too.",
    "Giant Spider": "Poison on its bite; immune to poison, disease and mind spells. Pack Strike: Widow's Kiss poison (Fort save).",
    "Dire Wolf": "One big bite. Pack Strike: 2d6 bleeding for 2 rounds.",
    "Dire Rat": "Disease on its bite. Pack Strike: Infestation of Maggots (Fort save).",
}
# training: name -> (epic?, category, what it gives as text: in the live game, see RAISES)
TRAINING = {
    "Razor Instincts": (False, "Dodge Tank", "Lightning Reflexes, Evasion"),
    "Quickened Beast": (False, "Dodge Tank", "+4 Dex (wiki: +2), Dodge"),
    "Iron Hide": (False, "Soak Tank", "Great Fortitude, Toughness (far more HP than it should)"),
    "Hardy Beast": (False, "Soak Tank", "+4 Con (wiki: +2), Strong Soul"),
    "Savage Assault": (False, "Weapon Master", "Weapon Specialization, Improved Critical"),
    "Mauling Beast": (False, "Weapon Master", "+4 Str (wiki: +2), Cleave"),
    "Bestial Resolve": (False, "Anti Magic", "Iron Will, Still Mind"),
    "Primal Fortune": (False, "Anti Magic", "+5 to all saves with Luck of Heroes (wiki: +3)"),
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
DEFAULTS = {"animal": "", "style": "Weapon Master", "own": [], "ac": 40, "ab": 45, "flank": False, "foe": ""}
# who it's fighting (DEFAULTS "foe"). Only a Beast-Master's companion gets anything from the last two
FOES = {"": "Any enemy", "marked": "An enemy you marked", "favored": "Your favored enemy"}
ENEMY_ATTACKS, ENEMY_HIT = 4, 30        # "how long it lasts": four attacks a round, 5 AB apart, 30 damage each
LASTS = (f"Damage is the average a round. \"Lasts\" is how many rounds it stands against one enemy making {ENEMY_ATTACKS} attacks a round "
         f"for {ENEMY_HIT} each.")
BUGGED = "Ranger companions are bugged in the game right now. These are the numbers they really have, not the ones on the wiki."
NOTES = ("Buffs count when they're ticked under Animal companion, at the bottom of the Buffs tab. Damage reduction isn't counted in how "
         "long it lasts. Pack Strike (it needs your mark on the enemy, and you attacking too) and poison "
         "aren't counted. A Beast-Master's mark gives it half of your Favored Enemy and Bane of Enemies bonuses. Your own favored enemies give "
         "it double that in game, though its sheet shows it once, and a mark adds no more on top. Tested in the "
         "PGCC in December 2026: every animal at level 30, and the training on a Boar. Lower levels were only tested on the Boar: the "
         "Wolf's and Dire Wolf's Dex below 30 is a guess. When the game gets fixed, these numbers will change.")
# training that raises an ability. PGCC 2026-12-29: each gives +4 in game, the wiki says +2 for the ones that aren't epic
RAISES = {"Mauling Beast": "Str", "Quickened Beast": "Dex", "Hardy Beast": "Con", "Rampaging Beast": "Str", "Elusive Beast": "Dex",
          "Unbreakable Beast": "Con"}


# Buffs on the companion: ticked at the bottom of the Buffs tab, kept in build.buffs["companion"], and never on the player's own numbers.
# wiki Summoning_Changes (read 2026-12-30): most single target spells don't work on companions, only these, an area spell, or a runic
# sequencer; one sequencer at a time (wiki Runic_Sequencers: its spells, at the character's level, ability spells maximized).
# PGCC 2026-12-29, the Badger with Awaken, Greater Magic Fang, a greater druidic sequencer and its rage: every number on its sheet but
# Will (Awaken's Wisdom is a die roll) comes out as here. Its fourth attack (Awaken) and fifth (haste from the Ranger's own potion)
# were in the log.
# name: (one of a kind, where it's from, what it gives)
BUFFS = {
    "Greater Magic Fang": ("fang", "", ""),
    "Magic Fang": ("fang", "", "+1 attack and damage"),
    "Awaken": (None, "", ""),
    "Greater druidic sequencer": ("sequencer", "item", ""),
    "Lesser druidic sequencer": ("sequencer", "item", ""),
    "Greater arcane sequencer": ("sequencer", "item", "+7 AC, 50% concealment, damage reduction 30/+5, stops spells of level 4 and lower"),
    "Lesser arcane sequencer": ("sequencer", "item", "+7 AC, 50% concealment"),
    "Greater divine sequencer": ("sequencer", "item", "+1 attack; no negative energy, death magic or fear auras; True Seeing; protection from an alignment"),
    "Lesser divine sequencer": ("sequencer", "item", "+1 attack; no negative energy or fear auras; protection from an alignment"),
    "Haste": (None, "haste on you", "+1 attack a round: haste on you hastes it too"),
    "Bless": (None, "", "+1 attack"),
    "Prayer": (None, "", "+1 attack, damage and saves"),
    "Aura of Vitality": (None, "", "+4 Str, Dex and Con"),
    "Badger's rage": (None, "by itself", ""),
}
CAP = 12                    # an ability can go up by 12 at most (PGCC 2026-12-29: "Maximum Strength reached")
RAGE = 9                    # Str and Con, PGCC 2026-12-29 at level 30, calm and raging; not known below
BUFF_NOTES = ("Most spells can't be cast on a companion. These can, or they come from a runic sequencer: an item that puts a set of spells on "
              "it, one sequencer at a time. Ticking one changes your companion's numbers, never yours.\n\n"
              "Greater Magic Fang, Awaken, the greater druidic sequencer, haste and the rage were checked together on a Badger in the PGCC at "
              "level 30, December 2026. In game Greater Magic Fang gave +5 attack and damage, not the +10 its text says, and the AC fits +10. "
              "The rest is from the wiki and the game's texts, not tested on a companion.\n\n"
              "Not counted: Awaken's Wisdom (a die roll, so a little more Will), the AC haste may give, protection from an alignment, and songs "
              "or auras from you and your friends.")


def buffs_on(build):
    """The companion's buffs that count, in the order ticked: of two of a kind, the last one."""
    out = []
    for n in (getattr(build, "buffs", None) or {}).get("companion") or []:
        if n in BUFFS and n not in out:
            out = [x for x in out if not BUFFS[n][0] or BUFFS[x][0] != BUFFS[n][0]] + [n]
    return out


def tick(build, name, on):
    if name not in BUFFS:
        raise ValueError(name)
    now = [x for x in (build.buffs.get("companion") or []) if x != name] + [name] * bool(on)
    build.buffs["companion"] = now
    if not now:
        del build.buffs["companion"]


class Buffs:
    """What the ticked buffs give one build's companion. nums: the player's numbers, with gear and buffs."""

    def __init__(self, names, nums):
        r, d = nums.classes.get("Ranger", 0), nums.classes.get("Druid", 0)
        self.names, self.level, own = list(names), nums.level, max(r, d)
        self.fang_ac = max(1, min(10, own // 3))        # the text: +1 per 3 levels, to +10
        self.fang = min(5, self.fang_ac)                # PGCC 2026-12-29: +5 attack and damage at 30. Below that: the text, to 5
        self.bark = 3 if nums.level <= 6 else 4 if nums.level <= 12 else 5
        # the Ranger feats that make Awaken better (wiki Ranger page): Blood Lust from hard Con, Call of the Wild from Con with buffs
        self.regen = max(0, N.R.mod(nums.hard["Con"])) if nums.has("Blood Lust") else 0
        self.wild = max(0, nums.mods["Con"]) if nums.has("Call of the Wild") else None
        self.wild_sr = 15 + own // 2

    def text(self, name):
        if name == "Greater Magic Fang":
            return f"+{self.fang} attack and damage, +{self.fang_ac} AC"
        if name == "Awaken":
            return "+1 attack a round, +3 attack, +2 Str, +4 Con" + (f", regeneration +{self.regen} (Blood Lust)" if self.regen else "") + \
                (f", +{self.wild} AC and spell resistance {self.wild_sr} (Call of the Wild)" if self.wild is not None else "")
        if "druidic seq" in name:
            return f"+5 Str and Dex, +{self.bark} AC, damage reduction " + ("20/+5, Energy Buffer, Freedom of Movement" if "Greater" in name else "10/+5")
        if name == "Badger's rage":
            return f"+{RAGE} Str and Con in a fight" if self.level == 30 else "only tested at level 30, so it doesn't count below that"
        return BUFFS[name][2]


def buff_rows(data, build, nums):
    """The Buffs tab's Animal companion part, for the window and the web version; [] without a companion."""
    if not nums or not level_of(nums.classes):
        return []
    import spells as SP
    ticked, on, b = (build.buffs or {}).get("companion") or [], buffs_on(build), Buffs([], nums)
    out = []
    for name, (_, where, _) in BUFFS.items():
        kind = ""
        if not where:
            kind, where, _ = SP.source(data, nums, name)
            feat = {"Greater Magic Fang": 7, "Awaken": 15}.get(name)       # wiki Ranger page: free to use from these levels
            if kind != "own" and feat and nums.classes.get("Ranger", 0) >= feat:
                kind, where = "own", f"Ranger {feat}"
            if kind != "own" and name in ("Greater Magic Fang", "Magic Fang", "Awaken"):
                where = "Ranger / Druid"                        # only on the caster's own companion: no friend can help
        if name == "Badger's rage" and setup(build)["animal"] not in ("", "Badger") and name not in ticked:
            continue
        out.append({"name": name, "on": name in ticked, "replaced": name in ticked and name not in on, "own": kind == "own", "from": where,
                    "text": b.text(name)})
    return out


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
    """One animal at one level. ranger: the summoner's Ranger levels (0 for a Druid). live: as in the game, bugs and all;
    False: as the wiki describes it."""

    def __init__(self, animal, level, ranger=0, training=(), fe=0, bane=False, live=True, buffs=None):
        self.animal, self.level, self.training, self.live = animal, level, list(training), live
        row, t = ANIMALS[animal][level - 1], set(training)
        self.row, self.finesse = row, animal in OWN_FINESSE
        ab = dict(zip(("Str", "Dex", "Con", "Wis"), row["abil"]))
        ab["Dex" if self.finesse else "Str"] += level // 3             # wiki: +1 per 3 levels
        if ranger and live and animal in ("Wolf", "Dire Wolf"):
            ab["Dex"] -= WOLVES_LOSE * level // 30
        elif ranger and not (live and animal in NOTHING):
            for a, v in RANGER[animal].items():
                ab[a] += v * (2 if live else 1)
        for n, a in RAISES.items():
            ab[a] += (4 if live or TRAINING[n][0] else 2) * (n in t)
        self.ab, self.mods = ab, {a: N.R.mod(v) for a, v in ab.items()}
        self.bonuses = [k for k in BONUS if "Apex Predator" in t and all(n in t for n, x in TRAINING.items() if x[1] == k)]
        hd, feats = min(30, row["hd"]), set(row["feats"])      # the Wolf's file has 31 at 30, its sheet 30 (PGCC 2026-12-29)
        self.hd = hd
        if "Iron Hide" in t:
            feats.add("Toughness")
        if "Unbreakable Beast" in t:
            feats |= {"Epic Toughness I", "Epic Toughness II"}
        # wiki: maximized hit points (d8 for every one of them, the lists say)
        epics = 20 * sum(f.startswith("Epic") for f in feats)
        self.hp = hd * max(1, 8 + self.mods["Con"] + ("Toughness" in feats)) + epics
        if live and "Iron Hide" in t:       # PGCC 2026-12-29: 19 of 19 levels fit. All but the hit dice counts twice, and 30 more
            self.hp += hd * (self.mods["Con"] + 1) + epics + 30
        # every one of them has full Tumble (PGCC 2026-12-29: 33 ranks at 30; the Boar's AC fits it at 4, 7 and 13 too)
        self.tumble = (hd + 3) // 5
        self.ac = 10 + self.mods["Dex"] + row["ac"] + (0 if self.finesse else level // 6) + self.tumble + 2 * ("Titanic Endurance" in t)
        self.regen, self.hidden = row["regen"], False       # hidden: 50% concealment
        self.size = SIZE.get(animal, 0)
        self.true_ac = self.ac + self.size
        low, epic = min(hd, 20), max(0, hd - 20)
        self.base_attacks = low * 3 // 4
        self.bab = self.base_attacks + (epic + 1) // 2
        good = GOOD_SAVES.get(animal, ("Fort", "Ref"))
        luck = (5 if live else 3) * ("Primal Fortune" in t)     # PGCC 2026-12-29: +5, its +2 to all saves counts twice
        more = {"Fort": 2 * ("Iron Hide" in t) + ("Hardy Beast" in t) + 4 * ("Titanic Endurance" in t),
                "Ref": 2 * ("Razor Instincts" in t) + 4 * ("Untouchable Hunter" in t),
                "Will": 2 * ("Bestial Resolve" in t) + ("Hardy Beast" in t) + 4 * ("Unbroken Instinct" in t)}
        self.saves = {k: (2 + low // 2 if k in good else low // 3) + epic // 2 + self.mods[a] + luck + more[k]
                      for k, a in (("Fort", "Con"), ("Ref", "Dex"), ("Will", "Wis"))}
        self.attacks = max(1, min(4, -(-self.base_attacks // 5)))
        # all of them have Weapon Finesse now (wiki). The bite's and claws' enhancement counts in combat, not on the sheet
        extra = self._buff(buffs) if buffs else (0, 0)
        self.sheet_ab = extra[0] + self.bab + max(self.mods["Str"], self.mods["Dex"]) + ("Apex Predator" in t)
        self.attack = self.sheet_ab + row["enh"] + self.size
        self.magic = level // 6 if self.finesse else 0          # wiki: +1 damage per 6 levels (magical, the lists say)
        self.flat = extra[1] + self.mods["Str"] + row["enh"] + self.magic + 2 * ("Savage Assault" in t) + 4 * ("Executioner's Fang" in t)
        self.threat = 19 if "Savage Assault" in t else 20
        self.mult = 3 if "Weapon Master" in self.bonuses else 2
        self.over = 3.5 * (self.mult - 1) if "Executioner's Fang" in t else 0
        self.wiki = Companion(animal, level, ranger, training, fe, bane, False, buffs) if live and ranger else None
        self.fe, self.bane = fe // 2, bane               # Beast-Master: half the Favored Enemy and Bane of Enemies bonuses

    def _buff(self, b):
        """The ticked buffs, on its abilities, HP, AC, saves and attacks. Returns (attack, damage) to add."""
        on, up = set(b.names), dict.fromkeys(("Str", "Dex", "Con"), 0)
        for name, more in (("Awaken", {"Str": 2, "Con": 4}), ("Greater druidic sequencer", {"Str": 5, "Dex": 5}),
                           ("Lesser druidic sequencer", {"Str": 5, "Dex": 5}), ("Aura of Vitality", {"Str": 4, "Dex": 4, "Con": 4}),
                           ("Badger's rage", {"Str": RAGE, "Con": RAGE} if self.animal == "Badger" and self.level == 30 else {})):
            for a in more if name in on else ():
                up[a] += more[a]
        was = dict(self.mods)
        for a, v in up.items():
            self.ab[a] += min(CAP, v)
            self.mods[a] = N.R.mod(self.ab[a])
        fang, awake, prayer = "Greater Magic Fang" in on, "Awaken" in on, "Prayer" in on
        self.hp += self.hd * (self.mods["Con"] - was["Con"])            # once, Iron Hide or not (PGCC: 1130, raging 1280)
        ac = self.mods["Dex"] - was["Dex"] + b.fang_ac * fang + (b.wild or 0) * awake + \
            b.bark * any("druidic seq" in x for x in on) + 7 * any("arcane seq" in x for x in on)
        self.ac += ac                       # arcane: Mage Armor's four and Shield's 4 deflection, which replaces Mage Armor's 1
        self.true_ac += ac
        for k, a in (("Fort", "Con"), ("Ref", "Dex")):
            self.saves[k] += self.mods[a] - was[a]
        for k in self.saves:
            self.saves[k] += prayer
        self.attacks += awake + ("Haste" in on)         # the log: +50 / +45 / +40 / +35, and +30 with haste
        self.regen += b.regen * awake
        self.hidden = any("arcane seq" in x for x in on)
        hit = "Magic Fang" in on
        return (b.fang * fang + hit + 3 * awake + ("Bless" in on) + prayer + any("divine seq" in x for x in on),
                b.fang * fang + hit + prayer)

    def dice(self, i):
        """The attack's weapon: claw, claw, bite in turn."""
        return self.row["weapons"][i % len(self.row["weapons"])]

    def against(self, foe):
        """(attack, damage, d6s) more against a marked or favored enemy: a Beast-Master's half of Favored Enemy and Bane of Enemies.
        PGCC 2026-12-29, the log: a Boar +34, marked +35; against favored enemies +36, and a raging Badger +40 where its sheet's half
        gives +39: the half counts twice (the hits' averages fit that too), and marking one as well adds nothing. Two Rangers."""
        n = {"marked": 1, "favored": 2 if self.live else 1}.get(foe, 0)
        return n * bool(self.bane), n * self.fe, n * bool(self.bane)

    def damage(self, ac, flank=False, foe=""):
        """Average damage a round against this AC."""
        ab, more, dice = self.against(foe)
        total, once = 0, (3.5 * self.row["sneak"] if flank else 0) + 3.5 * dice
        for i in range(self.attacks):
            hits, crits = DM.chances(self.attack - 5 * i + ab, ac, self.threat)
            hit = max(1, N.dice_average(self.dice(i)) + self.flat + more)
            total += hits * (hit + once) + crits * (hit * (self.mult - 1) + self.over)
        return total

    def lasts(self, ab):
        """Rounds it stands against one enemy with this attack bonus (ENEMY_ATTACKS, ENEMY_HIT)."""
        p = [min(19, max(1, 21 + ab - 5 * i - self.true_ac)) / 20 for i in range(ENEMY_ATTACKS)]
        if self.hidden:
            p = [x / 2 for x in p]
        hits = sum(p)
        if "Dodge Tank" in self.bonuses:                 # Epic Dodge: the first attack that would hit is avoided
            miss = 1
            for x in p:
                miss *= 1 - x
            hits -= 1 - miss
        taken = hits * (ENEMY_HIT - 9 * ("Soak Tank" in self.bonuses)) - self.regen
        return self.hp / max(taken, 0.1)

    def sequence(self, more=0):
        return "/".join(f"{self.sheet_ab + more - 5 * i:+d}" for i in range(self.attacks))

    def lines(self):
        """[(what, value)] for the details."""
        seq = self.sequence()
        say, more, sneak = self.ab, self.attack - self.sheet_ab, self.row["sneak"]
        weapons = list(dict.fromkeys(self.row["weapons"]))
        out = [("Str / Dex / Con", f"{say['Str']} / {say['Dex']} / {say['Con']}"), ("HP", str(self.hp)), ("AC", str(self.ac) + (f", but {self.true_ac} in a fight because of its size" if self.size else "")),
               ("Attack", seq + (f", and {more:+d} in a fight from its bite and claws" + (" and its size" if self.size else "") if more else "")),
               ("A hit", " or ".join(weapons) + f" {self.flat:+d}" + (f", plus {sneak}d6 sneak attack" if sneak else "")),
               ("Criticals", f"{'19-20' if self.threat == 19 else '20'} / x{self.mult}"),
               ("Fort / Ref / Will", " / ".join(str(v) for v in self.saves.values()))]
        for foe, words in (("marked", "Against an enemy you marked"), ("favored", "Against your favored enemies")):
            ab, more, dice = self.against(foe)
            if ab or more:
                out.append((words, (f"{ab:+d} attack, " if ab else "") + f"+{more}{f' and {dice}d6' if dice else ''} damage a hit"))
        if self.regen:
            out.append(("Regeneration", f"+{self.regen}"))
        if self.training:
            out.append(("Training", ", ".join(self.training)))
        if self.bonuses:
            out.append(("Completion bonus", ", ".join(BONUS[k] for k in self.bonuses)))
        if self.wiki:
            w = self.wiki
            off = [f"{k} {a} instead of {b}" for k, a, b in [(x, say[x], w.ab[x]) for x in ("Str", "Dex", "Con")] +
                   [("HP", self.hp, w.hp), ("AC", self.ac, w.ac)] if a != b]
            if off:
                out.append(("Bugged: not what the wiki says", ", ".join(off)))
        return out + [("Good to know", SPECIAL[self.animal])]


def setup(build):
    """What's kept with the build, on top of the defaults."""
    kept = (getattr(build, "overrides", None) or {}).get("companion")
    if isinstance(kept, dict) and kept.get("marked"):           # how it was kept until 2026-12-31
        kept = dict({"foe": "marked"}, **kept)
    return dict(DEFAULTS, **{k: v for k, v in (kept if isinstance(kept, dict) else {}).items() if k in DEFAULTS})


def save(build, **changes):
    """Keep a change with the build. Numbers out of reason and unknown training are refused."""
    s = setup(build)
    s.update({k: v for k, v in changes.items() if k in DEFAULTS})
    if s["style"] not in styles():
        raise ValueError(s["style"])
    s["animal"] = s["animal"] if s["animal"] in ANIMALS else ""
    s["foe"] = s["foe"] if s["foe"] in FOES else ""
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
        self.warning = BUGGED if self.ranger and self.level else ""
        self.rows = []
        self.on = buffs_on(build)
        b = Buffs(self.on, nums) if self.on else None
        if not self.level:
            return
        for a in ANIMALS:
            c = Companion(a, self.level, self.ranger, self.training, nums.fe_bonus() if self.beast else 0,
                          self.beast and nums.has("Bane of Enemies"), buffs=b)
            self.rows.append((c, c.damage(s["ac"], s["flank"], s["foe"]), c.lasts(s["ab"])))
        self.rows.sort(key=lambda x: -x[1])

    def best(self):
        """[(job, animal, why)]: the winner of each, with any as good as level with it (within 3%)."""
        out = []
        for job, key, say, near in (("Most damage", lambda r: r[1], "about {:.0f} a round", 0.97),
                                    ("Lasts longest", lambda r: r[2], "about {:.1f} rounds", 0.97),
                                    ("Highest AC", lambda r: r[0].ac, "AC {}", 1), ("Most HP", lambda r: r[0].hp, "{} HP", 1)):
            rows = sorted(self.rows, key=key, reverse=True)
            top = key(rows[0])
            sneaks = job == "Most damage" and self.s["flank"] and rows[0][0].row["sneak"]
            out.append((job, " and ".join(r[0].animal for r in rows if key(r) >= top * near),
                        say.format(top) + (f" against {FOES[self.s['foe']][0].lower() + FOES[self.s['foe']][1:]}"
                                           if job == "Most damage" and self.beast and self.s["foe"] else "") + (", as long as its sneak attacks keep landing" if sneaks else "")))
        return out

    def buffed(self, animal=None):
        """The buffs that are on it, in words."""
        a = animal or self.s["animal"]
        on = [x for x in self.on if x != "Badger's rage" or (self.level == 30 and a in ("", "Badger"))]
        return "Buffs on it: " + ", ".join(on) + "." if on else \
            "No buffs on it. Tick them at the bottom of the Buffs tab."

    def card(self):
        """The Numbers tab's companion card, for the window and the web version: None without a companion. The animal is the
        one the player picked, "" before that."""
        if not self.level:
            return None
        out = {"animal": "", "animals": sorted(ANIMALS), "level": self.level, "warning": self.warning, "tiles": [], "buffs": self.buffed(),
               "training": (f"{self.s['style']} training" if self.s["style"] not in (OWN, NONE) else "Your own training picks")
               if self.training else "", "foes": [], "foe_note": ""}
        for c, damage, _ in self.rows:
            if c.animal == self.s["animal"]:
                damage = c.damage(self.s["ac"], self.s["flank"])            # the plain one: the others are under it
                for foe, words in (("marked", "Marked enemy"), ("favored", "Favored enemy")) if self.beast else ():
                    ab, more, _ = c.against(foe)
                    if ab or more:
                        out["foes"].append([words, c.sequence(ab), f"{c.damage(self.s['ac'], self.s['flank'], foe):.0f}"])
                if self.ranger and not self.beast:
                    out["foe_note"] = "Only a Beast-Master's companion gets a bonus against marked and favored enemies."
                out.update(animal=c.animal, tiles=[["HP", str(c.hp)], ["AC", str(c.ac)], ["Attack", c.sequence()],
                                                   [f"Damage vs AC {self.s['ac']}", f"{damage:.0f}"]])
        return out

    def about(self):
        a, b = self.tokens
        what = f"Level {self.level} companions" + (f", with {a} training" + (f" and {b} epic training picks" if b else
                                                   f" pick{'s' * (a > 1)}") if a else "")
        return what + "." + ("" if self.ranger else " Companion training is for Rangers.")
