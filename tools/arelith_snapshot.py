"""Catch what an Arelith update changed, announced or not.

    py -B tools\\arelith_snapshot.py            save a snapshot of the game files (NWN closed), then compare it with the one before
    py -B tools\\arelith_snapshot.py --compare  compare the two newest snapshots again (or name two: --compare OLD.zip NEW.zip)

A snapshot is a zip in "Arelith snapshots" with every table (2DA) and text (TLK) Arelith sends to the PC, and the base game's
rule tables and texts it still uses. The folder isn't on GitHub: the files are Arelith's and BioWare's. What only the server
knows (its scripts) isn't in these files, so a change there can't be seen here. Only reads the game; never run while NWN is running."""
import difflib
import json
import os
import re
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gamedata as g

FOLDER = os.path.join(os.path.dirname(HERE), "Arelith snapshots")

# the tables Build Buddy's data is made from, or whose numbers it uses
USED = re.compile(r"^(classes|feat|spells|skills|racialtypes|subraces|bloodlines|baseitems|domains|masterfeats|polymorph|itempropdef|"
                  r"itemprops|creaturesize|damagetypes|deities|enchanting_\w+|iprp_\w+|cls_\w+|race_feat_\w+|ruleset|encumbrance|"
                  r"ranges|exptable)$")
OTHER_RULES = re.compile(r"^(packages|packs?\w+|packft\w+|languages|outcast_bckgrnd|effecticons|loadhints|stringtokens|"
                         r"damagetypegroups|creaturespeed|namefilter)$")
# columns that hold a text's number
TEXT_COLUMNS = {"name", "description", "feat", "strref", "stringref", "plural", "lower", "spelldesc", "altmessage", "convername",
                "convernamelower", "nameplural", "biography", "gamestrref", "gamestring", "charsheetstrref", "portfolio", "title", "hint",
                "baseitemstatref", "strref1", "strref2", "strref3", "strref4"}
# how it looks and sounds, not what it does
LOOKS = re.compile(r"(?i)icon|sound|visual|anim|^proj|^vfx$|model|envmap|colou?r|portrait|appearance|invslot|storepanel|^toolscategories$|"
                   r"^constant$|namegentable|^cr|^effcr|^ar_scale$|rotate|^abrev$|genderspecific|qbbehaviour")
FEAT_COLUMNS = re.compile(r"(?i)^(prereqfeat\d|orreqfeat\d|successor|featindex|featid|reqfeat\d|feat\d|grantedfeat|castablefeat|favoredenemyfeat|"
                          r"weapon\w*feat|epicweapon\w*feat)$")
SPELL_COLUMNS = re.compile(r"(?i)^(spellid|spellindex|level_\d|subradspell\d|master|counter\d)$")
SKILL_COLUMNS = re.compile(r"(?i)^(reqskill2?|skillindex)$")
KEYS = ("FeatIndex", "SkillIndex")                  # these rows are named by what they point to: rows may move


