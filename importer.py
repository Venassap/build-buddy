"""Read a Build Compendium sheet (level | class | feats | feats | ability) into a Build.

Builders write feats their own way ("Weapon Focus: 1h Edge", "SF:Abjuration", "ESF Discipline"),
so names are matched loosely; anything that can't be matched is kept in the build's notes.
"""
import re
import rules as R

CLASS_ALIASES = {"ib": "Invisible Blade", "lm": "Loremaster", "spec": "Specialist", "wiz": "Wizard",
                 "rdd": "Red Dragon Disciple", "pm": "Pale Master", "wm": "Weapon Master",
                 "sd": "Shadowdancer", "aa": "Arcane Archer", "dd": "Dwarven Defender", "bg": "Blackguard",
                 "fs": "Favored Soul"}
SCHOOL_WIZARDS = ("abjurer", "conjurer", "diviner", "enchanter", "evoker", "illusionist", "necromancer",
                  "transmuter", "transmutator")
WORDS = [  # builder shorthand -> the game's words (applied in order, on lowercased text)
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

    def find(self, text, esf_hint=None):
        """Best feat id for a builder's feat text, or None."""
        t = re.sub(r"\(read note\)|\(\d+\)", "", text.lower()).strip()
        if len(t) < 4:
            return None
        for pat, rep in WORDS:
            t = re.sub(pat, rep, t)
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
        hits = []
        for n, fid in self.names.items():
            nt = n.split()
            if all(any(w == x or (len(w) > 3 and x.startswith(w)) for x in nt) for w in toks):
                hits.append((n, fid))
        if not hits:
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
    t = re.sub(r"\s*\d+\s*$", "", t)            # "Enchanter 1" -> "enchanter"
    if not t:
        return None
    if t in CLASS_ALIASES:
        return data.class_by_name.get(CLASS_ALIASES[t], {}).get("id")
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
            for part in re.split(r"\s+\+\s+|\s*/\s*(?=[A-Z])", c):      # "Strong soul + Expertise"
                if part.strip():
                    feats.append(part.strip())
        pending[lv] = feats
    p = R.Planner(data, b)
    great_seen = set()
    for lv in sorted(pending):
        ids = []
        for text in pending[lv]:
            fm.ambiguous = None
            fid = fm.find(text)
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
