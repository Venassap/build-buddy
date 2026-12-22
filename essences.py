"""Weapon essences (user, 2026-12-10): a melee weapon in the main or off hand takes one permanent and one temporary
damage essence. They don't use Dweomercraft motes. The amounts and damage types are the Alchemy ones the Assembly
Template uses (data/wiki/assembly_template.json).

- A buff that puts temporary damage on the weapon (Elemental Weapon, Darkfire, Deafening Clang, Sun Bless Weapon)
  removes the temporary essence. Sun Bless Weapon and a temporary essence: the last one put on stays (an essence takes
  only the 1d8 fire's place). Corrupt Weapon and Bless Weapon remove one that's already on, but an essence put on
  after them stays, and both count (the user, 2026-12-22). A Divine temporary essence doesn't stack with Bless
  Weapon's Divine damage vs undead and outsiders.
- Some weapons come with their permanent essence used: a built-in elemental damage property (1d10 Acid on a high
  level weapon). A permanent essence replaces it, which is usually worse.
Defensive essences (wiki Alchemy page, read 2026-12-18; the user's PGCC test 2026-12-18): 5/- resistance to one
damage type, permanent. Every gear slot takes one, weapons and shields included, but not holdable off hands (torches,
lanterns, bells...) or ammunition. One per item: another one replaces it. A melee weapon can have a defensive and a
damage essence. PGCC: a Bronze Dagger showed "Damage Resistance: Acid Resist 5 / -".

Saved as build.gear[slot]["essences"] = {"permanent": "1d6 Acid", "temporary": "1d4 Fire", "defensive": "Acid 5/-"}."""
import re

import assembly as AT
import gear as G

KINDS = ("permanent", "temporary")
ALL_KINDS = KINDS + ("defensive",)
DEFENSIVE = ("Acid", "Cold", "Divine", "Electrical", "Entropy", "Fire", "Negative", "Poison", "Positive", "Psychic",
             "Sonic")        # wiki Alchemy, Defensive Essence: all 5/-
PHYSICAL = ("bludgeoning", "piercing", "slashing", "physical")
# weapon buffs whose damage goes in the temporary essence's place (user, 2026-12-10: "anything that gives a temporary
# damage bonus"; not Corrupt Weapon after all: AFTER_BUFFS)
TEMP_DAMAGE_BUFFS = ("Elemental Weapon", "Darkfire", "Deafening Clang", "Bless Weapon (Sun domain)")


# these remove a temporary essence already on the weapon, but one put on after them stays and both count (the user,
# 2026-12-22, correcting 2026-12-10: Corrupt Weapon and Bless Weapon do; Elemental Weapon, Darkfire and Deafening Clang
# don't. The Sun domain's Bless Weapon: SUN_BLESS)
AFTER_BUFFS = ("Corrupt Weapon", "Bless Weapon (Paladin)", "Bless Weapon (scroll, +3)", "Bless Weapon (Moon domain)")
# Divine damage "vs" that a Divine temporary essence doesn't stack with: against those, only the bigger counts (user,
# 2026-12-22)
DIVINE_VS = {"Bless Weapon (Paladin)": "undead, outsiders and dragons", "Bless Weapon (Sun domain)": "undead",
             "Bless Weapon (Moon domain)": "undead and shapechangers"}
# its 1d8 Fire and a temporary essence: whichever goes on last stays (user, 2026-12-22). Numbers counts the 1d8 Fire,
# more than any temporary essence (1d4 or 1d6)
SUN_BLESS = "Bless Weapon (Sun domain)"


def options(kind):
    """["1d4 Acid", "4 Acid", ...] for "permanent" or "temporary"; ["Acid 5/-", ...] for "defensive"."""
    if kind == "defensive":
        return [f"{t} 5/-" for t in DEFENSIVE]
    e = AT.data()[kind]
    return [f"{a} {t}" for t in e["types"] for a in e["amounts"]]


def can_take(slot, base):
    """A melee weapon in a hand. Not shields, torches..., not launchers (their ammunition takes the damage) and not
    thrown weapons (those get an Assembly Template)."""
    if slot not in ("Main hand", "Off hand") or not base:
        return False
    w = G.weapons().get(base)
    return bool(w) and not ({"Missile", "Thrown"} & set(w["groups"]))


def can_take_defensive(slot, base):
    """Any worn item but ammunition and holdable off hands (the user's PGCC test 2026-12-18)."""
    return bool(slot) and slot != "Ammo" and not (slot == "Off hand" and base in G.HOLDABLES)


def defensive(saved, slot):
    """The defensive essence's resistance on this slot's item, "Acid 5/-", or None."""
    saved = saved or {}
    v = (saved.get("essences") or {}).get("defensive")
    return v if v in options("defensive") and can_take_defensive(slot, saved.get("base")) else None


