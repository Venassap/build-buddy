"""Turn data\\classes.json and data\\class_diff.json into a readable page:
report\\Arelith Class Data.html."""
import base64
import collections
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "report")

d = json.load(open(os.path.join(DATA, "classes.json"), encoding="utf-8"))
diff = json.load(open(os.path.join(DATA, "class_diff.json"), encoding="utf-8"))
classes = d["classes"]
FEATS = {int(k): v for k, v in d["feats"].items()}
SKILLS = {int(k): v for k, v in d["skills"].items()}
CLASS_BY_ID = {c["id"]: c["name"] for c in classes}
CHANGES = {x["class"]: x for x in diff["classes"]}
WIKI = {x["class"]: x for x in json.load(open(os.path.join(DATA, "wiki_check.json"), encoding="utf-8"))["classes"]}
WIKI_PAGES = json.load(open(os.path.join(DATA, "wiki", "arelith_wiki_pages.json"), encoding="utf-8"))["pages"]
WIKI_URL = "https://wiki.nwnarelith.com/"


def diff_text(d):
    """One wiki-against-files difference, in plain words."""
    if isinstance(d, str):
        return (f"<b>{e(d)}</b>: the wiki says this class has only the epic progression, but the game "
                "files give it one from level 1" if d == "Attack bonus" else e(d))
    if "wiki_only" in d or "files_only" in d:
        bits = []
        if d.get("files_only"):
            bits.append("the game files also have " + ", ".join(e(s.title()) for s in d["files_only"]))
        if d.get("wiki_only"):
            bits.append("the wiki also lists " + ", ".join(e(s.title()) for s in d["wiki_only"]))
        return f"<b>{e(d['what'])}</b>: " + "; ".join(bits)
    return f"<b>{e(d['what'])}</b>: wiki says {e(str(d.get('wiki')))}, game files say {e(str(d.get('files')))}"


def monk_note(c, d):
    if c["name"] == "Monk" and isinstance(d, dict) and d.get("what") == "Good saves":
        s = c["saves"]
        return (f"<b>Saves</b>: the wiki calls all three primary, but its Monk page is out of date. The Monk rework "
                f"(published 16 November 2026) gives \"medium\" saves on all three, and its saves sheet matches the "
                f"game files level for level (+{s[0][0]} at level 1, +{s[19][0]} at 20; a normal good save reaches +12, a poor one +6). "
                f"Build Buddy follows the game files.")
    if c["name"] == "Commoner" and isinstance(d, dict) and d.get("what") == "Attack bonus":
        return None                         # +3/5 per level: the files match, the check doesn't know that rate
    return diff_text(d)


def wiki_block(c):
    w = WIKI.get(c["name"])
    if not w or not w.get("page"):
        return "<p class=desc>No wiki page found for this class.</p>"
    url = WIKI_URL + w["page"].replace(" ", "_")
    out = [f"<h4>Checked against the wiki <span class=note>(<a href='{e(url)}' target=_blank rel=noopener>{e(w['page'])}</a>)</span></h4>"]
    agree = [a for a in w["agree"] if isinstance(a, str)]
    diffs = [t for t in (monk_note(c, d) for d in w["disagree"]) if t]
    out.append("<p class=checks>" + " ".join(f"<span class='chk ok'>✓ {e(a)}</span>" for a in agree) +
               ("" if not diffs else " " + " ".join("<span class='chk no'>✗ differs</span>" for _ in diffs[:1])) + "</p>")
    if diffs:
        out.append("<ul class=wdiff>" + "".join(f"<li>{t}</li>" for t in diffs) + "</ul>")
    wo = w["wiki_only"]
    rules = []
    if [r for r in wo.get("requirements", []) if r.lower() not in ("alignment restrictions: none",)]:
        rules.append("<p><b>Requirements (wiki)</b>: " + "; ".join(e(r) for r in wo["requirements"]) + "</p>")
    for k, label in (("unavailable_feats", "Unavailable feats"), ("bonus_feats", "Bonus feats"),
                     ("epic_bonus_feats", "Epic bonus feats")):
        if wo.get(k):
            rules.append(f"<p><b>{label} (wiki)</b>: {e(wo[k])}</p>")
    if wo.get("special"):
        rules.append("<p><b>Special (wiki)</b>: " + " ".join(e(s) for s in wo["special"]) + "</p>")
    if wo.get("progression_notes"):
        rules.append("<p><b>Level progression notes (wiki)</b>: " + " ".join(e(s) for s in wo["progression_notes"]) + "</p>")
    if wo.get("progression"):
        rows = wo["progression"]
        head = rows[0].split(" | ")
        body_rows = "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r.split(" | ")) + "</tr>" for r in rows[1:])
        rules.append("<div class=tablewrap><table class=wtable><thead><tr>" +
                     "".join(f"<th>{e(h)}</th>" for h in head) + f"</tr></thead><tbody>{body_rows}</tbody></table></div>")
    if wo.get("arelith_changes"):
        items = "".join("<li><b>" + e(r[0]) + "</b>" + (" — " + " ".join(e(x) for x in r[1:] if x and x != "-") if len(r) > 1 else "")
                        + "</li>" for r in wo["arelith_changes"])
        rules.append(f"<p><b>Arelith changes (wiki)</b>:</p><ul class=wrules>{items}</ul>")
    if rules:
        out.append(f"<details class=sub><summary>The wiki's rules for {e(c['name'])} (scripted, not in the game files)</summary>"
                   + "".join(rules) + "</details>")
    return "".join(out)
