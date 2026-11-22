"""Read each race's alignment rule and start locations from the saved wiki race pages
(data/wiki/arelith_wiki_races.json, the "Start Location | Alignment | ..." table) into
data/wiki/race_rules.json.  Run: py tools\\race_rules.py"""
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI = os.path.join(HERE, "data", "wiki")
ALL = ["LG", "NG", "CG", "LN", "TN", "CN", "LE", "NE", "CE"]
NON_GOOD = [a for a in ALL if a[1] != "G"]
NON_LAWFUL = [a for a in ALL if a[0] != "L"]
EVIL = ["LE", "NE", "CE"]

# the wiki's wording -> alignments allowed
WORDING = {
    "any": ALL,
    "non-good": NON_GOOD, "non good": NON_GOOD,
    "non-lawful": NON_LAWFUL,
    "non-lawfulexcept for level 1 paladins": NON_LAWFUL,
    "non-lawfulnon-good": [a for a in NON_GOOD if a[0] != "L"],
    "lawful evilneutral evil": ["LE", "NE"],
    "any neutral": ["LN", "NG", "TN", "CN", "NE"],
    "any evil": EVIL, "evil": EVIL,
    "non-good and non-chaotic": ["LN", "TN", "LE", "NE"],
    "lawful evil": ["LE"],
}
# Build Buddy's race name -> the row on the wiki that covers it
ROW = {"Elf": "Moon Elf", "Dwarf": "Shield Dwarf", "Gnome": "Rock Gnome", "Halfling": "Lightfoot Halfling"}
# races whose page has no table, from the page's own text
TEXT = {"Yuan-ti Pureblood": ("Any Evil", "wiki Yuan-ti page: 'Alignment restriction: Any Evil'")}
NOTES = {
    "Drow": "a Medium award allows a good drow",
    "Avariel": "level 1 Paladins are the exception",
    "Gith": "Githyanki: non-good; Githzerai: any neutral",
}


def rows(pages):
    """{race row name: (alignment text, start location text)} from every page's stats table."""
    out = {}
    for t in pages.values():
        lines = t.split("\n")
        for i, l in enumerate(lines):
            if not l.startswith("Race | Base Race"):
                continue
            j, race = i + 1, None
            while j < len(lines) and lines[j].count("|") >= 5 and not lines[j].startswith("Start Location"):
                race = lines[j].split("|")[0].strip().strip("[]")
                j += 1
            while j < len(lines) and not lines[j].startswith("Start Location"):
                j += 1
            if race and j + 1 < len(lines):
                cells = [c.strip() for c in lines[j + 1].split("|")]
                out[race] = (cells[1], cells[0])
    return out


def main():
    pages = json.load(open(os.path.join(WIKI, "arelith_wiki_races.json"), encoding="utf-8"))["pages"]
    races = json.load(open(os.path.join(HERE, "data", "race_feats.json"), encoding="utf-8"))["races"]
    table = rows(pages)
    out, unread = {}, []
    for r in sorted(x["name"] for x in races):
        if r == "Gith":            # two races behind one name: Build Buddy can't tell which
            out[r] = {"alignments": ALL, "wiki": "Githyanki non-good / Githzerai any neutral", "note": NOTES[r],
                      "slave": False, "outcast": False}
            continue
        if r in TEXT:
            words, start = TEXT[r][0], ""
        elif ROW.get(r, r) in table:
            words, start = table[ROW.get(r, r)]
        else:
            unread.append(r)
            continue
        allowed = WORDING.get(words.lower().strip())
        if allowed is None:
            unread.append(f"{r} ({words!r})")
            continue
        out[r] = {"alignments": allowed, "wiki": re.sub(r"(?<=[a-z])(?=[A-Z])", " / ", words),
                  "slave": "Andunor:Slave" in start, "outcast": "Andunor:Outcast" in start}
        if r in NOTES:
            out[r]["note"] = NOTES[r]
    json.dump({"source": "wiki.nwnarelith.com race pages (saved 2026-11-21), Stats table: Alignment and "
                         "Start Location (Andunor:Slave / Andunor:Outcast). Outcast: non-good only "
                         "(wiki Backgrounds).", "races": out},
              open(os.path.join(WIKI, "race_rules.json"), "w", encoding="utf-8"), indent=1)
    print(len(out), "races written; unread:", unread or "none")


if __name__ == "__main__":
    main()