def of(saved, slot):
    """{"permanent": "1d6 Acid" or None, "temporary": ...} for this slot's saved item (nothing if it can't take any)."""
    saved = saved or {}
    if not can_take(slot, saved.get("base")):
        return {k: None for k in KINDS}
    e = saved.get("essences") or {}
    return {k: (e.get(k) if e.get(k) in options(k) else None) for k in KINDS}


def _is_elemental(line):
    m = re.match(r"\s*(\d+d\d+|\d+)\s+(.+)$", line)
    return bool(m) and not any(p in m.group(2).lower() for p in PHYSICAL) and " vs" not in line.lower()


def elemental_lines(item_damage):
    """The item's built-in elemental damage lines. Most weapons have one at most; a few have two (wiki Melee Weapons,
    read 2026-12-10: Storm God's Drum Hammer, Heavenly Fire, Avernus' Rebuttal, Plumed King's Feather, Icon of the
    Hunt, Stormchaser, Maw of the Depths, Scepter of Dawn). A permanent essence wipes all of them."""
    return [d for d in item_damage if _is_elemental(d)]


def built_in(saved, slot, item_damage):
    """The item's damage lines it came with, so not what was enchanted on (user, 2026-12-14: Vorbulk's 1d4 Psychic is
    an enchantment and stays with a permanent essence). A recipe item: what its recipe has. Anything else: not what
    the Enchanter added, and not a Dweomercraft-sized damage (1d4 or 2: those are most likely enchanted)."""
    import shopping as SH
    saved = saved or {}
    rec = SH.recipe(saved.get("name"))
    if rec:
        own = G.Item(slot, "\n".join(l.strip() for l in (rec.get("pr") or "").split(";")), rec["n"],
                     saved.get("base")).damage
        return [d for d in item_damage if d in own]
    added = G.Item(slot, "\n".join(saved.get("added") or []), "", saved.get("base")).damage
    return [d for d in item_damage if d not in added and d.split()[0] not in ("1d4", "2")]


def replaced_lines(item_damage):
    """The built-in elemental damage a permanent essence wipes: all of it (wiki Alchemy; the user's PGCC test
    2026-12-18: Storm God's Drum Hammer lost both its 1d8 Electrical and 1d8 Sonic to a 1d4 Poison essence)."""
    return elemental_lines(item_damage)


def temp_removers(buff_names):
    """The active buffs that knock the temporary essence off."""
    return [b for b in buff_names if b in TEMP_DAMAGE_BUFFS]


def lines(saved, slot, item_damage=(), buff_names=()):
    """(damage lines to add, damage lines to drop from the item, warnings) for Numbers and the Gear tab."""
    e = of(saved, slot)
    add, drop, warn = [], [], []
    if e["permanent"]:
        add.append(f"{e['permanent']} (permanent essence)")
        own = replaced_lines(built_in(saved, slot, item_damage))
        if own:
            drop += own
            had = sum(AT.average(x.split()[0]) for x in own)
            warn.append(f"The permanent essence wipes the weapon's own {' and '.join(own)} damage"
                        + (": that's worse than what it had. Built-in damage is usually better than an essence."
                           if had > AT.average(e["permanent"].split()[0]) else ".")
                        + " Numbers leaves the old damage out.")
    if e["temporary"]:
        gone = temp_removers(buff_names)
        sun = SUN_BLESS in gone
        if sun:
            warn.append(f"Sun domain Bless Weapon's 1d8 Fire and your temporary essence ({e['temporary']}) don't stack: the "
                        "one put on last stays (an essence takes only the 1d8 Fire's place; the Divine damage vs undead stays). "
                        "Numbers counts the 1d8 Fire, which is more.")
            gone.remove(SUN_BLESS)
        if gone:
            warn.append(f"{', '.join(gone)} removes the temporary essence ({e['temporary']}): Numbers leaves it out "
                        "while that's on.")
        elif not sun:
            add.append(f"{e['temporary']} (temporary essence)")
            first = [b for b in buff_names if b in AFTER_BUFFS]
            if first:
                warn.append(f"Put the temporary essence on after {' and '.join(first)}, not before: "
                            f"{' and '.join(first)} {'remove' if len(first) > 1 else 'removes'} an essence that's "
                            "already on the weapon. Then both count.")
            if e["temporary"].endswith(" Divine"):
                warn += [f"Your Divine essence doesn't stack with {b}'s Divine damage vs {who}: against those, only the "
                         "bigger one counts." for b, who in DIVINE_VS.items() if b in buff_names]
    return add, drop, warn
