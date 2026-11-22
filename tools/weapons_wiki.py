"""The Arelith wiki's Weapons table (wiki.nwnarelith.com/Weapons, read 2026-11-21 in Chrome), transcribed:
weapon; finesse; size; damage; critical; proficiency; weapon-focus groups. Writes data\\wiki\\weapons.json."""
import json
import os

ROWS = """Cavalry Hammer;No;M;2d4;x3;Exotic, Cavalier;Concussion
Light Flail;Yes;S;1d6;19-20x2;Martial, Cavalier;Concussion
Warhammer;No;M;1d8;x3;Martial;Concussion
Mace (Light Mace);Yes;T;1d6;x3;Simple, Rogue, Cavalier;Concussion
War Mace;No;M;1d10;x3;Exotic, Cavalier;Concussion+2-Handed
Club;No;M;1d6;x2;Simple, Primitive, Druid, Monk, Rogue, Wizard;Concussion
Light Hammer;Yes;T;1d6;x3;Martial;Concussion
Morningstar;No;M;1d6;x3;Simple, Rogue, Cavalier;Concussion
Magic Staff;No;S;1d6;x2;Simple, Druid, Monk, Rogue, Wizard;Concussion+2-Handed
Dire Maca;No;L;2d6;x3;Exotic, Primitive;Concussion+2-Handed
Maca;No;M;2d4;x3;Exotic, Primitive;Concussion+1H Edged
Whip;Yes;S;1d2;20x2;Exotic, Rogue, Drow;Concussion+1H Edged
Cavalry Axe;No;M;2d4;x3;Exotic, Cavalier;1H Edged
Cavalry Sword;No;M;2d3;18-20/x2;Exotic, Cavalier;1H Edged
Light Pick;Yes;T;1d6;x3;Martial, Rogue;1H Edged
Heavy Pick;No;M;1d8;x3;Martial;1H Edged
Short Sword;Yes;S;1d6;19-20/x2;Martial, Rogue;1H Edged
Longsword;Yes;M;1d8;19-20/x2;Martial, Elf, Rogue;1H Edged
Battleaxe;No;M;1d8;x3;Martial;1H Edged
Dagger;Yes;T;1d4;19-20/x2;Simple, Druid, Monk, Rogue, Wizard;1H Edged
Handaxe;Yes;S;1d6;x3;Martial, Monk, Rogue;1H Edged
Kama;Yes;T;1d6;19-20x2;Exotic, Assassin, Monk;1H Edged
Kukri;Yes;T;1d4;18-20/x2;Exotic;1H Edged
Rapier;Yes;M;1d6;18-20/x2;Martial, Elf, Rogue;1H Edged
Scimitar;Yes;M;1d6;18-20/x2;Martial, Druid, Rogue;1H Edged
Sickle;Yes;S;1d6;x3;Simple, Druid;1H Edged
Dwarven Waraxe;No;M;1d10;x3;Exotic, Dwarf;1H Edged
Sai;Yes;T;1d4;19-20x2;Exotic, Assassin, Monk;1H Edged
Wakizashi;Yes;S;1d8;19-20/x2;Exotic, Monk, Cavalier;1H Edged
Katar;Yes;T;2d2;19-20/x2;Exotic, Assassin, Monk;1H Edged+Unarmed
Katana;YesM and S;M;1d10;19-20/x2;Exotic, Monk, Cavalier;1H Edged+2-Handed
Bastard Sword;Yes M;M;1d10;19-20/x2;Exotic, Cavalier;1H Edged+2-Handed
Nodachi;Yes L and M;L;3d4;19-20/x2;Exotic, Cavalier, Monk;2-Handed
Greatsword;No;L;2d6;19-20/x2;Martial;2-Handed
Greataxe;No;L;3d4;x3;Martial;2-Handed
Falchion;Yes L;L;2d4;18-20/x2;Exotic;2-Handed
Heavy Flail;No;L;1d12;19-20x2;Martial, Cavalier;Concussion+2-Handed
Maul;No;L;2d6;x3;Martial;Concussion+2-Handed
Great Club;No;L;1d10;x2;Simple, Primitive, Druid;2-Handed
Colossal Axe;No;H;2d8;x3;Martial;2-Handed
Colossal Hammer;No;H;2d8;x3;Martial;2-Handed
Colossal Sword;No;H;2d8;19-20x2;Martial;2-Handed
Colossal Spear;No;H;2d6;x3;Martial;Polearm
Dire Mace;No;L;1d12/1d12;x3;Exotic;2-Handed+Polearm
Double Axe;No;L;3d4/3d4;x3;Exotic;2-Handed+Polearm
Quarterstaff;Yes;L;1d6/1d6;19-20/x2;Simple, Druid, Monk, Rogue, Wizard;2-Handed+Polearm
Two-Bladed Sword;Yes L (1H) and M;L;1d6/1d6;18-20/x2;Exotic;2-Handed+Polearm
Cane;Yes M (1H) and S;M;1d4/1d4;19-20/x2;Simple, Druid, Monk, Rogue, Wizard;Polearm
Hookhammer;Yes M (1H) and S;M;1d8/1d8;x3;Exotic, Gnome;Polearm
Halberd;No;L;1d12;x3;Martial;Polearm
Scythe;No;L;2d4;x3;Simple, Druid, Cavalier;Polearm
Spear;Yes;S;1d6;x3;Simple, Primitive, Druid, Aquatic Elf, Cavalier;Polearm
Lance;No;M;1d8;x3;Martial, Cavalier;Polearm
Lance (Small);No;S;1d6;x3;Martial;Polearm
Trident;No;L;1d10;x3;Martial, Aquatic Elf;Polearm
Pike;No;L;1d8;20/x3;Simple, Primitive, Sea Elf;Polearm
Naginata;Yes L and M;L;1d10;x3;Exotic, Monk, Cavalier;Polearm
Billhook;No;M;1d8;x3;Martial;Polearm
Yari;YesM and S;M;1d10;x3;Exotic, Monk, Cavalier;Polearm
Light Crossbow;N/A;S;1d8;19-20/x2;Simple, Monk, Rogue, Wizard;Missile
Heavy Crossbow;N/A;M;1d10;19-20/x2;Simple, Monk, Rogue, Wizard;Missile
Shortbow;N/A;M;1d6;x3;Martial, Primitive, Elf, Rogue, Aquatic Elf;Missile
Longbow;N/A;L;1d8;x3;Martial, Elf, Aquatic Elf;Missile
Sling;N/A;T;1d4;x2;Simple, Primitive, Druid, Monk, Rogue;Missile+Thrown
Dart;N/A;T;1d4;x2;Simple, Primitive, Druid, Rogue;Thrown
Shuriken;N/A;T;1d3;x2;Exotic, Monk;Thrown
Throwing Axe;N/A;S;1d8;x2;Martial;Thrown
Throwing Dagger;N/A;S;1d4;x2;Simple, Primitive, Druid, Rogue;Thrown
Estoc;YesL;L;2d4;18-20/x2;Exotic;2-Handed"""
SIZE = {"T": 1, "S": 2, "M": 3, "L": 4, "H": 5}
GROUP_FEAT = {"Concussion": "Concussion", "1H Edged": "One-Handed Edged", "2-Handed": "Two-Handed",
              "Polearm": "Polearm", "Unarmed": "Unarmed", "Missile": "Missile", "Thrown": "Thrown"}


