"""Build Buddy makes a build (a rough first version, 2026-12-26: Rogue, Warlock and Fighter).

    make(data, "Rogue", "dual", ...) -> [Made, best first]

Like goals.py, nothing here is a list of good builds. It tries legal builds and scores them:
  - what can be measured is measured with the Numbers tab's own maths, in the same plain gear for every build: damage a
    round against typical ACs, how long you last against a typical attacker, saves, Discipline;
  - what the maths can't see (Epic Dodge, Blind-Fight, a Warlock's spell feats...) counts by how often the saved compendium
    builds with that class pick it. So a made build leans on what good builders do, and can't find an unmeasured trick
    nobody has used.
Every build is checked with the Problems tab's rules: errors are never allowed.

The weights below are judgement calls, to be tuned with what experienced builders say about the results.
Headless. No window uses it yet.
"""
import collections
import itertools
import math
import os
import re
from concurrent.futures import ProcessPoolExecutor

import bb_numbers as N
import compendiums as C
import damage as DM
import gear as G
import goals as GO
import importer as I
import rules as R

MAIN = {"Rogue": ("dual", "twohand", "ranged"), "Warlock": ("blast",), "Fighter": ("twohand", "shield")}
STYLES = {"dual": "two weapons", "twohand": "a two-handed weapon", "shield": "a weapon and shield", "ranged": "a bow or crossbow",
          "blast": "Eldritch Blast"}
MAIN_LEVELS = 16                       # "mostly" that class: at least this many levels
# the first of each is used unless another is asked for (Falchion and Scimitar did best on a Weapon Master, 2026-12-26)
WEAPONS = {"dual": (("Short Sword", "Short Sword"), ("Dagger", "Dagger"), ("Kukri", "Kukri")),
           "twohand": (("Falchion", None), ("Greatsword", None), ("Halberd", None), ("Scythe", None)),
           "shield": (("Scimitar", "Tower Shield"), ("Longsword", "Tower Shield"), ("Battleaxe", "Tower Shield")),
           "ranged": (("Light Crossbow", None), ("Longbow", None), ("Shortbow", None)), "blast": ((None, None),)}
PACTS = ("Abyssal", "Unseelie Fey", "Night Hag", "Infernal", "Fathomless", "Star", "Undying")
MAIN_ABILITY = {"dual": ("Dex",), "twohand": ("Str",), "shield": ("Str",), "ranged": ("Dex",), "blast": ("Cha", "Dex")}
GEAR_MAIN, GEAR_REST = 12, 4             # gear and buffs cap the abilities a build lives on (and Con); the rest get a little
# the same for every build: ordinary good items and buffs anyone can get from wands and potions
BUFFS = ["Haste", "Mage Armor", "Barkskin (wand, +4)"]
OWN_BUFFS = ("Divine Shield", "Divine Might", "Barbarian Rage")
ENEMY_AC = (45, 52)                    # the compendium's own builds: about 45 to 60 with everything on
ENEMY_AB = (50, 45, 40, 35, 50)        # a fighter's attacks with Haste
TOUCH_AC = (38, 48)
SAVE_DC, SAVE_GEAR = 38, 8             # +8: universal saves from gear, Spellcraft and buffs
W_PRIOR, W_PARTNER, W_SAVES, W_SKILL = 0.10, 0.10, 0.35, 0.50
W_AC = 0.006                           # a little for every AC, also where the attacker above hits nearly always anyway
W_CLASS = 0.04                         # each extra class has to earn its place
DISCIPLINE = 55                       # enough against Knockdown for most builds
SNEAKS = 0.5                           # the share of attacks that are sneak attacks
SPLITS = (3, 4, 5, 6, 7, 8, 10, 12, 14)


class Made:
    """A made build: .build (with the measuring gear off), .score, .numbers, .classes ("Rogue 25 / Fighter 5")."""

    def __init__(self, build, score, numbers, classes, style, likes):
        self.build, self.score, self.numbers, self.classes, self.style, self.likes = build, score, numbers, classes, style, likes


