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


def load(key, data=None):
    """[(label, rows, link)] of one compendium's build tabs, sorted by label; [] if its file is missing.
    Tabs saved without a "build" mark (the older compendium) are checked for levels with `data` (a GameData)."""
    c = next(x for x in COMPENDIUMS if x["key"] == key)
    try:
        with open(path(c), encoding="utf-8") as f:
            comp = json.load(f)
    except (OSError, ValueError):
        return []
    out = []
    for sid, s in comp.get("sheets", {}).items():
        for t in s.get("tabs", []):
            rows = t.get("rows")
            build = t.get("build")
            if build is None:
                build = data is None or I.level_rows(data, rows) >= 10
            if not rows or not build:
                continue
            out.append((f"{s['title']}  ·  {t['name']}", rows, sheet_link(sid)))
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


def _directory_links(xlsx):
    """[(label, sheet id)] from the directory's =HYPERLINK("https://docs.google.com/.../d/ID/...", "Paladins") cells."""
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
        sheets, builds = {}, 0
        for i, (label, sid) in enumerate(links, 1):
            progress(f"Downloading {label} ({i} of {len(links)})...")
            tabs = []
            for tab, rows in I.tabs_from_xlsx(_download(sid, tmp)):
                is_build = I.level_rows(data, rows) >= 10
                builds += is_build
                tabs.append({"name": tab, "build": is_build, "rows": rows})
            sheets[sid] = {"title": label, "tabs": tabs}
    out = {"saved": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "source": COMPENDIUMS[0]["about"], "directory": sheet_link(TOP_DIRECTORY), "sheets": sheets}
    target = path(COMPENDIUMS[0])
    with open(target + ".new", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(target + ".new", target)          # only once everything came through
    progress(f"Done: {builds} builds from {len(sheets)} class sheets.")
    return len(sheets), builds


if __name__ == "__main__":
    update_top_rated()
