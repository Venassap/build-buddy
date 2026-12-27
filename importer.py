"""Read a Build Compendium sheet (level | class | feats | feats | ability) into a Build.

Builders write feats their own way ("Weapon Focus: 1h Edge", "SF:Abjuration", "ESF Discipline"),
so names are matched loosely; anything that can't be matched is kept in the build's notes.
"""
import difflib
import json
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
    (r"^(.+?) \(or another pact\)$", r"\1"),
    (r"^crimson count(?:ess|es|\(es\))?$", "dark focus: crimson count(es)"),
    (r"^(cursed razor|dark seraph)$", r"dark focus: \1"),
    (r"^(abyssal|undying|star|infernal|fathomless|night hag|unseelie fey) (?:iii|3)$", r"epic pact (\1)"),
    (r"^(abyssal|undying|star|infernal|fathomless|night hag|unseelie fey) (?:ii|2)$", r"greater pact (\1)"),
    (r"^(abyssal|undying|star|infernal|fathomless|night hag|unseelie fey) (?:i|1)$", r"pact (\1)"),
    (r"^banner (?:iii|3)$", "greater banner"), (r"^banner (?:ii|2)$", "improved banner"), (r"^banner (?:i|1)$", "banner"),
    (r"^ki strike ([1-3])$", r"ki strike +\1"), (r"^ki strike ([45])$", r"improved ki strike +\1"),
    (r"\bedr\s*([1-3])\b", r"epic damage reduction \1"), (r"^woc\s*:?\s*(.+)$", r"weapon of choice (\1)"),
    (r"\bgrenade basics\b", "grenadier basics"), (r"\bskirimsh\b", "skirmish"), (r"\bbloodlust\b", "blood lust"),
    # Loremaster Secrets by their nicknames (the Top-Rated sheets; the user, 2026-12-16)
    (r"^(?:hp|health) trick$", "secret knowledge of health"), (r"^(?:ac|dodge) trick$", "secret knowledge of dodge trick"),
    (r"^(?:ab|weapon) trick$", "secret knowledge of weapon trick"), (r"^scry(?: secret)?$", "secret knowledge of divination"),
    (r"^conjuration secret$", "secret knowledge of summoning"), (r"^(\w+) secret$", r"secret knowledge of \1"),
    (r"^disruptive shot$", "disrupting shot"), (r"^bladesong(?: style)?$", "path of the bladesinger"),
    (r"^abj\w* champion$", "path of the abjurant champion"), (r"^skirmish maneuvers?$", "method: skirmish maneuver"),
    (r"^eldritch mastery (?:iii|3)$", "epic eldritch mastery"), (r"^eldritch mastery (?:ii|2)$", "greater eldritch mastery"),
    (r"\bdisc\b", "discipline"),
    (r"\bmounting resistance (?:iii|3)\b", "greater mounting resistance"),
    (r"\bmounting resistance (?:ii|2)\b", "improved mounting resistance"), (r"\bmounting resistance (?:i|1)\b", "mounting resistance"),
    (r"\bhorde ?breaker\b", "horde-breaker"), (r"\bbeast ?master\b", "beast-master"), (r"\bfoe ?slayer\b", "foe-slayer"),
    (r"\bwild ?stalker\b", "wild-stalker"),
    (r"^(highlander|warden|skirmisher|marksman) path$", r"ranger path: \1"),
    (r"^(?:ranger )?spec(?:ialization)?: ?(horde-breaker|beast-master|foe-slayer|wild-stalker)$", r"ranger spec: \1"),
    (r"^(horde-breaker|beast-master|foe-slayer|wild-stalker)(?: spec(?:ialization)?)?$", r"ranger spec: \1"),
    (r"^(valiant|vanguard|protector) path$", r"knight \1"),
    (r"^(cleric|cloistered|warpriest|healer|evangelist|defiler|seeker|bladesinger) path$", r"path of the \1"),
    (r"\b(great|legendary) str\b", r"\1 strength"), (r"\b(great|legendary) dex\b", r"\1 dexterity"),
    (r"\b(great|legendary) con\b", r"\1 constitution"), (r"\b(great|legendary) int\b", r"\1 intelligence"),
    (r"\b(great|legendary) wis\b", r"\1 wisdom"), (r"\b(great|legendary) cha\b", r"\1 charisma"),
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
    (r"\bmove\b(?! silently)", "move silently"), (r"(?<!ranger )\bpath\s*:\s*", "path of the "),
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
            k = norm(f["name"])
            if k not in self.names or (not data.feat_classes.get(self.names[k]) and data.feat_classes.get(f["id"])):
                self.names[k] = f["id"]          # two feats of one name (Curse Song): the one a class can pick
        self.ambiguous = None
        self.fuzzy = None

    def find(self, text, esf_hint=None):
        """Best feat id for a builder's feat text, or None."""
        if norm(text) in self.names:        # the game's own name, word for word: no shorthand to expand
            return self.names[norm(text)]
        t = re.sub(r"\(read note\)|\(\d+\)", "", text.lower()).strip()
        for pat, rep in WORDS:
            t = re.sub(pat, rep, t)
        if len(t) < 4:                      # too short to be a feat once shorthand is expanded
            return None
        m = re.fullmatch(r"pact (i{1,3}|[1-3])", t)
        if m and getattr(self, "pact", None):          # "Pact II": the build's own Pact, from its name
            tier = len(m.group(1)) if m.group(1).startswith("i") else int(m.group(1))
            t = ["", "pact", "greater pact", "epic pact"][tier] + f" ({self.pact})"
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


PATH_HINTS = {"wp": "warpriest", "ac": "abjurant champion", "marauder": "arcane marauder"}


def _fill_paths(p, hint, notes):
    """A Path the levels leave out but the build's title or tab names ("Str Warpriest", "Marksman"): put it in the
    level's path slot."""
    words = " " + re.sub(r"[^a-z]+", " ", hint.lower()) + " "
    for short, full in PATH_HINTS.items():
        words = words.replace(f" {short} ", f" {full} ")
    for cid in p.classes_up_to(p.last_level() or 1):        # "Cleric (23)" in the title isn't Path of the Cleric
        words = words.replace(" " + p.d.classes[cid]["name"].lower() + " ", " ")
    for tname in p.PATH_TOKENS:
        tok = p.d.feat_by_name.get(tname)
        if not tok:
            continue
        paths = p.token_paths(tname)
        if any(f in paths for lv in p.b.levels for f in lv["feats"].values()):
            continue
        for cid, (how, at) in p.d.feat_classes.get(tok["id"], {}).items():
            last = p.last_level()
            lv = next((x for x in range(1, last + 1) if p.b.levels[x - 1]["class"] == cid
                       and p.classes_up_to(x)[cid] == at), None) if how == "granted" and at else None
            if lv is None:
                continue
            key = lambda n: re.sub(r"^(path of the|ranger path|ranger spec|knight)\W*", "", n.lower()).replace("-", " ")
            hits = [x for x in paths if f" {key(p.d.feat_name(x))} " in words]
            feats = p.b.levels[lv - 1]["feats"]
            if len(hits) == 1 and "bonus" not in feats and "bonus" in [k for k, _, _ in p.slots_at(lv)]:
                feats["bonus"] = hits[0]
                notes.append(f"Level {lv}: {p.d.feat_name(hits[0])} from the build's name (the levels don't say).")


