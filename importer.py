"""Read a Build Compendium sheet (level | class | feats | feats | ability) into a Build.

Builders write feats their own way ("Weapon Focus: 1h Edge", "SF:Abjuration", "ESF Discipline"),
so names are matched loosely; anything that can't be matched is kept in the build's notes.
"""
import difflib
import re
import rules as R

CLASS_ALIASES = {"ib": "Invisible Blade", "lm": "Loremaster", "spec": "Specialist", "wiz": "Wizard",
                 "rdd": "Dragon Disciple", "reddragondisciple": "Dragon Disciple", "pm": "Pale Master",
                 "wm": "Weapon Master", "weaponmaster": "Weapon Master", "sd": "Shadowdancer", "aa": "Arcane Archer",
                 "dd": "Earthkin Defender", "dwarvendefender": "Earthkin Defender", "bg": "Blackguard",
                 "fs": "Favored Soul", "fvs": "Favored Soul", "favouredsoul": "Favored Soul",
                 # NWN names Arelith changed: Purple Dragon Knight -> Knight, Champion of Torm -> Divine Champion
                 "pdk": "Knight", "purpledragonknight": "Knight", "cot": "Divine Champion",
                 "championoftorm": "Divine Champion", "dc": "Divine Champion", "sb": "Swashbuckler",
                 "swash": "Swashbuckler", "ds": "Dirgesinger", "zo": "Zhentarim Operative", "hs": "Harper Scout"}
# feat cells that only hold a reminder for the player ("Flex Feat", "[note 3]", "To Be Decided")
PLACEHOLDER = re.compile(r"^\W*(flex|free|tbd|to be decided|see note|several options|note|any|open|your choice|"
                         r"choice|filler|optional|ab|ac|hp|\d+)\b", re.I)
SCHOOL_WIZARDS = ("abjurer", "conjurer", "diviner", "enchanter", "evoker", "illusionist", "necromancer",
                  "transmuter", "transmutator")
WORDS = [  # builder shorthand -> the game's words (applied in order, on lowercased text)
    (r"\bimp\.?(?=\s|$)", "improved"), (r"\bimprovevd\b", "improved"), (r"\b(?:gr|gtr)\.?(?=\s)", "greater"),
    (r"^e\.\s*", "epic "), (r"\bwep(?:aon)?\b|\bwpn\b|\bwepaon\b", "weapon"), (r"\bcrit\b", "critical"),
    (r"\bspec\b", "specialization"), (r"\bprof\b", "proficiency"), (r"\beskf\b", "epic skill focus"),
    (r"\bskf\b", "skill focus"), (r"\bitwf\b", "improved two-weapon fighting"), (r"\btwf\b", "two-weapon fighting"),
    (r"\bedr\b", "epic damage reduction"), (r"\bad\b", "arcane defense"), (r"\bfe\s*:", "favored enemy:"),
    (r"\bauto[- ]?still\b", "automatic still spell"), (r"\bmummy ?dust\b", "epic spell: mummy dust"),
    (r"\bsimple experimental devices\b", "grenadier basics"), (r"\bsleight of hand\b", "sleight-of-hand"),
    (r"\bblindfight\b", "blind-fight"), (r"\bww attack\b|\bww\b", "whirlwind attack"),
    (r"\blesser pact\b", "pact"), (r"\bgreater secret(?: knowledge)?\b", "greater secret knowledge"), (r"\bskirmish maneuvers\b", "skirmish maneuver"),
    (r"\b(?:2\s*hand(?:ed)?|two\s*-?\s*handed|twohanded)\b", "two-handed"),
    (r"\b(?:1h|one-handed|one handed)\s+conc(?:ussion)?\b", "concussion"), (r"\bconc\b", "concussion"),
    (r"\babj\w*\b|\bajuration\b", "abjuration"), (r"\bconj\b", "conjuration"), (r"\bdiv\b", "divination"),
    (r"\bench\b", "enchantment"), (r"\bevoc?\b", "evocation"), (r"\bill(?:u|us)?\b", "illusion"),
    (r"\bnecro\b", "necromancy"), (r"\btrans\b", "transmutation"),
    (r"\bgreat str\b", "great strength"), (r"\bgreat dex\b", "great dexterity"), (r"\bgreat con\b", "great constitution"),
    (r"\bgreat int\b", "great intelligence"), (r"\bgreat wis\b", "great wisdom"), (r"\bgreat cha\b", "great charisma"),
    (r"\bdisciple\b", "discipline"), (r"\bamor\b", "armor"), (r"\beldrich\b", "eldritch"), (r"\bconuit\b", "conduit"),
    (r"\btoughnes\b", "toughness"), (r"\bplanar conduit\b", "epic spell: planar conduit"),
    (r"\b1h\b", "one-handed"), (r"\b2h\b", "two-handed"), (r"\bedge\b", "edged"),
    (r"\bewf\b", "epic weapon focus"), (r"\bews\b", "epic weapon specialization"),
    (r"\bwf\b", "weapon focus"), (r"\bws\b", "weapon specialization"), (r"\bic\b", "improved critical"),
    (r"\bgsf\b", "greater spell focus"), (r"\bsf\b", "spell focus"), (r"\bgreater sf\b", "greater spell focus"),
    (r"\bblind fight(ing)?\b", "blind-fight"), (r"\blighting\b", "lightning"),
    (r"\btwo weapon\b", "two-weapon"), (r"\bskirmisher'?s\b", "method: skirmish maneuver"),
    (r"\bsimple devices\b", "method: grenadier basics"), (r"\bstealth\b", "move silently"),
    (r"\bmove\b(?! silently)", "move silently"), (r"\bpath\s*:\s*", "path of the "),
]


