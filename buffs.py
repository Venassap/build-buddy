"""Build Buddy stage 3, part 3: buffs. Each buff turns into a pseudo-item (gear.Item) carrying its effects,
so the same stacking rules as gear apply: AC by type, soft ability cap +12, soft save cap +20...

Numbers are Arelith's: the wiki's spell and Cleric Path pages (read 2026-11-22, many pasted by the user) and the
user's PGCC tests.
- Haste +4 dodge AC (and an extra attack). Shield: +4 deflection (Arelith).
- Mage Armor +1 natural/dodge/deflection/armour; Greater +2 each (not with Mage Armor); Epic +5 each (stacks with GMA).
- Barkskin natural: potion +3, wand +4, spell 3 / 4 / 5 at CL 1-6 / 7-12 / 13+.
- Shield of Faith deflection 2 + CL/6 (max 5). Magic Vestment +1 per 3 CL (1-5) on the armour, again on the shield.
- Divine Power and Divine Favor depend on the Cleric Path (wiki Paths page):
    Divine Power   BAB      extra attacks  temp HP     ability (soft)
    Pathless       full     yes            1 / CL      Str or Dex to 18 or +2 (the higher base; Str on a tie)
    Cleric         full     yes            1 / CL      Str or Dex to 18 or +2
    Warpriest      full     yes            5 / CL      Str or Dex to 18 or +2
    Seeker         full     yes            -           Dex to 14, or +2 if 14+
    Cloistered     half     no             -           Int to 18 or +2
    Evangelist     half     no             -           Cha to 18 or +2
    Defiler        half     no             -           Con to 18 or +2
    Healer         none     no             -           Con to 18 or +2; 1/- physical resistance per 6 CL
  Divine Favor: +1 AB and magic damage per 3 CL (1-5) for Pathless, Cleric, Warpriest, Seeker, Evangelist;
  Cloistered +1 Will; Healer +1 Fortitude; Defiler +1 saves vs death magic.
- Bless +1 AB. Prayer +1 AB, damage, saves, skills. Aid +1 AB, 1d8 HP. War Cry / Battletide +2 AB and damage
  (Battletide +2 saves); casting one removes the other (user's PGCC test).
- Bull's Strength etc.: stack to +5; +6 with Greater Spell Focus (Transmutation), +7 with Epic (user).
- Blade Thirst +2, +1 per 5 CL beyond 11 (max 5). Greater Magic Weapon (CL+3)/4 (max 5). Magic Weapon +1.
  Bless Weapon: Paladin +1..+5 by CL (1-10/11-15/16-20/21-25/26+) and 2d6 divine vs undead (13+: vs outsiders, 18+: vs dragons);
  scroll +3 (user); Sun domain 1d8 fire (+1d8 vs undead); Moon domain 2d6 vs undead, shapechangers. All the "vs" damage
  is divine (user, 2026-12-22). Keen Edge by hit dice: +1/+2/+3/+4 AB, keen, massive criticals 1d4/1d8/2d6/2d8.
  Elemental Weapon (was Flame Weapon) / Darkfire by hit dice: +1/+2/+2/+3 AB, 2/4/6/8 fire. Deafening Clang sonic
  1d4/1d6/1d8/1d10 at CL 1/14/21/28. Elemental Weapon, Darkfire, Deafening Clang and Sun Bless Weapon share the
  weapon's temporary essence (essences.py: Corrupt Weapon and the other Bless Weapons don't). "Restricted" enchantments (Greater Magic Weapon, Magic Weapon, Keen Edge, Darkfire,
  Elemental Weapon) don't work on a weapon that's already magical.
- Blood Frenzy: a Ranger gets only 1d4 bleeding on the held weapon (PGCC), and since KenC's patch (2026-12) the
  spell's usual -3 Reflex, -2 AC too. Others +2 AB, +2 damage, +2 Will,
  -3 Reflex, -2 AC; Spell Focus (Transmutation) +3 Will; Greater +3 damage; Epic +3 AB.
- Divine Shield: Cha bonus to AC (dodge). Divine Might: Cha bonus to weapon damage.
- Power Attack -5 AB / +5 damage, Improved -10 / +10. Expertise +5 AC / -5 AB, Improved +10 / -10.
- Custom buffs: anything else, written like item properties (the user's idea, 2026-11-22).
"""
import gear as G

GROUPS = ("Arcane", "Divine", "Weapon", "Abilities", "Ioun stone / Skleen", "Class and feats", "Bard Song",
          "Combat modes", "Druid shapes", "From a friend")
FRIENDS = GROUPS[-1]
# Ioun stones and the Skleens that copy them (wiki recipe tables, 2026-11-24): the same bonus; an Ioun stone is only
# usable by these classes (or UMD 15), a Skleen by anyone. One at a time.
IOUN = {  # name: (what it gives, (kind, value), Ioun stone classes, Skleen colour)
    "Blue": ("+2 Wisdom", ("Wis", 2), ("Cleric", "Druid", "Monk", "Shaman"), "Blue"),
    "Red": ("+2 Dexterity", ("Dex", 2), ("Rogue",), "Deep Red"),
    "Rainbow": ("+1 shield AC", ("shield", 1), ("Paladin",), "Dusty Rose"),
    "White": ("+2 Strength", ("Str", 2), ("Fighter", "Harbinger"), "White"),
    "Green": ("+2 Charisma", ("Cha", 2), ("Bard", "Favored Soul", "Sorcerer", "Hemomancer", "Elementalist"), "Pink-Green"),
    "Orange": ("+2 Constitution", ("Con", 2), ("Barbarian", "Ranger"), "Orange"),
    "Purple": ("+2 Intelligence", ("Int", 2), ("Spellsword", "Swashbuckler", "Wizard"), "Scarlet Blue"),
}
IOUN_UMD = 15
PATHS = ("Warpriest", "Seeker", "Cloistered", "Evangelist", "Healer", "Defiler", "Cleric")
# Divine Power by path: (BAB "full"/"half"/"none", temp HP per CL, abilities raised, mode)
DP = {"Pathless": ("full", 1, ("Str", "Dex"), "18or2"), "Cleric": ("full", 1, ("Str", "Dex"), "18or2"),
      "Warpriest": ("full", 5, ("Str", "Dex"), "18or2"), "Seeker": ("full", 0, ("Dex",), "14or2"),
      "Cloistered": ("half", 0, ("Int",), "18or2"), "Evangelist": ("half", 0, ("Cha",), "18or2"),
      "Defiler": ("half", 0, ("Con",), "18or2"), "Healer": ("none", 0, ("Con",), "18or2")}
RESTRICTED = ("Greater Magic Weapon", "Magic Weapon", "Keen Edge", "Darkfire", "Elemental Weapon")