# Top-Rated sheets with slips the user and the builder confirmed (2026-12-16). Matched by the sheet's title (and tab);
# each one says what it does in the build's notes. A fix that no longer matches (the sheet was corrected) does nothing.
SHEET_FIXES = [
    {"title": "Barbarian (30), Half Orc/Dwarf", "tabs": ("Str",), "race": "Half-Orc",
     "base": {"Str": 17, "Dex": 8, "Con": 17, "Int": 8, "Wis": 8, "Cha": 8}, "gifts": ["Gift of Might", "Gift of Endurance"],
     "note": "Made a Half-Orc with Strength 21 and Constitution 19 (both with their Gifts), for Mighty Rage and "
             "Epic Damage Reduction; the other scores are left at their lowest for you to place (4 points left)."},
    {"title": "Druid (30), Human", "swap": [("Elemental Meteor", "Great Wisdom")],
     "note": "Elemental Meteor needs 32 Spellcraft, so it swaps places with Great Wisdom."},
    {"title": "Rogue (19), Fighter (4), Weapon Master (7)", "tabs": ("2h WM", "2h Rogue"),
     "text": [(r"(?i)\b1h\s*edge[d]?\b", "2h")], "note": "The sheet's '1h Edge' feats are read as Two-Handed (a typo)."},
    {"title": "Swashbuckler (10), Fighter (4), Liberator (16)",
     "swap": [("Epic Weapon Focus (One-Handed Edged)", "Armor Skin")],
     "note": "Epic Weapon Focus moves to level 21 (swapped with Armor Skin) so it comes before Epic Weapon "
             "Specialization: a Liberator can't take Epic Weapon Specialization. Another way: swap Epic Weapon Focus "
             "with Great Dexterity at level 21 instead."},
    {"title": "Cleric (23), Rogue (4)", "tabs": ("Str TWF Seeker",), "drop": ["Cause of Vigilance"],
     "note": "Level 29: Cause of Vigilance left out (left over from a Vigilante sheet); a free pick for you."},
    {"title": "Fighter (8), Weapon Master (7), Earthkin Defender (15)",      # the builder's own fix, 2026-12-26
     "set": [(1, "bonus", "Blind-Fight"), (6, "bonus", "Improved Expertise"), (9, "general", "Mobility"),
             (18, "general", "Improved Critical (One-Handed Edged)")],
     "note": "Mobility needs Dodge, which Earthkin Defender gives for free at its first level (8). The builder's fix: "
             "Blind-Fight at 1, Improved Expertise at 6, Mobility at 9 and Improved Critical at 18."},
    {"title": "Rogue (10), Shadowdancer (13), Weapon Master (7)",
     "note": "This build doesn't work as written: Weapon Master at 12 needs Whirlwind Attack first, and that's only "
             "picked at 12. To fix it, make level 12 Shadowdancer and take Weapon Master at 13 to 18. Epic Shadowlord "
             "has no slot at 25; it fits at 27."},
    {"title": "Cleric (23), Fighter (4), Specialist (3)", "tabs": ("Str Warpriest",),
     "set": [(21, "general", "Greater Spell Focus (Abjuration)"), (27, "bonus", "Epic Spell Focus (Abjuration)"),
             (30, "general", "Epic Spell: Elemental Avatar")],
     "note": "A Cleric's epic bonus feats can't be Greater Spell Focus: it moves to 21, Epic Spell Focus: Abjuration "
             "to the bonus feat at 27 and Epic Spell: Elemental Avatar to 30."},
    {"title": "Cleric (23), Fighter (4), Rogue (3)", "tabs": ("Ranged Seeker",),
     "set": [(26, "bonus", "Armor Skin"), (27, "general", "Epic Spell: Elemental Avatar")],
     "note": "Epic Spell: Elemental Avatar isn't a Cleric bonus feat: it moves to 27 (instead of Epic Skill Focus: "
             "Spot) and Armor Skin takes the bonus feat at 26."},
    {"title": "", "tabs": ("Pure SotH",),
     "set": [(21, "general", "Epic Reputation"), (23, "bonus", "Lasting Inspiration"), (30, "general", "Epic Skill Focus (Perform)")],
     "note": "Lasting Inspiration needs 25 Perform and Song of the Heart needs Epic Reputation: Epic Reputation at 21, "
             "Lasting Inspiration at 23 and Epic Skill Focus: Perform at 30 (instead of the free pick there)."},
    {"title": "Sorcerer (27), Ranger (3)", "tabs": ("Normal Sorc",),       # its builder asked, 2026-12-26: still legal
     "note": "Level 28: Ranger 2 now picks a Ranger Path (new since this build was made). Take the one you like; the "
             "rest of the build works as it is."},
    {"title": "Spellsword (26), Shadowdancer (4)", "tabs": ("SD Abj Champ",),      # the builder's own fix, 2026-12-26
     "swap": [("Weapon Focus (One-Handed Edged)", "Spell Focus (Abjuration)")],
     "note": "Weapon Focus needs 1 base attack, so it can't come at 1. The builder's fix: Spell Focus: Abjuration at 1 "
             "and Weapon Focus at 6 (better if you relevel later)."},
    {"title": "Abjuration Wizard (11), Palemaster (16), Monk (3)",      # the builder's own fix, 2026-12-26
     "classes": {21: "Wizard", 30: "Pale Master"}, "clear": [(23, "bonus"), (26, "bonus")],
     "set": [(24, "bonus", "Epic Spell Focus (Transmutation)"), (30, "bonus", "Epic Spell: Epic Mage Armor")],
     "note": "Epic Spell Focus needs 9th level spells. The builder's fix: the last Wizard level at 21 instead of 30 and "
             "the last Pale Master level at 30, so 9th level spells come at 23. The Pale Master bonus feats move with "
             "it: Epic Spell Focus: Transmutation at 24 and Epic Mage Armor at 30."},
    {"title": "Ranger (21), Fighter (4), Weapon Master (5)", "add": [(5, "Ranger Path: Highlander")],
     "note": "Ranger 2: Highlander Path (the sheet doesn't say; the likely one). Ranger 12 still needs a Ranger Spec: "
             "pick the one you want."},
    {"title": "Harbinger (7), Weapon Master (7), Palemaster (16)",
     "note": "Hex of Hallucination needs a Dark Focus: pick the one you want at Harbinger 5."},
    {"title": "Harbinger (7), Divine Champion (16), Weapon Master (7)", "tabs": ("Harb WM",),
     "add": [(6, "Divine Patronage")],
     "note": "Divine Patronage added at level 6 (Harbinger's bonus feat): it gives the Turn Undead that Divine Might "
             "and Divine Shield need."},
]


