"""Critical hits, and damage per round against a target's AC (the user's ideas, 2026-12-18 and 2026-12-20: "People like
to know 'Crits for 200!'").

    weapons(build, numbers)            -> [Weapon]: each weapon's average hit and critical
    per_round(build, numbers, ac, ...) -> Round: every attack's chance to hit and to crit, and the damage a round
    Taken(numbers, ab)                 -> how often an enemy with that AB hits you

What multiplies on a critical (combat logs in "Build tests for Claude", 2026-11-25 to 27):
- The weapon's dice, Str, enhancement and every other flat bonus: Cavalry Hammer x3 hit for 14 to 19 and crit for 53
  (both before the target's 7 damage reduction); unarmed x2 hit for 8 to 10 and crit for 16 to 19.
- Elemental damage, its dice too: a summoned Barbarian's 1 to 10 Electrical was 19, 19 and 21 on criticals.
- Divine Smite: 24 on a hit, 69 on a x3 critical (wiki: it ignores the Weapon Master's critical feats).
What's added once: sneak attack (feat text; log: a Rogue 25's critical sneak did 67), Assassinate (wiki), and massive
criticals, Overwhelming Critical and Thundering Rage's dice, which only come on criticals (user, in game, 2026-12-20:
2d4 massive criticals add 2d4 to a x3 critical, not 6d4; Overwhelming Critical the same).

Headless: the window is dialogs.DamageRound.
"""

import bb_numbers as N

ONCE = ("sneak attack", "only sneak attack", "Assassinate")       # names from N.damage_line that don't multiply
SINGLE = ("Divine Smite", "Assassinate")                          # one attack now and then, not every attack of a round
SINGLE_NOTE = "Divine Smite and Assassinate are left out of the round: they aren't on every attack."
NOT_COUNTED = ("Not counted: the target's damage reduction, resistances and immunities; attacks of "
               "opportunity; one-off attacks (Divine Smite, Assassinate, Spirited Charge, Eviscerate); bleeding over time.")

# The target's concealment (the user, 2027-01-02: most opponents have Improved Invisibility on). Combat logs, December 2026: it's
# rolled on every attack before AC, so natural 20s are lost to it too (1,227 attacks lost, their d20s spread evenly from 1 to 20).
# Blind-Fight (feat text): "gets to reroll its miss chance percentile one time". It works for ranged attacks too: PGCC test 2027-01-02,
# a longbow with Blind-Fight against Improved Invisibility (50%) lost 26 of 106 shots (24.5%; the reroll makes it 25%).
# It starts at 0 everywhere (the user, 2027-01-02): a new player who sees low numbers would think the build is broken.
CONCEALMENT = ((0, "0% (none)"), (10, "10% (Ghostly Visage)"), (20, "20%"), (25, "25% (Ethereal Visage)"), (30, "30% (Blur)"), (40, "40%"),
               (50, "50% (Improved Invisibility, Displacement)"), (80, "80% (Empty Body, ranged attacks only)"))


def is_single(name):
    return name.startswith(SINGLE) or " Assassinate" in name


def is_once(name):
    return name.startswith(ONCE) or "Assassinate" in name


def is_sneak(name):
    return name.startswith(("sneak attack", "only sneak attack"))


def always(text, name):
    """Does a damage line count on every hit, whoever the target is?"""
    return not (text.startswith("only ") or is_once(name) or is_single(name) or name.startswith("Point Blank Shot")
                or " vs " in text or ", if " in text)


