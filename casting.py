"""Caster level, song levels and the highest spell level each class can cast - Arelith's rules.

Every rule here is from the class wiki pages (saved in data/wiki/arelith_wiki_pages.json) and the user's
in-game tests of 2026-11-23/24 (data/wiki/synergy_notes.md). Where a test and the wiki disagree, the test wins:
  - Warpriest: +1 caster level with a majority of Cleric levels (the Cleric page, missed at first).
  - Arcane Archer: counts IN FULL whatever the split (the wiki says half with fewer AA levels; 4 tests say full).
  - Curse Song: Bard + Dirgesinger levels (the game's debug line shows only the Bard part).
Each function returns (value, [(why, amount)]) so the Numbers panel can show the working, and notes.
"""

# casting classes and their casting ability (10 + spell level needed to cast a spell of that level)
CASTERS = {"Bard": "Cha", "Sorcerer": "Cha", "Wizard": "Int", "Cleric": "Wis", "Druid": "Wis", "Favored Soul": "Cha",
           "Paladin": "Cha", "Ranger": "Wis", "Shaman": "Wis", "Harbinger": "Cha", "Hemomancer": "Cha",
           "Elementalist": "Cha", "Warlock": "Cha", "Spellsword": "Int"}
ARCANE = {"Bard", "Sorcerer", "Wizard", "Harbinger", "Hemomancer", "Elementalist", "Warlock", "Spellsword"}
DIVINE = {"Cleric", "Druid", "Favored Soul", "Paladin", "Ranger", "Shaman"}
CL_CAP = 30

# Warpriest: these classes add half their levels to Cleric CL (Cleric page)
WARPRIEST_MARTIAL = ("Paladin", "Blackguard", "Liberator", "Harbinger", "Ranger", "Barbarian", "Knight",
                     "Divine Champion", "Fighter")
# Wizard 21+: +3 CL, scaling down to 0 at Wizard 30 (Wizard page table: the CL stops at 30)
WIZARD_EPIC = {21: 3, 22: 3, 23: 3, 24: 3, 25: 3, 26: 3, 27: 3, 28: 2, 29: 1, 30: 0}