def norm(s):
    s = s.lower().replace("’", "'")
    s = re.sub(r"[():,]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


class FeatMatcher:
    def __init__(self, data):
        self.d = data
        self.names = {}
        for f in data.feats.values():
            if (f["requires"].get("spell_level") or 0) >= 100:      # Arelith's retired feats
                continue
            self.names.setdefault(norm(f["name"]), f["id"])
        self.ambiguous = None
        self.fuzzy = None

    def find(self, text, esf_hint=None):
        """Best feat id for a builder's feat text, or None."""
        t = re.sub(r"\(read note\)|\(\d+\)", "", text.lower()).strip()
        for pat, rep in WORDS:
            t = re.sub(pat, rep, t)
        if len(t) < 4:                      # too short to be a feat once shorthand is expanded
            return None
        t = re.sub(r"\s+([1-3])$", lambda m: " " + "I" * int(m.group(1)), t)        # "Auto Still 3" -> III
        t = re.sub(r"\b(great \w+) i$", r"\1", t)
        t = re.sub(r"\bgreat (\w+) ii$", r"legendary \1", t)                       # "Great Strength II"
        m = re.match(r"(?:sf|spell focus)\s*:?\s*(.+)", t)
        if m and norm(m.group(1)) in {norm(s) for s in self.d.skill_by_name}:
            t = "skill focus " + m.group(1)
        # "ESF X": Epic Skill Focus when X is a skill, else Epic Spell Focus
        m = re.match(r"esf\s*:?\s*(.+)", t)
        if m:
            what = m.group(1).strip()
            kind = "skill" if norm(what).title() in {norm(s).title() for s in self.d.skill_by_name} else "spell"
            t = f"epic {kind} focus {what}"
        m = re.match(r"(epic )?skill focus\s*:?\s*(.+)", t)
        q = norm(t)
        if q in self.names:
            return self.names[q]
        toks = q.split()
        if not toks:
            return None
        hits = []
        for n, fid in self.names.items():
            nt = n.split()
            if all(any(w == x or (len(w) > 3 and x.startswith(w)) for x in nt) for w in toks):
                hits.append((n, fid))
        if not hits:
            # a small typo ("Experise", "Wepaon Focus"): the closest feat name, if it's very close
            close = [] if re.search(r"\d", q) else difflib.get_close_matches(q, list(self.names), n=1, cutoff=0.88)
            if close:
                self.fuzzy = close[0]
                return self.names[close[0]]
            return None
        hits.sort(key=lambda h: len(h[0]))
        # "Weapon Focus" alone fits every weapon group: the builder left the choice open
        stem = self.d.feats[hits[0][1]]["name"].split(" (")[0]
        same = [h for h in hits if self.d.feats[h[1]]["name"].split(" (")[0] == stem]
        if len(same) > 1 and "(" in self.d.feats[hits[0][1]]["name"]:
            self.ambiguous = stem
            return None
        return hits[0][1]


def find_class(data, text):
    t = text.strip().lower()
    t = re.sub(r"\s*\(.*?\)", "", t)          # "Cleric (WP)" -> "cleric"
    t = re.sub(r"\s*\d+\s*$", "", t).strip()   # "Enchanter 1" -> "enchanter"
    if not t:
        return None
    key = re.sub(r"[\s_'-]", "", t)
    if key in CLASS_ALIASES or t in CLASS_ALIASES:
        return data.class_by_name.get(CLASS_ALIASES.get(key) or CLASS_ALIASES[t], {}).get("id")
    for k in data.classes.values():
        if re.sub(r"[\s_'-]", "", (k.get("label") or "").lower()) == key or re.sub(r"[\s_'-]", "", k["name"].lower()) == key:
            return k["id"]
    if t in SCHOOL_WIZARDS:
        return data.class_by_name["Wizard"]["id"]
    for k in data.classes.values():
        if k["name"].lower() == t:
            return k["id"]
    for k in data.classes.values():
        if k["name"].lower().startswith(t):
            return k["id"]
    return None


INCREASE = re.compile(r"(?:\+1\s*(str|dex|con|int|wis|cha))|(?:(str|dex|con|int|wis|cha)\s*\+1)", re.I)


def from_rows(data, rows, name="Imported build", race=None):
    """A Build from a compendium tab's rows. Returns (build, notes about what didn't match).
    The race matters for the slots (Humans have an extra feat at 1): pass it, or it's read
    from the sheet's title row when it names one."""
    b = R.Build()
    b.name = name
    if race is None:
        head = " ".join(str(c) for r in rows[:3] for c in r).lower().replace("horc", "half-orc")
        for rname in sorted(data.race_by_name, key=len, reverse=True):
            if re.search(r"(?<![a-z])" + re.escape(rname.lower()) + r"(?![a-z])", head):
                race = data.race_by_name[rname]["id"]
                break
    b.race = race
    fm = FeatMatcher(data)
    notes = []
    pending = {}
    for row in rows:
        cells = [str(c).strip() for c in row]
        # the level is the first cell that's a number 1-30, the class the next non-empty cell
        idx = next((i for i, c in enumerate(cells) if c.isdigit() and 1 <= int(c) <= R.MAX_LEVEL), None)
        if idx is None or idx > 2:
            continue
        lv = int(cells[idx])
        rest = cells[idx + 1:]
        if not rest:
            continue
        cid = find_class(data, rest[0])
        if cid is None:
            if rest[0]:
                notes.append(f"Level {lv}: class '{rest[0]}' not recognised.")
            continue
        b.levels[lv - 1]["class"] = cid
        feats = []
        # level | class | feats | feats | ability: the sheets keep skills and stats in later columns
        for c in rest[1:4]:
            if not c or re.fullmatch(r"[\d\s()+\-]*", c):
                continue
            m = INCREASE.match(c.strip())
            if m:
                b.levels[lv - 1]["increase"] = (m.group(1) or m.group(2)).title()
                continue
            bare = c.strip().lower()
            if bare in ("str", "dex", "con", "int", "wis", "cha") and lv in R.ABILITY_INCREASE_LEVELS:
                b.levels[lv - 1]["increase"] = bare.title()            # "Str" alone in the ability column
                continue
            c = re.sub(r"\[\s*note\s*\d+\s*\]|\((?:free|read note|see note|\d+)\)", "", c, flags=re.I).strip()
            for part in re.split(r"\s+\+\s+|\s*/\s*(?=[A-Z])|\s*,\s*|\s+&\s+|\s+and\s+", c):   # "Dodge, Mobility"
                part = part.strip()
                if part.count("(") != part.count(")"):
                    part = part.strip("()").strip()
                if not part:
                    continue
                if re.search(r"\bor\b", part, re.I):
                    notes.append(f"Level {lv}: '{part}' is the player's choice: pick one.")
                    continue
                if PLACEHOLDER.match(part):
                    notes.append(f"Level {lv}: '{part}' left open by the builder.")
                    continue
                feats.append(part)
        pending[lv] = feats
    p = R.Planner(data, b)
    great_seen = set()
    for lv in sorted(pending):
        ids = []
        for text in pending[lv]:
            fm.ambiguous = fm.fuzzy = None
            fid = fm.find(text)
            if fid is not None and fm.fuzzy:
                notes.append(f"Level {lv}: read '{text}' as {data.feat_name(fid)} (check).")
            if fid is None:
                if fm.ambiguous:
                    notes.append(f"Level {lv}: '{text}' needs a choice ({fm.ambiguous} of which kind?).")
                else:
                    notes.append(f"Level {lv}: feat '{text}' not recognised.")
                continue
            n = data.feat_name(fid)
            if n.startswith("Great ") and n in great_seen:     # the second Great X is Legendary X
                leg = data.feat_by_name.get("Legendary " + n[len("Great "):])
                if leg:
                    fid = leg["id"]
            great_seen.add(n)
            ids.append(fid)
        _assign(p, lv, ids, notes)
    if notes:
        b.notes = "Import notes:\n" + "\n".join(notes)
    return b, notes


def _assign(p, lv, ids, notes):
    """Put this level's feats in its slots, trying every order for the fewest wrong-slot picks."""
    from itertools import permutations
    slots = p.slots_at(lv)
    if not ids:
        return
    if len(ids) > len(slots):
        for fid in ids[len(slots):]:
            notes.append(f"Level {lv}: no slot left for {p.d.feat_name(fid)}.")
        ids = ids[:len(slots)]
    best = None
    for perm in permutations(range(len(slots)), len(ids)):
        bad = sum(0 if p.slot_allows(slots[s][1], slots[s][2], fid, lv)[0] else 1 for s, fid in zip(perm, ids))
        if best is None or bad < best[0]:
            best = (bad, perm)
    p.b.levels[lv - 1]["feats"] = {slots[s][0]: fid for s, fid in zip(best[1], ids)}


# ------------------------------------------------------------ builders' own sheets: pasted cells, .csv, .xlsx
def rows_from_text(text):
    """Rows of cells from text copied out of Google Sheets or Excel (tab-separated) or a .csv file's text."""
    import csv
    import io
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    lines = [ln for ln in text.split("\n")]
    if any("\t" in ln for ln in lines):
        return [ln.split("\t") for ln in lines]
    sample = "\n".join(lines[:40])
    delim = ";" if sample.count(";") > sample.count(",") else ","
    return [row for row in csv.reader(io.StringIO(text), delimiter=delim)]


def _col(ref):
    """0 for the A in "A12", 27 for "AB3"."""
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def tabs_from_xlsx(path):
    """[(tab name, rows)] of an Excel .xlsx file (Google Sheets: File > Download > Microsoft Excel), read with
    Python's own zip and XML readers. Raises ValueError if it isn't one."""
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
          "p": "http://schemas.openxmlformats.org/package/2006/relationships"}
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as e:
        raise ValueError(f"not an Excel .xlsx file ({e})")
    with z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).findall("p:Relationship", ns):
                target = r.get("Target", "").lstrip("/")
                rels[r.get("Id")] = target if target.startswith("xl/") else "xl/" + target
        if "xl/workbook.xml" not in names:
            raise ValueError("not an Excel .xlsx file (no workbook inside)")
        out = []
        for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(f"{{{ns['m']}}}sheet"):
            part = rels.get(sh.get(f"{{{ns['r']}}}id"))
            if part not in names:
                continue
            grid = {}
            for c in ET.fromstring(z.read(part)).iter(f"{{{ns['m']}}}c"):
                ref, kind = c.get("r"), c.get("t")
                v = c.find("m:v", ns)
                if kind == "inlineStr":
                    val = "".join(t.text or "" for t in c.iter(f"{{{ns['m']}}}t"))
                elif v is None or v.text is None:
                    continue
                elif kind == "s":
                    val = shared[int(v.text)] if v.text.isdigit() and int(v.text) < len(shared) else ""
                elif kind in ("str", "e", "b"):
                    val = v.text
                else:                                    # a number: 1.0 -> "1"
                    try:
                        f = float(v.text)
                        val = str(int(f)) if f.is_integer() else v.text
                    except ValueError:
                        val = v.text
                if ref:
                    row = int(re.search(r"\d+", ref).group(0)) - 1
                    grid.setdefault(row, {})[_col(ref)] = val
            rows = []
            for r in range(max(grid) + 1 if grid else 0):
                cells = grid.get(r, {})
                rows.append([cells.get(i, "") for i in range(max(cells) + 1)] if cells else [])
            out.append((sh.get("name", "Sheet"), rows))
        return out