e = html.escape


def slug(name):
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-")


# feats every class gets at level 1 (Pray, Guard, Sprint...): listed once, not 47 times
granted_l1 = collections.Counter()
for c in classes:
    for f in {f["feat"] for f in c["feats"] if f["how"] == "granted" and f["level"] == 1}:
        granted_l1[f] += 1
EVERYONE = sorted(f for f, n in granted_l1.items() if n >= len(classes) * 0.5
                  and "Proficiency" not in f and "Finesse" not in f)      # (those matter to a build)


def bab_kind(c):
    b = c["bab"][19] if len(c["bab"]) >= 20 else (c["bab"][-1] if c["bab"] else 0)
    n = len(c["bab"][:20]) or 1
    rate = (c["bab"][min(n, 20) - 1]) / min(n, 20)
    return "Full" if rate > 0.9 else "¾" if rate > 0.6 else "½"


def good_saves(c):
    if not c["saves"]:
        return "?"
    first = c["saves"][0]
    names = [n for n, v in zip(("Fort", "Ref", "Will"), first) if v >= 2]
    return ", ".join(names) or "none"


def req_text(r):
    t, a, b = r["type"], r["a"], r["b"]
    try:
        ai = int(a)
    except (TypeError, ValueError):
        ai = None
    if t in ("FEAT", "FEATOR"):
        return FEATS.get(ai, r["label"] or a)
    if t == "SKILL":
        return f"{SKILLS.get(ai, a)} {b} ranks"
    if t == "BAB":
        return f"Base attack bonus +{a}"
    if t == "ARCSPELL":
        return f"Can cast level {a} arcane spells"
    if t == "SPELL":
        return f"Can cast spell #{a}"
    if t == "RACE":
        return f"Race: {r['label'] or a}"
    if t in ("CLASSNOT", "CLASSOR"):
        return CLASS_BY_ID.get(ai, r["label"] or a)
    if t == "VAR":
        return f"Arelith script check: {r['label'] or ''} ({a})"
    return f"{t} {a} {b or ''}"


def requirements(c):
    """Entry requirements, grouped: all of these, one of these, not these, script checks."""
    groups = collections.OrderedDict((("all", []), ("any", []), ("class_any", []), ("not", []), ("script", [])))
    for r in c["requires"]:
        t = r["type"]
        if t == "CLASSNOT":
            if CLASS_BY_ID.get(int(r["a"])) != "Commoner":
                groups["not"].append(req_text(r))
        elif t == "FEATOR":
            groups["any"].append(req_text(r))
        elif t == "CLASSOR":
            groups["class_any"].append(req_text(r))
        elif t == "VAR":
            groups["script"].append(req_text(r))
        else:
            groups["all"].append(req_text(r))
    return groups


