"""Stage 1, part 2: check the wiki's class pages against the game files.
Reads data\\wiki\\arelith_wiki_pages.json (saved from the wiki) and data\\classes.json;
writes data\\wiki_check.json: per class, what agrees, what disagrees, and the
rules only the wiki has (requirements, Arelith Changes, special notes)."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
pages = json.load(open(os.path.join(DATA, "wiki", "arelith_wiki_pages.json"), encoding="utf-8"))["pages"]
classes = json.load(open(os.path.join(DATA, "classes.json"), encoding="utf-8"))["classes"]

# the wiki page for each class in the game files (the wiki has old names as redirects)
PAGE_FOR = {"Arcane Archer": "Arcane archer", "Earthkin Defender": "Earthkin Defender", "Pale Master": "Pale master",
            "Weapon Master": "Weapon master", "Harper Scout": "Harper scout", "Harper Paragon": "Harper paragon",
            "Harper Priest": "Harper priest"}
NAV_END = "Arelith Website"            # the wiki's navigation box ends here


def body(text):
    i = text.find(NAV_END)
    return text[i + len(NAV_END):].strip() if i >= 0 else text


def section(text, name, level=None):
    """The text of a heading's section (up to the next heading of the same or a higher level)."""
    m = re.search(r"^(#+) " + re.escape(name) + r"\s*$", text, re.M | re.I)
    if not m:
        return ""
    lv = len(m.group(1))
    rest = text[m.end():]
    n = re.search(r"^#{1,%d} " % lv, rest, re.M)
    return rest[:n.start()] if n else rest


def field(text, *names):
    for name in names:
        m = re.search(r"^-?\s*" + name + r"\s*:\s*(.+)$", text, re.M | re.I)
        if m:
            return m.group(1).strip()
    return None


SKILL_ALIASES = {"sleight of hand": "sleight-of-hand", "use traps": "use traps", "move silently": "move silently",
                 "use magic device": "use magic device", "craft mastery": "craft mastery"}


def norm_skill(s):
    s = s.strip().lower().rstrip(".")
    s = re.sub(r"\(.*?\)", "", s).strip()
    if s == "use trap":
        s = "use traps"
    return SKILL_ALIASES.get(s, s)


def bab_kind_data(c):
    n = min(20, len(c["bab"]))
    if not n:
        return None
    rate = c["bab"][n - 1] / n
    return "full" if rate > 0.9 else "3/4" if rate > 0.6 else "1/2"


def bab_kind_wiki(s):
    s = (s or "").lower()
    if not s:
        return None
    if "epic" in s and "not applicable" in s:
        return "epic only"
    if "1/2" in s or "½" in s or "poor" in s or "low" in s:
        return "1/2"
    if "3/4" in s or "¾" in s or "medium" in s or "average" in s:
        return "3/4"
    if "+1/level" in s.replace(" ", "") or "full" in s or "high" in s or "+1 per level" in s or "1/1" in s:
        return "full"
    return "?"


def saves_data(c):
    """Good saves, judged over the whole progression (Arelith's Monk starts all three at +1)."""
    if not c["saves"]:
        return set()
    n = min(20, len(c["saves"]), c["max_level"] or 20)
    return {name for name, v in zip(("fortitude", "reflex", "will"), c["saves"][n - 1]) if v >= n * 0.45 + 1}


def saves_wiki(s):
    s = (s or "").lower()
    if not s:
        return None
    if "not applicable" in s:
        return "epic only"
    s = s.split("low")[0]                   # "High: Fortitude and Will; Low: Reflex"
    out = set()
    for full, short in (("fortitude", "fort"), ("reflex", "ref"), ("will", "will")):
        if full in s or re.search(r"\b" + short + r"\b", s):
            out.add(full)
    return out


def table_rows(text):
    return [ln for ln in text.splitlines() if " | " in ln]