def finesse_sizes(text):
    """Creature sizes that may finesse it: 'Yes' = everyone, 'YesM and S' = medium and small, 'No' / 'N/A' = none."""
    t = text.replace("(1H)", "").strip()
    if t in ("No", "N/A"):
        return []
    rest = t[3:].strip()
    if not rest:
        return [1, 2, 3, 4, 5]
    return sorted({SIZE[x] for x in rest.replace("and", " ").split() if x in SIZE})


def main():
    out = []
    for line in ROWS.splitlines():
        name, fin, size, dmg, crit, prof, groups = line.split(";")
        threat, mult = 20, 2
        c = crit.replace("/", "")
        if "-" in c:
            threat = int(c.split("-")[0])
        if "x" in c:
            mult = int(c.split("x")[1])
        out.append({"name": name, "finesse": finesse_sizes(fin), "size": SIZE[size], "damage": dmg,
                    "threat": threat, "mult": mult, "proficiency": [p.strip() for p in prof.split(",")],
                    "groups": [GROUP_FEAT[g] for g in groups.split("+")],
                    "double": "/" in dmg})
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "wiki", "weapons.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"source": "wiki.nwnarelith.com/Weapons (read 2026-11-21)", "weapons": out}, f,
                  ensure_ascii=False, indent=1)
    print(len(out), "weapons")


if __name__ == "__main__":
    main()