# ---------------------------------------------------------------- what good builders do
class Habits:
    """How often the compendium's builds with a class pick each feat, partner class and skill."""

    def __init__(self, data, leave_out=()):
        self.builds = []
        for key, weight in (("top", 1.0), ("other", 0.4)):
            for label, rows, _ in C.load(key, data):
                if C.outdated(label) or label in leave_out:
                    continue
                b, _notes = I.from_rows(data, rows)
                cl = collections.Counter(data.classes[x["class"]]["name"] for x in b.levels if x["class"] is not None)
                feats = {data.feat_name(f) for x in b.levels for f in x["feats"].values()}
                self.builds.append((label, weight, b, cl, feats, style_of(cl, feats)))

    def near(self, main, style, pact=None):
        """[(weight, build, classes, feats)]: the same class counts most, then the same way of fighting (and a Warlock's pact)."""
        out = []
        for _, w, b, cl, feats, st in self.builds:
            like = (1.0 if cl.get(main, 0) >= 13 else 0.4 if cl.get(main, 0) >= 5 else 0) * (1.0 if st == style else 0.35)
            if like == 0 and st == style:
                like = 0.12
            if pact and f"Pact ({pact})" not in feats:
                like *= 0.3
            if like:
                out.append((w * like, b, cl, feats))
        return out

    def feats(self, main, style, pact=None):
        got, all_w = collections.Counter(), 0
        for w, _, _, feats in self.near(main, style, pact):
            all_w += w
            for f in feats:
                if not pact or "Pact (" not in f or f"Pact ({pact})" in f:           # one pact, not two
                    got[f] += w
        return {f: v / all_w for f, v in got.items()} if all_w else {}

    def levels(self, main, style):
        """{feat: the level those builds take it at, on average}"""
        got = collections.defaultdict(list)
        for w, b, _, _ in self.near(main, style):
            for i, x in enumerate(b.levels, 1):
                for f in x["feats"].values():
                    got[f].append((w, i))
        return {f: sum(w * i for w, i in v) / sum(w for w, _ in v) for f, v in got.items()}

    def partners(self, main, style):
        got, all_w = collections.Counter(), 0
        for w, _, cl, _ in self.near(main, style):
            if cl.get(main, 0) >= 13:
                all_w += w
                for c in cl:
                    got[c] += w
        return {c: v / all_w for c, v in got.items()} if all_w else {}

    def skills(self, main):
        got, all_w = collections.Counter(), 0
        for _, w, b, cl, _, _ in self.builds:
            if cl.get(main, 0) >= 10 and b.skills:
                all_w += w
                for s, v in b.skills.items():
                    got[s] += w * v
        return {s: v / all_w for s, v in got.items()} if all_w else {}


def style_of(classes, feats):
    if classes.get("Warlock", 0) >= 13:
        return "blast"
    if any("Two-Weapon Fighting" in f for f in feats):
        return "dual"
    if any("(Missile)" in f or f in ("Rapid Reload", "Rapid Shot") for f in feats):
        return "ranged"
    if any("(Two-Handed)" in f or "(Polearm)" in f for f in feats):
        return "twohand"
    return "shield"


# ---------------------------------------------------------------- scoring
class Judge:
    def __init__(self, data, habits, main, style, weapon=None, pact=None):
        self.d, self.main, self.style = data, main, style
        self.weapon = weapon or WEAPONS[style][0]
        self.pact = pact
        self.likes = habits.feats(main, style, pact)
        self.usual = habits.levels(main, style)
        self.partners = habits.partners(main, style)
        self.skill_likes = habits.skills(main)
        self.group = None
        self.seen = {}

    def dress(self, b, armour=0):
        """Puts on the measuring gear and buffs."""
        main, off = self.weapon
        b.gear = {"Armour": {"name": "", "base": armour, "text": "Armor Bonus: +3 (AC Armor Modifier)"}}
        if main:
            b.gear["Main hand"] = {"name": "", "base": main, "text": "Enhancement Bonus: +4\nKeen"}
        if off:
            b.gear["Off hand"] = {"name": "", "base": off, "text": "Armor Bonus: +3 (AC Shield Modifier)" if "Shield" in off
                                  else "Enhancement Bonus: +4\nKeen"}
        b.buffs = {"active": list(BUFFS), "potions": {a: GEAR_MAIN if a == "Con" or a in MAIN_ABILITY[self.style] else GEAR_REST
                                                               for a in R.ABILITIES}}
        return b

    def measure(self, b):
        """The numbers a build is judged by. b must be dressed."""
        p = R.Planner(self.d, b)
        with p.still():
            owned = {self.d.feat_name(f) for f in p.owned_at(30)}
            own = [x for x in OWN_BUFFS if x in owned]
            b.buffs["active"] = BUFFS + own
            n = N.Buffed(p, 30)
            out = {"HP": n.hp()[0], "AC": n.ac()[0], "saves": {s[0][0]: s[1] for s in n.saves()}, "BAB": p.bab(30),
                   "Discipline": n.skill("Discipline")[0], "owned": owned, "mods": dict(n.mods)}
            for k, v in n.spell_save_bonus()[0].items():
                out["saves"][k[0]] += v
            if self.style == "blast":
                out.update(blast(n))
            else:
                out.update(self.melee(b, n))
        return out

    def melee(self, b, n):
        always, sneak = {}, {}
        ab = 0
        for key, slot, double in DM.slots(n):
            wa = n.weapon_attack(slot, double_offhand=double)
            if not wa:
                continue
            ab = ab or wa["ab"]
            lines = list(zip(list(wa["extra"]) + list(wa["notes"]), N.damage_lines(list(wa["extra"]) + list(wa["notes"]))))
            always[key] = [d[1] for x, d in lines if d and DM.always(x, d[1])]
            sneak[key] = always[key] + [d[1] for x, d in lines if d and d[1].startswith("sneak attack")]
        was = b.overrides.get("damage_picks")
        got = []
        for picks in (always, sneak):
            b.overrides["damage_picks"] = picks
            got.append(sum(DM.per_round(b, n, ac).total for ac in ENEMY_AC) / len(ENEMY_AC))
        if was is None:
            b.overrides.pop("damage_picks", None)
        else:
            b.overrides["damage_picks"] = was
        return {"AB": ab, "plain": got[0], "sneak": got[1], "damage": got[0] * (1 - SNEAKS) + got[1] * SNEAKS}

    def score(self, b, detail=False):
        m = self.measure(b)
        hit = sum(min(.95, max(.05, (21 + ab - m["AC"]) / 20)) for ab in ENEMY_AB) / len(ENEMY_AB)
        last = m["HP"] / hit
        fails = [min(.95, max(.05, (SAVE_DC - m["saves"][k] - SAVE_GEAR - 1) / 20)) for k in "FRW"]
        picked = {self.d.feat_name(f) for x in b.levels for f in x["feats"].values()}
        cl = {self.d.classes[x["class"]]["name"] for x in b.levels if x["class"] is not None}
        s = math.log(max(1, m["damage"])) + 0.8 * math.log(last)
        s -= W_SAVES * (fails[0] + 0.6 * fails[1] + fails[2])
        s += W_SKILL * min(1.0, m["Discipline"] / DISCIPLINE)
        s += W_PRIOR * sum(self.likes.get(f, 0) for f in picked)
        s += W_PARTNER * sum(self.partners.get(c, 0) for c in cl if c != self.main)
        s += W_AC * m["AC"] - W_CLASS * (len(cl) - 1)
        if self.style == "blast":
            s += 0.03 * m["mods"]["Cha"]                    # the Pact's spells: their DC
        return (s, m) if detail else s