def _sheet_fixes(rows, tab):
    title = sheet_title(rows, "").lower()
    return [f for f in SHEET_FIXES if f["title"].lower() in title
            and (not f.get("tabs") or (tab or "").lower() in [t.lower() for t in f["tabs"]])]


def _apply_fixes(p, fixes, notes, reworded=()):
    """The per-sheet fixes that act on feats and stats, after the sheet is read. Each is kept only if it clears an error:
    a sheet its builder has mended since is read as it is (the live sheets, 2026-12-26: our old fixes undid his).
    reworded: the fixes whose "text" part changed something in the sheet."""
    d, b = p.d, p.b
    errs = lambda: sum(x.kind == "error" and not re.search(r"^Skills|your skills plan has|needs \d+ ranks of .* first", x.text)
                       for x in p.problems())
    for f in fixes:
        before = errs()
        if not any(k in f for k in ("base", "classes", "clear", "swap", "replace", "drop", "set", "add")):
            if f in reworded or (before and not f.get("text")):
                notes.append(f["note"])
            continue
        old = ([dict(lv, feats=dict(lv["feats"])) for lv in b.levels], dict(b.base), list(b.gifts))
        if f.get("base"):
            b.base.update(f["base"])
            b.gifts = list(f.get("gifts", b.gifts))
        for lv, n in f.get("classes", {}).items():
            b.levels[lv - 1]["class"] = d.class_by_name[n]["id"]
        for lv, slot in f.get("clear", []):
            b.levels[lv - 1]["feats"].pop(slot, None)
        for x, y in f.get("swap", []):
            find = lambda n: next(((i, k) for i, lv in enumerate(b.levels) for k, v in lv["feats"].items()
                                   if d.feat_name(v) == n or d.feat_name(v).startswith(n + " ")), None)
            a, c = find(x), find(y)
            if a and c:
                fa, fc = b.levels[a[0]]["feats"], b.levels[c[0]]["feats"]
                fa[a[1]], fc[c[1]] = fc[c[1]], fa[a[1]]
        for x, y in f.get("replace", []):
            for lv in b.levels:
                for k, v in list(lv["feats"].items()):
                    if d.feat_name(v) == x:
                        lv["feats"][k] = d.feat_by_name[y]["id"]
        for x in f.get("drop", []):
            for lv in b.levels:
                for k, v in list(lv["feats"].items()):
                    if d.feat_name(v) == x:
                        del lv["feats"][k]
        for lv, slot, n in f.get("set", []):
            b.levels[lv - 1]["feats"][slot] = d.feat_by_name[n]["id"]
        for lv, n in f.get("add", []):
            fid = d.feat_by_name[n]["id"]
            free = [k for k, kind, cls in p.slots_at(lv) if k not in b.levels[lv - 1]["feats"]
                    and p.slot_allows(kind, cls, fid, lv)[0]]
            if free and fid not in p.owned_at(lv):
                b.levels[lv - 1]["feats"][free[0]] = fid
        if errs() < before:
            notes.append(f["note"])
        else:
            for lv, was in zip(b.levels, old[0]):
                lv.clear()
                lv.update(was)
            b.base.update(old[1])
            b.gifts = old[2]


