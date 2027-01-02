"""Build Buddy stage 3, part 1: a build's unbuffed numbers (naked, no buffs), each with its breakdown.

Every rule here was checked against the user's five PGCC test builds (data\\tests\\); see test_rules.py.
Gear and buffs come on top of these later.
"""
import re
import rules as R

SAVE_FEATS = {  # feat: (Fort, Ref, Will)
    "Great Fortitude": (2, 0, 0), "Lightning Reflexes": (0, 2, 0), "Iron Will": (0, 0, 2),
    "Epic Fortitude": (4, 0, 0), "Epic Reflexes": (0, 4, 0), "Epic Will": (0, 0, 4),
    "Luck of Heroes": (1, 1, 1), "Lucky": (1, 1, 1), "Strong Soul": (1, 0, 1), "Bullheaded": (0, 0, 1),
    "Snake Blood": (0, 1, 0),
    # wiki Loremaster page: the lesser Secrets
    "Secret Knowledge of True Stamina": (2, 0, 0), "Secret Knowledge of Avoidance": (0, 2, 0),
    "Secret Knowledge of Inner Strength": (0, 0, 2),
}
RACE_SAVES = (("Fearless", 2, "Fear"), ("Hardiness vs. Enchantments", 2, "Mind-affecting"),
              ("Hardiness vs. Illusions", 2, "Mind-affecting"), ("Hardiness vs. Poisons", 2, "Poison"),
              ("Snake Blood", 2, "Poison"), ("Strong Soul", 1, "Death"))
# class and general feats that only help against something (the game's own feat text): (feat, bonus, against)
# (Hardiness vs. Spells isn't here: spell_save_bonus() counts it)
FEAT_SAVES = (("Resist Nature's Lure", 2, "Fear"), ("Deneir's Eye", 2, "Traps"),
              ("Lliira's Heart", 2, "Mind-affecting"), ("Defensive Awareness (3)", 1, "Traps, Reflex")) + tuple(
    (f"Arcane Defense ({s})", 2, f"{s} spells") for s in ("Abjuration", "Conjuration", "Divination", "Enchantment",
                                                          "Evocation", "Illusion", "Necromancy", "Transmutation"))
RACE_TRAINING = (("Battle Training vs. Giants", "+1 dodge AC vs giants (Battle Training)"),
                 ("Battle Training vs. Goblins", "+1 attack vs goblinoids (Battle Training)"),
                 ("Battle Training vs. Orcs", "+1 attack vs orcs (Battle Training)"),
                 ("Battle Training vs. Reptilians", "+1 attack vs reptilians (Battle Training)"),
                 ("Stonecunning", "+2 Search indoors (Stonecunning)"),
                 ("Nature Sense", "+2 attack in the wilderness (Nature Sense)"),
                 ("Mobility", "+4 dodge AC against attacks of opportunity (Mobility)"),
                 ("Improved Parry", "+4 on parry attempts (Improved Parry)"),
                 ("Barbarian Fast Movement", "+10% movement speed (Barbarian)"),
                 ("Leaps and Bounds", "+10% movement speed (Leaps and Bounds)"))
STATUS_SAVES = {"Slave": (1, 0, -1)}     # Andunor slave status (user's PGCC test)
SKILL_ALIASES = {"disarm trap": "Disable Trap", "disable traps": "Disable Trap", "set trap": "Use Traps",
                 "set traps": "Use Traps", "persuade": "Leadership", "pick pocket": "Sleight-of-hand",
                 "sleight of hand": "Sleight-of-hand"}
# feats whose skill bonus isn't (fully) written as "+N bonus to X checks" in their description
SKILL_FEATS = {
    # Harbinger Curse Empowerments: soft skill bonuses (wiki Harbinger page)
    "Eldritch Patronage": {"Lore": 3, "Concentration": 3, "Spellcraft": 3},
    "Lurker in Darkness": {"Hide": 3, "Move Silently": 3, "Spot": 3, "Listen": 3, "Disable Trap": 3, "Use Traps": 3},
    "Divine Patronage": {"Bluff": 3, "Intimidate": 3, "Taunt": 3},
    "Knight of Dragon Down": {"Leadership": 3, "Ride": 3, "Heal": 3},
    "Herald of the Grave": {"Appraise": 3, "Sail": 3, "Search": 3},
    "Minotaur Prowess": {"Spot": 4, "Listen": 4, "Search": 4},     # game text: "Gain +4 to Spot, Listen, and Search"
    "Trackless Step": {},          # +4 Hide / Move Silently only in wilderness areas (situational)
    "Method: Skirmish Maneuver": {"Hide": 2, "Move Silently": 2},
    "Secret Knowledge of the Explorer": {"Climb": 12, "Sail": 6},       # wiki Loremaster page
    # wiki Liberator page: with the Signature Weapon in hand, +2 Intimidate (Mastery: +5)
    "Method: Signature Weapon": {"Intimidate": 2},
    "Improved Method: Signature Weapon Mastery": {"Intimidate": 5},
    "Skill Mastery": {"Disable Trap": 4, "Open Lock": 4, "Use Traps": 4},
    "Opportunist": {"Hide": 4, "Move Silently": 4, "Sleight-of-hand": 4},     # wiki Rogue page (+4 AB on AoO too)
    # PGCC (user, 2026-11-28): Leadership +2 from Artist at level 1 - the base game's Persuade bonus, kept under the new
    # name; the feat text only names Perform and Spot (Listen stayed at Wis + Alertness)
    "Artist": {"Perform": 2, "Spot": 2, "Leadership": 2},
    "Courteous Magocracy": {"Lore": 2, "Spellcraft": 2},
    # every Enchantment Spell Focus feat: +2 soft Bluff, Leadership, Perform (wiki Feat changes)
    "Spell Focus (Enchantment)": {"Bluff": 2, "Leadership": 2, "Perform": 2},
    "Greater Spell Focus (Enchantment)": {"Bluff": 2, "Leadership": 2, "Perform": 2},
    "Epic Spell Focus (Enchantment)": {"Bluff": 2, "Leadership": 2, "Perform": 2},
}
# a feat whose skill bonus replaces another's rather than adding to it (user's PGCC check)
REPLACES = {"Improved Method: Guerilla Warfare": "Method: Skirmish Maneuver",
            "Improved Method: Signature Weapon Mastery": "Method: Signature Weapon", "Wary Alertness": "Sharp Alertness"}
SYNERGY = (("Disable Trap", "Use Traps"), ("Use Traps", "Disable Trap"))   # +2 with 5 ranks in the other
TUMBLE_AC_MAX = 6
UNARMED_AB_FEATS = {"Epic Prowess": 1, "Secret Knowledge of Weapon Trick": 1, "Weapon Focus (Unarmed)": 1,
                    "Epic Weapon Focus (Unarmed)": 2}


# ---------------------------------------------------------------- adding up damage (the user ticks the lines that apply)
def dice_average(text):
    """The exact average of "2d6", "1d4+1" or "5"."""
    m = re.fullmatch(r"(?:(\d+)d(\d+))?([+-]?\d+)?", text.replace(" ", ""))
    if not m or not m.group(0):
        return 0.0
    return (int(m.group(1)) * (int(m.group(2)) + 1) / 2 if m.group(1) else 0) + int(m.group(3) or 0)


def damage_line(text):
    """(average, name) of a damage line the user can tick, or None. The name leaves the amounts out, so a tick stays
    when they change (a higher level, a better buff)."""
    if text.startswith("Point Blank Shot: +1 AB and damage"):
        return 1.0, "Point Blank Shot"
    m = re.match(r"Divine Smite: .*?up to (\d+) damage", text)
    if m:
        return float(m.group(1)), "Divine Smite"
    m = re.match(r"(?:only )?(\d+d\d+(?:[+-]\d+)?|\d+) (?=\S)", text)
    if not m:
        return None
    rest = text[m.end():]
    if rest.startswith("sneak attack"):
        rest = "sneak attack"           # its sources and conditions change with the gear
    return dice_average(m.group(1)), ("only " if text.startswith("only ") else "") + re.sub(r"\d+", "#", rest)


def damage_lines(texts):
    """[(average, name) or None] for a weapon's lines; a name that comes up again gets a number (two equal rings)."""
    out, seen = [], {}
    for x in texts:
        d = damage_line(x)
        if d:
            seen[d[1]] = seen.get(d[1], 0) + 1
            if seen[d[1]] > 1:
                d = d[0], f"{d[1]} | {seen[d[1]]}"
        out.append(d)
    return out


