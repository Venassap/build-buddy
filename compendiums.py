"""The build compendiums Build Buddy imports from: the Top-Rated builds (Build Compendium Revamped) and the older
Arelith Discord Build Compendium ("Other builds"). Both are saved in data/builds, so Build Buddy works offline; the
Top-Rated ones can be updated from Google Sheets (they're public).

    py compendiums.py            # update the Top-Rated builds from Google Sheets
"""
import datetime
import json
import os
import re
import tempfile
import urllib.request
import zipfile

import importer as I
import rules as R

TOP_DIRECTORY = "1j-WlmAedkzJnye_oPG_cyNSJFtaPY8ScIG5flp1BV4E"      # "Build Compendium Revamped": Build Directory
COMPENDIUMS = [
    {"key": "top", "label": "Top-Rated builds", "file": "top_rated_compendium.json",
     "about": "Build Compendium Revamped: top-rated builds, grouped by class (Google Sheets)"},
    {"key": "other", "label": "Other builds", "file": "arelith_build_compendium.json",
     "about": "The Arelith Discord's older Build Compendium"},
]


def sheet_link(sheet_id):
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"


def path(c):
    return os.path.join(R.DATA, "builds", c["file"])


# builds made before a class changed (the user, 2026-12-16): still listed, but marked
OUTDATED = [
    (r"\(old\)", "out of date: made before the Ranger update"),
    (r"not new monk", "out of date: the old Monk class"),
    (r"^clerics  ·  unarmed seeker", "out of date: the old Monk class"),
    (r"^sorcerers  ·  normal sorc", "out of date: made before the Ranger update"),
]


# builds left out of the list (the user, 2026-12-16): ("class sheet", "tab")
DROPPED = {("Weapon Masters", "2h SD")}       # leaves Weapon Master after 2 levels, Shadowdancer 11 before epic


def outdated(label):
    """Why a build is out of date ("out of date: the old Monk class"), or None."""
    return next((why for pat, why in OUTDATED if re.search(pat, label.lower())), None)


def split_label(label):
    """("Assassins", "WM 5 Sin") from "Assassins  ·  WM 5 Sin  (also in Weapon Masters)  [out of date: ...]"."""
    label = re.sub(r"\s+\[out of date.*\]$", "", label)
    label = re.sub(r"\s+\(also in .*\)$", "", label)
    return tuple((label.split("  ·  ") + [""])[:2])


def _levels_key(rows):
    """A build's level rows (level, class, feats, ability): the same build saved in two class sheets matches."""
    return json.dumps([[str(c).strip().lower() for c in r[1:6]] for r in rows
                       if len(r) > 1 and str(r[1]).strip().isdigit()])


def load(key, data=None):
    """[(label, rows, link)] of one compendium's build tabs, sorted by label; [] if its file is missing.
    Tabs saved without a "build" mark (the older compendium) are checked for levels with `data` (a GameData).
    A build saved under two classes (Assassins · WM 5 Sin and Weapon Masters · 5 Sin) is listed once, as
    "Assassins  ·  WM 5 Sin  (also in Weapon Masters)", with the copy that has the most filled in."""
    c = next(x for x in COMPENDIUMS if x["key"] == key)
    try:
        with open(path(c), encoding="utf-8") as f:
            comp = json.load(f)
    except (OSError, ValueError):
        return []
    found = {}
    for sid, s in comp.get("sheets", {}).items():
        for t in s.get("tabs", []):
            rows = t.get("rows")
            if not rows:
                continue
            if (s["title"], t["name"]) in DROPPED:
                continue
            build = t.get("build")
            if build is None:
                build = data is None or I.level_rows(data, rows) >= 10
            if not build:
                continue
            k = _levels_key(rows)
            found.setdefault(k if k != "[]" else sid + t["name"], []).append(
                (f"{s['title']}  ·  {t['name']}", rows, sheet_link(sid)))
    out = []
    for copies in found.values():
        copies.sort(key=lambda x: x[0].lower())
        filled = max(copies, key=lambda x: sum(str(c).strip().isdigit() for r in x[1] for c in r))
        label = copies[0][0]
        others = sorted({split_label(x[0])[0] for x in copies[1:]} - {split_label(label)[0]})
        if others:
            label += f"  (also in {', '.join(others)})"
        if outdated(label):
            label += f"  [{outdated(label)}]"
        out.append((label, filled[1], filled[2]))
    return sorted(out, key=lambda x: x[0].lower())


