"""Stage 1 of Build Buddy: every player class's rules from Arelith's tables, and
what Arelith changed against the base game's. Writes data\\classes.json and
data\\class_diff.json. Read-only; never run while NWN is running."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata as g

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
ABIL = {"STR": "Str", "DEX": "Dex", "CON": "Con", "INT": "Int", "WIS": "Wis", "CHA": "Cha"}
# cls_feat List column: how the class gets the feat
FEAT_LIST = {"0": "general", "1": "general or bonus", "2": "bonus only", "3": "granted"}


class Source:
    """One set of tables (the base game's, or Arelith's falling back to the base game's)."""

    def __init__(self, name, get, texts):
        self.name, self._get, self.text = name, get, texts
        self._cache = {}

    def table(self, ref):
        if not ref:
            return None
        ref = ref.lower()
        if ref not in self._cache:
            self._cache[ref] = g.parse_2da(self._get(ref))
        return self._cache[ref]


def num(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def class_rules(src, row, feats, skills):
    """One class's rules from its row in classes.2da and its own tables."""
    out = {
        "id": num(row["#"]), "label": row["Label"], "name": src.text(row["Name"]).strip() or row["Label"],
        "hit_die": num(row["HitDie"]), "skill_points": num(row["SkillPointBase"]),
        "primary": ABIL.get((row.get("PrimaryAbil") or "").upper(), row.get("PrimaryAbil")),
        "max_level": num(row.get("MaxLevel"), 0), "epic_level": num(row.get("EpicLevel")),
        "caster": row.get("SpellCaster") == "1", "arcane": row.get("Arcane") == "1",
        "casting_ability": ABIL.get((row.get("SpellcastingAbil") or "").upper(), row.get("SpellcastingAbil")),
        "arcane_cl_mod": num(row.get("ArcSpellLvlMod"), 0), "divine_cl_mod": num(row.get("DivSpellLvlMod"), 0),
        "min_casting_level": num(row.get("MinCastingLevel")), "domains": row.get("PickDomains") == "1",
        "school": row.get("PickSchool") == "1",
        "align_restrict": row.get("AlignRestrict"), "align_type": row.get("AlignRstrctType"),
        "align_invert": row.get("InvertRestrict") == "1",
        "description": src.text(row.get("Description")).strip(),
        "tables": {k: row.get(k) for k in ("AttackBonusTable", "SavingThrowTable", "SkillsTable", "FeatsTable",
                                           "BonusFeatsTable", "PreReqTable")},
    }
    atk = src.table(row.get("AttackBonusTable")) or []
    out["bab"] = [num(r.get("BAB"), 0) for r in atk[:60]]
    sav = src.table(row.get("SavingThrowTable")) or []
    out["saves"] = [[num(r.get("FortSave"), 0), num(r.get("RefSave"), 0), num(r.get("WillSave"), 0)]
                    for r in sav[:60]]
    sk = src.table(row.get("SkillsTable")) or []
    out["class_skills"] = sorted(skills.get(num(r.get("SkillIndex")), r.get("SkillLabel") or "?")
                                 for r in sk if r.get("ClassSkill") == "1")
    out["class_skill_ids"] = sorted(num(r.get("SkillIndex")) for r in sk if r.get("ClassSkill") == "1")
    out["cross_skills"] = sorted(skills.get(num(r.get("SkillIndex")), r.get("SkillLabel") or "?")
                                 for r in sk if r.get("ClassSkill") != "1")
    bf = src.table(row.get("BonusFeatsTable")) or []
    out["bonus_feat_levels"] = [i + 1 for i, r in enumerate(bf[:60]) if num(r.get("Bonus"), 0) > 0]
    fl = src.table(row.get("FeatsTable")) or []
    cf = []
    for r in fl:
        fid = num(r.get("FeatIndex"))
        if fid is None:
            continue
        cf.append({"feat": feats.get(fid, f"feat {fid}"), "id": fid,
                   "how": FEAT_LIST.get(r.get("List"), r.get("List")),
                   "level": num(r.get("GrantedOnLevel")) if num(r.get("GrantedOnLevel"), -1) > 0 else None,
                   "menu": r.get("OnMenu")})
    out["feats"] = cf
    pr = src.table(row.get("PreReqTable")) or []
    out["requires"] = [{"type": r.get("ReqType"), "a": r.get("ReqParam1"), "b": r.get("ReqParam2"),
                        "label": r.get("LABEL") or r.get("Label")} for r in pr]
    return out


def names_from(src):
    feats = {num(r["#"]): (src.text(r.get("FEAT")).strip() or r.get("LABEL") or r["#"])
             for r in src.table("feat") or []}
    skills = {num(r["#"]): (src.text(r.get("Name")).strip() or r.get("Label") or r["#"])
              for r in src.table("skills") or []}
    return feats, skills


def all_classes(src):
    feats, skills = names_from(src)
    out = []
    for row in src.table("classes") or []:
        if row.get("PlayerClass") != "1" or not row.get("Label"):
            continue
        out.append(class_rules(src, row, feats, skills))
    return out, feats, skills


def diff(base, ar):
    """What Arelith changed, class by class (matched by row index, then label)."""
    b_by = {c["id"]: c for c in base}
    out = []
    for c in ar:
        b = b_by.get(c["id"])
        if not b or b["label"].lower() != c["label"].lower():
            out.append({"class": c["name"], "kind": "arelith"})
            continue
        ch = []
        for k in ("name", "hit_die", "skill_points", "primary", "max_level", "caster", "arcane",
                  "casting_ability", "arcane_cl_mod", "divine_cl_mod", "align_restrict"):
            if b.get(k) != c.get(k):
                ch.append({"what": k, "base": b.get(k), "arelith": c.get(k)})
        if b["bab"] != c["bab"]:
            ch.append({"what": "attack bonus", "base": b["bab"][:30], "arelith": c["bab"][:30]})
        if b["saves"][:30] != c["saves"][:30]:
            ch.append({"what": "saves", "base": b["saves"][:30], "arelith": c["saves"][:30]})
        # by the game's own skill numbers, so a renamed skill isn't "removed and added"
        added = sorted(AR_SKILLS.get(i, str(i)) for i in set(c["class_skill_ids"]) - set(b["class_skill_ids"]))
        gone = sorted(AR_SKILLS.get(i, BASE_SKILLS.get(i, str(i)))
                      for i in set(b["class_skill_ids"]) - set(c["class_skill_ids"]))
        if added or gone:
            ch.append({"what": "class skills", "added": added, "removed": gone})
        if b["bonus_feat_levels"][:30] != c["bonus_feat_levels"][:30]:
            ch.append({"what": "bonus feat levels", "base": [x for x in b["bonus_feat_levels"] if x <= 30],
                       "arelith": [x for x in c["bonus_feat_levels"] if x <= 30]})
        bf = {(f["feat"], f["how"], f["level"]) for f in b["feats"]}
        af = {(f["feat"], f["how"], f["level"]) for f in c["feats"]}
        # by feat number, named as Arelith names them
        bnames = {AR_FEATS.get(f["id"], f["feat"]): f for f in b["feats"]}
        anames = {f["feat"]: f for f in c["feats"]}
        fa = sorted(n for n in anames if n not in bnames)
        fr = sorted(n for n in bnames if n not in anames)
        fc = sorted(n for n in anames if n in bnames and
                    (anames[n]["how"], anames[n]["level"]) != (bnames[n]["how"], bnames[n]["level"]))
        if fa or fr or fc:
            ch.append({"what": "feats", "added": [anames[n] for n in fa], "removed": [bnames[n] for n in fr],
                       "changed": [{"feat": n, "base": [bnames[n]["how"], bnames[n]["level"]],
                                    "arelith": [anames[n]["how"], anames[n]["level"]]} for n in fc]})
        if b["requires"] != c["requires"]:
            ch.append({"what": "requirements", "base": b["requires"], "arelith": c["requires"]})
        out.append({"class": c["name"], "base_name": b["name"], "kind": "changed" if ch else "same", "changes": ch})
    return out


AR_SKILLS, BASE_SKILLS, AR_FEATS = {}, {}, {}


def renames(base_names, ar_names):
    """Same number, different name: what Arelith renamed."""
    return sorted(({"id": i, "base": base_names[i], "arelith": ar_names[i]} for i in base_names
                   if i in ar_names and base_names[i] and ar_names[i] and base_names[i] != ar_names[i]),
                  key=lambda x: x["base"])


def main():
    base_game = g.BaseGame()
    ar = g.Arelith()
    texts = g.Texts(base_game, ar)
    base_texts = g.Texts(base_game, None)

    def ar_get(ref):
        return ar.get(ref) or base_game.get(ref)     # Arelith's, or the base game's where it has none
    A = Source("arelith", ar_get, texts)
    B = Source("base", base_game.get, base_texts)
    a_classes, a_feats, a_skills = all_classes(A)
    b_classes, b_feats, b_skills = all_classes(B)
    AR_SKILLS.update(a_skills)
    BASE_SKILLS.update(b_skills)
    AR_FEATS.update(a_feats)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "classes.json"), "w", encoding="utf-8") as f:
        json.dump({"classes": a_classes, "skills": a_skills,
                   "feats": {k: v for k, v in a_feats.items()}}, f, ensure_ascii=False, indent=1)
    d = diff(b_classes, a_classes)
    with open(os.path.join(DATA, "class_diff.json"), "w", encoding="utf-8") as f:
        json.dump({"classes": d, "skill_renames": renames(b_skills, a_skills),
                   "feat_renames": renames(b_feats, a_feats),
                   "new_skills": sorted(v for k, v in a_skills.items() if k not in b_skills and v)}, f,
                  ensure_ascii=False, indent=1)
    d = d
    print(len(a_classes), "classes;", sum(1 for x in d if x["kind"] == "arelith"), "Arelith's own,",
          sum(1 for x in d if x["kind"] == "changed"), "changed,", sum(1 for x in d if x["kind"] == "same"), "unchanged")


if __name__ == "__main__":
    main()
