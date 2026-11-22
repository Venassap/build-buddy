"""Stage 2 data for Build Buddy: every feat's requirements, every skill's rules and each
race's feats, from Arelith's tables (falling back to the base game's).
Writes data\\feats.json, data\\skills.json and data\\race_feats.json.
Read-only; never run while NWN is running."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata as g
from class_data import Source, num, ABIL

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
ABIL_COLS = {"MINSTR": "Str", "MINDEX": "Dex", "MINCON": "Con", "MININT": "Int", "MINWIS": "Wis", "MINCHA": "Cha"}


def ids(row, cols):
    return [x for x in (num(row.get(c)) for c in cols) if x is not None]


def feat_rules(src, row):
    fid = num(row["#"])
    name = src.text(row.get("FEAT")).strip()
    if not name:
        return None
    req = {
        "feats": ids(row, ("PREREQFEAT1", "PREREQFEAT2")),           # all of these
        "any_feat": ids(row, [f"OrReqFeat{i}" for i in range(5)]),     # one of these
        "bab": num(row.get("MINATTACKBONUS")),
        "abilities": {a: num(row.get(c)) for c, a in ABIL_COLS.items() if num(row.get(c))},
        "spell_level": num(row.get("MINSPELLLVL")),
        "skills": [s for s in ([num(row.get("REQSKILL")), num(row.get("ReqSkillMinRanks"))],
                               [num(row.get("REQSKILL2")), num(row.get("ReqSkillMinRanks2"))]) if s[0] is not None],
        "level": num(row.get("MinLevel")), "level_class": num(row.get("MinLevelClass")),
        "max_level": num(row.get("MaxLevel")), "fort": num(row.get("MinFortSave")),
        "epic": row.get("PreReqEpic") == "1",
    }
    req = {k: v for k, v in req.items() if v not in (None, [], {}, False)}
    return {
        "id": fid, "name": name, "label": row.get("LABEL"),
        "description": src.text(row.get("DESCRIPTION")).strip(),
        "all_classes": row.get("ALLCLASSESCANUSE") == "1",       # takeable in a general slot by anyone
        "master": num(row.get("MASTERFEAT")), "successor": num(row.get("SUCCESSOR")),
        "category": num(row.get("TOOLSCATEGORIES")), "icon": row.get("ICON"),
        "requires": req,
    }


def main():
    base_game = g.BaseGame()
    ar = g.Arelith()
    texts = g.Texts(base_game, ar)
    A = Source("arelith", lambda r: ar.get(r) or base_game.get(r), texts)

    feats = [f for f in (feat_rules(A, r) for r in A.table("feat") or []) if f]
    masters = {num(r["#"]): A.text(r.get("STRREF")).strip() or r.get("LABEL") for r in A.table("masterfeats") or []}
    skills = []
    for r in A.table("skills") or []:
        name = A.text(r.get("Name")).strip()
        if not name or r.get("AllClassesCanUse") is None:
            continue
        skills.append({"id": num(r["#"]), "name": name, "ability": ABIL.get((r.get("KeyAbility") or "").upper()),
                       "untrained": r.get("Untrained") == "1", "armor_check": r.get("ArmorCheckPenalty") == "1",
                       "all_classes": r.get("AllClassesCanUse") == "1", "hidden": r.get("HideFromLevelUp") == "1",
                       "description": A.text(r.get("Description")).strip()})
    races = []
    for r in A.table("racialtypes") or []:
        # Arelith's subraces (Aquatic Elf, Deep Imaskari...) aren't PlayerRace rows but have their own tables
        if not r.get("FeatsTable") or not (A.text(r.get("Name")).strip() or r.get("Label")):
            continue
        ft = A.table(r.get("FeatsTable")) or []
        races.append({"id": num(r["#"]), "name": A.text(r.get("Name")).strip() or r.get("Label"),
                      "label": r.get("Label"),
                      "abilities": {a: num(r.get(a + "Adjust"), 0) for a in ("Str", "Dex", "Con", "Int", "Wis", "Cha")},
                      "skill_point_mod": num(r.get("SkillPointModifierAbility")),
                      "extra_feat_at_1": num(r.get("ExtraFeatsAtFirstLevel"), 0),
                      "extra_skill_points": num(r.get("ExtraSkillPointsPerLevel"), 0),
                      "first_level_skill_mult": num(r.get("FirstLevelSkillPointsMultiplier"), 4),
                      "feats": [num(x.get("FeatIndex")) for x in ft if num(x.get("FeatIndex")) is not None],
                      "favored_class": num(r.get("Favored")), "player": r.get("PlayerRace") == "1",
                      "ecl": num(r.get("ECL"), 0)})
    os.makedirs(DATA, exist_ok=True)
    for fn, obj in (("feats.json", {"feats": feats, "masters": masters}),
                    ("skills.json", {"skills": skills}), ("race_feats.json", {"races": races})):
        with open(os.path.join(DATA, fn), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
    print(len(feats), "feats,", len(skills), "skills,", len(races), "player races")


if __name__ == "__main__":
    main()
