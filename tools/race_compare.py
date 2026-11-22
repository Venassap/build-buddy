"""Races: the wiki's Stats tables (base race, award points, ECL, ability changes,
feats) against Arelith's racialtypes.2da. Writes data\\races.json."""
import json
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedata as g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
ABS = ("STR", "DEX", "CON", "INT", "WIS", "CHA")


def stats_from_wiki(text):
    """The Stats table: Race | Base Race | Points | ECL | STR ... CHA, then
    Start Location | Alignment | Languages | Feats | Bonus | Other."""
    lines = text.splitlines()
    out = {}
    for i, ln in enumerate(lines):
        if ln.startswith("Race | Base Race") and i + 1 < len(lines):
            head = [h.strip() for h in ln.split(" | ")]
            vals = [v.strip() for v in lines[i + 1].split(" | ")]
            row = dict(zip(head, vals))
            out["base_race"] = row.get("Base Race")
            m = re.search(r"(\d+)", row.get("Points", "") or "")
            out["points"] = int(m.group(1)) if m else None
            m = re.search(r"([+-]?\d+)", row.get("ECL", "") or "")
            out["ecl"] = int(m.group(1)) if m else None
            out["abilities"] = {}
            for a in ABS:
                m = re.search(r"([+-]?\d+)", row.get(a, "") or "")
                out["abilities"][a.title()] = int(m.group(1)) if m else None
        if ln.startswith("Start Location | Alignment") and i + 1 < len(lines):
            head = [h.strip() for h in ln.split(" | ")]
            vals = [v.strip() for v in lines[i + 1].split(" | ")]
            row = dict(zip(head, vals))
            out["alignment"] = row.get("Alignment")
            out["languages"] = row.get("Languages")
            out["feats_text"] = row.get("Feats")
            out["bonus_text"] = row.get("Bonus")
            out["other_text"] = row.get("Other")
    return out


def main():
    a, b = g.Arelith(), g.BaseGame()
    t = g.Texts(b, a)
    rows = g.parse_2da(a.get("racialtypes") or b.get("racialtypes"))
    files = {}
    for r in rows:
        name = t(r.get("Name")).strip()
        if not name:
            continue
        files[name.lower()] = {
            "id": int(r["#"]), "label": r["Label"], "name": name, "player": r.get("PlayerRace") == "1",
            "abilities": {k.title(): int(r.get(k.title() + "Adjust") or 0) for k in ABS},
            "ecl": int(r["ECL"]) if (r.get("ECL") or "").lstrip("-").isdigit() else 0,
            "favored": r.get("Favored"), "feats_table": r.get("FeatsTable"),
            "award_tier": r.get("AwardTier"), "award_base": r.get("AwardBaseRace"),
            "extra_skill_points": r.get("ExtraSkillPointsPerLevel"),
            "extra_feats_l1": r.get("ExtraFeatsAtFirstLevel"),
        }
    pages = json.load(open(os.path.join(DATA, "wiki", "arelith_wiki_races.json"), encoding="utf-8"))["pages"]
    races = []
    for name, text in sorted(pages.items()):
        if name == "Epic Sacrifice":
            continue
        w = stats_from_wiki(text)
        f = files.get(name.lower())
        entry = {"name": name, "wiki": w, "files": f}
        if not w.get("abilities"):
            entry["note"] = "no Stats table on the wiki page (an overview page?)"
        elif f:
            diffs = []
            for k, v in w["abilities"].items():
                if v is not None and v != f["abilities"].get(k):
                    diffs.append(f"{k}: wiki {v:+d}, files {f['abilities'][k]:+d}")
            if w.get("ecl") is not None and w["ecl"] != f["ecl"]:
                diffs.append(f"ECL: wiki {w['ecl']:+d}, files {f['ecl']:+d}")
            entry["diffs"] = diffs
        races.append(entry)
    json.dump({"races": races, "file_races": list(files.values())},
              open(os.path.join(DATA, "races.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    matched = [r for r in races if r["files"] and r["wiki"].get("abilities")]
    print(len(races), "wiki race pages;", len(matched), "matched in the files;",
          sum(1 for r in matched if not r.get("diffs")), "agree on abilities and ECL")
    for r in races:
        w = r["wiki"]
        if not w.get("abilities"):
            print(f"  {r['name']:22} (no stats table)")
            continue
        ab = " ".join(f"{k}{v:+d}" for k, v in w["abilities"].items() if v)
        print(f"  {r['name']:22} base={w.get('base_race')!s:18} pts={w.get('points')!s:4} ECL={w.get('ecl')!s:3} {ab:28}"
              f" {'FILES ' + str(r['files']['id']) if r['files'] else 'not in files'} {r.get('diffs') or ''}")


if __name__ == "__main__":
    main()
