"""Stage 3 data for Build Buddy: Arelith's base items (weapons, shields, armour slots) from baseitems.2da,
with each weapon's dice, critical, size, wield type and the feats (Weapon Focus etc.) that apply to it.
Writes data\\base_items.json. Read-only; never run while NWN is running."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata as g
from class_data import Source, num

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
FEAT_COLS = ("WeaponFocusFeat", "EpicWeaponFocusFeat", "WeaponSpecializationFeat", "EpicWeaponSpecializationFeat",
             "WeaponImprovedCriticalFeat", "EpicWeaponOverwhelmingCriticalFeat", "EpicWeaponDevastatingCriticalFeat",
             "WeaponOfChoiceFeat")
# EquipableSlots bits (NWN): which character slot an item goes in
SLOTS = {0x1: "Helmet", 0x2: "Armour", 0x4: "Boots", 0x8: "Gloves", 0x10: "Main hand", 0x20: "Off hand",
         0x40: "Cloak", 0x80: "Ring", 0x200: "Amulet", 0x400: "Belt"}


def main():
    base_game = g.BaseGame()
    ar = g.Arelith()
    texts = g.Texts(base_game, ar)
    A = Source("arelith", lambda r: ar.get(r) or base_game.get(r), texts)
    out = []
    for r in A.table("baseitems") or []:
        name = A.text(r.get("Name")).strip()
        try:
            slots = int(r.get("EquipableSlots") or "0", 0)       # written as hex, e.g. 0x1C030
        except ValueError:
            slots = 0
        slots &= 0x7FF                                         # player slots only (not creature ones)
        if not name or not slots:
            continue
        item = {"id": num(r["#"]), "name": name, "label": r.get("label"),
                "slots": [v for k, v in SLOTS.items() if slots & k],
                "wield": num(r.get("WeaponWield")), "size": num(r.get("WeaponSize")),
                "ranged": num(r.get("RangedWeapon")) is not None,
                "dice": [num(r.get("NumDice"), 0), num(r.get("DieToRoll"), 0)],
                "crit": [num(r.get("CritThreat"), 0), num(r.get("CritHitMult"), 0)],
                "base_ac": num(r.get("BaseAC"), 0), "ac_type": num(r.get("AC_Enchant")),
                "monk": r.get("IsMonkWeapon") == "1", "finesse_size": num(r.get("WeaponFinesseMinimumCreatureSize")),
                "weapon_type": num(r.get("WeaponType")),
                "feats": {c: num(r.get(c)) for c in FEAT_COLS if num(r.get(c)) is not None}}
        out.append(item)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "base_items.json"), "w", encoding="utf-8") as f:
        json.dump({"items": out}, f, ensure_ascii=False, indent=1)
    print(len(out), "equipable base items,", sum(1 for x in out if x["dice"][0]), "weapons")


if __name__ == "__main__":
    main()