def change_items(x):
    """What Arelith changed for one base class, in plain words."""
    out = []
    names = {"hit_die": "Hit die", "skill_points": "Skill points per level", "primary": "Primary ability",
             "max_level": "Maximum class level", "casting_ability": "Casting ability",
             "arcane_cl_mod": "Arcane caster level added", "divine_cl_mod": "Divine caster level added",
             "arcane": "Counts as arcane", "caster": "Spellcaster", "align_restrict": "Alignment restriction",
             "name": "Name"}
    for ch in x.get("changes", []):
        w = ch["what"]
        if w in names:
            out.append(f"<b>{names[w]}</b>: {e(str(ch['base']))} → <b>{e(str(ch['arelith']))}</b>")
        elif w == "class skills":
            parts = []
            if ch["added"]:
                parts.append("adds " + ", ".join(e(s) for s in ch["added"]))
            if ch["removed"]:
                parts.append("drops " + ", ".join(e(s) for s in ch["removed"]))
            out.append("<b>Class skills</b>: " + "; ".join(parts))
        elif w == "bonus feat levels":
            out.append(f"<b>Bonus feats at</b>: {e(', '.join(map(str, ch['base'])) or 'none')} → "
                       f"<b>{e(', '.join(map(str, ch['arelith'])) or 'none')}</b>")
        elif w == "saves":
            b20, a20 = ch["base"][min(19, len(ch["base"]) - 1)], ch["arelith"][min(19, len(ch["arelith"]) - 1)]
            out.append(f"<b>Saves</b> changed (at level 20: Fort/Ref/Will {b20[0]}/{b20[1]}/{b20[2]} → "
                       f"<b>{a20[0]}/{a20[1]}/{a20[2]}</b>)")
        elif w == "attack bonus":
            out.append("<b>Attack bonus</b> progression changed")
        elif w == "feats":
            granted_add = [f for f in ch["added"] if f["how"] == "granted" and f["level"] and f["level"] <= 30
                           and f["feat"] not in EVERYONE]
            granted_gone = [f for f in ch["removed"] if f["how"] == "granted" and f["level"] and f["level"] <= 30]
            moved = [f for f in ch["changed"] if (f["arelith"][0] == "granted" or f["base"][0] == "granted")]
            if granted_add:
                out.append("<b>Now granted</b>: " + ", ".join(f"{e(f['feat'])} (level {f['level']})" for f in granted_add))
            if granted_gone:
                out.append("<b>No longer granted</b>: " + ", ".join(f"{e(f['feat'])} (was level {f['level']})" for f in granted_gone))
            if moved:
                out.append("<b>Moved</b>: " + ", ".join(
                    f"{e(f['feat'])} ({e(str(f['base'][0]))} {f['base'][1] or ''} → {e(str(f['arelith'][0]))} {f['arelith'][1] or ''})"
                    for f in moved[:14]) + (" …" if len(moved) > 14 else ""))
            sel = len([f for f in ch["added"] if f["how"] != "granted"])
            if sel:
                out.append(f"<b>{sel}</b> more feats can be picked as general or bonus feats")
    return out


def class_section(c):
    x = CHANGES.get(c["name"], {})
    kind = x.get("kind", "arelith")
    top = min(c["max_level"] or 30, 30)
    chips = [f"<span class=chip>d{c['hit_die']} hit die</span>",
             f"<span class=chip>{c['skill_points']} + Int skill points</span>",
             f"<span class=chip>{bab_kind(c)} attack bonus</span>",
             f"<span class=chip>Good saves: {e(good_saves(c))}</span>"]
    if c["max_level"]:
        chips.append(f"<span class=chip>Max {c['max_level']} levels</span>")
    if c["caster"]:
        chips.append(f"<span class=chip>{'Arcane' if c['arcane'] else 'Divine'} caster"
                     f"{' (' + e(str(c['casting_ability'])) + ')' if c['casting_ability'] else ''}</span>")
    if c["arcane_cl_mod"] or c["divine_cl_mod"]:
        chips.append("<span class='chip warn'>Adds caster levels? see wiki</span>")
    badge = ("<span class='tag own'>Arelith's own</span>" if kind == "arelith"
             else "<span class='tag chg'>Changed by Arelith</span>")
    was = (f" <span class=was>(base game: {e(x['base_name'])})</span>"
           if kind != "arelith" and x.get("base_name") and x["base_name"] != c["name"] else "")
    parts = [f"<details class=cls id='{slug(c['name'])}'><summary><span class=cname>{e(c['name'])}</span>{was} {badge}"
             f"<span class=chips>{''.join(chips)}</span></summary><div class=body>"]
    items = change_items(x) if kind == "changed" else []
    if items:
        parts.append("<div class=changes><h4>What Arelith changed</h4><ul>" +
                     "".join(f"<li>{i}</li>" for i in items) + "</ul></div>")
    g = requirements(c)
    if any(g.values()):
        rq = []
        if g["all"]:
            rq.append("<li><b>Needs</b>: " + ", ".join(e(t) for t in g["all"]) + "</li>")
        if g["any"]:
            rq.append("<li><b>And one of</b>: " + ", ".join(e(t) for t in g["any"]) + "</li>")
        if g["class_any"]:
            rq.append("<li><b>One of these classes</b>: " + ", ".join(e(t) for t in g["class_any"]) + "</li>")
        if g["not"]:
            rq.append("<li><b>Can't be taken with</b>: " + ", ".join(e(t) for t in g["not"]) + "</li>")
        if g["script"]:
            rq.append("<li class=script><b>Checked by Arelith's scripts</b> (the wiki must say what): " +
                      ", ".join(e(t) for t in g["script"]) + "</li>")
        parts.append("<div class=reqs><h4>Entry requirements</h4><ul>" + "".join(rq) + "</ul></div>")
    granted = collections.defaultdict(list)
    for f in c["feats"]:
        if f["how"] == "granted" and f["level"] and f["level"] <= top and f["feat"] not in EVERYONE:
            granted[f["level"]].append(f["feat"])
    bonus = set(c["bonus_feat_levels"])
    rows = []
    for lv in range(1, top + 1):
        bab = c["bab"][lv - 1] if lv <= len(c["bab"]) else ""
        sv = c["saves"][lv - 1] if lv <= len(c["saves"]) else ["", "", ""]
        rows.append(f"<tr><td>{lv}</td><td>+{bab}</td><td>{sv[0]}</td><td>{sv[1]}</td><td>{sv[2]}</td>"
                    f"<td>{'●' if lv in bonus else ''}</td><td class=feats>{e(', '.join(sorted(set(granted[lv]))))}</td></tr>")
    parts.append("<h4>Level by level <span class=note>(class levels; from Arelith's tables)</span></h4>"
                 "<div class=tablewrap><table><thead><tr><th>Lvl</th><th>BAB</th><th>Fort</th><th>Ref</th><th>Will</th>"
                 "<th title='Bonus feat'>Bonus</th><th>Feats gained</th></tr></thead><tbody>" + "".join(rows) +
                 "</tbody></table></div>")
    parts.append(wiki_block(c))
    parts.append("<h4>Class skills</h4><p class=skills>" + ", ".join(e(s) for s in c["class_skills"]) + "</p>")
    picks = sorted({f["feat"] for f in c["feats"] if f["how"] in ("bonus only", "general or bonus")})
    if picks and bonus:
        parts.append(f"<details class=sub><summary>Bonus feat choices ({len(picks)})</summary><p class=skills>" +
                     ", ".join(e(p) for p in picks) + "</p></details>")
    if c["description"]:
        parts.append("<details class=sub><summary>The class's own description (from Arelith's text)</summary>"
                     f"<p class=desc>{e(c['description']).replace(chr(10), '<br>')}</p></details>")
    parts.append("</div></details>")
    return "".join(parts)


