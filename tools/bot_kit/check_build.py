"""Check a Build Buddy build file and print what's wrong with it and its numbers.

    python check_build.py "My Paladin.json"            # at its last level
    python check_build.py "My Paladin.json" 20         # at level 20
    python check_build.py "My Paladin.json" --json     # the same as JSON, for a bot

Also takes a spreadsheet exported from Build Buddy (.xlsx). Needs nothing but Python 3.10 or newer: no window, no internet.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))

import rules as R            # noqa: E402  (the rules: classes, feats, requirements)
import bb_numbers as N       # noqa: E402  (the maths: HP, AB, AC, saves, skills)
import buffs as BF           # noqa: E402
import importer as I         # noqa: E402

DATA = R.GameData()          # loads engine/data once (about a second); keep it around in a bot


def load_build(path_or_dict):
    """A Build from a .json file path, from the already-parsed JSON (e.g. a Discord attachment), or from an .xlsx that
    Build Buddy exported. ValueError: a spreadsheet from somewhere else (compendium_to_json.import_file reads those)."""
    if isinstance(path_or_dict, dict):
        return R.Build.from_json(path_or_dict)
    if str(path_or_dict).lower().endswith(".xlsx"):
        found = I.from_export(DATA, I.tabs_from_file(path_or_dict))
        if not found:
            raise ValueError("that spreadsheet wasn't exported from Build Buddy")
        return found[0]
    with open(path_or_dict, encoding="utf-8") as f:
        return R.Build.from_json(json.load(f))


def summary(build, level=None):
    """Everything a bot might want to say about a build, as plain Python values."""
    p = R.Planner(DATA, build)
    last = p.last_level()
    lv = min(level or last, last) if last else 0
    race = p.race()
    out = {
        "name": build.name,
        "race": p.race_label() if race else None,
        "level": lv,
        "classes": {DATA.classes[c]["name"]: n for c, n in p.classes_up_to(lv).items()} if lv else {},
        "problems": [{"level": x.level, "kind": x.kind, "text": x.text} for x in p.problems()],
    }
    if not lv:
        return out
    buffed = BF.any_on(build.buffs)
    n = N.Buffed(p, lv) if buffed else N.Geared(p, lv)     # Geared with no gear = naked
    n0 = N.Numbers(p, lv)
    out["with"] = "gear and buffs" if buffed else "gear" if build.gear else "nothing (naked)"
    out["not_worn_yet"] = [f"{name} (needs level {need})" for name, need in getattr(n, "too_low", [])]
    out["hp"] = n.hp()[0]
    out["hp_naked"] = n0.hp()[0]
    out["ac"] = n.ac()[0]
    out["ac_naked"] = n0.ac()[0]
    out["saves"] = {name: total for name, total, _ in n.saves()}
    vs = n.spell_save_bonus()[0]
    out["saves_vs_spells"] = {name: total + vs[k] for (name, total, _), k in zip(n.saves(), ("Fort", "Ref", "Will"))}
    wa = n.weapon_attack("Main hand") if build.gear else None
    if wa:
        out["attack"] = {"weapon": wa["weapon"], "attacks": wa["seq"], "damage": wa["damage"], "critical": wa["crit"]}
    else:
        out["attack"] = {"weapon": "unarmed", "attacks": n.attack_unarmed()[2]}
    out["feats"] = sorted(DATA.feat_name(f) for f in p.owned_at(lv))
    return out


def as_text(s):
    """The summary as a short message (fits in a Discord message for most builds)."""
    lines = [f"**{s['name']}**: {s['race'] or 'no race'}, " + " / ".join(f"{c} {n}" for c, n in s["classes"].items())]
    if s["level"]:
        a = s["attack"]
        lines.append(f"Level {s['level']}, with {s['with']}: HP {s['hp']}, AC {s['ac']}, "
                     f"saves {' / '.join(str(v) for v in s['saves'].values())}")
        lines.append(f"Attack ({a['weapon']}): {a['attacks']}" + (f", damage {a['damage']}" if "damage" in a else ""))
        if s["not_worn_yet"]:
            lines.append("Not worn yet: " + ", ".join(s["not_worn_yet"]))
    errors = [x for x in s["problems"] if x["kind"] == "error"]
    warns = [x for x in s["problems"] if x["kind"] == "warning"]
    if not errors:
        lines.append("No rule problems found. ✅")
    for x in errors[:10]:
        lines.append(f"❌ Level {x['level']}: {x['text']}")
    if len(errors) > 10:
        lines.append(f"... and {len(errors) - 10} more")
    for x in warns[:5]:
        lines.append(f"⚠️ Level {x['level']}: {x['text']}")
    return "\n".join(lines)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    s = summary(load_build(args[0]), int(args[1]) if len(args) > 1 else None)
    if "--json" in sys.argv:
        print(json.dumps(s, indent=1, ensure_ascii=False))
    else:
        print(as_text(s))