def from_rows(data, rows, name="Imported build", race=None, tab=""):
    """A Build from a compendium tab's rows. Returns (build, notes about what didn't match).
    The race matters for the slots (Humans have an extra feat at 1): pass it, or it's read
    from the sheet's title row when it names one."""
    b = R.Build()
    b.name = name
    fixes = _sheet_fixes(rows, tab)
    reworded = []
    for f in fixes:
        for pat, rep in f.get("text", []):
            new = [r[:2] + [re.sub(pat, rep, str(c)) for c in r[2:6]] + r[6:] for r in rows]
            if any(str(x) != str(y) for r, q in zip(rows, new) for x, y in zip(r, q)):
                reworded.append(f)
            rows = new
        if f.get("race") and race is None:
            race = data.race_by_name[f["race"]]["id"]
    # "Infernal/Abyssal II": the Pact of choice, kept in one piece (not split at the "/")
    rows = [r[:2] + [re.sub(r"(?i)\b(abyssal|undying|star|infernal|fathomless|night hag|unseelie fey)(?:/(?:abyssal|undying|star|infernal|fathomless|night hag|unseelie fey))+(\s+(?:i{1,3}|[1-3]))\b",
                            lambda m: m.group(1) + m.group(2) + " (or another Pact)", str(c)) for c in r[2:6]] + r[6:]
            for r in rows]
    named = []
    if race is None:
        head = " ".join(str(c) for r in rows[:3] for c in r).lower().replace("horc", "half-orc").replace("half orc", "half-orc")
        named = []
        for rname in sorted(data.race_by_name, key=len, reverse=True):
            if re.search(r"(?<![a-z])" + re.escape(rname.lower()) + r"(?![a-z])", head):
                named.append(rname)
        if named:
            race = data.race_by_name[named[0]]["id"]
    race_note = None
    if race is not None and len(named) > 1 and "/" in head:
        # "Half Orc/Duergar/Gnoll/Ogre/Wood Elf": the first one in the title whose starting stats make a 30-point buy
        named.sort(key=lambda n: head.index(n.lower()))
        if named[0] in R.PLAIN_RACES:           # "Halfling/Kobold/Goblin": the plain race is sorted out below
            named = []
        fit = next((n for n in named if n not in R.PLAIN_RACES and _fits_30(data, rows, n)), None)
        if fit:
            race = data.race_by_name[fit]["id"]
            race_note = f"Race: the sheet gives a choice; its starting stats add up as a {fit}."
    plain_note = None
    if race is not None and data.races[race]["name"] in R.PLAIN_RACES:
        plain = data.races[race]["name"]
        pick, fits = _plain_race_pick(data, rows, plain)
        race = data.race_by_name[pick]["id"]
        plain_note = (f"Race: the sheet says {plain}; its starting stats add up as a {pick}." if fits == [pick] else
                      f"Race: the sheet says {plain}; its starting stats add up as any of {', '.join(fits)}: put in "
                      f"{pick}." if fits else
                      f"Race: the sheet says {plain}; put in {pick}. Pick the subrace you want.")
    if race is None and "Human" in data.race_by_name:      # the sheets are mostly Human ones
        race = data.race_by_name["Human"]["id"]
        race_note = "Race: the sheet doesn't say; put in Human."
    else:
        race_note = plain_note or race_note
    b.race = race
    fm = FeatMatcher(data)
    fm.commands = 0
    fm.pact = next((x for x in ("abyssal", "undying", "star", "infernal", "fathomless", "night hag", "unseelie fey")
                    if x in (name + " " + tab).lower()), None)
    notes = [race_note] if race_note else []
    cells = " | ".join(str(c).strip().lower() for r in rows for c in r[2:6])
    if fm.pact is None and re.search(r"(?:^|[|;,] ?)pact (?:i|1)\b", cells):
        fm.pact = "abyssal"                        # "Pact I": the warlock's Pact of choice (the user, 2026-12-16)
        notes.append("Pact I / II / III: the player's choice of Pact (then its Greater and Epic Pact); put in Abyssal.")
    m = re.search(r"\b(abyssal|undying|star|infernal|fathomless|night hag|unseelie fey) (?:i|1) \(or another pact\)", cells)
    if m:
        notes.append(f"The sheet gives a choice of Pacts; put in {m.group(1).title()} (and its Greater and Epic Pact).")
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
        if cid is None and re.search(r"\bor\b", rest[0], re.I):       # "Pal or BG": the first
            cid = find_class(data, re.split(r"\s+or\s+", rest[0], flags=re.I)[0])
            if cid is not None:
                notes.append(f"Level {lv}: class '{rest[0]}' is the player's choice; put in {data.classes[cid]['name']}.")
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
            bare = ABILITY_WORDS.get(c.strip().lower())
            if bare and lv in R.ABILITY_INCREASE_LEVELS:
                b.levels[lv - 1]["increase"] = bare                   # "Str" or "Strength" alone in the ability column
                continue
            c = re.sub(r"\[\s*note\s*\d+\s*\]|\((?:free|read note|see note|mandatory|\d+)\)", "", c, flags=re.I).strip()
            c = c.rstrip("*").strip()
            if "?" in c:                                   # "Dodge? Not much to take for an archer"
                notes.append(f"Level {lv}: the builder wrote '{c}'.")
                c = c.split("?")[0].strip()
            m = re.fullmatch(r"(.+:\s*)([\w' -]+)/([\w' -]+)", c)
            if m:                                          # "Epic Skill Focus: Hide/MS": one of the two
                notes.append(f"Level {lv}: '{c}' is the player's choice; put in {m.group(1)}{m.group(2)}.")
                c = m.group(1) + m.group(2)
            for part in re.split(r"\s+\+\s+|\s*/\s*(?=[A-Z])|\s*[,;]\s*|\s+&\s+|\s+and\s+", c):   # "Dodge, Mobility"
                part = part.strip()
                if part.count("(") != part.count(")"):
                    part = part.strip("()").strip()
                if not part:
                    continue
                if re.fullmatch(r"epic command", part.strip(), re.I):
                    # the builder's "pick a Secret with a command": Warding, Summoning, Divination, Illusion or
                    # Teleportation (the user, 2026-12-16)
                    pick = COMMAND_SECRETS[min(fm.commands, len(COMMAND_SECRETS) - 1)]
                    fm.commands += 1                      # a second one takes the next Secret
                    notes.append(f"Level {lv}: 'Epic Command' is the player's choice of the Loremaster Secrets of "
                                 f"Warding, Summoning, Divination, Illusion or Teleportation; put in {pick}.")
                    part = "Secret Knowledge of " + pick
                if re.search(r"\bor\b", part, re.I):         # "WF: 1h Edge or Conc": the first, and a note
                    first = re.split(r"\s*\(?\bor\b", part, flags=re.I)[0].strip(" (")
                    notes.append(f"Level {lv}: '{part}' is the player's choice; put in {first}.")
                    part = first
                    if not part:
                        continue
                if re.match(r"(?:if|switch|\^|whatever)\b", part, re.I) or re.search(r"your choice|w/e\b", part, re.I):
                    notes.append(f"Level {lv}: the builder wrote '{part}'.")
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
    _fill_paths(p, " ".join([name, tab] + [str(c) for r in rows[:2] for c in r]), notes)
    sheet_notes = _sheet_extras(data, rows, b, notes, tab)
    _apply_fixes(p, fixes, notes, reworded)
    _repair(p, notes)
    b.notes = "\n\n".join(x for x in (("Import notes:\n" + "\n".join(notes)) if notes else "", sheet_notes) if x)
    return b, notes


COMMAND_SECRETS = ["Warding", "Summoning", "Divination", "Illusion", "Teleportation"]


