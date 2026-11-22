"""Copy the gear recipes from Arelith Buddy (its tidied crafting data, read from the Arelith wiki) into
Build Buddy's data\\recipes.json, with the slot each item goes in and its base (weapon, shield, armour base AC).

Run again after Arelith Buddy's recipes are rebuilt:  py tools\\recipe_data.py
It only reads Arelith Buddy's program file (the two programs stay independent).
"""
import base64
import json
import os
import re
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AB = os.path.join(os.path.dirname(ROOT), "Arelith Buddy", "arelith_buddy.py")
CRAFT_SUFFIX = re.compile(r"\s*\((?:Smithing|Tailoring|Art Crafting|Carpentry|Alchemy|Herbalism)\)$")
WORN = {"Amulet": ["Amulet"], "Belt": ["Belt"], "Boots": ["Boots"], "Bracer": ["Gloves"], "Gauntlet": ["Gloves"],
        "Gloves": ["Gloves"], "Cloak": ["Cloak"], "Helmet": ["Helmet"], "Ring": ["Ring 1", "Ring 2"]}
AMMO_TYPES = {"Arrows": "Arrow", "Bolts": "Bolt", "Bullets": "Bullet"}
TYPE_TO_WEAPON = {"Bill Hook": "Billhook", "Great Club": "Great Club", "Colossal Armament": "Colossal Sword"}
# by the wiki's armour type only (Elven Chainmail and Mail of the Holy Knight, both "Chain Armor", are base AC 4)
ARMOUR_AC = {"Clothing": 0, "Padded Armor": 1, "Leather Armor": 2, "Studded Leather Armor": 3, "Hide Armor": 3,
             "Chain Armor": 4, "Scale Armor": 4, "Breastplate Armor": 5, "Splint Armor": 6, "Banded Armor": 6,
             "Half Plate Armor": 7, "Full Plate Armor": 8}


def recipe_type(r):
    segs = [x.strip() for x in (r.get("s") or "").split("|")[-1].split("/") if x.strip()]
    t = CRAFT_SUFFIX.sub("", segs[-1]) if segs else (r.get("s") or "Other")
    return {"Magic Staves": "Magic Staff"}.get(t, t)


def main():
    src = open(AB, encoding="utf-8").read()
    m = re.search(r"^CRAFT_DATA\s*=\s*\((.*?)\n\)", src, re.S | re.M)
    data = json.loads(zlib.decompress(base64.b64decode("".join(re.findall(r'"([A-Za-z0-9+/=]+)"', m.group(1))))).decode())
    weapons = {w["name"]: w for w in json.load(open(os.path.join(ROOT, "data", "wiki", "weapons.json"), encoding="utf-8"))["weapons"]}
    out = []
    for r in data["recipes"]:
        t = recipe_type(r)
        pg, sec = r.get("pg", ""), r.get("s", "")
        entry = {"n": r["n"], "type": t, "craft": r.get("c"), "lv": r.get("lv"), "pr": r.get("pr", ""), "id": r.get("id")}
        if pg in ("Melee_Weapons", "Ranged_Weapons") or t in ("Magic Staff", "Quarterstaff"):
            name = TYPE_TO_WEAPON.get(t, t)
            if name not in weapons:
                name = next((w for w in weapons if w.lower() == name.lower() or name.lower() in w.lower()), None)
            if not name:
                continue
            w = weapons[name]
            entry.update(group="Ranged weapons" if pg == "Ranged_Weapons" else "Melee weapons", base=name,
                         slots=["Main hand"] if w["size"] > 3 or w["double"] or pg == "Ranged_Weapons" else ["Main hand", "Off hand"])
        elif t.endswith("Shield"):
            entry.update(group="Shields", base=t if t in ("Small Shield", "Large Shield", "Tower Shield") else None,
                         slots=["Off hand"])
        elif t.endswith("Armor") or t == "Clothing" or "Armor (" in sec:
            ac = ARMOUR_AC.get(t)
            entry.update(group="Armour", base=ac, slots=["Armour"])
        elif re.sub(r"^(?:Bundle|Bag) - ", "", t) in AMMO_TYPES:
            entry.update(group="Ammunition", base=AMMO_TYPES[re.sub(r"^(?:Bundle|Bag) - ", "", t)], slots=["Ammo"])
        elif t in WORN or t.rstrip("s") in WORN:
            entry.update(group="Worn", slots=WORN.get(t) or WORN[t.rstrip("s")])
        else:
            continue
        out.append(entry)
    with open(os.path.join(ROOT, "data", "recipes.json"), "w", encoding="utf-8") as f:
        json.dump({"source": "Arelith Buddy's crafting data (" + data.get("read", "") + ")", "recipes": out}, f,
                  ensure_ascii=False, indent=0)
    import collections
    print(len(out), "gear recipes;", dict(collections.Counter(e["group"] for e in out)),
          sum(1 for e in out if e["pr"]), "with properties")


if __name__ == "__main__":
    main()
