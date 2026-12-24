"""Arelith's Bard Songs: what each gives you at an effective song level (1-30).

Read 2026-11-24 from the Bard page's song tables on the wiki (wiki.nwnarelith.com/Bard, with the merged
cells expanded so each value is tied to its levels). A scale is "levels:value" runs, e.g. "1-9:1;10-27:2;28-30:3".
"esf" is what Epic Skill Focus: Perform adds. Checked in game (data/wiki/synergy_notes.md): the baseline at
15/20/25/30, Classic Chorus, Draconic Dirge at 30, Sea Shanty and Selfish Solo at 25, Sentinel's Song at 30.
Curse Songs debuff enemies, so they aren't buffs here; their tables are kept for the Numbers notes.
"""

# Perform needed for each effective song level (2 per level to 24, then 60, 62 ... 70)
def perform_needed(level):
    return 2 * level if level <= 24 else 60 + 2 * (level - 25)


def level_for_perform(level, perform):
    """The song level your Perform allows (the wiki: 'the Perform requirement must still be met')."""
    while level > 0 and perform_needed(level) > perform:
        level -= 1
    return level


def at(scale, level):
    """The value of a "1-9:1;10-27:2" scale at `level` (None when it's '-' or 'N/A')."""
    for part in scale.split(";"):
        span, _, val = part.partition(":")
        lo, _, hi = span.partition("-")
        if int(lo) <= level <= int(hi or lo):
            return None if val.strip() in ("-", "N/A", "") else val.strip()
    return None


def num(v):
    try:
        return int(str(v).replace("+", "").replace("%", ""))
    except (TypeError, ValueError):
        return 0


# the baseline every Bard Song gives (Bardic Rhythm)
BASELINE = {"AB": "1-9:1;10-27:2;28-30:3", "Bludgeoning": "1-19:1;20-30:2", "Saves": "1-19:1;20-30:2",
            "Dodge": "1-4:0;5-9:1;10-14:2;15-24:3;25-27:4;28-30:5", "Skills": "1-5:0;6-11:1;12-17:2;18-23:3;24-28:4;29-30:5"}

S3 = "1-2:0;3-5:1;6-8:2;9-11:3;12-14:4;15-17:5;18-20:6;21-23:7;24-26:8;27-29:9;30:10"   # common skill scale
S4 = "1-3:0;4-7:1;8-11:2;12-15:3;16-19:4;20-23:5;24-27:6;28-30:7"
VS_AC = "1-13:1;14-20:2;21-27:3;28-30:4"
VS_AB = "1-9:2;10-13:3;14-20:4;21-27:5;28-30:7"