class Weapon:
    """A weapon's damage with the lines that count: hit and crit are exact averages."""

    def __init__(self, n, slot, wa, picked, sneak=False, also=()):
        self.n, self.slot, self.wa, self.name = n, slot, wa, wa["weapon"]
        item = "Main hand" if slot == "Other end" else slot
        vs = [] if slot == "Unarmed" else list(n.gear.items[item].vs)         # the gloves' are in extra already
        texts = list(wa["extra"]) + [f"Critical {wa['crit']}"] + vs + list(wa["notes"])
        found = N.damage_lines(texts)
        if picked is None:
            self.lines = [d for x, d in zip(texts, found) if d and (always(x, d[1]) or sneak and is_sneak(d[1]) or d[1] in also)]
        else:
            self.lines = [d for d in found if d and d[1] in picked]
        self.sneaks = any(d and is_sneak(d[1]) for d in found)
        self.ticked = bool(picked)
        self.point_blank = any(name.startswith("Point Blank Shot") for _, name in self.lines)
        self.hit, self.crit = self.averages(self.lines)
        # what each attack of a round does: without the one-off attacks
        self.round_hit, self.round_crit = self.averages([d for d in self.lines if not is_single(d[1])])
        self.plain_hit = self.averages([d for d in self.lines if not is_single(d[1]) and not is_once(d[1])])[0]

    def averages(self, lines):
        """(a normal hit, a critical)"""
        wa = self.wa
        base = N.dice_average(wa["damage"]) + sum(N.dice_average(x.split()[0]) for x in wa.get("shape_dice", []))
        hit = base + sum(v for v, _ in lines)
        crit = base * wa["mult"] + sum(N.dice_average(x) for x, _ in wa["crit_dice"])
        for v, name in lines:
            crit += v * (1 if is_once(name) else wa["base_mult"] if name.startswith("Divine Smite") else wa["mult"])
        return hit, crit


def fights_unarmed(n):
    """Is the build made for its fists? (A mage without a weapon has them too, but nobody wants to read about it.)"""
    return any(n.has(f) for f in ("Brawler", "Pugilist", "Weapon Focus (Unarmed)", "Ki Strike"))


def slots(n):
    """The weapons held: [(name of its ticks, slot, is it a double weapon's other end)]"""
    w = n.gear.weapon("Main hand")
    if w and w["double"]:
        return [("Main hand", "Main hand", False), ("Other end", "Main hand", True)]
    return [("Main hand", "Main hand", False), ("Off hand", "Off hand", False)]


def weapons(build, n, ticks=True, sneak=False):
    """[Weapon] for the weapons held, or your fists. ticks: count the lines ticked on the Numbers tab. False: every line that always
    counts. "auto": the ticks when there are any, else every line that always counts. "both": every line that always counts, and the
    ticked ones. sneak: sneak attack too, without its tick."""
    out = []
    held = [(key, n.weapon_attack(slot, double_offhand=double)) for key, slot, double in slots(n)]
    if not any(wa for _, wa in held):
        held = [("Unarmed", n.unarmed_damage())]
    for key, wa in held:
        if wa:
            picked = list(((build.overrides or {}).get("damage_picks") or {}).get(key) or [])
            out.append(Weapon(n, key, wa, None if ticks in (False, "both") or (ticks == "auto" and not picked) else picked, sneak,
                              picked if ticks == "both" else ()))
    return out


# ---------------------------------------------------------------- a round
def chances(ab, ac, threat):
    """(chance to hit, chance to crit) of one attack: 1 always misses, 20 always hits, and a threat needs a second roll
    that reaches the AC. That roll doesn't fail on a 1 (logs: "Threat Roll: 1 + 39 = 40" was a critical)."""
    hits = [r for r in range(2, 21) if r == 20 or r + ab >= ac]
    confirm = max(0, min(20, 21 - (ac - ab))) / 20
    return len(hits) / 20, sum(1 for r in hits if r >= threat) / 20 * confirm


def gets_through(n, conceal):
    """The share of attacks the target's concealment (a percentage) doesn't stop."""
    lost = conceal / 100
    return 1 - (lost * lost if n.has("Blind-Fight") else lost)


def about_concealment(n, conceal):
    """What the target's concealment does to this build's attacks, in words."""
    if not conceal:
        return ""
    if n.has("Blind-Fight"):
        return f"Blind-Fight rerolls the {conceal}% concealment, so {percent(gets_through(n, conceal))} of your attacks get past it."
    return (f"{conceal}% concealment stops {percent(conceal / 100)} of your attacks. With the Blind-Fight feat it would stop only "
            f"{percent((conceal / 100) ** 2)}.")


