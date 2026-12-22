"""The level-up guide: a build written out as the steps you click in the PGCC, in the game's order.

The game's order (the user, PGCC 2026-12-18):
- Creation: race (and subrace; not an award race), alignment, class, ability scores, level 1 skills, level 1 feats.
  Then you spawn in, and a dialogue offers the award race (with its Heritage), Bloodline and Gifts.
- Everything picked at level 1 is permanent: a -relevel takes you back to level 1 and keeps those.
- A level-up: class, ability increase (every 4th level), skills, then feats. Skills come first, so a feat's skill
  requirement can be met on the same level.
- Unspent skill points can be saved for a later level.
- A general and a bonus feat on one level share one window: the first pick is the general feat, then only the
  bonus feats are left for the second.
- Spells are the second-to-last screen; the familiar, for a class that has one, is the last (the user, PGCC
  2026-12-22).
- A Wizard picks 3 + Int bonus level 1 spells at Wizard 1 (7 with Int 18), then 2 at every Wizard level after, of any
  spell level it can cast (the user, PGCC 2026-12-22). Cantrips are all known.

Skills: a build stores only its final ranks, so the guide plans each level's spending (plan_skills)."""
import rules as R


def creation_scores(p):
    """The ability scores the creation screen shows: point-buy plus the subrace's changes (not an award race's or
    a Gift's: those come after you spawn in)."""
    r = p.race() or {}
    return {a: p.b.base.get(a, 8) + (r.get("abilities") or {}).get(a, 0) for a in R.ABILITIES}


def _class_skill(p, sid, lv):
    cid, _ = p.class_level_at(lv)
    return cid is not None and sid in p.d.classes[cid]["class_skill_ids"]