# ---------------------------------------------------------------- a snapshot
class Snapshot:
    """The files of one snapshot: {"arelith/feat.2da": bytes, "arelith.tlk": bytes, "base/cls_atk_1.2da": ..., "base.tlk": ...}."""

    def __init__(self, files, info=None):
        self.info = info or {}
        self.tables = {}
        for kind in ("base", "arelith"):            # Arelith's table wins
            for path, data in files.items():
                if path.startswith(kind + "/") and path.endswith(".2da"):
                    self.tables[path[len(kind) + 1:-4]] = data
        self._base = g.tlk_reader(files["base.tlk"]) if files.get("base.tlk") else (lambda i: "")
        custom = files.get("arelith.tlk")
        self._custom = g.tlk_reader(custom) if custom else (lambda i: "")
        self.custom_count = int.from_bytes(custom[12:16], "little") if custom else 0
        self._rows = {}

    @classmethod
    def load(cls, path):
        with zipfile.ZipFile(path) as z:
            files = {n: z.read(n) for n in z.namelist()}
        return cls(files, json.loads(files.pop("info.json", b"{}")))

    def rows(self, table):
        if table not in self._rows:
            self._rows[table] = g.parse_2da(self.tables.get(table)) or []
        return self._rows[table]

    def custom_text(self, i):
        return self._custom(i)

    def text(self, ref):
        try:
            v = int(ref)
        except (TypeError, ValueError):
            return ref or ""
        if v < 0:
            return ""
        return (self._custom(v - g.CUSTOM_TLK) if v >= g.CUSTOM_TLK else self._base(v)).strip()

    def name(self, table, number):
        """The name of a row: "Dodge" for feat 10."""
        for r in self.rows(table):
            if r["#"] == str(number):
                return self.row_name(r)
        return f"number {number}"

    def row_name(self, r):
        low = {k.lower(): v for k, v in r.items()}
        for col in ("feat", "name", "strref", "stringref", "title"):
            t = self.text(low.get(col)) if low.get(col) else ""
            if t:
                return " ".join(t.split())[:70]
        for col in ("label", "featlabel", "skilllabel", "level"):
            if low.get(col):
                return ("level " if col == "level" else "") + str(low[col])
        return f"row {r['#']}"

    def value(self, col, v):
        """A cell as a person would read it."""
        if v is None:
            return "nothing"
        for pat, table in ((FEAT_COLUMNS, "feat"), (SPELL_COLUMNS, "spells"), (SKILL_COLUMNS, "skills")):
            if pat.match(col) and re.fullmatch(r"\d+", v) and table in self.tables:
                return f"{self.name(table, v)} ({v})"
        return v


def table_title(new, old, table):
    """"Monk: feats (cls_feat_monk)" for a class's or a race's own table."""
    kinds = {"AttackBonusTable": "attack bonus", "FeatsTable": "feats", "SavingThrowTable": "saving throws", "SkillsTable": "class skills",
             "BonusFeatsTable": "bonus feat levels", "SpellGainTable": "spell slots", "SpellKnownTable": "spells known",
             "PreReqTable": "requirements", "StatGainTable": "ability gains"}
    for s in (new, old):
        for source in ("classes", "racialtypes"):
            for col, what in kinds.items():
                who = [s.row_name(r) for r in s.rows(source) if (r.get(col) or "").lower() == table and
                       (source == "racialtypes" or r.get("PlayerClass") == "1")]
                if who:
                    return f"{', '.join(dict.fromkeys(who))}: {what} ({table})"
    plain = {"feat": "Feats", "spells": "Spells", "classes": "Classes", "skills": "Skills", "racialtypes": "Races", "baseitems": "Item types",
             "domains": "Domains", "deities": "Deities", "subraces": "Award subraces", "bloodlines": "Bloodlines",
             "polymorph": "Shapes", "itempropdef": "Item properties", "creaturesize": "Creature sizes", "ruleset": "Game settings"}
    return f"{plain[table]} ({table})" if table in plain else table


# ---------------------------------------------------------------- comparing
def text_change(a, b):
    """The lines of a text that changed: ["- old line", "+ new line"]."""
    x, y = ([" ".join(l.split()) for l in t.replace("\r", "\n").split("\n") if l.strip()] for t in (a, b))
    return [l for l in difflib.ndiff(x, y) if l[:2] in ("- ", "+ ")]


def keyed(rows):
    """{key: row}: by the feat or skill a row points to when that's unique, else by its number."""
    for k in KEYS:
        if rows and k in rows[0]:
            ids = [r.get(k) for r in rows if r.get(k)]
            if len(ids) == len(set(ids)):
                return {r[k]: r for r in rows if r.get(k)}
    return {r["#"]: r for r in rows}


def empty(r):
    return not any(v not in (None, "", "0") for k, v in r.items() if k not in ("#",) and k.lower() != "label")


