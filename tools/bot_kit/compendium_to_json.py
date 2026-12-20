"""Turn the build compendiums into Build Buddy .json files, plus an index for a bot.

    python compendium_to_json.py              # writes builds/*.json and builds/index.json
    python compendium_to_json.py --update     # first fetch the Top-Rated builds again from Google Sheets

Two lists, each build tagged in the index: "Top-Rated" (Build Compendium Revamped) and "Other" (the Arelith
Discord's older Build Compendium). They come from engine/data/builds (copies Build Buddy saved).
Also works on your own spreadsheets laid out like the Compendium's: see import_file() below.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))

import rules as R            # noqa: E402
import importer as I         # noqa: E402
import compendiums as C      # noqa: E402

DATA = R.GameData()


def import_sheet(rows, name=None, tab=""):
    """A Build from one spreadsheet tab's rows (a list of lists of cell text). Returns (build, notes)."""
    return I.from_rows(DATA, rows, name or I.sheet_title(rows), tab=tab)


def import_file(path):
    """[(build, notes)] for each build-shaped tab of an .xlsx / .csv file. One exported from Build Buddy comes back
    whole, gear and buffs too."""
    tabs = I.tabs_from_file(path)
    mine = I.from_export(DATA, tabs)
    if mine:
        return [mine[:2]]
    return [import_sheet(rows, I.sheet_title(rows, tab), tab) for tab, rows in tabs
            if I.level_rows(DATA, rows) >= 10]


def safe(name):
    return re.sub(r'[<>:"/\\|?*]+', "-", name).strip(" .")[:80] or "build"


def main():
    if "--update" in sys.argv:
        C.update_top_rated()
    out_dir = os.path.join(HERE, "builds")
    os.makedirs(out_dir, exist_ok=True)
    index, used = [], set()
    for comp in C.COMPENDIUMS:
        tag = "Top-Rated" if comp["key"] == "top" else "Other"
        for label, rows, link in C.load(comp["key"], DATA):
            if I.level_rows(DATA, rows) < 10:            # not a build tab (notes, gear lists...)
                continue
            group, tab = C.split_label(label)
            title = I.sheet_title(rows, "")
            name = f"{title} ({tab})" if title and re.search(r"\d", title) else f"{group} - {tab}"
            build, notes = import_sheet(rows, name, tab)
            p = R.Planner(DATA, build)
            last = p.last_level()
            classes = {DATA.classes[c]["name"]: n for c, n in p.classes_up_to(last).items()} if last else {}
            fname = safe(f"{tag} - {group} - {tab}" if tab else f"{tag} - {name}")
            while fname in used:
                fname += " (2)"
            used.add(fname)
            with open(os.path.join(out_dir, fname + ".json"), "w", encoding="utf-8") as f:
                json.dump(build.to_json(), f, indent=1)
            race = p.race()
            index.append({
                "file": fname + ".json",
                "list": tag,
                "group": group,
                "outdated": C.outdated(label),
                "also_in": re.findall(r"\(also in (.*)\)$", label)[0].split(", ") if "(also in" in label else [],
                "name": build.name,
                "race": race["name"] if race else None,
                "classes": classes,
                "levels": last,
                "link": link,
                "errors": sum(1 for x in p.problems() if x.kind == "error"),
                "import_notes": notes,
                "builder_notes": I.builder_notes(rows),
            })
            print(f"{tag}: {fname}")
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=1, ensure_ascii=False)
    print(f"\n{len(index)} builds written to {out_dir}")


if __name__ == "__main__":
    main()
