"""Arelith's Druid shapes and totems (wiki Druid page, read 2026-11-26).

A shape replaces Str / Dex / Con with its own (item bonuses still add on top), gives dodge AC and its own attack.
PGCC (the user, 2026-12-22): Elder Earth and Air, the three plant shapes and the Bear totem shape at Druid 15 match
in Str / Dex / Con, AC, HP, saves and AB, with Air Elder's AC fixed (+9) and the plant staff's AB added. Their hits are in
SHAPE_HITS. The other elemental shapes are from the wiki (Monolithic Fire and Air's AB were checked earlier).
"""

# Str / Dex / Con and the AC are in Arelith's polymorph.2da (nwsync, read 2026-12-22: STR, DEX, CON, NATURALACBONUS), and
# all of them here match it. The shapes' slams (ar_it_*_slam) are server-side, not in nwsync: their damage comes from
# the PGCC logs (SHAPE_HITS), or the wiki where there's none yet.
# name: (Druid level, Str, Dex, Con, dodge AC, attack, {immunity: %}, {vulnerability: %}, regen, extras)
ELEMENTAL = {
    # PGCC 2026-12-22, Druid 16: AC 20 / 22 / 17 / 27 = 10 + Dex + 5 / 6 / 7 / 8 (the wiki says 11 / 10 / 7 / 12)
    "Fire (Huge)": (16, 24, 20, 16, 5, "2d8 + 4 bludgeoning + 2d8 fire", {"Fire": 100}, {"Cold": 50}, 0, []),
    "Water (Huge)": (16, 24, 22, 19, 6, "2d8 + 3 bludgeoning + 2d6 cold", {"Acid": 50, "Fire": 100}, {"Electrical": 50}, 2, []),
    "Earth (Huge)": (16, 36, 10, 22, 7, "2d10 + 13 bludgeoning", {"Slashing": 5, "Piercing": 5}, {"Sonic": 50}, 0, ["Large"]),
    "Air (Huge)": (16, 19, 28, 19, 8, "2d6 + 4 bludgeoning + 2d6 sonic", {}, {"Cold": 50}, 0, []),
    # PGCC 2026-12-22, Druid 20: Fire AC 25 = 10 + Dex 8 + 7, Water AC 22 = 10 + Dex 6 + 6 (the wiki says 13 and 10).
    # Fire's hits (17 in the logs): Fire 8 to 20, about 14 (not the wiki's 2d2); Physical 1d3 + Str + 4 to 11, about 6.5
    "Fire (Elder)": (20, 28, 26, 26, 7, "fists + Str + about 2d6 bludgeoning + about 2d8 + 4 fire (from the PGCC logs)",
                     {"Fire": 100, "Bludgeoning": 10, "Piercing": 10, "Slashing": 10}, {"Cold": 100}, 0, []),
    "Water (Elder)": (20, 30, 22, 26, 6, "2d8 + 8 bludgeoning + 2d8 cold",
                      {"Acid": 50, "Fire": 100, "Slashing": 10, "Piercing": 10}, {"Electrical": 100}, 3, []),
    "Earth (Elder)": (20, 40, 10, 30, 10, "2d12 + 15 bludgeoning", {"Slashing": 10, "Piercing": 10}, {"Sonic": 100}, 0,
                      ["Large", "DR 5/-", "knockdown immunity"]),
    "Air (Elder)": (20, 26, 38, 22, 9,     # PGCC 2026-12-22: AC 33 = 10 + Dex 14 + 9 (the wiki says 13); Cat's Grace
                                           # gave +2 AC, so Dex isn't capped
                     "2d6 + 8 bludgeoning + 2d6 sonic", {}, {"Cold": 100}, 0, ["Huge"]),
    # Monolithic: pure Druid 28, +3 AB
    "Fire (Monolithic)": (28, 38, 32, 34, 9, "2d8 + 10 bludgeoning + 20 fire",
                          {"Fire": 100, "Bludgeoning": 25, "Piercing": 25, "Slashing": 25}, {"Cold": 100}, 0,
                          ["DR 5/-", "aura of fire"]),
    "Water (Monolithic)": (28, 36, 26, 30, 11, "fists + Str + 2d6 bludgeoning + 15 cold (PGCC; the wiki says 2d10)",
                           {"Acid": 50, "Fire": 100, "Slashing": 25, "Piercing": 25}, {"Electrical": 100}, 4,
                           ["aura: 2d10 cold"]),
    "Earth (Monolithic)": (28, 50, 10, 34, 15, "fists + Str + 2d10 bludgeoning (PGCC; the wiki says 2d12)", {"Slashing": 25, "Piercing": 25}, {"Sonic": 150}, 0,
                           ["knockdown immunity", "damage resistance 10/- bludgeoning, slashing, piercing", "Knockdown feat"]),
    # PGCC logs 2026-12-22 (a Barbarian with DR 7, then an Ancient Dire Bear without): Sonic 2 to 10 (2d6, not the wiki's
    # 2d10); Physical 11 to 20 over fists + Str 8, about 15 (1d10 fits, not the wiki's 2d6). 4 attacks: +42/+37/+32/+27
    "Air (Monolithic)": (28, 26, 48, 26, 10, "fists + Str + about 1d10 bludgeoning + 2d6 sonic (from the PGCC logs)", {"Magical": 10}, {"Cold": 100}, 0,
                         ["aura: DC 14 Will or stunned 1 round"]),      # its Haste: HASTED
}