def compare_table(old, new, table, seen_texts):
    """(lines, how many looks-only changes) for one table."""
    a, b = keyed(old.rows(table)), keyed(new.rows(table))
    if set(a) != set(b) and any(k in (old.rows(table) or [{}])[0] for k in KEYS) != any(k in (new.rows(table) or [{}])[0] for k in KEYS):
        a, b = ({r["#"]: r for r in s.rows(table)} for s in (old, new))
    lines, looks = [], 0
    ca, cb = (set((s.rows(table) or [{}])[0]) for s in (old, new))
    for col in sorted(cb ^ ca):                     # a column of its own: one line, not one a row
        lines.append(f"{'NEW' if col in cb else 'REMOVED'} COLUMN: {col} (filled in {sum(r.get(col) is not None for r in (b if col in cb else a).values())} rows)")
    for key in list(dict.fromkeys(list(b) + list(a))):
        ra, rb = a.get(key), b.get(key)
        # "New": wasn't there, or was an empty row kept for later
        if rb and (ra is None or empty(ra)) and not empty(rb):
            lines.append(f"NEW: {named(new, table, key, rb)}")
            for col, v in rb.items():
                if col.lower() in TEXT_COLUMNS and v:
                    seen_texts.add(v)
                    if col.lower() in ("description", "spelldesc") and new.text(v):
                        lines += ["    " + l for l in new.text(v).replace("\r", "\n").split("\n") if l.strip()]
                elif col != "#" and v not in (None, "0") and not (v == "-1" and FEAT_COLUMNS.match(col)) and not LOOKS.search(col) and "label" not in col.lower():
                    lines.append(f"    {col}: {new.value(col, v)}")
            continue
        if ra and (rb is None or empty(rb)):
            if not empty(ra):
                lines.append(f"REMOVED: {named(old, table, key, ra)}")
            continue
        if not ra or not rb:
            continue
        changes = []
        for col in dict.fromkeys(list(rb) + list(ra)):
            va, vb = ra.get(col), rb.get(col)
            if col == "#" or "label" in col.lower() or (col in ca) != (col in cb):
                continue
            if col.lower() in TEXT_COLUMNS:
                ta, tb = old.text(va), new.text(vb)
                seen_texts.update(x for x in (va, vb) if x)
                if ta == tb:
                    continue
                if "\n" in ta + tb or len(ta + tb) > 160:
                    changes.append(f"    {col}, the text changed:")
                    changes += ["        " + l for l in text_change(ta, tb)] or ["        (only spacing)"]
                else:
                    changes.append(f'    {col}: "{ta}" -> "{tb}"')
            elif va != vb:
                if LOOKS.search(col):
                    looks += 1
                else:
                    changes.append(f"    {col}: {old.value(col, va)} -> {new.value(col, vb)}")
        if changes:
            lines.append(f"CHANGED: {named(new, table, key, rb)}")
            lines += changes
    return lines, looks


def named(s, table, key, r):
    for k, source in (("FeatIndex", "feat"), ("SkillIndex", "skills")):
        if r.get(k) and source in s.tables and table != source:
            extra = f", at level {r['GrantedOnLevel']}" if r.get("GrantedOnLevel") not in (None, "-1", "99") else ""
            return f"{s.name(source, r[k])}{extra}"
    name = s.row_name(r)
    return name if name.startswith(("row ", "level ")) else f"{name} (row {r['#']})"


def compare(old, new):
    """[(section, [(title, lines)])] and the counts of what was left out."""
    used, other, seen, looks, visual = [], [], set(), 0, []
    for table in sorted(set(old.tables) | set(new.tables)):
        a, b = old.tables.get(table), new.tables.get(table)
        rules = USED.match(table)
        if not rules and not OTHER_RULES.match(table):
            if a != b:
                visual.append(table)
            continue
        if a is None or b is None:
            lines = ["The whole table is new." if a is None else "The whole table is gone."]
        else:
            lines, n = compare_table(old, new, table, seen)      # (also when the table is the same: its texts can change)
            looks += n
        if lines:
            (used if rules else other).append((table_title(new, old, table), lines))
    texts = []
    for i in range(max(old.custom_count, new.custom_count)):
        x, y = (s.custom_text(i) if i < s.custom_count else "" for s in (old, new))
        if x.strip() != y.strip() and str(i + g.CUSTOM_TLK) not in seen:
            texts += [f"Text {i}:"] + ["    " + l for l in text_change(x, y) or ["(only spacing)"]]
    out = [("WHAT BUILD BUDDY USES", used), ("OTHER RULE TABLES", other)]
    if texts:
        out.append(("OTHER TEXTS (menus, messages, item texts...)", [("Texts no rule table points to", texts)]))
    return out, looks, visual