def check(c, page):
    t = body(pages[page])
    own = section(t, c["name"])         # a page shared by several classes (Harper, Zhentarim)
    mech = own if own.strip() else (section(t, "Class Mechanics") or t)
    feats = section(mech, "Class Features") or mech
    out = {"class": c["name"], "page": page, "agree": [], "disagree": [], "wiki_only": {}}

    def compare(what, wiki, data, shown_wiki=None, shown_data=None):
        if wiki is None:
            out["disagree" if False else "agree"]  # (nothing on the wiki: say nothing)
            out.setdefault("missing", []).append(what)
            return
        if wiki == data:
            out["agree"].append(what)
        else:
            out["disagree"].append({"what": what, "wiki": shown_wiki if shown_wiki is not None else wiki,
                                    "files": shown_data if shown_data is not None else data})
    hd = field(feats, r"Hit die", r"Hit Dice")
    m = re.search(r"d(\d+)", hd or "")
    compare("Hit die", int(m.group(1)) if m else None, c["hit_die"], hd, f"d{c['hit_die']}")
    sp = field(feats, r"Skill points")
    m = re.search(r"(\d+)", sp or "")
    compare("Skill points", int(m.group(1)) if m else None, c["skill_points"], sp, f"{c['skill_points']} + Int")
    bab = field(feats, r"Base attack bonus", r"BAB")
    bw = bab_kind_wiki(bab)
    bd = bab_kind_data(c)
    if bw == "epic only":
        out["agree" if c["max_level"] and not any(c["bab"][:10]) else "disagree"].append(
            "Attack bonus" if c["max_level"] else {"what": "Attack bonus", "wiki": bab, "files": bd})
    else:
        compare("Attack bonus", bw, bd, bab, bd)
    sv = field(feats, r"Primary saving throw\(s\)", r"Primary saving throws?", r"Saving Throws", r"Good saves")
    sw = saves_wiki(sv)
    sd = saves_data(c)
    if sw == "epic only":
        out["agree"].append("Saves")
    else:
        compare("Good saves", sw, sd, sv, ", ".join(sorted(sd)) or "none")
    cs = field(feats, r"Class Skills")
    if cs and cs.strip().lower() not in ("all", "all."):
        wiki_sk = {norm_skill(s) for s in re.split(r",|\band\b", cs) if norm_skill(s)}
        # Linguistics is a class skill of every class in the files; the wiki never lists it
        data_sk = {norm_skill(s) for s in c["class_skills"]} - {"linguistics"}
        only_w, only_d = sorted(wiki_sk - data_sk), sorted(data_sk - wiki_sk)
        if not only_w and not only_d:
            out["agree"].append("Class skills")
        else:
            out["disagree"].append({"what": "Class skills", "wiki_only": only_w, "files_only": only_d})
    elif cs:
        out["agree" if len(c["class_skills"]) > 30 else "disagree"].append(
            "Class skills (all)" if len(c["class_skills"]) > 30 else
            {"what": "Class skills", "wiki": "All", "files": f"{len(c['class_skills'])} skills"})
    # what only the wiki has
    req = section(mech, "Requirements")
    out["wiki_only"]["requirements"] = [ln.strip("- ").strip() for ln in req.splitlines() if ln.strip()]
    special = []
    for ln in feats.splitlines():
        s = ln.strip("- ").strip()
        if not s or re.match(r"(hit di|skill points|base attack|bab|primary saving|saving throws|class skills|"
                             r"proficiencies|unavailable feats|bonus feats|epic bonus feats|spellcasting|alignment)", s, re.I):
            continue
        special.append(s)
    out["wiki_only"]["special"] = special
    prog = section(mech, "Level Progression")
    out["wiki_only"]["progression_notes"] = [ln for ln in prog.splitlines() if ln.strip() and " | " not in ln]
    out["wiki_only"]["progression"] = table_rows(prog)
    ac = section(own, "Arelith Changes") if own.strip() else section(t, "Arelith Changes")
    if own.strip() and not ac.strip():
        ac = section(own, "Abilities")
    rows = []
    for ln in ac.splitlines():
        if " | " in ln:
            parts = [p.strip() for p in ln.split(" | ")]
            if parts[0].lower() in ("change", "feat", "name"):
                continue
            rows.append(parts)
        elif ln.startswith("#"):
            rows.append([ln.strip("# ").strip()])
        elif ln.strip() and rows:
            rows[-1].append(ln.strip())
    out["wiki_only"]["arelith_changes"] = rows
    out["wiki_only"]["unavailable_feats"] = field(feats, r"Unavailable feats")
    out["wiki_only"]["bonus_feats"] = field(feats, r"Bonus feats")
    out["wiki_only"]["epic_bonus_feats"] = field(feats, r"Epic Bonus feats")
    return out


def main():
    result = []
    names = set(pages)
    for c in classes:
        page = PAGE_FOR.get(c["name"], c["name"])
        if page not in names:
            page = next((p for p in names if p.lower() == c["name"].lower()), None)
        if not page:
            result.append({"class": c["name"], "page": None})
            continue
        result.append(check(c, page))
    # wiki class pages with no class of their own in the game files
    used = {r["page"] for r in result}
    same_text = {}
    for p in pages:
        same_text.setdefault(pages[p], []).append(p)
    extra = sorted(p for p in pages if "Domain" not in p and p not in used
                   and p not in ("Paths", "Skill changes", "Feat changes")
                   and not any(q in used for q in same_text[pages[p]]))
    json.dump({"classes": result, "wiki_only_pages": extra}, open(os.path.join(DATA, "wiki_check.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in result:
        if not r.get("page"):
            print("NO PAGE:", r["class"])
            continue
        dis = [d["what"] if isinstance(d, dict) else d for d in r["disagree"]]
        print(f"{r['class']:24} agree {len(r['agree'])}  disagree {dis}  missing {r.get('missing', [])}")
    print("wiki pages with no class in the files:", extra)


if __name__ == "__main__":
    main()