logo = ""
lp = os.path.join(ROOT, "Logo drafts", "hammer_64.png")
if os.path.exists(lp):
    logo = "data:image/png;base64," + base64.b64encode(open(lp, "rb").read()).decode()

base_cls = [c for c in classes if CHANGES.get(c["name"], {}).get("kind") != "arelith"]
own_cls = [c for c in classes if CHANGES.get(c["name"], {}).get("kind") == "arelith"]
script_classes = [c["name"] for c in classes if requirements(c)["script"]]
cl_classes = [c["name"] for c in classes if c["arcane_cl_mod"] or c["divine_cl_mod"]]

# the wiki check, in summary
_cls_by_name = {c["name"]: c for c in classes}
_diff_lines = []
agree_all = 0
for c in classes:
    w = WIKI.get(c["name"], {})
    ds = [t for t in (monk_note(c, d) for d in w.get("disagree", [])) if t]
    if w.get("page") and not ds:
        agree_all += 1
    for t in ds:
        _diff_lines.append(f"<li><a href='#{slug(c['name'])}'>{e(c['name'])}</a>: {t}</li>")
wiki_diffs = "".join(_diff_lines) or "<li>none</li>"
hp_pages = sum(1 for t in set(WIKI_PAGES.values()) if "always maximum" in t.lower())
_paths = WIKI_PAGES.get("Paths", "")
paths_list = ", ".join(e(m) for m in __import__("re").findall(r"^### (.+)$", _paths, __import__("re").M)) or "none listed"
domains_n = sum(1 for p in WIKI_PAGES if p.endswith(" Domain"))

skill_slots = "".join(f"<li><b>{e(r['base'])}</b> → {e(r['arelith'])}</li>" for r in diff["skill_renames"])
feat_ren = "".join(f"<li>{e(r['base'])} → {e(r['arelith'])}</li>" for r in diff["feat_renames"])