# Wild Shape's five animals (Arelith's polymorph.2da, read 2026-12-28: STR, DEX, CON, NATURALACBONUS, HPBONUS): from
# Druid 5, and their improved forms from 12 (wiki Druid page). PGCC 2026-12-28, Druid 12: CHECKED match.
# name: ((form, Str, Dex, Con, dodge AC, temporary HP), the same from Druid 12)
ANIMAL = {
    "Bear": (("Brown Bear", 27, 13, 19, 2, 10), ("Dire Brown Bear", 31, 13, 19, 5, 40)),
    "Panther": (("Panther", 16, 15, 19, 4, 10), ("Dire Panther", 25, 15, 17, 8, 30)),
    "Wolf": (("Wolf", 13, 15, 15, 4, 10), ("Dire Wolf", 25, 15, 17, 8, 30)),
    "Boar": (("Boar", 15, 10, 17, 5, 10), ("Dire Boar", 27, 10, 17, 10, 20)),
    "Badger": (("Badger", 8, 17, 15, 5, 10), ("Dire Badger", 14, 17, 19, 10, 20)),
}


# A shape has its own size, whatever your race's: Large is -1 AB and AC, Small +1, Tiny +2, all left off the character sheet.
# Sizes from Arelith's files (polymorph.2da's look, appearance.2da SIZECATEGORY, creaturesize.2da; snapshot 2026-12-26), and the
# logs agree. PGCC 2026-12-28, sheet and log: Dire Bear +19 and +18, hit on 15 with AC 16; Dire Badger +12 and +13, 23 missed AC 23;
# Dire Wolf +16 and +15, AC 20 hit on 19 (18 missed); Dire Panther +16 and Dire Boar +17 in both, AC 20
# (19 missed, 20 hit).
# PGCC 2026-12-22: Shambling Mound +36 / +35, Fungal +40 / +39, Deep Fungal +34 / +33, Huge Earth +25 / +24, Elder Earth +31 / +30;
# no difference for Huge Fire, Water and Air, a Bear totem shape, and Elder Air, which the files call Huge (-2): the log wins.
# Shapes not here are Medium.
SIZE = {"Brown Bear": "Large", "Dire Brown Bear": "Large", "Dire Wolf": "Large", "Badger": "Tiny", "Dire Badger": "Small",
        "Earth (Huge)": "Large", "Earth (Elder)": "Large",
        "Shambling Mound": "Large", "Deep Fungal Shambler": "Large", "Fungal Shambler": "Large"}