def against(ac, conceal, less=0):
    """less: what your debuffs take off the target's AC (debuffs.totals)."""
    return f"against AC {ac}" + (f" (your debuffs make it {ac - less})" if less else "") + (f" and {conceal}% concealment" if conceal else "")


def about_size(n, what):
    """"AC" or "AB" counts your size, which the character sheet leaves out (PGCC 2026-12-25: Small and Large, both ways)."""
    return "".join(f"Your {what} here counts {v:+d} for your {name.split(' stature')[0]} size. Your character sheet doesn't show that."
                   for name, v in n.stature())


class Attack:
    """through: the share of attacks that gets past the target's concealment."""

    def __init__(self, what, ab, ac, threat, hit, crit, share=1.0, can_crit=True, through=1.0):
        self.what, self.ab, self.share = what, ab, share
        self.hits, self.crits = (x * through for x in chances(ab, ac, threat))
        if not can_crit:
            self.crits = 0.0
        self.average = share * ((self.hits - self.crits) * hit + self.crits * crit)


class Round:
    def __init__(self, ac):
        self.ac, self.attacks, self.notes = ac, [], []
        self.damage_known = True

    @property
    def total(self):
        return sum(a.average for a in self.attacks)


def modes(n):
    """{mode: what it does}: the extra-attack modes the build can switch on with what it holds."""
    w = n.gear.weapon("Main hand")
    out = {}
    if w and n.has("Rapid Shot") and set(w["groups"]) <= {"Missile", "Thrown"} and "rossbow" not in w["name"]:
        out["Rapid Shot"] = -2                             # feat text
    if n.has("Flurry of Blows") and (not w or (w["name"] in n.MONK_WEAPONS and "rossbow" not in w["name"]
                                               and w["name"] not in ("Dart", "Sling"))):
        out["Flurry of Blows"] = -1 if n.monk_tier("Martial") >= 5 else -2      # bb_numbers' Monk block
    return out


def extra_attacks(n):
    """[what gives another attack a round], from gear, buffs and classes."""
    out = []
    items = n.gear.all_items() if hasattr(n, "gear") else []
    names = {x.name for x in items}
    worn = next((x.name or x.slot for x in items if any(p.lower() == "haste" for p in getattr(x, "properties", []))), None)
    if "Haste" in names or worn:
        out.append("Haste")
    elif "Blinding Speed" in names:
        out.append("Blinding Speed")
    if "Barbarian Rage" in names and n.has("Thundering Rage"):
        out.append("Thundering Rage")                      # wiki Barbarian page: stacks with Haste
    if any(x.startswith("Bard Song: Selfish Solo") for x in names) and \
            (n.classes.get("Bard", 0) >= 28 or n.has("Rhapsody of Blood")):
        out.append("Selfish Solo")
    if n.classes.get("Spellsword", 0) >= 27 and not n.classes.get("Monk"):
        out.append("Spellsword 27")                        # wiki Spellsword page
    if "True Strike" in names and n.true_strike_attack():
        out.append("True Strike")
    return out


