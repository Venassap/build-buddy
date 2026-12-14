"""Weapon essences (user, 2026-12-10): a melee weapon in the main or off hand takes one permanent and one temporary
damage essence. They don't use Dweomercraft motes. The amounts and damage types are the Alchemy ones the Assembly
Template uses (data/wiki/assembly_template.json).

- A buff that puts temporary damage on the weapon (Corrupt Weapon, Elemental Weapon, Darkfire, Deafening Clang,
  Bless Weapon...) removes the temporary essence.
- Some weapons come with their permanent essence used: a built-in elemental damage property (1d10 Acid on a high
  level weapon). A permanent essence replaces it, which is usually worse.
Saved as build.gear[slot]["essences"] = {"permanent": "1d6 Acid", "temporary": "1d4 Fire"}."""
import re

import assembly as AT
import gear as G

KINDS = ("permanent", "temporary")
PHYSICAL = ("bludgeoning", "piercing", "slashing", "physical")
# weapon buffs whose damage goes in the temporary essence's place (user, 2026-12-10: "anything that gives a temporary
# damage bonus, such as Corrupt Weapon")
TEMP_DAMAGE_BUFFS = ("Corrupt Weapon", "Elemental Weapon", "Darkfire", "Deafening Clang", "Bless Weapon (Paladin)",
                     "Bless Weapon (scroll, +3)", "Bless Weapon (Sun domain)", "Bless Weapon (Moon domain)")


def options(kind):
    """["1d4 Acid", "4 Acid", ...] for "permanent" or "temporary"."""
    e = AT.data()[kind]
    return [f"{a} {t}" for t in e["types"] for a in e["amounts"]]


def can_take(slot, base):
    """A melee weapon in a hand. Not shields, torches..., not launchers (their ammunition takes the damage) and not
    thrown weapons (those get an Assembly Template)."""
    if slot not in ("Main hand", "Off hand") or not base:
        return False
    w = G.weapons().get(base)
    return bool(w) and not ({"Missile", "Thrown"} & set(w["groups"]))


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
    Hunt, Stormchaser, Maw of the Depths, Scepter of Dawn). Which one a permanent essence replaces there isn't known."""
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


def replaced_line(item_damage):
    """The built-in damage line a permanent essence takes the place of (the first, if there are two), or None."""
    return next(iter(elemental_lines(item_damage)), None)


def temp_removers(buff_names):
    """The active buffs that knock the temporary essence off."""
    return [b for b in buff_names if b in TEMP_DAMAGE_BUFFS]


def lines(saved, slot, item_damage=(), buff_names=()):
    """(damage lines to add, damage lines to drop from the item, warnings) for Numbers and the Gear tab."""
    e = of(saved, slot)
    add, drop, warn = [], [], []
    if e["permanent"]:
        add.append(f"{e['permanent']} (permanent essence)")
        own = elemental_lines(built_in(saved, slot, item_damage))
        old = own[0] if own else None
        if len(own) > 1:
            drop.append(old)
            warn.append(f"This weapon has {len(own)} elemental damages built in ({', '.join(own)}). A permanent "
                        f"essence replaces one of them, but which one isn't known (test it in the PGCC). Numbers "
                        f"leaves out the first, {old}.")
        elif old:
            drop.append(old)
            warn.append(f"The permanent essence replaces the weapon's own {old} damage"
                        + (": that's worse than what it had." if AT.average(old.split()[0]) >
                           AT.average(e["permanent"].split()[0]) else ".") + " Numbers leaves the old one out.")
    if e["temporary"]:
        gone = temp_removers(buff_names)
        if gone:
            warn.append(f"{', '.join(gone)} removes the temporary essence ({e['temporary']}): Numbers leaves it out "
                        "while that's on.")
        else:
            add.append(f"{e['temporary']} (temporary essence)")
    return add, drop, warn
