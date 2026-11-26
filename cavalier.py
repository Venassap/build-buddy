"""Arelith's Cavalier: Spirited Charge, mounts and bull rush (wiki Cavalier page and the Cavalier Overhaul
Spreadsheet v3.2 linked from it, read 2026-11-25). Not tested in game yet.
"""

# the Cavalier's weapons (Cavalier Weapon Proficiency): they also get the bigger Spirited Charge multiplier.
# Names as in the weapon table (data/wiki/weapons.json).
CAV_WEAPONS = {"Bastard Sword", "Cavalry Axe", "Cavalry Hammer", "Cavalry Sword", "Heavy Flail", "Katana", "Lance",
               "Mace (Light Mace)", "Light Flail", "Morningstar", "Naginata", "Nodachi", "Pike", "Scythe", "Spear",
               "Wakizashi", "War Mace"}
SIZE_EXCEPTIONS = {"Light Flail", "Spear"}      # may charge though smaller than you
D20_WEAPONS = {"Lance", "Spear"}                # charge with 1d20 instead of the weapon's dice

# by Cavalier level: (mounted AB, on-foot AB, non-cavalry weapon AB, daze / stun / bull rush seconds)
TIERS = {1: (2, 0, 0, 0.5), 4: (3, 1, 1, 1.0), 7: (4, 2, 1, 1.5), 10: (5, 3, 2, 2.0)}


def tier(cav):
    t = max([k for k in TIERS if cav >= k] or [0])
    return (t,) + TIERS[t] if t else None


def charge_damage(cav, char_level, str_mod, dex_mod, weapon, dmg_type, two_handed, dice_avg, twohand_mode=False):
    """(average charge damage, [(why, amount)]) at full momentum, as the spreadsheet works it out:
    Cavalier levels x 4 (x 5 with a cavalry weapon) + other levels x 4 + Str modifier x (4, +1 slashing or
    piercing, +1 two-handed) + Dex modifier at half that rate + the weapon's dice (1d20 for Lance and Spear).
    Piercing/Slashing counts as slashing/piercing; Bludgeoning/Piercing as bludgeoning."""
    cav_weapon = weapon in CAV_WEAPONS
    sp = ("Slashing" in dmg_type or "Piercing" in dmg_type) and "Bludgeoning" not in dmg_type
    sm = 4 + (1 if sp else 0) + (1 if two_handed else 0)
    parts = [(f"Cavalier {cav} x {5 if cav_weapon else 4}" + (" (cavalry weapon)" if cav_weapon else ""),
              cav * (5 if cav_weapon else 4))]
    if char_level > cav:
        parts.append((f"other levels {char_level - cav} x 4", (char_level - cav) * 4))
    parts.append((f"Str {str_mod:+d} x {sm}" + (" (slashing/piercing" if sp else " (") +
                  (", two-handed)" if two_handed else ")").replace(" ()", ""), str_mod * sm))
    if twohand_mode:
        # in game (Fighter 20 / Cavalier 10, 31 charges): a one-handed weapon held in both hands by Arelith's
        # two-handed mode (empty off hand) adds the Str modifier once more. Cavalry Hammer with a shield: 165-169 =
        # the spreadsheet exactly; without: 172-178. The Longsword (can't be two-handed) = the spreadsheet.
        parts.append((f"Str {str_mod:+d} again (two-handed mode, in game)", str_mod))
    if dex_mod:
        parts.append((f"Dex {dex_mod:+d} x {sm / 2:g}", dex_mod * sm / 2))
    parts.append(("1d20" if weapon in D20_WEAPONS else "weapon dice", 10.5 if weapon in D20_WEAPONS else dice_avg))
    return int(sum(v for _, v in parts) + 0.5), parts


def crit_factor(mult):
    """A "devastating charge" (the charge's own critical: its own roll in the weapon's threat range, no
    confirmation, not tied to the attack's crit). 100% + 25% per multiplier step above x1: x2 125%, x3 150%
    (in game, debug "Charge Crit Multiplier"); x4 175%. The spreadsheet's 150% / 175% rows are Weapon Master
    builds, whose Increased Multiplier adds one step (its header row says 125% for a plain weapon)."""
    return 1 + 0.25 * (max(2, mult) - 1)


# In game the full charge damage ("before recalculation") lands at 30% (hit at once) up to about 60% (after
# building momentum): Cavalry Hammer 178 -> 106, Cavalry Sword 182 -> 108, an instant hit 182 -> 65.
MOMENTUM = (0.30, 0.60)
COOLDOWN = 30          # seconds (log: "Spirited Charge has a timer of 30 seconds")


def size_ok(weapon, weapon_size, creature_size):
    return weapon in SIZE_EXCEPTIONS or weapon_size >= creature_size


# ---------------------------------------------------------------- mounts
ARCANE_MOUNT = ("Invoker", "Spellsword", "Sorcerer", "Wizard")
WILD = ("Barbarian", "Druid", "Ranger", "Shaman")
EVIL_CLASS = ("Blackguard", "Cleric", "Divine Champion", "Favored Soul", "Elementalist", "Harbinger", "Hemomancer",
              "Knight", "Spellsword", "Sorcerer", "Warlock", "Wizard")
REALLY_EVIL = {"Cleric": 1, "Blackguard": 10, "Divine Champion": 10, "Favored Soul": 1, "Harbinger": 21,
               "Knight": 7, "Warlock": 21}