def main_attacks(n):
    """Attacks a round from BAB. Divine Power and Tenser's give a fighter's, up to 4 (buffs.py)."""
    count = n.attacks()
    if any(x.bab_fighter for x in n.gear.all_items()):
        count = max(count, min(4, -(-min(n.level, 20) // 5)))
    return count


def per_round(build, n, ac, on=(), held=None, conceal=0):
    """The Round against a target AC with the lines ticked on the Numbers tab. on: the modes() switched on. held: weapons(), to
    count other lines than the ticked ones, or to work them out only once. conceal: the target's concealment, a percentage."""
    out = Round(ac)
    through = gets_through(n, conceal)
    have = modes(n)
    on = [m for m in have if m in on]
    less = sum(have[m] for m in on)
    extras = on + extra_attacks(n)
    held = weapons(build, n) if held is None else held
    if not held or held[0].slot == "Unarmed":
        unarmed(out, n, ac, less, extras, held[0] if held else None, through)
        return out
    missed = {}                                            # the chance that every attack of a hand misses
    for w in held:
        wa = w.wa
        ab = wa["ab"] + less + (1 if w.point_blank else 0)
        main = w.slot == "Main hand"
        count = main_attacks(n) if main else wa["attacks"]
        more = list(extras) if main else []
        if main and "Crossbow" in w.name and not n.has("Rapid Reload"):
            count, more = 1, []                            # feat text: full attacks need Rapid Reload
            out.notes.append("Without Rapid Reload a crossbow fires once a round.")
        label = w.name + ("" if main else " (other end)" if w.slot == "Other end" else " (off hand)")
        # extra attacks start again at the top AB (combat log, user, 2026-12-20: Sythoril's Halberd with Haste
        # 45/40/35/30/45), each 5 lower than the last (2026-11-27: Brawler with a Potion of Speed 33/28/23/18/33/28/23)
        steps = [(label, i) for i in range(count)] + [(f"{label}: {x}", i) for i, x in enumerate(more)]
        for what, i in steps:
            out.attacks.append(Attack(what, ab - 5 * i, ac, wa["threat"], w.round_hit, w.round_crit, through=through))
            missed[w.slot] = missed.get(w.slot, 1) * (1 - out.attacks[-1].hits)
        if main and n.has("Manyshot") and w.name in ("Longbow", "Shortbow"):
            # Ranger rework post: the second arrow at -5 AB, every 2nd round; feat text: no criticals, no sneak attack
            out.attacks.append(Attack(f"{label}: Manyshot (every 2nd round)", ab - 5, ac, 21, w.plain_hit, 0, 0.5, False,
                                      through))
        if any(is_single(name) for _, name in w.lines):
            out.notes.append(SINGLE_NOTE)
        if not main and n.has("Greater Two-Weapon Fighting"):
            # feat text and wiki Ranger page: once both hands have hit in the round, an off-hand attack at -10 (-5 from Ranger 24)
            out.attacks.append(Attack(f"{label}: Greater Two-Weapon Fighting (if both hands hit)",
                                      ab - (5 if n.ranger_level() >= 24 else 10), ac, wa["threat"], w.round_hit, w.round_crit,
                                      (1 - missed["Main hand"]) * (1 - missed[w.slot]), through=through))
    return out


def unarmed(out, n, ac, less, extras, w, through=1.0):
    """Fists. w: the Weapon, or None in a Druid shape."""
    out.damage_known = w is not None
    top = n.attack_unarmed()[0] + less
    threat, hit, crit = (w.wa["threat"], w.round_hit, w.round_crit) if w else (20, 0, 0)
    # combat logs (user, 2026-11-27): Brawler's attacks come after the normal ones, then Haste's. Not in a shape (feat text)
    more = ["Brawler"] * (n.brawler_attacks()[0] if w else 0) + list(extras)
    steps = [("Unarmed", i) for i in range(main_attacks(n))] + [(f"Unarmed: {x}", i) for i, x in enumerate(more)]
    for what, i in steps:
        out.attacks.append(Attack(what, top - 5 * i, ac, threat, hit, crit, through=through))
    if not w:
        out.notes.append("This shape's damage isn't covered yet, so this shows your chance to hit.")
    elif any(is_single(name) for _, name in w.lines):
        out.notes.append(SINGLE_NOTE)


def best_rounds(build, n, acs, sneak=False, conceal=0, ticks=False):
    """Average damage a round against each AC, with every line that always counts, and Rapid Shot and Flurry of Blows only where
    they add damage. sneak: every hit is a sneak attack. conceal: the target's concealment. ticks: as in weapons(). None when the damage isn't known (some shapes)."""
    held, have = weapons(build, n, ticks=ticks, sneak=sneak), list(modes(n))
    ways = [[m for i, m in enumerate(have) if k >> i & 1] for k in range(1 << len(have))]
    if not per_round(build, n, acs[0], held=held).damage_known:
        return None
    return [max(per_round(build, n, ac, on, held, conceal).total for on in ways) for ac in acs]


# ---------------------------------------------------------------- how often you're hit (the user, 2027-01-02)
TAKEN_NOT_COUNTED = ("Not counted: AC you lose while flat-footed or AC that only works against some enemies, parrying, Deflect Arrows, "
                     "and what a critical or damage reduction does to the damage.")


class Taken:
    """An enemy's attacks on you, each 5 AB lower than the last. rows: [(AB, chance to hit, chance with Blind-Fight)].
    less: what your debuffs take off their AB (debuffs.totals)."""

    def __init__(self, n, ab, less=0, attacks=4):
        self.normal, self.less, self.size = ab, less, about_size(n, "AC")
        ab -= less
        self.ab, self.ac = ab, n.ac()[0]
        self.conceal, self.source = n.concealment()
        self.ranged, self.ranged_source = n.ranged_concealment()
        self.dodges = n.has("Epic Dodge")                  # feat text: "avoids the first attack each round"
        self.rows = [(ab - 5 * i, *self.chance(ab - 5 * i, self.conceal)) for i in range(attacks)]

    def chance(self, ab, conceal):
        """(the chance that one attack hits you, the same with Blind-Fight)"""
        hit, lost = chances(ab, self.ac, 21)[0], conceal / 100
        return hit * (1 - lost), hit * (1 - lost * lost)

    def average(self, blind=False):
        """Hits a round. Epic Dodge avoids the first attack that would hit."""
        every, none = 0, 1
        for row in self.rows:
            every, none = every + row[1 + blind], none * (1 - row[1 + blind])
        return every - (1 - none if self.dodges else 0)

    @property
    def first(self):
        return percent(self.rows[0][1])

    def lines(self):
        """What decides it, in words."""
        out = [f"Your debuffs take {self.less} off their AB: {self.normal} becomes {self.ab}."] if self.less else []
        out += [f"Your AC is {self.ac}." + (f" An enemy with AB {self.ac - 20} or less only hits you on a 20." if self.ac > 20 else "")]
        if self.size:
            out.append(self.size)
        if self.conceal:
            out.append(f"Your {self.conceal}% concealment ({self.source}) stops {percent(self.conceal / 100)} of all attacks, or "
                       f"{percent((self.conceal / 100) ** 2)} if the enemy has Blind-Fight.")
        else:
            out.append("You have no concealment. Improved Invisibility or Displacement (50%) would halve these, for enemies without Blind-Fight.")
        if self.ranged > self.conceal:
            plain, blind = self.chance(self.ab, self.ranged)
            out.append(f"Against ranged attacks it's {self.ranged}% ({self.ranged_source}): their first one hits {percent(plain)}, or "
                       f"{percent(blind)} with Blind-Fight.")
        if self.dodges:
            out.append("Epic Dodge: you avoid the first attack that would hit you each round. It's counted in the hits a round.")
        return out

    def round_text(self):
        plain, blind = self.average(), self.average(True)
        return f"About {plain:.1f} of {len(self.rows)} attacks hit you each round" + \
            (f", or {blind:.1f} if the enemy has Blind-Fight" if self.conceal else "") + "."


def enemy_ab(build):
    """The enemy's AB the player last chose, or None."""
    return (build.overrides or {}).get("enemy_ab")


def save_enemy_ab(build, ab):
    if ab:
        build.overrides["enemy_ab"] = int(ab)
    else:
        build.overrides.pop("enemy_ab", None)


def setup(build):
    """What the player last chose: (target AC or None, modes on)."""
    s = (build.overrides or {}).get("round") or {}
    return s.get("ac"), list(s.get("on") or [])


def target_concealment(build):
    """The target's concealment the player last chose, a percentage."""
    return int(((build.overrides or {}).get("round") or {}).get("conceal") or 0)


def save_setup(build, ac, on, conceal=0):
    build.overrides["round"] = {"ac": int(ac), "on": list(on), **({"conceal": int(conceal)} if conceal else {})}


def percent(x):
    return f"{100 * x:.0f}%"


def short(w):
    """"about 57 a normal hit, 171 a critical\""""
    return f"about {int(w.hit)} a normal hit, {int(w.crit)} a critical"
