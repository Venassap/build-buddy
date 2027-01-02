""""What could raise this?" (the user's idea, 2026-12-18): ways to raise one of a build's numbers.

Nothing here is a list of "things that give AB". Each change is tried on a copy of the build and measured with the
same maths as the Numbers tab (bb_numbers.Buffed), and checked with the same rules as the Problems tab: a change that
would add an error is dropped. So a suggestion is as right as Numbers is, and what Numbers doesn't count isn't found.

    raise_options(data, build, "AB") -> [Option, best first]
    reach(data, build, goals)        -> Plan: the changes that bring several goals closest, and what clashes

Headless: the window is dialogs.RaiseNumber.
"""
import copy
import re

import bb_numbers as N
import buffs as BF
import damage as DM
import debuffs as DB
import gear as G
import rules as R
import spells as SP

METRICS = ("AB", "AC", "ACx", "Fort", "Ref", "Will", "FortS", "RefS", "WillS", "HP")
NAMES = {"AB": "attack bonus (AB)", "AC": "armour class (AC)", "ACx": "AC in Expertise", "Fort": "Fortitude save",
         "Ref": "Reflex save", "Will": "Will save", "FortS": "Fortitude vs spells", "RefS": "Reflex vs spells",
         "WillS": "Will vs spells", "HP": "hit points (HP)"}
SHORT = {"AB": "AB", "AC": "AC", "ACx": "AC in Expertise", "Fort": "Fort", "Ref": "Ref", "Will": "Will",
         "FortS": "Fort vs spells", "RefS": "Ref vs spells", "WillS": "Will vs spells", "HP": "HP"}
# damage per round (the user, 2027-01-02) can be raised, but isn't a goal: it depends on the target's AC and concealment
RAISES = METRICS + ("DPR",)
NAMES["DPR"] = SHORT["DPR"] = "damage per round"
DEFAULT_AC = 50                   # the target's AC when none is saved with the build
DPR_COUNTS = "It counts every damage line that always applies, and the ones you've ticked on the Numbers tab, like sneak attack"
TRY_CONCEALMENT = "Many opponents have 50% concealment: set it to see what Blind-Fight is worth"
# never suggested as the feat to give up: no number shows its worth unless the target's concealment is set, and everyone needs it
# for harder content and PvP (the user, 2027-01-02)
KEEP = ("Blind-Fight",)
SHOWN = ("AB", "AC", "Fort", "Ref", "Will", "HP")       # the side effects an option mentions
GROUPS = ("Feats", "Abilities and Gifts", "Skills", "Classes", "Buffs", "Buffs from items or friends")
NOT_COVERED = ("Not covered: better weapons, armour or jewellery than you wear; bonuses that only count against some "
               "targets; and feats or class abilities Numbers doesn't count yet.")
MAX_CLASSES_SHOWN = 12            # almost any class dip adds a point to a save: the best are enough
MAX_CHAIN = 3                     # a feat and the feats it needs first, at most this many new picks
CLASS_STEPS = (1, 2, 3, 4, 5, 6, 7, 8, 10)


# which changes a plan may use: (key, the words for it, on by default, the groups)
USES = [("picks", "Feats, abilities, Gifts and skills", True, ("Feats", "Abilities and Gifts", "Skills")),
        ("buffs", "Buffs you can give yourself", True, ("Buffs",)),
        ("others", "Buffs from items or friends", False, ("Buffs from items or friends",)),
        ("classes", "Class levels", False, ("Classes",))]
MAX_STEPS = 12


class Together(str):
    """Several goals as one number, for Search: how far the build is from all of them, as 0 or less. A change counts by
    how much closer it brings the goals together, so +3 AC that costs 3 AB you need is worth nothing."""
    goals = {}

    @classmethod
    def of(cls, goals):
        t = cls("Goals")
        t.goals = dict(goals)
        return t

    def short(self, m):
        return {k: g - m[k] for k, g in self.goals.items() if m[k] < g}

    def score(self, m):          # 20 HP (a Con modifier's worth at level 20) count as much as 1 of anything else
        return -sum(v if k == "HP" else 20 * v for k, v in self.short(m).items())


class Stopped(Exception):
    """The window was closed while the search ran."""


class Option:
    """One way to raise the number. build: the changed copy, ready to apply."""

    def __init__(self, group, title, gain, cost, build, others=None, notes=()):
        self.group, self.title, self.gain, self.cost, self.build = group, title, gain, cost, build
        self.others = others or {}            # what it does to the other numbers: {"AC": -2, "HP": -30}
        self.notes = list(notes)

    def others_text(self):
        return ", ".join(f"{k} {v:+g}" for k, v in self.others.items())

    def __repr__(self):
        return f"{self.gain:+g} {self.title} [{self.cost}] {self.others_text()} {' '.join(self.notes)}".rstrip()


def clone(b):
    return R.Build.from_json(copy.deepcopy(b.to_json()))


