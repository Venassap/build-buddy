"""Spells known by class level, for the classes that learn a set number (Sorcerer, Bard...): {class: [per class level,
[cantrips, level 1, ...]]}, 30 rows each. Read from the "Known spells" tables in the saved wiki pages, so it needs no
game files. Adds "known" to data\\spells.json. tools/spell_data.py reads the same from the game's cls_spkn_* tables
and says where the two differ."""
import json
import os
import re

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def from_wiki(classes):
    with open(os.path.join(DATA, "wiki", "arelith_wiki_pages.json"), encoding="utf-8") as f:
        pages = json.load(f)["pages"]
    out = {}
    for cls in classes:
        page = pages[cls]
        page = page if isinstance(page, str) else page.get("text") or "\n".join(str(v) for v in page.values())
        rows = {}
        lines = page.split("\n")
        for i, line in enumerate(lines):
            if "Known spells" not in line or "|" not in line:
                continue
            at = next(j for j in range(i + 1, i + 3) if "0th" in lines[j])
            n = [c.strip() for c in lines[at].split("|")]
            n = n[len(n) - 1 - n[::-1].index("0th"):]                       # 0th, 1st... of the last block
            both = lines[at].count("0th") == 2
            first = both and line.index("Known spells") < line.find("Base spells")      # Harbinger: known, then slots
            for row in lines[at + 1:]:
                m = re.match(r"\s*(\d+)(?:st|nd|rd|th)?\+?\s*\|", row)
                if not m:
                    break
                cells = [c.strip() for c in row.split("|")]
                cells = cells[-2 * len(n):-len(n)] if first else cells[-len(n):]
                rows[int(m.group(1))] = [int(c) for c in cells if c.isdigit()]
        for lv in range(1, 31):                                             # a level that isn't listed adds nothing
            rows.setdefault(lv, rows.get(lv - 1))
        out[cls] = [rows[lv] for lv in range(1, 31)]
    return out


if __name__ == "__main__":
    path = os.path.join(DATA, "spells.json")
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    d["known"] = from_wiki(d["learns"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    for c, rows in d["known"].items():
        print(c, *[f"{i + 1}:{r}" for i, r in enumerate(rows)], sep="\n  ")
