"""Debuffs on the enemy: what lowers their AC (damage.per_round) and their AB (damage.Taken). The user, 2027-01-02.

    listing(build, numbers) -> [Row]: every debuff, whether this build can do it itself, and whether it's ticked
    totals(build, numbers)  -> (AC, AB) the ticked ones take off the enemy
    effective(build, numbers) -> your AB and AC with that added: what a fight really comes down to
    save(build, picks, ac, ab)    -> keep them with the build; picks: {name: "own" or "friend"}

Nothing is ever ticked to start with. The numbers are for a debuff that lands: a saving throw can stop most of them, and a few
that are weaker on a made save say so.

Sources: feat and spell descriptions in the game files (data/feats.json, data/spells.json), and for Curse Song the table on the
wiki's Bard page, read with its merged cells (data/wiki/synergy_notes.md). PGCC test 2d, 2026-11-24: a Bard 20 / Dirgesinger 10's
curse took 3 AB and 5 dodge AC off the target, as the table says for level 28 and up.
Debuffs are added up. Which of them stack with each other isn't tested in game: STACKS says so on screen.
"""

import casting as CA
import damage as DM
import songs as SO
import spells as SP

CURSE_AC = "1-4:0;5-9:1;10-14:2;15-24:3;25-27:4;28-30:5"           # dodge AC, every Curse Song
CURSE_AB = "1-9:1;10-27:2;28-30:3"
STACKS = ("It counts every debuff you tick as landed, and adds them up. Not tested in game yet: whether all of them stack with each "
          "other. An enemy with more dodge AC than the cap of 20 loses less to Curse Song.")


def curse_level(n):
    """The level your Curse Song acts at: your classes', as far as your Perform allows."""
    return SO.level_for_perform(CA.song_level(n.classes, n.feats, curse=True)[0], n.skill("Perform")[0])


def _curse(n):
    lv = curse_level(n)
    return SO.num(SO.at(CURSE_AC, lv)), SO.num(SO.at(CURSE_AB, lv))


def _ten(low, high):
    """Dirgesinger: stronger from 10 levels."""
    return lambda n: high if n.classes.get("Dirgesinger", 0) >= 10 else low


