"""What each class brings besides the plain numbers (caster levels, songs, mounts, dragon breath...), for the Numbers
tab and the spreadsheet. No tkinter here."""
import rules as R
import casting as CA


def _cavalier(n, block, link):
    """Spirited Charge tier, mounts, bull rush (cavalier.py)."""
    import cavalier as CV
    cls = n.classes
    cav = cls.get("Cavalier", 0)
    t = CV.tier(cav)
    race = (n.p.race() or {}).get("name", "")
    armour = n.gear.armour_base() if hasattr(n, "gear") and n.gear.worn("Armour") else 0
    lines = [("Spirited Charge", f"tier {[1, 4, 7, 10].index(t[0]) + 1}: mounted +{t[1]} AB, on foot +{t[2]} AB and "
                                 f"+40% speed, non-cavalry weapons +{t[3]} AB; daze / stun / bull rush {t[4]:g} s")]
    mt = CV.mount_tier(cls)
    ov = getattr(n.p.b, "overrides", None) or {}
    steed = CV.summon_mount(race, R.race_family(race) or "", cls, armour)
    if steed:
        shown = ov.get("mount") or steed
        lines.append(("Summon Mount", f"{shown} ({['', 'Common, 120%', 'Rare, 130%', 'Unique, 140%'][mt]} speed; "
                                      f"{CV.armour_kind(armour)}); cooldown {CV.mount_cooldown(cav)} min"
                                      + (f" - your pick (Build Buddy: {steed})" if ov.get("mount") else "")))
    sp = CV.special_steed(race, cls, getattr(n.p.b, "alignment", None))
    if sp or ov.get("special_steed"):
        shown = ov.get("special_steed") or sp
        lines.append(("Special Steed", shown + (f" - your pick (Build Buddy: {sp or 'none'})"
                                                if ov.get("special_steed") else "")))
    if hasattr(n, "gear"):
        lines.append(("Bull rush", f"{CV.bull_rush(n.mods['Str'], n.size, armour, cav)} vs the target's "
                                   "Str mod + size + armour + 1d20"))
    block("Cavalier", cav, lines, ["Spirited Charge damage is on each weapon (Gear / Numbers). "
                                   "Charge damage tested in game; mounts from the wiki."])
    link("steed", "Wrong steed? Pick your own...")


def _knight(n, block):
    """Knight abilities by tradition (wiki Knight page): cooldowns, Fear DC and penalties, Heroic Shield, Final Stand."""
    kn = n.classes.get("Knight", 0)
    path = next((p for p in ("Valiant", "Protector", "Vanguard") if f"Knight {p}" in n.feats), None)
    fast = {"Valiant": "Rallying Cry", "Protector": "Inspire Courage", "Vanguard": "Fear"}.get(path)
    cds = []
    for ab, lv in (("Heroic Shield", 1), ("Rallying Cry", 1), ("Inspire Courage", 2), ("Fear", 3),
                   ("Oath of Wrath", 4), ("Final Stand", 5)):
        if kn >= lv:
            cds.append(f"{ab} {5 if ab == 'Heroic Shield' else 1.5 if ab == fast else 3:g}")
    lines = [("Tradition", (f"Knight {path}" if path else "none picked yet") + " - all Knight abilities are "
                           "extraordinary: they can't be dispelled"),
             ("Cooldowns (minutes)", ", ".join(cds))]
    lines.append(("Heroic Shield", f"your Ward: {5 + kn // 2}% immunity to all damage types, 1/+1 DR (4 hours)"))
    if kn >= 3:
        best = max(n.skill("Leadership")[0], n.skill("Intimidate")[0])
        pen = (2 if kn >= 8 else 1) * (2 if path == "Vanguard" and kn >= 7 else 1)
        lines.append(("Fear", f"Will DC {10 + kn + best // 3} (10 + Knight + best of Leadership / Intimidate {best} / 3); "
                              f"failed: -{pen} AC, AB and saves, {5 * (kn // 4)}% spell failure"))
    if kn >= 5:
        extra = {"Valiant": "; Valiant 10: +10 regeneration 1 turn",
                 "Protector": "; Protector 10: 20% elemental immunity, 5/+10 DR 1 turn",
                 "Vanguard": "; Vanguard 10: enemies immobilized 1 round, no save"}.get(path, "") if kn >= 10 else ""
        lines.append(("Final Stand", f"allies healed {kn}d8 + 1d8 per 5% missing HP (Ward x1.5){extra}"))
    block("Knight", kn, lines, ["Rallying Cry, Inspire Courage, Oath of Wrath, Heroic Shield and Final Stand "
                                "are in Buffs."])