css = """
:root{--bg:#f3f3f5;--panel:#ffffff;--ink:#1d1e22;--dim:#5d616b;--line:#d9dbe0;--silver:#8a909c;--ember:#c4501a;--ember-soft:#fbe4d6;--good:#2f7d4f;--own:#2c5fa8;--own-soft:#dde8f7;
--display:"Cinzel",Georgia,serif;--body:"Inter",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,Consolas,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#17181b;--panel:#202226;--ink:#e3e4e8;--dim:#9a9ea8;--line:#33363c;--silver:#a8aeb8;--ember:#f28a4a;--ember-soft:#3a2418;--good:#6fcf97;--own:#8ab4f8;--own-soft:#1f2a3a;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#17181b;--panel:#202226;--ink:#e3e4e8;--dim:#9a9ea8;--line:#33363c;--silver:#a8aeb8;--ember:#f28a4a;--ember-soft:#3a2418;--good:#6fcf97;--own:#8ab4f8;--own-soft:#1f2a3a;color-scheme:dark}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--body);margin:0}
.wrap{max-width:1040px;margin:0 auto;padding-block:28px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
header{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header img{width:56px;height:56px}
h1{font:600 30px/1.15 var(--display);letter-spacing:.02em;margin:0;text-wrap:balance}
.lede{color:var(--dim);margin:6px 0 0;max-width:68ch}
h2{font:600 20px/1.3 var(--display);letter-spacing:.02em;margin:34px 0 10px;text-wrap:balance}
h4{font:600 12px/1.4 var(--body);text-transform:uppercase;letter-spacing:.08em;color:var(--dim);margin:18px 0 6px}
.note{text-transform:none;letter-spacing:0;font-weight:400}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:20px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.stat b{display:block;font:600 26px/1.1 var(--display);font-variant-numeric:tabular-nums}
.stat span{color:var(--dim);font-size:13px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:14px 18px}
.panel ul{margin:6px 0;padding-left:20px}
.index{display:flex;flex-wrap:wrap;gap:6px}
.index a{color:var(--ink);text-decoration:none;border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:3px 11px;font-size:13px}
.index a:hover,.index a:focus-visible{border-color:var(--ember);outline:none}
details.cls{background:var(--panel);border:1px solid var(--line);border-radius:8px;margin:8px 0}
details.cls>summary{cursor:pointer;padding:12px 16px;display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;list-style:none}
details.cls>summary::-webkit-details-marker{display:none}
details.cls>summary::before{content:"▸";color:var(--silver);transition:transform .15s}
details.cls[open]>summary::before{transform:rotate(90deg)}
summary:focus-visible{outline:2px solid var(--ember);outline-offset:2px}
.cname{font:600 17px/1.2 var(--display);letter-spacing:.02em}
.was{color:var(--dim);font-size:13px}
.tag{font-size:11px;text-transform:uppercase;letter-spacing:.07em;border-radius:4px;padding:2px 7px;font-weight:600}
.tag.chg{background:var(--ember-soft);color:var(--ember)}
.tag.own{background:var(--own-soft);color:var(--own)}
.chips{display:flex;flex-wrap:wrap;gap:5px;flex-basis:100%;padding-left:18px}
.chip{font-size:12px;color:var(--dim);border:1px solid var(--line);border-radius:4px;padding:1px 7px;font-variant-numeric:tabular-nums}
.chip.warn{color:var(--ember);border-color:var(--ember)}
.body{padding:0 18px 16px 34px;min-width:0}
.changes{border-left:3px solid var(--ember);background:var(--ember-soft);border-radius:0 6px 6px 0;padding:8px 14px;margin-top:4px}
.changes h4{margin-top:4px;color:var(--ember)}
.changes ul,.reqs ul{margin:4px 0;padding-left:18px}
.changes li,.reqs li{margin:3px 0}
li.script{color:var(--ember)}
.tablewrap{overflow-x:auto}
table{border-collapse:collapse;font:13px/1.4 var(--mono);font-variant-numeric:tabular-nums;width:100%}
th{font:600 11px var(--body);text-transform:uppercase;letter-spacing:.06em;color:var(--dim);text-align:left;border-bottom:1px solid var(--line);padding:5px 8px;white-space:nowrap}
td{border-bottom:1px solid var(--line);padding:4px 8px;white-space:nowrap}
td.feats{white-space:normal;font-family:var(--body);min-width:220px}
.skills,.desc{color:var(--ink);margin:4px 0;max-width:90ch}
.desc{color:var(--dim);font-size:14px}
details.sub{margin-top:10px}
details.sub>summary{cursor:pointer;color:var(--dim);font-size:13px}
.ask{border-left:3px solid var(--own);background:var(--own-soft);border-radius:0 6px 6px 0;padding:10px 16px}
.ask ul{margin:6px 0;padding-left:20px}
footer{color:var(--dim);font-size:13px;margin-top:40px}
.checks{display:flex;flex-wrap:wrap;gap:5px;margin:4px 0}
.chk{font-size:12px;border-radius:4px;padding:1px 7px;border:1px solid var(--line)}
.chk.ok{color:var(--good)}
.chk.no{color:var(--ember);border-color:var(--ember)}
.wdiff{margin:4px 0;padding-left:18px;color:var(--ember)}
.wdiff b{color:var(--ink)}
.wrules{margin:4px 0;padding-left:18px}
.wrules li{margin:4px 0}
table.wtable td{white-space:normal;font-family:var(--body)}
a{color:var(--own)}
@media (prefers-reduced-motion:reduce){details.cls>summary::before{transition:none}}
"""