def assumed_weapon(data, build):
    """The plain weapon AB is worked out with when the Gear tab has none: one the build's weapon feats are for.
    None: there's a weapon already, or the build fights unarmed (a Monk)."""
    p = R.Planner(data, build)
    lv = p.last_level()
    g = N.Geared(p, lv)
    if g.gear.weapon("Main hand"):
        return None
    all_w = G.weapons()
    best = {}
    for f in g.feats:
        m = re.match(r"(?:Epic |Greater |Improved )?(?:Weapon Focus|Weapon Specialization|Critical|Weapon of Choice"
                     r"|Overwhelming Critical)(?:: | \()(.+?)\)?$", f)
        if m:
            best[m.group(1).lower()] = best.get(m.group(1).lower(), 0) + 1
    for what in sorted(best, key=lambda k: (-best[k], k)):
        if "unarmed" in what:
            return None
        for name in all_w:
            if name.lower() == what:
                return name
        for name in ("Longsword", "Greatsword", "Longbow", "Rapier", "Dagger", "Spear", "Mace", "Warhammer"):
            if name in all_w and what in [x.lower() for x in all_w[name]["groups"]]:
                return name
        for name, w in all_w.items():
            if what in [x.lower() for x in w["groups"]]:
                return name
    if g.classes.get("Monk", 0) >= 3:
        return None
    return "Longsword" if "Longsword" in all_w else None


def expertise_mode(p, level):
    """The Expertise the build has: "Improved Expertise", "Expertise" or None."""
    names = {p.d.feat_name(f) for f in p.owned_at(level)}
    return next((x for x in ("Improved Expertise", "Expertise") if x in names), None)


def measure(p, level, key=None):
    with p.still():
        return _measure(p, level, key)


def _measure(p, level, key):
    """{number: value} with the build's gear and buffs, as Numbers shows them. "ACx" (AC with the build's best Expertise
    on) is only worked out when it's the number asked for."""
    n = N.Buffed(p, level)
    out = {}
    wa = n.weapon_attack("Main hand")
    out["AB"] = sum(v for _, v in wa["parts"]) if wa else n.attack_unarmed()[0]
    out["AC"] = n.ac()[0]
    for name, total, _ in n.saves():
        out[{"F": "Fort", "R": "Ref", "W": "Will"}[name[0]]] = total
    for k, v in n.spell_save_bonus()[0].items():
        out[k + "S"] = out[k] + v
    out["HP"] = n.hp()[0]
    if key == "ACx" or "ACx" in getattr(key, "goals", ()):
        mode = expertise_mode(p, level)
        st = dict(p.b.buffs or {})
        st["active"] = list(st.get("active") or []) + ([mode] if mode else [])
        out["ACx"] = N.Buffed(p, level, state=st).ac()[0]
    if key == "DPR":
        found = DM.best_rounds(p.b, n, [(DM.setup(p.b)[0] or DEFAULT_AC) - DB.totals(p.b, n)[0]], conceal=DM.target_concealment(p.b), ticks="both")
        out["DPR"] = round(found[0], 1) if found else 0
    if isinstance(key, Together):
        out[key] = key.score(out)
    return out


def prepare(data, build, key, full12):
    """(the copy to measure, the weapon assumed or None): a plain weapon for AB when the Gear tab has none, and every
    ability at its +12 cap when asked (the user: "Assume +12 ability scores from buffs/gear")."""
    b = clone(build)
    weapon = assumed_weapon(data, build) if key in ("AB", "DPR") or "AB" in getattr(key, "goals", ()) else None
    if weapon:
        b.gear["Main hand"] = {"name": "", "base": weapon, "text": ""}
    if full12:
        was = (b.buffs or {}).get("potions") or {}
        b.buffs = dict(b.buffs or {}, potions={a: int(was.get(a) or 0) + G.ABILITY_CAP for a in R.ABILITIES})
    return b, weapon


def targets(build):
    """The goals saved with the build: ({number: goal}, count +12 to every ability?)."""
    t = (build.overrides or {}).get("targets") or {}
    return {k: int(t[k]) for k in METRICS if t.get(k)}, bool(t.get("full12"))


def set_targets(build, goals, full12):
    goals = {k: int(v) for k, v in goals.items() if v}
    if goals:
        build.overrides["targets"] = dict(goals, full12=bool(full12))
    else:
        build.overrides.pop("targets", None)


def progress_to(data, build, keys, full12):
    """({number: what the full build has now}, the weapon assumed or None)."""
    out, weapon = {}, None
    level = R.Planner(data, build).last_level()
    if not level:
        return {}, None
    b, _ = prepare(data, build, None, full12)
    m = measure(R.Planner(data, b), level, "ACx" if "ACx" in keys else None)
    for k in keys:
        if k != "AB":
            out[k] = m[k]
    if "AB" in keys:
        b, weapon = prepare(data, build, "AB", full12)
        out["AB"] = measure(R.Planner(data, b), level)["AB"]
    return out, weapon