def _repair(p, notes, own=False):
    """Mend what builders' sheets commonly get wrong, noting each change (the user, 2026-12-16: these are slips when
    making the sheets, not the builder's intent):
    - a feat picked again that the build already has: the pick is dropped;
    - feats in the wrong order (Epic Weapon Specialization before Epic Weapon Focus, Divine Shield before the class
      gives Turn Undead): swapped with the nearest later pick, only when that clears problems;
    - skill ranks a class or feat needs (Weapon Master's Intimidate 4, Shadowdancer's Hide 10...) that the sheet left
      out: added to the skills plan, even if that goes over the points (easy to adjust).
    own: the player's own build ("Find me a legal fix"): a feat that's too early can also move to a later empty
    slot, and "needs <class> level N" counts as too early. Imported sheets don't do that (their empty slots are
    the builder's to fill)."""
    d, b = p.d, p.b
    errs = lambda: [x for x in p.problems() if x.kind == "error"]
    # a Wizard / Sorcerer going Shadowdancer without Dodge and Mobility: the Shadow Mage path (its free Shadow Magic
    # feat opens Shadowdancer - wiki Shadowdancer page; the user, 2026-12-16)
    ov = getattr(b, "overrides", None)
    if isinstance(ov, dict) and not ov.get("arcane_path") and \
            any("Shadowdancer needs" in x.text and "Shadow Magic" in x.text for x in errs()):
        before = len(errs())
        ov["arcane_path"] = "Shadow Mage"
        if len(errs()) < before:
            notes.append("Shadow Mage path: Shadowdancer is entered with its free Shadow Magic feat (the sheet "
                         "doesn't take Dodge and Mobility).")
        else:
            del ov["arcane_path"]
    for i, note in enumerate(list(notes)):
        m = re.match(r"Level (\d+): no slot left for (.+)\.$", note)
        fid = d.feat_by_name.get(m.group(2), {}).get("id") if m else None
        if fid is None or fid in p.owned_at(len(b.levels)):
            continue
        for lv in range(int(m.group(1)) + 1, len(b.levels) + 1):
            free = [k for k, kind, cls in p.slots_at(lv) if k not in b.levels[lv - 1]["feats"]
                    and p.slot_allows(kind, cls, fid, lv)[0]]
            if free:
                b.levels[lv - 1]["feats"][free[0]] = fid
                notes[notes.index(note)] = (f"Level {m.group(1)}: no slot for {m.group(2)} there; put in at level {lv}, "
                                            "the first free slot that allows it.")
                break
    for x in errs():
        m = re.match(r"(.+?): already have it\.$", x.text)
        if m and x.level:
            feats = b.levels[x.level - 1]["feats"]
            slot = next((k for k, f in feats.items() if d.feat_name(f) == m.group(1)), None)
            if slot:
                del feats[slot]
                notes.append(f"Level {x.level}: {m.group(1)} was picked again, but the build already has it; "
                             "the pick is left empty.")
    for _ in range(8):
        cur = errs()
        swapped = False
        for x in cur:
            m = re.match(r"(.+?): needs (?:one of )?(.+?)\.?$", x.text)    # a named feat (or one of several)
            if not m or not x.level:
                continue
            options = [d.feat_by_name[n] for n in re.split(r",\s*|\s+or\s+", re.sub(r"\s*\((?:you'd|at most)[^)]*\)$", "", m.group(2)))
                       if n in d.feat_by_name]
            here = b.levels[x.level - 1]["feats"]
            slot = next((k for k, f in here.items() if d.feat_name(f) == m.group(1)), None)
            if not slot:
                continue
            kind = dict((k, kd) for k, kd, c in p.slots_at(x.level)).get(slot)
            # like-for-like slots: the same slot kind (a bonus slot of the same class), filled or empty
            same = lambda lv: [k for k, kd, c in p.slots_at(lv)
                               if (k == slot and (kd != "bonus" or c == dict((kk, cc) for kk, _, cc in
                                                                            p.slots_at(x.level)).get(slot)))
                               or kd == kind == "general"]
            filled = lambda lv, ks: [k for k in ks if own or k in b.levels[lv - 1]["feats"]]
            if options and own and not any(o["id"] in p.owned_at(len(b.levels)) for o in options):
                # the needed feat isn't in the build at all: pick it in an empty slot before (the user, 2026-12-18:
                # Divine Might needs Power Attack, level 12's general slot is empty -> take it there). The nearest
                # slot first, so the earlier ones stay free.
                done = False
                for lv in range(x.level, 0, -1):
                    for k, kd, c in p.slots_at(lv):
                        if k in b.levels[lv - 1]["feats"]:
                            continue
                        for o in options:
                            if not p.slot_allows(kd, c, o["id"], lv)[0]:
                                continue
                            b.levels[lv - 1]["feats"][k] = o["id"]
                            if len(errs()) < len(cur):
                                notes.append(f"Level {lv}: {o['name']} picked in the empty slot there "
                                             f"({m.group(1)} at level {x.level} needs it).")
                                done = True
                                break
                            del b.levels[lv - 1]["feats"][k]
                        if done:
                            break
                    if done:
                        break
                if done:
                    swapped = True
                    break
            if options:
                arrives = next((lv for lv in range(x.level + 1, len(b.levels) + 1)
                                if any(o["id"] in p.owned_at(lv) for o in options)), None)
                if not arrives:
                    continue
                # the needed feat itself when the sheet picks it later, else the nearest like-for-like pick from then
                tries = [(lv, k) for lv in range(x.level + 1, len(b.levels) + 1)
                         for k, f in b.levels[lv - 1]["feats"].items() if f in [o["id"] for o in options]]
                tries += [(lv, k) for lv in range(arrives, len(b.levels) + 1) for k in filled(lv, same(lv))]
            elif re.match(r"(BAB \d+|spell level \d+)", m.group(2)) or \
                    (own and re.match(r"[A-Z][\w ]* level \d+", m.group(2))):
                # too early for its BAB or spell level (Weapon Focus at Rogue 1, Epic Spell Focus before 9th level
                # spells): the nearest later like-for-like pick (the user, 2026-12-16)
                tries = [(lv, k) for lv in range(x.level + 1, len(b.levels) + 1) for k in filled(lv, same(lv))]
            else:
                continue
            def put(feats, k, f):
                if f is None:
                    feats.pop(k, None)
                else:
                    feats[k] = f

            for lv2, slot2 in tries:
                there = b.levels[lv2 - 1]["feats"]
                a, z = here.get(slot), there.get(slot2)
                put(here, slot, z)
                put(there, slot2, a)
                if len(errs()) < len(cur):
                    if z is None:
                        notes.append(f"Level {x.level}: {d.feat_name(a)} moved to level {lv2}, its first free slot "
                                     "where it's allowed.")
                    else:
                        notes.append(f"Levels {x.level} and {lv2}: {d.feat_name(a)} and {d.feat_name(z)} swapped "
                                     "(the sheet had them in the wrong order).")
                    swapped = True
                    break
                put(here, slot, a)
                put(there, slot2, z)
            if swapped:
                break
        if not swapped:
            break
    for _ in range(3):
        added = False
        for x in errs():
            if "at most" in x.text:                       # the levels can't reach it: more ranks won't help
                continue
            for m in re.finditer(r"(\d+) ranks of ([A-Z][A-Za-z ]+?)(?=[,;.(]| first|$)", x.text):
                need, sk = int(m.group(1)), m.group(2).strip()
                if sk in d.skill_by_name and b.skills.get(sk, 0) < need:
                    b.skills[sk] = need
                    notes.append(f"Skills: {sk} set to {need} ranks ({x.text.split(' needs')[0]} needs them; "
                                 "the sheet left them out).")
                    added = True
        if not added:
            break



# the importer's notes speak of "the sheet"; for the player's own build they speak of the build
_FIX_WORDS = [("(the sheet had them in the wrong order)", "(they were in the wrong order)"),
              ("the sheet left them out", "they weren't planned"),
              ("(the sheet doesn't take Dodge and Mobility)", "(the build doesn't take Dodge and Mobility)")]


def fix_build(data, build):
    """"Find me a legal fix" (the user's idea, 2026-12-18): the importer's repairs (_repair) on a copy of the
    player's own build. Returns (the mended copy, [what changed], errors before, errors after); nothing is changed
    on `build` itself, so the window can show the changes first and apply them as one undoable step."""
    copy = R.Build.from_json(json.loads(json.dumps(build.to_json())))
    p = R.Planner(data, copy)
    before = sum(1 for x in p.problems() if x.kind == "error")
    notes = []
    _repair(p, notes, own=True)
    for a, b in _FIX_WORDS:
        notes = [n.replace(a, b) for n in notes]
    after = sum(1 for x in p.problems() if x.kind == "error")
    if after > before:                     # never make it worse
        return copy, [], before, before
    return copy, notes, before, after

# ------------------------------------------------------------ the rest of a sheet: stats, Gifts, skills, its numbers
ABILITY_WORDS = {"strength": "Str", "dexterity": "Dex", "constitution": "Con", "intelligence": "Int",
                 "wisdom": "Wis", "charisma": "Cha", "str": "Str", "dex": "Dex", "con": "Con", "int": "Int",
                 "wis": "Wis", "cha": "Cha"}
MINOR_GIFTS = [  # words in a "... Gift" cell under the stats -> the Gift (Build Compendium Revamped)
    (r"hide|\bms\b|move silently|sneak", "Gift of the Sneak"), (r"perform", "Gift of Stardom"),
    (r"spot", "Gift of the Hunter"), (r"bluff", "Gift of the Gab"), (r"elemental|\bdi\b|hardiness", "Gift of Hardiness"),
    (r"sleight|pickpocket|lightfingers", "Gift of Lightfingers"), (r"sail", "Gift of Sailing")]