page = [f"""<title>Arelith Class Data</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600&family=Inter:wght@400;600&family=JetBrains+Mono&display=swap">
<style>{css}</style>
<div class=wrap>
<header>{'<img src="' + logo + '" alt="">' if logo else ''}<div><h1>Arelith Class Data</h1>
<p class=lede>Build Buddy, stage 1: every class players can take on Arelith, read from Arelith's own game files and compared with NWN:EE's. Next comes the wiki, for the rules Arelith's server scripts add, which aren't in these files.</p></div></header>
<div class=stats>
<div class=stat><b>{len(classes)}</b><span>classes in Arelith's files</span></div>
<div class=stat><b>{len(base_cls)}</b><span>NWN classes Arelith changed</span></div>
<div class=stat><b>{len(own_cls)}</b><span>classes Arelith added</span></div>
<div class=stat><b>{len(diff['skill_renames'])}</b><span>skill slots reused or renamed</span></div>
<div class=stat><b>{len(diff['feat_renames'])}</b><span>feats renamed</span></div>
</div>

<h2>Changes that touch every build</h2>
<div class=panel>
<p><b>Skills.</b> Arelith reuses some of NWN's skill slots for new skills, and adds Linguistics. A build sheet copied from the base game gets these wrong:</p>
<ul>{skill_slots}<li><b>New</b>: {', '.join(e(s) for s in diff['new_skills'])}</li></ul>
<p><b>Feats most classes get at level 1</b> (left out of the tables below): {', '.join(e(f) for f in EVERYONE)}.</p>
<p><b>Attack bonus after level 20.</b> The tables keep counting past 20 (+1 every 2 levels for every class). In NWN that epic rule replaces each class's own progression; the wiki should confirm Arelith does the same.</p>
<details class=sub><summary>Feats Arelith renamed ({len(diff['feat_renames'])})</summary><ul>{feat_ren}</ul></details>
</div>

<h2>Checked against the wiki</h2>
<div class=panel>
<p>Each class's wiki page was read and compared with the game files: hit die, skill points, attack bonus, good saves and class skills. <b>{agree_all} of {len(classes)}</b> classes match on all five. The differences are listed under each class, and here:</p>
<ul>{wiki_diffs}</ul>
<p><b>Hit points.</b> The wiki says hit point rolls on Arelith are always the maximum (stated on {hp_pages} class pages).</p>
<p><b>Linguistics</b> is a class skill of every class in the game files; the wiki's class pages don't list it.</p>
<p><b>Paths</b> (from the wiki's Paths page): {paths_list}. Wild Mage and Shadow Mage have class pages of their own but are Wizard and Sorcerer paths, not classes in the game files. Invoker is the shared page for Elementalist and Hemomancer.</p>
<p><b>Also read</b>: {domains_n} Cleric domain pages, Skill changes and Feat changes. They feed stage 2 (the planner).</p>
</div>

<h2>Recent reworks</h2>
<div class=panel>
<p><b>Monk</b> (rework published 16 November 2026, with a feat list and a saves sheet). The game files already have it: "medium" saves on all three (+1 at level 1 to +9 at 20) and bonus feats at 2, 3, 5, 7 … 29 and 30, both matching the sheets exactly. <b>The wiki's Monk page is out of date</b> (it still calls all three saves primary). One conflict to settle: the doc puts the Adept discipline tier at monk level 11, the sheet at 13.</p>
<p><b>Ranger</b> ("The Great Ranger Migration", KenC's forum post). The game files already have it (path token at 2, Hunter's Mark at 6, specialization token at 12, all four paths and four specializations, Companion Training), and so does <b>the wiki's Ranger page, mostly</b>: Companion Training at 7, 13 and 19, Epic Companion Training at 21, 24, 27 and 30, and the new spells all match. Still stale: the Ranger page's intro names "Path: Slayer" and "Path: Archer", and the Paths page still lists Archer, which Marksman replaced. Two details differ between the post and the wiki:</p>
<ul>
<li><b>Skirmisher</b> (level 2): the post caps the dual-wield shield AC at 4; the wiki gives 1 + (FE bonus ÷ 2) with no cap.</li>
<li><b>Marksman, Shot on the Run</b> (16): the post says it ignores ranged attack penalties while sprinting; the wiki says it swaps the −8 AB moving penalty for −2 attacks per round.</li>
</ul>
</div>

<h2>Classes</h2>
<h4>Changed by Arelith</h4><div class=index>{''.join(f"<a href='#{slug(c['name'])}'>{e(c['name'])}</a>" for c in base_cls)}</div>
<h4>Arelith's own</h4><div class=index>{''.join(f"<a href='#{slug(c['name'])}'>{e(c['name'])}</a>" for c in own_cls)}</div>
"""]
page.append("<h2>NWN classes, changed by Arelith</h2>")
page += [class_section(c) for c in base_cls]
page.append("<h2>Arelith's own classes</h2>")
page += [class_section(c) for c in own_cls]
RACES = json.load(open(os.path.join(DATA, "races.json"), encoding="utf-8"))["races"]
AWARD = {40: "Minor", 100: "Normal", 400: "Greater", 800: "Major"}