GOOD_CLASS = ("Cleric", "Divine Champion", "Favored Soul", "Knight", "Liberator", "Paladin")
REALLY_GOOD = {"Cleric": 1, "Divine Champion": 10, "Favored Soul": 1, "Knight": 7, "Liberator": 10, "Paladin": 21}
# "Underdark character" on the wiki: the user's best guess (2026-11-26) - races that start in Andunor with
# Undercommon and no surface start. Halflings / gnomes (Svirfneblin) and Hobgoblins have their own mount first.
UNDERDARK = ("Svirfneblin", "Gloaming", "Bugbear", "Drow", "Duergar", "Goblin", "Grodd Goblin", "Hobgoblin", "Kobold",
             "Gnoll", "Orog", "Ogre", "Minotaur", "Imp", "Troglodyte", "Derro")
# can't ride at all (wiki Riding page "Custom Races and Mounts"); goblins only on a Cavalier's / Knight's own mount
NO_RIDE = ("Firbolg", "Gnoll", "Half-Giant", "Imp", "Kenku", "Kobold", "Minotaur", "Ogre", "Troglodyte")
ALL_MOUNTS = ("Saddled Palfrey", "Courser", "Thoroughbred Courser", "Destrier", "Plated Destrier", "Riding Dog",
              "White Wolf", "Red Wolf", "Wild Horse", "Deer", "Worg", "Dreadsteed", "Boar", "Saddled Boar",
              "Armored Boar", "Arcane Steed", "Enhanced Arcane Steed", "White Charger", "Plated White Charger",
              "Saddled Nightmare", "Armored Nightmare", "Nightmare", "Grey Hound", "White Hound", "Black Hound")


def cant_ride(race):
    return any(x in race for x in NO_RIDE)


def mount_tier(classes):
    """Cavalier + Knight levels: 1-3 Common (120% speed), 4-6 Rare (130%), 7+ Unique (140%)."""
    lv = classes.get("Cavalier", 0) + classes.get("Knight", 0)
    return 3 if lv >= 7 else 2 if lv >= 4 else 1 if lv >= 1 else 0


def armour_kind(base):
    if not base:
        return "clothing"
    return "light" if base <= 3 else "medium" if base <= 5 else "heavy"


def summon_mount(race, family, classes, armour_base):
    """The Summon Mount steed for this race / armour / classes (wiki "Qualifying logic")."""
    t, kind = mount_tier(classes), armour_kind(armour_base)
    if not t:
        return None
    if cant_ride(race):
        return "none - this race can't ride"
    if t >= 2 and any(classes.get(c) for c in ARCANE_MOUNT):
        return "Enhanced Arcane Steed" if t == 3 else "Arcane Steed"
    if family in ("halfling", "gnome") or "Halfling" in race or "Gnome" in race:
        return "Riding Dog"
    fixed = {"Arctic Dwarf": "White Wolf", "Wild Dwarf": "Red Wolf", "Wild Elf": "Wild Horse", "Fey": "Deer",
             "Hobgoblin": "Worg"}
    if race in fixed:
        return fixed[race]
    if race in UNDERDARK:
        return "Dreadsteed"
    if race in ("Gold Dwarf", "Shield Dwarf", "Dwarf"):
        if t == 1 or kind in ("clothing", "light"):
            return "Boar"
        return "Armored Boar" if t == 3 and kind == "heavy" else "Saddled Boar"
    if t == 1 or kind == "clothing":
        return "Saddled Palfrey"
    if kind == "light":
        return "Thoroughbred Courser" if t == 3 else "Courser"
    return "Plated Destrier" if t == 3 and kind == "heavy" else "Destrier"


def special_steed(race, classes, alignment):
    """Special Steeds (Cavalier 3): the extra mount on offer. A priority list - the last match wins."""
    if classes.get("Cavalier", 0) < 3:
        return None
    t = mount_tier(classes)
    al = alignment or ""
    good, evil = al.endswith("G"), al.endswith("E")
    wild = any(classes.get(c) for c in WILD)
    ev = evil and any(classes.get(c) for c in EVIL_CLASS)
    rev = evil and any(classes.get(c, 0) >= n for c, n in REALLY_EVIL.items())
    gd = good and any(classes.get(c) for c in GOOD_CLASS)
    rgd = good and any(classes.get(c, 0) >= n for c, n in REALLY_GOOD.items())
    out = None
    if race in ("Deep Imaskari", "Gith"):
        out = "Arcane Steed"
    if wild:
        out = "Wild Horse"
    if t >= 2 and gd:
        out = "White Charger"
    if (t >= 3 and gd) or (t >= 2 and rgd):
        out = "Plated White Charger"
    if t >= 2 and ev:
        out = "Saddled Nightmare"
    if (t >= 3 and ev) or (t >= 2 and rev):
        out = "Armored Nightmare"
    if t >= 2 and ev and wild:
        out = "Nightmare"
    if classes.get("Pale Master"):
        out = "Dreadsteed"
    if race == "Fey":
        out = "White Hound" if good else "Black Hound" if evil else "Grey Hound"
    return out


def mount_cooldown(cav):
    """Summon Mount: 12 minutes, 1 less per Cavalier level."""
    return max(0, 12 - cav)


def bull_rush(str_mod, size, armour_base, cav):
    """Your side of the bull rush check (spreadsheet): Str modifier + size (tiny -2 ... huge +2) + armour
    (none 0, light 1, medium 2, heavy 3) + Cavalier level; the defender rolls Str modifier + size + armour + 1d20."""
    armour = {"clothing": 0, "light": 1, "medium": 2, "heavy": 3}[armour_kind(armour_base)]
    return str_mod + (size - 3) + armour + cav
