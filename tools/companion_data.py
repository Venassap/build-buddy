"""Write data/companions.json: the nine animal companions at levels 1 to 30, from the base game's creature files
(nw_ac_*01 to 30, read-only; Arelith's own copies are on its server). Never run while NWN is running.
Run: py -B tools/companion_data.py   (then `py -B test_rules.py`: it compares them with real companions)"""
import json
import os
import struct

import gamedata as GD

UTC, UTI = 2027, 2025
NAMES = {"Badger": "Badger", "Wolf": "Wolf", "Bear": "Brown Bear", "Boar": "Boar", "Hawk": "Hawk", "Panther": "Panther",
         "Spider": "Giant Spider", "Direwolf": "Dire Wolf", "Direrat": "Dire Rat"}
ENHANCEMENT, MONSTER_DAMAGE, REGENERATION = 6, 77, 51


def gff(d):
    """A GFF file's numbers, names and lists, as dicts (texts are skipped)."""
    so, _, fo, _, lo, lc, do, _, io, _, li, _ = struct.unpack("<12I", d[8:56])
    labels = [d[lo + 16 * i:lo + 16 * i + 16].rstrip(b"\0").decode() for i in range(lc)]
    u32 = lambda at: struct.unpack("<I", d[at:at + 4])[0]

    def node(i):
        _, v, n = struct.unpack("<III", d[so + 12 * i:so + 12 * i + 12])
        out = {}
        for f in [v] if n == 1 else [u32(io + v + 4 * k) for k in range(n)]:
            kind, label, x = struct.unpack("<III", d[fo + 12 * f:fo + 12 * f + 12])
            if kind in (0, 2, 4):
                y = x & (0xFF, 0, 0xFFFF, 0, 0xFFFFFFFF)[kind]
            elif kind in (1, 3, 5):
                y = struct.unpack("<i", struct.pack("<I", x))[0]
            elif kind == 11:
                y = d[do + x + 1:do + x + 1 + d[do + x]].decode("cp1252")
            elif kind == 15:
                y = [node(u32(li + x + 4 + 4 * k)) for k in range(u32(li + x))]
            else:
                continue
            out[labels[label]] = y
        return out
    return node(0)


def main():
    base, ar = GD.BaseGame(), GD.Arelith()
    texts = GD.Texts(base, ar)
    rows = lambda n: GD.parse_2da(ar.get(n) or base.get(n))
    feat = {int(r["#"]): texts(r["FEAT"]) for r in rows("feat")}
    dice = {int(r["#"]): r.get("Label") for r in rows("iprp_monstcost")}
    out = {}
    for r in rows("hen_companion"):
        levels = []
        for lv in range(1, 31):
            c = gff(base.get(f"{r['BASERESREF']}{lv:02}", UTC))
            weapons, enh, regen = [], 0, 0
            for e in c.get("Equip_ItemList", []):
                for p in gff(base.get(e["EquippedRes"], UTI)).get("PropertiesList", []):
                    if p["PropertyName"] == MONSTER_DAMAGE:
                        weapons.append(dice[p["CostValue"]])
                    elif p["PropertyName"] == ENHANCEMENT:
                        enh = max(enh, p["CostValue"])
                    elif p["PropertyName"] == REGENERATION:
                        regen = p["CostValue"]
            feats = {feat.get(f["Feat"], "") for f in c["FeatList"]}
            levels.append({"abil": [c["Str"], c["Dex"], c["Con"], c["Wis"]], "ac": c["NaturalAC"],
                           "hd": sum(x["ClassLevel"] for x in c["ClassList"]), "weapons": weapons, "enh": enh, "regen": regen,
                           "sneak": max([int(f[15:-3]) for f in feats if f.startswith("Sneak Attack (+")] + [0]),
                           "feats": sorted(f for f in feats if f in ("Toughness", "Epic Toughness I", "Epic Toughness II",
                                                                     "Evasion", "Dodge", "Disarm"))})
        out[NAMES[r["NAME"]]] = levels
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "companions.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, separators=(",", ":"))
    print("wrote", path)


if __name__ == "__main__":
    main()