def blast(n):
    """A Warlock's Eldritch Blast, one a round, from the same line the Numbers tab shows."""
    line = next((t for w, t in n.warlock_lines() if w == "Eldritch Blast"), "")
    m = re.match(r"(\d+)d6(?: \+ (\d+))?.*?touch \+(\d+)", line)
    if not m:
        return {"AB": 0, "damage": 1}
    dice, more, ab = int(m.group(1)), int(m.group(2) or 0), int(m.group(3))
    hit = sum(min(.95, max(.05, (21 + ab - ac) / 20)) for ac in TOUCH_AC) / len(TOUCH_AC)
    return {"AB": ab, "damage": hit * (3.5 * dice + more), "dice": dice}


# ---------------------------------------------------------------- making a legal build
def errors(data, b):
    return [x for x in R.Planner(data, b).problems() if x.kind == "error"]


def set_alignment(data, b):
    """An alignment that the race and all the classes allow; False when there is none (a Paladin Warlock, say)."""
    b.alignment = None
    base = len(errors(data, b))
    for al in ("TN", "NG", "CG", "LN", "CN", "LG", "NE", "CE", "LE"):
        b.alignment = al
        if len(errors(data, b)) <= base:
            return True
    b.alignment = None
    return False


class Maker:
    def __init__(self, data, judge, progress=None):
        self.d, self.j, self.progress = data, judge, progress or (lambda t: None)
        self.main = data.class_by_name[judge.main]["id"]
        self.tries = 0
        skip = re.compile(r"\(Half-Orc\)|\(Deprecated\)|^Weapon Proficiency|^Player ")
        # feats worth trying: ones good builders pick, and weapon feats for the weapon in hand
        weapon = G.weapons().get(judge.weapon[0]) if judge.weapon[0] else None
        groups = {g for w in G.weapons().values() for g in w["groups"]} - set(weapon["groups"] if weapon else ())
        other = lambda name: any(name.endswith(f"({g})") for g in groups)
        self.pool = [f["id"] for f in data.feats.values() if f["name"] not in R.ARELITH_REMOVED and f["id"] not in data.stand_in
                     and not skip.search(f["name"]) and not other(f["name"]) and
                     (judge.likes.get(f["name"], 0) >= 0.02 and not f["name"].startswith("Weapon of Choice") or
                      f["name"].lower() == f"weapon of choice ({judge.weapon[0]})".lower())]

    # ---- classes
    def orders(self, split):
        """Ways to spread the levels: [[class id] * 30]. split: [(class id, levels)], the main class first."""
        (m, mn), rest = split[0], split[1:]
        if not rest:
            return [[m] * 30]
        out = []
        for a in (3, 5, 7, 8, 10, 12, 13, 14, 15, 16, 17, 18, 20):
            for perm in itertools.permutations(rest):
                if a > mn:
                    continue
                seq = [m] * a
                for c, k in perm:
                    seq += [c] * k
                out.append((seq + [m] * (mn - a))[:30])
                if len(perm) == 2:                          # the last class after a few more levels of the main one
                    for gap in (3, 6):
                        if a + gap <= mn:
                            out.append([m] * a + [perm[0][0]] * perm[0][1] + [m] * gap + [perm[1][0]] * perm[1][1] +
                                       [m] * (mn - a - gap))
                elif perm[0][1] >= 6:                       # one class in two parts
                    c, k = perm[0]
                    if a + 6 <= mn:
                        out.append([m] * a + [c] * 3 + [m] * 6 + [c] * (k - 3) + [m] * (mn - a - 6))
        return [list(x) for x in dict.fromkeys(tuple(x) for x in out if len(x) == 30)]

    def blank(self, order, stats):
        b = R.Build()
        race, base, gifts, incs = stats
        b.race = self.d.race_by_name[race]["id"]
        b.base, b.gifts = dict(base), list(gifts)
        for i, c in enumerate(order):
            b.levels[i] = {"class": c, "increase": incs.get(i + 1), "feats": {}}
        set_alignment(self.d, b)
        return self.j.dress(b)

    def set_skills(self, b):
        """Ranks by what good builders with the main class take, as far as the points go. What classes and feats need first."""
        b.skills = {}
        p = R.Planner(self.d, b)
        left = p.skill_points_total()
        need = {}
        for c in p.classes_up_to(30):
            k = self.d.classes[c]
            for sk, v in [(self.d.skills[int(r["a"])]["name"], int(r["b"] or 0)) for r in k.get("requires", []) if r.get("type") == "SKILL"
                          ] + ([("Hide", 10), ("Move Silently", 8), ("Tumble", 5)] if k["name"] == "Shadowdancer" else []):
                need[sk] = max(need.get(sk, 0), v)
        want = dict(self.j.skill_likes)
        want["Discipline"] = max(want.get("Discipline", 0), 33)
        for s, v in need.items():                          # first what a class asks for
            sk = self.d.skill_by_name[s]
            cost = 1 if p.is_class_skill(sk["id"]) else 2
            if want.get(s, 0) < 6 or cost == 2:
                b.skills[s] = v
                left -= v * cost
        for s in sorted(want, key=lambda s: (s not in need, s != "Discipline", -want[s])):
            sk = self.d.skill_by_name.get(s)
            if not sk or want[s] < 6 or s in b.skills:
                continue
            own = p.is_class_skill(sk["id"])
            if not own and s not in ("Discipline", "Tumble"):      # Tumble: 1 AC for every 5 ranks
                continue
            top = min(p.reachable_ranks(sk["id"], 30), 30 if s == "Tumble" else 33 if own else 16)
            ranks = min(top, left // (1 if own else 2))
            if s == "Tumble":
                ranks -= ranks % 5
            if ranks >= 5:
                b.skills[s] = ranks
                left -= ranks * (1 if own else 2)

    # ---- feats
    def chain(self, fid, have, depth=0):
        """[the feats it needs first, then it], picking the ones good builders like; None if it's too long."""
        if depth > 4:
            return None
        if self.d.feat_name(fid) == "Epic Pacted Warlock":         # comes with any Epic Pact
            fid = self.d.feat_by_name[f"Epic Pact ({self.j.pact})"]["id"]
            if fid in have:
                return []
        out = []
        req = R.feat_requires(self.d, self.d.feats[fid])
        needs = [[self.d.stand_in.get(x, x)] for x in req.get("feats", [])]
        anyf = [self.d.stand_in.get(x, x) for x in req.get("any_feat", [])]
        if anyf:
            needs.append(sorted(anyf, key=lambda x: -self.j.likes.get(self.d.feat_name(x), 0)))
        for options in needs:
            if any(x in have or x in out for x in options):
                continue
            sub = None
            for x in options[:2]:
                if x in self.d.feats:
                    sub = self.chain(x, have | set(out), depth + 1)
                    if sub is not None:
                        break
            if sub is None:
                return None
            out += [y for y in sub if y not in out]
        return out + [fid]

    def put(self, b, fid):
        """The feat in the best empty slot it fits (a bonus slot first, epic slots last), or after moving one other pick out
        of the way. True if it's in."""
        p = R.Planner(self.d, b)
        with p.still():
            slots = [(lv, k, kind, cid) for lv in range(1, 31) for k, kind, cid in p.slots_at(lv)]
            fits = [s for s in slots if p.slot_allows(s[2], s[3], fid, s[0])[0]
                    and not [w for w in p.check_feat(fid, s[0], p.owned_for_pick(s[0], s[1])) if not w.startswith("~")]]
        empty = [s for s in fits if s[1] not in b.levels[s[0] - 1]["feats"]]
        epic = self.d.feats[fid].get("epic") or (R.feat_requires(self.d, self.d.feats[fid]).get("epic"))
        empty.sort(key=lambda s: (s[2] != "bonus", s[0] >= 21 and not epic, s[0]))
        for lv, k, _, _ in empty:
            b.levels[lv - 1]["feats"][k] = fid
            if not self.broken(b):
                return True
            del b.levels[lv - 1]["feats"][k]
        free = [s for s in slots if s[1] not in b.levels[s[0] - 1]["feats"]]
        for lv, k, _, _ in fits:
            old = b.levels[lv - 1]["feats"].get(k)
            if old is None or old in self.keep:
                continue
            for lv2, k2, kind2, cid2 in free:
                if not p.slot_allows(kind2, cid2, old, lv2)[0]:
                    continue
                b.levels[lv - 1]["feats"][k] = fid
                b.levels[lv2 - 1]["feats"][k2] = old
                if not self.broken(b):
                    return True
                b.levels[lv - 1]["feats"][k] = old
                del b.levels[lv2 - 1]["feats"][k2]
        return False

    def broken(self, b):
        self.tries += 1
        return any(x.text not in self.allowed for x in errors(self.d, b))

    def place(self, b, chain):
        """A copy with all of the chain in, or None."""
        c = GO.clone(b)
        for f in chain:
            if not self.put(c, f):
                return None
        return c

    def class_feats(self, cid):
        """([feats the class needs], [feats of which it needs one]), from its table."""
        got = {"FEAT": [], "FEATOR": []}
        for r in self.d.classes[cid].get("requires", []):
            if r.get("type") in got and str(r.get("a")).isdigit():
                f = self.d.stand_in.get(int(r["a"]), int(r["a"]))
                if f in self.d.feats and f not in got[r["type"]]:
                    got[r["type"]].append(f)
        if self.d.classes[cid]["name"] == "Shadowdancer":
            got["FEAT"] += [self.d.feat_by_name[f]["id"] for f in ("Dodge", "Mobility")]
        return got["FEAT"], got["FEATOR"]

    def entry(self, b):
        """The feats and paths the classes ask for. False when they can't be had."""
        self.keep, self.allowed = set(), set()
        for _ in range(12):
            bad = errors(self.d, b)
            if not bad:
                return True
            self.allowed = {x.text for x in bad}
            x = min(bad, key=lambda e: ("must pick its path" not in e.text, e.level))
            before = len(bad)
            fixed = None
            if "must pick its path" in x.text:
                p = R.Planner(self.d, b)
                ids = [f for t in p.PATH_TOKENS for f in p.token_paths(t)]
                for f in sorted(ids, key=lambda f: -self.j.likes.get(self.d.feat_name(f), 0)):
                    c = GO.clone(b)
                    c.levels[x.level - 1]["feats"]["bonus"] = f
                    if len(errors(self.d, c)) < before:
                        s = self.j.score(c)
                        if fixed is None or s > fixed[0]:
                            fixed = (s, c, [f])
            elif x.where == "class":
                have = R.Planner(self.d, b).owned_at(30)
                needs, one = self.class_feats(b.levels[x.level - 1]["class"])
                needs = [f for f in needs if f not in have]
                one = [] if any(f in have for f in one) else sorted(one, key=lambda f: -self.j.likes.get(self.d.feat_name(f), 0))[:4]
                for last in ([[f] for f in one] or [[]]):
                    chain = []
                    for f in needs + last:
                        chain += [y for y in (self.chain(f, have | set(chain)) or []) if y not in chain]
                    c = self.place(b, chain) if chain else None
                    if c and len(errors(self.d, c)) < before:
                        s = self.j.score(c)                # the Weapon Focus that suits the weapon wins
                        if fixed is None or s > fixed[0]:
                            fixed = (s, c, chain)
            if not fixed:
                return False
            b.levels = fixed[1].levels
            self.keep |= set(fixed[2])
        return False

    def fill(self, b):
        """Fills the empty feat slots, each time with what adds most for each slot it takes."""
        self.allowed = set()
        now = self.j.score(b)
        gains, stale = {}, 0
        while True:
            p = R.Planner(self.d, b)
            free = sum(1 for lv in range(1, 31) for k, _, _ in p.slots_at(lv) if k not in b.levels[lv - 1]["feats"])
            if not free:
                break
            owned = p.owned_at(30)
            if stale % 4 == 0:                             # the gains change slowly: work them all out now and then
                gains = {}
            for f in self.pool:
                if f in owned:
                    gains.pop(f, None)
                elif f not in gains:
                    chain = self.chain(f, set(owned))
                    if chain and len(chain) <= min(free, 5):
                        c = GO.clone(b)
                        c.levels[29]["feats"].update({f"try{i}": x for i, x in enumerate(chain)})
                        gains[f] = ((self.j.score(c) - now) / len(chain), chain)
            done = False
            for f, (g, chain) in sorted(gains.items(), key=lambda x: -x[1][0]):
                if g <= 0.0005:
                    break
                chain = self.chain(f, set(owned))
                c = self.place(b, chain) if chain and len(chain) <= free else None
                del gains[f]
                if c:
                    s = self.j.score(c)
                    if s > now:
                        b.levels, now, done = c.levels, s, True
                        break
            stale += 1
            if not done:
                if stale % 4 == 1:
                    break
                stale = 0
        for lv in range(1, 31):                            # slots nothing above fitted: the best single feat that does
            for k, kind, cid in R.Planner(self.d, b).slots_at(lv):
                if k in b.levels[lv - 1]["feats"]:
                    continue
                p = R.Planner(self.d, b)
                owned, best = p.owned_at(30), None
                for f in self.pool:
                    if f in owned or not p.slot_allows(kind, cid, f, lv)[0]:
                        continue
                    b.levels[lv - 1]["feats"][k] = f
                    s = self.j.score(b)
                    if (best is None or s > best[0]) and not self.broken(b):
                        best = (s, f)
                    del b.levels[lv - 1]["feats"][k]
                if best:
                    now, b.levels[lv - 1]["feats"][k] = best
        return now

    def tidy(self, b):
        """The same feats, in an order nearer to when good builders take them: what matters early comes early."""
        self.allowed = set()
        off = lambda f, lv: abs(lv - self.j.usual.get(f, lv))
        better = True
        while better:
            better = False
            at = [(lv, k) for lv in range(1, 31) for k in b.levels[lv - 1]["feats"]]
            pairs = []
            for (l1, k1), (l2, k2) in itertools.combinations(at, 2):
                f1, f2 = b.levels[l1 - 1]["feats"][k1], b.levels[l2 - 1]["feats"][k2]
                gain = off(f1, l1) + off(f2, l2) - off(f1, l2) - off(f2, l1)
                if l1 != l2 and gain > 1.5:
                    pairs.append((gain, l1, k1, l2, k2, f1, f2))
            for _, l1, k1, l2, k2, f1, f2 in sorted(pairs, key=lambda x: -x[0]):
                b.levels[l1 - 1]["feats"][k1], b.levels[l2 - 1]["feats"][k2] = f2, f1
                if not self.broken(b):
                    better = True
                    break
                b.levels[l1 - 1]["feats"][k1], b.levels[l2 - 1]["feats"][k2] = f1, f2

    def missed(self, b, now, bare, count=4):
        """Feats that would add much but found no room (Precision Blast after an Epic Pact): each gets its place first and
        the rest is filled around it. bare: the build with only what its classes ask for."""
        owned = set(R.Planner(self.d, b).owned_at(30))
        want = []
        for f in self.pool:
            chain = None if f in owned else self.chain(f, owned)
            if chain:
                c = GO.clone(b)
                c.levels[29]["feats"].update({f"try{i}": x for i, x in enumerate(chain)})
                want.append((self.j.score(c) - now, f))
        for gain, f in sorted(want, reverse=True)[:count]:
            if gain < 0.05:
                break
            start = GO.clone(bare)
            start.gear = b.gear
            self.allowed = set()
            c = self.place(start, self.chain(f, set(R.Planner(self.d, start).owned_at(30))) or [f])
            if c:
                s = self.fill(c)
                if s > now + 1e-6:
                    b.levels, now = c.levels, s
        return now

    # ---- small changes
    def swaps(self, b, now):
        """One pass over the picks: each one swapped for the best other feat for that slot."""
        for lv in range(30, 0, -1):
            for k in list(b.levels[lv - 1]["feats"]):
                was = b.levels[lv - 1]["feats"][k]
                if was in self.keep:
                    continue
                del b.levels[lv - 1]["feats"][k]
                if self.broken(b):                          # something else needs it
                    b.levels[lv - 1]["feats"][k] = was
                    continue
                p = R.Planner(self.d, b)
                with p.still():
                    owned = p.owned_at(30)
                    kind, cid = next((kd, c) for key, kd, c in p.slots_at(lv) if key == k)
                    ids = [f for f in self.pool if f not in owned and p.slot_allows(kind, cid, f, lv)[0] and
                           not [w for w in p.check_feat(f, lv, p.owned_for_pick(lv, k)) if not w.startswith("~")]]
                best = (now, was)
                for f in ids:
                    b.levels[lv - 1]["feats"][k] = f
                    s = self.j.score(b)
                    if s > best[0] + 1e-6 and not self.broken(b):
                        best = (s, f)
                now, b.levels[lv - 1]["feats"][k] = best
        return now

    def stats(self, b, now):
        """Starting points, ability increases and Gifts, moved while it helps."""
        better = True
        while better:
            better = False
            tries = []
            for a, c in itertools.permutations(R.ABILITIES, 2):
                for up in (1, 2):
                    base = dict(b.base)
                    if base[a] + up > 18:
                        continue
                    base[a] += up
                    while base[c] > 8 and sum(R.POINT_COST[v] for v in base.values()) > R.POINT_BUY:
                        base[c] -= 1
                    left = R.POINT_BUY - sum(R.POINT_COST[v] for v in base.values())
                    if left < 0:
                        continue
                    for x in sorted(R.ABILITIES, key=lambda x: x not in ("Con", "Int")):    # spend what's left over
                        while base[x] < 18 and R.POINT_COST[base[x] + 1] - R.POINT_COST[base[x]] <= left:
                            left -= R.POINT_COST[base[x] + 1] - R.POINT_COST[base[x]]
                            base[x] += 1
                    tries.append(("base", base))
            for lv in R.ABILITY_INCREASE_LEVELS:
                tries += [("inc", (lv, a)) for a in ("Str", "Dex", "Con", "Cha") if a != b.levels[lv - 1]["increase"]]
            for old in b.gifts:
                tries += [("gift", [g for g in b.gifts if g != old] + [new]) for new in R.ABILITY_GIFTS if new not in b.gifts]
            best = None
            for what, v in tries:
                c = GO.clone(b)
                if what == "base":
                    c.base = v
                elif what == "gift":
                    c.gifts = v
                else:
                    c.levels[v[0] - 1]["increase"] = v[1]
                s = self.j.score(c)
                if s > (best[0] if best else now + 1e-6):
                    self.set_skills(c)
                    if not self.broken(c):
                        s = self.j.score(c)
                        if s > (best[0] if best else now + 1e-6):
                            best = (s, c)
            if best:
                now, c = best
                b.base, b.gifts, b.levels, b.skills, better = c.base, c.gifts, c.levels, c.skills, True
        return now

    def armour(self, b, now):
        for base in range(9):
            c = GO.clone(b)
            c.gear["Armour"]["base"] = base
            s = self.j.score(c)
            if s > now + 1e-6 and not self.broken(c):
                b.gear, now = c.gear, s
        return now

    def whole(self, order, stats, deep=False):
        """(score, build) for one order of classes and one set of abilities; None when it can't be made legal."""
        b = self.blank(order, stats)
        self.set_skills(b)
        if not self.entry(b):
            return None
        now = self.armour(b, self.j.score(b))
        bare = GO.clone(b)
        now = self.fill(b)
        now = self.armour(b, now)
        if deep:
            now = self.missed(b, now, bare)
            for _ in range(3):
                was = now
                now = self.stats(b, now)
                now = self.swaps(b, now)
                now = self.fill(b)
                now = self.armour(b, now)
                if now < was + 0.002:
                    break
        return now, b


    def bare(self, split, st):
        """The two best orders of a split, by the build without its feats: [(score, order)]"""
        got = []
        b = self.blank([c for c, k in split for _ in range(k)], st)
        if not set_alignment(self.d, b):
            return []
        slots = sum(1 for c, k in split for x in self.d.classes[c]["bonus_feat_levels"] if x <= k)
        for order in self.orders(split):
            b = self.blank(order, st)
            if any(x.where == "class" and re.search(r"epic character|only for|character levels first|more .* level\(s\)|only goes",
                                                    x.text) for x in errors(self.d, b)):
                continue
            self.set_skills(b)
            got.append((self.j.score(b) + 0.05 * slots, order))
        return sorted(got, key=lambda x: -x[0])[:2]

    def other_races(self, b, race):
        """(score, build) as another race, or None."""
        c = GO.clone(b)
        c.race = self.d.race_by_name[race]["id"]
        for x in c.levels:                                 # another race may not have Human's extra feat
            x["feats"].pop("race1", None)
        self.set_skills(c)
        self.keep, self.allowed = set(), set()
        if race == "Human" or not set_alignment(self.d, c) or self.broken(c):
            return None
        self.stats(c, self.j.score(c))
        return self.fill(c), c


def start_stats(style):
    """[(race, base, gifts, increases)] to start from."""
    a = MAIN_ABILITY[style]
    inc = lambda *x: {lv: x[min(i * len(x) // 7, len(x) - 1)] for i, lv in enumerate(R.ABILITY_INCREASE_LEVELS)}
    if style == "blast":
        gifts = ["Gift of Grace", "Gift of Confidence"]
        return [("Human", dict(Str=8, Dex=15, Con=14, Int=12, Wis=8, Cha=16), gifts, inc("Dex")),
                ("Human", dict(Str=8, Dex=16, Con=14, Int=10, Wis=8, Cha=16), gifts, inc("Cha")),
                ("Human", dict(Str=13, Dex=14, Con=12, Int=8, Wis=8, Cha=16), gifts, inc("Dex")),      # Str 13: Divine Shield
                ("Human", dict(Str=13, Dex=14, Con=12, Int=8, Wis=8, Cha=16), gifts, inc("Cha"))]
    main = a[0]
    other = "Str" if main == "Dex" else "Dex"
    gift = next(g for g, x in R.ABILITY_GIFTS.items() if x == main)
    return [("Human", {"Str": 8, "Dex": 8, "Con": 14, "Int": 14, "Wis": 8, "Cha": 8, main: 18, other: 10}, [gift, "Gift of Endurance"], inc(main)),
            ("Human", {"Str": 8, "Dex": 8, "Con": 14, "Int": 14, "Wis": 8, "Cha": 8, main: 17, other: 13}, [gift, "Gift of Endurance"], inc(main))]


def free_races(data):
    """The races anyone can play: no award needed."""
    out = []
    for name in data.playable_race_names:
        b = R.Build()
        b.race = data.race_by_name[name]["id"]
        if not R.Planner(data, b).race_award() and name not in ("Gith",):
            out.append(name)
    return out


def splits(data, main, main_levels):
    """[[(class id, levels), ...]]: the main class alone, with one other and with two others."""
    m = data.class_by_name[main]["id"]
    others = [c for c in data.classes.values() if c["id"] != m and c["name"] != "Commoner" and
              not c["name"].startswith(("Harper", "Master Harper", "Zhentarim"))]          # those need a DM application
    out = [[(m, 30)]]
    for c in others:
        for k in SPLITS:
            if 30 - k >= main_levels and (not c["max_level"] or k <= c["max_level"]):
                out.append([(m, 30 - k), (c["id"], k)])
    return out


def best_pact(data, habits, main="Warlock"):
    """The pact that suits a plain Warlock 30 best, by the same score. (Undying asks for Con 18 as well, for example.)"""
    order, got = [data.class_by_name[main]["id"]] * 30, []
    for x in PACTS:
        r = Maker(data, Judge(data, habits, main, "blast", None, x)).whole(order, start_stats("blast")[0], True)
        if r:
            got.append((r[0], x))
    return max(got)[1]


_worker = None


def _start_worker(judge):
    """In a helper process: its own copy of the game data."""
    global _worker
    judge.d = R.GameData()
    _worker = Maker(judge.d, judge)


def _whole(job):
    order, all_stats, deep = job
    got = []
    for stats in all_stats:
        g = _worker.whole(order, stats, deep)
        if g:
            got.append(g)
            if _worker.j.style != "blast":                 # a Warlock's differ (Str 13 for Divine Shield): try them all
                break
    return max(got, key=lambda g: g[0]) if got else None


def _bare(job):
    return _worker.bare(*job)


def _race(job):
    return _worker.other_races(*job)


def make(data, main, style, habits=None, weapon=None, progress=None, count=3, workers=None, pact=None):
    """[Made, best first]: builds that are mostly `main` and fight in this style. At most one for each set of classes.
    workers: helper processes (half the PC's cores when not given)."""
    habits = habits or Habits(data)
    if style == "blast" and not pact:
        pact = best_pact(data, habits, main)
    judge = Judge(data, habits, main, style, weapon, pact)
    say = progress or (lambda t: None)
    stats = start_stats(style)
    judge.d = None                                         # the helpers load their own
    pool = ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) // 2), initializer=_start_worker, initargs=(judge,))
    with pool:
        def ranked(all_splits, each):
            """[(score, split, order)], best first."""
            got = pool.map(_bare, [(sp, stats[0]) for sp in all_splits], chunksize=8)
            return sorted(((s, sp, o) for sp, r in zip(all_splits, got) for s, o in r[:each]), key=lambda x: -x[0])

        def attempts(jobs):
            """Whole builds for the best few splits of each set of classes, one order each."""
            some, seen, splits_seen = [], collections.Counter(), set()
            for s, sp, o in jobs:
                key = frozenset(c for c, _ in sp)
                if tuple(sp) not in splits_seen and seen[key] < 5:
                    splits_seen.add(tuple(sp))
                    seen[key] += 1
                    some.append((sp, o))
            return [(g[0], sp, o) for (sp, o), g in zip(some, pool.map(_whole, [(o, stats, False) for _, o in some])) if g]

        say("Classes...")
        found = attempts(ranked(splits(data, main, MAIN_LEVELS), 2))
        say("Two other classes...")
        found.sort(key=lambda x: -x[0])
        good = list(dict.fromkeys(f[1][1][0] for f in found if len(f[1]) > 1))[:8]
        m, pairs = data.class_by_name[main]["id"], []
        for c1, c2 in itertools.combinations(good, 2):
            for k1, k2 in itertools.product((3, 4, 5, 7, 10), repeat=2):
                if 30 - k1 - k2 >= MAIN_LEVELS and not any(data.classes[c]["max_level"] and k > data.classes[c]["max_level"]
                                                           for c, k in ((c1, k1), (c2, k2))):
                    pairs.append([(m, 30 - k1 - k2), (c1, k1), (c2, k2)])
        found += attempts(ranked(pairs, 1))
        say("The best few, in detail...")
        found.sort(key=lambda x: -x[0])
        best, kinds = [], collections.Counter()
        for s, sp, order in found:
            kind = frozenset(c for c, _ in sp)
            if kinds[kind] < 2 and (kind in kinds or len(kinds) < count + 3):
                kinds[kind] += 1
                best.append((kind, order))
        jobs = [(o, [st], True) for _, o in best for st in stats]
        top = {}
        for (kind, o), g in zip([x for x in best for _ in stats], pool.map(_whole, jobs)):
            if g and (kind not in top or g[0] > top[kind][0]):
                top[kind] = g
        say("Races...")
        top = sorted(top.values(), key=lambda g: -g[0])[:count]
        races = free_races(data)
        got = pool.map(_race, [(b, r) for _, b in top for r in races])
        tries = [next(got) for _ in top for _ in races]
    judge.d = data
    out = []
    for i, (s, b) in enumerate(top):
        more = [t for t in tries[i * len(races):(i + 1) * len(races)] if t]
        out.append(finish(data, judge, max([(s, b)] + more, key=lambda x: x[0])[1], style))
    return sorted(out, key=lambda x: -x.score)


def finish(data, judge, b, style):
    Maker(data, judge).tidy(b)
    score, numbers = judge.score(b, True)
    p = R.Planner(data, b)
    cl = sorted(p.classes_up_to(30).items(), key=lambda x: -x[1])
    classes = " / ".join(f"{data.classes[c]['name']} {k}" for c, k in cl)
    c = GO.clone(b)
    c.gear, c.buffs = {}, {}                               # only the bare weapons it's made for
    for slot, name in zip(("Main hand", "Off hand"), judge.weapon):
        if name:
            c.gear[slot] = {"name": "", "base": name, "text": ""}
    c.name = f"Made: {classes} ({STYLES[style]})"
    likes = sum(judge.likes.get(data.feat_name(f), 0) >= 0.3 for x in c.levels for f in x["feats"].values())
    return Made(c, score, numbers, classes, style, likes)