def _cl_div(cl, n, lo=1, hi=5):
    return max(lo, min(hi, cl // n))


def _hd_table(level):
    return (1, 2) if level <= 6 else (2, 4) if level <= 11 else (2, 6) if level <= 17 else (3, 8)


def _keen_table(level):
    return (1, "1d4") if level <= 6 else (2, "1d8") if level <= 11 else (3, "2d6") if level <= 17 else (4, "2d8")


def _bless_dice(feats):
    """Bless Weapon's Divine damage: 2d10 from the Greater Oath of Inquisition (feat text; PGCC, user, 2026-12-25: Paladin 16)."""
    return "2d10" if {"Greater Oath of Inquisition", "Epic Oath of Inquisition"} & set(feats) else "2d6"


def _bless_paladin(cl):
    return 1 if cl <= 10 else 2 if cl <= 15 else 3 if cl <= 20 else 4 if cl <= 25 else 5


def _barkskin(cl):
    return 3 if cl <= 6 else 4 if cl <= 12 else 5


# name: (group, exclusive-with key or None, feat needed to show it (or None))
BUFFS = {
    "Haste": ("Arcane", "haste", None),
    "Mage Armor": ("Arcane", "mage armor", None),
    "Greater Mage Armor": ("Arcane", "mage armor", None),
    "Epic Mage Armor": ("Arcane", None, "Epic Spell: Epic Mage Armor"),    # a feat, and "the caster gets" it (its game text)
    "Shield": ("Arcane", None, None),
    "Stoneskin": ("Arcane", None, None),
    "Improved Invisibility": ("Arcane", "concealment", None),
    "Displacement": ("Arcane", "concealment", None),
    "Tenser's Transformation": ("Arcane", None, None),
    "True Strike": ("Arcane", None, None),
    "Predator": ("Arcane", None, None),
    "Barkskin (spell)": ("Divine", "barkskin", None),
    "Barkskin (wand, +4)": ("Divine", "barkskin", None),
    "Barkskin (potion, +3)": ("Divine", "barkskin", None),
    "Shield of Faith": ("Divine", None, None),
    "Magic Vestment (armour)": ("Divine", None, None),
    "Magic Vestment (shield)": ("Divine", None, None),
    "Divine Favor": ("Divine", None, None),
    "Divine Power": ("Divine", None, None),
    "Bless": ("Divine", None, None),
    "Prayer": ("Divine", None, None),
    "Aid": ("Divine", None, None),
    "War Cry": ("Divine", "war cry", None),
    "Battletide": ("Divine", "war cry", None),
    "Good Hope": ("Arcane", None, None),
    "Protection from Spells": ("Divine", None, None),
    "Blood Frenzy": ("Divine", None, None),
    "Blade Thirst": ("Weapon", "weapon enhancement", None),
    "Greater Magic Weapon": ("Weapon", "weapon enhancement", None),
    "Magic Weapon": ("Weapon", "weapon enhancement", None),
    "Bless Weapon (Paladin)": ("Weapon", "weapon enhancement", None),
    "Bless Weapon (scroll, +3)": ("Weapon", "weapon enhancement", None),
    "Bless Weapon (Sun domain)": ("Weapon", "temporary essence", None),
    "Bless Weapon (Moon domain)": ("Weapon", None, None),
    "Holy Sword": ("Weapon", "weapon enhancement", None),
    "Keen Edge": ("Weapon", None, None),
    "Elemental Weapon": ("Weapon", "temporary essence", None),
    "Darkfire": ("Weapon", "temporary essence", None),
    "Deafening Clang": ("Weapon", "temporary essence", None),
    "Corrupt Weapon": ("Class and feats", "weapon enhancement", "Corrupt Weapon"),
    "Bull's Strength (Blackguard)": ("Class and feats", None, "Bull's Strength"),
    "Aura of Despair (on enemies)": ("Class and feats", None, "Aura of Despair"),
    "Divine Shield": ("Class and feats", None, "Divine Shield"),
    "Mounted": ("Class and feats", None, None),
    "Blinding Speed": ("Class and feats", "haste", "Blinding Speed"),
    "Barbarian Rage": ("Class and feats", None, "Barbarian Rage (1x per day)"),
    "Rallying Cry": ("Class and feats", "rallying cry", "Rallying Cry"),
    "Inspire Courage (Knight)": ("Class and feats", "inspire courage", "Inspire Courage"),
    "Oath of Wrath (on your target)": ("Class and feats", None, "Oath of Wrath"),
    "Heroic Shield (you're a Knight 10's Ward)": ("From a friend", None, None),
    "Empty Body": ("Class and feats", None, "Empty Body"),
    "Shadow Evade": ("Class and feats", None, "Shadow Evade"),
    "Imbue Weapon: Fire": ("Class and feats", "imbue weapon", "Imbue Weapon"),
    "Imbue Weapon: Cold": ("Class and feats", "imbue weapon", "Imbue Weapon"),
    "Imbue Weapon: Acid": ("Class and feats", "imbue weapon", "Imbue Weapon"),
    "Imbue Weapon: Electrical": ("Class and feats", "imbue weapon", "Imbue Weapon"),
    "Imbue Weapon: Negative": ("Class and feats", "imbue weapon", "Imbue Weapon"),
    "Imbue Weapon: Magical": ("Class and feats", "imbue weapon", "Imbue Weapon"),
    "Imbue Armor: Fire": ("Class and feats", "imbue armor", "Imbue Armor"),
    "Imbue Armor: Cold": ("Class and feats", "imbue armor", "Imbue Armor"),
    "Imbue Armor: Acid": ("Class and feats", "imbue armor", "Imbue Armor"),
    "Imbue Armor: Electrical": ("Class and feats", "imbue armor", "Imbue Armor"),
    "Imbue Armor: Negative": ("Class and feats", "imbue armor", "Imbue Armor"),
    "Imbue Shield: Fire": ("Class and feats", "imbue shield", "Path of the Abjurant Champion"),
    "Imbue Shield: Cold": ("Class and feats", "imbue shield", "Path of the Abjurant Champion"),
    "Imbue Shield: Acid": ("Class and feats", "imbue shield", "Path of the Abjurant Champion"),
    "Imbue Shield: Electrical": ("Class and feats", "imbue shield", "Path of the Abjurant Champion"),
    "Imbue Shield: Negative": ("Class and feats", "imbue shield", "Path of the Abjurant Champion"),
    "Sprint (Skirmisher 21)": ("Class and feats", None, "Ranger Path: Skirmisher"),
    "Deflect (Martial Katas)": ("Class and feats", None, "Martial Katas"),
    "Remove Disease (Oath of the Ancients)": ("Class and feats", "barkskin", "Greater Oath of the Ancients"),
    "Tymora's Smile": ("Class and feats", "tymora", "Tymora's Smile"),
    "Final Stand (Knight 10 path bonus)": ("Class and feats", "final stand", "Final Stand"),
    "Divine Might": ("Class and feats", None, "Divine Might"),
    "Divine Wrath": ("Class and feats", None, "Divine Wrath"),
    "Dirge of Harvest": ("Class and feats", "harvest", "Dirge of Harvest"),
    "Defensive Stance": ("Class and feats", None, "Defensive Stance"),
    "Red Harvest empowerment (10 Blood Stacks)": ("Class and feats", None, "Red Harvest"),
    "Weapon Hex: Mortality": ("Class and feats", "weapon enhancement", "Weapon Hex: Mortality"),
    "Dark Claim on your target (Hex bonuses)": ("Class and feats", None, "Dark Claim"),
    "Death Knell (Improved Dark Claim kill)": ("Class and feats", None, "Improved Dark Claim (Epic)"),
    "Atrocity kill bonus (Harbinger path)": ("Class and feats", None, "Atrocity Strike"),
    "Epic Second Wind (HP 25-50%)": ("Class and feats", "second wind", "Epic Second Wind"),
    "Epic Second Wind (HP under 25%)": ("Class and feats", "second wind", "Epic Second Wind"),
    "Banner (Earthkin Defender)": ("Class and feats", "banner", "Banner"),
    "Safeguard": ("Class and feats", "safeguard", "Safeguard"),
    "Aegis": ("Class and feats", "aegis", "Aegis"),
    "Dirge of Reprisal": ("Class and feats", "reprisal", "Dirge of Reprisal"),
    "Power Attack": ("Combat modes", "power attack", "Power Attack"),
    "Improved Power Attack": ("Combat modes", "power attack", "Improved Power Attack"),
    "Expertise": ("Combat modes", "expertise", "Expertise"),
    "One-handed (-twohand off)": ("Combat modes", None, None),
    "Improved Expertise": ("Combat modes", "expertise", "Improved Expertise"),
}
# over in a few seconds: "What could raise this?" doesn't suggest them (goals.py)
MOMENTARY = ("True Strike", "Sprint (Skirmisher 21)", "Deflect (Martial Katas)")
ABILITY_SPELLS = {"Bull's Strength": "Str", "Cat's Grace": "Dex", "Endurance": "Con", "Fox's Cunning": "Int",
                  "Owl's Wisdom": "Wis", "Eagle's Splendor": "Cha"}
for _n in ABILITY_SPELLS:
    BUFFS[_n] = ("Abilities", None, None)
for _c, (_what, _, _, _sk) in IOUN.items():
    BUFFS[f"Ioun stone ({_c}) / Skleen ({_sk}): {_what}"] = ("Ioun stone / Skleen", "ioun", None)
import songs as SONGS
for _n in SONGS.SONGS:                      # one Bard Song at a time (the last one ticked counts)
    BUFFS[f"Bard Song: {_n}"] = ("Bard Song", "bard song", "Bard Song")
# Class buffs another player puts on you (the user, 2027-01-02: a Bard who plays with a Knight couldn't count Rallying Cry).
# Only those whose text in the game files says allies, friendly targets or "a target" get them. Left out because the text doesn't say
# so: Selfish Solo, Imbue Weapon, Corrupt Weapon, a Paladin's Remove Disease.
# name: (the buff of your own it's the same as, whose it is, what it gives). One of a kind counts, the one ticked last.
FRIEND = {
    "Knight's Rallying Cry": ("Rallying Cry", "Knight", "+1 AB and damage"),
    "Knight Valiant's Rallying Cry": ("Rallying Cry", "Knight", "+3 AB and damage at Knight 10 with 16 Cha or more (+2 at Knight 7)"),
    "Rallying Cry as the Knight's Ward": (None, "Knight", "+2 damage more, on top of Rallying Cry"),
    "Knight's Inspire Courage": ("Inspire Courage (Knight)", "Knight", "+2 to all saves, 2 regeneration, removes fear"),
    "Knight Protector's Inspire Courage": ("Inspire Courage (Knight)", "Knight", "+4 to all saves, 6 regeneration at Knight 10 (4 at Knight 7)"),
    "Knight Valiant's Oath of Wrath": ("Oath of Wrath (on your target)", "Knight", "3 magic damage against the Oath target's race at Knight 10 (2 at Knight 5)"),
    "Knight Valiant's Final Stand": ("Final Stand (Knight 10 path bonus)", "Knight", "Knight 10: 10 regeneration for 1 turn"),
    "Knight Protector's Final Stand": ("Final Stand (Knight 10 path bonus)", "Knight", "Knight 10: 20% immunity to the elements, 5/+10 damage reduction, 1 turn"),
    "Harper Scout's Tymora's Smile": ("Tymora's Smile", "Harper Scout", "+2 to all saves for 5 turns"),
    "Dirgesinger's Dirge of Harvest": ("Dirge of Harvest", "Dirgesinger", "3 magic damage and 5 vampiric regeneration at Dirgesinger 10"),
    "Dirgesinger's Dirge of Reprisal": ("Dirge of Reprisal", "Dirgesinger", "attackers take 1d4 + 10 magic damage at Dirgesinger 10"),
    "Earthkin Defender's Banner": ("Banner (Earthkin Defender)", "Earthkin Defender", "+1 AB, saves, skills and damage, near the banner"),
    "Earthkin Defender's Improved Banner": ("Banner (Earthkin Defender)", "Earthkin Defender", "+2 AB, saves, skills and damage, near the banner"),
    "Earthkin Defender's Greater Banner": ("Banner (Earthkin Defender)", "Earthkin Defender", "+3 AB, saves, skills and damage, near the banner"),
    "Earthkin Defender's Safeguard": ("Safeguard", "Earthkin Defender", "10% physical immunity"),
    "Earthkin Defender's Improved Safeguard": ("Safeguard", "Earthkin Defender", "15% physical immunity"),
    "Earthkin Defender's Greater Safeguard": ("Safeguard", "Earthkin Defender", "20% physical immunity"),
    "Earthkin Defender's Aegis": ("Aegis", "Earthkin Defender", "126 temporary HP at Earthkin Defender 21, and 6 more a level"),
}
SONG_BY = "Bard's "                         # "Bard's Classic Chorus": a friend's song, at the level in friend_song()
for _n in SONGS.SONGS:
    if _n != "Selfish Solo":
        FRIEND[SONG_BY + _n] = (f"Bard Song: {_n}", "Bard", "")
for _n, (_same, _, _) in FRIEND.items():
    BUFFS[_n] = (FRIENDS, BUFFS[_same][1] if _same else None, None)
SHARED = {x[0] for x in FRIEND.values()}    # your own buffs a friend can give you too


def friend_song(state):
    """The level a friend's Bard Song is sung at: theirs, as typed on the Buffs tab, else 30."""
    return max(1, min(30, int((state or {}).get("song_level") or 30)))


import shapes as SHAPES
BUFFS["Totem shape"] = ("Druid shapes", "shape", "Wild Shape")
for _n in SHAPES.ANIMAL:
    BUFFS[f"Animal shape: {_n}"] = ("Druid shapes", "shape", "Wild Shape")
for _n in SHAPES.ELEMENTAL:
    BUFFS[f"Elemental shape: {_n}"] = ("Druid shapes", "shape", "Elemental Shape")
for _n in SHAPES.PLANT:
    BUFFS[f"Plant shape: {_n}"] = ("Druid shapes", "shape", "Epic Plant Shape")
RENAMED = {"Barkskin": "Barkskin (spell)", "Flame Weapon": "Elemental Weapon"}     # older saved builds


def cleric_path(feats):
    for p in PATHS:
        if f"Path of the {p}" in feats:
            return p
    return "Pathless"


def zoo_max(feats, nums=None, spell=None):
    """The ability spells' cap (wiki Bull's Strength page): 5, +1 each for Greater and Epic Spell Focus
    (Transmutation) and a Transmutation specialist. The Strength domain empowers Bull's Strength: the whole cap
    x 1.5, rounded down - in game (user, 2026-11-26) 7 with no focus, 9 with Greater, 10 with Epic."""
    spec = nums is not None and getattr(nums.p.b, "school", None) == "Transmutation" and nums.classes.get("Wizard")
    cap = 5 + ("Greater Spell Focus (Transmutation)" in feats) + ("Epic Spell Focus (Transmutation)" in feats) + \
        (1 if spec else 0)
    if nums is not None and spell == "Bull's Strength" and _domain(nums, "Strength"):
        cap = cap * 3 // 2
    return cap


def _specialist(nums, feats, school, focus):
    """Is this a Wizard specialist of `school` with its Greater / Epic Spell Focus?"""
    return bool(nums.classes.get("Wizard")) and (nums.p.b.school or "") == school and f"{focus} Spell Focus ({school})" in feats


def _domain(nums, name):
    """Does this (self-casting) Cleric have the domain? Domains need Cleric levels."""
    return bool(nums.classes.get("Cleric")) and name in (getattr(nums.p.b, "domains", None) or [])


def describe(name, cl, level, feats=(), song=30):
    """A short line saying what the buff gives at this caster level (and Cleric path). song: a friend's song level."""
    if name in FRIEND:
        if FRIEND[name][1] != "Bard":
            return FRIEND[name][2]
        b = {k: SONGS.num(SONGS.at(v, song)) for k, v in SONGS.BASELINE.items()}
        more = describe(FRIEND[name][0], cl, level).partition(";")[0].replace("baseline + ", "")
        return f"Bard Song: +{b['AB']} AB, +{b['Dodge']} AC, +{b['Saves']} saves, +{b['Skills']} skills; also {more}"
    path = cleric_path(feats)
    if name == "Barkskin (spell)":
        return f"+{_barkskin(cl)} natural AC"
    if name == "Shield of Faith":
        return f"+{min(5, 2 + cl // 6)} deflection AC"
    if name.startswith("Magic Vestment"):
        return f"+{_cl_div(cl, 3)} to the {'armour' if 'armour' in name else 'shield'}"
    if name == "Divine Favor":
        if path == "Cloistered":
            return "Cloistered: +1 Will (no AB)"
        if path == "Healer":
            return "Healer: +1 Fortitude (no AB)"
        if path == "Defiler":
            return "Defiler: +1 vs death (no AB)"
        return f"+{_cl_div(cl, 3)} AB and magic damage"
    if name == "Divine Power":
        bab, hp, abil, mode = DP[path]
        bits = {"full": "fighter BAB", "half": "half the BAB gap", "none": "no BAB"}[bab]
        return f"{path}: {bits}, {'/'.join(abil)} {'14' if mode == '14or2' else '18'} or +2" + \
            (f", +{hp * cl} temp HP" if hp else "")
    if name == "Blade Thirst":
        return f"weapon +{min(5, 2 + max(0, cl - 11) // 5)}"
    if name == "Greater Magic Weapon":
        return f"weapon +{min(5, max(1, (cl + 3) // 4))} (non-magical weapon)"
    if name == "Bless Weapon (Paladin)":
        return f"weapon +{_bless_paladin(cl)}, {_bless_dice(feats)} vs undead" + (
            ", outsiders" if cl >= 13 else "") + (", dragons" if cl >= 18 else "")
    if name == "Keen Edge":
        ab, mc = _keen_table(level)
        return f"keen, +{ab} AB, {mc} massive (non-magical)"
    if name in ("Elemental Weapon", "Darkfire"):
        ab, dmg = _hd_table(level)
        return f"+{ab} AB, +{dmg} fire (non-magical)"
    if name == "Deafening Clang":
        return "+" + ("1d4" if cl < 14 else "1d6" if cl < 21 else "1d8" if cl < 28 else "1d10") + " sonic"
    if name in ABILITY_SPELLS:
        return f"+{zoo_max(feats)} (stacked casts)"
    if name == "One-handed (-twohand off)":
        return "Bastard Sword, Katana, Spear, War Mace, Cavalry weapons: 1 x Str, not 1.5 x, with an empty off hand"
    if name == "Defensive Stance":
        return "Earthkin Defender: AB, dodge AC, saves, temp HP (Iron Stance doubles them)"
    if name == "Banner (Earthkin Defender)":
        return "Earthkin Defender: AB, saves, SR, skills, damage, speed for 60 s"
    if name == "Safeguard":
        return "Earthkin Defender: physical immunity and SR for 30 s"
    if name == "Aegis":
        return "Earthkin Defender: temp HP 6 x levels for 30 s"
    if name == "Dirge of Harvest":
        return "Dirgesinger: vampiric regeneration and magic damage for the party, 1 turn"
    if name == "Dirge of Reprisal":
        return "Dirgesinger: spectral thorns (damage shield) and spell absorption, 1 turn"
    if name == "Divine Wrath":
        return "Divine Champion: AB, damage, saves, DR and regeneration by class level (5 / 10 / 15 / 20)"
    if name == "Bull's Strength (Blackguard)":
        return "Blackguard / Liberator: +4 Str, self only (and your first summon); stacks with the spell / potion"
    if name == "Aura of Despair (on enemies)":
        return "enemies in the aura: -2 to all saves (not mind-immune ones)"
    if name == "Corrupt Weapon":
        return "Blackguard: weapon +2 at 6, +1 per 5 levels (+1 more with Unholy Accuracy), 2d6 vs outsiders, dragons, good"
    if name.startswith("Ioun stone ("):
        c = name[12:name.index(")")]
        return f"Skleen ({IOUN[c][3]}): anyone. Ioun stone: " + ", ".join(IOUN[c][2]) + f" or UMD {IOUN_UMD}"
    if name.startswith("Bard Song: "):
        song = name[11:]
        k = SONGS.SONGS[song]["class"]
        words = {"dr": "DR", "dodge": "dodge AC", "ab_max": "AB", "regen": "regeneration", "speed": "speed",
                 "conceal": "concealment", "sr": "spell resistance", "saves": "saves", "fort": "Fortitude"}
        bits = []
        for kind, w, _ in SONGS.SONGS[song]["fx"]:
            if kind == "effect":
                continue
            b = words.get(kind) or {"ac_vs": f"AC vs {w}", "ab_vs": f"AB vs {w}", "dmg": f"{w} dmg", "dmg_vs": w,
                                    "save_vs": f"save vs {w}", "skill": w.replace(",", "/"), "resist": f"{w} resist",
                                    "immune": "immunities"}.get(kind, w)
            if b not in bits:
                bits.append(b)
        return "baseline + " + ", ".join(bits[:4]) + (f"; {k} levels count" if k else "")
    if name.startswith("Imbue Shield: "):
        return "Abjurant Champion: shield AC, 5/+ damage reduction, half of Imbue Armor's immunity and resistance"
    if name == "Remove Disease (Oath of the Ancients)":
        return f"+{5 if 'Epic Oath of the Ancients' in feats else 4} natural AC (barkskin)"
    if name == "Barbarian Rage":
        return "Arelith's rage: AB, weapon damage, Will, physical immunity, 3 temp HP per Barbarian level"
    if name == "Blinding Speed":
        return "as Haste without the casting: +4 dodge AC, +1 attack; Haste replaces it"
    if name == "Rallying Cry":
        return "+1 AB and damage (Knight Valiant: +2 at Knight 7, +3 at 10, at most the Cha modifier)"
    if name == "Inspire Courage (Knight)":
        return "+2 saves (Knight Protector 7: +4), regeneration, removes fear"
    if name == "Oath of Wrath (on your target)":
        return "its -2 AC: tick it under Debuffs on the enemy; Valiant: magic damage vs its race; Protector: its AB down; Vanguard: it's vulnerable"
    if name == "Heroic Shield (you're a Knight 10's Ward)":
        return "from an ally Knight 10: 10% immunity to all damage types, 1/+1 DR (5% + 1% per 2 Knight levels)"
    if name == "Final Stand (Knight 10 path bonus)":
        return "1 turn: Valiant 10 regeneration; Protector 10 20% elemental immunity, 5/+10 DR"
    if name == "Mounted":
        return "on a horse (6+ Ride): Mounted Combat +1 melee AB and Ride dodge AC; no Tumble AC; -50 to some skills"
    if name == "Blood Frenzy":
        if "Ranger" in feats:
            return "Ranger: 1d4 bleeding on the weapon; -3 Ref, -2 AC"
        return "+2 AB/dmg, +2 Will, -3 Ref, -2 AC (more with Transmutation focus)"
    return {"Haste": "+4 dodge AC, +1 attack", "Mage Armor": "+1 of each AC type",
            "Greater Mage Armor": "+2 of each AC type", "Epic Mage Armor": "+5 of each AC type",
            "Shield": "+4 deflection AC", "Stoneskin": "DR 10/+5", "Improved Invisibility": "50% concealment",
            "Displacement": "50% concealment", "Tenser's Transformation": "fighter BAB, +5 Fort",
            "Barkskin (wand, +4)": "+4 natural AC", "Barkskin (potion, +3)": "+3 natural AC",
            "Bless": "+1 AB", "Prayer": "+1 AB, damage, saves, skills", "Aid": "+1 AB, +1d8 HP",
            "War Cry": "+2 AB and damage", "Battletide": "+2 AB, damage, saves", "Good Hope": "+2 saves and skills",
            "Protection from Spells": "+8 saves vs spells", "Magic Weapon": "weapon +1 (non-magical)",
            "Bless Weapon (scroll, +3)": "weapon +3", "Bless Weapon (Sun domain)": "1d8 fire, 1d8 divine vs undead",
            "Bless Weapon (Moon domain)": "2d6 divine vs undead, shapechangers", "Divine Shield": "Cha bonus to AC",
            "Divine Might": "Cha bonus to damage", "Power Attack": "-5 AB, +5 damage",
            "Improved Power Attack": "-10 AB, +10 damage", "Expertise": "+5 AC, -5 AB",
            "Improved Expertise": "+10 AC, -10 AB", "True Strike": "+20 AB for 9 seconds",
            "Holy Sword": "Paladin: weapon +5, spell resistance 16 (more with some Epic Oaths)",
            "Predator": "20% concealment, speed; Wild-Stalker: Improved Sneak Attack",
            "Sprint (Skirmisher 21)": "dodge AC while sprinting: 1 + Favored Enemy bonus / 3",
            "Deflect (Martial Katas)": "+2 dodge AC (+3 with Improved Katas), -2 AB for 1 round",
            "Tymora's Smile": "+2 to all saves for 5 turns"}.get(name, "")


def active(state):
    """The buffs that count: when two of a kind are ticked (War Cry and Battletide, two mage armours...),
    the one ticked last counts (casting one removes the other)."""
    seen, out = {}, []
    for n in state.get("active", []):
        n = RENAMED.get(n, n)
        if n not in BUFFS or n in out:
            continue
        key = BUFFS[n][1]
        if key:
            if key in seen:
                out.remove(seen[key])
            seen[key] = n
        out.append(n)
    return out


def custom_on(state):
    """The custom buffs that are ticked and say something."""
    return [e for e in state.get("custom") or [] if e.get("on", True) and (e.get("text") or "").strip()]


def any_on(state):
    """Is any buff, potion or custom buff on?"""
    state = state or {}
    return bool(state.get("active") or any((state.get("potions") or {}).values()) or custom_on(state))


def custom_summary(it):
    """A custom buff (custom_item) in words: "+2 AB, Str +4". The window and the phone show it."""
    bits = []
    if it.ab_bonus:
        bits.append(f"{it.ab_bonus:+d} AB")
    bits += [f"{v:+d} {t} AC" for t, v in it.ac]
    bits += [f"{a} {v:+d}" for a, v in it.abilities.items()]
    bits += [f"{k} {v:+d}" for k, v in it.saves.items() if v]
    if it.weapon_enh:
        bits.append(f"weapon +{it.weapon_enh}")
    bits += it.dmg_bonus
    if it.skills:
        bits.append(f"{len(it.skills)} skill(s)")
    bits += [f"'{x}' (no numbers)" for x in it.properties]
    return ", ".join(bits) + ("   (some lines not understood)" if it.unread else "")


def custom_item(entry):
    """A custom buff: its text read like item properties; weapon-ish lines become bonuses to every attack."""
    it = G.Item("Buff", entry.get("text", ""), entry.get("name") or "Custom buff")
    it.ab_bonus += it.attack
    it.attack = 0
    if it.enhancement:
        it.weapon_enh, it.enhancement = it.enhancement, 0
    it.dmg_bonus, it.damage = list(it.damage), []
    it.custom = True
    return it


# wiki Riding page (read 2026-11-22)
MOUNT_SKILL_PENALTY = ("Disable Trap", "Hide", "Move Silently", "Open Lock", "Sleight-of-hand", "Use Traps",
                       "Climb", "Tumble")
NO_MOUNT_RACES = ("Firbolg", "Gnoll", "Half-Giant", "Imp", "Kenku", "Kobold", "Minotaur", "Ogre", "Troglodyte")
# patch notes (Twohand, "Goblin Riders"): goblins ride Worgs / Winter Wolves, but only with the Summon Mount
# ability of a Cavalier or Knight
GOBLINS = ("Goblin", "Grodd Goblin", "Snow Goblin")


def _ioun(it, nums, colour):
    what, (kind, v), classes, skleen = IOUN[colour]
    if kind == "shield":
        it.ac.append(("shield", v))
    else:
        it.abilities[kind] = v
    mine = [k for k in classes if nums.classes.get(k)]
    umd = nums.skill("Use Magic Device")[0] if "Use Magic Device" in nums.d.skill_by_name else 0
    if mine:
        it.notes.append(f"the Ioun stone works for you ({', '.join(mine)})")
    elif umd >= IOUN_UMD:
        it.notes.append(f"the Ioun stone works with your UMD {umd}")
    else:
        it.notes.append(f"use the Skleen ({skleen}): the Ioun stone needs {', '.join(classes)} or UMD {IOUN_UMD} "
                        f"(you have {umd})")


def short_name(name):
    """The name the buff list shows (its group already says the rest): 'Sentinel's Song', 'Blue: +2 Wisdom'."""
    if name.startswith("Bard Song: "):
        return name[11:]
    if name.startswith("Ioun stone ("):
        c = name[12:name.index(")")]
        return f"{c}: {IOUN[c][0]}"
    return name


def song_level_for(nums, song):
    """(level sung, why) for a Bard Song: the effective level (casting.py), 3 lower in heavy armour, then limited by
    your Perform. In that order: Sythoril (user, 2026-12-24) sings at 6 in heavy armour (9 - 3; Perform 12 allows 6), not 3."""
    import casting
    full, _ = casting.song_with_bonus(song, nums.classes, nums.feats)
    lvl = casting.armour_song_level(full, getattr(nums, "gear", None))
    perform = nums.skill("Perform")[0] if "Perform" in nums.d.skill_by_name else 0
    used = SONGS.level_for_perform(lvl, perform)
    why = f"level {lvl}" + (f" ({full}, less {full - lvl} for heavy armour or a tower shield)" if lvl < full else "") + (f", {used} with Perform {perform} (level {lvl} needs {SONGS.perform_needed(lvl)})"
                            if used < lvl else "")
    return used, why


def _song(it, nums, feats, song):
    lvl, why = song_level_for(nums, song)
    if lvl <= 0:
        it.notes.append(f"no song: {why}")
        return
    SONGS.apply(it, song, lvl, feats, list(nums.d.skill_by_name), dict(nums.p.b.skills), nums.level)
    it.notes.insert(0, f"sung at {why}")


def _friend(n, it, nums, state):
    """A class buff another player puts on you: the numbers in FRIEND, by the rules of _knight(), _earthkin() and songs.py."""
    if n.startswith(SONG_BY):
        lvl = friend_song(state)
        # their Epic Skill Focus (Perform) and Song of the Heart would add a little: not counted
        SONGS.apply(it, n[len(SONG_BY):], lvl, set(), list(nums.d.skill_by_name), dict(nums.p.b.skills), nums.level)
        it.notes.insert(0, f"a friend's, sung at level {lvl}")
    elif n.endswith("Rallying Cry"):
        v = 3 if "Valiant" in n else 1
        it.ab_bonus, it.dmg_bonus = v, [f"{v} physical"]
    elif n == "Rallying Cry as the Knight's Ward":
        it.dmg_bonus = ["2 physical"]
    elif n.endswith("Inspire Courage"):
        for s in it.saves:
            it.saves[s] += 4 if "Protector" in n else 2
        it.regen = 6 if "Protector" in n else 2
    elif n.endswith("Oath of Wrath"):
        it.vs.append("3 Magical vs the Knight's Oath target's race")
    elif n == "Knight Valiant's Final Stand":
        it.regen = 10
    elif n == "Knight Protector's Final Stand":
        it.immunities += [f"{t} 20%" for t in ("Acid", "Cold", "Electrical", "Fire")]
        it.dr.append("5/+10")
    elif n.endswith("Tymora's Smile"):
        for s in it.saves:
            it.saves[s] += 2
    elif n.endswith("Harvest"):
        it.vampiric, it.dmg_bonus = 5, ["3 Magical"]
    elif n.endswith("Banner"):
        _banner(it, 3 if "Greater" in n else 2 if "Improved" in n else 1)
    elif n.endswith("Safeguard"):
        _safeguard(it, 3 if "Greater" in n else 2 if "Improved" in n else 1)
    elif n.endswith("Aegis"):
        it.temp_hp = str(6 * 21)
    if not n.startswith(SONG_BY):
        it.notes.append(FRIEND[n][2])


def _banner(it, t):
    it.ab_bonus = t
    for k in ("Fort", "Ref", "Will"):
        it.saves[k] += t
    it.sr = (10, 16, 26)[t - 1]
    # PGCC (user, 2026-12-25), Banner I: Discipline 4 -> 5, 1 Magical damage, +1 AB and saves, +10% speed: the wiki is
    # right and the feat's text (+2 damage, +2 skills) isn't. II and III follow the wiki, not tested.
    it.dmg_bonus = [f"{t} Magical"]
    it.skills = {s: t for s in G.SKILLS}
    it.notes.append(f"+{(10, 20, 40)[t - 1]}% movement speed; all of it only near the banner (60 s)")


def _safeguard(it, t):
    it.immunities += [f"{x} {(10, 15, 20)[t - 1]}%" for x in ("Bludgeoning", "Piercing", "Slashing")]
    if t > 1:
        it.sr = (0, 16, 26)[t - 1]


def _harbinger(n, it, nums, feats):
    """Harbinger abilities (wiki Harbinger page, 2026-11-27). Untested."""
    hb = nums.classes.get("Harbinger", 0)
    epic = hb >= 21
    path = "Crimson" if "Dark Focus: Crimson Count(es)" in feats else "Razor" if "Dark Focus: Cursed Razor" in feats \
        else "Seraph" if "Dark Focus: Dark Seraph" in feats else None
    if n == "Weapon Hex: Mortality":
        it.weapon_enh = max(1, min(5, hb // 6))
        dmg = {"Crimson": ["2d4 Bleeding" if epic else "1d6 Bleeding"],
               "Razor": ["1d6 Psychic", "1d6 Cold"] if epic else ["1d4 Psychic", "1d4 Cold"],
               "Seraph": ["2d4 Entropy" if epic else "1d6 Entropy"]}.get(path, [])
        if "Improved Weapon Hex" in feats:
            # one dice step up on the HEX's damage (PGCC, user: epic Cursed Razor 1d6 -> 1d8 psychic and cold;
            # the battleaxe stayed 1d8); d4 -> d6, d6 -> d8, 2d4 -> 2d6
            step = {"1d4": "1d6", "1d6": "1d8", "2d4": "2d6", "1d8": "1d10"}
            dmg = [step.get(x.split()[0], x.split()[0]) + " " + x.split()[1] for x in dmg]
            it.weapon_massive = "1d12"
            it.vampiric = 4 if epic else 2
            if hb >= 26:
                it.sr = 26
        it.dmg_bonus = dmg
        if "Knight of Dragon Down" in feats and epic:
            it.vs.append("1d6 Magical vs Dragons, Outsiders, Aberrations and Giants")        # feat text
        it.notes.append("the path's energy doesn't stack with a temporary essence")
    elif n == "Dark Claim on your target (Hex bonuses)":
        v = 2 if epic else 1
        if "Hex of Rust" in feats:
            it.ac.append(("dodge", v))
        if "Hex of Hallucination" in feats:
            it.ab_bonus = v
        if "Hex of Acedia" in feats:
            for k in ("Fort", "Ref", "Will"):
                it.saves[k] += v
            it.skills = {s: v for s in G.SKILLS}            # wiki Harbinger page: "+1 (+2 on 21+) to saves and skills"
        it.notes.append(f"while your Dark Claim is up (Hex of Rust AC, Hallucination AB, Acedia saves and skills: +{v})")
    elif n == "Death Knell (Improved Dark Claim kill)":
        it.ab_bonus = 2
        it.ac.append(("dodge", 2))
        for k in ("Fort", "Ref", "Will"):
            it.saves[k] += 2
        it.notes.append("for rounds equal to the slain creature's HD")
    elif n == "Atrocity kill bonus (Harbinger path)":
        if path == "Razor":
            it.ac.append(("dodge", 2))
            for k in ("Fort", "Ref", "Will"):
                it.saves[k] += 2
            it.skills = {"Discipline": 4, "Concentration": 4}
        elif path == "Seraph":
            it.ab_bonus, it.dmg_bonus = 2, ["2 physical"]
            it.skills = {"Discipline": 4}
            it.notes.append("+14% movement speed")
        elif path == "Crimson":
            it.notes.append("healed by the target's HD and damage reduction for 2 turns (DR 11/+6 at HD 27+)")
        it.notes.append("2 turns after an Atrocity kills your claimed target")


def _earthkin(n, it, nums, feats):
    """Earthkin Defender abilities (wiki Dwarven Defender page, 2026-11-26). Untested."""
    ed = nums.classes.get("Earthkin Defender", 0)
    tier = lambda base: 3 if f"Greater {base}" in feats else 2 if f"Improved {base}" in feats else 1 if base in feats else 0
    if n == "Defensive Stance":
        iron = "Iron Stance" in feats
        it.ab_bonus = 2 if iron else 1
        it.ac.append(("dodge", 4 if iron else 2))
        for k in ("Fort", "Ref", "Will"):
            it.saves[k] += 4 if iron else 2
        it.temp_hp = str((4 if iron else 2) * ed)
        mr = tier("Mounting Resistance")
        if mr:
            it.regen = max(it.regen, 3 * mr)
        it.notes.append(f"lasts {2 * ed} turns; slower movement" + (" (Iron Stance)" if iron else ""))
    elif n == "Banner (Earthkin Defender)":
        _banner(it, tier("Banner") or 1)
    elif n == "Safeguard":
        _safeguard(it, tier("Safeguard") or 1)
        it.notes.append("30 s, 2-minute cooldown, also on allies")
    elif n == "Aegis":
        it.temp_hp = str(6 * ed)
        it.notes.append("30 s, also on allies")     # "total class level" = Earthkin Defender levels (user)


def _size_note(size):
    v = SHAPES.SIZE_MOD[size]
    return f"; {size}: {v:+d} AB and AC, not on the character sheet" if v else ""


def _shape(it, nums, n):
    """Druid shapes (wiki Druid page): Str / Dex / Con replaced, dodge AC, the shape's attack and defences."""
    dr = nums.classes.get("Druid", 0)
    it.notes.append("polymorphed: +10 to your disguise (your Bluff or Perform, the higher), not to the skills themselves; Ki Barrier off; no epic spells")
    it.notes.append("keeps the bonuses of your armour, helmet and shield" + (", rings, amulet, cloak, belt and boots" if n == "Totem shape" else "")
                    + " (only the highest of each kind; all their AC is one deflection bonus); your weapon and gloves don't count")
    # the wiki (Druid and Shifter pages) says +10 Bluff and Perform in any polymorph. PGCC 2026-12-28, Druid 12, Cha 8, as a panther:
    # both skills stay -1, and their text says "Your current disguise skill is: 9" (-1 in human form)
    it.shape_size = "Medium"       # shapes.SIZE has the others
    if n == "Totem shape":
        ts = SHAPES.totem_shape(dr)
        if not ts:
            it.notes.append("needs Druid 5")
            return
        s, ac, hp = ts
        it.shape_abil = {"Str": s, "Dex": s, "Con": s}
        it.ac.append(("shape", ac))           # outside the dodge cap (PGCC: Druid 30 bear AC 46 = 10 + 14 + 22, in combat too)
        it.temp_hp = str(hp)
        # the wiki says only 20 dodge counts; in game all 22 did (attacks missed on 44, hit on 46 - user)
        it.notes.append("attacks unarmed")
        it.notes.append("the wiki says an ability bonus on an item replaces your totem's bonus to it (not counted here)")
        return
    if n.startswith("Animal shape: "):
        form, s, d, c, ac, hp = SHAPES.animal(n[14:], dr)
        it.shape_size = SHAPES.SIZE.get(form, "Medium")
        it.shape_abil = {"Str": s, "Dex": d, "Con": c}
        it.shape, it.own_weapon, it.temp_hp = form, True, str(hp)
        it.ac.append(("shape", ac))
        it.notes.append(f"{form}: claws and bite {SHAPES.SHAPE_HITS[form][1]} + Str" + _size_note(it.shape_size))
        if form not in SHAPES.CHECKED:
            it.notes.append("from the game's files, not checked in the PGCC yet")
        if dr < 5 and "Wild Shape" not in nums.feats:
            it.notes.append("needs Druid 5")
        elif dr < 12:
            it.notes.append("the stronger dire form comes at Druid 12")
        if nums.totem_boon():
            it.notes.append("Totem Druids turn into their totem instead: tick Totem shape")
        return
    if n.startswith("Elemental shape: "):
        lvl, s, d, c, ac, atk, imm, vul, regen, extra = SHAPES.ELEMENTAL[n[17:]]
        if "Monolithic" in n:
            it.ab_bonus = 3      # PGCC (user): not in the sheet's AB (Fire +34 = BAB 20 + Str 14); an "Attack Increased" effect
            it.notes.append("+3 AB: in the combat log, not on the sheet (Air: sheet +39, log +42)")
            if set(nums.classes) != {"Druid"}:
                it.notes.append("Monolithic shapes are for pure Druids")
        if dr < lvl:
            it.notes.append(f"needs Druid {lvl}")
        if SHAPES.HASTED.get(n[17:]):             # PGCC 2026-12-22, Druid 30: "Hasted", AC 43 = 10 + Dex 19 + 10 + 4
            it.ac.append(("dodge", 4))
            it.properties = list(getattr(it, "properties", []) or []) + ["Haste"]
            it.notes.append("hasted: +4 dodge AC and +1 attack a round")
    else:
        s, d, c, atk, extra = SHAPES.PLANT[n[13:]]
        it.own_weapon = True       # wiki Druid page: a magic staff, "so unarmed attack feats ... do not apply"
        it.ab_bonus = SHAPES.PLANT_AB[n[13:]]        # PGCC 2026-12-22: Shambling Mound +36 = BAB 16 + Str 15 + 5
        ac, regen = 20, 3
        imm, vul = SHAPES.PLANT_COMMON
        s, d, c = s + 2, d + 2, c + 2
    it.shape_abil = {"Str": s, "Dex": d, "Con": c}
    it.shape = n.split(": ", 1)[1]
    it.shape_size = SHAPES.SIZE.get(it.shape, "Medium")
    if it.shape_size != "Medium":
        it.notes.append(_size_note(it.shape_size)[2:])
    it.ac.append(("shape", ac))         # outside the dodge cap: PGCC 2026-12-22, the plants' AC = 10 + Dex + 20
    it.regen = max(it.regen, regen)
    it.immunities += [f"{k} {v}%" for k, v in imm.items()]
    it.vulnerable += [f"{k} {v}%" for k, v in vul.items()]
    it.notes.append(f"attack: {atk}")
    it.notes += extra


def _wrath(it, nums, feats):
    """Divine Wrath, Arelith (wiki Champion of Torm page and the feat text): at Divine Champion 5 / 10 / 15 / 20
    +1 / 2 / 3 / 4 AB, damage, saves and regeneration; DR 5/+3, 5/+3, 10/+4, 15/+5. Lasts 3 + level / 2 + Cha
    modifier rounds; 50-round cooldown, 2 less per hard Con modifier. From 15 it also applies Divine Might."""
    dc = nums.classes.get("Divine Champion", 0)
    tier = min(4, dc // 5)
    if not tier:
        return
    it.ab_bonus = tier
    it.dmg_bonus = [f"{tier} Divine"]
    for k in ("Fort", "Ref", "Will"):
        it.saves[k] += tier
    it.regen = max(it.regen, tier)
    it.dr.append({1: "5/+3", 2: "5/+3", 3: "10/+4", 4: "15/+5"}[tier])
    rounds = 3 + dc // 2 + max(0, nums.mods["Cha"])
    cd = max(0, 50 - 2 * max(0, (nums.hard["Con"] - 10) // 2))
    it.notes.append(f"lasts {rounds} rounds, cooldown {cd} rounds; a melee crit adds 2 s (3 s with 20/x3 weapons)")
    if dc >= 15:
        it.notes.append("also applies Divine Might (if you have it and the piety)")


def _rage(it, nums, feats):
    """Barbarian Rage, Arelith's rewrite (wiki Barbarian page): AB +1 (+2 at 12), -1 with hard Con under 16; weapon
    damage +2 / 3 / 4 / 5 / 6 / 7 / 8 at 1 / 7 / 14 / 21 / 24 / 27 / 30 (x1.5 two-handed, melee or throwing axes);
    Will +1 at 1, 4, 8 ... 28; physical immunity 5% at 4, 10% at 16 (-5% with hard Con under 16); temp HP 3 x
    Barbarian levels. Thundering Rage +1 attack per round; Mighty Rage regeneration = hard Con modifier."""
    bb = nums.barb_level() if hasattr(nums, "barb_level") else nums.classes.get("Barbarian", 0)   # + 2/3 Shaman
    if not bb:
        return
    low_con = nums.hard["Con"] < 16
    # AB and damage: + 1/3 of a Warpriest's Cleric levels (wiki Cleric page); the rest of the rage doesn't scale with them
    fight = nums.barb_fight_level() if hasattr(nums, "barb_fight_level") else bb
    it.ab_bonus = max(0, (2 if fight >= 12 else 1) - (1 if low_con else 0))
    it.rage_dmg = max(v for lvl, v in ((1, 2), (7, 3), (14, 4), (21, 5), (24, 6), (27, 7), (30, 8)) if fight >= lvl)
    it.saves["Will"] += sum(1 for x in (1, 4, 8, 12, 16, 20, 24, 28) if bb >= x)
    imm = (10 if bb >= 16 else 5 if bb >= 4 else 0) - (5 if low_con else 0)
    if imm > 0:
        for t in ("Bludgeoning", "Piercing", "Slashing"):
            it.immunities.append(f"{t} {imm}%")
    it.temp_hp = f"{3 * bb}"
    it.notes.append(f"weapon damage +{it.rage_dmg} (x1.5 two-handed; melee or throwing axes), +50% speed for 3 rounds")
    if low_con:
        it.notes.append("hard Con under 16: 1 AB and 5% immunity less")
    if "Thundering Rage" in feats:
        it.notes.append("Thundering Rage: +1 attack per round (stacks with Haste)")
    if "Mighty Rage" in feats:
        it.regen = max(it.regen, max(0, (nums.hard["Con"] - 10) // 2))
        it.notes.append("Mighty Rage: regeneration = hard Con modifier, rage 1 turn longer")


WARD_TYPES = ("Bludgeoning", "Piercing", "Slashing", "Acid", "Cold", "Electrical", "Fire", "Sonic", "Magical", "Divine",
              "Negative", "Positive")


def _knight(n, it, nums, feats):
    """Knight abilities (wiki Knight page, 2026-11-22), by the Knight's path."""
    kn = nums.classes.get("Knight", 0)
    path = next((p for p in ("Valiant", "Protector", "Vanguard") if f"Knight {p}" in feats), None)
    if n == "Rallying Cry":
        v = 1
        if path == "Valiant" and kn >= 7:
            v = max(1, min(3 if kn >= 10 else 2, nums.mods["Cha"]))
        it.ab_bonus, it.dmg_bonus = v, [f"{v} (Rallying Cry)"]
        it.notes.append("your Ward gets +2 more damage; instant, can't be dispelled (all Knight abilities)")
    elif n == "Inspire Courage (Knight)":
        v = 4 if path == "Protector" and kn >= 7 else 2
        for s in it.saves:
            it.saves[s] += v
        if kn:       # wiki Paladin page: the Epic Oath of Perseverance's gives +2 saves; it says nothing of regeneration
            it.regen = max(it.regen, 6 if path == "Protector" and kn >= 10 else 4 if path == "Protector" and kn >= 7 else 2)
        it.notes.append("removes fear" if kn else "removes negative effects, as Restoration")
    elif n == "Heroic Shield (you're a Knight 10's Ward)":
        for t in WARD_TYPES:
            it.immunities.append(f"{t} 10%")
        it.dr.append("1/+1")
        it.notes.append("a Knight Protector 7's Inspire Courage doubles it for 1 turn; Rallying Cry +2 more damage")
    elif n == "Final Stand (Knight 10 path bonus)":
        if kn < 10 or path not in ("Valiant", "Protector"):
            it.notes.append("only Knight Valiant / Protector 10 add a buff (Vanguard 10 immobilizes enemies)")
        elif path == "Valiant":
            it.regen = max(it.regen, 10)
            it.notes.append("Knight Valiant 10: +10 regeneration for 1 turn (you and allies)")
        else:
            for t in ("Acid", "Cold", "Electrical", "Fire"):
                it.immunities.append(f"{t} 20%")
            it.dr.append("5/+10")
            it.notes.append("Knight Protector 10: 1 turn (you and allies)")
    else:
        it.notes.append("your Oath target: -2 AC, provoked to attack you")
        if path == "Valiant":
            it.vs.append(f"{1 + kn // 5} Magical vs your Oath target's race (you and allies)")
        elif path == "Protector":
            it.notes.append(f"the target: -{kn // 5} AB, +{2 * kn}% spell failure")
        elif path == "Vanguard":
            it.notes.append(f"the target takes +{5 + kn}% damage of all types (vulnerability)")


def _mounted(it, nums, feats):
    """Riding: Mounted Combat gives +1 melee AB and dodge AC of (hard Ride ranks + Cavalier levels) / 7, max 4;
    Tumble gives no AC while riding; -50 to the riding-penalty skills; 10% arcane spell failure
    without Mounted Combat. (Longbow / Heavy Crossbow -8 AB is in the attack.)"""
    ride = nums.hard_ranks("Ride")
    race = (nums.p.race() or {}).get("name", "")
    if race in NO_MOUNT_RACES or "Half-Giant" in race:
        it.notes.append(f"{race} can't ride (wiki Riding page)")
    if race in GOBLINS and not (nums.classes.get("Cavalier") or nums.classes.get("Knight")):
        it.notes.append("goblins ride only with a Cavalier's or Knight's Summon Mount")
    if ride < 6:
        it.notes.append(f"riding needs 6 hard ranks of Ride (you have {ride})")
    if "Mounted Combat" in feats:
        it.melee_ab = 1          # melee only (Arelith), and a feat's bonus: outside the +20 cap
        cav = nums.classes.get("Cavalier", 0)
        v = min(4, (ride + cav) // 7)
        if v:
            it.ac.append(("dodge", v))
        it.notes.append(f"Ride AC: ({ride} Ride + {cav} Cavalier) / 7 = {v} dodge (max 4)")
    else:
        it.asf = 10
        it.notes.append("without Mounted Combat: no Ride AC or +1 AB, and 10% arcane spell failure")
    for s in MOUNT_SKILL_PENALTY:
        it.skills[s] = -50
    it.mounted = True


def best_caster_level(nums):
    """The CL buffs use when none is typed: the build's highest caster level (character level if it casts nothing)."""
    import casting
    cls = getattr(nums, "classes", {})
    levels = [v[0] for v in casting.all_caster_levels(cls, getattr(nums, "feats", set())).values()]
    return max(levels) if levels else nums.level


# buffs that read an ability or a skill: Buffed makes them again once the other buffs are on (bb_numbers)
READS_BUFFED = ("Bard Song: ", "Divine Might", "Divine Shield", "Rallying Cry", "Divine Wrath", "Epic Second Wind", "Ioun stone (")


def _two_handed(nums):
    """Is the main hand's weapon two-handed for the character's size?"""
    w = nums.gear.weapon("Main hand")
    return bool(w) and w["size"] > nums.size and not w["double"] and not set(w["groups"]) <= {"Missile", "Thrown"}


def _power_mastery(it, nums):
    """Highlander's Power Attack Mastery (feat text and wiki Ranger page): with a two-handed weapon in either Power Attack,
    Favored Enemy bonus / 3 less AB penalty and 1% physical immunity a point; from Ranger 28 bonus / 2 and 2%. PGCC (user,
    2026-12-25): immunity 12% at Ranger 28, 14% at 30; AB -7 at 28 (sheet 26 -> 18, log +19: the sheet drops the two-handed +1
    beside an AB buff);
    one-handed weapons held in both hands (-twohand) aren't counted."""
    lv = nums.ranger_level()
    if nums.ranger_path() != "Highlander" or lv < 16 or not _two_handed(nums):
        return
    fe, best = nums.fe_bonus(), lv >= 28
    it.ab_bonus = min(0, it.ab_bonus + fe // (2 if best else 3))
    it.immunities += [f"{t} {fe * (2 if best else 1)}%" for t in ("Bludgeoning", "Piercing", "Slashing")]
    it.notes.append("Highlander's Power Attack Mastery: less AB penalty, physical immunity")


def items(state, nums):
    """Pseudo-items for the active buffs. `nums` is the Geared numbers (class levels, feats, Cha, gear...)."""
    cl = state.get("cl") or best_caster_level(nums)
    out = []
    names = active(state)
    feats = nums.feats
    path = cleric_path(feats)
    weapon = nums.gear.items.get("Main hand") if hasattr(nums.gear, "items") else None
    magical = bool(weapon and weapon.is_magical())

    def make(name):
        it = G.Item("Buff", "", name)
        out.append(it)
        return it

    for n in names:
        it = make(n)
        if n in RESTRICTED and magical:
            it.notes.append("restricted enchantment: your weapon is already magical, so it doesn't take")
            continue
        if n in FRIEND:
            _friend(n, it, nums, state)
        elif n == "Haste":
            if any(SHAPES.HASTED.get(x.split(": ", 1)[-1]) for x in names if x.startswith("Elemental shape: ")):
                it.notes.append("the shape is hasted already: Haste doesn't add to it")
                continue
            it.ac.append(("dodge", 4))
            it.notes.append("+1 attack per round")
        elif n == "Mage Armor":
            it.ac += [("natural", 1), ("dodge", 1), ("deflection", 1), ("armour", 1)]
        elif n == "Greater Mage Armor":
            it.ac += [("deflection", 2), ("armour", 2), ("natural", 2), ("dodge", 2)]
        elif n == "Epic Mage Armor":
            it.ac += [("deflection", 5), ("armour", 5), ("natural", 5), ("dodge", 5)]
        elif n == "Shield":
            it.ac.append(("deflection", 4))
            # Force damage reduction (wiki Shield page): 1/-, Spell Focus (Abjuration) 3/-, Greater 6/-, Epic 12/-,
            # Epic as an Abjuration specialist 16/-; the Protection domain raises the minimum to 3/-
            tier = next((t for t, x in ((3, "Epic "), (2, "Greater "), (1, "")) if f"{x}Spell Focus (Abjuration)" in feats), 0)
            if getattr(nums.p.b, "school", None) == "Abjuration" and nums.classes.get("Wizard"):
                tier += 1            # wiki Wizard page: the specialist counts as having the next feat, with any focus or none
            f = (1, 3, 6, 12, 16)[tier]
            if _domain(nums, "Protection"):
                f = max(f, 3)
            it.resist.append(f"Force {f}/-")
        elif n == "Stoneskin":
            if _domain(nums, "Earth"):        # Earth domain: empowered, damage reduction x1.5
                it.dr.append("15/+5")
                it.notes.append("Earth domain: empowered (x1.5), absorbs up to 150")
            else:
                it.dr.append("10/+5")
        elif n in ("Improved Invisibility", "Displacement"):
            it.concealment = 50
            if n == "Improved Invisibility" and _specialist(nums, feats, "Illusion", "Epic"):
                it.concealment = 50 + max(0, min(5, cl - 25))      # wiki Wizard page: +1% per caster level past 25
        elif n == "Tenser's Transformation":
            it.bab_fighter = True
            it.saves["Fort"] += 5
            # the spell's text (game files, 2026-12-25): +1 Str and Dex per Transmutation focus, Wizard level d6 HP
            foci = sum(f"{x}Spell Focus (Transmutation)" in feats for x in ("", "Greater ", "Epic "))
            if foci:
                it.abilities.update({"Str": foci, "Dex": foci})
            if nums.classes.get("Wizard"):
                it.temp_hp = f"{nums.classes['Wizard']}d6"
            if _specialist(nums, feats, "Transmutation", "Epic"):       # wiki Wizard page
                it.ab_bonus = nums.classes["Wizard"] // 10
                it.abilities.update({"Str": foci + 1, "Dex": foci + 1})
                it.temp_hp = str(6 * nums.classes["Wizard"])        # PGCC (user, 2026-12-25): 84 -> 210 at 21, 120 -> 300 at 30
                it.notes.append("Transmutation specialist: +1 AB per 10 Wizard levels, +1 Str and Dex, full bonus HP")
        elif n == "Barkskin (spell)":
            it.ac.append(("natural", _barkskin(cl)))
        elif n == "Barkskin (wand, +4)":
            it.ac.append(("natural", 4))
        elif n == "Barkskin (potion, +3)":
            it.ac.append(("natural", 3))
        elif n == "Shield of Faith":
            it.ac.append(("deflection", min(5, 2 + cl // 6)))
        elif n == "Magic Vestment (armour)":
            if nums.gear.worn("Armour"):
                it.ac.append(("armour", _cl_div(cl, 3)))
            else:
                it.notes.append("no armour worn")
        elif n == "Magic Vestment (shield)":
            if nums.gear.shield():
                it.ac.append(("shield", _cl_div(cl, 3)))
            else:
                it.notes.append("no shield worn")
        elif n == "Divine Favor":
            if path == "Cloistered":
                it.saves["Will"] += 1
            elif path == "Healer":
                it.saves["Fort"] += 1
            elif path == "Defiler":
                it.saves_vs.append("+1 vs Death Magic")
            else:
                v = _cl_div(cl, 3)
                it.ab_bonus, it.dmg_bonus = v, [f"{v} Magical"]
        elif n == "Divine Power":
            bab, hp, abil, mode = DP[path]
            if bab == "full":
                it.bab_fighter = True
                it.notes.append("extra attacks (up to 4 a round) in combat")
            elif bab == "half":
                it.ab_bonus = max(0, (nums.fighter_bab() - nums.p.bab(nums.level)) // 2)
            if hp:
                it.temp_hp = f"{hp * cl}"
            it.raise_abil = (abil, mode)
            if path == "Healer":
                it.resist.append(f"Physical {max(1, cl // 6)}/-")
        elif n == "Bless":         # the spells' texts: Bless also +1 Will vs fear, Aid +1 to all saves vs fear
            it.ab_bonus = 1
            it.saves_vs.append("+1 Will vs Fear")
        elif n == "Prayer":
            it.ab_bonus, it.dmg_bonus = 1, ["1 physical"]
            for s in it.saves:
                it.saves[s] += 1
            G.Item._skill("Lore")
            it.skills = {s: 1 for s in G.SKILLS}
        elif n == "Aid":
            it.ab_bonus, it.temp_hp = 1, "1d8"
            it.saves_vs.append("+1 vs Fear")
        elif n == "War Cry":
            it.ab_bonus, it.dmg_bonus = 2, ["2 physical"]
        elif n == "Battletide":
            it.ab_bonus, it.dmg_bonus = 2, ["2 physical"]
            for s in it.saves:
                it.saves[s] += 2
        elif n == "Protection from Spells":
            it.saves_vs.append("+10 vs Spells" if _specialist(nums, feats, "Abjuration", "Greater") else "+8 vs Spells")
        elif n == "Good Hope":      # the spell's text; Enchantment specialist: wiki Wizard page, and
            # PGCC (user, 2026-12-25): 16 Leadership ranks: +3 saves and skills, +1 AB, +1 Magical damage; without: +2, no AB
            v = 2
            if _specialist(nums, feats, "Enchantment", "Epic"):
                lead = nums.p.b.skills.get("Leadership", 0) // 15
                v += min(2, lead)
                it.ab_bonus = min(2, lead)
                it.dmg_bonus = [f"{min(2, lead)} Magical"] if lead else []
            for s in it.saves:
                it.saves[s] += v
            it.skills = {s: v for s in G.SKILLS}
        elif n == "Blood Frenzy":
            if "Ranger" in nums.classes:
                it.dmg_bonus = ["1d4 Bleeding"]
                it.saves["Ref"] -= 3            # KenC's patch: Rangers suffer the normal debuffs
                it.ac.append(("dodge", -2))
                it.notes.append("Ranger: the bleed, on the weapon held when cast, and the usual -3 Reflex, -2 AC")
            else:
                sf, gsf, esf = (f"{x}Spell Focus (Transmutation)" in feats for x in ("", "Greater ", "Epic "))
                it.ab_bonus = 3 if esf else 2
                it.dmg_bonus = [f"{3 if gsf or esf else 2} physical"]
                it.saves["Will"] += 3 if (sf or gsf or esf) else 2
                it.saves["Ref"] -= 3
                it.ac.append(("dodge", -2))
        elif n == "Blade Thirst":
            it.weapon_enh = min(5, 2 + max(0, cl - 11) // 5)
            if nums.classes.get("Ranger"):       # spell text: in a Ranger's hands, as much regeneration on every hit
                v = it.weapon_enh
                if nums.ranger_path() == "Highlander":           # feat text: x1.5 at 21, wiki: 2d8 massive criticals at 24
                    if nums.ranger_level() >= 21 and _two_handed(nums) and {"Power Attack", "Improved Power Attack"} & set(names):
                        v = v * 3 // 2
                    if nums.ranger_level() >= 24:
                        it.weapon_massive = "2d8"
                it.vampiric = v
        elif n == "Greater Magic Weapon":
            it.weapon_enh = min(5, max(1, (cl + 3) // 4))
        elif n == "Magic Weapon":
            it.weapon_enh = 1
        elif n == "Bless Weapon (Paladin)":
            it.weapon_enh = _bless_paladin(cl)
            # the spell's text and PGCC (user, 2026-12-25, Paladin 12, 13, 16, 17, 18): undead, outsiders at 13, dragons at 18
            bd = _bless_dice(feats)
            it.vs = [f"{bd} Divine vs Undead"] + \
                ([f"{bd} Divine vs Outsiders (Imps, Gloamings, Giths too)"] if cl >= 13 else []) + \
                ([f"{bd} Divine vs Dragons"] if cl >= 18 else [])
        elif n == "Holy Sword":
            # spell text: "when wielded by a Paladin, acts like a +5 holy weapon ... spell resistance of 16"; the Oaths' parts:
            # wiki Paladin page and feat texts. Not tested in game
            if not nums.classes.get("Paladin"):
                it.notes.append("only works in a Paladin's hands")
                continue
            it.weapon_enh, it.sr = 5, 16
            if "Epic Oath of Vengeance" in feats:
                it.vs = ["1d6 Divine vs Evil"]
            if "Epic Oath of Reckoning" in feats:
                it.regen = max(it.regen, 5)
            it.notes.append("melee weapons; dispels magic on hit; a round a level")
        elif n == "Bless Weapon (scroll, +3)":
            it.weapon_enh = 3
        elif n == "Bless Weapon (Sun domain)":
            it.dmg_bonus, it.vs = ["1d8 Fire"], ["1d8 Divine vs Undead"]     # every "vs" of Bless Weapon is divine (user, 2026-12-22)
        elif n == "Bless Weapon (Moon domain)":
            it.vs = ["2d6 Divine vs Undead", "2d6 Divine vs Shapechangers"]
        elif n == "Keen Edge":
            ab, mc = _keen_table(nums.level)
            it.weapon_keen, it.weapon_attack, it.weapon_massive = True, ab, mc
        elif n in ("Elemental Weapon", "Darkfire"):
            ab, dmg = _hd_table(nums.level)
            it.weapon_attack, it.dmg_bonus = ab, [f"{dmg} Fire"]
        elif n == "Deafening Clang":
            if _domain(nums, "War"):     # War domain, in game (user, 2026-11-26): d4 / d6 / d8 / d10 / d12 at CL 1 / 7 / 14 / 21 / 28
                it.dmg_bonus = [f"1d{4 + 2 * sum(1 for x in (7, 14, 21, 28) if cl >= x)} Sonic"]
            else:
                it.dmg_bonus = ["1d4 Sonic" if cl < 14 else "1d6 Sonic" if cl < 21 else "1d8 Sonic" if cl < 28 else "1d10 Sonic"]
        elif n == "Bull's Strength (Blackguard)":
            # wiki Blackguard page: always +4 Str (not 1d4+1); turns per CL, hours per CL from Blackguard 10.
            # Stacks with the spell or a potion (user, in game: +5 potion + 4 = +9), inside the +12 cap
            it.abilities["Str"] = 4
            it.notes.append("also on your first summon (not familiars)")
        elif n == "Aura of Despair (on enemies)":
            it.notes.append("enemies in the aura: -2 to all saves for 1 turn (aura lasts 15 turns)")
        elif n == "Corrupt Weapon":
            # tested on PGCC (user, 2026-11-25; the feat text is wrong, the wiki page right): +1 + 1 per 5
            # Blackguard levels (6: +2, 10: +3, 15: +4, 20: +5), Unholy Accuracy (20) +1 more = +6;
            # 2d6 divine vs Outsiders at 7 (sheet: Imps, Gloamings, Giths, Outsiders), vs Dragons at 12;
            # 2d6 vs Good at 16 in a physical type the weapon hasn't (battleaxe: Piercing). Not restricted.
            bg = nums.classes.get("Blackguard", 0)
            it.weapon_enh = 1 + bg // 5 + (1 if "Unholy Accuracy" in feats else 0)
            wbase = ((getattr(nums.p.b, "gear", None) or {}).get("Main hand") or {}).get("base", "")
            own = G.weapon_damage_type(wbase) if wbase else ""
            good = next((t for t in ("Piercing", "Slashing", "Bludgeoning") if t not in own), "physical")
            it.vs = (["2d6 Divine vs Outsiders (Imps, Gloamings, Giths too)"] if bg >= 7 else []) + \
                (["2d6 Divine vs Dragons"] if bg >= 12 else []) + ([f"2d6 {good} vs Good"] if bg >= 16 else [])
        elif n == "Mounted":
            _mounted(it, nums, feats)
        elif n == "Barbarian Rage":
            _rage(it, nums, feats)
        elif n == "Blinding Speed":
            it.ac.append(("dodge", 4))
            it.notes.append("+1 attack per round, +50% movement speed (3 turns; Haste replaces it)")
        elif n.startswith("Bard Song: "):
            _song(it, nums, feats, n[11:])
        elif n.startswith("Ioun stone ("):
            _ioun(it, nums, n[12:n.index(")")])
        elif n in ("Rallying Cry", "Inspire Courage (Knight)", "Oath of Wrath (on your target)",
                   "Heroic Shield (you're a Knight 10's Ward)", "Final Stand (Knight 10 path bonus)"):
            _knight(n, it, nums, feats)
        elif n.startswith("Imbue Weapon: ") and hasattr(nums, "imbue_tier"):
            # wiki Spellsword page: weapon +1 AB a 6 Spellsword levels; damage by level and hard Int (24 h)
            ss = nums.classes.get("Spellsword", 0)
            it.weapon_attack = ss // 6
            t = nums.imbue_tier(13)
            if t >= 0:
                it.dmg_bonus = [f"{('1d4+1', '1d6+1', '1d8+1', '2d4+2', '2d6+2', '2d8+2')[t]} {n[14:]}"]
            it.notes.append("melee weapons only (not gloves); shared damage types with essences: the higher counts")
        elif n.startswith("Imbue Armor: ") and hasattr(nums, "imbue_tier"):
            ss, el = nums.classes.get("Spellsword", 0), n[13:]
            if ss // 6:
                it.ac.append(("armour", ss // 6))
            hi = nums.hard["Int"]
            lv_t = (ss >= 10) + (ss >= 15) + (ss >= 20) + (ss >= 25)
            int_t = (hi >= 15) + (hi >= 16) + (hi >= 17) + (hi >= 18)
            t = min(lv_t, int_t)
            if t:
                it.immunities.append(f"{el} {(5, 10, 20, 30)[t - 1]}%")
                it.resist.append(f"{el} {(2, 5, 10, 15)[t - 1]}/-")
            if ss >= 26:
                m = max(0, (hi - 10) // 2)
                it.notes.append(f"Greater Imbue Armor: attackers take {m} {el.lower()}" + (" + 1d8" if el == "Acid" else ""))
                if el == "Cold":
                    it.ac.append(("dodge", 1))
                elif el == "Fire":
                    it.ab_bonus = 1
                elif el == "Electrical":
                    it.notes.append("+20% movement speed")
                elif el == "Negative":
                    it.regen = max(it.regen, min(5, m))
        elif n.startswith("Imbue Shield: ") and hasattr(nums, "imbue_tier"):
            # wiki Spellsword page, Abjurant Champion: +1 +1 per 8 levels, DR 5/+(hard Int mod + 1, at most 4; the feat text
            # leaves the + 1 out), half of Imbue Armor's immunity and resistance. Not tested; halves are rounded down
            ss, el, hi = nums.classes.get("Spellsword", 0), n[14:], nums.hard["Int"]
            if not nums.gear.shield():
                it.notes.append("no shield worn")
                continue
            it.ac.append(("shield", 1 + ss // 8))
            it.dr.append(f"5/+{max(1, min(4, (hi - 10) // 2 + 1))}")
            t = min((ss >= 10) + (ss >= 15) + (ss >= 20) + (ss >= 25), sum(1 for x in (15, 16, 17, 18) if hi >= x))
            if t:
                it.immunities.append(f"{el} {(2, 5, 10, 15)[t - 1]}%")
                it.resist.append(f"{el} {(1, 2, 5, 7)[t - 1]}/-")
            it.notes.append("uses an Imbue Weapon charge")
        elif n == "Sprint (Skirmisher 21)":        # feat text, Relentless Motion: 1 + FE bonus / 3 dodge AC while sprinting
            if nums.ranger_level() >= 21:
                it.ac.append(("dodge", 1 + nums.fe_bonus() // 3))
                it.notes.append("only while you sprint")
            else:
                it.notes.append("Relentless Motion needs Ranger 21")
        elif n == "Deflect (Martial Katas)":       # feat texts: +2 dodge AC and -2 AB for 1 round; Improved Katas +1 AC
            it.ac.append(("dodge", 2 + ("Improved Katas" in feats)))
            it.ab_bonus = -2
            it.notes.append("1 round")
        elif n == "Remove Disease (Oath of the Ancients)":
            it.ac.append(("natural", 5 if "Epic Oath of the Ancients" in feats else 4))          # feat texts
        elif n == "Tymora's Smile":                # feat text: +2 to all saves for 5 turns, on you or a target
            for k in it.saves:
                it.saves[k] += 2
        elif n == "True Strike":                   # spell text: +20 attack for 9 seconds
            it.ab_bonus = 20
            it.notes.append("9 seconds" + ("; +1 attack a round (80% Spellsword)" if nums.true_strike_attack() else ""))
        elif n == "Predator":                      # spell text; the Wild-Stalker's dice: feat text
            foci = [x for x in ("", "Greater ", "Epic ") if f"{x}Spell Focus (Necromancy)" in feats]
            big = 2 if {"Greater ", "Epic "} & set(foci) else len(foci)
            it.concealment = 20 + 5 * big
            it.notes.append(f"+{30 + 5 * big + (10 if 'Epic ' in foci else 0)}% movement speed")
            if "Ranger Spec: Wild-Stalker" in feats and nums.ranger_level() >= 12:
                it.properties = [f"Sneak Attack {nums.ranger_level() // 10}d6"]
        elif n == "Shadow Evade":
            ev = nums.shadow_evade() if hasattr(nums, "shadow_evade") else None
            if ev:
                it.concealment = ev[0]
                it.ac.append(("dodge", ev[1]))
                it.dr.append(ev[2])
                sd = nums.shadow_level()
                it.skills = {"Hide": sd // 2, "Move Silently": sd // 2}
                it.notes.append("+Shadowdancer level / 2 more Hide and Move Silently (Shadow Magic: with half your "
                                "arcane levels); turns off Divine Shield and Divine Might")
        elif n == "Empty Body":
            bt = nums.monk_tier("Body") if hasattr(nums, "monk_tier") else 2
            it.concealment = {3: 50, 4: 50, 5: 57}.get(bt, 30)
            if bt >= 4:
                it.notes.append("80% concealment vs ranged attacks")
        elif n in ("Divine Shield", "Divine Might") and nums.divine_feat_off(n):
            it.notes.append(nums.divine_feat_off(n))
        elif n == "Divine Shield":
            # wiki Feat changes: half with Epic Dodge; Epic Oath of Reckoning: +2 with a shield (feat text)
            v = max(0, nums.mods["Cha"])
            if "Epic Oath of Reckoning" in feats and nums.gear.shield():
                v += 2
                it.notes.append("+2 from the Epic Oath of Reckoning with a shield")
            if "Epic Dodge" in feats:
                v //= 2
                it.notes.append("halved: you have Epic Dodge")
            it.ac.append(("dodge", v))
        elif n == "Totem shape" or n.startswith(("Animal shape: ", "Elemental shape: ")) or n.startswith("Plant shape: "):
            _shape(it, nums, n)
        elif n == "Red Harvest empowerment (10 Blood Stacks)":
            # wiki Hemomancer page: by hard Cha and caster level - (Cha, CL, dodge, regen, physical immunity %)
            cha, cl_ = nums.hard["Cha"], nums.classes.get("Hemomancer", 0)
            row = next(((d, r, p) for c_, l_, d, r, p in ((26, 20, 3, 3, 5), (24, 20, 3, 2, 5), (22, 15, 2, 2, 4),
                                                          (20, 10, 2, 1, 3), (18, 5, 1, 1, 2), (16, 0, 1, 1, 0))
                        if cha >= c_ and cl_ >= l_), None)
            if not row:
                it.notes.append("needs hard Cha 16")
            else:
                d, r, p = row
                if not nums.no_invoker_dodge():
                    it.ac.append(("dodge", d))
                it.regen = max(it.regen, r)
                if p:
                    it.immunities += [f"{t} {p}%" for t in ("Bludgeoning", "Piercing", "Slashing")]
                it.notes.append("2 hours (longer if Red Harvest kills); plus fast healing for 1d4 + 1 rounds by the target's "
                                "HD: 1 / 3 / 5 / 7 / 10 / 15 at HD 1 / 5 / 10 / 15 / 20 / 25+ (twice as fast, half as long "
                                "on a kill; in game: 15 a round from a level 30 target)")
        elif n.startswith("Epic Second Wind"):     # wiki Fighter page: by the HP left when you use it
            v = 2 if "under 25%" in n else 1
            it.ab_bonus, it.dmg_bonus = v, [f"{v} physical"]
            fi, con = nums.classes.get("Fighter", 0), max(0, nums.mods["Con"])
            it.regen = 5 if v == 2 else 10
            it.notes.append(f"heals {'100' if v == 2 else '75'}% of Second Wind ({fi * con} HP); the regeneration lasts 5 rounds")
        elif n in ("Weapon Hex: Mortality", "Dark Claim on your target (Hex bonuses)", "Death Knell (Improved Dark Claim kill)",
                   "Atrocity kill bonus (Harbinger path)"):
            _harbinger(n, it, nums, feats)
        elif n in ("Defensive Stance", "Banner (Earthkin Defender)", "Safeguard", "Aegis"):
            _earthkin(n, it, nums, feats)
        elif n == "Dirge of Harvest":          # Dirgesinger page / the feat text
            dg = nums.classes.get("Dirgesinger", 0)
            it.vampiric = dg // 2                 # feat text: "1 point of Vampiric Regen per 2 Dirgesinger levels"
            it.dmg_bonus = [f"{1 + dg // 5} Magical"]
            it.notes.append(f"on cast {1 + 2 * dg}d6 Entropy to enemies, part healed back")
        elif n == "Dirge of Reprisal":
            dg = nums.classes.get("Dirgesinger", 0)
            it.notes.append(f"attackers take 1d4 + {dg} magic damage; absorbs the next spell cast on you within 3 rounds")
        elif n == "Divine Wrath":
            _wrath(it, nums, feats)
        elif n == "Divine Might":
            oath = 2 if "Epic Oath of Vengeance" in feats else 0         # feat text: +2 (+3 two-handed)
            it.dmg_bonus = [f"{max(0, nums.mods['Cha']) + oath} Divine (Cha{' + 2, oath' if oath else ''})"]
        elif n == "Power Attack":
            it.ab_bonus, it.dmg_bonus = -5, ["5 physical"]
            _power_mastery(it, nums)
        elif n == "Improved Power Attack":
            it.ab_bonus, it.dmg_bonus = -10, ["10 physical"]
            _power_mastery(it, nums)
        elif n == "Expertise":
            it.ab_bonus = -5
            it.ac.append(("dodge", 5))
        elif n == "Improved Expertise":
            it.ab_bonus = -10
            it.ac.append(("dodge", 10))
        elif n in ABILITY_SPELLS:
            it.abilities[ABILITY_SPELLS[n]] = zoo_max(feats, nums, n)
            if n == "Bull's Strength" and _domain(nums, "Strength"):
                it.notes.append("Strength domain: empowered, the cap x 1.5")
    out += [custom_item(e) for e in custom_on(state)]
    # potions and other soft ability bonuses typed in ("zoo potions", Skleen...)
    pots = {a: int(v) for a, v in (state.get("potions") or {}).items() if v}
    if pots:
        it = make("Potions")
        it.abilities = pots
    return out