def report(old, new):
    """The comparison as a text to read."""
    out, looks, visual = compare(old, new)
    when = [s.info.get("taken", "?") + (f" (Arelith files of {s.info['files_from']})" if s.info.get("files_from") else "") for s in (old, new)]
    t = ["What changed in Arelith's files", f"Old snapshot: {when[0]}", f"New snapshot: {when[1]}", "",
         "Compare this with Arelith's own update notes: what's here but not there is a quiet change.",
         "Changes made only on the server aren't in these files.", ""]
    for section, tables in out:
        t += ["=" * 100, section, "=" * 100]
        if not tables:
            t.append("Nothing changed.")
        for title, lines in tables:
            t += ["", "--- " + title] + lines
        t.append("")
    if looks or visual:
        t.append(f"Left out, looks and sounds only: {looks} cells in the tables above" +
                 (f"; these tables: {', '.join(visual)}" if visual else "") + ".")
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------- taking one
def nwn_running():
    try:
        r = subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace")
    except OSError:
        sys.exit("Couldn't check whether NWN is running, so nothing was read.")
    if r.returncode or not r.stdout.strip():
        sys.exit("Couldn't check whether NWN is running, so nothing was read.")
    return re.search(r"(?i)nwmain|nwserver", r.stdout) is not None


def take(folder=FOLDER):
    """Save a snapshot; None if Arelith's files are the same as in the newest one."""
    if nwn_running():
        sys.exit("Neverwinter Nights is running. Close it first.")
    if any(n.endswith("-wal") and os.path.getsize(os.path.join(g.nwsync_dir(), n)) for n in os.listdir(g.nwsync_dir())):
        sys.exit("NWN hasn't finished saving its last download. Start NWN, close it normally and try again.")
    a, base = g.Arelith(), g.BaseGame()
    last = snapshots(folder)
    if last and Snapshot.load(last[-1]).info.get("manifest") == a.manifest:
        return None
    files = {f"arelith/{n}.2da": a.get(n) for n in a.names()}
    files["arelith.tlk"] = a.get("arelith", g.T_TLK)
    for ref, rtype in base.index:
        if rtype == g.T_2DA and f"arelith/{ref}.2da" not in files and (USED.match(ref) or OTHER_RULES.match(ref)):
            files[f"base/{ref}.2da"] = base.get(ref)
    files["base.tlk"] = base.tlk()
    missing = [n for n, d in files.items() if not d]
    if missing:
        sys.exit("Couldn't read these, so no snapshot was saved: " + ", ".join(missing[:10]))
    files["info.json"] = json.dumps({"taken": time.strftime("%Y-%m-%d %H:%M"), "manifest": a.manifest,
                                     "files_from": time.strftime("%Y-%m-%d", time.localtime(a.manifest_time))}).encode()
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, time.strftime("Arelith %Y-%m-%d %H%M.zip"))
    with zipfile.ZipFile(path + ".part", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    os.replace(path + ".part", path)
    return path


def snapshots(folder=FOLDER):
    return sorted(os.path.join(folder, n) for n in os.listdir(folder) if re.fullmatch(r"Arelith [\d-]+ \d+\.zip", n)) \
        if os.path.isdir(folder) else []


def write_report(old, new):
    names = [os.path.basename(p)[:-4].replace("Arelith ", "") for p in (old, new)]
    path = os.path.join(os.path.dirname(new), f"Changes {names[0]} to {names[1]}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report(Snapshot.load(old), Snapshot.load(new)))
    return path


def main(args):
    if args[:1] == ["--compare"]:
        two = args[1:3] if len(args) >= 3 else snapshots()[-2:]
        if len(two) < 2:
            sys.exit("There's only one snapshot so far: nothing to compare yet.")
        print("Written:", write_report(*two))
        return
    before = snapshots()
    path = take()
    if not path:
        print("Arelith's files haven't changed since the newest snapshot:", before[-1])
        return
    print("Saved:", path, f"({os.path.getsize(path) // 1024} KB)")
    if before:
        print("Written:", write_report(before[-1], path))


if __name__ == "__main__":
    main(sys.argv[1:])
