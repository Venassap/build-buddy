"""Lets Build Buddy make builds (maker.py) and writes them out for people to judge.

    py -B tools/make_builds.py [folder] [Rogue Warlock Fighter]

For each build: a .json that opens in Build Buddy, a spreadsheet to share, and one text file with all of them. It takes a minute or two for each
way of fighting. It never writes in the Builds folder: that's the user's own.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import maker as M          # noqa: E402
import rules as R          # noqa: E402
import sharetext as ST     # noqa: E402
import sheetexport as SE   # noqa: E402

FOLDER = os.path.join(HERE, "Made by Build Buddy")


NOTES = ("Made by Build Buddy itself, as a first try. Not tested in the PGCC.\n"
         "In typical gear (+12 to the main abilities and Con, ordinary items, Haste, Mage Armor, Barkskin): {}")


def typical(m):
    """One line: the numbers in the plain gear every build is judged in."""
    n = m.numbers
    out = f"AB {n['AB']}, AC {n['AC']}, HP {n['HP']}, Fort/Ref/Will {'/'.join(str(n['saves'][k]) for k in 'FRW')}, Discipline {n['Discipline']}, "
    if m.style == "blast":
        return out + f"Eldritch Blast {n['dice']}d6"
    out += f"damage a round {n['plain']:.0f}"
    return out + (f" ({n['sneak']:.0f} when every hit is a sneak attack)" if n["sneak"] > n["plain"] + 1 else "")


def write(data, made, folder, tag):
    out = []
    for m in made:
        p = R.Planner(data, m.build)
        out += [ST.text(p, [k for k, _, _ in ST.PARTS], "Plain text"), "", "In typical gear: " + typical(m)]
        out += ["Still to do: " + x.text for x in p.problems() if x.kind == "warning" and "deity" in x.text]
        out += ["", "=" * 70, ""]
        m.build.notes = NOTES.format(typical(m))
        name = m.build.name.replace(" / ", ", ").replace(":", " -")
        with open(os.path.join(folder, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(m.build.to_json(), f, indent=1)
        SE.export(data, m.build, os.path.join(folder, name + ".xlsx"))
    with open(os.path.join(folder, tag + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def main():
    args = sys.argv[1:]
    mains = [a for a in args if a in M.MAIN] or list(M.MAIN)
    folder = next((a for a in args if a not in M.MAIN), FOLDER)
    if os.path.basename(os.path.abspath(folder)).lower() == "builds":
        sys.exit("Not the Builds folder: it's the user's own.")
    os.makedirs(folder, exist_ok=True)
    data = R.GameData()
    habits = M.Habits(data)
    for cls in mains:
        for style in M.MAIN[cls]:
            made = M.make(data, cls, style, habits)
            write(data, made, folder, f"{cls}, {M.STYLES[style]}")
            for m in made:
                print(f"{cls}, {M.STYLES[style]}: {m.classes}, {m.score:.2f}: {typical(m)}", flush=True)


if __name__ == "__main__":
    main()