# song: list of (kind, what, scale) - kinds: dodge, ac_vs, ab, ab_vs, dmg, dmg_vs, saves, save_vs, skill, regen,
# speed, conceal, sr, resist, dr, immune, effect; plus "esf" (Epic Skill Focus: Perform) and "class" (synergy)
SONGS = {
    "Classic Chorus": {"class": None, "esf": [("save_vs", "Mind", "1-30:2"), ("save_vs", "Death", "1-30:2")],
                       "fx": [("dmg", "Bludgeoning", "1-30:1"), ("saves", "", "1-30:1")]},
    "Pilfering Poem": {"class": "Rogue", "esf": [("effect", "Casts Knock and Find Traps", "")],
                       "fx": [("save_vs", "Traps", S4),
                              ("skill", "Open Lock,Disable Trap,Sleight-of-hand,Listen,Search,Hide,Move Silently", S4),
                              ("ac_vs", "Lawful", S4)]},
    "Sea Shanty": {"class": "Swashbuckler", "esf": [("effect", "Breathe underwater", "")],
                   "fx": [("skill", "Sail", "1-2:0;3-5:1;6-9:2;10-11:3;12-14:4;15-17:5;18-20:6;21-23:7;24-26:8;27-28:9;29-30:10"),
                          ("save_vs", "Electricity", "1-30:4"), ("dmg", "Cold", "1-30:2"),
                          ("effect", "+1 dodge AC if drunk", "")]},
    "Draconic Dirge": {"class": "Fighter", "esf": [("effect", "Fear immunity", "")],
                       "fx": [("ac_vs", "Dragon", VS_AC), ("ab_vs", "Dragon", VS_AB), ("dmg_vs", "Divine vs Dragon", VS_AC),
                              ("immune", "Fire,Acid,Cold,Electrical", "1-19:5;20-27:10;28-30:15"),
                              ("save_vs", "Fear", "1-30:4")]},
    "Healing Hymn": {"class": None, "esf": [("effect", "Immunity to poison and disease", "")],
                     "fx": [("skill", "Heal", "1-2:0;3-5:1;6-8:2;9-11:3;12-14:4;15-17:5;18-20:6;21-23:7;24-26:8;27-29:9;30:10"),
                            ("regen", "", "1-4:1;5-9:2;10-14:3;15-19:4;20-24:5;25-29:6;30:7"),
                            ("save_vs", "Poison", "1-30:5"), ("fort", "", "1-30:2")]},
    "Frostbound Round": {"class": "Barbarian", "esf": [("effect", "Immunity to Ice Storm", "")],
                         "fx": [("ac_vs", "Animal", "1-30:2"), ("ac_vs", "Giant", "1-30:2"), ("save_vs", "Cold", "1-30:5"),
                                ("resist", "Cold", "1-30:15"), ("dmg", "Piercing", "1-30:1"),
                                ("effect", "Immunity to Cone of Cold", "")]},
    "Sentinel's Song": {"class": "Knight", "esf": [("effect", "See Invisibility", "")],
                        "fx": [("dr", "", "1-5:-;6-11:1/+1;12-17:2/+2;18-23:3/+3;24-29:4/+4;30:5/+5"),
                               ("skill", "Spot,Listen", S3), ("effect", "Ultravision", "")]},
    "Slime's Serenade": {"class": None, "esf": [("resist", "Acid", "1-30:15")],
                         "fx": [("ac_vs", "Ooze", "1-30:2"), ("save_vs", "Acid", "1-30:5"), ("dmg", "Acid", "1-30:2"),
                                ("immune", "Acid", "1-30:20")]},
    "Masking Melody": {"class": None, "esf": [],
                       "fx": [("skill", "Perform,Bluff", S3), ("save_vs", "Mind", "1-4:0;5-9:1;10-14:2;15-19:3;20-24:4;25-29:5;30:6")]},
    "Selfish Solo": {"class": None, "esf": [("skill", "Search", S3)],
                     # in game at 25 the song's AB didn't add to the baseline's (AB +2 shown, not +3): max, not sum
                     "fx": [("dodge", "", "1-24:1;25-30:2"), ("ab_max", "", "1-9:0;10-27:1;28-30:2"),
                            ("regen", "", "1-6:1;7-13:2;14-20:3;21-27:4;28-30:5"), ("dmg", "Slashing", "1-19:1;20-27:2;28-30:3"),
                            ("saves", "", "1-30:1"), ("speed", "", "1-30:10"),
                            ("effect", "Bard 28+: +5 slashing instead, +1 attack per round", "")]},
    "Traveler's Tune": {"class": "Ranger", "esf": [("skill", "Ride", "1:0;2-3:1;4-5:2;6-7:3;8-9:4;10-11:5;12-13:6;14-15:7;16-17:8;18-19:9;20-21:10;22-23:11;24-25:12;26-27:13;28-29:14;30:15")],
                        "fx": [("speed", "", ";".join(f"{l}:{20 + l}" for l in range(1, 31))),
                               ("skill", "Climb", "1:0;2-3:1;4-5:2;6-7:3;8-9:4;10-11:5;12-13:6;14-15:7;16-17:8;18-19:9;20-21:10;22-23:11;24-25:12;26-27:13;28-29:14;30:15"),
                               ("effect", "+10 with a rope", "")]},
    "Purser's Piece": {"class": "Loremaster", "esf": [("effect", "Count 15 levels lower for Sleight of Hand", "")],
                       "fx": [("skill", "Appraise,Lore", S3), ("effect", "+1 Appraise per Int modifier", "")]},
    "Arcane Anthem": {"class": None, "esf": [("effect", "Nullifies Faerzress and Wild Magic", "")],
                      "fx": [("skill", "Spellcraft,Concentration", S3), ("skill", "Use Magic Device", S4),
                             ("saves", "", "1-30:1"), ("sr", "", "1-30:18")]},
    "Deceptive Ditty": {"class": "Shadowdancer", "esf": [("effect", "Use of Shadow Doors", "")],
                        "fx": [("conceal", "", ";".join(f"{l}:{l}" for l in range(1, 31))), ("skill", "Hide,Move Silently,Use Traps", S3),
                               ("dodge", "", "1-30:1")]},
    "Lunar Lullaby": {"class": None, "esf": [("save_vs", "Mind", "1-30:5")],
                      "fx": [("ac_vs", "Shapechanger", VS_AC), ("ab_vs", "Shapechanger", VS_AB), ("ac_vs", "Evil", "1-30:1"),
                             ("effect", "Immunity to lycanthropy", "")]},
    "Miner's Melody": {"class": "Earthkin Defender", "esf": [("effect", "Better mining / woodcutting yield", "")],
                       "fx": [("ac_vs", "Elemental", VS_AC), ("skill", "Concentration", S4),
                              ("dr", "", "1-2:-;3-5:1/+4;6-8:2/+4;9-11:3/+4;12-14:4/+4;15-17:5/+4;18-20:6/+4;21-23:7/+4;24-26:8/+4;27-29:9/+4;30:10/+4")]},
    "Ranger's Round": {"class": "Ranger", "esf": [("effect", "Same AC/AB vs Magical Beasts", "")],
                       "fx": [("effect", "Wilderness move speed", ""), ("ac_vs", "Beast/Animal", "1-6:0;7-14:1;15-20:2;21-27:3;28-30:4"),
                              ("ab_vs", "Beast/Animal", "1-9:2;10-14:3;15-20:4;21-27:5;28-30:7"),
                              ("skill", "Animal Empathy", S4), ("dmg", "Piercing", "1-30:1")]},
    "Blacksmith's Ballad": {"class": None, "esf": [("save_vs", "Fire", "1-30:5")],
                            "fx": [("ac_vs", "Construct", "1-5:0;6-11:1;12-17:2;18-23:3;24-29:4;30:5"), ("dmg", "Fire", "1-30:2"),
                                   ("resist", "Fire", "1-30:15"), ("effect", "Immunity to Fireball and Combust", "")]},
}


