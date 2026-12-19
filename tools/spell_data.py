"""Arelith's spells: who casts what and at which spell level, self-only or not, the game's text, domain spells and
each class's spell slots. Writes data\\spells.json from Arelith's tables (spells, domains, classes and the cls_spgn_*
slot tables). Read-only; never run while NWN is running.

The columns of spells.2da say who casts a spell; the "Caster Level(s)" line in the texts is older and leaves classes
out (Haste: "Bard 3, Wizard / Sorcerer 3", while the table also has Cleric, Druid, Shaman...), so that line is cut."""
import json
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata as g
from class_data import DATA, Source, num
from spells_known import from_wiki

SCHOOLS = {"A": "Abjuration", "C": "Conjuration", "D": "Divination", "E": "Enchantment", "I": "Illusion",
           "N": "Necromancy", "T": "Transmutation", "V": "Evocation", "G": "General"}


def main():
    base, ar = g.BaseGame(), g.Arelith()
    src = Source("arelith", lambda r: ar.get(r) or base.get(r), g.Texts(base, ar))
    with open(os.path.join(DATA, "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)
    classes = classes["classes"] if isinstance(classes, dict) and "classes" in classes else classes
    names = {c["id"]: c["name"] for c in (classes.values() if isinstance(classes, dict) else classes)}
    columns, slots, learns, known = {}, {}, [], {}
    for r in src.table("classes"):
        cid = num(r["#"])
        if r.get("SpellCaster") != "1" or cid not in names or not r.get("SpellTableColumn"):
            continue
        columns.setdefault(r["SpellTableColumn"], []).append(names[cid])
        if r.get("SpellKnownTable"):
            learns.append(names[cid])          # knows a fixed number of spells, picked at level-up
            known[names[cid]] = [[num(row.get(f"SpellLevel{i}")) for i in range(10) if num(row.get(f"SpellLevel{i}"), 0)]
                                 for row in src.table(r["SpellKnownTable"])][:30]
        # slots a day by class level: [level 0, level 1, ...]; a spell level the class hasn't reached isn't there
        slots[names[cid]] = [[num(row.get(f"SpellLevel{i}")) for i in range(10) if row.get(f"SpellLevel{i}") is not None]
                             for row in src.table(r["SpellGainTable"])][:30]
    spells, by_id = [], {}
    for r in src.table("spells"):
        name = src.text(r.get("Name")).strip()
        by_id[r["#"]] = name
        levels = {c: num(r[col]) for col, cs in columns.items() if r.get(col) is not None for c in cs}
        if not name or not levels:
            continue
        text = re.sub(r"^Caster Level\(s\):[^\n]*\n", "", src.text(r.get("SpellDesc")).replace("\r", "").strip())
        spells.append({"id": num(r["#"]), "name": name, "school": SCHOOLS.get((r.get("School") or "").upper(), ""),
                       "self_only": r.get("Range") == "P" and (num(r.get("TargetType"), 0) if not
                                                               (r.get("TargetType") or "").startswith("0x")
                                                               else int(r["TargetType"], 16)) & 0x02 == 0,
                       "levels": dict(sorted(levels.items())), "text": text})
    domains = {}
    for r in src.table("domains"):
        n = src.text(r.get("Name")).strip()
        got = {str(i): by_id.get(r.get(f"Level_{i}")) for i in range(1, 10) if r.get(f"Level_{i}")}
        if n and got:
            domains[n] = got
    for c, rows in from_wiki(learns).items():
        for i, (wiki, game) in enumerate(zip(rows, known[c])):
            if wiki != game:
                print(f"spells known, {c} {i + 1}: the wiki says {wiki}, the game {game}")
    with open(os.path.join(DATA, "spells.json"), "w", encoding="utf-8") as f:
        json.dump({"source": "Arelith's spells.2da, domains.2da and cls_spgn_*.2da (nwsync)",
                   "spells": sorted(spells, key=lambda s: s["name"]), "domains": domains, "slots": slots, "learns": learns,
                   "known": known}, f,
                  ensure_ascii=False, indent=1)
    print(len(spells), "spells,", len(domains), "domains,", len(slots), "casting classes")


if __name__ == "__main__":
    main()