SIZE_MOD = {"Tiny": 2, "Small": 1, "Medium": 0, "Large": -1}


CHECKED = ("Dire Brown Bear", "Dire Badger", "Dire Panther", "Dire Wolf", "Dire Boar")


def animal(name, druid):
    return ANIMAL[name][druid >= 12]


# Epic Plant Shape (21, Wis 25): all Large, dodge +20, regen 3, the staff gives +2 soft Str / Dex / Con
PLANT_COMMON = ({"Cold": 50, "Piercing": 25, "Slashing": 25}, {"Bludgeoning": 10, "Fire": 25})
PLANT = {
    "Shambling Mound": (38, 24, 26, "Shambler Slam: 1d6 + Str + 2d10 bludgeoning; the staff's +5 AB", []),
    "Deep Fungal Shambler": (36, 20, 20, "Deep Shambler Slam: 1d6 + Str + 2d6 bludgeoning; the staff's +4 AB; poison 1d2 "
                             "Con (DC 26)", ["3d6 sneak attack", "darkvision", "+12 Hide and Move Silently"]),
    "Fungal Shambler": (46, 16, 24, "Shambler Slam: 1d6 + Str + 2d10 bludgeoning; the staff's +5 AB", []),
}
PLANT_AB = {"Shambling Mound": 5, "Deep Fungal Shambler": 4, "Fungal Shambler": 5}   # PGCC 2026-12-22: on the sheet

HASTED = {"Air (Monolithic)": True}     # PGCC 2026-12-22: "Hasted" in its effects

# a shape's hit, as the PGCC showed it (the user, 2026-12-22, Druid 21): (weapon, dice, damage added to Str). Elementals
# hit with fists (1d3) plus a "Damage Increased" effect, the plants with a slam. All of it doubles on a critical
# (Shambling Mound: 61 on a critical). Shapes not here: their damage isn't covered yet.
SHAPE_HITS = {
    # Druid 16 logs: the wiki's dice on top of fists + Str (Fire: 12-17 Physical + 11-15 Fire; Water: 11-20 + 7-8 Cold;
    # Earth: 19-32; Air: 7-13 + 4-11 Sonic)
    # Huge Fire, 18 hits: Fire 3-15 (8.4 on average: 2d8, as the wiki says); Physical 2-12 over fists + Str (7.1: 2d6,
    # not the wiki's 2d8). 24.6 a hit in the log, 25 here
    "Fire (Huge)": ("Unarmed", "1d3", ["2d6 Physical", "2d8 Fire"]),
    "Water (Huge)": ("Unarmed", "1d3", ["2d8 Physical", "2d6 Cold"]),
    "Earth (Huge)": ("Unarmed", "1d3", ["2d10 Physical"]),
    "Air (Huge)": ("Unarmed", "1d3", ["2d6 Physical", "2d6 Sonic"]),
    "Earth (Elder)": ("Unarmed", "1d3", ["2d12 Physical"]),
    "Water (Elder)": ("Unarmed", "1d3", ["2d8 Physical", "2d8 Cold"]),
    # Druid 30 logs (12 to 15 hits each): Fire 2-13 Physical over fists + Str (2d8) and always 20 Fire; Water 2-12
    # (2d6, not the wiki's 2d10) and always 15 Cold; Earth 5-21, about 10 (2d10 fits; the wiki's 2d12 would be 35 a hit,
    # the log was 31.9). Averages: Fire 44.75, Water 37.7, Earth 31.9 a hit
    "Fire (Monolithic)": ("Unarmed", "1d3", ["2d8 Physical", "20 Fire"]),
    "Water (Monolithic)": ("Unarmed", "1d3", ["2d6 Physical", "15 Cold"]),
    "Earth (Monolithic)": ("Unarmed", "1d3", ["2d10 Physical"]),
    # Monolithic Air vs the bear, 13 hits: 21.0 a hit (22.5 here); the exact physical dice aren't known
    "Air (Monolithic)": ("Unarmed", "1d3", ["1d10 Physical", "2d6 Sonic"]),
    # Elder Fire: the dice aren't known, these fit 17 hits (Fire 8-20, about 14; Physical about 6.5 over 1d3 + Str)
    "Fire (Elder)": ("Unarmed", "1d3", ["2d6 Physical", "2d8+4 Fire"]),            # log: 8-15 Physical over 1d3 + 10, 3-9 Cold                       # log: 32, 28, 30 with Str +15
    "Air (Elder)": ("Unarmed", "1d3", ["2d6 Physical", "2d6 Sonic"]),             # log: 18-20 Physical + 6-9 Sonic, Str +8
    "Shambling Mound": ("Shambler Slam", "1d6", ["2d10 Bludgeoning"]),
    "Fungal Shambler": ("Shambler Slam", "1d6", ["2d10 Bludgeoning"]),
    "Deep Fungal Shambler": ("Deep Shambler Slam", "1d6", ["2d6 Bludgeoning"]),
}