# Song of the Heart: "one dynamic tier" more - the table's SOTH column, checked against the wiki's Song of the
# Heart page (2026-11-25) and in game. Every number in a song gets +1 except
# these (the column shows "-"), and these steps differ. ESF: Perform rows get it only where listed in SOTH_ESF.
SOTH_BASELINE = {"AB": 1, "Bludgeoning": 1, "Saves": 1, "Dodge": 1, "Skills": 1}
SOTH_NONE = {"Classic Chorus": {("dmg", "Bludgeoning"), ("saves", "")},
             "Pilfering Poem": {("save_vs", "Traps")},
             "Draconic Dirge": {("save_vs", "Fear")},
             "Frostbound Round": {("resist", "Cold")},
             "Selfish Solo": {"*"},
             "Arcane Anthem": {("saves", "")},
             "Deceptive Ditty": {("dodge", "")},
             "Ranger's Round": {("skill", "Animal Empathy")}}
SOTH_STEP = {"immune": 5, "conceal": 5, "speed": 5}
SOTH_ESF = {"Selfish Solo": {("skill", "Search")}, "Lunar Lullaby": {("save_vs", "Mind")},
            "Blacksmith's Ballad": {("save_vs", "Fire")}, "Slime's Serenade": {("resist", "Acid")}}
# rows that are only there with Song of the Heart (the normal column says N/A)
SOTH_EXTRA = {"Classic Chorus": [("save_vs", "Mind", "1-30:1"), ("save_vs", "Death", "1-30:1")],
              "Frostbound Round": [("dmg", "Cold", "1-30:1")],
              "Ranger's Round": [("effect", "Song of the Heart: +10% wilderness move speed", "")]}
# Song of the Heart notes that need ESF: Perform (wiki Song of the Heart page)
SOTH_ESF_NOTES = {"Ranger's Round": "Song of the Heart: +1 more AB and AC vs Magical Beasts"}


def _soth(song, kind, what, esf):
    if esf:
        return 1 if (kind, what) in SOTH_ESF.get(song, ()) else 0
    none = SOTH_NONE.get(song, set())
    if "*" in none or (kind, what) in none or kind == "effect":
        return 0
    return SOTH_STEP.get(kind, 1)


def _soak(v):
    """'3/+4' -> '4/+4' (Song of the Heart's '+1 Soak')."""
    a, _, b = str(v).partition("/")
    return f"{num(a) + 1}/{b}" if b else v