def race_rows():
    out = []
    for r in RACES:
        w = r["wiki"]
        if not w.get("abilities"):
            continue
        pts = w.get("points") or 0
        award = f"{AWARD.get(pts, str(pts))} ({pts * 1000:,} AP)" if pts else "none"
        ab = ", ".join(f"{k} {v:+d}" for k, v in w["abilities"].items() if v) or "none"
        base = w.get("base_race") or ""
        base = "" if base.lower().startswith("default") else base
        if r["files"] is None:
            check = "<span class='chk no'>only on the wiki</span>"
        elif r.get("diffs"):
            check = "<span class='chk no'>✗ " + e("; ".join(r["diffs"])) + "</span>"
        else:
            check = "<span class='chk ok'>✓ matches</span>"
        url = WIKI_URL + r["name"].replace(" ", "_")
        out.append(f"<tr><td><a href='{e(url)}' target=_blank rel=noopener>{e(r['name'])}</a></td><td>{e(base)}</td>"
                   f"<td>{e(award)}</td><td>{w.get('ecl') if w.get('ecl') is not None else ''}</td><td>{e(ab)}</td><td>{check}</td></tr>")
    return "".join(out)


_no_stats = [r["name"] for r in RACES if not r["wiki"].get("abilities")]
page.append(f"""
<h2>Races</h2>
<div class=panel>
<p>The wiki's race pages give each race's base race, award cost, ECL and ability changes. <b>{sum(1 for r in RACES if r['files'] and r['wiki'].get('abilities') and not r.get('diffs'))}</b> match Arelith's game files exactly; Gith's Wisdom differs; Durzagon and Fey'ri exist only on the wiki (made by Arelith's scripts).</p>
<p><b>Award points</b> (from the wiki's Epic Sacrifice page): Minor 40,000, Normal 100,000, Greater 400,000, Major 800,000. Award points come from playtime (10 a minute, up to 36,000 a month), adventure XP, Epic Sacrifice and DMs.</p>
<p><b>Described differently</b> (heritages, or text only; these will need their rules entered by hand): {', '.join(e(n) for n in _no_stats)}. Dragon is legacy only and no longer available.</p>
</div>
<div class=tablewrap><table class=wtable><thead><tr><th>Race</th><th>Subrace of</th><th>Award</th><th>ECL</th><th>Abilities</th><th>Game files</th></tr></thead>
<tbody>{race_rows()}</tbody></table></div>
""")
DEITIES = json.load(open(os.path.join(DATA, "wiki", "arelith_deities.json"), encoding="utf-8"))["deities"]
DRULES = json.load(open(os.path.join(DATA, "wiki", "deity_rules.json"), encoding="utf-8"))
_pal, _dru = set(DRULES["paladin"]), {n.replace("’", "'") for n in DRULES["druid"]}
_sm_wiki = set(DRULES["shadow_weave"])
_sm_extra = sorted(d["Name"] for d in DEITIES if d["ShadowMagic"] and d["Name"] not in _sm_wiki and d["Name"] + " (deity)" not in _sm_wiki)


def deity_rows():
    out = []
    for d in sorted(DEITIES, key=lambda d: d["Name"].lower()):
        tags = [t for t, ok in (("Paladin", d["Name"] in _pal), ("Druid", d["Name"].replace("’", "'") in _dru),
                                ("Shadow", d["ShadowMagic"])) if ok]
        out.append(f"<tr><td>{e(d['Name'])}</td><td>{e(d['Race'])}</td><td>{e(d['Alignment'])}</td>"
                   f"<td>{e(d['Aspect1'])}, {e(d['Aspect2'])}</td><td>{e(d['ClericAlign'].replace(',', ', '))}</td>"
                   f"<td>{e(', '.join(d['BannedDomains']))}</td><td>{e(', '.join(tags))}</td></tr>")
    return "".join(out)