def damage_total(base, averages):
    """(what the ticked lines add, the average normal hit with the weapon's own damage, "1d6 +0"). Averages are added
    up exactly and rounded down once, at the end."""
    extra = sum(averages)
    return int(extra // 1), int((dice_average(base) + extra) // 1)


class Numbers:
    """Unbuffed totals at a given character level. Each method returns (total, [(what, amount)])."""

    def __init__(self, planner, level=None):
        self.p, self.d = planner, planner.d
        self.level = level or planner.last_level() or 1
        self.hard = planner.abilities(self.level)
        self.feats = {self.d.feat_name(f) for f in planner.owned_at(self.level)}
        self.classes = {self.d.classes[c]["name"]: n for c, n in planner.classes_up_to(self.level).items()}
        if (getattr(planner.b, "overrides", None) or {}).get("arcane_path") == "Shadow Mage":
            self.feats.add("Path: Shadow Mage")      # the -path choice, saved in the build (not a game feat)
        self.soft = self.class_soft_abilities()
        self.ab = {a: v + self.soft.get(a, 0) for a, v in self.hard.items()}
        self.mods = {a: R.mod(v) for a, v in self.ab.items()}
        self._skill_parse = self.d.skill_parse

    def class_soft_abilities(self):
        out = self._class_soft_abilities()
        for a, v in self.totem_boon().get("soft", {}).items():      # totem boons: physical ones are soft
            out[a] = out.get(a, 0) + v
        return out

    def _class_soft_abilities(self):
        """Soft ability bonuses from class levels (count toward the +12 cap). Fighter (wiki table):
        +1 at 10 and 20, to Str unless base Dex is higher."""
        out = {}
        f = self.classes.get("Fighter", 0)
        n = (f >= 10) + (f >= 20)
        if n:
            a = "Dex" if self.hard["Dex"] > self.hard["Str"] else "Str"
            out[a] = out.get(a, 0) + n
        sb = self.classes.get("Swashbuckler", 0)
        if sb >= 7 and self.swash_ok():   # +1 soft Int a 7 levels; lost with a large shield too (PGCC: Int 20 -> 16)
            out["Int"] = out.get("Int", 0) + sb // 7
        return out

    def has(self, name):
        return name in self.feats

    # ------------------------------------------------------------ hit points
    def totem_boon(self):
        import shapes
        t = (getattr(self.p.b, "overrides", None) or {}).get("totem")
        return shapes.TOTEMS.get(t, {}) if t and self.classes.get("Druid") else {}

    def scroll_lore(self):
        """(Lore for using scrolls, Bardic Knowledge part) - only half of Bardic Knowledge's Lore bonus counts for
        scrolls (wiki Bard page; Sythoril: Lore 41, scrolls 38 with Bard 5)."""
        total, parts = self.skill("Lore")
        bk = sum(v for w, v in parts if w.startswith("Bardic Knowledge"))
        return total - bk + bk // 2, bk

    def hp(self):
        parts = []
        dice = 0
        for lv in range(1, self.level + 1):
            cid, n = self.p.class_level_at(lv)
            if cid is not None:
                if self.d.classes[cid]["name"] == "Dragon Disciple":   # d6 / d8 at 4 / d10 at 6 / d12 epic
                    dice += R.rdd_hit_die(n)
                else:
                    dice += self.d.classes[cid]["hit_die"]
        parts.append(("Hit dice (maximum every level)", dice))
        parts.append((f"Con {self.mods['Con']:+d} x {self.level}", self.mods["Con"] * self.level))
        if self.has("Toughness"):
            parts.append(("Toughness (+1 a level)", self.level))
        et = sum(1 for f in self.feats if re.fullmatch(r"Epic Toughness [IVX]+", f))
        if et:
            parts.append((f"Epic Toughness x{et}", 20 * et))
        if self.has("Secret Knowledge of Health"):
            parts.append(("Secret Knowledge of Health", 30))
        if self.has("Deathless Vigor"):
            pm = self.classes.get("Pale Master", 0)
            dv = 3 * max(0, min(pm, 10) - 4) + 5 * (pm >= 15) + 5 * (pm >= 20)
            if dv:     # the wiki's HP table: +3 a level at Pale Master 5-10 (PGCC: 124 HP at Wizard 10 / PM 11), +5 at 15 and 20
                parts.append((f"Deathless Vigor (Pale Master {pm})", dv))
        return sum(v for _, v in parts), parts

    # ------------------------------------------------------------ saves
    def saves(self):
        base = self.p.base_saves(self.level)
        out = []
        for i, (name, abil) in enumerate((("Fortitude", "Con"), ("Reflex", "Dex"), ("Will", "Wis"))):
            parts = [("Classes (first 20 levels) + epic", base[i]), (abil, self.mods[abil])]
            for f, bonus in SAVE_FEATS.items():
                if bonus[i] and self.has(f):
                    parts.append((f, bonus[i]))
            dc = self.classes.get("Divine Champion", 0)
            if dc >= 2 and self.has("Sacred Defense"):     # +1 to all saves per 2 Divine Champion levels
                parts.append((f"Sacred Defense (Divine Champion {dc} / 2)", dc // 2))
            hpg = self.classes.get("Harper Paragon", 0)
            if hpg:     # +2 universal saves at 1, 3, 5; at 5 a non-Paladin with base Cha 12+ gets Divine Grace instead
                if hpg >= 5 and not self.classes.get("Paladin") and self.hard["Cha"] >= 12:
                    if not self.has("Divine Grace"):
                        parts.append(("Harper Paragon (Divine Grace, Cha)", max(0, self.mods["Cha"])))
                else:
                    parts.append((f"Harper Paragon", 2 * sum(1 for x in (1, 3, 5) if hpg >= x)))
            ze = self.classes.get("Zhentarim Enforcer", 0)
            if ze:      # +2 universal saves at 1, 3, 5; at 5 a non-Blackguard with base Cha 12+ gets Dark Blessing instead
                if ze >= 5 and not self.classes.get("Blackguard") and self.hard["Cha"] >= 12:
                    if not (self.has("Dark Blessing") or self.has("Divine Grace")):
                        parts.append(("Zhentarim Enforcer (Dark Blessing, Cha)", max(0, self.mods["Cha"])))
                else:
                    parts.append(("Zhentarim Enforcer", 2 * sum(1 for x in (1, 3, 5) if ze >= x)))
            if self.has("Misfortune Favor (Epic)") and not (self.has("Divine Grace") or self.has("Dark Blessing")):
                parts.append(("Misfortune's Favor", 2))      # Harbinger; not with Cha-to-saves effects
            if self.invoker():                       # wiki Invoker page: no Charisma to saves, whatever class gives it
                parts = [x for x in parts if "Divine Grace" not in x[0] and "Dark Blessing" not in x[0]]
            grace = [f for f in ("Divine Grace", "Dark Blessing") if self.has(f) and not self.invoker()]
            if grace and self.mods["Cha"] > 0:       # the same bonus: having both counts once
                parts.append((" / ".join(grace) + " (Cha)", self.mods["Cha"]))
            if "Gift of Fortune" in self.p.b.gifts:
                parts.append(("Gift of Fortune", 2))
            ms = self.monk_saves()[i]
            if ms:
                parts.append(("Monk disciplines (soft)", ms))
            if i == 1 and self.grace():
                parts.append(("Grace (Swashbuckler)", self.grace()))
            st = STATUS_SAVES.get(getattr(self.p.b, "status", None) or "")
            if st and st[i]:
                parts.append((f"{self.p.b.status} status", st[i]))
            out.append((name, sum(v for _, v in parts), parts))
        return out

    # ------------------------------------------------------------ armour class (naked)
    # Vigilante's Cause of Vindication path: Brutal Attack at these Vigilante levels (wiki Brutal Attack)
    VINDICATION_BRUTAL = (3, 4, 5, 7, 9, 11, 13, 15, 17, 19)

    def spell_save_bonus(self):
        """What counts on top of the saves against spells only: {"Fort": n, "Ref": n, "Will": n}, parts. +1 per 5 of
        the complete Spellcraft total: hard ranks, soft bonuses and Int (the user, 2026-12-19). Hardiness vs. Spells +2 (its game
        text); plus gear and buffs that say "vs Spells"."""
        parts, only = [], []
        ranks = self.hard_ranks("Spellcraft")
        bonus = self.skill("Spellcraft")[0] - self.p.b.skills.get("Spellcraft", 0)
        if ranks + bonus >= 5:
            parts.append((f"Spellcraft (total {ranks + bonus} / 5)", (ranks + bonus) // 5))
        if self.has("Hardiness vs. Spells"):
            parts.append(("Hardiness vs. Spells", 2))
        for it in (self.gear.all_items() if hasattr(self, "gear") else []):
            for x in it.saves_vs:
                m = re.match(r"([+-]\d+) (?:(Fort|Ref|Will)\w* )?vs Spells?$", x)
                if m and m.group(2):
                    only.append((f"{it.name or it.slot} ({m.group(2)} only)", int(m.group(1)), m.group(2)))
                elif m:
                    parts.append((it.name or it.slot, int(m.group(1))))
        every = sum(v for _, v in parts)
        return {s: every + sum(v for _, v, w in only if w == s) for s in ("Fort", "Ref", "Will")}, \
            parts + [(w, v) for w, v, _ in only]

    def sneak_dice(self, items=()):
        """(d6 total, [(where, dice)]): the highest of each feat line (Rogue's Sneak Attack, Brutal Attack /
        Blackguard's, the Assassin's Death Attack) stacked, + 1d6 per Improved Sneak Attack, + the Seeker
        Cleric's Improved Sneak Attack per 3 Cleric levels, + items' "Sneak Attack 3d6"."""
        best = {"Sneak Attack": 0, "Brutal Attack": 0, "Death Attack": 0}
        improved = 0
        for f in self.feats:
            m = re.match(r"(Sneak Attack|Sneak Attack, Blackguard|Brutal Attack|Death Attack) \(\+(\d+)d6\)$", f)
            if m:
                key = "Brutal Attack" if m.group(1) == "Sneak Attack, Blackguard" else m.group(1)
                best[key] = max(best[key], int(m.group(2)))
            elif re.fullmatch(r"Improved Sneak Attack [IVX]+", f):
                improved += 1
        if "Eternal Hunter" in self.feats:        # Harbinger: 1d6 per 6 Harbinger levels, doesn't stack with Blackguard
            best["Brutal Attack"] = max(best["Brutal Attack"], self.classes.get("Harbinger", 0) // 6)
        if "Cause of Vindication" in self.feats:
            vig = self.classes.get("Vigilante", 0)
            best["Brutal Attack"] = max(best["Brutal Attack"], sum(1 for x in self.VINDICATION_BRUTAL if vig >= x))
        parts = [(k, v) for k, v in best.items() if v]
        if improved:
            parts.append(("Improved Sneak Attack", improved))
        if "Path of the Seeker" in self.feats and self.classes.get("Cleric", 0) >= 3:
            parts.append(("Seeker (per 3 Cleric levels)", self.classes["Cleric"] // 3))
        hs = self.classes.get("Harper Scout", 0)
        if hs >= 2:      # 1d6 at Harper Scout 2 and 4; in game they show as Improved Sneak Attack I / II and stack (user)
            parts.append(("Harper Scout", 1 + (hs >= 4)))
        zo = self.classes.get("Zhentarim Operative", 0)
        if zo >= 2:      # wiki Zhentarim page: +1d6 at 2 and 4 (like the Harper Scout)
            parts.append(("Zhentarim Operative", 1 + (zo >= 4)))
        for it in items:
            for p in getattr(it, "properties", []):
                m = re.fullmatch(r"sneak attack\s*:?\s*\+?(\d+)d6", p.strip().lower())
                if m:
                    parts.append((it.name or it.slot, int(m.group(1))))
        return sum(v for _, v in parts), parts

    # Assassin page "Stealth Bonuses" / "Lightly Armored" / "Specialty Weapons": these stack with Rogue levels
    # (Rogue levels needed); only Rogue, Harper Scout and Zhentarim Operative count for the leaving-stealth AB
    ROGUE_LIKE = ("Rogue", "Assassin", "Harper Scout", "Invisible Blade", "Shadowdancer", "Zhentarim Operative")

    def rogue_combined(self, which=ROGUE_LIKE):
        if not self.classes.get("Rogue"):
            return 0
        return sum(self.classes.get(k, 0) for k in which)

    def cleric_path_level(self, *paths):
        """Cleric + Favored Soul levels on one of these Paths (what counts towards other classes), else 0."""
        if not any(self.has(f"Path of the {p}") for p in paths):
            return 0
        return self.classes.get("Cleric", 0) + self.classes.get("Favored Soul", 0)

    def rogue_specialty(self):
        """Specialty weapon AB: +1 at 19 combined levels, +2 at 24. 2/3 of a Seeker's Cleric levels count (wiki Cleric
        page: 24 Cleric / 3 Rogue gets +1), with Rogue levels."""
        comb = self.rogue_combined()
        if comb:
            comb += self.cleric_path_level("Seeker") * 2 // 3
        return comb, (comb >= 19) + (comb >= 24)

    # ---- Shaman synergies (wiki Shaman page)
    def shaman_majority(self):
        sh = self.classes.get("Shaman", 0)
        return sh and 2 * sh > sum(self.classes.values())

    def barb_level(self):
        """Barbarian level for rage bonuses, Barbarian Dodge and passive damage: + 2/3 of Shaman levels (wiki Shaman
        page; not rage feats)."""
        bb = self.classes.get("Barbarian", 0)
        return bb + self.classes.get("Shaman", 0) * 2 // 3 if bb else 0

    def barb_fight_level(self):
        """Barbarian level for rage AB, rage damage and Barbarian Dodge only: + 1/3 of a Warpriest's Cleric levels (wiki
        Cleric page) on top of barb_level()."""
        bb = self.barb_level()
        return bb + self.cleric_path_level("Warpriest") // 3 if bb else 0

    def ranger_level(self):
        """Ranger level for the path features: + 2/3 of Shaman levels (wiki Shaman page; PGCC: the new paths too), or of a
        Seeker's or Warpriest's Cleric levels (wiki Ranger page, 2026-12-24)."""
        r = self.classes.get("Ranger", 0)
        return r + self.classes.get("Shaman", 0) * 2 // 3 + self.cleric_path_level("Seeker", "Warpriest") * 2 // 3 if r else 0

    def shaman_ab(self):
        """Shaman majority with a full-BAB class: the pre-epic BAB lost to the slower progression comes back as soft
        AB (no extra attacks). 23 Shaman / 3 Barbarian / 4 Ranger: pre-epic BAB 16, +4."""
        if not self.shaman_majority():
            return 0
        full = any(k["bab"][:20] == list(range(1, 21)) for k in self.d.classes.values() if k["name"] in self.classes
                   and k["name"] != "Shaman" and k.get("bab"))
        if not full:
            return 0
        pre = min(self.level, 20)
        return max(0, pre - self.p.bab(pre))

    # ---- Barbarian (wiki Barbarian page, Arelith's rewrite, 2026-11-25)
    def barbarian_dodge(self, armour_base=0):
        """+1 dodge AC at Barbarian 7, 14, 21, 28, at most the hard Con modifier, in medium or lighter armour."""
        bb = self.barb_fight_level()
        if not bb or (armour_base or 0) > 5:
            return 0
        return max(0, min(sum(1 for x in (7, 14, 21, 28) if bb >= x), R.mod(self.hard["Con"])))

    def barbarian_passive_damage(self):
        """+1 physical damage at Barbarian 7 / 14 / 21 / 28, each step needing hard Con 12 / 14 / 16 / 18."""
        bb, con, v = self.barb_level(), self.hard["Con"], 0
        for lvl, need in ((7, 12), (14, 14), (21, 16), (28, 18)):
            if bb >= lvl and con >= need:
                v += 1
        return v

    # Elementalist paths (wiki Elementalist page): tiers at 5 / 10 / 15 / 20; energy resistance to the path's element
    # (in game: Fire resists fire, Water cold - Ray of Frost resisted; Air electrical and Earth acid by their spells)
    INVOKER_ELEMENT = {"Fire": "Fire", "Air": "Electrical", "Earth": "Acid", "Water": "Cold"}
    INVOKER_PATHS = {
        "Fire": [dict(saves=1, defl=1), dict(saves=2, defl=2, immune="Sleep"),
                 dict(saves=3, defl=3, immune="Sleep", skills={"Leadership": 5}, dodge=1),
                 dict(saves=4, defl=4, immune="Sleep", skills={"Leadership": 5, "Intimidate": 5}, dodge=1)],
        "Air": [dict(conceal=20), dict(conceal=30, speed=10), dict(conceal=40, speed=20, dodge=2, skills={"Climb": 6}),
                dict(conceal=50, speed=30, dodge=3, skills={"Climb": 10})],
        "Earth": [dict(dr="2/+5"), dict(dr="3/+5", immune="Poison"),
                  dict(dr="4/+5", immune="Poison", phys={"Piercing": 5}, skills={"Discipline": 6}),
                  dict(dr="5/+5", immune="Poison", phys={"Piercing": 5, "Slashing": 5}, skills={"Discipline": 10})],
        "Water": [dict(regen=1), dict(regen=1, natural=2), dict(regen=2, natural=3, skills={"Sail": 6}, dodge=1),
                  dict(regen=3, natural=5, skills={"Sail": 10}, dodge=1)],
    }

    def race_items(self):
        """A pseudo-item for the race's resistances, immunities, spell resistance and the like: the race's own
        (data/wiki/race_traits.json) and an award subrace's on top (data/wiki/race_templates.json)."""
        t, h = self.p.template(), self.p.heritage()
        parts = self.p.race_traits() + ([t[1]] if t else []) + ([h[1]] if h else [])
        if not any(set(d) - {"award", "feats", "bloodlines"} for d in parts):
            return []
        import gear as G                    # (the naked Numbers show the race's notes too)
        it = G.Item("Race", "", self.p.race_label())
        for d in parts:
            it.immunities += [f"{k} {v}%" for k, v in (d.get("immune") or {}).items()]
            it.resist += [f"{k} {v}/-" for k, v in (d.get("resist") or {}).items()]
            it.vulnerable += [f"{k} {v}%" for k, v in (d.get("vulnerable") or {}).items()]
            it.saves_vs += d.get("saves_vs", [])
            it.vs += d.get("vs", [])
            if d.get("sr"):              # Drow, Svirfneblin, Gith: 11 + level, up to 26
                it.sr = max(it.sr, min(26, d["sr"] + self.level) if d.get("sr_level") else d["sr"])
            if d.get("regen"):           # Firbolg Fast Healing: +1, and +1 more for each 15 levels (the game's own text)
                it.regen += d["regen"] + (self.level // d["regen_per"] if d.get("regen_per") else 0)
            if d.get("stench"):          # game text: 10 + Con + level / 2
                it.notes.append(f"Stench Aura: Fortitude DC {10 + self.mods['Con'] + self.level // 2} or -2 AB, damage, "
                                "saves, abilities and skills for 10 rounds")
            if d.get("dr"):
                it.dr.append(d["dr"])
            if d.get("innate"):
                it.notes.append("Innate: " + d["innate"])
            if d.get("stream"):
                it.notes.append(f"Extra summon stream: {d['stream']}")
            it.notes += d.get("notes", [])
        speed = 0
        for at, gain in sorted(((int(k), v) for k, v in ((t[1] if t else {}).get("by_level") or {}).items())):
            if at <= self.level:                    # Vampire: soft Str / Dex / Con, regeneration and speed by level
                for k, v in gain.items():
                    if k == "regen":
                        it.regen += v
                    elif k == "speed":
                        speed += v
                    else:
                        it.abilities[k] = it.abilities.get(k, 0) + v
        if speed:
            it.notes.append(f"Movement speed +{speed}%")
        return [it]

    def invoker(self):
        """The Invoker class (Elementalist or Hemomancer) of this build, or "" (wiki Invoker page: no Charisma to saves, no
        Divine Shield, no path dodge AC with Monk levels or a Vigilante's Cause of Vigilance)."""
        return next((c for c in ("Elementalist", "Hemomancer") if self.classes.get(c)), "")

    def no_invoker_dodge(self):
        return bool(self.classes.get("Monk")) or self.has("Cause of Vigilance")

    def divine_feat_off(self, feat):
        """Why Divine Might / Divine Shield does nothing for this build, or ""."""
        if self.classes.get("Favored Soul"):                      # wiki Favored Soul page
            return "Favored Souls can't use Divine Might or Divine Shield"
        if any(f.startswith("Epic Pact (") for f in self.feats):     # wiki Warlock page: "Prevents Divine Might/Shield"
            return "a Warlock's Epic Pact turns Divine Might and Divine Shield off"
        if feat == "Divine Shield" and self.invoker():
            return f"{self.invoker()}s get nothing from Divine Shield"
        return ""

    def class_items(self):
        """Pseudo-items for class passives (shown like gear in Numbers)."""
        out = list(self.race_items())
        el = self.classes.get("Elementalist", 0)
        path = next((p for p in self.INVOKER_PATHS if self.has(f"Invoker Path: {p}")), None)
        hm = self.classes.get("Hemomancer", 0)
        if hm >= 10:      # Hemomancer Path Features at 10 / 15 / 20 (wiki; Great Fortitude comes from the class table)
            tier = 1 + (hm >= 15) + (hm >= 20)
            it = self.G.Item("Class", "", f"Hemomancer Path Feature {'I' * tier}")
            it.skills = {"Concentration": (3, 5, 5)[tier - 1], "Intimidate": (3, 5, 5)[tier - 1]}
            if tier < 3:
                it.saves_vs.append(f"+{(2, 4)[tier - 1]} vs Fear")
            else:
                it.notes += ["immune to fear", "See Invisibility"]
            if tier >= 2:
                it.regen = 1
                it.notes.append("immune to disease")
            out.append(it)
        out += self.warlock_items()
        if self.spellsword_path() == "Arcane Marauder" and R.mod(self.hard["Int"]) > 0:
            it = self.G.Item("Class", "", "Arcane Marauder")
            it.resist.append(f"Physical {min(5, R.mod(self.hard['Int']))}/-")
            out.append(it)
        if el >= 5 and path:
            tier = (1 if el >= 5 else 0) + (el >= 10) + (el >= 15) + (el >= 20)
            t = self.INVOKER_PATHS[path][tier - 1]
            it = self.G.Item("Class", "", f"Elementalist {path} path {'I' * tier if tier < 4 else 'IV'}")
            it.resist.append(f"{self.INVOKER_ELEMENT[path]} {(10, 10, 20, 30)[tier - 1]}/-")
            for k in ("Fort", "Ref", "Will"):
                it.saves[k] += t.get("saves", 0)
            if t.get("defl"):
                it.ac.append(("deflection", t["defl"]))
            if t.get("natural"):
                it.ac.append(("natural", t["natural"]))
            if t.get("dodge") and not self.no_invoker_dodge():
                it.ac.append(("dodge", t["dodge"]))
            if t.get("dr"):
                it.dr.append(t["dr"])
            it.regen = t.get("regen", 0)
            it.skills = dict(t.get("skills", {}))
            it.immunities += [f"{k} {v}%" for k, v in t.get("phys", {}).items()]
            if t.get("immune"):
                it.notes.append(f"immune to {t['immune'].lower()}")
            if t.get("conceal"):
                it.notes.append(f"{t['conceal']}% concealment vs ranged attacks")
            if t.get("speed"):
                it.notes.append(f"+{t['speed']}% movement speed")
            out.append(it)
        return out

    def earthkin_dr(self):
        """Earthkin Defender (wiki Dwarven Defender page): Earthkin Resilience 1/- per 2 levels, Class Power +3 at 10
        (8/- at 10, 13/- at 20)."""
        ed = self.classes.get("Earthkin Defender", 0)
        return ed // 2 + (3 if ed >= 10 else 0)

    def barbarian_dr(self):
        """The Barbarian's damage reduction (table): 1/- at 11, +1 at 14, 17, 20, 23, 26, 29."""
        bb = self.classes.get("Barbarian", 0)
        return sum(1 for x in (11, 14, 17, 20, 23, 26, 29) if bb >= x)

    def barbarian_traps(self):
        """Reflex vs traps (table): +1 at 5, 10, 13, 16, 19, 22, 25, 28."""
        bb = self.classes.get("Barbarian", 0)
        return sum(1 for x in (5, 10, 13, 16, 19, 22, 25, 28) if bb >= x)

    def uncanny_traps(self):
        """Reflex vs traps from Uncanny Dodge (wiki Rogue page): II +1 ... VI+ +5, then +1 every three epic levels
        (Rogue 23 / 26 / 29); a Barbarian's own table if higher."""
        tiers = ("II", "III", "IV", "V", "VI+")
        t = max([i + 1 for i, r in enumerate(tiers) if self.has(f"Uncanny Dodge {r}")] or [0])
        if t == 5:
            t += max(0, self.classes.get("Rogue", 0) - 20) // 3
        return max(t, self.barbarian_traps())

    def improved_keen_sense(self):
        """Assassin page: Keen Senses from the race AND a class (Assassin 7, Ranger 10, Rogue 10, Vigilante Cause of
        Vigilance 18) gives Improved Keen Sense, +2 Spot and Listen."""
        r = self.p.race() or {}
        native = any(self.d.feat_name(f) in ("Keen Sense", "Keen Senses") for f in r.get("feats", []))
        c = self.classes
        # Harper Scout and Zhentarim Operative levels count as Rogue for it (wiki Keen Sense feat, 2026-12-24)
        from_class = c.get("Assassin", 0) >= 7 or c.get("Ranger", 0) >= 10 or \
            self.rogue_combined(("Rogue", "Harper Scout", "Zhentarim Operative")) >= 10 or \
            (c.get("Vigilante", 0) >= 18 and self.has("Cause of Vigilance"))
        return native and from_class

    def pale_master_dodge(self):
        """Arelith's Bone Skin: +1 dodge AC at Pale Master 1 and +1 every 4th level (wiki; PM 10 = +3 in game)."""
        pm = self.classes.get("Pale Master", 0)
        return 1 + pm // 4 if pm else 0

    def bard_dodge(self, armour_base=0):
        """Arelith (wiki Bard page): +1 dodge AC in medium or lighter armour (base AC 5 or less) for pure
        Bards or characters with 20+ Bard levels."""
        bard = self.classes.get("Bard", 0)
        return bool(bard) and (bard >= 20 or set(self.classes) == {"Bard"}) and (armour_base or 0) <= 5

    def hard_ranks(self, skill):
        """Ranks put into a skill by this level (the skills plan is the final one; earlier levels are
        capped at what they could reach)."""
        n = self.p.b.skills.get(skill, 0)
        return n if self.level >= self.p.last_level() else \
            min(n, self.p.reachable_ranks(self.d.skill_by_name[skill]["id"], self.level))

    def mounted(self):
        return False

    def stature(self):
        """[(what, what your size does to AB and AC)]: a Druid shape's own size, or your race's. Never on the character sheet."""
        import shapes
        size = next((x.shape_size for x in (self.gear.all_items() if hasattr(self, "gear") else []) if getattr(x, "shape_size", None)), None)
        name, v = (size, shapes.SIZE_MOD[size]) if size else (size_name(self.p), size_mod(self.p))
        return [(f"{name} stature (not on the character sheet)", v)] if v else []

    def tumble_ranks(self):
        return self.p.b.skills.get("Tumble", 0) if self.level >= self.p.last_level() else \
            min(self.p.b.skills.get("Tumble", 0), self.p.reachable_ranks(self.d.skill_by_name["Tumble"]["id"], self.level))

    def ac(self):
        parts = [("Base", 10), ("Dex", self.mods["Dex"])]
        parts += self.stature()
        if self.has("Armor Skin"):
            parts.append(("Armor Skin (natural)", 2))
        if R.rdd_natural_ac(self.classes.get("Dragon Disciple", 0)):
            parts.append(("Dragon Disciple draconic armour (stacks with all AC)", R.rdd_natural_ac(self.classes["Dragon Disciple"])))
        if self.has("Secret Knowledge of Dodge Trick"):
            parts.append(("Dodge Trick (dodge)", 1))
        if self.bard_dodge():
            parts.append(("Bard, medium or lighter armour (dodge)", 1))
        if self.pale_master_dodge():
            parts.append(("Pale Master bone skin (dodge)", self.pale_master_dodge()))
        if self.barbarian_dodge():
            parts.append(("Barbarian Dodge (dodge, capped by hard Con)", self.barbarian_dodge()))
        t = min(TUMBLE_AC_MAX, self.tumble_ranks() // 5)
        if t:
            parts.append((f"Tumble ({self.tumble_ranks()} ranks / 5, max {TUMBLE_AC_MAX})", t))
        notes = []
        if self.has("Dodge"):
            notes.append("Dodge: +1 against your current target only (not on the character sheet).")
        kb, why = self.ki_barrier()
        if kb:
            parts.append((why + " (shield)", kb))
        if self.swash_dodge():
            parts.append(("Swashbuckler Dodge (dodge)", self.swash_dodge()))
        return sum(v for _, v in parts), parts, notes

    # ------------------------------------------------------------ attack (unarmed, unbuffed)
    def attacks(self):
        """The attack sequence: +5 steps from the non-epic BAB, at most 4 (PGCC: Wizard BAB 16
        with non-epic 11 shows 3 attacks)."""
        non_epic = self.p.bab(min(self.level, 20))
        return max(1, min(4, -(-non_epic // 5)))

    def fighter_bab(self):
        """A fighter's BAB at this level (Divine Power, Tenser's)."""
        return min(self.level, 20) + (max(0, self.level - 19) // 2)

    def loremaster_lines(self):
        """Loremaster (wiki page): Scroll Mastery +X caster level on scrolls, X x 10% not used up; Wand Mastery +1 / 1 /
        2 / 2 / 3 caster level on wands and rods, X x 5% charge kept; 1000 language points at 2 and 4, an unteachable
        bonus language at 5; Secret of the Artisan: (Lore ranks + Skill Focus + Epic Skill Focus + base Int mod +
        Loremaster's Knowledge) / 5 crafting points."""
        lm = min(5, self.classes.get("Loremaster", 0))
        if not lm:
            return []
        out = [("Scroll Mastery", f"{['I', 'II', 'III', 'IV', 'V'][lm - 1]}: scrolls +{lm} caster level, {10 * lm}% chance "
                                  "not used up"),
               ("Wand Mastery", f"wands and rods +{(1, 1, 2, 2, 3)[lm - 1]} caster level, {5 * lm}% chance to keep the "
                                "charge")]
        if lm >= 2:
            out.append(("Bonus language points", f"{1000 * (lm >= 2) + 1000 * (lm >= 4)}" +
                        (" + an unteachable bonus language (-bonus_language)" if lm >= 5 else "")))
        if self.has("Secret Knowledge of the Artisan"):
            lore = self.p.b.skills.get("Lore", 0) + (5 if self.has("Skill Focus (Lore)") else 0) +                 (10 if self.has("Epic Skill Focus (Lore)") else 0) + R.mod(self.hard["Int"]) + 2 * lm
            out.append(("The Artisan", f"+{lore // 5} crafting points ((Lore ranks, Skill Focuses, base Int mod, "
                                       f"Loremaster's Knowledge) {lore} / 5); class recipes unlocked"))
        return out

    SHADOW_EVADE = ((20, 50, 4, "14/+5"), (16, 50, 4, "12/+4"), (14, 40, 4, "12/+4"), (12, 30, 4, "10/+3"),
                    (10, 20, 4, "10/+3"), (8, 15, 3, "10/+2"), (6, 10, 2, "5/+2"), (4, 5, 1, "5/+1"))

    def shadow_level(self):
        """Shadowdancer level for Shadow Evade and the Shadow: with Shadow Magic the main arcane class adds half its
        levels (the feat's text; the Shadow Mage page), at most 20."""
        sd = self.classes.get("Shadowdancer", 0)
        if sd and self.has("Shadow Magic"):
            sd = min(20, sd + max(self.classes.get(k, 0) for k in ("Wizard", "Sorcerer", "Bard", "Spellsword")) // 2)
        return sd

    def shadow_evade(self):
        """(concealment %, dodge AC, DR) by Shadowdancer level, or None (wiki table)."""
        sd = self.shadow_level()
        return next(((c, d, r) for lv, c, d, r in self.SHADOW_EVADE if sd >= lv), None)

    SHIFTER_FORMS = ((1, "wyrmling"), (3, "harpy, gargoyle, minotaur"), (5, "basilisk, drider, manticore"),
                     (7, "drow warrior, lizardfolk whipmaster, kobold commando"), (10, "dire tiger, medusa, mindflayer"),
                     (11, "epic harpy, gargoyle, minotaur"), (15, "epic basilisk, drider, manticore"),
                     (17, "epic drow warrior, lizardfolk whipmaster, kobold commando"))

    # ---- Warlock (wiki Warlock page): each Pact's passives by tier (Pact / Greater / Epic)
    PACTS = {
        "Abyssal": dict(el=("Electrical", "Acid"), skills=("Intimidate",)),
        "Infernal": dict(el=("Fire", "Acid"), skills=("Leadership",)),
        "Fathomless": dict(el=("Cold", "Entropy"), skills=("Sail",), notes={2: "immune to fear"}),
        "Star": dict(el=("Psychic", "Entropy"), skills=("Spot",), notes={2: "immune to fear; See the Unseen"}),
        "Unseelie Fey": dict(el=("Cold", "Acid"), skills=("Perform", "Animal Empathy"),
                             notes={1: "immune to charm", 2: "immune to dominate", 3: "Woodland Stride"}),
        "Night Hag": dict(el=(), skills=("Bluff", "Use Traps"), sr=(10, 18, 26),
                          notes={1: "immune to sleep", 2: "immune to disease"}),
        "Undying": dict(el=(), skills=(), notes={2: "immune to poison and disease"}),
    }

    def pacts(self):
        """{pact: tier 1-3}."""
        out = {}
        for p in self.PACTS:
            t = 3 if self.has(f"Epic Pact ({p})") else 2 if self.has(f"Greater Pact ({p})") else 1 if self.has(f"Pact ({p})") else 0
            if t:
                out[p] = t
        return out

    def warlock_items(self):
        out = []
        for p, t in self.pacts().items():
            d = self.PACTS[p]
            it = self.G.Item("Class", "", f"{['', 'Pact', 'Greater Pact', 'Epic Pact'][t]} ({p})")
            if d["el"]:
                first, second = d["el"]
                it.immunities.append(f"{first} {5 * t}%")
                it.resist.append(f"{first} {5 * t}/-")
                if t >= 2:
                    it.immunities.append(f"{second} {5 * (t - 1)}%")
                    it.resist.append(f"{second} {5 * (t - 1)}/-")
            if p == "Undying":
                it.immunities.append(f"Negative {(5, 15, 25)[t - 1]}%")
                it.resist.append(f"Negative {(5, 15, 25)[t - 1]}/-")
                it.regen = t
                it.dr.append(f"5/+{(1, 3, 5)[t - 1]}")
            it.skills = {s: 3 * t for s in d["skills"]}
            if d.get("sr"):
                it.sr = d["sr"][t - 1]
            for lv, note in d.get("notes", {}).items():
                if t >= lv:
                    it.notes.append(note)
            out.append(it)
        wl = self.classes.get("Warlock", 0)
        if wl >= 20:      # Eldritch Carapace I / II (scripted, not in the feat data): 5% physical immunity each
            it = self.G.Item("Class", "", f"Eldritch Carapace {'II' if wl >= 30 else 'I'}")
            it.immunities += [f"{x} {10 if wl >= 30 else 5}%" for x in ("Bludgeoning", "Piercing", "Slashing")]
            out.append(it)
        return out

    def warlock_lines(self):
        wl = self.classes.get("Warlock", 0)
        if not wl:
            return []
        hb = self.classes.get("Harbinger", 0)
        out = []
        if wl >= 2:
            dice = 2 if wl < 5 else (wl + 1) // 2
            dice += hb // 4
            mastery = 12 if self.has("Epic Eldritch Mastery") else 6 if self.has("Greater Eldritch Mastery") else \
                2 if self.has("Eldritch Mastery") else 0
            m_ab = {12: 6, 6: 3, 2: 1}.get(mastery, 0)
            dex = self.mods["Dex"] * (2 if self.has("Precision Blast") else 1)
            ab = self.p.bab(self.level) + dex + m_ab
            agon = self.mods["Cha"] if self.has("Agonizing Blast") else 0
            out.append(("Eldritch Blast", f"{dice + mastery}d6" + (f" + {agon}" if agon else "") + " (half the element, half "
                                          f"magic; magic / positive alone 80%); ranged touch +{ab} (BAB + Dex"
                                          + (" x2" if self.has("Precision Blast") else "") + (f" + {m_ab} Mastery" if m_ab else "")
                                          + "); crit on 20: x1.5" + (f"; Harbinger +{hb // 4}d6" if hb >= 4 else "")))
        pacts = self.pacts()
        if pacts:
            out.append(("Pacts", ", ".join(f"{['', 'Pact', 'Greater', 'Epic'][t]} {p}" for p, t in pacts.items()) +
                        " - immunities, resistances and skills are in Other / skills; Epic Pacts stop Divine Might / Shield"))
        summ = 6 if self.has("Epic Eldritch Summon") else 5 if self.has("Greater Eldritch Summon") else \
            (4 if wl >= 17 else 3 if wl >= 12 else 2 if wl >= 8 else 1) if self.has("Eldritch Summon") else 0
        if summ:
            out.append(("Eldritch Summon", f"tier {summ} (evil planar streams), 6 min cooldown"))
        out.append(("Pact spells", "unlimited: levels 1-2 with a Pact, 3-4 Greater, 5-6 Epic (some 3 min); 7-8 never"))
        return out

    # ---- Swashbuckler (wiki Swashbuckler page)
    def swash_ok(self):
        """Swashbuckler features work in light armour (Elven chainmail counts) without a large or tower shield."""
        g = getattr(self, "gear", None)
        if g is None:
            return True
        if g.worn("Armour") and (g.armour_base() or 0) > 3 and \
                not any("counts as light" in x.lower() for x in g.items["Armour"].notes):
            return False
        return g.shield() not in ("Large Shield", "Tower Shield")

    def swash_weapon(self, w):
        """A finesse weapon for your size (used with Dex or not), but not a spear or magic staff."""
        return bool(w) and self.size in (w.get("finesse") or []) and w["name"] not in ("Spear", "Magic Staff")

    def grace(self):
        g = max([n for n in (1, 2, 3, 4) if self.has(f"Grace +{n}")] or [0])
        return g if g and self.swash_ok() else 0

    def swash_dodge(self):
        d = max([n for n in (1, 2, 3) if self.has(f"Swashbuckler Dodge +{n}")] or [0])
        return d if d and self.swash_ok() else 0

    def elegant_strike(self, w):
        """+1 AB at 10, +1 per 10 more, at most the Dex modifier, with a Swashbuckler weapon or unarmed (PGCC: unarmed
        +32 = 25 + 4 + 3; the game says "3 attack bonus from wearing light or no armor")."""
        sb = self.classes.get("Swashbuckler", 0)
        if not self.has("Elegant Strike") or not self.swash_ok() or (w is not None and not self.swash_weapon(w)):
            return 0
        return max(0, min(sb // 10, self.mods["Dex"]))

    def insightful_strike(self, w):
        """Int modifier as damage, at most the Swashbuckler level (Swashbuckler weapon)."""
        if not self.has("Insightful Strike") or not self.swash_ok() or not self.swash_weapon(w):
            return 0
        return max(0, min(self.mods["Int"], self.classes.get("Swashbuckler", 0)))

    def swashbuckler_lines(self):
        sb = self.classes.get("Swashbuckler", 0)
        if not sb:
            return []
        ok = self.swash_ok()
        dc_skill = max(self.skill(s)[0] for s in ("Leadership", "Bluff", "Parry", "Intimidate"))
        dc = self.mods["Int"] + sb // 2 + dc_skill // 5
        hi = R.mod(self.hard["Int"])
        out = [("Armour", "light armour (Elven chainmail counts), no large / tower shield: " + ("met" if ok else
                "NOT met - Grace, Dodge, Insightful / Elegant Strike, Panache, Feint and Intentions are off"))]
        out.append(("Soft Int", f"+{sb // 7} (1 a 7 levels)"))
        if sb >= 14:
            out.append(("Feint", f"on a hit, once a round: Reflex DC {dc} (Int mod + {sb} / 2 + best of Leadership / Bluff / "
                                 f"Parry / Intimidate {dc_skill} / 5) or -{hi} Str, stacking"))
        if sb >= 19:
            out.append(("Second Intention", f"on a hit, once a round: Fortitude DC {dc} or -{hi} Con, stacking"))
        if sb >= 21:
            out.append(("Third Intention", f"6 s of no damage or crowd control; {'30 s' if sb >= 28 else '1 min' if sb >= 25 else '3 min'} "
                                           "cooldown"))
        if sb >= 13:
            out.append(("Acrobatic Skill Mastery", f"3 rounds +50% speed and Freedom of Movement, {'2' if sb >= 24 else '3'} min "
                                                   f"cooldown; +{sb // 2} on climbing / rope checks (not the Climb skill on "
                                                   "the sheet)"))
        return out

    # ---- Spellsword (wiki Spellsword page)
    def spellsword_path(self):
        return next((p for p in ("Abjurant Champion", "Arcane Marauder", "Bladesinger") if self.has(f"Path of the {p}")), None)

    def bladesinger_ok(self):
        """None without the path; else True when lightly armoured with a longsword or rapier and an empty off hand."""
        if self.spellsword_path() != "Bladesinger":
            return None
        g = getattr(self, "gear", None)
        if g is None:
            return True
        w = g.weapon("Main hand")
        base = (g.armour_base() or 0) if g.worn("Armour") else 0
        light = base <= 3 or any("counts as light" in x.lower() for x in g.items["Armour"].notes) if g.worn("Armour") else True
        return bool(light and w and w["name"] in ("Longsword", "Rapier") and not g.worn("Off hand"))

    def weave_affinity(self):
        """(attribute, bonus): +1 a 7 Spellsword levels, at most the hard Int modifier, on the primary attribute -
        Str: AB and damage, Dex: AB and dodge AC. Off with Monk levels. Primary = the higher hard score
        (PGCC, user 2026-11-28: Str 21 / Dex 16 +4 AB and "+4 Physical Damage"; Dex 21 / Str 16 +4 AB, AC 10 + 5 + 4)."""
        ss = self.classes.get("Spellsword", 0)
        if not ss or self.classes.get("Monk"):
            return None, 0
        v = min(ss // 7, max(0, R.mod(self.hard["Int"])))
        return ("Str" if self.hard["Str"] >= self.hard["Dex"] else "Dex"), v

    def imbue_tier(self, steps):
        """The imbue / strike tier: by Spellsword level (1-5, 6-10, ...) and by hard Int (13, 14, ...), the lower."""
        ss = self.classes.get("Spellsword", 0)
        by_lv = min(5, (ss - 1) // 5) if ss else -1
        by_int = min(5, self.hard["Int"] - steps)
        return min(by_lv, by_int)

    def spellsword_lines(self):
        ss = self.classes.get("Spellsword", 0)
        if not ss:
            return []
        hi, si = R.mod(self.hard["Int"]), self.mods["Int"]
        path = self.spellsword_path()
        attr, wa = self.weave_affinity()
        out = [("Weave Affinity", f"+{wa} AB and {'damage' if attr == 'Str' else 'dodge AC'} ({attr} primary; 1 per 7 levels, "
                                  f"at most hard Int mod {hi})" if attr else "off (Monk levels)")]
        if path == "Arcane Marauder":
            out[0] = (out[0][0], out[0][1] + "; only with a two-handed weapon (Arcane Marauder)")
        t = self.imbue_tier(13)
        dmg = ("1d4 + 1", "1d6 + 1", "1d8 + 1", "2d4 + 2", "2d6 + 2", "2d8 + 2")
        out.append(("Imbue Weapon", f"weapon +{ss // 6} AB, {dmg[t] if t >= 0 else 'no damage (hard Int 13)'} of the element; "
                                    f"{1 + (path == 'Abjurant Champion') + self.has('Two-Weapon Fighting')} a day (in Buffs)"))
        if ss >= 6:
            st = self.imbue_tier(13)       # 6-10 & Int 14: tier 1 ... 26-30 & Int 18: tier 5
            sdmg = ("+2", "+2d2", "+2d4", "+2d6", "+2d8")
            out.append(("Elemental Strike", (f"{sdmg[st - 1]} elemental (x1.5 with the matching imbue)" if st >= 1 else
                                             "+2 at level 6 needs hard Int 14") +
                        f"; DC {10 + ss // 2 + si} (+5 with the matching imbue)" +
                        ("; Greater at 16: acid / cold / lightning / fire / negative effects" if ss >= 16 else "")))
        if ss >= 11 and path != "Arcane Marauder":
            at = self.imbue_tier(14)
            arm = {2: "5% / 2/-", 3: "10% / 5/-", 4: "20% / 10/-", 5: "30% / 15/-"}
            lv_t = 2 + (ss >= 15) + (ss >= 20) + (ss >= 25)
            int_t = 2 + (self.hard["Int"] >= 16) + (self.hard["Int"] >= 17) + (self.hard["Int"] >= 18) if self.hard["Int"] >= 15 else 1
            out.append(("Imbue Armor", f"armour +{ss // 6} AC; {arm.get(min(lv_t, int_t), 'nothing (hard Int 15)')} immunity / "
                                       "resistance to the element (in Buffs)" +
                        (f"; Greater (26): attackers take {hi} of it, plus the element's extra" if ss >= 26 else "")))
        if ss >= 26 and path != "Abjurant Champion":
            md = ("2", "2d2", "2d4", "2d6", "2d8")
            mi = min(4, self.hard["Int"] - 14)
            out.append(("Elemental Maelstrom", f"whirlwind + hard Int {hi} to hit, {md[mi] if mi >= 0 else 'no'} elemental to "
                                               f"everyone nearby; DC {15 + ss // 2 + si}; 1 a minute"))
        extra = [t for lv, t in ((26, "+3 CL vs dispels"), (27, "a bonus attack a round (not with Monk levels)"),
                                 (28, "breaches take 1 fewer ward")) if ss >= lv]
        if extra:
            out.append(("Epic", "; ".join(extra)))
        if self.true_strike_attack():
            out.append(("80% Spellsword", "True Strike from your spellbook: +1 attack a round (in Buffs); Blackstaff DC as Elemental "
                                         "Strike; Mordenkainen's Disjunction weaker"))
        if path == "Abjurant Champion":
            out.append(("Abjurant Champion", f"imbue a shield: +{1 + ss // 8} shield AC, DR 5/+{min(4, hi + 1)} (in Buffs); no Maelstrom; "
                                             "Elemental Strike has spell failure"))
        elif path == "Arcane Marauder":
            out.append(("Arcane Marauder", f"physical resistance {min(5, max(0, hi))}/-; Weapon Specialization at 14, Epic at "
                                           "28 (pick them for its weapon); no Imbue Armor"))
        elif path == "Bladesinger":
            out.append(("Bladesinger", f"light armour, longsword / rapier, empty off hand: +{min(6, 3 + min(max(0, hi), ss // 8))} "
                                       "shield AC, +10% speed, spell failure reduction kept"))
        out.append(("Spells", "no 9th-level spells, epic spells or Epic Spell Focus; components for 7th / 8th"))
        return out

    def specialist_lines(self):
        """Specialist (wiki page): epic-only, bonus feats 3 / 6 / 9 (Skill Focus / Epic Skill Focus); with Commoner
        levels, 4 trade skill points a level (Specialist levels too)."""
        sp = self.classes.get("Specialist", 0)
        if not sp:
            return []
        out = [("Bonus feats", f"at Specialist 3, 6, 9: any Skill Focus or Epic Skill Focus ({sp // 3} so far)")]
        if self.classes.get("Commoner"):
            lv = self.classes["Commoner"] + sp
            out.append(("Tradeworker", f"4 trade skill points a level with Commoner, Specialist levels too: {4 * lv} "
                                       "from levels (Commoner 30 = Commoner 21 / Specialist 9 = 120)"))
        return out

    WIZ_SCHOOLS = {     # wiki Wizard page: opposed school, signature spells, passive / GSF / ESF bonuses
        "Abjuration": ("Conjuration", "Globe of Invulnerability, Greater Dispelling",
                       "+1 breach resistance at 20 and 28; Shield spell's force DR one tier higher",
                       "+2 saves from Protection from Spells", "+2 effects breached by Greater Spell Breach / Disjunction"),
        "Conjuration": ("Transmutation", "Acid Fog, Cloudkill", "summons one tier higher; Black Blade +5",
                        "no hostile summons; summon SR 15 + level / 2", "Monolith from Summon IX, hasted summons, double Planar Conduit"),
        "Divination": ("Illusion", "True Seeing, Feeblemind", "True Seeing's truesight +1 round",
                       "Clairaudience / Clairvoyance turns per level", "4 min scrying, Premonition +7 DR"),
        "Enchantment": ("Illusion", "Good Hope, Crushing Despair", "dominated creatures scale like summons",
                        "Dominate hours per level", "stronger Crushing Despair; Good Hope +1 per 15 base Leadership (counted in Buffs)"),
        "Evocation": ("Conjuration", "Isaac's Greater Missile Storm, Bigby's Forceful Hand", "11 missiles from the missile storms",
                      "+1 Evocation DC", "Evocation needs no spell components"),
        "Illusion": ("Enchantment", "Phantasmal Killer, Illusory Fall", "Bluff and Perform + Wizard level / 3",
                     "mimic a stat; +10 hidden mimic checks", "longer Invisibility, more Improved Invisibility concealment"),
        "Necromancy": ("Divination", "Circle of Death, Undeath to Death", "+2 undead caster level; Circle of Death as a Pale Master",
                       "double necromancy summon bonuses, SR 15 + level / 2", "two Dread Mummies sometimes"),
        "Transmutation": ("Conjuration", "Tenser's Transformation (3 rounds longer), Flesh to Stone",
                          "animal spells (Bull's Strength...) maximized", "+1 to animal spells",
                          "Tenser's: +1 AB / 10 levels, +1 Str / Dex, max HP"),
    }

    def wizard_lines(self):
        wz = self.classes.get("Wizard", 0)
        if not wz:
            return []
        school = self.p.b.school or "General"
        ap = (getattr(self.p.b, "overrides", None) or {}).get("arcane_path")
        if ap == "Wild Mage":
            dc_off = wz + 3 * (wz // 6)
            rep = [f"{c}: {max(0, min(100, 100 - (dc - dc_off)))}%" for c, dc in ((5, 35), (6, 50), (7, 65), (8, 80), (9, 95))
                   if wz >= 2 * c - 1]
            out = [("Wild Mage", "5% Greater Wild Surge on arcane spells; spell levels 1-4 always replenished"
                                 + (", " + ", ".join(rep) if rep else "") + " (not inficast spells)"),
                   ("Nahal's Reckless Dweomer", f"{1 + wz // 6} uses, one back every 5 minutes"),
                   ("Chaotic Affinity", "surges scale with Wizard level; Prismatic Spray rolls twice; Arcane Flux 5%")]
            if wz >= 21:
                out.append(("Fatidical Manipulation", "-fate N: the next surge is " + (f"N to N+{28 - wz}" if wz < 28 else
                                                       "exactly N") + " (30 min cooldown; hard Wizard levels only)"))
        elif school == "General":
            out = [("Generalist", "Arcane Flux 15% from cantrips" + ("; Spell Clutch at 21: resets level 1-2 spells, 30 min or "
                                                                      "rest" if ap != "Wild Mage" else ""))]
        else:
            opp, sig, passive, gsf, esf = self.WIZ_SCHOOLS.get(school, ("?", "", "", "", ""))
            out = [("Specialist", f"{school}: +1 spell a day per level; no {opp} spells, scrolls or wands (sequencers are fine)"),
                   ("Passive", passive)]
            if wz >= 10:
                out.append(("Arcane Defense", f"free Arcane Defense ({school}) at 10"))
            if wz >= 15:
                out.append(("Signature spells", f"{sig}: 90 s cooldown"))
            if self.has(f"Greater Spell Focus ({school})"):
                out.append(("Greater Spell Focus", gsf))
            if self.has(f"Epic Spell Focus ({school})"):
                out.append(("Epic Spell Focus", esf + (" (needs Wizard 21?)" if wz < 21 else "")))
            if wz >= 21:
                out.append(("Arcane Flux", f"triggers from all {school} spells, not only hostile ones"))
        if wz >= 28:
            out.append(("Dispels", f"+{wz - 27} caster level vs dispels (dispel cap 33)"))
        out.append(("Spell components", "7th-level spells cost 1, 8th 2, 9th 3"))
        return out

    def sorcerer_lines(self):
        """Sorcerer (wiki page): extra spells known, spell components, wands."""
        so = self.classes.get("Sorcerer", 0)
        if not so:
            return []
        extra = [t for lv, t in ((13, "+1 3rd-level"), (17, "+1 6th-level")) if so >= lv]
        out = [("Extra spells known", ", ".join(extra) + " (Arelith, at 13 and 17)" if extra else "+1 3rd-level at 13, +1 6th at 17")]
        if so >= 14:
            out.append(("Spell components", "7th-level spells cost 1, 8th 2, 9th 3 (Alchemy / Art Crafting)"))
        out.append(("Spellbound wands", "you can apply metamagic to spellbound wands"))
        return out

    def shifter_lines(self):
        """Shifter (wiki page): forms by level, which ones are unlimited."""
        sh = self.classes.get("Shifter", 0)
        if not sh:
            return []
        forms = [f for lv, f in self.SHIFTER_FORMS if sh >= lv]
        inf = [n for lv, n in ((4, "Greater Wildshape I"), (7, "II"), (10, "III"), (13, "humanoid shapes"), (16, "IV"))
               if sh >= lv]
        return [("Forms", "; ".join(forms)),
                ("Unlimited uses", ", ".join(inf) if inf else "none yet (Infinite Greater Wildshape I at 4)"),
                ("While polymorphed", "+10 to your disguise; Ki Barrier off; Plant Shape: See Invisibility instead of "
                                      "True Seeing (shape stats aren't modelled yet)")]

    def shadowdancer_lines(self):
        sd = self.classes.get("Shadowdancer", 0)
        if not sd:
            return []
        es = self.has("Epic Shadowlord")
        pts = 1 + sd // 2 + max(self.mods["Cha"], self.mods["Int"]) + (5 if es else 0)
        out = [("Shadow Points", f"{pts} (1 + Shadowdancer / 2 + best of Cha / Int" + (" + 5 Epic Shadowlord" if es else "")
                + f"); full in 5 min, {15 * (sd // 4)}% faster, x1.5 in Darkness")]
        ev = self.shadow_evade()
        if ev:
            out.append(("Shadow Evade", f"{ev[0]}% concealment, +{ev[1]} dodge AC, {ev[2]} DR, One With Shadow doubled; "
                                        "1 point every 3 rounds (free in Darkness); off with Divine Shield / Might (in Buffs)"))
        if sd >= 3:
            isa = (sd + 5 + (5 if es else 0)) // 3
            if self.has("Path: Shadow Mage"):
                isa_txt = "no sneak dice from it (Shadow Mage: a caster level a Shadowdancer level instead)"
            elif self.has("Shadow Magic") and not (self.has("Dodge") and self.has("Mobility")):
                isa_txt = "no sneak dice from it until you have Dodge and Mobility (Shadow Magic)"
            else:
                isa_txt = f"you get {isa}d6 Improved Sneak Attack within 16 m (-shadow_conduit passes it on: needs Dodge and Mobility)"
            out.append(("Manifest Shadow", f"undead, {self.shadow_level() + 5 + (5 if es else 0)} hit dice; {isa_txt}; "
                                           "3 min cooldown"))
        if sd >= 6:
            out.append(("Shadow Jump", "2 min cooldown (45 s at higher levels); fails into lit areas"
                        + (f"; Shadow Displacement {max(1, 6 - (sd - 10) // 2)} min" if sd >= 10 else "")))
        if self.has("Shadow Magic"):
            mod = max(self.mods["Int"], self.mods["Cha"])
            out.append(("Shadow Magic", f"shadow spells cost their level in Shadow Points; DC 5 + spell level + {sd} + "
                                        f"synergy levels / 4 + {mod} (or hard Perform / 3); +2 per Illusion focus, "
                                        "+2 in Darkness"))
        return out

    def rogue_lines(self):
        """Rogue page: the "combined level" features (Rogue levels needed for most), traps, Shady Deals."""
        if not self.classes.get("Rogue"):
            return []
        comb = self.rogue_combined()
        ab = self.rogue_combined(("Rogue", "Harper Scout", "Zhentarim Operative"))
        speed = 30 if comb >= 24 else 20 if comb >= 20 else 10 if comb >= 16 else 0
        if speed and self.classes.get("Monk"):
            speed -= 10
        out = [("Combined level", f"{comb} (Rogue, Assassin, Harper Scout, Invisible Blade, Shadowdancer, Zhentarim "
                                  "Operative - Rogue levels needed)")]
        out.append(("Stealth", (f"{speed}% less stealth speed penalty" if speed else "no speed bonus yet (16 / 20 / 24)")
                    + (f"; leaving stealth +{2 if ab >= 24 else 1} AB for 1 round (Rogue / Harper Scout / Zhentarim "
                       f"Operative {ab})" if ab >= 18 else "")))
        scomb, sab = self.rogue_specialty()
        out.append(("Specialty weapons", f"+{sab} AB with finesse weapons (counts for DR); +1 at 19, +2 at 24"
                    + (f" (level {scomb} with 2/3 of your Seeker levels)" if scomb > comb else "")))
        out.append(("Lightly Armored", f"Dex lost to a light armour's cap comes back as armour AC, up to {max(1, comb // 4)}"
                    + (" - removed by the Seeker path" if self.has("Path of the Seeker") else "")))
        traps = sum(self.classes.get(k, 0) for k in ("Rogue", "Assassin", "Harper Scout", "Zhentarim Operative")) // 5
        out.append(("Traps you set", f"+{traps} save DC (1 per 5 Rogue / Assassin / Harper Scout / Zhentarim levels)"))
        if self.has("Blinding Speed"):
            bs = sum(self.classes.get(k, 0) for k in ("Rogue", "Assassin", "Harper Scout", "Invisible Blade", "Shadowdancer",
                                                       "Swashbuckler", "Zhentarim Operative"))
            out.append(("Blinding Speed", f"{max(0, 8 - bs // 6)} turn cooldown (8, -1 per 6 combined levels incl. "
                                          "Swashbuckler)"))
        r = self.classes["Rogue"]
        deals = [n for lv, n in ((12, "Smoke Screen"), (14, "Exploding Holy Flask"), (16, "Dust of Silence"),
                                 (18, "Disjunction Shard"), (20, "Mirror Dust"), (22, "Beholder Dust"),
                                 (24, "Paralytic Caltrops, Flashbang")) if r >= lv]
        if deals:
            out.append(("Shady Deals (-rogue)", ", ".join(deals) + " (using grenades needs Method: Grenadier Basics)"))
        return out

    # ------------------------------------------------------------ Ranger (the Great Ranger Migration, 2026-11-05)
    def ranger_path(self):
        return next((p for p in ("Marksman", "Skirmisher", "Highlander", "Warden") if self.has(f"Ranger Path: {p}")), None)

    def fe_bonus(self):
        """Favored Enemy bonus: 1 + 1 per 5 Ranger levels (the base game's damage bonus; the rework's formulas use it)."""
        r = self.classes.get("Ranger", 0)
        return 1 + r // 5 if r else 0

    def favored_lines(self):
        """What a weapon (or your fists) adds against favored enemies: lines to tick. +1 + Ranger / 5 damage (feat text; PGCC, user,
        2026-11-27: +7 at Ranger 30; a Harper's stays +1), Bane of Enemies +2 AB and 2d6 (feat text), and Hunter's Mark on an
        enemy that's favored already (PGCC log, user, 2026-12-22: +2 at Ranger 30; see ranger_lines)."""
        fe = self.fe_bonus() or (1 if any(f.startswith("Favored Enemy") for f in self.feats) else 0)
        if not fe:
            return []
        out = [f"only {fe} physical vs your favored enemies (Favored Enemy)"]
        if self.has("Bane of Enemies"):
            out += ["only 2d6 damage vs your favored enemies (Bane of Enemies)",
                    "only Attack +2 vs your favored enemies (Bane of Enemies)"]
        r = self.ranger_level()
        if r >= 6 and self.classes.get("Ranger"):
            out.append(f"only {2 if r >= 21 else 1} physical vs a favored enemy you marked (Hunter's Mark)")
        return out

    def true_strike_attack(self):
        """Does True Strike give an attack a round? At 80% Spellsword levels (wiki Spellsword page)."""
        ss = self.classes.get("Spellsword", 0)
        return bool(ss) and 5 * ss >= 4 * self.level

    def skirmisher_shield(self):
        """Skirmisher, dual-wielding in light or no armour: +1 shield AC + 1 per (FE bonus / 2), at most 4."""
        if self.ranger_path() != "Skirmisher" or not hasattr(self, "gear"):
            return 0
        g = self.gear
        if not (g.weapon("Main hand") and g.worn("Off hand") and not g.shield()):
            return 0
        if (g.armour_base() or 0) > 3 if g.worn("Armour") else False:
            return 0
        return min(4, 1 + self.fe_bonus() // 2)

    def domain_lines(self):
        """[(domain, what it gives)] of a Cleric: the domain feats' own text in the game; the Cleric level a power needs is
        from the wiki's domain pages. Skill bonuses are in the skills already, so they're left out here."""
        cl = self.classes.get("Cleric", 0)
        out = []
        for dn in (getattr(self.p.b, "domains", None) or []) if cl else []:
            f = self.d.feat_by_name.get(f"Domain Power - {dn}")
            if not f:
                continue
            text = f["description"]
            m = re.search(r"Domain Power: (.+?)(?:Domain Spell List:|\n|$)", text)
            need = R.DOMAIN_POWER_LEVEL.get(dn, 0)
            power = m.group(1).strip() if m else "none"
            out.append((f"{dn} power", power + (f" - needs Cleric {need}" if need > cl else "")))
            for x in re.findall(r"^- (.+)$", text, re.M):
                if not x.startswith("Skill Bonuses"):
                    what, _, rest = x.partition(": ")
                    out.append((f"{dn}: {what}", rest) if rest else (dn, x))
        return out

    def sprint_lines(self):
        """Sprint (everyone) and Dirty Fighting (with the feat): wiki Feat changes page."""
        third = sum(n for c, n in self.classes.items()          # levels in classes with medium or high base attack
                    if self.d.class_by_name[c]["bab"][9] >= 7) // 3
        st, dx, con = (R.mod(self.hard[a]) for a in ("Str", "Dex", "Con"))
        speed = 150 if creature_size(self.p) >= 4 else min(150, 105 + 5 * max(0, st) + 5 * max(0, dx))
        out = [("Sprint", f"+{speed}% speed for {max(1, con) + third} rounds ({5 + third} mounted, at +150%), every 3 minutes")]
        if self.has("Dirty Fighting"):
            best, sk = max((self.skill(s)[0], s) for s in ("Bluff", "Sleight-of-hand", "Taunt", "Intimidate"))
            out.append(("Dirty Fighting", f"DC {10 + self.level // 3 + max(0, best) // 6} (10 + level / 3 + {sk} {best} / 6), "
                                          f"1d4 {self.mods['Dex']:+d} damage, at -4 AB, every 9 s: blind (Reflex), daze or stun "
                                          "(Fortitude), slow or confuse (Will)"))
        return out

    def ranger_lines(self):
        r = self.ranger_level()
        if not r:
            return []
        path, fe = self.ranger_path(), self.fe_bonus()
        spec = next((f[13:] for f in sorted(self.feats) if f.startswith("Ranger Spec: ")), None)
        out = [("Favored Enemy bonus", f"+{fe} (1 + Ranger {self.classes['Ranger']} / 5) damage, Listen, Spot and Taunt against them "
                                       "(tick the damage under your weapon)")]
        if r > self.classes["Ranger"] and self.cleric_path_level("Seeker", "Warpriest"):
            out.append(("Cleric path synergy", f"path features and feats at Ranger level {r} (+ 2/3 of Cleric levels; from the "
                                               "wiki, not tested in game yet)"))
        elif r > self.classes["Ranger"]:
            out.append(("Shaman synergy", f"path features and feats at Ranger level {r} (+ 2/3 of Shaman levels; PGCC: "
                                          "works with the new paths)"))
        # KenC's Ranger patch (Discord, 2026-12): vs a favored enemy +1 damage, was 1d4 (2d4 from Ranger 21). The user's
        # PGCC combat log 2026-12-22, Ranger 30 vs a human (favored enemy): "+2 Base" damage for 3 minutes. +2 from 21
        # is assumed, where it used to step up; only 30 was tested
        if r >= 6:
            out.append(("Hunter's Mark", "the marked target counts as a favored enemy; if it already is, "
                        + ("+2 damage for 3 minutes" if r >= 21 else "+1 damage")))
        # KenC's Ranger patches (Discord, 2026-12): maneuver DC 15 + effective Ranger / 3 + hard Con mod; vs a favored
        # enemy + FE bonus + hard Wis mod; +2 with Bane of Enemies. Warden Charge, Pack Strike, Hordebreaker Fear.
        dc = 15 + r // 3 + R.mod(self.hard["Con"])
        fe_dc = dc + fe + R.mod(self.hard["Wis"])
        bane = 2 if self.has("Bane of Enemies") else 0
        out.append(("Maneuver DC", f"{dc + bane}, {fe_dc + bane} vs a favored enemy (15 + Ranger {r} / 3 + hard Con; "
                                   f"favored enemy: + FE {fe} + hard Wis" + ("; +2 Bane of Enemies" if bane else "")
                                   + "). Warden Charge, Pack Strike, Hordebreaker Fear"))
        feats = {
            "Marksman": [(16, "Shot on the Run: moving costs 2 attacks a round instead of -8 ranged AB"),
                         (21, "Manyshot: a second attack on a hit at -5 AB (2-round cooldown)"),
                         (24, "+2 ranged damage"), (28, "+1 critical range with ranged weapons (counted)")],
            "Skirmisher": [(2, f"dual-wielding (light / no armour): +{min(4, 1 + fe // 2)} shield AC (1 + FE / 2, max 4)"),
                           (16, "Greater Two-Weapon Fighting: an off-hand attack at " + ("-5" if r >= 24 else "-10") +
                            " after both hands hit (double weapons too)"),
                           (21, f"Relentless Motion: +{1 + fe // 3} dodge AC while sprinting (in Buffs)")],
            "Highlander": [(16, f"Power Attack Mastery (two-handed, Power Attack): AB penalty -{fe // (2 if r >= 28 else 3)}"
                                f" less, {(2 if r >= 28 else 1) * fe}% physical immunity (counted)"),
                           (21, "two-handed Power Attack: Blade Thirst heals x1.5"),
                           (24, "Blade Thirst applies Massive Criticals (2d8, counted)")],
            "Warden": [(2, f"Field Equipment (one-handed + off-hand item): shield -{1 + fe // 3 + (1 if r >= 24 else 0)} AC "
                           f"on the first enemy struck; torch fire counterattack {r // (2 if r >= 24 else 3)} + Con + FE, "
                           f"-{1 + fe // 3} AB; lantern -{2 + fe // 2} stealth nearby; a main-hand torch with a shield "
                           f"or lantern works too"),
                       (16, "Field Technique (shield knockdown while sprinting / torch +d6 / lantern double); a shield "
                            "bash cuts Sprint's cooldown to 30 s"),
                       (21, "Field Equipment lasts 3 rounds")],
        }.get(path, [])
        got = [t for lv, t in feats if r >= lv]
        out.append(("Path", (f"{path}: " + "; ".join(got)) if path and got else (path or "pick one at Ranger 2")))
        if r >= 12:
            wis = max(0, R.mod(self.hard["Wis"]))
            text = {"Wild-Stalker": "Hunter's Patience (up to FE stacks of d6 Brutal Attack on the marked target); "
                                    f"Predator +{r // 10}d6 Improved Sneak Attack (in Buffs); poison DC +{(r - 12) // 3} "
                                    "(+1 per 3 Ranger levels after 12)",
                    # feat text and wiki: half the bonus (the first announcement had all of it)
                    "Foe-Slayer": f"bleeding {fe // 2} vs the marked target (x1.5 at 4 Hunter's Focus stacks); Predator "
                                  f"{fe // 2} + d4 bleeding biteback; Foe-Slaying: hitting a target under 25% HP with 6+ "
                                  f"Hunter's Mark stacks adds {wis} bleeding and heals you {wis} (base Wis mod); a kill "
                                  f"regenerates {wis} every 3 s for 3 rounds; 12 s cooldown",
                    "Horde-Breaker": "a free attack each round on a nearby enemy; Predator: Cleave"
                                     + (" / Great Cleave" if r >= 24 else ""),
                    "Beast-Master": "the companion gets half your FE and Bane bonuses, Pack Strike; Predator: companion "
                                    f"{1 + r // 12} vampiric regeneration, and Predator on your companion too"}.get(
                spec, "pick one at Ranger 12")
            out.append(("Specialization", f"{spec}: {text}" if spec else text))
        rl = self.classes["Ranger"]
        if rl >= 5:             # wiki Ranger page, Favored Enemies: a slot per 5 levels, one more at 27 and 30, and one for a
            wis = self.mods["Wis"]          # Wis modifier of 1 at 10, 2 at 20 and 3 at 30
            by_wis = sum(1 for lv, m in ((10, 1), (20, 2), (30, 3)) if rl >= lv and wis >= m)
            out.append(("Studied enemies", f"{rl // 5 + (rl >= 27) + (rl >= 30) + by_wis} slots ({by_wis} from Wis): kill 100 "
                                           "of a race, then -ranger study <race>"))
        toks, etoks = sum(rl >= x for x in (7, 13, 19)), sum(rl >= x for x in (21, 24, 27, 30))
        if toks:
            out.append(("Companion training", f"{toks} feat{'s' * (toks > 1)} for your animal companion"
                                              + (f" and {etoks} epic" if etoks else "")))
        if rl >= 2:
            out.append(("Wilderness", f"+{rl // 2} on climbing checks (not on the sheet)" +
                        ("; +20% speed for your party out of combat" if rl >= 18 else "")))
        if self.classes.get("Druid"):        # KenC's patch: the companion's level adds Ranger and Druid levels
            out.append(("Animal companion", f"level {self.classes['Ranger'] + self.classes['Druid']} (Ranger + Druid)"))
        return out

    # ------------------------------------------------------------ Paladin Oaths (wiki Paladin page)
    OATH_SKILL = {"Inquisition": "Spot", "Perseverance": "Heal", "Reckoning": "Concentration", "Vengeance": "Leadership",
                  "the Ancients": "Animal Empathy"}

    def oath(self):
        """(name without "Oath of ", tier 1-3) or (None, 0). In game each tier replaces the one before (PGCC, user
        2026-11-27: a Paladin 30's feat list has only "Epic Oath of Vengeance"), so any tier counts."""
        for k in self.OATH_SKILL:
            t = 3 if self.has(f"Epic Oath of {k}") else 2 if self.has(f"Greater Oath of {k}") else                 1 if self.has(f"Oath of {k}") else 0
            if t:
                return k, t
        return None, 0

    def oath_ab(self):
        """Passive AB +1 at the Greater Oath, +2 at the Epic one (the Ancients: still +1)."""
        k, t = self.oath()
        return 0 if t < 2 else 1 if (t == 2 or k == "the Ancients") else 2

    def oath_damage(self):
        return max(0, self.oath()[1] - 1)

    def paladin_lines(self):
        k, t = self.oath()
        pal = self.classes.get("Paladin", 0)
        if not pal:
            return []
        eff = sum(self.classes.get(c, 0) for c in R.OATH_CLASSES)
        out = [("Oath", (f"{['', 'Oath', 'Greater Oath', 'Epic Oath'][t]} of {k}: +{3 * t} {self.OATH_SKILL[k]}, "
                         f"+{self.oath_ab()} AB, +{self.oath_damage()} divine damage" if k else
                         "pick one at Paladin 6") + f" (Paladin + Harper Priest / Paragon {eff}; tiers at 16 and 26)")]
        out.append(("Lay on Hands", f"{5 if k == 'Perseverance' and t >= 2 else 10} min cooldown"
                    + ("; +25% on yourself, and heals you a bit when used on others" if k == "Perseverance" and t >= 3 else "")))
        if pal >= 3:
            out.append(("Remove Disease", "3 min cooldown" + {
                "Perseverance": "; also cures most negative effects (ability / AC / AB decrease, curse, charm, stun...)",
                "the Ancients": f"; +{5 if t >= 3 else 4} AC barkskin (in Buffs)" if t >= 2 else ""}.get(k, "")))
        extra = {"Inquisition": ["+1d2 turn checks per tier", "Bless Weapon 2d10 on your own weapon" if t >= 2 else "",
                                 "Eldritch Blasts 20% less on you, 50% to bypass crit immunity" if t >= 3 else ""],
                 "Perseverance": ["Heal spells empowered; Bless Weapon heals you 2 a hit (+1 at 16, 21, 26)" if t >= 2 else "",
                                  "Holy Sword heals you and allies 5 a hit; Inspire Courage (+2 saves, restoration)" if t >= 3 else ""],
                 "Reckoning": ["Heroic Shield (guard only)",
                               f"divine biteback 1d8 + {max(0, R.mod(self.hard['Cha']))} (hard Cha)" if t >= 2 else "",
                               "Divine Shield +2 with a shield; Holy Sword 3 rounds a level, +5 regeneration, -2 AB on hits"
                               if t >= 3 else ""],
                 "Vengeance": ["+10% movement speed",
                               "Divine Might +2 damage (+3 two-handed); Holy Sword +1d6 divine vs evil" if t >= 3 else ""],
                 "the Ancients": ["animal language, turn animals / beasts / vermin",
                                  "Holy Sword hits entangle (90% slow, Reflex)" if t >= 3 else ""]}.get(k, [])
        if [x for x in extra if x]:
            out.append(("Oath abilities", "; ".join(x for x in extra if x)))
        if pal >= 21:
            out.append(("Dispels", "+3 caster level vs dispels at Paladin 21 (2 less with Harper Priest 3+)"))
        return out

    def pale_master_lines(self):
        """Pale Master (wiki page): touches' DCs, summons, the free epic spells."""
        pm = self.classes.get("Pale Master", 0)
        if not pm:
            return []
        mod = max(self.mods["Int"], self.mods["Cha"])
        foci = sum(1 for f in ("Spell Focus (Necromancy)", "Greater Spell Focus (Necromancy)",
                               "Epic Spell Focus (Necromancy)") if self.has(f))
        out = [("Bone Skin", f"+{self.pale_master_dodge()} dodge AC (+1 at 1, +1 every 4th level)")]
        if pm >= 6:
            out.append(("Undead Graft", f"paralysing touch, DC {14 + mod + 2 * foci} (14 + Int / Cha {mod} + 2 per "
                                        f"necromancy focus {foci}); 10 min cooldown; heals undead 1d5+5 x {pm}"))
        if pm >= 10:
            out.append(("Deathless Master Touch", f"DC {17 + (pm - 10) // 2 + mod + 2 * foci} (17 + 1 per 2 levels past "
                                                  f"10 + Int / Cha + 2 per focus); 10 min; heals undead 1d10+10 x {pm}, "
                                                  "controls hostile undead"))
        out.append(("Undead summons", f"spell resistance {6 + pm}; full caster level for undead summons; "
                                      "Dracolich stream"))
        free = [f for f in ("Epic Spell Focus (Necromancy)", "Epic Spell: Mummy Dust", "Epic Spell: Dragon Knight")
                if self.has(f)]
        out.append(("Free at 10 / 13 / 16", (", ".join(free) if free else "none yet") +
                    " (ESF Necromancy needs GSF Necromancy; the epic spells need Int or Cha 20)"))
        if pm >= 6:
            out.append(("Permanent", "6+ Pale Master levels: any relevel must keep at least 6"))
        return out

    # ------------------------------------------------------------ Monk disciplines (wiki Monk page + Kenji's update)
    MONK_TIERS = ("Novice", "Practitioner", "Adept", "Master")
    MONK_WEAPONS = {"Club", "Dagger", "Great Club", "Giant Spear", "Handaxe", "Kama", "Katana", "Katar", "Wakizashi",
                    "Naginata", "Nodachi", "Sai", "Pike", "Spear", "Yari", "Cane", "Quarterstaff", "Shuriken", "Dart",
                    "Light Crossbow", "Heavy Crossbow", "Sling", "Giant Club", "Colossal Spear"}

    # +1 AB with these weapons (Arelith news "The Way of the Monk", 2026-12-17)
    TECHNIQUE_WEAPONS = {"Technique: Beggar's Staff": {"Quarterstaff", "Cane", "Great Club", "Club"},
                         "Technique: Eight Trigram Spear": {"Spear", "Naginata", "Pike"},
                         "Technique: Night Fang Piercer Art": {"Katar", "Kama", "Shuriken"},
                         "Technique: Nine Sword of the Recluse": {"Sai", "Wakizashi", "Katana", "Nodachi"}}

    def monk_tier(self, disc):
        """0 (none) .. 5 (Ascension) in Body / Mind / Spiritual / Martial."""
        n = sum(1 for t in self.MONK_TIERS if self.has(f"Discipline: {disc} ({t})"))
        return n + (1 if n == 4 and self.has(f"Ascension of Discipline: {disc}") else 0)

    def monk_saves(self):
        """Soft saves (Fort, Ref, Will): Martial Reflex, Mind Will +1 a tier from Practitioner; Spiritual Master +1
        universal, Ascension +2. Body's Fortitude (+1 a tier on the wiki) isn't given in game: PGCC (user, 2026-11-27,
        Monk 30, Body and Martial Master) Fortitude 15 = 14 + Con 1, Reflex 20 = 14 + Dex 3 + Martial 3."""
        f = 0
        r, w = (max(0, self.monk_tier(x) - 1) for x in ("Martial", "Mind"))
        sp = {4: 1, 5: 2}.get(self.monk_tier("Spiritual"), 0)
        return f + sp, r + sp, w + sp

    def ki_barrier(self, armour_base=0, shield=False, polymorphed=False):
        """Ki Barrier shield AC: the Wis modifier with no armour or cloth, 2/3 in light armour (and for Cloistered /
        Evangelist / Healer Clerics, not stacking) - full again at Body Ascension; nothing in medium / heavy armour,
        with a shield or polymorphed. Body Master: +1. Returns (value, why)."""
        if not self.has("Ki Barrier"):
            return 0, ""
        if shield or armour_base > 3 or polymorphed:
            return 0, "Ki Barrier: off with a shield, in medium / heavy armour or polymorphed"
        bt = self.monk_tier("Body")
        wis = max(0, self.mods["Wis"])
        cleric = any(self.has(f"Path of the {p}") for p in ("Cloistered", "Evangelist", "Healer"))
        two_thirds = (armour_base > 0 or cleric) and bt < 5
        v = wis * 2 // 3 if two_thirds else wis
        v += 1 if bt >= 4 else 0
        why = f"Ki Barrier (Wis{' x 2/3' if two_thirds else ''}" + (", +1 Body Master" if bt >= 4 else "") + ")"
        return v, why

    def ki_strike(self):
        """Ki Strike: unarmed AB and damage +(Body tier - 1) for Monks; Vigilante +1 at 8, +2 at 14; Improved Ki Strike
        +1 more (the feat texts)."""
        # game files, 2026-12-25: a Vigilante is now given this feat at 8 (cls_feat). Before that update there was none
        # (PGCC, user, 2026-11-28, Vigilante 2-14 unarmed: BAB + Str only). The new one isn't tested in game yet
        vig = self.classes.get("Vigilante", 0)
        if not self.has("Ki Strike"):
            return 0
        v = max(0, self.monk_tier("Body") - 1) if self.has("Ki Strike") else 0
        if not v and vig:
            v = 2 if vig >= 14 else 1 if vig >= 8 else 0
        return v + (1 if self.has("Improved Ki Strike") else 0)

    def martial_ab(self):
        """Martial Adept +1 AB, Master +2 (soft; unarmed or a monk weapon). At Ascension the Master +1 moves onto the
        weapon as a temporary attack bonus, with +1 Sure Strike."""
        t = self.monk_tier("Martial")
        return 2 if t >= 4 else 1 if t >= 3 else 0

    def spirit_shield_sr(self):
        if not self.has("Spirit Shield"):
            return 0
        isr = min(5, sum(1 for r in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
                         if self.has(f"Improved Spell Resistance {r}")))
        return 10 + self.classes.get("Monk", 0) // 2 + 2 * self.monk_tier("Spiritual") + 2 * isr

    def monk_immunities(self):
        out = []
        bt, mt = self.monk_tier("Body"), self.monk_tier("Mind")
        if self.has("Bone of Stone") and bt:
            v = {1: (5, 0, 0), 2: (5, 5, 0), 3: (5, 5, 5), 4: (10, 10, 10), 5: (15, 15, 15)}[bt]
            out += [f"{t} {x}% (Bone of Stone)" for t, x in zip(("Slashing", "Piercing", "Bludgeoning"), v) if x]
        if self.has("Skin of Bronze") and bt:
            v = {1: (5, 5, 0, 0), 2: (5, 5, 5, 5), 3: (10,) * 4, 4: (15,) * 4, 5: (20,) * 4}[bt]
            out += [f"{t} {x}% (Skin of Bronze)" for t, x in zip(("Fire", "Cold", "Acid", "Electrical"), v) if x]
        if self.has("Mental Fortress") and mt:
            v = (5, 10, 15, 20, 25)[mt - 1]
            out += [f"{t} {v}% (Mental Fortress)" for t in ("Psychic", "Sonic")]
        return out

    def monk_dr(self):
        out = []
        bt, mt = self.monk_tier("Body"), self.monk_tier("Mind")
        if self.has("Flesh of Steel") and bt:
            out += [(x, "Flesh of Steel") for x in (["10/+1", "5/+3"], ["10/+2", "5/+4"], ["15/+1", "10/+3", "5/+5"],
                                                    ["15/+2", "10/+4", "5/+6"], ["20/+1", "15/+3", "10/+5", "5/+7"])[bt - 1]]
        if self.has("Mental Fortress") and mt >= 2:
            v = (5, 10, 15, 20)[mt - 2]
            out += [(f"Psychic {v}/-", "Mental Fortress"), (f"Sonic {v}/-", "Mental Fortress")]
        return out

    def monk_lines(self):
        """The Monk block: tiers, Flurry, cooldowns and DCs of the actives."""
        mk = self.classes.get("Monk", 0)
        if not mk:
            return []
        tiers = {d: self.monk_tier(d) for d in ("Body", "Mind", "Spiritual", "Martial")}
        names = ("-", "Novice", "Practitioner", "Adept", "Master", "Ascension")
        out = [("Disciplines", ", ".join(f"{d} {names[t]}" for d, t in tiers.items() if t) or "none yet")]
        bt, mt, st, wt = tiers["Body"], tiers["Mind"], tiers["Spiritual"], tiers["Martial"]
        cd = 12 - 2 * mt
        con, hard_con = self.mods["Con"], R.mod(self.hard["Con"])
        if self.has("Flurry of Blows"):
            out.append(("Flurry of Blows", f"+1 attack at your top AB, all attacks {-1 if wt >= 5 else -2} (unarmed or "
                                           "monk weapons; not darts, crossbows, slings)"))
        if self.has("Ki Sprint"):
            out.append(("Ki Sprint", f"+{10 * bt}% speed always; active 150% for {max(1, hard_con)} (5 mounted) + 1/3 "
                                     "of your medium / high BAB class levels rounds, 3 min cooldown"))
        if self.has("Wholeness of Body"):
            heal = (2 if bt < 4 else 3) * mk * (max(1, hard_con) if bt >= 3 else 1)
            if st >= 4:
                heal *= max(1, R.mod(self.hard["Wis"]))
            out.append(("Wholeness of Body", f"heals {heal}, {cd} min cooldown"))
        if self.has("Empty Body"):
            conc = {2: "30%", 3: "50%", 4: "50%, 80% vs ranged", 5: "57%, 80% vs ranged"}.get(bt, "30%")
            dur = {0: "3 rounds", 1: "3 rounds", 2: "1 turn", 3: f"{mk} rounds", 4: f"{mk} rounds + 1 turn"}.get(st, f"{mk} rounds + 1 turn")
            out.append(("Empty Body", f"{conc} concealment for {dur}, {cd} min cooldown (in Buffs)"))
        harden = [f for f in ("Bone of Stone", "Skin of Bronze", "Flesh of Steel") if self.has(f)]
        if harden:
            out.append(("Harden (" + " / ".join(harden) + ")",
                        f"6 s petrified: 50% immunity to all damage (+{5 * bt}% to its own types); attackers' save DC "
                        f"{10 + con + 2 * bt + mk // 2}; {180 - 30 * mt} s shared cooldown"))
        if self.has("Quivering Palm"):
            out.append(("Quivering Palm", f"Fortitude DC {10 + mk // 2 + self.mods['Wis'] + bt}; bleeding "
                                          f"{self.mods['Str'] + self.mods['Dex'] + bt} a round for 1 turn"))
        # Katas and Equipoise (Arelith news "The Way of the Monk", 2026-12-17)
        if self.has("Martial Katas"):
            out.append(("Katas", "Deflect +2 dodge AC for 1 round; Lunge +5-25% damage by charge time; Trip at -4 AB "
                                 "(Discipline vs your attack roll + 4 per size); 10 s shared cooldown"))
        if self.has("Advanced Katas"):
            out.append(("Advanced Katas", f"Wide Sweep hits {wt} enemies; Pressure Point Fortitude DC "
                                          f"{10 + 2 * bt + mk // 2} (spell failure, -1 attack a round); Shatter Guard "
                                          "-half Dex AC (min 2), Discipline vs your AB - 4"))
        if self.has("Stance: Equipoise"):
            eq = max(0, self.mods["Str"]) + max(0, self.mods["Dex"])
            soft_con = max(0, self.mods["Con"] - hard_con)
            out.append(("Stance: Equipoise", f"{eq} bludgeoning biteback (Str + Dex mods) for "
                                             f"{max(0, hard_con) + soft_con // 3} rounds (hard Con + soft Con / 3)"))
        for f, kind, t in (("Meridian Flow: Yang", "Divine", st), ("Meridian Flow: Yin", "Arcane", mt)):
            if self.has(f) and t >= 2:
                out.append((f, f"+{(4, 11, 20, 25)[t - 2]} {kind} caster level vs dispels "
                                f"(wiki, 2026-11-25; the game's feat text says +{(4, 10, 18, 22)[t - 2]})"))
        tech = [f[11:] for f in sorted(self.feats) if f.startswith("Technique: ") and f != "Technique: Drunken Fist"]
        if tech:
            out.append(("Techniques", ", ".join(tech) + " (Beggar's Staff, Eight Trigram Spear, Night Fang, Nine Sword: "
                                                       "+1 AB with their weapons)"))
        return out

    def woc(self, w):
        """Is `w` one of the build's Weapons of Choice (Weapon Master)?"""
        # the game data spells most in lower case ("(longsword)") but the newer ones not ("(Colossal Sword)")
        want = f"weapon of choice ({w['name'].lower()})" if w else None
        return bool(w) and any(f.lower() == want for f in self.feats)

    def signature_bonus(self):
        """Method: Signature Weapon +1 AB / damage, +2 with Improved Method: Signature Weapon Mastery (wiki Liberator
        page; soft AB, so no DR piercing). Unarmed: chosen on gloves, then kept without them (PGCC)."""
        return 2 if self.has("Improved Method: Signature Weapon Mastery") else 1

    def gloves(self):
        """The gloves or bracers you're wearing, or None."""
        return self.gear.items["Gloves"] if hasattr(self, "gear") and self.gear.worn("Gloves") else None

    def brawler_attacks(self):
        """(extra unarmed attacks a round, [what costs one]). See unarmed_notes()."""
        if not self.has("Brawler"):
            return 0, []
        bab = self.p.bab(self.level)
        n = (bab >= 4) + (bab >= 9)
        why = []
        g = getattr(self, "gear", None)
        if g is not None:
            base = (g.armour_base() or 0) if g.worn("Armour") else 0
            if base > (3 if self.has("Pugilist") else 0):
                n -= 1
                why.append("armour")
            if g.shield():
                n -= 1
                why.append("a shield")
        return max(0, n), why

    def unarmed_notes(self):
        """Brawler / Pugilist (wiki Liberator page; Monk 1, Liberator 1 / 3, Vigilante 1 / 3, or a general feat):
        +1 attack a round unarmed at BAB 4, +2 at BAB 9; one lost in armour (Pugilist: light armour is fine), one
        more with a shield. Pugilist: unarmed damage 1.5 x Str. Not for werewolves or shapeshifted characters."""
        out = []
        gl = self.gloves()      # gloves and bracers (PGCC, user, 2026-11-29: enhancement adds bludgeoning, keen works)
        if gl:
            bits = ([f"{gl.enhancement} Bludgeoning (enhancement)"] if gl.enhancement else []) + list(gl.damage)
            if bits:
                out.append(f"{gl.name or 'Gloves'}, unarmed damage: + " + ", + ".join(bits))
            if gl.keen or gl.massive:
                lo = 20 - (1 if gl.keen else 0) - (1 if self.has("Improved Critical (Unarmed)") else 0)
                out.append(f"Unarmed critical {f'{lo}-20' if lo < 20 else '20'} / x2" + (" (keen)" if gl.keen else "") +
                           (f" (+{gl.massive} massive)" if gl.massive else ""))
        if self.ki_strike():
            out.append("Against damage reduction your gloves' bonus and Ki Strike's both count (Improved Ki Strike's text)"
                       if self.has("Improved Ki Strike") else
                       "Against damage reduction only your gloves' bonus counts, not Ki Strike's (feat text)")
        if self.has("Brawler"):
            n, why = self.brawler_attacks()
            # combat logs (user, 2026-11-27, BAB 25, +31 unarmed): naked and leather 31/26/21/16/31/26, full plate
            # 31/26/21/16/31, plate + shield 31/26/21/16 - the extra attacks come at the top AB, then -5
            top = self.attack_unarmed()[0]
            at = "/".join(f"{top - 5 * i:+d}" for i in range(n))
            out.append(f"Brawler: +{n} unarmed attack{'s' if n != 1 else ''} a round" +
                       (f" (one lost to {' and '.join(why)})" if why else "") +
                       (f", at {at} after the normal ones (not on the character sheet)" if n else "") +
                       # combat log (user, 2026-11-27, +33 unarmed, Potion of Speed): 33/28/23/18/33/28/23 - Haste
                       # stacks and its attack goes on the end of the extra ones, 5 lower again
                       f"; Haste adds one more at {top - 5 * n:+d}" +
                       "; not while shapeshifted")
        kis = max([n for n in (1, 2, 3) if self.has(f"Ki Strike +{n}")] or [0])
        if kis:     # the base game's Monk Ki Strike (Vigilante 4): no AB or damage (PGCC), maybe DR piercing - untested
            out.append(f"Ki Strike +{kis}: unarmed counts as a +{kis} weapon against damage reduction (feat text; no AB "
                       "or damage in game - DR untested)")
        if self.has("Pugilist"):
            sm = self.mods["Str"]
            out.append(f"Pugilist: unarmed damage 1.5 x Str ({int(1.5 * max(0, sm)) + min(0, sm):+d}; the sheet shows "
                       f"Str +{max(0, sm)} and the rest as +{int(1.5 * max(0, sm)) - max(0, sm)} Bludgeoning); "
                       "light armour keeps the Brawler attacks")
        if self.has("Method: Signature Weapon"):
            # PGCC (user, 2026-11-27): picked on gloves, the +2 AB / damage stays after taking them off, resting and
            # relogging; the combat log rolls at +33 either way ("Base unarmed damage applied on fists")
            out.append(f"Signature Weapon on gloves: +{self.signature_bonus()} AB and damage unarmed - pick it by "
                       "targeting gloves; it then stays with or without them on (PGCC; the wiki says gloves needed)")
        return out

    def attack_unarmed(self):
        bab = self.p.bab(self.level)
        items = self.gear.all_items() if hasattr(self, "gear") else []
        if any(getattr(x, "bab_fighter", False) for x in items):
            bab = max(bab, self.fighter_bab())
        parts = [("Base attack bonus", bab)]
        parts += self.stature()
        for x in items:
            if getattr(x, "ab_bonus", 0):
                parts.append((x.name, x.ab_bonus))
            if getattr(x, "melee_ab", 0):
                parts.append((f"{x.name} (melee)", x.melee_ab))
        if self.has("Weapon Finesse") and self.mods["Dex"] > self.mods["Str"]:
            parts.append(("Dex (Weapon Finesse)", self.mods["Dex"]))
        else:
            parts.append(("Str", self.mods["Str"]))
        own = any(x.own_weapon for x in items)            # claws, a bite, a plant's staff: no unarmed feats
        for f, v in UNARMED_AB_FEATS.items():
            if self.has(f) and not (own and "Unarmed" in f):
                parts.append((f, v))
        fi = self.classes.get("Fighter", 0)
        fab = (fi >= 23) + (fi >= 26) + (fi >= 28)
        # PGCC (user, 2026-11-29, Monk 23, Body Master): +23 / +18 / +13 bare, +24 / +19 / +14 and "+1 Bludgeoning
        # Damage" with enhancement +1 gauntlets: it stacks with Ki Strike (feat text: so does a gauntlet's AB)
        gl = self.gloves()
        if gl and max(gl.enhancement, gl.attack):
            parts.append((f"{gl.name or 'Gloves'} ({'enhancement' if gl.enhancement >= gl.attack else 'attack bonus'})",
                          max(gl.enhancement, gl.attack)))
        if fab and hasattr(self, "gear") and self.gear.worn("Gloves"):
            parts.append(("Fighter levels (on your gloves, unarmed)", fab))     # wiki Fighter page
        # PGCC (user, 2026-11-27, Monk 30, Body and Martial Master): the sheet shows +26 (BAB 20 + Str 3 + Ki Strike 3),
        # the combat log rolls at +28 / +23 - Martial's +2 stacks but isn't on the character sheet
        if self.elegant_strike(None) and not own:
            parts.append(("Elegant Strike (Swashbuckler, at most Dex mod)", self.elegant_strike(None)))
        if self.ki_strike() and not own:
            parts.append(("Ki Strike (" + ("Body tier - 1" if self.monk_tier("Body") > 1 else "Vigilante 8 and 14") +
                          (", Improved Ki Strike" if self.has("Improved Ki Strike") else "") + ")",
                          self.ki_strike()))
        if self.martial_ab() and not own:
            parts.append(("Martial discipline (Adept / Master; in the combat log, not on the character sheet)",
                          self.martial_ab()))
        if self.oath_ab():
            parts.append(("Paladin Oath (passive)", self.oath_ab()))
        if self.shaman_ab():
            parts.append(("Shaman majority: lost pre-epic BAB back (soft)", self.shaman_ab()))
        total = sum(v for _, v in parts)
        seq = "/".join(f"{total - 5 * i:+d}" for i in range(self.attacks()))
        return total, parts, seq

    # ------------------------------------------------------------ skills
    def _parse_skill_bonus(self, feat):
        if feat in self._skill_parse:
            return self._skill_parse[feat]
        out = dict(SKILL_FEATS.get(feat, {}))
        m = re.fullmatch(r"(Epic )?Skill Focus \((.+)\)", feat)
        if m:
            s = SKILL_ALIASES.get(m.group(2).lower(), m.group(2))
            if s in self.d.skill_by_name:
                out[s] = 10 if m.group(1) else 5        # Arelith: Skill Focus +5, Epic +10
        elif feat not in SKILL_FEATS:
            f = self.d.feat_by_name.get(feat)
            desc = (f or {}).get("description", "")
            for mm in re.finditer(r"\+(\d+)\s*(?:\w+\s)?bonus (?:on|to|in) (?:all )?([^.:;]*?)(?: skill)? checks",
                                  desc, re.I):
                txt = mm.group(2).lower()
                for a, real in SKILL_ALIASES.items():
                    txt = txt.replace(a, real.lower())
                for s in sorted(self.d.skill_by_name, key=len, reverse=True):
                    if s.lower() in txt:
                        out[s] = int(mm.group(1))
                        txt = txt.replace(s.lower(), "")
            # "gains bonus +5 to Hide and Move Silently" (Improved Method: Guerilla Warfare)
            for mm in re.finditer(r"(?:gains?|grants?|receives?|gets?)\s+(?:a\s+)?(?:\w+\s)?bonus(?:es)?\s+"
                                  r"(?:of\s+)?\+(\d+)\s+(?:on|to|in)\s+(?:all\s+)?([^.:;]*?)(?=[.:;]|\s+checks|\s*$)",
                                  desc, re.I):
                txt = mm.group(2).lower()
                for a, real in SKILL_ALIASES.items():
                    txt = txt.replace(a, real.lower())
                for s in sorted(self.d.skill_by_name, key=len, reverse=True):
                    if s.lower() in txt and s not in out:
                        out[s] = int(mm.group(1))
                        txt = txt.replace(s.lower(), "")
        self._skill_parse[feat] = out
        return out

    def skill(self, name):
        s = self.d.skill_by_name[name]
        ranks = self.p.b.skills.get(name, 0)
        parts = [("Ranks", ranks)]
        if s["ability"]:
            parts.append((s["ability"], self.mods[s["ability"]]))
        if name in ("Spot", "Listen") and self.improved_keen_sense():
            parts.append(("Improved Keen Sense (Keen Senses from race and class)", 2))
        if name in SIZE_SKILLS and self.stature():
            # not on the sheet: PGCC (user, 2026-12-25), Gloaming, Dex 10, Wis 6: Hide 0, Listen -2, Move Silently 4 (its feat)
            parts += [(what, 4 if v > 0 else -4) for what, v in self.stature()]
        replaced = {REPLACES[f] for f in self.feats if f in REPLACES}
        for f in sorted(self.feats):
            if f in replaced:
                continue
            b = self._parse_skill_bonus(f).get(name)
            if b:
                parts.append((f, b))
        if self.has("Path of the Seeker") and self.classes.get("Cleric", 0) >= 18 and name in R.SEEKER_SKILLS:
            parts.append(("Seeker path (Cleric 18)", R.SEEKER_SKILLS[name]))
        rs = ((self.p.template() or (None, {}))[1].get("skills") or {}).get(name)
        if rs:                                  # Rakshasa +8 Bluff (wiki): racial, like Skill Affinity
            parts.append((self.p.template()[0], rs))
        for t in self.p.race_traits():          # Green Hag +4 Leadership (wiki): there's no such feat in the game's list
            if (t.get("skills") or {}).get(name):
                parts.append((self.p.race()["name"], t["skills"][name]))
        tb = self.totem_boon().get("skills", {}).get(name)
        if tb:
            parts.append((f"{self.p.b.overrides['totem']} totem", tb))
        if name == "Lore":
            lm = self.classes.get("Loremaster", 0)
            if lm:
                parts.append((f"Loremaster's Knowledge (2 x {lm})", 2 * lm))
            bk = self.classes.get("Bard", 0) + self.classes.get("Harper Scout", 0)
            if bk and self.has("Bardic Knowledge"):
                parts.append((f"Bardic Knowledge ({bk})", bk))
        for g in self.p.b.gifts:
            for gg in self.d.gifts.get("gifts", []):
                if gg["name"] == g and name in (gg.get("skills") or {}):
                    parts.append((g, gg["skills"][name]))
        if "Cleric" in self.classes:
            for dn in self.p.b.domains:
                # the free "Domain Power - X" feat's text gives the same bonus, and it's already counted with the feats
                # above (the user's Cleric, 2026-12-20: Healing gave +6 Heal, not +3). Domains whose feat text doesn't
                # say it (Air, Storm, Water) take it from the domain's own list
                if self._parse_skill_bonus(f"Domain Power - {dn}").get(name) and self.has(f"Domain Power - {dn}"):
                    continue
                for line in self.d.domains.get(dn, {}).get("abilities", []):
                    for mm in re.finditer(r"\+(\d+) ([A-Z][A-Za-z' -]+?)(?=\s*\+|$)", line):
                        sk = SKILL_ALIASES.get(mm.group(2).strip().lower(), mm.group(2).strip())
                        if sk == name and (f"{dn} domain", int(mm.group(1))) not in parts:
                            parts.append((f"{dn} domain", int(mm.group(1))))
        vig = self.classes.get("Vigilante", 0)
        # +3, +6 from Vigilante 11 (wiki); Vigilance gives Listen too (PGCC: Listen 1 -> 4 on picking it at Vigilante 3)
        for cause, sks in (("Vigilance", ("Spot", "Listen")), ("Freedom", ("Climb", "Sail")), ("Vindication", ("Bluff", "Intimidate"))):
            if vig and name in sks and self.has(f"Cause of {cause}"):
                parts.append((f"Cause of {cause}", 6 if vig >= 11 else 3))
        if name in ("Bluff", "Intimidate", "Leadership", "Perform") and self.has("Panache!") and self.swash_ok():
            # PGCC (user, 2026-11-28, Swashbuckler 30, rested / re-equipped each time): Bluff = Cha mod + Int mod + 4
            # (Int 5 / Cha -1: 8; Int 7 / Cha -1: 10; Int 7 / Cha +1: 12). The wiki says "best of Int / Cha"; the feat
            # text "bonus from charisma doubled". The +4 is the class's soft Int (+1 a 7 levels) counted again: Swashbuckler
            # 14 gives +2 (Bluff 5 / 7 / 9 at Int mod 4 / 6 / 6, Cha -1 / -1 / +1). Recalculated only on rest / equip in
            # game: the sheet can show a stale value.
            pv = max(self.mods["Int"], self.mods["Cha"]) + self.classes.get("Swashbuckler", 0) // 7
            if pv > 0:
                parts.append(("Panache! (best of Int / Cha + Swashbuckler / 7; PGCC)", pv))
        ok, ot = self.oath()
        if ok and self.OATH_SKILL[ok] == name:
            parts.append((f"{['', 'Oath', 'Greater Oath', 'Epic Oath'][ot]} of {ok}", 3 * ot))
        if name in ("Intimidate", "Leadership", "Bluff", "Perform"):
            mk = self.classes.get("Monk", 0)
            for f, a in (("Exemplary Orator", "Wis"), ("Skilled Rhetorician", "Int")):
                if self.has(f) and self.mods[a] > 0:
                    parts.append((f"{f} ({a}, at most Monk {mk})", min(self.mods[a], mk)))
        # One With Shadow: the real Shadowdancer level; Shadow Evade's extra uses the Shadow level (PGCC, user: Wizard 20
        # / Shadowdancer 10 Shadow Mage, no ranks, Dex -1: Hide 4 = -1 + 5, with Shadow Evade 14 = -1 + 5 + 10)
        if name in ("Bluff", "Perform") and (self.p.b.school or "") == "Illusion" and self.classes.get("Wizard", 0) >= 3:
            parts.append(("Illusion specialist (Wizard / 3)", self.classes["Wizard"] // 3))
        sdl = self.classes.get("Shadowdancer", 0)
        if name in ("Hide", "Move Silently") and sdl >= 2 and self.has("One With Shadow"):
            parts.append((f"One With Shadow (Shadowdancer {sdl} / 2)", sdl // 2))
        if name == "Discipline" and self.classes.get("Fighter", 0) >= 28:
            parts.append(("Fighter 28", 10))
        for a, b in SYNERGY:
            if name == a and self.p.b.skills.get(b, 0) >= 5:
                parts.append((f"Synergy ({b} 5+ ranks)", 2))
        return sum(v for _, v in parts), parts

    def all_skills(self):
        return {n: self.skill(n) for n in sorted(self.d.skill_by_name)}


# ====================================================================== with gear
SMALL_RACES = ("Halfling", "Gnome", "Goblin", "Kobold", "Svirfneblin", "Imp", "Fey")      # if the race data lacks the feat
# wiki Large Stature (not a real feat in game, "written as one for documentation")
LARGE_RACES = ("Firbolg", "Half-Giant", "Ogre", "Minotaur")
# wiki Small / Large Stature: +1 / -1 AB and AC, +4 / -4 to the detection and stealth skills
SIZE_SKILLS = ("Hide", "Move Silently", "Spot", "Listen")


def creature_size(planner):
    """2 small, 3 medium, 4 large: the race's Small Stature feat (game data), or the wiki's Large Stature races."""
    r = planner.race() or {}
    name = r.get("name", "")
    if any(planner.d.feat_name(f) == "Small Stature" for f in r.get("feats", [])) or \
            any(x in name for x in SMALL_RACES):
        return 2
    if any(x in name for x in LARGE_RACES):
        return 4
    return 3


def is_tiny(planner):
    """An Imp: its feat says Small Stature, but its hidden size bonus is Tiny's +2 (base game; the wiki says Tiny Stature). PGCC (user,
    2026-12-25): Dex 10, sheet AC 10; a rat's 11 missed and its 12 hit, so AC 12; also 12 against a Goblin, a Bugbear and a
    Minotaur, so the bonus is flat, whatever the attacker's size. The AB is the base game's same +2, not seen. Its
    weapons and unarmed 1d2 go by Small here (the sheet's 1d2; weapons not seen)."""
    return (planner.race() or {}).get("name") == "Imp"


def size_mod(planner):
    return 2 if is_tiny(planner) else {2: 1, 4: -1}.get(creature_size(planner), 0)


def size_name(planner):
    return "Tiny" if is_tiny(planner) else "Small" if size_mod(planner) > 0 else "Large"


WOUND = r"(?:bleeding wound|wounding)\s+DC\s*=?\s*(\d+)"      # in game: "On Hit: Bleeding Wound DC=22"


class Geared(Numbers):
    """The same numbers with the build's gear worn (still no buffs)."""

    def __init__(self, planner, level=None, gear=None):
        import gear as G
        self.G = G
        self.gear = gear or G.Gear(planner.d, planner.b.gear)
        super().__init__(planner, level)
        cls_items = self.class_items()
        if cls_items:                          # class passives that read like item properties (Elementalist paths)
            self.gear = _GearAndBuffs(self.gear, cls_items)
        # items needing a higher level than this one aren't worn yet
        self.too_low = []
        items = dict(self.gear.items)
        for slot, it in items.items():
            need = it.needs.get("level")
            if need and self.level < need:
                self.too_low.append((it.name or slot, need))
                items[slot] = G.Item(slot)
        if self.too_low:
            self.gear = G.Gear(planner.d, {})
            self.gear.items = items
        self._own_feats, self._own_soft = set(self.feats), dict(self.soft)       # without the gear's (for a Druid shape)
        # feats the gear gives ("Bonus Feat: Alertness") count for the numbers
        for it in self.gear.all_items():
            for f in it.feats:
                if f in self.d.feat_by_name:
                    self.feats.add(f)
        # soft ability bonuses: class (Fighter) + gear, at most +12 over the hard score
        self.soft_parts = {a: [] for a in R.ABILITIES}
        for a, v in self.soft.items():
            self.soft_parts[a].append(("Fighter levels / totem" if self.totem_boon() else "Fighter levels", v))
        for it in self.gear.all_items():
            for a, v in it.abilities.items():
                self.soft_parts[a].append((it.name or it.slot, v))
        self.soft = {a: min(G.ABILITY_CAP, sum(v for _, v in self.soft_parts[a])) for a in R.ABILITIES}
        self.ab = {a: v + self.soft.get(a, 0) for a, v in self.hard.items()}
        self.mods = {a: R.mod(v) for a, v in self.ab.items()}
        self.size = creature_size(planner)

    def saves(self):
        out = []
        for name, total, parts in super().saves():
            key = {"Fortitude": "Fort", "Reflex": "Ref", "Will": "Will"}[name]
            soft = 0
            for it in self.gear.all_items():
                if it.saves[key]:
                    parts.append((it.name or it.slot, it.saves[key]))
                    soft += it.saves[key]
            out.append((name, total + soft, parts))
        return out

    def saves_vs(self):
        out = [f"{x} ({it.name or it.slot})" for it in self.gear.all_items() for x in it.saves_vs]
        asn = self.classes.get("Assassin", 0)
        if asn >= 2:
            out.insert(0, f"+{asn // 2} vs Poison (Assassin)")
        hb = self.classes.get("Harbinger", 0)
        if hb >= 3:
            out.append(f"+{2 if hb >= 21 else 1} vs Curses (Accursed Will)")
        if self.has("Herald of the Grave"):
            out.append("+2 vs Mind-affecting (Herald of the Grave)")
        if self.has("Malady Shield"):
            out.append("+2 vs Death, Traps and Curses (Malady Shield)")
        if self.has("Loviatar's Whip"):
            out.append("+5 vs Poison (Loviatar's Whip)")
        sp = self.monk_tier("Spiritual")
        if sp >= 2:
            out.append(f"+{min(2, sp - 1)} vs Death (Spiritual discipline)")
        if self.has("Perfect Self"):
            out.insert(0, "Immune to Mind-affecting (Perfect Self)")
        elif self.has("Still Mind") or self.has("Still Mind (Githzerai)"):      # both +2 competence (feat texts)
            out.append("+2 vs Mind-affecting (Still Mind)")
        if self.has("Diamond Body"):
            out.append("Immune to Poison (Diamond Body)")
        if self.has("Tough as Bone"):
            out.append("Immune to Stun, Hold and Paralysis (Tough as Bone)")
        if self.has("Deathless Mastery"):
            # PGCC combat log (user, 2026-11-27): "Immune to Critical Hits." and "Immune to Sneak Attacks."
            out.append("Immune to Critical Hits and Sneak Attacks (Deathless Mastery, Pale Master 15)")
        if self.has("Purity of Body"):
            out.append("Immune to non-magical Disease (Purity of Body)")
        if self.uncanny_traps():
            out.insert(0, f"+{self.uncanny_traps()} Reflex vs Traps (" +
                       ("Barbarian" if self.uncanny_traps() == self.barbarian_traps() else "Uncanny Dodge") + ")")
        fear = ("Paladin", "Blackguard", "Cavalier", "Liberator")
        who = " / ".join(c for c in fear if self.classes.get(c, 0) >= 2) or "Harbinger"      # Eternal Hunter
        if self.has("Aura of Courage") and any(self.classes.get(c, 0) >= 9 for c in fear):
            out.insert(0, f"Immune to Fear ({who} Fearless)")
        else:
            fl = max([n for n in (2, 4, 6) if self.has(f"Fearless +{n}")] or [0])
            if fl:
                out.insert(0, f"+{fl} vs Fear ({who} Fearless)")
        # race feats (the game's own text)
        immune = {w for w in ("Fear", "Poison", "Mind-affecting") if any(x.startswith(f"Immune to {w}") for x in out)}
        if self.has("Venom Immunity"):
            immune.add("Poison")
            out.append("Immune to Poison (Venom Immunity)")
        if self.has("Immunity To Sleep"):
            out.append("Immune to Sleep")
        if self.classes.get("Dragon Disciple", 0) >= 10:        # wiki Dragon Disciple page (the half-dragon's powers)
            out.append("Immune to Paralysis (Dragon Disciple)")
        if self.has("Domain Power - Darkness"):                 # the feat's text: "Immunity: Darkness spells and spell-like effects"
            out.append("Immune to Darkness spells and effects (Darkness domain)")
        if self.has("Perfect Health"):
            immune.add("Poison")
            out.append("Immune to Disease and Poison (Perfect Health)")
        elif self.has("Divine Health"):
            out.append("Immune to Disease (Divine Health)")
        out += [f"+{v} vs {w} ({f})" for f, v, w in RACE_SAVES + FEAT_SAVES if self.has(f) and w not in immune]
        return out

    def stunning_fist(self):
        """Stunning Fist's Fortitude DC (feat text): 10 + half the character level + Wis, +2 per Improved Stunning Fist.
        PGCC (user, 2026-12-25): Monk 11, Wis 14: DC 17; Monk 15, Wis 18: DC 21 (the Improved feats aren't tested)."""
        if not self.has("Stunning Fist"):
            return 0
        return 10 + self.level // 2 + self.mods["Wis"] + 2 * sum(1 for f in self.feats if f.startswith("Improved Stunning Fist "))

    def race_training(self):
        """Race feats that only count against some enemies or in some places (the game's own text)."""
        out = [text for f, text in RACE_TRAINING if self.has(f)]
        if self.has("Ill Tidings"):
            out.append(f"+{16 if self.classes.get('Harbinger', 0) >= 15 else 8}% movement speed (Ill Tidings)")
        if self.stunning_fist():
            out.append(f"Stunning Fist: Fortitude DC {self.stunning_fist()}")
        if self.has("Terrifying Rage"):          # feat text: Intimidate / 5 + level / 2 + base Con modifier + 5
            dc = self.skill("Intimidate")[0] // 5 + self.level // 2 + R.mod(self.hard["Con"]) + 5
            out.append(f"Terrifying Rage: Will DC {dc} while raging; failed: fear, -1 AB and saves and 5% spell failure "
                       "per 7 Barbarian levels")
        return out

    # one-handed weapons Arelith lets you hold in both hands (wiki Weapons page "Weapon Changes"): on by default
    # with an empty off hand, 1.5 x Str damage, no +1 AB. Seen in game: Cavalry Hammer +12 at Str +8 (+8 with
    # -twohand off)
    TWOHAND_WEAPONS = {"Bastard Sword", "Cavalry Axe", "Cavalry Hammer", "Cavalry Sword", "Katana", "Spear", "War Mace",
                       "Dwarven Waraxe"}

    def twohand_mode(self, w):
        if w["double"] or w["size"] > self.size:
            return False
        large = self.size == 4 and w["size"] == 4            # large races may -twohand large weapons (no AB)
        if w["name"] not in self.TWOHAND_WEAPONS and not large:
            return False
        if self.size == 4 and not large:      # PGCC (user, 2026-12-25): an Ogre's katana stays at Str x 1, -twohand on or off
            return False
        if self.gear.worn("Off hand"):
            return False
        if w["name"] == "Dwarven Waraxe":
            race = (self.p.race() or {}).get("name", "")
            if R.race_family(race) != "dwarf" or race in ("Derro", "Wild Dwarf"):
                return False
        return not any(getattr(x, "name", "") == "One-handed (-twohand off)" for x in self.gear.all_items())

    def invisible_blade_line(self, w, ranged):
        """Invisible Blade (wiki page): Bleeding Wound stacks on melee hits, Eviscerate, Crippling Throw - only with an
        Invisible Blade weapon (concealable: smaller than you, not Lance / Magic Staff / Spear; tiny thrown weapons
        bleed on 1/3 of attacks) and clothing or light armour."""
        ib = self.classes.get("Invisible Blade", 0)
        if not ib:
            return None
        name = w["name"]
        thrown = set(w["groups"]) <= {"Thrown"}
        ok = (w["size"] < self.size and name not in ("Lance", "Magic Staff", "Spear") and not ranged) or (thrown and w["size"] == 1)
        if not ok:
            return "Invisible Blade abilities: not with this weapon (needs one smaller than you; tiny thrown weapons too)"
        if self.gear.worn("Armour") and (self.gear.armour_base() or 0) > 3:
            return "Invisible Blade abilities: not in medium or heavy armour"
        per = (1, 1, 2, 2, 3)[min(ib, 5) - 1]
        # Combat logs (user, 2026-11-27, IB 5): each hit (crit or AoO too) is 1 stack, ticks 3 x stacks every 6 s, no
        # cap; Eviscerate takes 5 stacks off at once for 5 x 2d3 (crits double it), its own hit adds no stack, 10 s
        # cooldown; Crippling Throw DC 36 at 30 with Int 16, 2 minute timer.
        out = f"Bleeding Wound: +1 stack a hit, {per} bleeding per stack each round, no cap (1 minute, refreshed by hits)"
        if thrown:
            out += ", on 1/3 of attacks"
        if ib >= 3:
            out += (f"; Eviscerate: uses up to 5 stacks at once, {'2d3' if ib >= 5 else '1d3'} bleeding each "
                    f"(critical-able, 10 s cooldown)")
        if ib >= 2:
            out += f"; Crippling Throw DC {self.level + 3 + self.mods['Int']} (2 minute cooldown)"
        return out

    def spirited_charge(self, w, two_handed):
        """Lines for the weapon: the Cavalier's Spirited Charge (cavalier.py)."""
        import cavalier as CV
        cav = self.classes.get("Cavalier", 0)
        t = CV.tier(cav)
        name = w["name"]
        ranged = set(w["groups"]) <= {"Missile", "Thrown"}
        if not CV.size_ok(name, w["size"], self.size) and not ranged:
            return [f"Spirited Charge: not with this weapon (smaller than you; only Light Flail and Spear may be)"]
        m = re.match(r"(\d+)d(\d+)", w.get("damage", "") or "")
        dice = int(m.group(1)) * (int(m.group(2)) + 1) / 2 if m else 0
        dmg, _ = CV.charge_damage(cav, self.level, self.mods["Str"], self.mods["Dex"], name,
                                  self.G.weapon_damage_type(name), two_handed, dice,
                                  twohand_mode=not two_handed and self.twohand_mode(w))
        lo, hi = (int(dmg * m) for m in CV.MOMENTUM)
        crit = int(hi * CV.crit_factor(w.get("mult", 2) + (1 if self.has("Increased Multiplier") and name in CV.CAV_WEAPONS else 0)))
        ab = t[1] if name in CV.CAV_WEAPONS else t[3]
        kind = self.G.weapon_damage_type(name)
        cc = "stun and bull rush" if "Bludgeoning" in kind else "daze"
        return [f"Spirited Charge (mounted, 12 s): +{ab} AB{' (non-cavalry weapon)' if name not in CV.CAV_WEAPONS else ''}"
                f"{', -2 ranged' if ranged else ''}; full charge about {dmg}, landing as {lo} (hit at once) to {hi} "
                f"(with momentum), {crit} on a devastating charge; {cc} {t[4]:g} s; every {CV.COOLDOWN} s"]

    def divine_champion_ab(self):
        """Arelith's Divine Champion: +1 AB per 5 class levels with melee weapons, 2 less with hard Cha under 20,
        1 less under 24, never below 0 (wiki Champion of Torm page)."""
        dc = self.classes.get("Divine Champion", 0)
        cha = self.hard["Cha"]
        return max(0, dc // 5 - (2 if cha < 20 else 1 if cha < 24 else 0))

    SMITE_CLASSES = ("Paladin", "Divine Champion", "Blackguard", "Harper Paragon", "Zhentarim Enforcer", "Liberator")

    def divine_smite(self):
        """(AB, damage, tier, uses, refresh minutes) or None. Wiki Blackguard page: Cha modifier to AB; damage =
        combined Paladin / Divine Champion / Blackguard / Harper Paragon / Zhentarim Enforcer levels (at most 20)
        x (1 + Great Smiting tier / 2), not rounded; 1 use saved (3 with Extra Smiting), one back every 3 minutes
        (1.5 with Extra Smiting). Full damage only vs the opposite alignment."""
        smite_domain = self.classes.get("Cleric") and \
            [d for d in ("Good", "Evil", "Law", "Chaos") if d in (getattr(self.p.b, "domains", None) or [])]
        if not self.has("Divine Smite") and not smite_domain:
            return None
        lv = min(20, sum(self.classes.get(c, 0) for c in self.SMITE_CLASSES) +
                 (self.classes.get("Cleric", 0) if smite_domain else 0))   # domain pages: Cleric levels count
        if not self.has("Divine Smite"):     # only the domain power: one charge, its own 1-minute cooldown
            return self.mods["Cha"], lv, 0, 1, 1
        tier = sum(1 for r in ("I", "II", "III", "IV") if self.has(f"Great Smiting {r}"))
        dmg = lv * (1 + tier / 2)
        extra = self.has("Extra Smiting")
        # combat log (user, 2026-11-27, Cha 8): smites at 33 against 34 for the first attack - a negative Cha counts
        return self.mods["Cha"], (int(dmg) if dmg == int(dmg) else dmg), tier, 3 if extra else 1, 1.5 if extra else 3

    def skill(self, name):
        total, parts = super().skill(name)
        extra = 0
        for it in self.gear.all_items():
            v = it.skills.get(name)
            if v:
                parts.append((it.name or it.slot, v))
                extra += v
        total += min(extra, self.G.SKILL_CAP)
        if self.d.skill_by_name[name].get("armor_check"):
            for what, v in self.gear.armour_check()[1]:
                parts.append((f"Armour check ({what})", v))
                total += v
        return total, parts

    def spell_resistance(self):
        mb = [(16 + self.classes.get("Earthkin Defender", 0), "Magebane")] if self.has("Magebane") else []
        if self.spirit_shield_sr():
            mb.append((self.spirit_shield_sr(), "Spirit Shield"))
        return max([(it.sr, it.name or it.slot) for it in self.gear.all_items()] + mb + [(0, "")])

    # bows and crossbows need both hands (slings and thrown weapons don't)
    BOTH_HANDS_RANGED = {"Longbow", "Shortbow", "Heavy Crossbow", "Light Crossbow"}

    def monkey_grip(self, w):
        """Is Monkey Grip what lets the character hold this main-hand weapon? Feat text: melee weapons two sizes larger
        than you, or a two-handed weapon with a shield, at -2 AB."""
        if not self.has("Monkey Grip") or set(w["groups"]) <= {"Missile", "Thrown"}:
            return False
        return w["size"] == self.size + 2 or (w["size"] == self.size + 1 and not w["double"] and bool(self.gear.shield()))

    def hand_problems(self):
        """Weapons this creature can't hold, or can't hold together. A weapon of your own size or smaller fits in one hand, one
        size larger needs both, more is too big (base game; the user, 2026-12-25: an Ogre's greatsword is a Human's longsword, a
        Colossal Sword its greatsword); double weapons, bows and crossbows need both. Monkey Grip: its feat text."""
        out, g = [], self.gear
        main, off = g.weapon("Main hand"), g.weapon("Off hand")
        who = (self.p.race() or {}).get("name", "your race")
        big = {2: "small", 3: "medium-sized", 4: "large"}[self.size]
        if main:
            ranged = set(main["groups"]) <= {"Missile", "Thrown"}
            name = main["name"]
            if main["size"] > self.size + 1 and not self.monkey_grip(main):
                out.append(("error", f"{name}: too big for {who} ({big}) to hold" +
                            (". The Monkey Grip feat would allow it, at -2 AB." if main["size"] == self.size + 2 and not ranged else ".")))
            elif g.worn("Off hand"):
                both = main["double"] or name in self.BOTH_HANDS_RANGED or (main["size"] > self.size and not ranged)
                if both and not (self.monkey_grip(main) and main["size"] == self.size + 1):
                    held = g.shield() or (off or {}).get("name") or g.items["Off hand"].name or "off-hand item"
                    why = "it's a double weapon" if main["double"] else "it's a bow or crossbow" if ranged else \
                        f"it's two-handed for {who} ({big})"
                    grip = " The Monkey Grip feat would allow the shield, at -2 AB." if g.shield() and not ranged and \
                        not main["double"] and main["size"] == self.size + 1 else ""
                    out.append(("error", f"{name} needs both hands ({why}), so you can't hold the {held} too.{grip}"))
        if off and (off["size"] > self.size or off["double"] or off["name"] in self.BOTH_HANDS_RANGED):
            out.append(("error", f"{off['name']} in the off hand: it needs both hands for {who} ({big})."))
        if g.shield() == "Tower Shield" and self.size == 2 and not self.has("Monkey Grip"):
            out.append(("error", f"Tower Shield: too big for {who} (small). The Monkey Grip feat would allow it, at -1 dodge AC."))
        return out

    def gear_problems(self):
        """[(kind, text)] for items this build can't use, and the UMD it would need."""
        out = self.hand_problems()
        umd = None
        asf, _ = self.spell_failure()
        arcane = [n for n in self.classes if any(k["name"] == n and k["arcane"] and k["caster"] for k in self.d.classes.values())]
        if asf and arcane:
            out.append(("warning", f"Arcane spell failure {asf}%: {', '.join(sorted(arcane))} spells can fail."))
        # armour / shield proficiency: the game won't let you equip them (PGCC, user 2026-11-27: a Monk 30 - robes only -
        # "You do not have the proficiencies required to equip that item" for leather armour and a shield)
        g = self.gear
        if g.worn("Armour") and g.armour_base():
            base = g.armour_base()
            kind = "light" if base <= 3 else "medium" if base <= 5 else "heavy"
            if not self.has(f"Armor Proficiency ({kind})"):
                out.append(("error", f"{g.items['Armour'].name or 'Armour'}: needs Armor Proficiency ({kind}); "
                                     "the game won't let you equip it."))
        if g.shield() and not self.has("Shield Proficiency"):
            out.append(("error", f"{g.items['Off hand'].name or 'Shield'}: needs Shield Proficiency; the game won't let "
                                 "you equip it."))
        for it in self.gear.all_items() + ([self.gear.ammo()] if self.gear.ammo() else []):
            for x in self.gear.requirements_met(it, self.p, self.level):
                out.append(("error", f"{it.name or it.slot}: {x}."))
            for note in it.notes if it.slot != "Race" else ():    # "Divine Shield is ineffective while wearing this armour"
                hit = [f for f in self.feats if f.lower() in note.lower() and len(f) > 4]
                if hit:
                    out.append(("warning", f"{it.name or it.slot}: {note} (you have {', '.join(sorted(hit))})."))
            for f in it.feats:
                if f not in self.d.feat_by_name:
                    out.append(("warning", f"{it.name or it.slot}: bonus feat '{f}' isn't a feat I know."))
            ok, why = self.gear.can_use(it, self.p)
            if ok:
                continue
            if self.gear.race_blocked(it, self.p):
                out.append(("error", f"{it.name or it.slot}: {why}; its race restriction can't be bypassed with UMD."))
                continue
            if umd is None:
                umd = self.skill("Use Magic Device")[0]
                # ticked buffs count too (Eagle's Splendor's Cha: user's Sythoril, 2026-12-15): equip it buffed
                bumd = umd
                if (getattr(self.p.b, "buffs", None) or {}).get("active") and not isinstance(self, Buffed):
                    bumd = Buffed(self.p, self.level).skill("Use Magic Device")[0]
            name = it.name or it.slot
            if it.umd:
                if umd >= it.umd:
                    out.append(("info", f"{name}: {why}; your Use Magic Device {umd} covers its {it.umd}."))
                elif bumd >= it.umd:
                    out.append(("info", f"{name}: {why}; your Use Magic Device {bumd} with your buffs covers its "
                                        f"{it.umd} ({umd} without them): put it on while buffed."))
                else:
                    more = f" ({bumd} with your buffs)" if bumd > umd else ""
                    out.append(("error", f"{name}: {why}; needs Use Magic Device {it.umd}, you'd have {umd}{more}."))
            else:
                out.append(("warning", f"{name}: {why}. Its UMD requirement isn't in the text: paste it to check."))
        return out

    def spell_failure(self):
        """The gear's spell failure, less the Bard's -20% on the armour and -20% on the shield (wiki Bard
        page; multiclass Bards from Bard 6). Never below 0."""
        total, parts = self.gear.spell_failure(self.feats)
        # class reductions on the armour and the shield; they don't stack - the best one counts (Bard page)
        red, who = 0, ""
        bard = self.classes.get("Bard", 0)
        if bard >= (1 if set(self.classes) == {"Bard"} else 6):
            red, who = 20, "Bard"
        harb = self.classes.get("Harbinger", 0)
        if harb * 2 > self.level and red < 20:       # Harbinger: -20% with a majority of Harbinger levels
            red, who = 20, "Harbinger"
        wl = self.classes.get("Warlock", 0)
        if wl >= (3 if set(self.classes) == {"Warlock"} else 6) and red < 20:
            red, who = (50, "Eldritch Armor") if self.has("Eldritch Armor") else (20, "Warlock")
        ss = self.classes.get("Spellsword", 0)
        if ss >= (1 if set(self.classes) == {"Spellsword"} else 6) and red < 20 and self.bladesinger_ok() is not False:
            red, who = 20, "Spellsword"              # wiki Spellsword page (Bladesinger: only in its stance)
        if self.has("Cursed Armaments"):              # Harbinger Curse Empowerment: -50%
            red, who = 50, "Cursed Armaments"
        if red:
            for w, v in list(parts):
                if v > 0 and (w.startswith("Armour (") or w.startswith("Shield (")):
                    parts.append((f"{who} ({w.split(' ')[0].lower()} -{red}%)", -min(red, v)))
            total = max(0, sum(v for _, v in parts))
        return total, parts

    def concealment(self):
        lurk = [(30, "Lurker in Darkness")] if self.has("Lurker in Darkness") else []
        own = max([n for n, r in enumerate(("I", "II", "III", "IV", "V"), 1) if self.has(f"Self-Concealment {r}")] or [0])
        if own:                                  # feat text: 10% a feat, up to 50%; concealment never adds up
            lurk.append((10 * own, "Self-Concealment"))
        return max([(it.concealment, it.name or it.slot) for it in self.gear.all_items()] + lurk + [(0, "")])

    def ranged_concealment(self):
        """Concealment against ranged attacks: some only works there (Empty Body, the Elementalist's Air path)."""
        only = [(int(m.group(1)), it.name or it.slot) for it in self.gear.all_items() for x in it.notes
                for m in [re.match(r"(\d+)% concealment vs ranged attacks", x)] if m]
        return max(only + [self.concealment()])

    def feat_resistances(self):
        """Energy resistance from feats: Resist X Energy +5 (the Favored Soul's free ones at 4 / 8 / 12 / 16 / 20),
        Epic Energy Resistance +10 a tier (game text); the epic one supersedes, they don't stack (wiki)."""
        out = []
        for el in ("Acid", "Cold", "Electrical", "Fire", "Sonic"):
            tiers = [i for i, r in enumerate(("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"), 1)
                     if self.has(f"Energy Resistance, {el} {r}")]
            if tiers:
                out.append(f"{el} {10 * max(tiers)}/- (Epic Energy Resistance)")
            elif self.has(f"Resist {el} Energy"):
                out.append(f"{el} 5/- (Resist {el} Energy)")
        return out

    def harbinger_immunities(self):
        hb = self.classes.get("Harbinger", 0)
        out = []
        if self.has("Knight of Dragon Down"):
            out += [f"{e} 10% (Knight of Dragon Down)" for e in ("Fire", "Cold", "Acid", "Electrical")]
            if hb >= 21:
                out.append("Negative 10% (Knight of Dragon Down)")
        if self.has("Herald of the Grave") and hb >= 21:
            out.append("Sonic 10% (Herald of the Grave)")
        if self.has("Mortality Undone"):
            v = 10 if hb >= 16 else 5
            out += [f"{e} {v}% (Mortality Undone)" for e in ("Bludgeoning", "Piercing", "Slashing")]
        if self.has("Malady Shield") and hb >= 7:
            el = "Bleeding" if self.has("Dark Focus: Crimson Count(es)") else "Psychic" if self.has("Dark Focus: Cursed Razor") \
                else "Entropy" if self.has("Dark Focus: Dark Seraph") else "your Dark Focus energy"
            out.append(f"{el} {5 * (hb // 7)}% (Malady Shield)")
        return out

    def immunities(self):
        out = self.harbinger_immunities() + self.monk_immunities() + [f"{x} ({self.p.b.overrides['totem']} totem)" for x in self.totem_boon().get("notes", [])
               if x.startswith("immune")]
        blood = (getattr(self.p.b, "overrides", None) or {}).get("dd_bloodline")
        if self.classes.get("Dragon Disciple", 0) >= 10 and blood:
            out.append(f"{R.RDD_BLOODLINES[blood]} 100% (Dragon Disciple, {blood.lower()} bloodline)")
        for g in self.p.b.gifts:              # e.g. Gift of Hardiness: 5% fire, cold, electrical, acid
            for gg in self.d.gifts.get("gifts", []):
                if gg["name"] == g:
                    out += [f"{t} {v}% ({g})" for t, v in (gg.get("immunity") or {}).items()]
        return out + [f"{x} ({it.name or it.slot})" for it in self.gear.all_items() for x in it.immunities]

    def immunity_totals(self):
        """{damage type: total %} - % damage immunities from different sources always stack (user, 2026-11-26),
        at most 100."""
        tot = {}
        for x in self.immunities():
            m = re.match(r"(\w+) (\d+)%", x)
            if m:
                tot[m.group(1)] = min(100, tot.get(m.group(1), 0) + int(m.group(2)))
        return tot

    # ------------------------------------------------------------ AC with gear
    def other_lines(self):
        """Spell resistance, regeneration, damage resistance and reduction, concealment, saves vs things, immunities."""
        sr, cc = self.spell_resistance(), self.concealment()
        regen = [f"Regeneration +{it.regen} ({it.name or it.slot})" for it in self.gear.all_items() if it.regen] + \
            [f"Vampiric regeneration +{it.vampiric} ({it.name or it.slot})" for it in self.gear.all_items() if it.vampiric]
        resist = [f"Damage resistance {x} ({it.name or it.slot})" for it in self.gear.all_items() for x in it.resist]
        resist += [f"Damage reduction {x} ({it.name or it.slot})" for it in self.gear.all_items() for x in it.dr]
        if self.barbarian_dr():
            resist.insert(0, f"Damage reduction {self.barbarian_dr()}/- (Barbarian)")
        resist = [f"Damage resistance {x}" for x in self.feat_resistances()] + resist
        if self.earthkin_dr():
            resist.insert(0, f"Damage reduction {self.earthkin_dr()}/+20 (Earthkin Defender)")   # PGCC: "13/+20"
        resist += [f"Damage {'resistance' if '/-' in x else 'reduction'} {x} ({w})" for x, w in self.monk_dr()]
        resist += [f"{x} ({it.name})" for it in self.gear.all_items() if it.slot == "Buff" for x in it.notes
                   if "movement speed" in x or x in ("Ultravision", "See Invisibility")]
        # what a class's path or pact gives in words ("immune to fear", "+30% movement speed")
        resist += [f"{x[0].upper()}{x[1:]} ({it.name})" for it in self.gear.all_items() if it.slot == "Class" for x in it.notes]
        resist += [f"Vulnerable: {x} ({it.name or it.slot})" for it in self.gear.all_items() for x in it.vulnerable]
        return ([f"Spell resistance {sr[0]} ({sr[1]})"] if sr[0] else []) + regen + resist + \
            ([f"Concealment {cc[0]}% ({cc[1]})"] if cc[0] else []) + self.saves_vs() + self.race_training() + \
            ["Immunity: " + x for x in self.immunities()] +                 [f"Immunity total: " + ", ".join(f"{k} {v}%" for k, v in sorted(self.immunity_totals().items()))
             for _ in [0] if self.immunity_totals() and len(self.immunities()) > len(self.immunity_totals())]

    def fighter_item_bonus(self, kind):
        """Fighter's temporary AC on worn items (wiki table): armour 5/26/28, shield 10/24/28, helmet 15/25/28."""
        f = self.classes.get("Fighter", 0)
        steps = {"armour": (5, 26, 28), "shield": (10, 24, 28), "helmet": (15, 25, 28)}[kind]
        return sum(1 for s in steps if f >= s)

    def parry_ac(self):
        """Parry: hard ranks / 5 as shield AC, with a one-handed melee weapon and an empty off-hand
        (Swordbreaker / Main Gauche in the off-hand: half). Base attack limits it: +1 per 5, and +5 / +6 from base
        attack 21 (the game's Parry text and the wiki's Skill changes page agree). Not for Monks, nor with a weapon
        you aren't proficient with. Returns (value, why)."""
        ranks = self.p.b.skills.get("Parry", 0)
        if ranks < 5 or self.classes.get("Monk"):
            return 0, ""
        bab = self.p.bab(self.level)
        val = min(ranks // 5, 6 if bab >= 21 else bab // 5)
        if not val:
            return 0, "Parry's shield AC needs base attack 5"
        how = f"{ranks} ranks / 5" + (f", at most {val} with base attack {bab}" if val < ranks // 5 else "")
        w = self.gear.weapon("Main hand")
        if not w or set(w["groups"]) <= {"Missile", "Thrown"}:
            return 0, "Parry needs a melee weapon in the main hand"
        if w["size"] > self.size or w["double"]:
            return 0, "Parry needs a one-handed weapon"
        if not self.proficient(w):
            return 0, f"Parry's shield AC needs proficiency with the {w['name']}"
        off = self.gear.items["Off hand"]
        if self.gear.worn("Off hand"):
            if any(x.lower() in (off.name + " " + str(off.base)).lower() for x in self.G.SPECIAL_OFFHAND):
                return val // 2, "Parry (half, special off-hand)"
            return 0, "Parry needs an empty off-hand"
        if self.twohand_mode(w):    # PGCC (user, 2026-12-25): katana with -twohand on, the Parry AC drops
            return 0, "Parry's shield AC is off while -twohand is on: tick One-handed (-twohand off) in Buffs to get it"
        fb = self.fighter_item_bonus("shield")   # Fighter levels add their shield AC to Parry (PGCC: 33 ranks, Fighter 30: +9)
        return val + fb, f"Parry ({how}" + (f" + Fighter {fb})" if fb else ")")

    def ac(self):
        g, items = self.gear, self.gear.all_items()
        parts, notes = [("Base", 10)], []
        dex = self.mods["Dex"]
        md = g.max_dex()
        parts.append((f"Dex (armour max {md})", md) if dex > md else ("Dex", dex))
        # PGCC (user, 2026-12-25), Ogre, Dex 16, Barkskin +3: sheet 18, but a wolf's critical was confirmed with 14 while the Ogre
        # was flat-footed (18 - Dex 3 = 15): the Large -1 counts in combat and isn't on the sheet, like its -1 AB.
        # Small is hidden too: a Goblin with Dex 10 shows AC 10, but a rat's 10 missed it twice (user, PGCC 2026-12-25).
        parts += self.stature()
        for t in self.p.race_traits():          # Ogre, Troglodyte: "+2 Armor Bonus (Other)" (wiki; PGCC, user, 2026-12-25: Ogre)
            if t.get("ac"):
                parts.append((f"{self.p.race()['name']} (tough hide)", t["ac"]))
        by_type = {"armour": [], "shield": [], "deflection": [], "natural": [], "dodge": [], "shape": []}
        for it in items:
            for t, v in it.ac:
                by_type[t].append((v, it.name or it.slot))
        if R.rdd_natural_ac(self.classes.get("Dragon Disciple", 0)):   # stacks with Barkskin and everything (user)
            parts.append(("Dragon Disciple draconic armour (stacks with all AC)", R.rdd_natural_ac(self.classes["Dragon Disciple"])))
        if g.worn("Armour"):
            base = g.armour_base() or 0
            enh = max(by_type["armour"] + [(0, "")])
            fb = self.fighter_item_bonus("armour")
            if base:
                parts.append(("Armour base", base))
            if enh[0]:
                parts.append((f"Armour bonus ({enh[1]})", enh[0]))
            if fb:
                parts.append(("Fighter armour bonus", fb))
            rogue = self.rogue_combined()
            if rogue and self.has("Path of the Seeker"):
                rogue = 0                          # Assassin page: the Seeker path removes Lightly Armored
            # light armour: base AC 3 or less, or an item that says it counts as light (Elven chain)
            light = base <= 3 or any("counts as light armor" in n.lower() for n in g.items["Armour"].notes)
            # Lightly Armored: in game a temporary "Armor Bonus" on the armour = its own armour bonus + the Dex lost to the
            # cap, up to combined levels / 4 (PGCC, user 2026-11-27: plain studded leather +2 temporary at Dex mod 6, +5
            # with Cat's Grace; Rogue Leathers +4 -> +5 temporary with 1 Dex lost) - the same as adding the lost Dex
            if rogue and light and dex > md:
                parts.append((f"Lightly Armored (Rogue, combined {rogue})", min(dex - md, max(1, rogue // 4))))
        elif by_type["armour"]:
            best = max(by_type["armour"])
            parts.append((f"Armour bonus ({best[1]})", best[0]))
        sh = g.shield()
        shield_total, shield_what = 0, ""
        if sh:
            enh = max(by_type["shield"] + [(0, "")])
            fb = self.fighter_item_bonus("shield")
            shield_total = self.G.SHIELDS[sh] + enh[0] + fb
            shield_what = sh + (f" +{enh[0]}" if enh[0] else "") + (" + Fighter" if fb else "")
        elif by_type["shield"]:
            shield_total, shield_what = max(by_type["shield"])
        pv, pwhy = self.parry_ac()
        shaped = any(getattr(x, "shape_abil", None) for x in items)          # feat text: no Ki Barrier while polymorphed
        kb, kwhy = self.ki_barrier(g.armour_base() or 0 if g.worn("Armour") else 0, bool(sh), shaped)
        sk = self.skirmisher_shield()
        if sk > max(kb, pv, shield_total):
            kb, kwhy = sk, f"Skirmisher dual-wielding (1 + FE {self.fe_bonus()} / 2, max 4)"
        if self.bladesinger_ok():
            ss, hi = self.classes.get("Spellsword", 0), max(0, R.mod(self.hard["Int"]))
            bs = 0 if self.classes.get("Monk") else min(6, 3 + min(hi, ss // 8))
            if bs > max(kb, pv, shield_total):
                kb, kwhy = bs, "Bladesinger (3 + hard Int mod, up to Spellsword / 8; max 6)"
        if kb > max(pv, shield_total):      # shield AC doesn't stack: the highest counts (wiki)
            parts.append((kwhy + " (shield)", kb))
            bt = self.monk_tier("Body")
            if kwhy.startswith("Ki Barrier"):
                notes.append("Ki Barrier vs touch attacks: " + ("all of it" if bt >= 3 else f"up to {self.classes.get('Monk', 0) // 2}")
                             + "; Divine Shield's dodge AC is cut by it.")
        elif pv > shield_total:
            parts.append((pwhy, pv))
        elif shield_total:
            parts.append((f"Shield ({shield_what})", shield_total))
        if kwhy and not kb:
            notes.append(kwhy + ".")
        if pwhy and not pv:
            notes.append(pwhy + ".")
        defl = []
        helm = g.items["Helmet"]
        hb = self.fighter_item_bonus("helmet") if g.worn("Helmet") else 0
        for v, what in by_type["deflection"]:
            defl.append((v + (hb if what == (helm.name or helm.slot) else 0), what))
        if hb and not any(w == (helm.name or helm.slot) for _, w in defl):
            defl.append((hb, "Fighter helmet bonus"))
        if defl:
            best = max(defl)
            parts.append((f"Deflection ({best[1]})", best[0]))
        if by_type["natural"]:
            best = max(by_type["natural"])
            parts.append((f"Natural ({best[1]})", best[0]))
        if self.has("Armor Skin"):
            parts.append(("Armor Skin (natural)", 2))
        dodge = list(by_type["dodge"])
        if self.has("Secret Knowledge of Dodge Trick"):
            dodge.append((1, "Dodge Trick"))
        if self.bard_dodge(self.gear.armour_base() if self.gear.worn("Armour") else 0):
            dodge.append((1, "Bard, medium or lighter armour"))
        if self.pale_master_dodge():
            dodge.append((self.pale_master_dodge(), "Pale Master bone skin"))
        bd = self.barbarian_dodge(self.gear.armour_base() if self.gear.worn("Armour") else 0)
        if bd:
            dodge.append((bd, "Barbarian Dodge, capped by hard Con"))
        wa_attr, wa = self.weave_affinity()
        if wa and wa_attr == "Dex" and self.spellsword_path() != "Arcane Marauder":
            dodge.append((wa, "Weave Affinity (Dex)"))
        if self.swash_dodge():
            dodge.append((self.swash_dodge(), "Swashbuckler Dodge"))
        if kb > max(pv, shield_total) and kwhy.startswith("Ki Barrier"):    # feat text: Divine Shield is cut by Ki Barrier's AC
            dodge = [(max(0, v - kb), w + f", less Ki Barrier's {kb}") if w == "Divine Shield" else (v, w) for v, w in dodge]
        for v, w in dodge:
            parts.append((f"Dodge ({w})", v))
        total_dodge = sum(v for v, _ in dodge)
        if total_dodge > self.G.DODGE_CAP:
            parts.append((f"Dodge cap (+{self.G.DODGE_CAP})", self.G.DODGE_CAP - total_dodge))
        for v, w in by_type["shape"]:         # a Druid shape's AC: outside the dodge cap (in game)
            parts.append((f"Shape AC ({w}, outside the dodge cap)", v))
        t = 0 if self.mounted() else min(TUMBLE_AC_MAX, self.tumble_ranks() // 5)
        if t:
            parts.append((f"Tumble ({self.tumble_ranks()} ranks / 5, max {TUMBLE_AC_MAX})", t))
        # conditional AC ("vs. Evil"): how much higher against them, given the best of that type
        for it in items:
            for against, t, v in it.ac_vs:
                best = 0 if t == "dodge" else max([x for x, _ in by_type.get(t, [])] + [0])
                what = f"{it.name or it.slot}: {t} +{v}"
                if v > best:
                    notes.append(f"Against {against}: AC +{v - best} ({what}" + (f" instead of +{best})" if t != "dodge" else ")"))
                else:
                    notes.append(f"Against {against}: no extra AC ({what}, but you already have +{best})")
        if self.has("Dodge"):
            notes.append("Dodge: +1 against your current target only (not on the character sheet).")
        return sum(v for _, v in parts), parts, notes

    # unarmed dice by Monk level (Arelith news "The Way of the Monk", 2026-12-17, level table: medium or large, small). PGCC: a Monk 23's sheet shows
    # 2-20 (user, 2026-11-29); a Fighter 10 / Liberator 20's and a Fighter 10 / Vigilante 14's 1-3
    MONK_FISTS = ((16, "2d10", "2d8"), (12, "2d8", "2d6"), (8, "2d6", "2d4"), (4, "2d4", "2d3"), (1, "2d3", "2d2"))

    def unarmed_damage(self):
        """Fists, in the shape of weapon_attack()'s answer (damage.py reads both). None in a Druid shape: those have their
        own attacks."""
        items = self.gear.all_items()
        shape = next((x for x in items if getattr(x, "shape_abil", None)), None)
        if shape and getattr(shape, "shape", None):
            import shapes
            hit = shapes.SHAPE_HITS.get(shape.shape)
            if not hit:
                return None
            ab, parts, seq = self.attack_unarmed()
            return {"seq": seq, "ab": ab, "parts": parts, "damage": f"{hit[1]} {self.mods['Str']:+d}",
                    "dparts": [("Str", self.mods["Str"])], "extra": [], "crit": "20 / x2", "shape_dice": hit[2],
                    "notes": [f"The {shape.shape} shape adds {' and '.join(hit[2])} to every hit (counted)."] if hit[2] else [], "weapon": hit[0], "attacks": self.attacks(), "threat": 20, "mult": 2, "base_mult": 2,
                    "crit_dice": []}
        small = self.size <= 2
        monk = self.classes.get("Monk", 0)
        dice = next((s if small else m for lv, m, s in self.MONK_FISTS if monk >= lv), "1d2" if small else "1d3")
        sm = self.mods["Str"]
        # combat logs (user, 2026-11-27, Kell Bross: Str +5, Pugilist): 8 to 10 a hit = 1d3 + 7, criticals 16 to 19
        dparts = [("Str x 1.5 (Pugilist)", int(1.5 * sm))] if self.has("Pugilist") and sm > 0 else [("Str", sm)]
        if self.ki_strike():                                   # PGCC: "+3 Physical" at Body Master
            dparts.append(("Ki Strike (its own line on the character sheet)", self.ki_strike()))
        elif self.monk_tier("Martial") >= 2:
            # PGCC (user, 2026-12-25), Monk 7 without Ki Strike: "+1 Physical Damage" from Martial Practitioner on, gloves or
            # not. With Ki Strike's +1 as well it stays +1: they don't add up. Martial Adept adds
            # nothing more, Body Adept does. A Monk 7 with neither discipline has no +1
            dparts.append(("Martial discipline (its own line on the character sheet)", 1))
        for f, v in (("Weapon Specialization (Unarmed)", 2), ("Epic Weapon Specialization (Unarmed)", 4)):
            if self.has(f):
                dparts.append((f[:-10], v))
        extra, notes = [], []
        gl = self.gloves()
        if gl:
            import essences as ES
            add, drop, warn = ES.lines((self.p.b.gear or {}).get("Gloves"), "Gloves", gl.damage,
                                       [x.name for x in items if x.slot == "Buff"])
            extra += ([f"{gl.enhancement} Bludgeoning (enhancement)"] if gl.enhancement else []) \
                + [d for d in gl.damage if d not in drop] + add
            notes += warn
            fi = self.classes.get("Fighter", 0)
            fab = (fi >= 23) + (fi >= 26) + (fi >= 28)
            if fab:                                            # wiki Fighter page: the gloves get it when unarmed
                extra.append(f"{fab} physical (Fighter levels, on your gloves)")
        rage = next((x for x in items if getattr(x, "rage_dmg", 0)), None)
        if rage and self.has("Improved Unarmed Strike"):       # wiki Barbarian page: needs the feat unarmed
            extra.append(f"{rage.rage_dmg} Slashing (Barbarian Rage)")
        if self.barbarian_passive_damage():
            extra.append(f"{self.barbarian_passive_damage()} physical (Barbarian passive, if it counts unarmed: not checked)")
        for x in items:
            if x.name.startswith("Imbue Weapon"):              # wiki Spellsword page: not on gloves
                continue
            own = x.name.startswith(("Weapon Hex", "Elemental Weapon", "Darkfire", "Deafening Clang", "Bless Weapon"))
            extra += [f"{d} ({x.name}" + (", if it's on your gloves)" if own else ")") for d in getattr(x, "dmg_bonus", [])]
            if x.slot in ("Buff", "Gloves"):
                extra += [f"only {v} ({x.name or 'Gloves'})" for v in x.vs]
        if self.has("Method: Signature Weapon"):
            extra.append(f"{self.signature_bonus()} physical (Signature Weapon, if you picked gloves: +{self.signature_bonus()} "
                         "AB too)")
        # Arelith news "The Way of the Monk" (2026-12-17): a Spiritual technique (the game files ask for Spiritual Novice
        # too; only the in-game text says Martial). PGCC (user, 2026-12-25): Lawful Evil Monk 7, Spiritual Novice, Martial
        # Practitioner: 1 Divine and 1 Negative, so Spiritual's tier it is. It goes on the gloves: without them there's none.
        # With only one technique it's always on; with more, only the one you activate
        st = self.monk_tier("Spiritual")
        if self.has("Technique: Thousand Hand Godly Fist") and st and not gl:
            notes.append("Thousand Hand Godly Fist's damage needs gloves: it goes on them as a temporary property.")
        elif self.has("Technique: Thousand Hand Godly Fist") and st:
            v = ("1", "2", "1d4", "1d6", "1d8")[st - 1]
            kinds = {"G": ("Divine", "Positive"), "E": ("Divine", "Negative")}.get((self.p.b.alignment or "TN")[1],
                                                                                   ("Positive", "Negative"))
            notes.append("Thousand Hand Godly Fist doesn't stack with other temporary damage, such as an essence: tick one or "
                         "the other. Its damage types go by your alignment; a Stream changes them.")
            extra += [f"{v} {k} (Thousand Hand Godly Fist, if it's on)" for k in kinds]
            extra.append(f"only {v} Magical vs Outsiders, Fey, Aberrations and Undead (Thousand Hand Godly Fist)")
        # the user's PGCC test 2026-12-22, Monk 24 with Spiritual Novice: the technique puts "Damage Bonus: Force 1 Damage
        # (Temporary)" on the gloves, so it needs gloves; +1 Force on each hit in the log. Higher tiers not tested yet
        if self.has("Technique: Open Hand of Deliverance") and st:
            if not gl:
                notes.append("Open Hand of Deliverance's Force damage needs gloves: it goes on them as a temporary "
                             "property. Its Golden Replica works without.")
            elif st == 1:
                extra.append("1 Force (Open Hand of Deliverance, if it's on)")
            else:
                notes.append("Open Hand of Deliverance adds Force damage on your gloves: +1 at Spiritual Novice. Higher "
                             "tiers aren't covered yet, so it isn't counted.")
        if self.oath_damage():                                 # PGCC: "+2 Divine Damage" unarmed
            extra.append(f"{self.oath_damage()} Divine (Paladin Oath, passive)")
        smite = self.divine_smite()                            # wiki: works with melee weapons and unarmed
        if smite:
            extra.append(f"Divine Smite: {smite[0]:+d} AB (Cha), up to {smite[1]} damage; full vs the opposite alignment")
        asn = self.classes.get("Assassin", 0)
        if asn and gl and self.has("Assassinate"):             # wiki Assassin page: unarmed, it needs gloves
            extra.append(f"{asn + max(0, min(self.mods['Int'], asn // 2))} Assassinate (bleeding / positive / magic), "
                         "only vs your marked target; not multiplied on crits")
        extra += self.favored_lines()
        sd, sparts = self.sneak_dice([x for x in items if x.slot != "Buff" or x.name == "Predator"])
        if sd:
            extra.append(f"{sd}d6 sneak attack: only vs flat-footed, flanked or can't-see-you targets; not multiplied on "
                         "crits, not vs immune (" + ", ".join(f"{w} {v}d6" for w, v in sparts) + ")")
        lo = 20 - (1 if gl and gl.keen else 0) - (1 if self.has("Improved Critical (Unarmed)") else 0)
        crit_dice = [(gl.massive, "massive criticals")] if gl and gl.massive else []
        if self.has("Overwhelming Critical (Unarmed)"):
            crit_dice.append(("1d6", "Overwhelming Critical"))   # its feat text: 1d6, where the weapon groups say 2d6
        if self.has("Thundering Rage") and rage:
            crit_dice.append(("2d6", "Thundering Rage"))
        crit = (f"{lo}-20" if lo < 20 else "20") + " / x2" + "".join(
            f" (+{d} {'massive' if what == 'massive criticals' else what})" for d, what in crit_dice)
        ab, parts, seq = self.attack_unarmed()
        return {"seq": seq, "ab": ab, "parts": parts, "damage": f"{dice} {sum(v for _, v in dparts):+d}", "dparts": dparts,
                "extra": extra, "crit": crit, "notes": notes, "weapon": "Unarmed", "attacks": self.attacks(), "threat": lo,
                "mult": 2, "base_mult": 2, "crit_dice": crit_dice}

    # ------------------------------------------------------------ weapon attack and damage
    def has_group_feat(self, stem, w):
        return any(self.has(f"{stem} ({g})") for g in w["groups"])

    def proficient(self, w):
        """Is the character proficient with this weapon? The wiki lists Simple / Martial / Exotic and the classes
        and races that are (e.g. "Exotic, Monk, Cavalier"); the build's proficiency feats, classes and race decide."""
        prof = [x.lower() for x in w.get("proficiency", [])]
        owned = {f.lower() for f in self.feats}
        for kind in ("simple", "martial", "exotic"):
            if kind in prof and f"weapon proficiency ({kind})" in owned:
                return True
        if any(c.lower() in prof for c in self.classes):
            return True
        import cavalier
        if w.get("name") in cavalier.CAV_WEAPONS and "weapon proficiency (cavalier)" in owned:
            return True
        if ("Hammer" in w.get("name", "") or w.get("name") == "Maul") and self.classes.get("Cleric") and \
                "Forge" in (getattr(self.p.b, "domains", None) or []):
            return True                      # Forge domain: "all varieties of hammers"
        if any(c in prof and f"weapon proficiency ({c})" in owned for c in ("druid", "monk", "rogue", "wizard", "assassin")):
            return True                      # (a Githzerai has the Monk's list whatever its class)
        # Races: by the proficiency feats the race gets, not its name (game text of each feat: Primitive for Forest Gnome,
        # Ghostwise Halfling, Goblin, Troglodyte, Wild Dwarf, Wild Elf; Elf for Drow too; Aquatic Elves have their own
        # list, without swords). "Sea Elf" is the wiki's other name for the Aquatic Elf.
        for feat, words in (("primitive", ("primitive",)), ("elf", ("elf",)), ("aquatic elf", ("aquatic elf", "sea elf"))):
            if f"weapon proficiency ({feat})" in owned and any(x in prof for x in words):
                return True
        name = w.get("name", "").lower()     # feats for one weapon: Whip, Hookhammer, Dwarven Waraxe, Katana, Heavy Flail...
        return f"weapon proficiency ({name})" in owned or \
            (name == "dire maca" and "weapon proficiency (maca)" in owned)      # "both the Maca and Dire Maca"

    def two_weapon_feats(self):
        """(Two-Weapon Fighting, Ambidexterity) as they apply now. A Ranger's Dual-Wield counts as both only on
        the Skirmisher path, in light or no armour (Arelith Ranger rework)."""
        twf, amb = self.has("Two-Weapon Fighting"), self.has("Ambidexterity")
        if self.has("Dual-Wield") and self.has("Ranger Path: Skirmisher"):
            base = self.gear.armour_base() if self.gear.worn("Armour") else 0
            if (base or 0) <= 3:
                twf = amb = True
        return twf, amb

    def weapon_attack(self, slot="Main hand", double_offhand=False):
        """A dict with the attack sequence, AB and damage breakdowns, critical and notes, or None.
        double_offhand: the off-hand end of a double weapon held in the main hand."""
        w = self.gear.weapon(slot)
        if not w:
            return None
        it = self.gear.items[slot]
        notes = []
        if double_offhand:
            slot = "Off hand"
        allit = self.gear.all_items()
        bab = self.p.bab(self.level)
        if any(x.bab_fighter for x in allit):           # Divine Power / Tenser's: a fighter's BAB
            bab = max(bab, self.fighter_bab())
        parts = [("Base attack bonus" + (" (fighter's)" if bab != self.p.bab(self.level) else ""), bab)]
        ranged = set(w["groups"]) <= {"Missile", "Thrown"}
        if ranged:                                     # ranged attacks use Dex
            parts.append(("Dex (ranged)", self.mods["Dex"]))
        else:
            fin = self.has("Weapon Finesse") and self.size in w["finesse"] and self.mods["Dex"] > self.mods["Str"]
            parts.append(("Dex (Weapon Finesse)" if fin else "Str", self.mods["Dex"] if fin else self.mods["Str"]))
            if self.has("Weapon Finesse") and w["finesse"] and self.size < min(w["finesse"]):
                notes.append(f"A {w['name']} is too big for you to finesse: it uses Strength (the game's item table).")
        # the weapon's own bonus to hit: the highest of its Enhancement and Attack Bonus, including what buffs put
        # on the weapon (enhancement: Blade Thirst, GMW...; attack: Keen Edge, Elemental Weapon, Darkfire).
        # Only the enhancement adds damage. They don't stack with each other.
        buff_enh = max([x.weapon_enh for x in allit] + [0])
        buff_att = max([x.weapon_attack for x in allit] + [0])
        enh = max(it.enhancement, buff_enh)
        # Arcane Archer's Enchant Arrow: +1 per Enchant Arrow feat on the ARROWS, so it stacks with the bow's Attack
        # Bonus. In game (user, 2026-11-25; Wizard 10 / AA 20, Masterly Longbow AB +1, Mighty +1): sheet +26 = BAB 20
        # - 1 Dex + 1 WF + 1 bow + 5 arrows; the log's +27 adds Epic Prowess, which the sheet leaves out with a bow.
        # Damage 1d8+6 = 1 Mighty Str + 5 arrows.
        arrows = sum(1 for f in self.feats if f.startswith("Enchant Arrow ")) \
            if w["name"] in ("Longbow", "Shortbow") and slot == "Main hand" else 0
        att = max(it.attack, buff_att)
        weapon_ab = max(enh, att)
        if arrows:
            parts.append(("Enchant Arrow (on the arrows)", arrows))
        if weapon_ab:
            if enh >= att:
                what = "Enhancement" + (" (buff)" if buff_enh > it.enhancement else "")
            else:
                src = next((x.name for x in allit if x.weapon_attack == buff_att and buff_att > it.attack), None)
                what = "Attack bonus" + (f" ({src})" if src else "")
            parts.append((what, weapon_ab))
        spell_ab = 0
        for x in allit:
            if x.ab_bonus:
                parts.append((x.name, x.ab_bonus))
                if x.ab_bonus > 0:
                    spell_ab += x.ab_bonus
            if getattr(x, "melee_ab", 0) and not ranged:
                parts.append((f"{x.name} (melee)", x.melee_ab))
        # NWN: weapon and spell attack bonuses together are capped at +20 (feats and abilities are outside it)
        if weapon_ab + spell_ab > 20:
            parts.append(("Cap: weapon + spell bonuses +20", 20 - weapon_ab - spell_ab))
        rogue_spec = self.rogue_specialty()[1] if w["finesse"] else 0
        bypass = max(weapon_ab + rogue_spec, arrows)
        if bypass and it.sure_strike <= bypass:
            notes.append(f"Gets through damage reduction up to +{bypass} "
                         + ("(Enchant Arrow)." if arrows >= weapon_ab and arrows else "(enhancement or attack bonus)."))
        if self.has_group_feat("Weapon Focus", w):
            parts.append(("Weapon Focus", 1))
        if self.has_group_feat("Epic Weapon Focus", w):
            parts.append(("Epic Weapon Focus", 2))
        for f, v in (("Epic Prowess", 1), ("Secret Knowledge of Weapon Trick", 1)):
            if self.has(f):
                # the sheet often leaves Epic Prowess out with ranged weapons; it always counts (NWN wiki; in game)
                parts.append((f + (" (not on the character sheet with ranged weapons)"
                                   if ranged and f == "Epic Prowess" else ""), v))
        fi = self.classes.get("Fighter", 0)
        fab = (fi >= 23) + (fi >= 26) + (fi >= 28)
        if fab:
            parts.append(("Fighter levels", fab))
        rogue, rs = self.rogue_specialty()
        if not w["finesse"]:
            rs = 0
        if rogue and w["finesse"]:
            if rs:
                parts.append((f"Rogue weapon specialty (combined {rogue}; counts as the weapon's AB for DR)", rs))
        # Assassin's Hidden Danger: +1 AB per 5 Assassin levels with a concealable weapon (tiny for small
        # characters, small or tiny for medium+; slings count; not Lance, Magic Staff, Spear, Shuriken), less any
        # Rogue weapon specialty bonus (they don't stack)
        asn = self.classes.get("Assassin", 0)
        if asn:                    # 2/3 of a Seeker's Cleric levels count too (wiki Cleric page)
            asn += self.cleric_path_level("Seeker") * 2 // 3
        if asn >= 5:
            missile = "Missile" in w["groups"]
            conceal = w["size"] <= (1 if self.size <= 2 else 2) and w["name"] not in ("Lance", "Magic Staff", "Spear",
                                                                                       "Shuriken")
            if conceal and (not missile or w["name"] == "Sling"):
                hd = max(0, asn // 5 - rs)
                if hd:
                    parts.append((f"Hidden Danger (Assassin {asn}" + (", less the Rogue specialty" if rs else "") + ")", hd))
        if self.has("Method: Signature Weapon"):
            parts.append(("Signature Weapon (if this is it)", self.signature_bonus()))
        if self.martial_ab() and w["name"] in self.MONK_WEAPONS:
            parts.append(("Martial discipline (monk weapon)", self.martial_ab()))
        tech = next((t for t, ws in self.TECHNIQUE_WEAPONS.items() if w["name"] in ws and self.has(t)), None)
        if tech:
            parts.append((tech, 1))
        if self.oath_ab():
            parts.append(("Paladin Oath (passive)", self.oath_ab()))
        if self.shaman_ab():
            parts.append(("Shaman majority: lost pre-epic BAB back (soft)", self.shaman_ab()))
        if self.elegant_strike(w):
            parts.append(("Elegant Strike (Swashbuckler, at most Dex mod)", self.elegant_strike(w)))
        if self.woc(w):
            wm = self.classes.get("Weapon Master", 0)
            sw = (1 if self.has("Superior Weapon Focus") else 0) +                 ((wm - 10) // 3 if self.has("Epic Superior Weapon Focus") and wm >= 13 else 0)
            if sw:     # wiki table: +1 at 5, +2 at 13, +3 at 16, +4 at 19 (+1 every 3 levels after 13)
                parts.append(("Superior Weapon Focus (Weapon of Choice)", sw))
        else:
            woc = sorted(f[len("Weapon of Choice ("):-1] for f in self.feats if f.startswith("Weapon of Choice ("))
            if woc:
                notes.append(f"Not your Weapon of Choice ({', '.join(woc)}): no Weapon Master bonuses with a "
                             f"{w['name']}.")
        wa_attr, wa = self.weave_affinity()
        if wa and self.spellsword_path() == "Arcane Marauder" and not (w["size"] > self.size and not w["double"]):
            wa = 0
        if wa:
            parts.append((f"Weave Affinity ({wa_attr})", wa))
        dcab = self.divine_champion_ab() if not set(w["groups"]) <= {"Missile", "Thrown"} else 0
        if dcab:
            parts.append(("Divine Champion melee bonus (hard Cha)", dcab))
        # double weapons (Double Axe, Two-Bladed Sword, Quarterstaff, Hookhammer...) are dual-wielded, never
        # two-handed for Str (user, 2026-11-22)
        two_handed = w["size"] > self.size and not w["double"] and not set(w["groups"]) <= {"Missile", "Thrown"}
        if two_handed:      # Arelith (wiki Weapons page; user: on the sheet and in the combat rolls). Not for
            parts.append(("Two-handed weapon (Arelith; always in the combat log, often not on the sheet)", 1))
        if slot == "Main hand" and self.monkey_grip(w):       # feat text, not tested in game
            parts.append(("Monkey Grip", -2))
        if w["double"]:
            other, dual = w, True
        else:
            other = self.gear.weapon("Off hand") if slot == "Main hand" else w
            dual = other is not None and self.gear.worn("Off hand") and not self.gear.shield()
        if dual:
            # a double weapon's other end isn't light (PGCC: Vrigdish's double axe, -6 with no feats)
            light = other["size"] < self.size and not other["double"] or \
                (self.has("Monkey Grip") and not w["double"])       # feat text: the off-hand weapon counts as light
            twf, amb = self.two_weapon_feats()
            pen = -6 if slot == "Main hand" else -10
            if light:
                pen += 2
            if twf:     # -6 / -10 -> -4 / -8 (wiki Feats; PGCC: Ranger 30 Skirmisher, two daggers, +30 in both hands)
                pen += 2
            if amb and slot != "Main hand":
                pen += 4
            parts.append(("Two-weapon fighting" + (" (double weapon)" if w["double"] else ""), pen))
            if self.has("Dual Wield Mastery"):
                parts.append(("Dual Wield Mastery", 1))
            # wiki Feat changes page: +1 while dual-wielding, but not with 9+ Ranger levels (PGCC: Ranger 30 had none)
            if self.has("Improved Two-Weapon Fighting") and self.classes.get("Ranger", 0) < 9:
                parts.append(("Improved Two-Weapon Fighting (dual-wielding)", 1))
            if not twf:
                notes.append("Two-Weapon Fighting would cut the penalty" + (" (a Ranger's Dual-Wield needs the Skirmisher path)"
                                                                            if self.classes.get("Ranger") else "") + ".")
        if self.mounted() and w["name"] in ("Longbow", "Heavy Crossbow"):
            parts.append((f"{w['name']} while mounted", -8))
        parts += self.stature()
        # game text: "attacks made with throwing weapons"; slings too: PGCC (user, 2026-12-26), Halfling Fighter 2: unarmed +2, sling +3
        if self.has("Good Aim") and "Thrown" in w["groups"]:
            parts.append(("Good Aim", 1))
        # conditional bonuses the character sheet leaves out (user, 2026-11-25)
        if self.woc(w) and self.has("Ki Damage"):
            notes.append(f"Ki Damage: {self.classes.get('Weapon Master', 0)} a day, the next hit with your weapon of choice "
                         "does maximum damage.")
        if not ranged and self.has("Opportunist"):
            notes.append("Opportunist: +4 AB on attacks of opportunity.")
        if ranged and self.has("Point Blank Shot"):
            notes.append("Point Blank Shot: +1 AB and damage within 15 feet (not on the character sheet).")
        if ranged:
            # base game (the NWN:EE wiki, found by the user, 2026-12-26; the -4s are in Point Blank Shot's and Knockdown's texts too).
            # PGCC (user, same day): a sling's +4 in the log was +2 against an enemy running closer. The -4s haven't been seen in game
            close = "" if self.has("Point Blank Shot") else "-4 AB in melee range (Point Blank Shot removes it), "
            notes.append(f"Shooting (not on the character sheet): {close}-2 AB at a running target, -4 AB at a prone one.")
        # Rogue page: at combined level 24, +2 AB for 1 round after leaving stealth (5-round cooldown); only Rogue,
        # Harper Scout and Zhentarim Operative levels count, and Rogue levels are needed (Assassin page)
        stealth = self.rogue_combined(("Rogue", "Harper Scout", "Zhentarim Operative"))
        if stealth >= 18:
            notes.append(f"Leaving stealth: +{2 if stealth >= 24 else 1} AB for 1 round, 5-round cooldown "
                         f"(combined Rogue level {stealth}; not on the character sheet).")
        if not self.proficient(w):
            # wiki Weapons page and the combat log (user, 2026-11-28): "Weapon Proficiency Penalty [-8]"; a Damask Cavalry
            # Hammer rolled +22 / +17 / +12 against a Damask Warhammer's +30 / +25 / +20 - -8 in all, replacing the
            # base game's -4. The sheet shows the whole -8 (PGCC, user, 2026-12-25: Wizard 7 with a Maca, 3 + 1 - 8 = -4); on
            # 2026-11-22 it was 4 higher for Vrigdish's enchanted double axe, why isn't known
            parts.append(("Not proficient (" + ", ".join(w.get("proficiency", [])[:1]) + "; Arelith)", -8))
            notes.append(f"Not proficient with the {w['name']}: " + ", ".join(w.get("proficiency", [])) +
                         ": -8 AB and no special abilities.")
        dr = it.sure_strike if it.sure_strike > bypass else 0
        if dr:
            notes.append(f"Beats damage reduction up to +{dr}" + (" (Sure Striking)" if it.sure_strike > weapon_ab else "")
                         + ".")
        ab = sum(v for _, v in parts)
        n = self.attacks() if slot == "Main hand" else (2 if self.has("Improved Two-Weapon Fighting") else 1)
        seq = "/".join(f"{ab - 5 * i:+d}" for i in range(n))
        dparts = []
        sm = self.mods["Str"]
        if ranged:
            # Mighty (wiki): thrown weapons add all of Str; bows and slings add negative Str, and positive Str
            # only up to their Mighty value; crossbows ignore Str (unless they have Mighty)
            if "Thrown" in w["groups"] and "Missile" not in w["groups"]:
                dparts.append(("Str (thrown)", sm))
            elif "crossbow" in w["name"].lower():
                if it.mighty and sm > 0:
                    dparts.append((f"Str (Mighty +{it.mighty})", min(sm, it.mighty)))
            elif sm < 0:
                dparts.append(("Str (negative, bow/sling)", sm))
            elif it.mighty and sm > 0:
                dparts.append((f"Str (Mighty +{it.mighty})", min(sm, it.mighty)))
            elif sm > 0:
                notes.append("No Mighty on this bow/sling: Str adds no damage.")
        elif slot == "Off hand":
            dparts.append(("Str (half, off-hand)", sm // 2))
        elif two_handed and sm > 0:
            dparts.append(("Str x 1.5 (two-handed)", int(sm * 1.5)))
        elif slot == "Main hand" and sm > 0 and self.twohand_mode(w):
            dparts.append(("Str x 1.5 (two-handed mode: empty off hand; -twohand turns it off)", int(sm * 1.5)))
        else:
            dparts.append(("Str", sm))
        if self.has_group_feat("Weapon Specialization", w):
            dparts.append(("Weapon Specialization", 2))
        if self.insightful_strike(w):
            dparts.append(("Insightful Strike (Int mod)", self.insightful_strike(w)))
        wa_attr, wa = self.weave_affinity()
        if wa and wa_attr == "Str" and not (self.spellsword_path() == "Arcane Marauder" and
                                            not (w["size"] > self.size and not w["double"])):
            dparts.append(("Weave Affinity (Str)", wa))
        if ranged and self.ranger_path() == "Marksman" and self.ranger_level() >= 24:
            dparts.append(("Marksman (Ranger 24)", 2))
        if self.has("Method: Signature Weapon"):
            dparts.append(("Signature Weapon (if this is it)", self.signature_bonus()))
        if self.has_group_feat("Epic Weapon Specialization", w):
            dparts.append(("Epic Weapon Specialization", 4))
        melee_or_axe = not ranged or w["name"] == "Throwing Axe"
        if melee_or_axe and self.barbarian_passive_damage():
            dparts.append(("Barbarian passive damage (hard Con)", self.barbarian_passive_damage()))
        rage = next((x for x in allit if getattr(x, "rage_dmg", 0)), None)
        rage_line = None
        if rage and melee_or_axe:            # in game: its own damage line in the weapon's type ("+8 Slashing Damage")
            v = int(rage.rage_dmg * 1.5) if two_handed else rage.rage_dmg
            rage_line = f"{v} {self.G.weapon_damage_type(w['name']).split('/')[0]} (Barbarian Rage" + \
                (", x1.5 two-handed)" if two_handed else ")")
        arrow_dmg = bool(arrows)                        # the sheet adds Enchant Arrow into the damage (1d8+6)
        if arrow_dmg:
            dparts.append(("Enchant Arrow", arrows))
        dmg = f"{w['damage'].split('/')[0]} {sum(v for _, v in dparts):+d}"
        width = 21 - w["threat"]
        keen = it.keen or any(x.weapon_keen for x in allit)
        mult = 1 + (1 if keen else 0) + (1 if self.has_group_feat("Improved Critical", w) else 0)
        lo = 21 - width * mult
        if self.has("Ki Critical") and self.woc(w):
            lo -= 2       # Weapon Master's Ki Critical: +2 threat with the Weapon of Choice (PGCC: Bladesinger longsword 17-20)
        if ranged and self.ranger_path() == "Marksman" and self.ranger_level() >= 28:
            lo -= 1       # wiki Ranger page, 2026-12-24: "increases the critical range of ranged weapons by 1"
        massive = it.massive or next((x.weapon_massive for x in allit if x.weapon_massive), "")
        cmult = w["mult"] + (1 if self.has("Increased Multiplier") and self.woc(w) else 0)
        crit = (f"{lo}-20" if lo < 20 else "20") + f" / x{cmult}" + (f" (+{massive} massive)" if massive else "")
        # dice that only come on a critical, added once (damage.py)
        crit_dice = [(massive, "massive criticals")] if massive else []
        if self.has_group_feat("Overwhelming Critical", w):      # feat text (Arelith's weapon groups): 2d6, x3 3d6, x4 4d6
            crit_dice.append((f"{min(4, max(2, cmult))}d6", "Overwhelming Critical"))
        if self.has("Thundering Rage") and any(x.name == "Barbarian Rage" for x in allit):       # feat text
            crit_dice.append(("2d6", "Thundering Rage"))
        crit += "".join(f" (+{d} {what})" for d, what in crit_dice if what != "massive criticals")
        if two_handed:
            notes.append("Two-handed for your size: +1 AB (Arelith) - always in the combat log; the character sheet often leaves it out.")
        # weapon essences (essences.py): not in the item's text, so they use no motes
        import essences as ES
        ess_add, ess_drop, ess_warn = ES.lines((self.p.b.gear or {}).get(it.slot), it.slot, it.damage,
                                               [x.name for x in allit if x.slot == "Buff"])
        own_damage = [d for d in it.damage if d not in ess_drop] + ess_add
        notes += ess_warn
        # wiki Feat changes page: Divine Might x1.5 with a two-handed weapon or -twohand, not with bows
        both_hands = not ranged and (two_handed or (slot == "Main hand" and self.twohand_mode(w)))

        def buff_dmg(x, d):
            m = re.match(r"(\d+) Divine \(Cha", d) if both_hands and x.name == "Divine Might" else None
            return f"{int(int(m.group(1)) * 1.5)} Divine (Cha x 1.5, two-handed)" if m else d
        # the game's sheet lists the enhancement and the Fighter's bonus as their own damage lines
        extra = ([f"{enh} physical (enhancement)"] if enh else []) \
            + ([f"{fab} physical (Fighter levels)"] if fab else []) \
            + ([rage_line] if rage_line else []) \
            + own_damage + [d if d.endswith(f"({x.name})") else f"{buff_dmg(x, d)} ({x.name})" for x in allit for d in x.dmg_bonus] \
            + [f"only {v} ({x.name})" for x in allit if x.slot == "Buff" for v in x.vs]
        if self.has("Spirited Charge") and self.classes.get("Cavalier"):
            extra += self.spirited_charge(w, two_handed)
        ib = self.invisible_blade_line(w, ranged)
        if ib:
            extra.append(ib)
        # Night Fang Piercer Art: poison damage by Martial tier (Arelith news "The Way of the Monk", 2026-12-17)
        if self.has("Technique: Night Fang Piercer Art") and w["name"] in self.TECHNIQUE_WEAPONS[
                "Technique: Night Fang Piercer Art"] and self.monk_tier("Martial"):
            extra.append(f"{('1d4', '1d6', '1d8', '1d10', '2d6')[self.monk_tier('Martial') - 1]} Poison (Night Fang)")
            notes.append(f"Night Fang: +{self.monk_tier('Martial')}d6 Death Attack (1d6 per Martial tier).")
        if self.oath_damage():
            extra.append(f"{self.oath_damage()} Divine (Paladin Oath, passive)")
        smite = self.divine_smite() if not ranged else None
        if smite:
            sab, sdmg, tier, uses, every = smite
            extra.append(f"Divine Smite: {sab:+d} AB (Cha), up to {sdmg} damage"
                         + (f" (Great Smiting {tier})" if tier else "")
                         + f"; full vs the opposite alignment, -40% per Good/Evil step and -10% per Law/Chaos step "
                         f"closer; {uses} use{'s' if uses > 1 else ''} saved, one back every {every:g} min")
        asn = self.classes.get("Assassin", 0)
        if asn and self.has("Assassinate"):      # wiki Assassin page: on the marked target, not on crits
            extra.append(f"{asn + max(0, min(self.mods['Int'], asn // 2))} Assassinate (bleeding / positive / magic), "
                         "only vs your marked target; not multiplied on crits")
        wound = re.search(WOUND, it.text, re.I)
        if wound:
            notes.append(f"On hit: Bleeding Wound, DC {wound.group(1)}.")
        # ammunition: its damage counts on bow, crossbow and sling shots
        kind = self.G.ammo_for(w["name"]) if slot == "Main hand" else None
        ammo = self.gear.ammo() if kind else None
        if kind and ammo:
            if re.search(r"unlimited ammo", it.text, re.I):
                notes.append("Unlimited ammo: the launcher makes its own, so your Ammo slot isn't used.")
            elif ammo.base and ammo.base != kind:
                notes.append(f"Your ammo is {ammo.base}s: a {w['name']} fires {kind}s, so it isn't used.")
            else:
                extra += [f"{d} ({ammo.name or 'ammo'})" for d in ammo.damage]
                extra += [f"only {v} ({ammo.name or 'ammo'})" for v in ammo.vs]
                if ammo.massive:
                    notes.append(f"Ammo massive criticals {ammo.massive}.")
                if ammo.vampiric:
                    notes.append(f"Ammo vampiric regeneration +{ammo.vampiric}.")
                wound = re.search(WOUND, ammo.text, re.I)
                if wound:
                    notes.append(f"Ammo on hit: Bleeding Wound, DC {wound.group(1)}.")
        elif kind and not re.search(r"unlimited ammo", it.text, re.I):
            notes.append(f"No ammo set: add your {kind}s in the Gear tab's Ammo slot to count their damage.")
        extra += self.favored_lines()
        sd, sparts = self.sneak_dice([x for x in allit if x.slot != "Buff" or x.name == "Predator"])
        if sd:
            extra.append(f"{sd}d6 sneak attack: only vs flat-footed, flanked or can't-see-you targets"
                         + (" within 30 ft" if ranged else "") + "; not multiplied on crits, not vs immune ("
                         + ", ".join(f"{w} {v}d6" for w, v in sparts) + ")")
        return {"seq": seq, "ab": ab, "parts": parts, "damage": dmg, "dparts": dparts, "extra": extra,
                "crit": crit, "notes": notes, "weapon": w["name"], "attacks": n, "threat": lo, "mult": cmult,
                "base_mult": w["mult"], "crit_dice": crit_dice}


# ====================================================================== with gear and buffs
class _GearAndBuffs:
    """The gear, plus the buffs as extra pseudo-items (everything else is the gear's)."""

    def __init__(self, gear, extra):
        self._g, self._extra = gear, extra

    def __getattr__(self, name):
        return getattr(self._g, name)

    def all_items(self):
        return self._g.all_items() + self._extra


class Buffed(Geared):
    """The build's gear plus its ticked buffs (build.buffs: {"active": [...], "cl": n, "potions": {...}})."""

    def __init__(self, planner, level=None, gear=None, state=None):
        super().__init__(planner, level, gear)
        import buffs as B
        self.state = state if state is not None else (getattr(planner.b, "buffs", None) or {})
        self.buff_items = B.items(self.state, self)
        shape = next((x for x in self.buff_items if x.shape_abil), None)
        if shape:
            self._shift(shape)
        self.gear = _GearAndBuffs(self.gear, self.buff_items)
        # soft abilities again, now with buffs and potions (cap +12 over hard)
        for it in self.buff_items:
            for a, v in it.abilities.items():
                self.soft_parts[a].append((it.name, v))
        self.soft = {a: min(self.G.ABILITY_CAP, sum(v for _, v in self.soft_parts[a])) for a in R.ABILITIES}
        self.ab = {a: v + self.soft.get(a, 0) for a, v in self.hard.items()}
        for it in self.buff_items:                    # Divine Power: an ability raised (by Cleric path)
            if it.raise_abil:
                cands, mode = it.raise_abil
                a = max(cands, key=lambda x: (self.hard[x], -cands.index(x)))   # higher base; Str on a tie
                cur = self.ab[a]
                target = (14 if cur < 14 else cur + 2) if mode == "14or2" else max(18, cur + 2)
                room = self.G.ABILITY_CAP - self.soft.get(a, 0)                 # soft: inside the +12 cap
                gain = max(0, min(target - cur, room))
                if gain:
                    self.soft[a] = self.soft.get(a, 0) + gain
                    self.soft_parts[a].append((it.name, gain))
                    self.ab[a] = cur + gain
        for it in self.buff_items:                    # a Druid shape replaces Str / Dex / Con; item bonuses still add
            for a, v in (getattr(it, "shape_abil", None) or {}).items():
                self.ab[a] = v + self.soft.get(a, 0)
        self.mods = {a: R.mod(v) for a, v in self.ab.items()}
        # buffs whose strength reads an ability or a skill read it with the other buffs on: they were made before
        # Eagle's Splendor, potions etc. were added. A Bard Song's level needs Perform (user's Sythoril, 2026-12-15:
        # Selfish Solo level 4 -> 6 after the potion); Divine Might / Divine Shield (Vorbulk +8 with
        # Cha 32, 2026-12-10), Rallying Cry (Valiant) and Divine Wrath's rounds use Cha,
        # Epic Second Wind's heal Con, an Ioun stone your UMD. Made again here, each without its own bonuses.
        for i, it in enumerate(self.buff_items):
            if it.name.startswith(B.READS_BUFFED):
                del self.buff_items[i]
                st = dict(self.state, active=[it.name])
                self.buff_items.insert(i, (B.items(st, self) or [it])[0])

    def _shift(self, shape):
        """In a Druid shape only the merged gear counts, as one item (shapes.KEEPS)."""
        import shapes
        worn = [x for x in self.gear.all_items() if x.slot in self.G.SLOTS]
        rest = [x for x in self.gear.all_items() if x.slot not in self.G.SLOTS]          # class and race passives
        shield = bool(self.gear.shield())
        kept = [x for x in worn if x.slot not in shapes.NEVER_KEPT and (x.slot != "Off hand" or shield)
                and (x.slot in shapes.KEEPS or shape.name == "Totem shape")]
        if kept:
            rest.append(self.G.Item.merged(kept, "Merged gear"))
        self.gear = _GearAndBuffs(self.G.Gear(self.d, {}), rest)
        self.feats = self._own_feats | {f for x in rest for f in x.feats if f in self.d.feat_by_name}
        self.soft_parts = {a: [p for p in self.soft_parts[a][:1] if self._own_soft.get(a)] for a in R.ABILITIES}
        for x in rest:
            for a, v in x.abilities.items():
                self.soft_parts[a].append((x.name or x.slot, v))

    def mounted(self):
        return any(getattr(it, "mounted", False) for it in getattr(self, "buff_items", []))

    def spell_failure(self):
        total, parts = Geared.spell_failure(self)
        for it in self.buff_items:
            if it.asf:
                parts.append((it.name, it.asf))
        return max(0, sum(v for _, v in parts)), parts

    def temp_hp(self):
        return [f"{it.temp_hp} ({it.name})" for it in self.buff_items if it.temp_hp]