def saved_on(key):
    """When a compendium was saved ("2026-12-16"), or None."""
    c = next(x for x in COMPENDIUMS if x["key"] == key)
    try:
        with open(path(c), encoding="utf-8") as f:
            return (json.load(f).get("saved") or "")[:10] or None
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------ updating the Top-Rated builds
def _download(sheet_id, folder):
    """A public Google Sheet as an .xlsx file in `folder`. Raises OSError (no internet, not shared...)."""
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"
    req = urllib.request.Request(url, headers={"User-Agent": "Build Buddy (an offline Arelith build planner)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if not data.startswith(b"PK"):
        raise OSError(f"Google Sheets didn't send a spreadsheet for {sheet_id} (is it still public?)")
    out = os.path.join(folder, sheet_id + ".xlsx")
    with open(out, "wb") as f:
        f.write(data)
    return out


def sheet_from_link(link):
    """The sheet a Google Sheets link points to: ("id", sheet id) for an ordinary link (.../spreadsheets/d/ID/edit...),
    ("pub", ID) for a "Publish to web" one (.../spreadsheets/d/e/ID/pub...), or None."""
    m = re.search(r"docs\.google\.com/spreadsheets/d/e/([A-Za-z0-9_-]{20,})", link or "")
    if m:
        return "pub", m.group(1)
    m = re.search(r"docs\.google\.com/spreadsheets/d/([A-Za-z0-9_-]{20,})", link or "")
    return ("id", m.group(1)) if m else None


def export_url(link):
    """Where a Google Sheets link's whole sheet downloads as .xlsx. Raises ValueError for something that isn't one."""
    which = sheet_from_link(link)
    if not which:
        raise ValueError("That isn't a Google Sheets link (they start https://docs.google.com/spreadsheets/...).")
    kind, sid = which
    return (f"https://docs.google.com/spreadsheets/d/{sid}/export?format=xlsx" if kind == "id" else
            f"https://docs.google.com/spreadsheets/d/e/{sid}/pub?output=xlsx")


def download_link(link, folder):
    """A build sheet shared as a Google Sheets link, downloaded as .xlsx into `folder` (the user's idea,
    2026-12-18: people share builds as screenshots, but the link imports the real sheet). Raises ValueError for
    something that isn't a Google Sheets link, OSError when it can't be fetched (no internet, not shared)."""
    which = sheet_from_link(link)
    if not which:
        raise ValueError("That isn't a Google Sheets link (they start https://docs.google.com/spreadsheets/...).")
    kind, sid = which
    if kind == "id":
        try:
            return _download(sid, folder)
        except OSError as e:
            raise OSError("Google Sheets didn't send the sheet. Is it shared as \"Anyone with the link\"? "
                          f"({e})")
    url = f"https://docs.google.com/spreadsheets/d/e/{sid}/pub?output=xlsx"
    req = urllib.request.Request(url, headers={"User-Agent": "Build Buddy (an offline Arelith build planner)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if not data.startswith(b"PK"):
        raise OSError("Google Sheets didn't send the sheet (is it still published?)")
    out = os.path.join(folder, sid[:40] + ".xlsx")
    with open(out, "wb") as f:
        f.write(data)
    return out


def _directory_links(xlsx):
    """[(label, sheet id)] from the directory's =HYPERLINK("https://docs.google.com/.../d/ID/...", "Paladins") cells.
    xlsx: a path or a file object (the phone has the bytes)."""
    out = []
    with zipfile.ZipFile(xlsx) as z:
        for name in sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)):
            xml = z.read(name).decode("utf-8", "replace").replace("&quot;", '"').replace("&amp;", "&")
            for m in re.finditer(r'HYPERLINK\("https://docs\.google\.com/spreadsheets/d/([\w-]+)[^"]*"\s*,\s*"([^"]+)"\)',
                                 xml):
                if m.group(1) != TOP_DIRECTORY and m.group(1) not in [x[1] for x in out]:
                    out.append((m.group(2).strip(), m.group(1)))
    return out


def update_top_rated(progress=print):
    """Download the Top-Rated builds again and save them. progress(text) is told what's happening.
    Returns (sheets, build tabs). Raises OSError if Google Sheets can't be reached."""
    data = R.GameData()
    with tempfile.TemporaryDirectory() as tmp:
        progress("Reading the build directory...")
        links = _directory_links(_download(TOP_DIRECTORY, tmp))
        if not links:
            raise OSError("the build directory has no class links (has its layout changed?)")
        sheets = {}
        for i, (label, sid) in enumerate(links, 1):
            progress(f"Downloading {label} ({i} of {len(links)})...")
            sheets[sid] = top_sheet(label, _download(sid, tmp), data)
    builds = save_top_rated(sheets)
    progress(f"Done: {builds} builds from {len(sheets)} class sheets.")
    return len(sheets), builds


def top_sheet(label, xlsx, data):
    """One class sheet of the Top-Rated builds, as it's saved: {"title", "tabs": [{"name", "build", "rows"}]}."""
    return {"title": label, "tabs": [{"name": tab, "build": I.level_rows(data, rows) >= 10, "rows": rows}
                                     for tab, rows in I.tabs_from_xlsx(xlsx)]}


def save_top_rated(sheets):
    """Save the downloaded Top-Rated sheets ({sheet id: top_sheet()}) over the old ones. Returns the build tabs."""
    out = {"saved": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "source": COMPENDIUMS[0]["about"], "directory": sheet_link(TOP_DIRECTORY), "sheets": sheets}
    target = path(COMPENDIUMS[0])
    with open(target + ".new", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(target + ".new", target)          # only once everything came through
    return sum(t["build"] for s in sheets.values() for t in s["tabs"])


if __name__ == "__main__":
    update_top_rated()