SKILL_ALIASES = {"umd": ["Use Magic Device"], "ms": ["Move Silently"], "disc": ["Discipline"],
                 "hide/ms": ["Hide", "Move Silently"], "ol/dt": ["Open Lock", "Disable Trap"],
                 "open/disable": ["Open Lock", "Disable Trap"], "sleight of hand": ["Sleight-of-hand"],
                 "pickpocket": ["Sleight-of-hand"], "set trap": ["Use Traps"], "use trap": ["Use Traps"],
                 "ol": ["Open Lock"], "dt": ["Disable Trap"], "ol / dt": ["Open Lock", "Disable Trap"],
                 "locks": ["Open Lock"], "traps": ["Disable Trap"], "disable traps": ["Disable Trap"],
                 "move": ["Move Silently"], "concnetration": ["Concentration"],
                 "conc": ["Concentration"], "cm": ["Craft Mastery"], "ae": ["Animal Empathy"]}


def _cell(rows, r, c):
    return str(rows[r][c]).strip() if 0 <= r < len(rows) and 0 <= c < len(rows[r]) else ""


def _skill_names(data, label):
    """The skills a sheet's skill label means ("UMD", "Hide/MS", "Bluff or whatever"), and whether it's a choice."""
    t = label.strip().lower()
    choice = bool(re.search(r"\bor\b|w/e|whatever", t))
    t = re.split(r"\s*/?\s*\bor\b|\s+w/e|\s+whatever", t)[0].strip(" /")
    if t in SKILL_ALIASES:
        return SKILL_ALIASES[t], choice
    for s in data.skill_by_name:
        if s.lower() == t or norm(s) == norm(t):
            return [s], choice
    return [], choice


# Top-Rated sheets whose starting stats are wrong, checked against the PGCC (the user, 2026-12-16, with PGCC
# screenshots of each build's point buy). Keyed by the sheet's title and tab; each fix is {ability: (what the
# sheet says, what it should say)}, "G" marking a Gift. A fix only applies while the sheet still says the wrong
# thing, so a corrected sheet is read as it is.
STAT_FIXES = [
    ("Bard (7), Red Dragon Disciple (16), Weapon Master (7), Human", None, {"Int": ("14", "13")}),
    ("Fighter (7), Weapon Master (7), Liberator (16)", None, {"Int": ("14", "13")}),   # the builder's own fix (his sheet, 2026-12-26)
    ("Spellsword (30), Human", "Str Marauder", {"Dex": ("9", "8")}),          # a spare point into an 8 by habit
    ("Ranger (21), Fighter (4), Weapon Master (5), Half-Orc", None, {"Cha": ("8", "6")}),   # Half-Orcs start at 6
    ("Warlock (30), Drow", "Dex HBlow", {"Cha": ("18", "18G")}),                # Cha 16 with its Gift
]


def _stat_fixes(rows, tab, st, notes):
    title = sheet_title(rows, "")
    for want, want_tab, fixes in STAT_FIXES:
        if want.lower() not in title.lower() or (want_tab and want_tab.lower() != (tab or "").lower()):
            continue
        for a, (wrong, right) in fixes.items():
            if a in st and f"{st[a][0]}{'G' if st[a][1] else ''}" == wrong:
                st[a] = (int(right.rstrip("G")), right.endswith("G"))
                notes.append(f"Starting {a}: the sheet says {wrong.replace('G', ' (Gift)')}; corrected to "
                             f"{right.replace('G', ' (Gift)')} (the scores then make a 30-point buy).")


def _stat_cells(rows):
    """{ability: (score, Gift marked)} from a starting-stats block. Two ways sheets write them: the Compendium's
    "Strength | 17 | Gift" (the score with race and Gift in), and "Strength | 14 (16)" (before and after the Gift;
    the user's sheet, 2026-12-18). Looks in the first 20 rows; when that doesn't find all six, under a
    "Starting Stats" heading further down."""

    def read(r, c, x, st):
        a = ABILITY_WORDS.get(str(x).strip().lower())
        if not a or a in st or len(str(x).strip()) <= 3:
            return
        v = _cell(rows, r, c + 1)
        if re.fullmatch(r"\d{1,2}", v):
            st[a] = (int(v), _cell(rows, r, c + 2).lower().startswith("gift"))
            return
        m = re.fullmatch(r"(\d{1,2})\s*\((\d{1,2})\)", v)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            st[a] = (hi, True) if hi - lo == 2 else (lo, False)

    st = {}
    for r, row in enumerate(rows[:20]):
        for c, x in enumerate(row):
            read(r, c, x, st)
    if len(st) == len(R.ABILITIES):
        return st
    head = next(((r, c) for r, row in enumerate(rows[:30]) for c, x in enumerate(row)
                 if str(x).strip().lower().startswith("starting stat")), None)
    if not head:
        return st
    st2 = {}
    for r in range(head[0] + 1, min(len(rows), head[0] + 11)):
        for c, x in enumerate(rows[r]):
            if abs(c - head[1]) <= 2:
                read(r, c, x, st2)
    return st2 if len(st2) == len(R.ABILITIES) else st


def _fits_30(data, rows, name):
    """Do the sheet's starting stats make a legal 30-point buy as this race?"""
    st = _stat_cells(rows)
    if len(st) != len(R.ABILITIES):
        return False
    b = R.Build()
    b.race = data.race_by_name[name]["id"]
    race = R.Planner(data, b).race_abilities()
    base = {a: v - race[a] - (2 if g else 0) for a, (v, g) in st.items()}
    return all(8 <= v <= 18 for v in base.values()) and sum(R.POINT_COST.get(v, 99) for v in base.values()) == 30


def _plain_race_pick(data, rows, plain):
    """The subrace a sheet saying a plain "Elf" (Dwarf, Gnome, Halfling) means: the one whose ability changes make
    the sheet's starting stats a legal 30-point buy (the user, 2026-12-18: Moon Elf +2 Dex -2 Con, Sun Elf +2 Int
    -2 Con...). Returns (the pick, [every subrace that fits])."""
    st = _stat_cells(rows)
    default = R.PLAIN_RACES[plain]
    if len(st) != len(R.ABILITIES):
        return default, []
    fits = []
    for name in R.RACE_FAMILY.get(plain.lower(), ()):
        if name in R.PLAIN_RACES or name not in data.race_by_name:
            continue
        if _fits_30(data, rows, name):
            fits.append(name)
    return (default if default in fits or not fits else fits[0]), fits