class Search:
    def __init__(self, data, build, key, progress=None, stopped=None, full12=False):
        self.d, self.key = data, key
        self.progress, self.stopped = progress or (lambda text: None), stopped or (lambda: False)
        self.start, self.weapon = prepare(data, build, key, full12)
        self.start_gear = copy.deepcopy(build.gear or {})
        self.start_potions = dict((build.buffs or {}).get("potions") or {})
        self.full12 = full12
        self.fits = {}                         # the alignments each set of classes allows
        p = R.Planner(data, self.start)
        self.p, self.last = p, p.last_level()
        self.base = measure(p, self.last, key)
        self.errors = self.error_counts(p)
        self.warned = {x.text for x in p.problems() if x.kind == "warning"}
        self.empty = self.empties(p)
        self.owned = p.owned_at(self.last)
        self.feat_names = {data.feat_name(f) for f in self.owned}
        self.only = None                       # the feats worth trying, when an earlier search found out
        self.useful = set()                    # the feats that raise the number, or any of several goals

    # -------------------------------------------------------- trying a change
    def check_stop(self):
        if self.stopped():
            raise Stopped()

    @staticmethod
    def error_counts(p):
        out = {}
        for x in p.problems():
            if x.kind == "error":
                out[x.text] = out.get(x.text, 0) + 1
        return out

    @staticmethod
    def empties(p):
        return sum(1 for lv in range(1, p.last_level() + 1) for k, _, _ in p.slots_at(lv)
                   if k not in p.b.levels[lv - 1]["feats"])

    def new_errors(self, p):
        """The errors a changed copy has that the build doesn't have already."""
        seen, out = {}, []
        for x in p.problems():
            if x.kind == "error":
                seen[x.text] = seen.get(x.text, 0) + 1
                if seen[x.text] > self.errors.get(x.text, 0):
                    out.append(x)
        return out

    def gain(self, b, buffs=True):
        """(gain, the other numbers' changes, buffs ticked for it) of a changed copy. A buff the change opens (Knight
        levels: Rallying Cry) is ticked on the copy when it raises the number."""
        self.check_stop()
        if buffs:                                  # measured before: start again from the build's own ticks
            b.buffs = dict(b.buffs or {}, active=list((self.start.buffs or {}).get("active") or []))
        p = R.Planner(self.d, b)
        with p.still():
            return self._gain(p, b, buffs)

    def _gain(self, p, b, buffs):
        m = measure(p, self.last, self.key)
        ticked = []
        if buffs:
            names = {self.d.feat_name(f) for f in p.owned_at(self.last)}
            for buff, (grp, kind, need) in BF.BUFFS.items():
                if buff in BF.MOMENTARY:
                    continue
                if need and need in names and need not in self.feat_names and grp != "Combat modes":
                    was = dict(b.buffs)
                    b.buffs = dict(was, active=list(was.get("active") or []) + [buff])
                    m2 = measure(p, self.last, self.key)
                    if m2[self.key] > m[self.key]:
                        m = m2
                        ticked.append(buff)
                    else:
                        b.buffs = was
        shown = [k for k in METRICS if k in SHOWN or k in getattr(self.key, "goals", ())]
        others = {k: m[k] - self.base[k] for k in shown if k != self.key and m[k] != self.base[k]}
        return round(m[self.key] - self.base[self.key], 1), others, ticked

    def done(self, b):
        """The copy to apply: without the weapon and the +12s that were only assumed."""
        b = clone(b)
        if self.weapon:
            b.gear.pop("Main hand", None)
            if "Main hand" in self.start_gear:
                b.gear["Main hand"] = self.start_gear["Main hand"]
        if self.full12:
            b.buffs["potions"] = dict(self.start_potions)
        return b

    def option(self, group, title, gain, cost, b, others, ticked=(), notes=()):
        notes = list(notes) + [f"counts {x}, which it gives you" for x in ticked]
        return Option(group, title, gain, cost, self.done(b), others, notes)

    # -------------------------------------------------------- feats
    def chain(self, fid, have=None, depth=0):
        """[feats to pick, the ones it needs first, then it], or None if it's too long or can't be."""
        have = set(self.owned) if have is None else have
        if depth >= MAX_CHAIN:
            return None
        out = []
        req = R.feat_requires(self.d, self.d.feats[fid])
        needs = [[self.d.stand_in.get(x, x)] for x in req.get("feats", [])]
        anyf = [self.d.stand_in.get(x, x) for x in req.get("any_feat", [])]
        if anyf:
            needs.append(anyf)
        for options in needs:
            if any(x in have or x in out for x in options):
                continue
            x = next((x for x in options if x in self.d.feats), None)
            sub = self.chain(x, have | set(out), depth + 1) if x is not None else None
            if not sub:
                return None
            out += [y for y in sub if y not in out]
        out.append(fid)
        return out if len(out) <= MAX_CHAIN else None

    def places(self, chain):
        """Every legal way to fit the feats in, as (copy, [(level, feat, the pick it replaces or None)]). Empty slots
        first; a pick is only replaced when no empty slot takes the feat."""
        found = []

        def step(b, i, done):
            self.check_stop()
            if len(found) >= 24:
                return
            if i == len(chain):
                if not self.new_errors(R.Planner(self.d, b)):
                    found.append((clone(b), list(done)))
                return
            p = R.Planner(self.d, b)
            empty, filled = [], []
            with p.still():                                # nothing is placed until after this loop
                for lv in range(done[-1][0] if done else 1, self.last + 1):
                    for k, kind, cid in p.slots_at(lv):
                        if not p.slot_allows(kind, cid, chain[i], lv)[0]:
                            continue
                        was = b.levels[lv - 1]["feats"].get(k)
                        if was in chain or (was is not None and self.d.feat_name(was) in KEEP):
                            continue
                        if [w for w in p.check_feat(chain[i], lv, p.owned_for_pick(lv, k)) if not w.startswith("~")]:
                            continue
                        (empty if was is None else filled).append((lv, k, was))
            for group in (empty, filled):
                before = len(found)
                for lv, k, was in group:
                    feats = b.levels[lv - 1]["feats"]
                    feats[k] = chain[i]
                    step(b, i + 1, done + [(lv, chain[i], was)])
                    if was is None:
                        del feats[k]
                    else:
                        feats[k] = was
                    if was is None and len(found) > before:
                        break                              # one empty slot is enough
                if len(found) > before:
                    break
        step(clone(self.start), 0, [])
        return found

    def feats(self):
        tried = []
        for fid, f in self.d.feats.items():
            if fid in self.owned or f["name"] in R.ARELITH_REMOVED or (self.only is not None and fid not in self.only):
                continue
            chain = self.chain(fid)
            if not chain:
                continue
            b = clone(self.start)
            for i, x in enumerate(chain):
                b.levels[self.last - 1]["feats"][f"try{i}"] = x
            g, others, _ = self.gain(b)
            if g > 0 or any(others.get(k, 0) > 0 for k in getattr(self.key, "goals", ())):
                self.useful.add(fid)
            if g > 0:
                tried.append((chain, g))
        out = []
        for chain, g in tried:
            if any(set(c) < set(chain) and g2 >= g for c, g2 in tried):
                continue                                   # the extra feats in this one add nothing
            best = []
            for b, done in self.places(chain):
                g, others, ticked = self.gain(b)
                if g > 0:
                    swaps = [x for x in done if x[2] is not None]
                    loss = sum(min(0, v) for v in others.values())
                    best.append(((len(swaps), -g, -loss), b, done, g, others, ticked))
            if not best:
                continue
            best.sort(key=lambda x: x[0])
            _, b, done, g, others, ticked = best[0]
            name = self.d.feat_name
            title = " + ".join(name(x) for x in chain)
            cost = "; ".join(f"level {lv}: " + ("an empty slot" if was is None else f"instead of {name(was)}")
                             for lv, x, was in done)
            notes = []
            if len(chain) == 1 and done[0][2] is not None:
                also = [f"{name(x[2][0][2])} ({x[2][0][0]})" for x in best[1:] if x[3] == g]
                if also:
                    notes.append("or instead of " + ", ".join(also[:4]))
            out.append(self.option("Feats", title, g, cost, b, others, ticked, notes))
        return out

    # -------------------------------------------------------- abilities and Gifts
    def abilities(self):
        out = []
        for a in R.ABILITIES:
            # does more of this ability do anything at all?
            b = clone(self.start)
            b.base[a] += 8
            if self.gain(b)[0] <= 0:
                continue
            opts = []
            # ability increases put in another ability
            lvs = [lv for lv in R.ABILITY_INCREASE_LEVELS if lv <= self.last
                   and self.start.levels[lv - 1].get("increase") != a]
            b, moved, got = clone(self.start), [], 0
            for lv in sorted(lvs, key=lambda x: (self.start.levels[x - 1].get("increase") is not None, -x)):
                moved.append((lv, b.levels[lv - 1].get("increase")))
                b.levels[lv - 1]["increase"] = a
                if self.new_errors(R.Planner(self.d, b)):
                    b.levels[lv - 1]["increase"] = moved.pop()[1]
                    continue
                g, others, ticked = self.gain(b)
                if g > got:
                    got = g
                    was = sorted({x for _, x in moved if x})
                    opts.append(self.option(
                        "Abilities and Gifts", f"{a} +{len(moved)} from ability increases", g,
                        "level " + ", ".join(str(x) for x, _ in sorted(moved)) +
                        (f": instead of {' / '.join(was)}" if was else ": not chosen yet"), clone(b), others, ticked))
            out += opts[:1] + (opts[-1:] if len(opts) > 1 else [])       # the cheapest, and all of them
            out += self.point_buy(a)
            # Gifts
            gift = next(g for g, x in R.ABILITY_GIFTS.items() if x == a)
            if gift not in self.start.gifts:
                best = None
                for old in [None] + list(self.start.gifts):
                    b = clone(self.start)
                    b.gifts = [x for x in b.gifts if x != old] + [gift]
                    g, others, ticked = self.gain(b)
                    if g > 0 and not self.new_errors(R.Planner(self.d, b)):
                        score = (old is not None, -g, -sum(min(0, v) for v in others.values()))
                        if best is None or score < best[0]:
                            best = (score, b, old, g, others, ticked)
                if best:
                    _, b, old, g, others, ticked = best
                    out.append(self.option("Abilities and Gifts", gift, g, f"instead of {old}" if old else "a free Gift",
                                           b, others, ticked))
            # gear and potions, up to the +12 cap
            n = N.Buffed(self.p, self.last)
            room = G.ABILITY_CAP - n.soft.get(a, 0)
            if room > 0 and not self.full12:
                b = clone(self.start)
                pots = dict(b.buffs.get("potions") or {})
                pots[a] = int(pots.get(a) or 0) + room
                b.buffs = dict(b.buffs, potions=pots)
                g, others, ticked = self.gain(b)
                if g > 0:
                    out.append(self.option("Abilities and Gifts", f"{a} +{room} more from gear and potions", g,
                                           f"you have +{n.soft.get(a, 0)} of the +{G.ABILITY_CAP} cap", b, others, ticked,
                                           ["applying it puts it under potions on the Buffs tab"]))
        return out

    def point_buy(self, a):
        """Starting points moved into an ability, from the one that costs the other numbers least."""
        cost = lambda b: sum(R.POINT_COST.get(v, 99) for v in b.base.values())
        for up in range(1, 5):
            best = None
            for other in [None] + [x for x in R.ABILITIES if x != a]:
                b = clone(self.start)
                b.base[a] += up
                if b.base[a] > 18:
                    return []
                while other and cost(b) > R.POINT_BUY and b.base[other] > 8:
                    b.base[other] -= 1
                if cost(b) > R.POINT_BUY:
                    continue
                g, others, ticked = self.gain(b)
                if g <= 0 or self.new_errors(R.Planner(self.d, b)):
                    continue
                score = (other is not None, -g, -sum(min(0, v) for v in others.values()))
                if best is None or score < best[0]:
                    best = (score, b, other, g, others, ticked)
            if best:
                _, b, other, g, others, ticked = best
                down = f"{other} {self.start.base[other]} -> {b.base[other]}" if other else "points you haven't spent"
                return [self.option("Abilities and Gifts", f"Start with {a} {b.base[a]} (now {self.start.base[a]}, before "
                                    "race and Gifts)", g, down, b, others, ticked)]
        return []

    # -------------------------------------------------------- skills
    def skills(self):
        """Skills some numbers read (Tumble: AC; Ride while mounted; Perform for songs)."""
        out = []
        for name, s in self.d.skill_by_name.items():
            have = self.start.skills.get(name, 0)
            top = self.p.reachable_ranks(s["id"], self.last)
            if top <= have:
                continue
            b = clone(self.start)
            b.skills[name] = top
            g, others, ticked = self.gain(b)
            if g <= 0:
                continue
            need = top                                     # the fewest ranks that give as much
            while need - 1 > have:
                b.skills[name] = need - 1
                if self.gain(b)[0] < g:
                    break
                need -= 1
            b.skills[name] = need
            p = R.Planner(self.d, b)
            over = p.skill_cost() - p.skill_points_total()
            new = [x for x in self.new_errors(p) if not x.text.startswith("Skills use")]
            if new:
                continue
            spent = p.skill_cost() - self.p.skill_cost()
            out.append(self.option("Skills", f"{name} {need} (now {have})", g, f"{spent} skill points" +
                                   (f", {over} more than you have: lower other skills" if over > 0 else ""), b, others, ticked))
        return out

    # -------------------------------------------------------- buffs
    def buffs(self):
        out, song = [], 0
        on = BF.active(self.start.buffs or {})
        nums = N.Buffed(self.p, self.last)
        umd = SP.umd(nums)
        for name, (grp, kind, need) in BF.BUFFS.items():
            if name in on or name in BF.MOMENTARY or (need and need not in self.feat_names):
                continue
            b = clone(self.start)
            b.buffs = dict(b.buffs, active=list(b.buffs.get("active") or []) + [name])
            g, others, _ = self.gain(b, buffs=False)
            if g <= 0:
                continue
            gone = [x for x in on if x not in BF.active(b.buffs)]
            where = "Buffs"
            if need and grp == "Combat modes":
                cost = "a combat mode you have"
            elif need:
                cost = "you have it: tick it on the Buffs tab"
            elif SP.source(self.d, nums, name)[0]:
                kind, _, cost = SP.source(self.d, nums, name)
                if kind == "outside":
                    where = "Buffs from items or friends"
                    if "item" in cost and not name.startswith("Ioun stone"):
                        cost += f"; your Use Magic Device: {umd}"
            else:
                cost = "not ticked on the Buffs tab: check you can have it"
            if name.startswith(BF.SONG_BY):                # a friend's songs mostly give the same: only the best one
                if g <= song:
                    continue
                song, out = g, [x for x in out if not x.title.startswith(BF.SONG_BY)]
            out.append(self.option(where, name, g, cost + (f"; replaces {', '.join(gone)}" if gone else ""), b, others))
        return out

    # -------------------------------------------------------- classes
    def windows(self, donor, k, new):
        """Where k levels of `donor` could become another class: lists of levels."""
        mine = [lv for lv in range(1, self.last + 1) if self.start.levels[lv - 1]["class"] == donor]
        if k >= len(mine):
            return []                                      # that drops the class: see whole_classes()
        if not new:
            pre = [lv for lv in mine if lv <= 20]
            return [list(x) for x in dict.fromkeys(tuple(w[-k:]) for w in (mine, pre) if len(w) >= k)]
        runs = []
        for lv in mine:
            if runs and runs[-1][-1] == lv - 1:
                runs[-1].append(lv)
            else:
                runs.append([lv])
        out = []
        for r in runs:
            pre = [lv for lv in r if lv <= 20]
            for w in (r[-k:], pre[-k:], r[:k], [x for x in r if x >= 21][:k]):
                if len(w) == k and w not in out:
                    out.append(w)
        return out

    def settle(self, b, levels):
        """After levels changed class: picks that no longer fit are dropped, a class's path is picked, a class's skill
        ranks are added. Returns [what it costs], or None when it can't be made legal."""
        costs, lost = [], []
        for _ in range(8):
            p = R.Planner(self.d, b)
            new = self.new_errors(p)
            if not new:
                break
            changed = False
            for x in new:
                feats = b.levels[(x.level or 1) - 1]["feats"]
                if "must pick its path here" in x.text:
                    cid = b.levels[x.level - 1]["class"]
                    best = None
                    for tname in p.PATH_TOKENS:
                        tok = self.d.feat_by_name.get(tname)
                        if not tok or cid not in self.d.feat_classes.get(tok["id"], {}):
                            continue
                        for fid in p.token_paths(tname):
                            old = feats.get("bonus")
                            feats["bonus"] = fid
                            if not any("must pick its path" in y.text or self.d.feat_name(fid) in y.text
                                       for y in self.new_errors(R.Planner(self.d, b)) if y.level == x.level):
                                g = self.gain(clone(b))[0]
                                if best is None or g > best[0]:
                                    best = (g, fid)
                            if old is None:
                                feats.pop("bonus", None)
                            else:
                                feats["bonus"] = old
                    if not best:
                        return None
                    feats["bonus"] = best[1]
                    costs.append(f"path: {self.d.feat_name(best[1])}")
                    changed = True
                elif x.where in feats:
                    lost.append(self.d.feat_name(feats.pop(x.where)))
                    changed = True
                elif re.search(r"more than the levels allow", x.text):
                    name = x.text.rsplit(" ", 1)[0]
                    name = next((s for s in b.skills if x.text.startswith(s + " ")), None)
                    if name:
                        top = p.reachable_ranks(self.d.skill_by_name[name]["id"], self.last)
                        costs.append(f"{name} {b.skills[name]} -> {top}")
                        b.skills[name] = top
                        changed = True
                elif "ranks of" in x.text and "at most" not in x.text:
                    for m in re.finditer(r"(\d+) ranks of ([A-Z][A-Za-z ]+?)(?=[,;.(]| first|$)", x.text):
                        need, sk = int(m.group(1)), m.group(2).strip()
                        if sk in self.d.skill_by_name and b.skills.get(sk, 0) < need:
                            b.skills[sk] = need
                            costs.append(f"{sk} {need}")
                            changed = True
                elif x.where == "class":                   # a feat the class asks for: in an empty slot before it
                    got = self.entry_feat(b, x)
                    if got:
                        costs.append(got)
                        changed = True
                if changed:
                    break
            if not changed:
                if all(x.text.startswith("Skills use") for x in new):
                    over = p.skill_cost() - p.skill_points_total()
                    costs.append(f"{over} skill points too many: lower some skills")
                    break
                return None
        else:
            return None
        if len(lost) > 2:
            return None
        return ([f"loses {', '.join(lost)}"] if lost else []) + costs

    def entry_feat(self, b, problem):
        """Picks a feat a class needs ("Knight needs one of: Skill Focus (Concentration), ...") in the nearest empty
        slot before it. Returns what it did, or None."""
        m = re.match(r"(.+?) needs (?:one of:? )?(.+)$", problem.text)
        names = re.split(r",\s*(?![^(]*\))", re.sub(r"[ .]+$", "", m.group(2))) if m else []
        fids = [self.d.feat_by_name[x]["id"] for x in names if x in self.d.feat_by_name]
        p = R.Planner(self.d, b)
        for lv in range(problem.level - 1, 0, -1):
            for k, kind, cid in p.slots_at(lv):
                if k in b.levels[lv - 1]["feats"]:
                    continue
                for fid in fids:
                    if p.slot_allows(kind, cid, fid, lv)[0] and not p.check_feat(fid, lv, p.owned_for_pick(lv, k)):
                        b.levels[lv - 1]["feats"][k] = fid
                        if any(x.text == problem.text for x in self.new_errors(R.Planner(self.d, b))):
                            del b.levels[lv - 1]["feats"][k]
                            continue
                        more = " (or another it accepts)" if len(fids) > 1 else ""
                        return f"{self.d.feat_name(fid)}{more} at level {lv} first"
        return None

    def class_option(self, b, levels, title, cost, over=0):
        """The option for a copy whose `levels` changed class, made legal first; None when it can't be, or doesn't
        give more than `over`."""
        costs = self.settle(b, levels)
        if costs is None:
            return None
        g, others, ticked = self.gain(b)
        if g <= over:
            return None
        fits = self.alignments(b)
        if not fits:
            return None                                    # Barbarian and Paladin: no alignment allows both
        p = R.Planner(self.d, b)
        free = self.empties(p) - self.empty
        notes = [f"{free} more feat slot{'s' if free > 1 else ''} to fill"] if free > 0 else []
        for x in p.problems():
            if x.kind == "warning" and x.text not in self.warned and not x.text.startswith("Empty "):
                if x.text.startswith("Pick an alignment"):
                    continue
                notes.append("needs a deity" if x.text.startswith("Pick a deity") else x.text.rstrip("."))
        if not b.alignment and len(fits) < len(self.alignments(self.start)):
            notes.append("alignment: " + ", ".join(fits))
        return self.option("Classes", title, g, "; ".join([cost] + costs), b, others, ticked, notes)

    def alignments(self, b):
        """The alignments the build's classes and race allow: its own when it's picked, else every one that fits."""
        if b.alignment:
            return [b.alignment]
        which = frozenset(lv["class"] for lv in b.levels)
        if which in self.fits:
            return self.fits[which]
        out = []
        have = self.error_counts(R.Planner(self.d, b))
        for al in R.ALIGNMENT_NAMES:
            c = clone(b)
            c.alignment = al
            if all(n <= have.get(t, 0) for t, n in self.error_counts(R.Planner(self.d, c)).items()):
                out.append(al)
        self.fits[which] = out
        return out

    def whole_class(self, cid, mine):
        """One of the build's smaller classes swapped for another class, level for level (a build with three classes
        has no room for a fourth)."""
        best = None
        for donor, k in mine.items():
            mx = self.d.classes[cid]["max_level"]
            if len(mine) < 2 or k > 10 or (mx and k > mx):
                continue
            b = clone(self.start)
            w = [lv for lv in range(1, self.last + 1) if b.levels[lv - 1]["class"] == donor]
            for lv in w:
                b.levels[lv - 1]["class"] = cid
            if self.gain(b)[0] < 0:
                continue
            o = self.class_option(b, w, f"{self.d.classes[cid]['name']} {k}",
                                  f"instead of all {k} {self.d.classes[donor]['name']} levels",
                                  best.gain if best else 0)
            if o:
                best = o
        return [best] if best else []

    def classes(self):
        out = []
        mine = self.p.classes_up_to(self.last)
        for cid, c in self.d.classes.items():
            self.progress(f"Classes: {c['name']}…")
            if cid not in mine:
                out += self.whole_class(cid, mine)
                if len(mine) >= R.MAX_CLASSES:
                    continue
            found = {}                                     # gain -> the cheapest way to it
            for k in CLASS_STEPS:
                if cid not in mine and k < R.MIN_CLASS_RUN:
                    continue
                if c["max_level"] and mine.get(cid, 0) + k > c["max_level"]:
                    break
                tries = []
                for donor in mine:
                    if donor == cid:
                        continue
                    for w in self.windows(donor, k, cid not in mine):
                        b = clone(self.start)
                        for lv in w:
                            b.levels[lv - 1]["class"] = cid
                        # a path (Knight Valiant) can add more once it's picked, so 0 is worth a closer look
                        g = self.gain(b)[0]
                        if g > 0:
                            tries.append((-g, donor, w, b))
                tries.sort(key=lambda x: x[0])
                for g, donor, w, b in tries[:4]:
                    if -g + 2 <= max([0] + list(found)):     # a path can add a little once picked, not this much
                        break
                    span = f"level {w[0]}" if k == 1 else (f"levels {w[0]}-{w[-1]}" if w[-1] - w[0] == k - 1 else
                                                           "levels " + ", ".join(map(str, w)))
                    title = f"{c['name']} {mine.get(cid, 0) + k}" + (f" (now {mine[cid]})" if cid in mine else "")
                    o = self.class_option(b, w, title, f"{span} instead of {self.d.classes[donor]['name']}",
                                          max([0] + list(found)))
                    if o:
                        found[o.gain] = o
                        break
            ways = [found[g] for g in sorted(found)]
            out += ways[:1] + (ways[-1:] if len(ways) > 1 else [])       # the cheapest, and the biggest
        return out

    def run(self):
        self.progress("Feats…")
        out = self.feats()
        self.progress("Abilities and Gifts…")
        out += self.abilities()
        self.progress("Skills and buffs…")
        out += self.skills() + self.buffs()
        out += self.classes()
        seen = {}
        for o in sorted(out, key=lambda o: (-o.gain, -sum(min(0, v) for v in o.others.values()))):
            seen[o.group] = seen.get(o.group, 0) + 1
            if o.group == "Classes" and seen[o.group] > MAX_CLASSES_SHOWN:
                out.remove(o)
        out.sort(key=lambda o: (GROUPS.index(o.group), -o.gain, "instead of" in o.cost,
                                -sum(min(0, v) for v in o.others.values()), o.title))
        return out