def skill_bonus(n, ranks, pc_level):
    """What a song's own skill bonus of `n` gives with these hard ranks: n x ranks / (character level + 3), rounded
    down, and never more than the ranks (wiki Bard page, "Specific Songs Bonuses": +7 with 5 ranks at 30 gives 1).
    In game no ranks gave +0. The Bardic Rhythm's "all skills" isn't scaled (PGCC: "+5 Universal")."""
    return min(n, n * ranks // (pc_level + 3), ranks)


def apply(it, song, level, feats, skill_names, ranks, pc_level=30):
    """Fill buff item `it` with `song` at `level`. `ranks`: {skill: hard ranks}, for the song's own skill bonuses."""
    data = SONGS[song]
    soth = "Song of the Heart" in feats
    b = {k: num(at(v, level)) + (SOTH_BASELINE[k] if soth else 0) for k, v in BASELINE.items()}
    ab = b["AB"]
    if b["Dodge"]:
        it.ac.append(("dodge", b["Dodge"]))
    for s in skill_names:
        if b["Skills"]:
            it.skills[s] = it.skills.get(s, 0) + b["Skills"]
    saves = b["Saves"]
    dmg = {"Bludgeoning": b["Bludgeoning"]}
    esf = "Epic Skill Focus (Perform)" in feats
    fx = [(k, w, sc, False) for k, w, sc in data["fx"]] + ([(k, w, sc, True) for k, w, sc in data["esf"]] if esf else []) \
        + ([(k, w, sc, False) for k, w, sc in SOTH_EXTRA.get(song, [])] if soth else [])         + ([("effect", SOTH_ESF_NOTES[song], "", False)] if soth and esf and song in SOTH_ESF_NOTES else [])
    for kind, what, scale, from_esf in fx:
        v = at(scale, level) if scale else None
        n = num(v)
        if soth and (kind, what) not in [(k, w) for k, w, _ in SOTH_EXTRA.get(song, [])]:
            up = _soth(song, kind, what, from_esf)
            if up and kind == "dr":
                v = _soak(v) if v else v
            elif up:
                n += up
        if kind == "dodge" and n:
            it.ac.append(("dodge", n))
        elif kind == "ac_vs" and n:
            it.ac_vs.append((what, "dodge", n))
        elif kind == "ab_max":
            ab = max(ab, n)
        elif kind == "ab_vs" and n:
            it.vs.append(f"Attack +{n} vs {what}")
        elif kind == "dmg" and n:
            dmg[what] = dmg.get(what, 0) + n
        elif kind == "dmg_vs" and n:
            it.vs.append(f"{n} {what}")
        elif kind == "saves":
            saves += n
        elif kind == "fort" and n:
            it.saves["Fort"] += n
        elif kind == "save_vs" and n:
            it.saves_vs.append(f"+{n} vs {what}")
        elif kind == "skill" and n:
            for s in what.split(","):
                have = ranks.get(s, 0)
                got = skill_bonus(n, have, pc_level)
                if got:
                    it.skills[s] = it.skills.get(s, 0) + got
                if got < n:
                    it.notes.append(f"{s} +{got} of +{n}: it grows with your ranks ({have} of {pc_level + 3})")
        elif kind == "regen" and n:
            it.regen = max(it.regen, n)
        elif kind == "speed" and n:
            it.notes.append(f"+{n}% movement speed")
        elif kind == "conceal" and n:
            it.concealment = max(it.concealment, n)
        elif kind == "sr" and n:
            it.sr = max(it.sr, n)
        elif kind == "resist" and n:
            for e in what.split(","):
                it.resist.append(f"{e} {n}/-")
        elif kind == "dr" and v:
            it.dr.append(v)
        elif kind == "immune" and n:
            for e in what.split(","):
                it.immunities.append(f"{e} {n}%")
        elif kind == "effect":
            it.notes.append(what)
    it.ab_bonus = ab
    me = sum(1 for r in ("I", "II", "III") if f"Macabre Eulogy {r}" in feats)
    if me:                  # Dirgesinger 3 / 6 / 9: +1 each to AC and AB vs undead, saves vs fear and death
        it.ac_vs.append(("Undead", "dodge", me))
        it.vs.append(f"Attack +{me} vs Undead (Macabre Eulogy)")
        it.saves_vs += [f"+{me} vs Fear (Macabre Eulogy)", f"+{me} vs Death (Macabre Eulogy)"]
    for k in ("Fort", "Ref", "Will"):
        it.saves[k] += saves
    it.dmg_bonus = [f"{v} {k}" for k, v in dmg.items() if v]
    return it