def _start_stats(p, rows, notes, tab=""):
    """Point buy and ability Gifts from a "Starting Stats" block (Strength | 17 | Gift ...): the sheets give scores
    with race and Gifts in, marking the Gifted ones. Returns {ability: (score, gift marked)}."""
    st = _stat_cells(rows)
    if len(st) != len(R.ABILITIES):
        return {}
    _stat_fixes(rows, tab, st, notes)
    race = p.race_abilities()
    base = {a: v - race[a] - (2 if g else 0) for a, (v, g) in st.items()}
    gifted = [a for a, (v, g) in st.items() if g]
    cost = lambda d: sum(R.POINT_COST.get(v, 99) for v in d.values())
    if cost(base) != 30 and p.race() and not p.bloodline_name():
        # a Bloodline the sheet didn't name: the one that makes the scores exactly 30 points (Palemasters · Warlock EDR
        # is an Orog with the Pact Bloodline: its builder, 2026-12-26)
        fits = []
        for name, bl in R.RACE_BLOODLINES.get(p.race()["name"], {}).items():
            trial = {a: v - bl["abilities"].get(a, 0) for a, v in base.items()}
            if cost(trial) == 30:
                fits.append((name, trial))
        if len(fits) == 1:
            name, base = fits[0]
            p.b.overrides["bloodline"] = name
            notes.append(f"The starting stats only add up with the {p.race()['name']}'s {name} Bloodline: put in "
                         "(the sheet doesn't name it).")
    allow = (p.gift_allowance() or (2, 1))[0]
    if cost(base) > 30:
        # a Gift the sheet didn't mark: the scores only add up to 30 points with one (or two) more
        from itertools import combinations
        fits = []
        for k in (1, 2):
            if len(gifted) + k > allow:
                break
            for extra in combinations([a for a in R.ABILITIES if a not in gifted], k):
                trial = dict(base)
                for a in extra:
                    trial[a] -= 2
                if cost(trial) == 30:
                    fits.append(extra)
            if fits:
                break
        if len(fits) == 1:
            for a in fits[0]:
                base[a] -= 2
                gifted.append(a)
                notes.append(f"Starting {a} {st[a][0]} only adds up with a Gift: read as including the "
                             f"{a} Gift (not marked on the sheet).")
    gift_of = {v: k for k, v in R.ABILITY_GIFTS.items()}
    p.b.gifts = [gift_of[a] for a in R.ABILITIES if a in gifted and a in gift_of]
    p.b.base.update({a: min(max(v, 8), 18) for a, v in base.items()})
    used = cost(base)
    if used > 30 or any(not 8 <= v <= 18 for v in base.values()):
        notes.append("Starting stats " + ", ".join(f"{a} {st[a][0]}" + (" (Gift)" if st[a][1] else "")
                                                   for a in R.ABILITIES) +
                     f" don't make a 30-point buy for this race ({used if used < 99 else 'out of range'}): check them.")
    return st


def _sheet_extras(data, rows, b, notes, tab=""):
    """Read what else a Compendium sheet gives (Build Compendium Revamped layout, and the older one): starting stats
    and Gifts, minor Gifts, skill ranks, the sheet's own HP / AB / AC and the builder's notes. Returns the notes
    text for the build."""
    p = R.Planner(data, b)
    st = _start_stats(p, rows, notes, tab)
    out = []
    # minor Gifts written under the stats: "Hide/MS Gift", "Gift for Spot"
    for r, row in enumerate(rows[:24]):
        for c, x in enumerate(row):
            t = str(x).strip().lower()
            named = next((g["name"] for g in data.gifts.get("gifts", []) if g["name"].lower() == t), None)
            if named:                                          # the Gift's own name (Build Buddy's sheets)
                if named not in b.gifts:
                    b.gifts.append(named)
            elif "gift" in t and len(t) < 30 and t not in ("gift", "gifts"):
                for pat, gift in MINOR_GIFTS:
                    if re.search(pat, t) and gift not in b.gifts:
                        b.gifts.append(gift)
                        break
    # skills: the column headed "Skillpoints: N" (or "Skills"), label | points below it
    points = {}
    for r, row in enumerate(rows[:8]):
        for c, x in enumerate(row):
            t = str(x).strip().lower()
            if t.startswith("skillpoints") or t == "skills":
                # the heading can sit a column to the side of the skills (Divine 2h WM, 2026-12-19): none under it, look there
                known = lambda k: sum(1 for r2 in range(r + 1, min(r + 30, len(rows)))
                                      if re.fullmatch(r"\d{1,2}", _cell(rows, r2, k + 1)) and _cell(rows, r2, k)
                                      and _skill_names(data, _cell(rows, r2, k))[0])
                if not known(c):
                    c = next((k for k in (c + 1, c - 1) if k >= 0 and known(k) >= 3), c)
                for r2 in range(r + 1, min(r + 30, len(rows))):
                    label, ranks = _cell(rows, r2, c), _cell(rows, r2, c + 1)
                    if not label or not re.fullmatch(r"\d{1,2}", ranks):
                        if label.lower().startswith(("hitpoints", "honest", "base saves", "saves")):
                            break
                        continue
                    if re.fullmatch(r"fort(itude)?|ref(lex)?|will", label.strip(), re.I):
                        break                              # the saves, under the skills
                    if label.strip().lower() in ABILITY_WORDS:
                        continue                           # the final stats, under the skills
                    cross = re.search(r"\(\s*cc\s*\)", label, re.I)   # "Tumble (cc)": cross-class
                    names, choice = _skill_names(data, re.sub(r"\s*\([^)]*\)\s*$", "", label))
                    # 16 is the most ranks a cross-class skill can have, so "Tumble (cc) 15" is ranks, "32" points
                    if cross and names and int(ranks) <= R.SKILL_CAP_CROSS and \
                            not p.is_class_skill(data.skill_by_name[names[0]]["id"]):
                        ranks = str(2 * int(ranks))
                    if not names:
                        if not re.match(r"leftover|remain|extra|whatever|skill \d", label, re.I):
                            notes.append(f"Skill '{label}' ({ranks}) not recognised.")
                        continue
                    if choice:
                        names = names[:1]
                        notes.append(f"Skill '{label}' ({ranks}): the builder's choice; put in {names[0]}.")
                    for s in names:            # "Hide/MS 64": the points of both, shared
                        points[s] = points.get(s, 0) + int(ranks) // len(names)
                break
    # the sheets count skill points: a cross-class skill's rank costs 2
    for s, pts in points.items():
        sid = data.skill_by_name[s]["id"]
        ranks = pts if p.is_class_skill(sid) else pts // 2
        reach = p.reachable_ranks(sid, p.last_level()) if p.last_level() else ranks
        if ranks > reach:
            notes.append(f"Skill {s}: the sheet's {pts} points come to more ranks than the levels allow; set to {reach}.")
            ranks = reach
        if ranks:
            b.skills[s] = ranks
    # the sheet's own numbers, to compare with the Numbers tab
    nums = {}
    for r, row in enumerate(rows[:30]):
        for c, x in enumerate(row):
            t = str(x).strip()
            m = re.match(r"hit\s*points?\s*:?\s*(\d+)$", t, re.I)
            if m:
                nums["HP"] = m.group(1)
            elif t in ("AB", "AC") and re.fullmatch(r"\d+", _cell(rows, r, c + 1)) and t not in nums:
                nums[t] = _cell(rows, r, c + 1)
    if nums:
        how = next((str(x).strip() for row in rows[:2] for x in row if str(x).strip().startswith("AB/AC/HP")), "")
        out.append("The sheet's numbers: " + ", ".join(f"{k} {nums[k]}" for k in ("HP", "AB", "AC") if k in nums) +
                   (f"\n({how})" if how else ""))
    # the builders' own long notes ("Honest Assessment"): only the cleaned-up copies in data/builds/top_rated_notes.json
    # are shown (the user, 2026-12-16: helpful for new players, but not as written). A note that isn't in the file
    # (another sheet, or one the builder has rewritten since) is left out.
    clean = builder_notes(rows)
    if clean:
        out.append("The builder's notes:\n" + "\n\n".join(clean))
    return "\n\n".join(out)