def _hex(ac):
    """Harbinger: 1 per 8 levels, at most 2."""
    def worth(n):
        v = max(0, min(2, n.classes.get("Harbinger", 0) // 8))
        return (v, 0) if ac else (0, v)
    return worth


def _fear(vanguard):
    """Knight: 1, 2 from 8 levels; the Vanguard's doubles at 7."""
    def worth(n):
        k = n.classes.get("Knight", 0)
        double = k >= 7 and n.has("Knight Vanguard")
        v = (2 if k >= 8 else 1) * (2 if double else 1) if double == vanguard else 0
        return v, v
    return worth


def _wrath(protector):
    """Knight: 2 AC; the Protector's also takes 1 AB per 5 Knight levels."""
    def worth(n):
        if n.has("Knight Protector") != protector:
            return 0, 0
        return 2, n.classes.get("Knight", 0) // 5 if protector else 0
    return worth


def _warden(shield):
    """Ranger, Warden path (bb_numbers' Ranger block): 1 + Favored Enemy bonus / 3; the shield's is 1 more from Ranger 24."""
    def worth(n):
        v = 1 + n.fe_bonus() // 3
        return (v + (n.ranger_level() >= 24), 0) if shield else (0, v)
    return worth


# (name, what a friend's best takes off: (AC, AB), what stops it, the feat that gives it, what yours takes off by your levels,
#  or the spells that do it)
ALL = (
    ("Curse Song", (5, 3), "no save, but not on the deaf", "Curse Song", _curse),
    ("Dirge of Terror", (3, 3), "Will save: then only -1 AC and -1 AB", "Dirge of Terror", lambda n: (3, 3)),
    ("Dirge of Woe", (0, 3), "Will save: then only -1 AB", "Dirge of Woe", _ten((0, 2), (0, 3))),
    ("Dirge of Damnation", (2, 0), "Fortitude save", "Dirge of Damnation", _ten((1, 0), (2, 0))),
    ("Oath of Wrath", (2, 0), "no save, but it makes them attack the Knight", "Oath of Wrath", _wrath(False)),
    ("Oath of Wrath (Knight Protector)", (2, 2), "no save, but it makes them attack the Knight", "Oath of Wrath", _wrath(True)),
    ("Knight's Fear", (2, 2), "Will save", "Fear", _fear(False)),
    ("Knight's Fear (Knight Vanguard)", (4, 4), "Will save", "Fear", _fear(True)),
    ("Warden's shield", (4, 0), "no save: whoever a Warden Ranger hits first, with a shield on", "Ranger Path: Warden", _warden(True)),
    ("Warden's torch", (0, 3), "no save: whoever hits a Warden Ranger holding a torch, if it hits them back", "Ranger Path: Warden", _warden(False)),
    ("Holy Sword", (0, 2), "Will save, from a Paladin with Epic Oath of Reckoning", "Epic Oath of Reckoning", lambda n: (0, 2)),
    ("Shatter Guard", (2, 0), "Discipline check, 1 round. High Dex: half their Dex bonus", "Advanced Katas", lambda n: (2, 0)),
    ("Disarm", (0, 10), "Discipline check, 6 seconds", "Disarm", lambda n: (0, 10)),
    ("Massacre", (2, 2), "Will save, around a target a Hemomancer's Massacre kills", "Massacre", lambda n: (2, 2) if n.classes.get("Hemomancer") else (0, 0)),
    ("Hex of Rust", (2, 0), "part of Dark Claim", "Hex of Rust", _hex(True)),
    ("Hex of Hallucination", (0, 2), "part of Dark Claim", "Hex of Hallucination", _hex(False)),
    ("Curse of Doubt", (2, 2), "Bestow Curse, Will save; or Evil Blight, Fortitude save", None, ("Bestow Curse", "Evil Blight")),
    ("Otto's Irresistible Dance", (4, 0), "Will save", None, ("Otto's Irresistible Dance",)),
    ("Doom", (0, 2), "Will save", None, ("Doom",)),
    ("Bane", (0, 1), "Will save", None, ("Bane",)),
    ("Prayer", (0, 1), "no save", None, ("Prayer",)),
    ("Crushing Despair", (0, 2), "Will save", None, ("Crushing Despair",)),
    ("Battletide", (0, 2), "no save, while they're near you", None, ("Battletide",)),
    ("Acid Fog", (0, 2), "no save, while they're in the cloud", None, ("Acid Fog",)),
    ("Eyebite", (0, 2), "Fortitude save", None, ("Eyebite",)),
    ("Hell Inferno", (0, 4), "Reflex save", None, ("Hell Inferno",)),
    ("Bigby's Interposing Hand", (0, 10), "Reflex save", None, ("Bigby's Interposing Hand",)),
    ("Called Shot: Arms", (0, 2), "Discipline check; each one adds another -2", "Called Shot", lambda n: (0, 2)),
)


# one ability in two strengths: only one of the two can be ticked
PAIRS = {"Oath of Wrath": "Oath of Wrath (Knight Protector)", "Knight's Fear": "Knight's Fear (Knight Vanguard)"}
PAIRS.update({b: a for a, b in PAIRS.items()})


class Row:
    def __init__(self, name, ac, ab, about, who, on):
        self.name, self.ac, self.ab, self.about, self.who, self.on = name, ac, ab, about, who, on


def _own(n, d):
    """(AC, AB) this build takes off with it itself, or None when it can't."""
    name, best, about, feat, how = d
    if feat:
        got = how(n) if n.has(feat) else (0, 0)
        return got if any(got) else None
    return best if any(not why for s in how for _, _, why in SP.casters(n.d, n, s)) else None


def saved(build):
    """({name: "own" or "friend"}, extra AC, extra AB) as the player last chose."""
    s = (build.overrides or {}).get("debuffs") or {}
    return dict(s.get("on") or {}), int(s.get("ac") or 0), int(s.get("ab") or 0)


def save(build, picks, ac=0, ab=0):
    ac, ab = (max(0, min(50, int(x or 0))) for x in (ac, ab))
    picks = {d[0]: picks[d[0]] for d in ALL if picks.get(d[0]) in ("own", "friend")}
    for a in [x for x in picks if "(" in x and PAIRS.get(x) in picks]:       # both: the stronger one counts
        del picks[PAIRS[a]]
    if picks or ac or ab:
        build.overrides["debuffs"] = {"on": picks, "ac": ac, "ab": ab}
    else:
        build.overrides.pop("debuffs", None)


def toggle(build, n, name):
    """Tick or untick one. It's yours when the build can do it, else a friend's."""
    picks, ac, ab = saved(build)
    row = next(r for r in listing(build, n) if r.name == name)
    picks.pop(name, None)
    if not row.on:
        picks.pop(PAIRS.get(name), None)               # the same ability from another Knight: one or the other
        picks[name] = row.who
    save(build, picks, ac, ab)


def listing(build, n):
    """Every debuff: yours first. One ticked as a friend's stays a friend's, even once the build can do it."""
    picks, _, _ = saved(build)
    out = []
    for d in ALL:
        own, pick = _own(n, d), picks.get(d[0])
        who = "own" if own and pick != "friend" else "friend"
        ac, ab = own if who == "own" else d[1]
        out.append(Row(d[0], ac, ab, d[2], who, pick == who))
    return sorted(out, key=lambda r: r.who != "own")


def ticked(build, n):
    """[(name, AC, AB)] for what's on the enemy."""
    picks, ac, ab = saved(build)
    out = []
    for d in ALL if picks else ():
        who = picks.get(d[0])
        got = d[1] if who == "friend" else who == "own" and _own(n, d) or (0, 0)
        out.append((d[0], *got))
    return [x for x in out + [("Anything else", ac, ab)] if x[1] or x[2]]


def totals(build, n):
    """(AC, AB) the ticked debuffs take off the enemy."""
    on = ticked(build, n)
    return sum(x[1] for x in on), sum(x[2] for x in on)


EFFECTIVE = "Effective AB and AC"            # its title on the Numbers tab, which also remembers whether it's open


def effective(build, n):
    """([(title, total, [(what, value)])], [note]): your AB and AC with the debuffs on the enemy added. 7 off their AC hits as often
    as 7 more AB would, and 3 off their AB protects like 3 more AC. Your size is already in both (Numbers.stature)."""
    held = [n.weapon_attack(s, double_offhand=x) for _, s, x in DM.slots(n)]
    weapon = next((w for w in held if w), None)
    seq = weapon["seq"] if weapon else n.attack_unarmed()[2]
    on, (less_ac, less_ab), ac = ticked(build, n), totals(build, n), n.ac()[0]
    more = "/".join(f"{int(x) + less_ac:+d}" for x in seq.split("/"))
    rows = [("Effective AB", more, [(f"Your AB ({weapon['weapon'] if weapon else 'unarmed'})", int(seq.split("/")[0]))] +
             [(f"{name}, off the enemy's AC", a) for name, a, _ in on if a]),
            ("Effective AC", str(ac + less_ab), [("Your AC", ac)] + [(f"{name}, off the enemy's AB", b) for name, _, b in on if b])]
    notes = [] if on else ["Nothing is on the enemy, so these are the same as your AB and AC. Tick some under Debuffs to see the difference."]
    notes += [x for x in (DM.about_size(n, "AB and AC").replace(" counts ", " count "),) if x]
    hidden = n.concealment()[0]
    if hidden:
        notes.append(f"Your {hidden}% concealment isn't in this: it's a roll of its own, before your AC.")
    return rows, notes


def words(ac, ab):
    """"-5 AC, -3 AB", or "" for nothing."""
    return ", ".join(f"-{v} {k}" for v, k in ((ac, "AC"), (ab, "AB")) if v)
