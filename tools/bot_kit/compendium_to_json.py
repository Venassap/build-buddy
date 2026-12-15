"""Turn the Discord Build Compendium's sheets into Build Buddy .json files, plus an index for a bot.

    python compendium_to_json.py              # writes builds/*.json and builds/index.json

The sheets come from engine/data/builds/arelith_build_compendium.json (a copy Build Buddy saved; see "saved" in it).
Also works on your own spreadsheets laid out like the Compendium's: see import_sheet() below.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))

import rules as R            # noqa: E402
import importer as I         # noqa: E402

DATA = R.GameData()


def import_sheet(rows, name=None):
    """A Build from one spreadsheet tab's rows (a list of lists of cell text). Returns (build, notes)."""
    return I.from_rows(DATA, rows, name or I.sheet_title(rows))


def import_file(path):
    """[(build, notes)] for each build-shaped tab of an .xlsx / .csv file."""
    return [import_sheet(rows, I.sheet_title(rows, tab)) for tab, rows in I.tabs_from_file(path)
            if I.level_rows(DATA, rows) >= 10]


def safe(name):
    return re.sub(r'[<>:"/\\|?*]+', "-", name).strip(" .")[:80] or "build"


def main():
    with open(os.path.join(HERE, "engine", "data", "builds", "arelith_build_compendium.json"), encoding="utf-8") as f:
        comp = json.load(f)
    out_dir = os.path.join(HERE, "builds")
    os.makedirs(out_dir, exist_ok=True)
    index, used, names = [], set(), set()
    for sheet_id, sheet in comp["sheets"].items():
        for tab in sheet["tabs"]:
            rows = tab["rows"]
            if I.level_rows(DATA, rows) < 10:            # not a build tab (notes, gear lists...)
                continue
            name = I.sheet_title(rows)
            if len(name.split()) < 2:                    # a header cell ("Class", "Feats"), not a title
                name = (sheet.get("names") or [re.sub(r"\.xlsx?$", "", sheet.get("title", ""))])[0] or name
            if name in names:                            # one sheet, several versions: add the tab's name
                name += f" ({tab['name']})"
            names.add(name)
            build, notes = import_sheet(rows, name)
            p = R.Planner(DATA, build)
            last = p.last_level()
            classes = {DATA.classes[c]["name"]: n for c, n in p.classes_up_to(last).items()} if last else {}
            fname = safe(build.name)
            while fname in used:
                fname += " (2)"
            used.add(fname)
            with open(os.path.join(out_dir, fname + ".json"), "w", encoding="utf-8") as f:
                json.dump(build.to_json(), f, indent=1)
            race = p.race()
            index.append({
                "file": fname + ".json",
                "name": build.name,
                "race": race["name"] if race else None,
                "classes": classes,
                "levels": last,
                "link": f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit#gid={tab['gid']}",
                "errors": sum(1 for x in p.problems() if x.kind == "error"),
                "import_notes": notes,
            })
            print(f"{fname}: {' / '.join(f'{c} {n}' for c, n in classes.items())}")
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=1, ensure_ascii=False)
    print(f"\n{len(index)} builds written to {out_dir}")


if __name__ == "__main__":
    main()