_CLEAN_NOTES = None
_SWEARING = re.compile(r"\b\w*(?:fuck|shit|bitch|cunt|retard|pussy|asshole)\w*", re.I)


def note_key(text):
    """What a builder's note is filed under in data/builds/top_rated_notes.json."""
    import hashlib
    return hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:12]


def without_raw_notes(rows):
    """A sheet's rows, fit to save and share: a long note that has a cleaned-up copy is
    saved as a pointer to it, "[builder's note 0123456789ab]", and swearing anywhere else as "***"."""
    builder_notes([])                                       # reads the file, the first time
    def cell(x):
        if not isinstance(x, str):
            return x
        if len(x.strip()) >= 60 and _CLEAN_NOTES.get(note_key(x)):
            return f"[builder's note {note_key(x)}]"
        return _SWEARING.sub("***", x)
    return [[cell(x) for x in row] for row in rows]


def builder_notes(rows):
    """The cleaned-up builder's notes for a sheet's rows, in sheet order (see data/builds/top_rated_notes.json)."""
    global _CLEAN_NOTES
    import json
    import os
    if _CLEAN_NOTES is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "builds", "top_rated_notes.json")
        try:
            with open(path, encoding="utf-8") as f:
                _CLEAN_NOTES = json.load(f).get("notes", {})
        except (OSError, ValueError):
            _CLEAN_NOTES = {}
    found = []
    for row in rows:
        for x in row:
            t = str(x).strip()
            kept = re.fullmatch(r"\[builder's note ([0-9a-f]{12})\]", t)
            if len(t) < 60 and not kept:
                continue
            note = _CLEAN_NOTES.get(kept.group(1) if kept else note_key(t))
            if note and note not in found:
                found.append(note)
    return found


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
    """[(tab name, rows)] of an Excel .xlsx file, by its path or opened (Google Sheets: File > Download > Microsoft Excel), read with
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
        if sum(x.file_size for x in z.infolist()) > 200_000_000:
            raise ValueError("it's far too big to be a build")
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


def tabs_from_file(path, raw=None):
    """[(tab name, rows)] of a spreadsheet file: .xlsx, or .csv / .tsv / .txt text. Raises ValueError. raw: the file's
    bytes, when there's no file here to open (the phone)."""
    import io
    import os
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        return tabs_from_xlsx(path if raw is None else io.BytesIO(raw))
    if ext in (".xls", ".ods", ".numbers"):
        raise ValueError("save it as .xlsx or .csv first (in Excel or Google Sheets: Download / Save as)")
    if raw is None:
        with open(path, "rb") as f:
            raw = f.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return [(os.path.splitext(os.path.basename(path))[0], rows_from_text(text))]


# ------------------------------------------------------------ Build Buddy's own spreadsheets (sheetexport.py)
DATA_TAB, DATA_MARK = "Build Buddy data", "BUILD BUDDY DATA 1"
EXPORT_COLUMNS = (1, 2, 3, 4, 5, 7, 8, 12, 13, 14)      # what the importer reads on the first tab


def fingerprint(rows):
    """Changes when someone edits a cell of the first tab that the importer reads."""
    import hashlib
    seen = [[_cell(rows, r, c) for c in EXPORT_COLUMNS] for r in range(len(rows))]
    while seen and not any(seen[-1]):
        seen.pop()
    return hashlib.sha1(json.dumps(seen).encode("utf-8")).hexdigest()


def pack_build(build):
    """The build as short pieces of text for a sheet's cells."""
    import base64
    import zlib
    raw = base64.b64encode(zlib.compress(json.dumps(build.to_json(), ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")
    return [":" + raw[i:i + 8000] for i in range(0, len(raw), 8000)]


def from_export(data, tabs):
    """(the build, notes, was it edited) from a spreadsheet Build Buddy made, or None when it isn't one. The hidden tab has
    the whole build. When the first tab has been changed since, its levels, feats, skills and stats count, and the rest
    (gear, buffs, deity...) still comes from the hidden tab."""
    import base64
    import binascii
    import zlib
    hidden = next((rows for name, rows in tabs if _cell(rows, 1, 0) == DATA_MARK), None)
    first = next((rows for name, rows in tabs if name == "Build" and level_rows(data, rows)), None)
    if not hidden or not first:
        return None
    try:
        raw = base64.b64decode("".join(_cell(hidden, r, 0)[1:] for r in range(3, len(hidden))), validate=True)
        text = zlib.decompressobj().decompress(raw, 5_000_000)
        kept = R.Build.from_json(json.loads(text.decode("utf-8")))
        R.Planner(data, kept).problems()                       # it reads as a build
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, binascii.Error, zlib.error):
        return None                                            # damaged: read it like any other sheet
    if _cell(hidden, 2, 0) == "#" + fingerprint(first):
        return kept, [], False
    label = R.Planner(data, kept).race_label() if kept.race is not None else None
    same_race = bool(label) and label.lower() in _cell(first, 1, 1).lower()
    b, notes = from_rows(data, first, sheet_title(first, kept.name), race=kept.race if same_race else None)
    for x in ("alignment", "deity", "domains", "school", "status", "gear", "gear_sets", "buffs", "spells_known"):
        setattr(b, x, getattr(kept, x))
    b.overrides = dict(kept.overrides, **b.overrides)
    b.notes = "\n\n".join(x for x in (kept.notes, "Import notes:\n" + "\n".join(notes) if notes else "") if x)
    return b, notes, True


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
            c = re.sub(r'^[^A-Za-z0-9(]+', "", str(c).strip())          # a stray '"" |' before the title
            if re.search(r"[A-Za-z]{3}", c) and len(c) <= 80 and not c.startswith(("AB/AC/HP", "(I.E.", "Skillpoints")) \
                    and c.lower().rstrip(":") not in ("class", "classes", "feats", "attributes", "starting stats", "skills", "level"):
                return c
    return fallback