def plan_skills(p):
    """Spend each level's points towards the build's final ranks.
    Returns ({level: [(skill, +n, ranks after)]}, {level: points saved after}, {skill: ranks short}).

    1. Skill requirements first (a feat or prestige class needing ranks), earliest due first.
    2. Then the skills that are class skills at this level (1 point a rank, up to level + 3), those with the fewest
       class-skill levels left first.
    3. A skill that's cross-class now waits for a later level where it's a class skill, if that level can still
       reach its ranks; otherwise it's bought now at 2 points a rank (up to (level + 3) / 2).
    What's left is saved for later."""
    last = p.last_level()
    want = {}
    for name, rk in (p.b.skills or {}).items():
        s = p.d.skill_by_name.get(name)
        if s and rk > 0:
            want[s["id"]] = rk
    reqs = sorted(p.skill_requirements())
    for due, sid, rk, what in reqs:            # a requirement the final ranks forgot still has to be met
        want[sid] = max(want.get(sid, 0), rk)
    have = {sid: 0 for sid in want}
    spent, saved = {}, {}
    pool = 0

    def buy(sid, lv, upto):
        nonlocal pool
        cls = _class_skill(p, sid, lv)
        cap, cost = (lv + 3, 1) if cls else ((lv + 3) // 2, 2)
        n = 0
        while have[sid] < min(upto, cap) and pool >= cost:
            have[sid] += 1
            pool -= cost
            n += 1
        if n:
            d = spent.setdefault(lv, {})
            d[sid] = d.get(sid, 0) + n

    for lv in range(1, last + 1):
        pool += p.skill_points_at(lv)
        for due, sid, rk, what in reqs:
            if due >= lv:
                buy(sid, lv, rk)
        later = {sid: [x for x in range(lv + 1, last + 1) if _class_skill(p, sid, x)] for sid in want}
        now = sorted((sid for sid in want if _class_skill(p, sid, lv)), key=lambda s: (len(later[s]), s))
        for sid in now:
            buy(sid, lv, want[sid])
        for sid in sorted(want):
            if _class_skill(p, sid, lv) or have[sid] >= want[sid]:
                continue
            if later[sid] and later[sid][-1] + 3 >= want[sid]:
                continue                       # cheaper later, in a class that has it
            buy(sid, lv, want[sid])
        saved[lv] = pool
    name = {sid: p.d.skills[sid]["name"] for sid in want}
    out = {}
    run = {sid: 0 for sid in want}
    for lv in sorted(spent):
        rows = []
        for sid, n in sorted(spent[lv].items(), key=lambda x: name[x[0]]):
            run[sid] += n
            rows.append((name[sid], n, run[sid]))
        out[lv] = rows
    short = {name[sid]: want[sid] - have[sid] for sid in want if have[sid] < want[sid]}
    return out, saved, short


_EVERYONE = {}
CORE = ("Barbarian", "Bard", "Cleric", "Druid", "Fighter", "Monk", "Paladin", "Ranger", "Rogue", "Sorcerer", "Wizard")


def everyone_gets(d):
    """Feats every class grants at its level 1 (Pray, Player AI Menu, Mount Actions...): not worth listing."""
    if "x" not in _EVERYONE:
        sets = [{f["id"] for f in k.get("feats", []) if f.get("how") == "granted" and f.get("level") == 1}
                for k in d.classes.values() if k["name"] in CORE]
        sets = [x for x in sets if x]
        count = {}
        for x in sets:
            for f in x:
                count[f] = count.get(f, 0) + 1
        _EVERYONE["x"] = {f for f, c in count.items() if c >= 0.8 * len(sets)}     # nearly every class
    return _EVERYONE["x"]


def new_feats(p, lv):
    """The feats this level grants that you didn't have: not repeats (a second class's proficiencies) or the ones
    every class gets."""
    before = set()
    for x in range(1, lv):
        before.update(p.granted_at(x))
        before.update(p.b.levels[x - 1]["feats"].values())
    skip = everyone_gets(p.d)
    return [f for f in p.granted_at(lv) if f not in before and f not in skip]


def _feat(p, fid):
    return p.d.feat_name(fid) if fid is not None else None


def steps(p):
    """[(key, title, [lines], warn)] - key 0 is character creation, 31 is after spawning in, 1-30 the level-ups
    (level 1 is part of creation, so it isn't repeated)."""
    b, d = p.b, p.d
    last = p.last_level()
    skills, saved, short = plan_skills(p)
    r = p.race()
    tmpl, her = p.template(), p.heritage()
    out = []

    def skill_lines(lv):
        rows = [f"  {n} +{k}  (now {t})" for n, k, t in skills.get(lv, [])]
        left = saved.get(lv, 0)
        if left and lv == last:
            rows.append(f"  {left} point{'s' if left != 1 else ''} left over: your plan doesn't use them.")
        elif left:
            rows.append(f"  Save {left} point{'s' if left != 1 else ''} for later.")
        return rows or ["  Nothing to buy: save all your points."]

    def feat_lines(lv):
        picks = b.levels[lv - 1]["feats"] if lv <= len(b.levels) else {}
        slots = p.slots_at(lv)
        rows = []
        gen = [k for k, kind, _ in slots if kind == "general"]
        bon = [k for k, kind, _ in slots if kind == "bonus"]
        for k in gen:
            rows.append(f"  {'General' if k == 'general' else 'Extra (race)'} feat: {_feat(p, picks.get(k)) or '(not picked yet)'}")
        for k in bon:
            rows.append(f"  Bonus feat: {_feat(p, picks.get(k)) or '(not picked yet)'}")
        if gen and bon:
            rows.append("  (One window: pick the general feat first, then the bonus feat from what's left.)")
        free = [d.feat_name(x) for x in new_feats(p, lv)]
        if free:
            rows.append("  You get: " + ", ".join(free))
        return rows

    def wizard_lines(lv):
        """A Wizard's free spells at this level-up (the user, PGCC 2026-12-22)."""
        cid, n = p.class_level_at(lv)
        if cid is None or d.classes[cid]["name"] != "Wizard":
            return []
        if n == 1:
            score = (creation_scores(p) if lv == 1 else p.abilities(lv))["Int"]
            k = max(0, 3 + (score - 10) // 2)
            return ["Spells to learn:", f"  Pick {k} level 1 spells for your spellbook (3 + your Int bonus, with Int {score}). "
                    "You know every cantrip."]
        return ["Spells to learn:", "  Pick 2 new spells for your spellbook, of any spell level you can cast."]

    def familiar_lines(lv):
        """The last screen of a Wizard's or Sorcerer's first level: the familiar (the user, PGCC 2026-12-22)."""
        cid, n = p.class_level_at(lv)
        return ["Familiar: pick its type (the last screen)."] if cid is not None and n == 1 and \
            d.classes[cid]["name"] in ("Wizard", "Sorcerer") else []

    def spell_lines(lv):
        rows = wizard_lines(lv)
        for k, n, names in p.spells_learned(lv):
            left = n - len(names)
            more = f"{left} {'more ' if names else ''}to pick" if left else ""
            rows.append(f"  {'Cantrips' if k == 0 else f'Level {k}'}: " + ", ".join(names + ([more] if more else [])))
        if rows and rows[0] == "Spells to learn:":
            return rows
        return ["Spells to learn:"] + rows if rows else []

    # ---- character creation
    lines = []
    if r:
        lines.append(f"Race: {r['name']}" + (f"  (the {tmpl[0]} award comes after you spawn in)" if tmpl else ""))
    lines.append(f"Alignment: {R.ALIGNMENT_NAMES.get(b.alignment, b.alignment) if b.alignment else '(not picked yet)'}")
    cid, _ = p.class_level_at(1)
    if cid is not None:
        cname = d.classes[cid]["name"]
        lines.append(f"Class: {cname}")
        if cname == "Cleric" and b.domains:
            lines.append(f"  Domains: {', '.join(b.domains)}")
        if cname == "Wizard" and b.school:
            lines.append(f"  School: {b.school}")
    sc = creation_scores(p)
    lines.append("Ability scores (as the screen shows them, with your race):")
    lines.append("  " + "  ".join(f"{a} {sc[a]}" for a in R.ABILITIES))
    if not b.skills:
        lines.append("No skills planned yet (the Skills tab): the guide only buys what your feats and classes need.")
    lines.append("Skills (level 1):")
    lines += skill_lines(1)
    lines.append("Feats (level 1):")
    lines += feat_lines(1)
    lines += spell_lines(1) + familiar_lines(1)
    out.append((0, "Character creation", lines,
                "Everything you pick here is permanent: a relevel takes you back to level 1 and keeps it."))

    # ---- after spawning in
    lines = []
    if tmpl:
        lines.append(f"Award race: {tmpl[0]} ({tmpl[1].get('award', 'an award')})")
    if her:
        lines.append(f"  Heritage: {her[0]}")
    if p.bloodline_name():
        lines.append(f"Bloodline: {p.bloodline_name()}")
    for i, g in enumerate(b.gifts or [], 1):
        lines.append(f"Gift {i}: {g}")
    if b.deity:
        lines.append(f"Deity: {b.deity}")
    if lines:
        out.append((31, "After you spawn in", ["The welcome dialogue offers these:"] + lines, ""))

    # ---- level-ups
    for lv in range(2, last + 1):
        cid, n = p.class_level_at(lv)
        if cid is None:
            break
        lines = [f"Class: {d.classes[cid]['name']} (now {d.classes[cid]['name']} {n})"]
        inc = b.levels[lv - 1].get("increase")
        if lv % 4 == 0:
            lines.append(f"Ability increase: {inc or '(not picked yet)'}")
        lines.append("Skills:")
        lines += skill_lines(lv)
        fl = feat_lines(lv)
        if fl:
            lines.append("Feats:")
            lines += fl
        lines += spell_lines(lv) + familiar_lines(lv)
        out.append((lv, f"Level {lv}  ·  {d.classes[cid]['name']} {n}", lines, ""))

    if short:
        out.append((32, "Skills that don't fit", [f"  {k}: {v} rank{'s' if v != 1 else ''} short of your plan"
                                                  for k, v in sorted(short.items())] +
                    ["Cross-class ranks cost 2 points, and each level caps a skill at level + 3. "
                     "Lower these in Skills, or take a class that has them as class skills earlier."],
                    "Your planned skills can't all be bought level by level."))
    # creation, then the after-spawn step, then the level-ups
    return sorted(out, key=lambda x: (0 if x[0] == 0 else 1 if x[0] == 31 else 2 if x[0] < 31 else 3, x[0]))


def as_text(p):
    rows = [f"Level-up guide: {p.b.name or 'build'}", ""]
    for key, title, lines, warn in steps(p):
        rows.append(title.upper() if key in (0, 31, 32) else title)
        if warn:
            rows.append(f"! {warn}")
        rows += lines
        rows.append("")
    return "\n".join(rows)