# highest spell level by class level (Wizard-like, Sorcerer-like, Bard-like, half casters); others unknown
SPELL_LEVEL = {"Wizard": lambda n: min(9, (n + 1) // 2), "Cleric": lambda n: min(9, (n + 1) // 2),
               "Druid": lambda n: min(9, (n + 1) // 2),
               # Sorcerer / Favored Soul: level 1 spells from class level 1 (wiki tables; n // 2 gave none at 1)
               "Sorcerer": lambda n: max(1, min(9, n // 2)), "Favored Soul": lambda n: max(1, min(9, n // 2)),
               "Bard": lambda n: 0 if n < 2 else min(6, (n + 2) // 3),
               "Ranger": lambda n: max(0, min(4, (n - 1) // 3)),
               # Paladin: 1st at 4, 2nd at 8, 3rd at 11, 4th at 14 (wiki table and the game's CLS_SPGN_PAL; some start
               # with 0 slots, so only the bonus slots from Cha)
               "Paladin": lambda n: sum(n >= x for x in (4, 8, 11, 14)),
               "Harbinger": lambda n: max(0, min(4, (n - 1) // 3)),     # wiki table: 1st at 4 ... 4th at 13
               # Elementalist (wiki table): level 1 spells at 1, 2nd at 4, then one more spell level every 2 levels
               "Elementalist": lambda n: max(1, min(9, n // 2)),
               "Hemomancer": lambda n: max(1, min(9, n // 2)),        # the same table as the Elementalist
               # Shaman (wiki Shaman page, known spells): 1st from level 1, 2nd at 4 ... 9th at 18 (the user agrees)
               "Shaman": lambda n: max(1, min(9, n // 2))}


def _path(feats):
    for p in ("Warpriest", "Seeker", "Evangelist", "Healer", "Cloistered", "Defiler"):
        if f"Path of the {p}" in feats:
            return p
    return None


def _arcane_prestige(c, parts, notes, cls):
    """CL from arcane prestige classes, for an arcane base class `cls`."""
    aa = c.get("Arcane Archer", 0)
    if aa and cls == "Bard":            # the Bard page's table: 1:2, full with more AA than Bard levels (untested)
        v = aa if aa > c.get("Bard", 0) else aa // 2
        parts.append((f"Arcane Archer {aa} " + ("(more AA than Bard levels: full)" if v == aa else "/ 2") + " (untested)", v))
    elif aa and cls in ("Wizard", "Sorcerer", "Spellsword", "Warlock"):
        parts.append((f"Arcane Archer {aa} (full: in game tests; the wiki says half with fewer AA levels)", aa))
    pm = c.get("Pale Master", 0)
    if pm:
        parts.append((f"Pale Master {pm} / 2", pm // 2))
        # wiki Pale Master page: +1 caster level a Pale Master level for necromancy spells; full levels vs dispels
        notes.append(f"Necromancy spells: +{pm - pm // 2} more (Pale Master counts in full); Pale Master levels "
                     "count in full vs dispels too.")
    lm = c.get("Loremaster", 0)
    if lm >= 3:
        parts.append((f"Loremaster {lm} (+1 at 3, 4 and 5)", min(lm, 5) - 2))
    if c.get("Harper Mage"):
        parts.append((f"Harper Mage {c['Harper Mage']} (+1 each level)", c["Harper Mage"]))
    if c.get("Master Harper"):
        parts.append((f"Master Harper {c['Master Harper']} (+1 each level)", c["Master Harper"]))
    hs = c.get("Harper Scout", 0)
    if hs:
        parts.append((f"Harper Scout {hs} (+1 at 1, 3, 5)", sum(1 for x in (1, 3, 5) if hs >= x)))
    zn = c.get("Zhentarim Naug-adar", 0)
    if zn:      # wiki Zhentarim page: +1 arcane caster level every level
        parts.append((f"Zhentarim Naug-adar {zn} (+1 each level)", zn))
    if c.get("Harper Paragon"):
        notes.append("Harper Paragon levels may add caster levels too; not worked out yet.")


def caster_level(cls, classes, feats):
    """(CL, [(why, amount)], [notes]) for spells cast from `cls`'s spellbook."""
    c, n = classes, classes.get(cls, 0)
    if not n:
        return 0, [], []
    parts, notes = [(f"{cls} {n}", n)], []
    if cls == "Cleric":
        path = _path(feats)
        if path == "Warpriest":
            eff = n + c.get("Favored Soul", 0)
            total = sum(c.values())
            if eff * 2 > total:
                for k in WARPRIEST_MARTIAL:
                    if c.get(k, 0) >= 2:
                        parts.append((f"{k} {c[k]} / 2 (Warpriest)", c[k] // 2))
                if n >= 3:
                    parts.append(("Warpriest, majority of Cleric levels", 1))
            else:
                notes.append("Warpriest without a majority of Cleric levels: no martial class CL.")
        elif path == "Seeker":
            if n >= 21:
                parts.append(("Seeker, Cleric 21+", 3))
            if c.get("Rogue"):
                parts.append((f"Rogue {c['Rogue']} x 3/4 (Seeker)", c["Rogue"] * 3 // 4))
        elif path == "Evangelist":
            if c.get("Bard"):
                parts.append((f"Bard {c['Bard']} / 2 (Evangelist)", c["Bard"] // 2))
            if c.get("Dirgesinger"):       # Dirgesinger page: +1 caster level per level, as for Bard (untested)
                parts.append((f"Dirgesinger {c['Dirgesinger']} (Evangelist)", c["Dirgesinger"]))
        hp = c.get("Harper Priest", 0)
        if hp:
            parts.append((f"Harper Priest {hp} (+1 each level)", hp))
        fs = c.get("Zhentarim Fear Speaker", 0)
        if fs:      # wiki Zhentarim page: +1 divine caster level every level
            parts.append((f"Zhentarim Fear Speaker {fs} (+1 each level)", fs))
    elif cls == "Favored Soul":
        if c.get("Cleric"):
            parts.append((f"Cleric {c['Cleric']} x 2/3", c["Cleric"] * 2 // 3))
    elif cls == "Bard":
        if c.get("Dirgesinger"):
            parts.append((f"Dirgesinger {c['Dirgesinger']} (full)", c["Dirgesinger"]))
        if c.get("Cleric") and _path(feats) == "Evangelist":
            parts.append((f"Cleric {c['Cleric']} / 2 (Evangelist)", c["Cleric"] // 2))
        if c.get("Assassin") and c.get("Dirgesinger"):   # Bard synergy table: Assassin 1:2 with Dirgesinger
            parts.append((f"Assassin {c['Assassin']} / 2 (with Dirgesinger)", c["Assassin"] // 2))
        dd = c.get("Dragon Disciple", 0)
        if dd and n >= dd + 4:
            parts.append((f"Dragon Disciple {dd} / 2 (needs 4 more Bard levels)", dd // 2))
        _arcane_prestige(c, parts, notes, cls)
    elif cls == "Sorcerer":
        if c.get("Dragon Disciple"):
            parts.append((f"Dragon Disciple {c['Dragon Disciple']} / 2", c["Dragon Disciple"] // 2))
        _arcane_prestige(c, parts, notes, cls)
    elif cls == "Wizard":
        if WIZARD_EPIC.get(min(n, 30)):
            parts.append((f"Wizard {n}: epic caster level", WIZARD_EPIC[min(n, 30)]))
        _arcane_prestige(c, parts, notes, cls)
    elif cls in ARCANE:
        _arcane_prestige(c, parts, notes, cls)
    if cls in ("Wizard", "Sorcerer") and "Path: Shadow Mage" in feats:
        notes.append("Shadow Mage: +2 caster level and DC for Illusion, Enchantment and Necromancy; Evocation -6 caster "
                     "level and DC (not Darkness / shadow spells); Transmutation -6 DC; no wild magic.")
    # wiki Arcane Flux page: scripted (not a feat in the files) for Wizard / Sorcerer / Spellsword 1; the next hostile
    # spell (not dispels / breaches) from that spellbook costs no slot; -cooldown shows it
    # user (2026-11-27, from play): the at-will Greater Spell Focus spells (inficasting) trigger it too
    flux = {"Wizard": "a cantrip or an inficast spell: 10% (15% for a Generalist, 5% for a Wild Mage)",
            "Sorcerer": "a cantrip or an inficast spell: 10%",
            "Spellsword": "Elemental Strike 10%, a critical one or Maelstrom 20% (internal cooldown)"}.get(cls)
    if flux:
        notes.append(f"Arcane Flux: {flux} chance; the next hostile spell (not dispels / breaches) is refunded.")
    if cls in ("Wizard", "Sorcerer", "Spellsword"):
        infi = {"Abjuration": "Endure Elements", "Conjuration": "Melf's Acid Arrow", "Divination": "See Invisibility",
                "Enchantment": "Blindness/Deafness", "Evocation": "Magic Missile", "Illusion": "Color Spray",
                "Necromancy": "Ray of Enfeeblement", "Transmutation": "Burning Hands"}
        got = [v for k, v in infi.items() if f"Greater Spell Focus ({k})" in feats]
        if got:
            notes.append("Inficasting (Greater Spell Focus): " + ", ".join(got) + " at will.")
    sd = c.get("Shadowdancer", 0)
    if sd and cls in ("Wizard", "Sorcerer", "Bard", "Spellsword"):
        main = max(("Wizard", "Sorcerer", "Bard", "Spellsword"), key=lambda k: c.get(k, 0))
        if "Shadow Magic" in feats and cls == main:
            # wiki Shadowdancer page: with Shadow Magic, Shadowdancer levels count toward the primary caster level
            # (no new spell slots or spells known)
            parts.append((f"Shadowdancer {sd} (Shadow Magic)", sd))
        elif "Shadow Magic" not in feats:
            notes.append("Shadowdancer levels add caster levels only with the Shadow Magic feat.")
    zo = c.get("Zhentarim Operative", 0)
    if zo:      # wiki: +1 to every caster class at 1, 3, 5; for Bards 1:1 instead (song level too)
        if cls == "Bard":
            parts.append((f"Zhentarim Operative {zo} (1:1 for Bards)", zo))
        else:
            parts.append((f"Zhentarim Operative {zo} (+1 at 1, 3, 5)", sum(1 for x in (1, 3, 5) if zo >= x)))
    if cls in DIVINE and cls != "Cleric" and c.get("Zhentarim Fear Speaker"):
        parts.append((f"Zhentarim Fear Speaker {c['Zhentarim Fear Speaker']} (+1 each level)", c["Zhentarim Fear Speaker"]))
    if cls in DIVINE and cls != "Cleric" and c.get("Harper Priest"):
        parts.append((f"Harper Priest {c['Harper Priest']} (+1 each level)", c["Harper Priest"]))
    if cls == "Shaman" and len(c) > 1:
        # wiki Shaman page: with Shaman levels the majority, every other class adds its first 2 levels, then 1 per 3 of
        # all their levels past 2 together (23 Shaman / 3 Barbarian / 4 Ranger = 28; 20 / 6 Fighter / 4 Monk = 26)
        if 2 * n > sum(c.values()):
            others = {k: v for k, v in c.items() if k != "Shaman"}
            for k, v in others.items():
                parts.append((f"{k} {v} (first 2 levels, Shaman majority)", min(2, v)))
            past = sum(max(0, v - 2) for v in others.values())
            if past // 3:
                parts.append((f"other levels past 2: {past} / 3", past // 3))
            notes.append("Bard and Ranger levels add 1/3 to caster level vs dispels (Shaman majority).")
        else:
            notes.append("Shaman levels aren't the majority: other classes add no caster levels.")
    sp = next((v for f, v in (("Epic Spell Penetration", 6), ("Greater Spell Penetration", 4), ("Spell Penetration", 2))
               if f in feats), 0)
    if sp:                                       # the game's feat text
        notes.append(f"+{sp} caster level against spell resistance (Spell Penetration feats).")
    total = sum(v for _, v in parts)
    if total > CL_CAP:
        parts.append((f"Cap {CL_CAP}", CL_CAP - total))
        total = CL_CAP
    return total, parts, notes


def all_caster_levels(classes, feats):
    """{class: (CL, parts, notes)} for each casting class the build has."""
    return {k: caster_level(k, classes, feats) for k in classes if k in CASTERS}


# ------------------------------------------------------------------ Bard Song and Curse Song
def _ratio(n, a, b):
    return n * a // b


def song_level(classes, feats, curse=False):
    """(level, [(why, amount)], notes) - the effective Bard Song / Curse Song level before any song's own bonus
    class. From the Bard page's synergy table, checked in game (Pale Master and Dirgesinger 1:2 for Bard Song,
    Dirgesinger 1:1 for Curse Song, Evangelist 2:3 rounded down)."""
    c = classes
    bard = c.get("Bard", 0)
    parts, notes = [], []
    if bard:
        parts.append((f"Bard {bard}", bard))
    dg = c.get("Dirgesinger", 0)
    if dg:
        parts.append((f"Dirgesinger {dg}" + (" (full)" if curse else " / 2"), dg if curse else dg // 2))
    if c.get("Cleric") and _path(feats) == "Evangelist":
        parts.append((f"Cleric {c['Cleric']} x 2/3 (Evangelist)", _ratio(c["Cleric"], 2, 3)))
    if c.get("Pale Master"):
        parts.append((f"Pale Master {c['Pale Master']} / 2", c["Pale Master"] // 2))
    for k in ("Master Harper", "Zhentarim Operative"):
        if c.get(k):
            parts.append((f"{k} {c[k]}", c[k]))
    for k in ("Harper Paragon", "Zhentarim Enforcer"):
        if c.get(k):
            parts.append((f"{k} {c[k]} / 5", c[k] // 5))
    if c.get("Shaman"):
        parts.append((f"Shaman {c['Shaman']} / 3", c["Shaman"] // 3))
    for k in ("Arcane Archer", "Dragon Disciple"):
        x = c.get(k, 0)
        if x:
            if curse:
                d = 2
            else:
                d = 2 if bard > x else 3 if bard == x else 4
            parts.append((f"{k} {x} / {d}", x // d))
    lm = c.get("Loremaster", 0)
    if lm >= 4:
        parts.append((f"Loremaster {lm}", 1 if lm == 4 else 2))
    if c.get("Assassin") and dg:
        parts.append((f"Assassin {c['Assassin']} x 2/3 (with Dirgesinger)", _ratio(c["Assassin"], 2, 3)))
    if c.get("Warlock"):
        if "Greater Eldritch Euphony" in feats:
            parts.append((f"Warlock {c['Warlock']} x 2/3 (Greater Eldritch Euphony)", _ratio(c["Warlock"], 2, 3)))
        elif "Eldritch Euphony" in feats:
            parts.append((f"Warlock {c['Warlock']} / 3 (Eldritch Euphony)", c["Warlock"] // 3))
    if curse and c.get("Harbinger") and "Herald of the Grave" in feats:
        parts.append((f"Harbinger {c['Harbinger']} x 2/3 (Herald of the Grave)", _ratio(c["Harbinger"], 2, 3)))
    if not curse:
        for f in ("Unremitting Cadence I", "Unremitting Cadence II"):
            if f in feats:
                parts.append((f, 3))
    total = sum(v for _, v in parts)
    if total > 30:
        parts.append(("Cap 30", 30 - total))
        total = 30
    return total, parts, notes


# songs that also count one class's levels 1:1, up to the song's own level (Bard page "Synergy Bonus"; checked in
# game for Draconic Dirge / Fighter and Sentinel's Song / Knight)
SONG_CLASS = {"Pilfering Poem": "Rogue", "Sea Shanty": "Swashbuckler", "Draconic Dirge": "Fighter",
              "Frostbound Round": "Barbarian", "Sentinel's Song": "Knight", "Traveler's Tune": "Ranger",
              "Purser's Piece": "Loremaster", "Deceptive Ditty": "Shadowdancer", "Miner's Melody": "Earthkin Defender",
              "Ranger's Round": "Ranger"}
CURSE_CLASS = {"Venomous Verse": "Assassin", "Trapper's Tune": "Ranger"}


def song_with_bonus(song, classes, feats, curse=False):
    """(level, parts) for one song: the effective level plus its own class, at most doubling it, at most 30."""
    base, parts, _ = song_level(classes, feats, curse)
    k = (CURSE_CLASS if curse else SONG_CLASS).get(song)
    if base and k and classes.get(k):
        bonus = min(classes[k], base, 30 - base)
        if bonus:
            parts = parts + [(f"{k} {classes[k]} for {song} (at most the song level)", bonus)]
            base += bonus
    return base, parts


HEAVY_SONG = "Heavy armour or a tower shield"


def armour_song_level(level, gear):
    """The Bard Song level in this gear: 3 lower in heavy armour and / or with a tower shield (wiki Bard page, "General
    Song Customizations"; Sythoril's level 6 in game fits, user 2026-12-24, but his Perform allows only 6 anyway). The page says Bard Song only, so Curse Song keeps its
    level. Not known: whether it can go below 1 (kept at 1 here)."""
    if level < 1 or gear is None:
        return level
    heavy = gear.worn("Armour") and (gear.armour_base() or 0) >= 6
    return max(1, level - 3) if heavy or gear.shield() == "Tower Shield" else level


def song_charges(classes, feats, curse=False):
    """(uses, [(why, amount)]) - Bard Song / Curse Song uses, from the Bard page's synergy table: each class's
    levels at its ratio, added up with the fractions and rounded down once at the end; at least 3, Extra Music
    +4. In game: Bard 20 / Pale Master 10 has 18 and 18; Bard 8 / Dirgesinger 10 / Assassin 12 has 14 and 18
    (14.67 and 18.00 - rounding each class down would give 17 Curse Song uses)."""
    from fractions import Fraction
    c = classes
    parts, exact = [], []

    def add(k, a, b, why=""):
        x = c.get(k, 0)
        if x:
            v = Fraction(x * a, b)
            exact.append(v)
            parts.append((f"{k} {x}" + (f" x {a}/{b}" if a > 1 else f" / {b}" if b > 1 else "") + why,
                          int(v) if v.denominator == 1 else round(float(v), 2)))
    add("Bard", 2, 3)
    add("Dirgesinger", 2 if curse else 1, 3)
    if _path(feats) == "Evangelist":
        add("Cleric", 1, 3, " (Evangelist)")
    for k in ("Arcane Archer", "Dragon Disciple", "Pale Master"):
        add(k, 1, 2)
    for k in ("Master Harper", "Zhentarim Operative"):
        add(k, 2, 3)
    for k in ("Harper Paragon", "Zhentarim Enforcer"):
        add(k, 1, 5)
    add("Shaman", 1, 3)
    if c.get("Dirgesinger"):
        add("Assassin", 1, 2, " (with Dirgesinger)")
    if "Greater Eldritch Euphony" in feats or "Eldritch Euphony" in feats:
        # the wiki's Bard Song column says "+1:2/+1:3": 1:2 with Greater Eldritch Euphony (user confirmed)
        add("Warlock", 1, 2 if curse or "Greater Eldritch Euphony" in feats else 3, " (Eldritch Euphony)")
    lm = c.get("Loremaster", 0)
    if lm >= 4:
        parts.append((f"Loremaster {lm}", 1 if lm == 4 else 2))
        exact.append(Fraction(1 if lm == 4 else 2))
    total = int(sum(exact))
    if total < 3:
        parts.append(("At least 3", 3 - total))
        total = 3
    if "Extra Music" in feats:
        parts.append(("Extra Music", 4))
        total += 4
    return total, parts


COOLDOWN_FEATS = ("Extra Music", "Skill Focus (Perform)", "Artist")


def song_cooldown(level, feats, curse=False, classes=None):
    """Seconds to get one song use back (Bard page "Song Cooldown"): 7.5 minutes, -15 s at effective song level
    5, 10, 15, 20, 25 and 28, -3 minutes with Extra Music, Skill Focus (Perform) or Artist (one counts), Curse
    Song 1 minute faster. The wiki's examples: Bard 30 6 min / 5 min; level 25 with a feat 3:15 / 2:15."""
    s = 450 - 15 * sum(1 for x in (5, 10, 15, 20, 25, 28) if level >= x)
    if any(f in feats for f in COOLDOWN_FEATS):
        s -= 180
    s -= 60 if curse else 0
    dg = (classes or {}).get("Dirgesinger", 0)
    if curse and dg:       # Dirgesinger page: -1 round per Dirgesinger level, -1 more per level after Nocturne
        s -= 6 * dg + 6 * max(0, dg - 5)      # Crescendo (5). In game (user): Bard 20 / DG 10 with SF Perform 30 s
    return max(0, s)


def mins(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m} min" + (f" {s} s" if s else "")


def lich_lyrics_dc(curse_level, cha_mod, perform):
    """Lich Lyrics' save DC (Bard page): half the effective level + half the Cha modifier + a fifth of Perform."""
    return curse_level // 2 + cha_mod // 2 + perform // 5


def song_rounds(level, feats):
    """Song length in rounds: 10 + 1 per level above 10; Lingering Song +5 to the base; Lasting Inspiration x10
    and then the level adds nothing (tests: 20 and 25 rounds; 10 minutes with Lasting Inspiration)."""
    base = 10 + (5 if "Lingering Song" in feats else 0)
    if "Lasting Inspiration" in feats:
        return base * 10
    return base + max(0, level - 10)


# ------------------------------------------------------------------ Arcane Archer's Arcane Quiver
def arcane_quiver(classes):
    """(level, parts) - Arcane Archer levels plus part of the arcane casting class (wiki table): Spellsword,
    Warlock, Bard 1/2; Wizard, Sorcerer 1/2 with fewer AA levels, full with as many or more (as the wiki says;
    not tested - the same page's caster level rule turned out wrong)."""
    aa = classes.get("Arcane Archer", 0)
    if not aa:
        return 0, []
    parts = [(f"Arcane Archer {aa}", aa)]
    best = None
    for k in ("Wizard", "Sorcerer", "Spellsword", "Warlock", "Bard"):
        n = classes.get(k, 0)
        if not n:
            continue
        v = n if k in ("Wizard", "Sorcerer") and aa >= n else n // 2
        if best is None or v > best[1]:
            best = (f"{k} {n}" + (" (full: as many AA levels)" if v == n else " / 2"), v)
    if best:
        parts.append(best)
    return sum(v for _, v in parts), parts


def arrows(aq, hard_mods):
    """What the special arrows do at Arcane Quiver level `aq` (wiki table)."""
    out = []
    if aq >= 2:
        dc = 10 + aq + max(hard_mods.get("Dex", 0), hard_mods.get("Int", 0))
        out.append(f"Imbue Arrow: {10 + max(0, aq - 10) // 2}d6 fire (or your element's) in an area, Reflex DC {dc}")
    if aq >= 4:
        out.append(f"Death Arrow: +{aq}d6 entropy (can't crit)")
    if aq >= 6:
        out.append(f"Sentry Arrow: {max(1, aq // 9)} arrow(s) a volley, 3 volleys a round")
    if aq >= 8:
        out.append(f"Seeker Arrow: {max(1, aq // 5)} arrow(s) that always hit (no crits)")
    if aq >= 10:
        out.append(f"Hail Arrow: {aq} arrows, up to {max(1, aq // 5)} on one target")
    return out


# ------------------------------------------------------------------ highest spell level
def slot_bonus(cls, classes):
    """Extra spell slot levels prestige classes give a PREPARED arcane caster (Wizard): Arcane Archer at AA 1 and
    every 3 levels (AA / 3 rounded up; the wiki's 11 Wizard / 19 AA = 18th-level slots); not spontaneous casters. The
    Spellsword prepares its spells too (the game's classes table)."""
    if cls not in ("Wizard", "Spellsword"):
        return 0
    aa = classes.get("Arcane Archer", 0)
    return -(-aa // 3) if aa else 0


def spell_levels(classes, abilities):
    """[(class, by_class_level, ability, score, highest castable)] for classes with a known spell table."""
    out = []
    for k, n in classes.items():
        f = SPELL_LEVEL.get(k)
        if not f:
            continue
        a = CASTERS[k]
        by_level = f(n + slot_bonus(k, classes))
        by_score = max(-1, min(9, abilities.get(a, 10) - 10))
        out.append((k, by_level, a, abilities.get(a, 10), min(by_level, by_score)))
    return out