def _race(n, block):
    """What the race gives besides plain numbers: innate powers, notes (an award subrace's too)."""
    for it in n.race_items():
        lines = [("Innate", x[8:]) for x in it.notes if x.startswith("Innate: ")]
        lines += [("Vulnerable", x) for x in it.vulnerable]
        notes = [x for x in it.notes if not x.startswith("Innate: ")]
        if any((it.immunities, it.resist, it.dr, it.sr, it.regen, it.saves_vs)):
            notes.append("Its resistances and the like are under Other.")
        if any(set(t) - {"award", "feats", "bloodlines", "regen", "regen_per", "regen_source"} and not t.get("checked")
               for t in n.p.race_traits()):
            notes.append("The race's extras are from the wiki; not compared in game yet.")
        block(f"Race: {it.name}", "", lines, notes)


def draw(n, block, link=lambda what, text: None, companion=True):
    """Caster level per spellbook, the highest spell level each class can cast, song levels, and each class's own lines.
    block(title, total, [(what, value)], [notes]) is called for each; link(what, text) where the window offers a choice
    ("totem", "path", "blood", "steed"). companion=False leaves the animal companion out: the window and the web version have a
    card for it (companions.Table.card)."""
    cls, feats = n.classes, n.feats
    _race(n, block)
    for k, (cl, parts, notes) in CA.all_caster_levels(cls, feats).items():
        block(f"Caster level: {k} spells", cl, parts, notes)
    sl = CA.spell_levels(cls, n.ab)
    if sl:
        lines = []
        for k, by_level, a, score, best in sl:
            if best < 0:
                lines.append((k, f"none: {a} {score}, needs {a} {10 + max(0, by_level)} for level {max(0, by_level)} spells"))
            elif best < by_level:
                lines.append((k, f"up to level {best} (level {by_level} by class level; {a} {score}, "
                                 f"needs {a} {10 + by_level} for level {by_level})"))
            else:
                lines.append((k, f"up to level {best}" + (f" ({a} {score})" if by_level else "")))
        block("Highest spell level", "", lines, ["Casting a level N spell needs the casting ability at 10 + N."])
    aq, aq_parts = CA.arcane_quiver(cls)
    if aq:
        hard_mods = {a: R.mod(v) for a, v in n.hard.items()}
        block("Arcane Quiver level", aq, aq_parts, CA.arrows(aq, hard_mods) +
              [f"Arrow recharge: {5 * max(0, hard_mods['Int'])}% faster (5% per hard Int modifier)."])
    if n.domain_lines():
        block("Cleric domains", "", n.domain_lines(), ["Skill bonuses are in the skills."])
    if cls.get("Cavalier"):
        _cavalier(n, block, link)
    if cls.get("Knight"):
        _knight(n, block)
    if n.warlock_lines():
        block("Warlock", cls.get("Warlock", 0), n.warlock_lines(), ["Pact passives and Eldritch Carapace are in Other."])
    if n.swashbuckler_lines():
        block("Swashbuckler", cls.get("Swashbuckler", 0), n.swashbuckler_lines(),
              ["Grace, Swashbuckler Dodge, Elegant / Insightful Strike and Panache are in saves, AC, attacks and skills."])
    if n.spellsword_lines():
        block("Spellsword", cls.get("Spellsword", 0), n.spellsword_lines(),
              ["Weave Affinity, Bladesinger shield AC and spell failure are in AB / AC; imbues are in Buffs."])
    if n.specialist_lines():
        block("Specialist", cls.get("Specialist", 0), n.specialist_lines(), ["Every skill is a class skill."])
    if n.wizard_lines():
        block("Wizard", cls.get("Wizard", 0), n.wizard_lines(), ["The epic caster level (+3 at 21-27) is in the caster level above."])
    if n.sorcerer_lines():
        block("Sorcerer", cls.get("Sorcerer", 0), n.sorcerer_lines(),
              ["Inficasting, Shadow Mage and Dragon Disciple caster levels are in the caster level above."])
    if n.shifter_lines():
        block("Shifter", cls.get("Shifter", 0), n.shifter_lines(), ["Needs a DM token."])
    if n.shadowdancer_lines():
        block("Shadowdancer", cls.get("Shadowdancer", 0), n.shadowdancer_lines(),
              ["One With Shadow is in Hide / Move Silently; Shadow Evade is in Buffs."])
    if n.rogue_lines():
        block("Rogue", cls.get("Rogue", 0), n.rogue_lines(),
              ["Sneak attack, Lightly Armored AC, specialty AB and the leaving-stealth AB are in attacks and AC."])
    if n.ranger_lines():
        block("Ranger", cls.get("Ranger", 0), n.ranger_lines(),
              ["The Great Ranger Migration (news post, 2026-11-05). Skirmisher shield AC is in AC; Marksman +2 in damage."])
    if n.pale_master_lines():
        block("Pale Master", cls.get("Pale Master", 0), n.pale_master_lines(),
              ["Caster level: Pale Master / 2 (necromancy in full) is in the caster level above."])
    if n.paladin_lines():
        block("Paladin", cls.get("Paladin", 0), n.paladin_lines(),
              ["Oath AB, divine damage and skill are in the attacks and skills; Divine Smite is on each weapon."])
    if n.monk_lines():
        block("Monk", cls.get("Monk", 0), n.monk_lines(),
              ["Ki Barrier, Ki Strike, Martial AB, soft saves, Spirit Shield SR, Bone / Skin / Flesh and Mental "
               "Fortress are in AC, attacks, saves and Other."])
    block("Sprint and tricks", "", n.sprint_lines(), ["From the wiki's Feat changes page; Sprint's cooldown starts with the sprint."])
    if n.loremaster_lines():
        block("Loremaster", cls.get("Loremaster", 0), n.loremaster_lines(),
              ["Caster level +1 at Loremaster 3, 4 and 5 is in the caster level above (it counts vs dispels too)."])
    sl, bk = n.scroll_lore()
    if bk:
        block("Lore for scrolls", sl, [("Lore", sl + bk - bk // 2), ("Bardic Knowledge counts half", -(bk - bk // 2))])
    fi = cls.get("Fighter", 0)
    if fi >= 2:
        con = max(0, n.mods["Con"])
        lines = [("Second Wind", f"heals {fi * con} HP (Fighter {fi} x Con {con}), every 10 minutes")]
        if fi >= 10:
            lines.append(("Field Maintenance", f"{fi // 10} durability back on weapon, shield, armour, helmet, bracers per rest"))
        lines.append(("Armored Vigil", "rest in heavy armour" if fi >= 10 else "rest in medium armour" if fi >= 3 else "-"))
        block("Fighter", fi, lines)
    if cls.get("Druid"):
        import shapes
        totem = (getattr(n.p.b, "overrides", None) or {}).get("totem")
        boon = shapes.TOTEMS.get(totem, {})
        desc = ", ".join([f"{k} {v:+d}" for k, v in list(boon.get("hard", {}).items()) + list(boon.get("soft", {}).items())]
                         + [f"{k} +{v}" for k, v in boon.get("skills", {}).items()] + boon.get("notes", []))
        lines = [("Totem", f"{totem}: Str, Dex, Con -4; {desc}" if totem else "none (a Totem Druid's bargain: optional)")]
        if totem and shapes.totem_shape(cls["Druid"]):
            s, ac, hp = shapes.totem_shape(cls["Druid"])
            lines.append(("Totem shape", f"Str / Dex / Con {s}, +{ac} dodge AC, {hp} temporary HP (Buffs)"))
        block("Druid", cls["Druid"], lines, ["Shapes are in Buffs: Totem, Elemental (Huge 16, Elder 20, Monolithic 28 "
                                             "pure Druid) and Plant (Epic Plant Shape)."])
        link("totem", ("Change totem..." if totem else "Totem Druid? Pick your totem..."))
    import companions as CP
    if companion and CP.level_of(cls) and getattr(n.p, "b", None):
        t = CP.Table(n, n.p.b)
        mine = t.card()
        block("Animal companion", f"level {t.level}", [(f"Your {mine['animal']}", ", ".join(f"{a} {b}" for a, b in mine["tiles"]))]
              * bool(mine["animal"]) + [(who, f"{seq}, {dmg} damage") for who, seq, dmg in mine["foes"]] + [(job, f"{who}: {why}") for job, who, why in t.best()],
              [f"With {t.s['style']} training, against AC {t.s['ac']}." if t.training else f"Against AC {t.s['ac']}."] + ([t.buffed()] if t.on else []) + ([t.warning] if t.warning else []))
    if cls.get("Wizard") or cls.get("Sorcerer"):
        ap = (getattr(n.p.b, "overrides", None) or {}).get("arcane_path")
        link("path", (f"Path: {ap}" + (" (Shadow Magic at 2)" if ap == "Shadow Mage" else "") + ". Change..."
                                if ap else "Shadow Mage / Wild Mage path? Pick it..."))
    dd = cls.get("Dragon Disciple", 0)
    if dd:
        blood = (getattr(n.p.b, "overrides", None) or {}).get("dd_bloodline")
        elem = R.RDD_BLOODLINES.get(blood, "")
        lines = [("Bloodline", f"{blood} ({elem})" if blood else "not picked yet")]
        if dd >= 3:
            lines.append(("Dragon Breath", f"{15 * dd + dd}-{15 * dd + 4 * dd} {elem + ' ' if elem else ''}damage "
                                           f"({dd} x 15 + {dd}d4), "
                                           f"DC {10 + dd + n.mods['Cha']} (10 + level + Cha modifier); every 10 min"))
        lines.append(("Draconic armour", f"+{R.rdd_natural_ac(dd)} AC (stacks with Barkskin and everything)"))
        if dd >= 9:          # Sythoril (user): sheet Climb 12, "Your current skill is: 41" = 12 + Dex -1 + 30
            climb = n.skill("Climb")[0] + n.mods["Dex"] + n.level
            lines.append(("Winged", f"climbing at {climb} in Arelith's climb checks (Climb {n.skill('Climb')[0]} + Dex "
                                    f"{n.mods['Dex']:+d} + {n.level} hit dice; the sheet shows only the Climb)"))
        if dd >= 10:
            lines.append(("Half-dragon", f"immune to {elem.lower() if elem else 'your bloodline element'}, "
                                         "paralysis and sleep; darkvision"))
        block("Dragon Disciple", dd, lines,
              ["Needs a Major Award at creation (Kobolds: 30 RPB and an NPC in the Underdark instead).",
               "Pick your bloodline (-path) before level 2. 9+ levels must be kept on a relevel."])
        link("blood", ("Change bloodline..." if blood else "Pick your bloodline..."))
    if cls.get("Bard") or "Bard Song" in feats:
        full, parts, _ = CA.song_level(cls, feats)
        gear = getattr(n, "gear", None)
        lvl = CA.armour_song_level(full, gear)
        if lvl < full:
            parts = parts + [(CA.HEAVY_SONG, lvl - full)]
        sung = {s: CA.armour_song_level(CA.song_with_bonus(s, cls, feats)[0], gear) for s in CA.SONG_CLASS}
        rounds = CA.song_rounds(lvl, feats)
        bonus = [f"{s}: level {sung[s]} ({c} levels count)"
                 for s, c in CA.SONG_CLASS.items() if cls.get(c) and sung[s] > lvl]
        uses, uparts = CA.song_charges(cls, feats)
        use_txt = f"{uses} uses (" + ", ".join(f"{w} {v}" for w, v in uparts) + ")"
        block("Bard Song level", lvl, parts,
              [f"Lasts {rounds} rounds ({rounds * 6 // 60} min {rounds * 6 % 60} s)", use_txt,
               f"One use comes back every {CA.mins(CA.song_cooldown(lvl, feats))}"
               + ("" if any(f in feats for f in CA.COOLDOWN_FEATS) else
                  " (Extra Music, Skill Focus (Perform) or Artist: 3 min less)")] + bonus
              + (["Song of the Heart: every song one tier stronger (in the Buffs list)"] if "Song of the Heart" in feats else [])
              + (["Heavy armour or a tower shield: 3 levels lower (from the wiki; not compared with and without in game yet)"] if lvl < full else []))
        clvl, cparts, _ = CA.song_level(cls, feats, curse=True)
        cbonus = [f"{s}: level {CA.song_with_bonus(s, cls, feats, True)[0]} ({c} levels count)"
                  for s, c in CA.CURSE_CLASS.items() if cls.get(c) and CA.song_with_bonus(s, cls, feats, True)[0] > clvl]
        cuses, cuparts = CA.song_charges(cls, feats, curse=True)
        perform = n.skill("Perform")[0] if "Perform" in n.d.skill_by_name else 0
        block("Curse Song level", clvl, cparts,
              ["The game's debug line shows only the Bard part; the curse acts at this level (tested).",
               f"{cuses} uses (" + ", ".join(f"{w} {v}" for w, v in cuparts) + "), one back every "
               + CA.mins(CA.song_cooldown(clvl, feats, curse=True, classes=cls)),
               f"Lich Lyrics DC {CA.lich_lyrics_dc(clvl, R.mod(n.ab['Cha']), perform)} "
               f"(level / 2 + Cha modifier / 2 + Perform {perform} / 5)"] + cbonus
              + ([f"Memento Mori: +{cls['Dirgesinger']}d4 Entropy on every target ({cls['Dirgesinger']}d6 vs undead)"]
                 if cls.get("Dirgesinger", 0) >= 2 else []))