def tabs_from_file(path):
    """[(tab name, rows)] of a spreadsheet file: .xlsx, or .csv / .tsv / .txt text. Raises ValueError."""
    import os
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        return tabs_from_xlsx(path)
    if ext in (".xls", ".ods", ".numbers"):
        raise ValueError("save it as .xlsx or .csv first (in Excel or Google Sheets: Download / Save as)")
    try:
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
    except UnicodeDecodeError:
        with open(path, encoding="cp1252") as f:
            text = f.read()
    return [(os.path.splitext(os.path.basename(path))[0], rows_from_text(text))]


def level_rows(data, rows):
    """How many rows read as "level | class": 0 means it isn't laid out as a build sheet."""
    n = 0
    for row in rows:
        cells = [str(c).strip() for c in row]
        idx = next((i for i, c in enumerate(cells) if c.isdigit() and 1 <= int(c) <= R.MAX_LEVEL), None)
        if idx is not None and idx <= 2 and idx + 1 < len(cells) and find_class(data, cells[idx + 1]) is not None:
            n += 1
    return n


def sheet_title(rows, fallback="Imported build"):
    """The build's name from the first cell with words in it (sheets usually start with a title), else fallback."""
    for row in rows[:3]:
        for c in row:
            c = str(c).strip()
            if re.search(r"[A-Za-z]{3}", c) and len(c) <= 80:
                return c
    return fallback