# the animals' claws and bite are the base game's own items (nw_it_crewpsp026 / crewps002: 1d4, nw_it_crewpsp010 /
# crewps010: 1d8, critical 20 / x2)
for _pair in ANIMAL.values():
    for _form, _dice in zip(_pair, ("1d4", "1d8")):
        SHAPE_HITS[_form[0]] = ("Claws and bite", _dice, [])

# What a shape keeps of the gear: polymorph.2da's merge columns (MergeA: armour, helmet, shield; MergeI: the rest) and the
# wiki's Druid page: gloves and weapons never merge. Only the totem shape has MergeI.
KEEPS = ("Armour", "Helmet", "Off hand")
NEVER_KEPT = ("Main hand", "Gloves", "Ammo")

# Totem Druid: the totem shape by Druid level - Str = Dex = Con, dodge AC (counts up to 20), temp HP
TOTEM_SHAPE = [(26, 38, 22, 110), (24, 36, 20, 100), (22, 34, 18, 90), (20, 32, 16, 80), (18, 30, 14, 70),
               (16, 28, 12, 60), (14, 26, 10, 50), (12, 24, 8, 40), (10, 22, 6, 30), (8, 20, 4, 20), (5, 18, 2, 10)]


def totem_shape(druid):
    return next(((s, ac, hp) for lvl, s, ac, hp in TOTEM_SHAPE if druid >= lvl), None)


# the totems' boons: mental abilities hard, physical soft (count toward the +12 cap, not feat requirements)
TOTEMS = {
    "Wolf": {"soft": {"Str": 2, "Dex": 2}, "skills": {"Spot": 2, "Hide": 2, "Move Silently": 2}},
    "Panther": {"soft": {"Dex": 4}, "skills": {"Hide": 4, "Move Silently": 4}},
    "Spider": {"hard": {"Int": 2}, "notes": ["immune to poison and paralysis"]},
    "Parrot": {"hard": {"Cha": 4}, "skills": {"Perform": 8}},
    "Eagle": {"hard": {"Cha": 2}, "skills": {"Spot": 12}},
    "Bear": {"soft": {"Str": 4, "Con": 4}},
    "Raven": {"hard": {"Int": 2}, "skills": {"Listen": 8, "Lore": 10}, "notes": ["+5 to understanding languages"]},
    "Bat": {"skills": {"Listen": 12}, "notes": ["Amplify 5 uses a day"]},
    "Rat": {"hard": {"Int": 4}, "notes": ["immune to disease"]},
    "Snake": {"soft": {"Dex": 2}, "hard": {"Cha": 2}, "notes": ["immune to disease and poison"]},
}
TOTEM_LOSS = {"Str": -4, "Dex": -4, "Con": -4}     # the bargain: permanent, hard