page.append(f"""
<h2>Deities</h2>
<div class=panel>
<p>From the Arelith website's Deity Search (live server data: {len(DEITIES)} deities) and the wiki's Deity Basics. The rules a build has to follow:</p>
<ul>{''.join(f'<li>{e(r)}</li>' for r in DRULES['rules'][:6])}</ul>
<p><b>Checked</b>: Arelith's game files have 34 domains, the same 34 as the wiki's domain pages, and every banned domain in the deity data is one of them. Every Paladin and Druid deity on the wiki's lists is in the deity data. The deity data marks {len(_sm_extra)} more Shadow Weave deities than the wiki's list ({', '.join(e(n) for n in _sm_extra)}); the website's data is the current one.</p>
</div>
<p><label for=dq><b>Find a deity</b></label> <input id=dq type=search placeholder="Name, race, alignment, aspect, domain, Paladin, Druid, Shadow…" style="width:min(100%,420px);padding:5px 8px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);font:inherit"> <span id=dn class=note></span></p>
<div class=tablewrap style="max-height:520px;overflow-y:auto"><table class=wtable id=dt><thead><tr><th>Deity</th><th>Race</th><th>Align</th><th>Aspects</th><th>Cleric alignments</th><th>Banned domains</th><th>Allows</th></tr></thead>
<tbody>{deity_rows()}</tbody></table></div>
<script>
(function(){{var q=document.getElementById('dq'),rows=[].slice.call(document.querySelectorAll('#dt tbody tr')),n=document.getElementById('dn');
function f(){{var w=q.value.toLowerCase().split(/\\s+/).filter(Boolean),c=0;rows.forEach(function(r){{var t=r.textContent.toLowerCase(),ok=w.every(function(x){{return t.indexOf(x)>=0}});r.hidden=!ok;if(ok)c++}});n.textContent=c+' of '+rows.length;}}
q.addEventListener('input',f);f();}})();
</script>
""")
GIFTS = json.load(open(os.path.join(DATA, "wiki", "gifts.json"), encoding="utf-8"))


def _ecl(v):
    return "0" if not v else (f"+{v:g}")


gift_rows = "".join(
    f"<tr><td>{'<b>' if g['major'] else ''}{e(g['name'])}{'</b>' if g['major'] else ''}</td>"
    f"<td>{'Major' if g['major'] else 'Minor'}</td><td>{e(g['effect'])}</td><td>{_ecl(g['ecl'])}</td></tr>"
    for g in GIFTS["gifts"])
allow_rows = "".join(
    f"<tr><td>+{a['ecl']}</td><td>{a['major']}</td><td>{a['minor']}</td><td>{e(', '.join(a['races']))}</td></tr>"
    for a in GIFTS["allowance"])
page.append(f"""
<h2>Gifts</h2>
<div class=panel>
<p>Chosen once at character creation (from the wiki's Gifts page). They aren't feats in the game files: Arelith's scripts apply them, so Build Buddy adds them as rules.</p>
<ul>{''.join(f'<li>{e(r)}</li>' for r in GIFTS['rules'])}</ul>
<p><b>Example</b>: Grimmund's "Gift" marks on Constitution and Intelligence are Gift of Endurance and Gift of Learning, a Human's two Major Gifts (+2 Con, +2 Int, +1 ECL each), with a Minor Gift still free.</p>
<p><b>Checked</b>: the race-by-ECL table below matches the race pages and the game files for every race except <b>Minotaur</b> (+4 here; +3 on its race page and in the game files).</p>
</div>
<h4>How many Gifts</h4>
<div class=tablewrap><table class=wtable><thead><tr><th>Race ECL</th><th>Major</th><th>Minor</th><th>Races</th></tr></thead><tbody>{allow_rows}</tbody></table></div>
<h4>The Gifts</h4>
<div class=tablewrap><table class=wtable><thead><tr><th>Gift</th><th>Kind</th><th>Effect</th><th>ECL</th></tr></thead><tbody>{gift_rows}</tbody></table></div>
""")
page.append(f"""
<h2>Still to come</h2>
<div class=ask>
<p>The class pages, Paths, Cleric domains, Skill changes, Feat changes, races, Epic Sacrifice and the Monk rework are in. These are the next wiki pages Build Buddy needs:</p>
<ul>
<li><b>Marks and Slave/Outcast</b>, if they change a character's numbers.</li>
<li><b>Builds</b>: to test Build Buddy's numbers against builds people already trust.</li>
</ul>
<p>Some rules are only described in words on the wiki (the Arelith changes under each class). Build Buddy will need each of those written as a rule, one at a time, and checked against the PGCC.</p>
</div>
<footer>Read from NWN:EE (base game files) and Arelith's nwsync data on {__import__('datetime').date.today().isoformat()}. The PGCC is the final word on whether a build is legal.</footer>
</div>""")
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "Arelith Class Data.html")
open(path, "w", encoding="utf-8").write("".join(page))
print(path, round(os.path.getsize(path) / 1024), "KB")