def raise_options(data, build, key, progress=None, stopped=None, full12=False):
    """(options best first within each group, the number now, the weapon assumed or None). full12: count every ability
    at its +12 cap from gear and buffs."""
    if not R.Planner(data, build).last_level():
        return [], 0, None
    s = Search(data, build, key, progress, stopped, full12)
    return s.run(), s.base[key], s.weapon


# ---------------------------------------------------------------- several goals at once (the user's ideas, 2026-12-19)
class Plan:
    """What reach() found. goals; before / after: {number: value}; steps: [Option] in order; build: the copy with all of
    them; clashes: [(goal, how far short, [what would raise it, and what that costs])]; weapon: the one assumed."""

    def __init__(self, goals, before, after, steps, build, clashes, weapon):
        self.goals, self.before, self.after, self.steps = goals, before, after, steps
        self.build, self.clashes, self.weapon = build, clashes, weapon

    @property
    def met(self):
        return sum(self.after[k] >= g for k, g in self.goals.items())


def _effort(o):
    """How much a change asks of the player: a buff they already have is nearly free, a class change is a lot. What it
    takes from the other numbers counts too."""
    lost = -sum(min(0, v / 20 if k == "HP" else v) for k, v in o.others.items()) / 2
    if o.group == "Buffs":
        return 1 + lost
    if o.group in ("Buffs from items or friends", "Skills"):
        return 2 + lost
    if o.group == "Classes":
        return 10 + lost
    return 3 * (o.title.count(" + ") + 1) + 3 * o.cost.count("instead of") + lost


def _usable(o, names):
    """Can a plan apply it as it is? Not a stance (they cost as much as they give), points the build doesn't have, or
    gear nobody has found yet."""
    if o.title in names or "more than you have" in o.cost or "too many" in o.cost:
        return False
    return "more from gear and potions" not in o.title


def reach(data, build, goals, full12=False, uses=None, progress=None, stopped=None):
    """The Plan: again and again the change that brings the goals closest for the least effort, until they're all met or
    nothing helps. It's a good plan, not proof that there's no better one. uses: keys of USES."""
    uses = [k for k, _, on, _ in USES if on] if uses is None else uses
    groups = [g for k, _, _, gs in USES if k in uses for g in gs]
    say = progress or (lambda text: None)
    stances = {n for n, (grp, _, _) in BF.BUFFS.items() if grp == "Combat modes"}
    key = Together.of(goals)
    now, steps, only, before, weapon = clone(build), [], None, None, None
    while True:
        s = Search(data, now, key, None, stopped, full12)
        s.only = only
        weapon = s.weapon or weapon
        before = before or s.base
        if not key.short(s.base) or len(steps) >= MAX_STEPS:
            break
        say(f"Step {len(steps) + 1}: {sum(s.base[k] >= g for k, g in goals.items())} of {len(goals)} goals reached")
        found = s.buffs()
        if "picks" in uses:
            found += s.feats() + s.abilities() + s.skills()
            only = s.useful if only is None else only
        if "classes" in uses:
            found += s.classes()
        found = [o for o in found if o.group in groups and _usable(o, stances)]
        if not found:
            break
        best = max(found, key=lambda o: (o.gain / _effort(o), o.gain, -len(o.cost)))
        steps.append(best)
        now = clone(best.build)
    steps, now = _needed(data, now, steps, key, full12, s.base)
    after = measure_all(data, now, key, full12)
    clashes = []
    for k, short in key.short(after).items():
        say(f"Looking at what stands in the way of {SHORT[k]}")
        clashes.append((k, short, _clashes(data, now, key, k, full12, after, stopped, only)))
    return Plan(dict(goals), before, after, steps, now, clashes, weapon)


def measure_all(data, build, key, full12):
    b, _ = prepare(data, build, key, full12)
    p = R.Planner(data, b)
    return measure(p, p.last_level(), key)


def _needed(data, b, steps, key, full12, m):
    """Drops the buffs that later steps made needless."""
    for o in [x for x in steps if x.group.startswith("Buffs")]:
        c = clone(b)
        c.buffs["active"] = [x for x in c.buffs.get("active") or [] if x != o.title]
        if measure_all(data, c, key, full12)[key] >= m[key]:
            b, steps = c, [x for x in steps if x is not o]
    return steps, b


def _clashes(data, b, key, k, full12, after, stopped, only):
    """[text]: changes that would still raise goal k, and which other goal pays for it."""
    s = Search(data, b, k, None, stopped, full12)
    s.only = only
    out = []
    for o in sorted(s.buffs() + s.feats() + s.abilities(), key=lambda o: -o.gain):
        if "more from gear and potions" in o.title:
            continue
        hurt = []
        others = measure_all(data, o.build, key, full12)
        for j, g in key.goals.items():
            if j != k and others[j] < min(g, after[j]):
                hurt.append(f"{SHORT[j]} drops to {others[j]} (goal {g})")
        if hurt:
            how = f" ({o.cost})" if "instead of" in o.cost else ""
            out.append(f"{o.title}{how}: {o.gain:+d} {SHORT[k]}, but {', '.join(hurt)}")
        if len(out) == 4:
            break
    return out
