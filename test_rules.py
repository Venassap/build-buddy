"""Build Buddy's rules checked against the five builds tested in the PGCC (data\\tests\\).

Run: python test_rules.py   (prints each check and ends with "N passed, M failed")
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as R
import importer as I
import bb_numbers as N
import casting as CA

D = R.GameData()
COMP = json.load(open(os.path.join(HERE, "data", "builds", "arelith_build_compendium.json"), encoding="utf-8"))
passed = failed = 0


def check(what, got, want):
    global passed, failed
    ok = got == want
    passed, failed = passed + ok, failed + (not ok)
    print(("ok    " if ok else "FAIL  ") + what + ("" if ok else f": got {got!r}, want {want!r}"))


def tab(title_part, name):
    for s in COMP["sheets"].values():
        if title_part in s["title"]:
            for t in s["tabs"]:
                if t["name"] == name:
                    return t["rows"]
    raise KeyError(title_part)


def load(title, tab_name, race, base, gifts, skills_file=None):
    b, notes = I.from_rows(D, tab(title, tab_name), title, D.race_by_name[race]["id"])
    b.base, b.gifts = base, gifts
    if skills_file:
        js = json.load(open(os.path.join(HERE, "data", "tests", skills_file), encoding="utf-8"))
        b.skills = js["build"].get("skill_ranks", {})
    return R.Planner(D, b), notes


def errors(p):
    return sorted(x.text.split(":")[0] + f" @{x.level}" for x in p.problems() if x.kind == "error")


# Wizard 22 / Loremaster 5 / Specialist 3 (Human)
p, notes = load("Enchantment Wizard", "Enchanter", "Human",
                {"Str": 9, "Dex": 16, "Con": 14, "Int": 17, "Wis": 8, "Cha": 8},
                ["Gift of Endurance", "Gift of Learning"], "pgcc_wiz22_lm5_spec3.json")
check("Wizard point buy", p.point_buy_used(), 30)
check("Wizard BAB 30", p.bab(30), 16)
check("Wizard base saves", p.base_saves(30), (11, 14, 19))
check("Wizard Int 30 (hard)", p.abilities(30)["Int"], 26)
check("Wizard skill points", p.skill_points_total(), 339)
check("Wizard skill points spent", p.skill_cost(), 306)
check("Wizard: no errors", errors(p), [])

# Fighter 26 / Loremaster 4 (Human)
p, notes = load("Fighter 26 Loremaster", "Page 1", "Human",
                {"Str": 17, "Dex": 9, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
                ["Gift of Might", "Gift of Endurance"], "pgcc_fighter26_lm4.json")
check("Fighter BAB 30", p.bab(30), 25)
check("Fighter base saves", p.base_saves(30), (17, 11, 11))
check("Fighter Str 30 (hard, Great + Legendary)", p.abilities(30)["Str"], 28)
check("Fighter skill points", p.skill_points_total(), 280)
check("Fighter skill points spent", p.skill_cost(), 280)
check("Fighter: no errors", errors(p), [])

# Cleric 27 / Bard 3 (Human): the guide's two errors the user found in the PGCC
p, notes = load("Cleric(27), Bard(3) STR", "Standard B.Cleric", "Human",
                {"Str": 15, "Dex": 8, "Con": 14, "Int": 14, "Wis": 16, "Cha": 8},
                ["Gift of Might", "Gift of Insight"])
check("Cleric BAB 30", p.bab(30), 20)
check("Cleric skill points", p.skill_points_total(), 237)
# the WF at 3 (the Path's level: no proficiency yet - PGCC, the user 2026-12-16) is now moved to a later level on import
check("Cleric: guide errors (GSF in a bonus slot; WF at 3 moved later, with a note)",
      (errors(p), any("Weapon Focus (One-Handed Edged)" in n and "swapped" in n for n in notes)),
      (["Greater Spell Focus (Abjuration) @26"], True))

# Rogue 25 / Invisible Blade 5 (Human): Epic Skill Focus (Discipline) at 27 is impossible
p, notes = load("Rogue 25 IB 5", "Human", "Human",
                {"Str": 9, "Dex": 17, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
                ["Gift of Grace", "Gift of Endurance"])
check("Rogue BAB 30", p.bab(30), 21)
check("Rogue: the guide's ESF Discipline at 27", errors(p), ["Epic Skill Focus (Discipline) @27"])
check("Rogue: 'Weapon focus' with no weapon is left for the player", any("needs a choice" in n for n in notes), True)

# Ranger 30 (Half-Orc)
p, notes = load("Ranger (30) Horc", "Build", "Half-Orc",
                {"Str": 17, "Dex": 8, "Con": 14, "Int": 13, "Wis": 14, "Cha": 8},
                ["Gift of Might", "Gift of Endurance"])
check("Ranger BAB 30", p.bab(30), 25)
check("Ranger base saves", p.base_saves(30), (17, 11, 11))
check("Ranger Str 30", p.abilities(30)["Str"], 30)
check("Ranger skill points", p.skill_points_total(), 297)
check("Ranger: only the path and specialization the sheet leaves out: the PGCC undoes those level-ups",
      [e.split(" (")[0] for e in errors(p)], ["Ranger 12 must pick its path here", "Ranger 2 must pick its path here"])
check("Ranger: ESF Move Silently gives ESF Hide", D.feat_by_name["Epic Skill Focus (Hide)"]["id"] in p.owned_all(), True)

# Loremaster: base Intelligence 16 (server check), Lore 8 and Skill Focus (Lore) (class table)
p, notes = load("Fighter 26 Loremaster", "Page 1", "Human",
                {"Str": 17, "Dex": 9, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
                ["Gift of Might", "Gift of Endurance"])
check("Loremaster: no server-check notes left", [x.text for x in p.problems() if x.kind == "info" and "server" in x.text], [])
p.b.base["Int"] = 14
check("Loremaster with Int 14 is refused", any("base Intelligence 16" in x.text for x in p.problems()), True)

# feats Arelith's scripts hand out (class table level 99) are never picks
pk = R.Planner(D, R.Build())
pk.b.levels[0]["class"] = D.class_by_name["Druid"]["id"]
check("Possess Creature isn't a general pick", pk.slot_allows("general", None, D.feat_by_name["Possess Creature"]["id"], 1)[0], False)

# automatically granted feats (wiki category) and Monk discipline tiers (rework doc)
pk = R.Planner(D, R.Build())
for i in range(5):
    pk.b.levels[i]["class"] = D.class_by_name["Ranger"]["id"]
check("Ranger 4 is granted Possess Creature", D.feat_by_name["Possess Creature"]["id"] in pk.granted_at(4), True)
check("Discipline: Martial (Novice) gives Improved Unarmed Strike",
      "Improved Unarmed Strike" in pk.pick_grants(D.feat_by_name["Discipline: Martial (Novice)"]["id"]), True)
check("Epic Spell Focus (Abjuration) gives Ward", pk.pick_grants(D.feat_by_name["Epic Spell Focus (Abjuration)"]["id"]), ["Ward"])

# skill requirements against the planned level-30 skills
p, notes = load("Rogue 25 IB 5", "Human", "Human",
                {"Str": 9, "Dex": 17, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
                ["Gift of Grace", "Gift of Endurance"])
p.b.skills = {"Discipline": 10}
check("Plan with 10 Discipline but ESF Discipline is refused",
      any("your skills plan has 10" in x.text for x in p.problems()), True)

# alignment, deity, domains (wiki Deity Basics)
def faith(classes, align=None, deity=None, domains=(), race="Human", gifts=()):
    b = R.Build()
    b.race = D.race_by_name[race]["id"]
    b.alignment, b.deity, b.domains, b.gifts = align, deity, list(domains), list(gifts)
    lv = 0
    for name, n in classes:
        for i in range(n):
            b.levels[lv]["class"] = D.class_by_name[name]["id"]
            lv += 1
    return [x.text for x in R.Planner(D, b).faith_problems() if x.kind == "error"]
check("Paladin must be Lawful Good", any("Paladin can't be" in t for t in faith([("Paladin", 5)], "NG", "Tyr")), True)
check("Lawful Good Paladin of Tyr is fine", faith([("Paladin", 5)], "LG", "Tyr"), [])
check("Paladin of a non-Paladin deity is refused", any("Paladin deity" in t for t in faith([("Paladin", 5)], "LG", "Akadi")), True)
check("Monk can't be chaotic", any("Monk" in t for t in faith([("Monk", 5)], "CN")), True)
check("Cleric of Akadi can't take the banned Earth domain",
      any("bans the Earth" in t for t in faith([("Cleric", 5)], "TN", "Akadi", ["Earth", "Air"])), True)
check("Akadi's clerics can't be Lawful Good", any("accepts" in t for t in faith([("Cleric", 5)], "LG", "Akadi", ["Air", "Luck"])), True)
check("Heresy needs Gift of Devotion", any("heresy" in t for t in faith([("Cleric", 5)], "TN", "Dark Moon", ["Moon", "Luck"])), True)

# unbuffed numbers against the PGCC screenshots (naked, unbuffed, unarmed)
def numbers_case(title, tab_name, race, base, gifts, test_file, status="Free", domains=(), tumble=None, extra=None):
    b, notes = I.from_rows(D, tab(title, tab_name), title, D.race_by_name[race]["id"])
    b.base, b.gifts, b.status, b.domains = base, gifts, status, list(domains)
    js = json.load(open(os.path.join(HERE, "data", "tests", test_file), encoding="utf-8"))
    b.skills = dict(js["build"].get("skill_ranks", {})) or {"Tumble": tumble}
    for lv, key, feat in (extra or []):
        b.levels[lv - 1]["feats"][key] = D.feat_by_name[feat]["id"]
    n = N.Numbers(R.Planner(D, b), 30)
    u = js["unbuffed"]
    short = title.split()[0].split("(")[0]
    check(f"{short} HP", n.hp()[0], u["hp"])
    check(f"{short} AC (naked)", n.ac()[0], u["ac"])
    check(f"{short} attack (unarmed)", n.attack_unarmed()[2], u["attack"].split()[0])
    check(f"{short} saves", tuple(x[1] for x in n.saves()), (u["saves"]["Fort"], u["saves"]["Ref"], u["saves"]["Will"]))
    if js["build"].get("skill_ranks"):
        got = {k: v[0] for k, v in n.all_skills().items() if k in u["skills"]}
        check(f"{short} every skill total", {k: v for k, v in got.items() if v != u["skills"][k]}, {})


numbers_case("Enchantment Wizard", "Enchanter", "Human", {"Str": 9, "Dex": 16, "Con": 14, "Int": 17, "Wis": 8, "Cha": 8},
             ["Gift of Endurance", "Gift of Learning", "Gift of the Sneak"], "pgcc_wiz22_lm5_spec3.json")
numbers_case("Fighter 26 Loremaster", "Page 1", "Human", {"Str": 17, "Dex": 9, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
             ["Gift of Might", "Gift of Endurance"], "pgcc_fighter26_lm4.json",
             extra=[(29, "bonus", "Secret Knowledge of Health")])
numbers_case("Cleric(27), Bard(3) STR", "Standard B.Cleric", "Human", {"Str": 15, "Dex": 8, "Con": 14, "Int": 14, "Wis": 16, "Cha": 8},
             ["Gift of Might", "Gift of Insight"], "pgcc_cleric27_bard3.json", "Slave", ["Plant", "War"], tumble=30)
numbers_case("Rogue 25 IB 5", "Human", "Human", {"Str": 9, "Dex": 17, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
             ["Gift of Grace", "Gift of Endurance", "Gift of the Sneak"], "pgcc_rogue25_ib5.json", tumble=32)
numbers_case("Ranger (30) Horc", "Build", "Half-Orc", {"Str": 17, "Dex": 8, "Con": 14, "Int": 13, "Wis": 14, "Cha": 8},
             ["Gift of Might", "Gift of Endurance"], "pgcc_ranger30_beastmaster.json", tumble=15)

# a new class must be taken 3 levels in a row
pk = R.Planner(D, R.Build())
pk.b.levels[0]["class"] = D.class_by_name["Wizard"]["id"]
pk.b.levels[1]["class"] = D.class_by_name["Fighter"]["id"]
check("Wizard 1 then Fighter is refused", pk.run_breaks(), [(1, D.class_by_name["Wizard"]["id"], 1)])
check("...and is an error on level 2", any(x.kind == "error" and x.level == 2 and "2 more Wizard" in x.text
                                           for x in pk.problems()), True)
pk.b.levels[1]["class"] = D.class_by_name["Wizard"]["id"]
check("Wizard 2 (build unfinished) is only a warning", [x.kind for x in pk.problems() if "in a row" in x.text], ["warning"])

# Improved Method: Guerilla Warfare's +5 Hide / Move Silently replaces Skirmish Maneuver's +2 (PGCC)
nb = N.Numbers(R.Planner(D, R.Build()), 1)
nb.feats = {"Method: Skirmish Maneuver", "Improved Method: Guerilla Warfare"}
check("Guerilla Warfare: +5 Hide, not +7", sum(v for w, v in nb.skill("Hide")[1] if "Method" in w), 5)

# gear: the Ranger's real items (user's screenshots), no buffs yet
import gear as G
RANGER_GEAR = {
    "Main hand": {"name": "Heavenly Fire", "base": "Greataxe", "text": "Damage Bonus: Divine 1d4 Damage\nDamage Bonus: Fire 1d6 Damage\nEnhancement Bonus: +4\nKeen\nMassive Criticals: 1d10 Damage"},
    "Armour": {"name": "Ranger's Runic Studded Leather", "text": "Base Armor Class: 3\nMaximum Dexterity Bonus: 4\nArmor Bonus: +6 (AC Armor Modifier)\nDamage Immunity: Slashing 10% Immunity Bonus\nEnhancement Bonus: Dexterity +2\nEnhancement Bonus: Wisdom +1"},
    "Helmet": {"name": "Headband of Protection", "text": "Armor Bonus: +2 (AC Deflection Modifier)\nEnhancement Bonus: Dexterity +1\nSpell Resistance: 26"},
    "Cloak": {"name": "Sargeant's Cloak", "text": "Enhancement Bonus: Constitution +1\nEnhancement Bonus: Strength +1\nImproved Saving Throws: Fear +3\nSkill Bonus: Discipline +3"},
    "Boots": {"text": "+1 AC, Str, Con"}, "Belt": {"text": "+1 Str, Con, Wis"}, "Gloves": {"text": "+1 Str, Con, Wis"},
    "Amulet": {"text": "+1 Str, Con, Wis"}, "Ring 1": {"text": "+1 Str, Con, Wis"}, "Ring 2": {"text": "+1 Str, Con, Wis"}}
b, notes = I.from_rows(D, tab("Ranger (30) Horc", "Build"), "Ranger", D.race_by_name["Half-Orc"]["id"])
b.base, b.gifts = {"Str": 17, "Dex": 8, "Con": 14, "Int": 13, "Wis": 14, "Cha": 8}, ["Gift of Might", "Gift of Endurance"]
b.skills, b.gear = {"Tumble": 15}, RANGER_GEAR
g = N.Geared(R.Planner(D, b), 30)
check("Ranger geared abilities (soft +12 cap on Str and Con)", (g.ab["Str"], g.ab["Dex"], g.ab["Con"], g.ab["Wis"]), (37, 11, 23, 20))
check("Ranger geared AC (studded 3 + 6, headband 2, boots 1, Tumble 3)", g.ac()[0], 25)
check("Ranger geared HP", g.hp()[0], 500)
check("Ranger geared saves", tuple(x[1] for x in g.saves()), (23, 11, 16))
check("Ranger spell resistance", g.spell_resistance()[0], 26)
wa = g.weapon_attack()
check("Ranger greataxe attack (no WF: two-handed, not one-handed edged; +1 two-handed)", wa["seq"], "+44/+39/+34/+29")
check("Ranger greataxe damage (Str x 1.5)", wa["damage"], "3d4 +19")
check("Ranger greataxe critical (Keen, no Improved Critical)", wa["crit"].split(" (")[0], "19-20 / x3")
check("Shorthand '+1 AC, Str, Con' on boots", (G.Item("Boots", "+1 AC, Str, Con").ac, G.Item("Boots", "+1 AC, Str, Con").abilities),
      ([("dodge", 1)], {"Str": 1, "Con": 1}))

# item restrictions and Use Magic Device
rb = R.Build()
rb.race, rb.alignment = D.race_by_name["Half-Orc"]["id"], "TN"
for i in range(30):
    rb.levels[i]["class"] = D.class_by_name["Ranger"]["id"]
rb.skills = {"Use Magic Device": 30}
rb.gear = {"Armour": {"name": "Jousting Plate", "text": "Armor Bonus +4 (AC Armor Modifier)\nOnly Usable By: Cavalier\nIncreased UMD Requirement (45)"},
           "Main hand": {"name": "Heavenly Fire", "base": "Greataxe", "text": "Only Useable By: Good\nOnly Useable By: True Neutral\nAdditional Property: Use Magic Device - +30"}}
gp = [x.text for x in R.Planner(D, rb).problems() if x.where == "gear"]
check("Cavalier-only plate on a Ranger needs UMD 45", any("needs Use Magic Device 45" in t for t in gp), True)
check("True Neutral can use a 'Good or True Neutral' weapon", any("Heavenly Fire" in t for t in gp), False)
rb.skills = {"Use Magic Device": 25}
rb.base = {"Str": 10, "Dex": 10, "Con": 10, "Wis": 10, "Int": 10, "Cha": 10}
rb.gear["Amulet"] = {"name": "Charm", "text": "Skill Bonus: Use Magic Device +20"}
gp = [x.text for x in R.Planner(D, rb).problems() if x.where == "gear" and "Jousting" in x.text]
check("UMD 45 plate with 44 UMD: short without buffs", any("needs Use Magic Device 45" in t for t in gp), True)
rb.buffs = {"active": ["Eagle's Splendor"]}
gp = [x.text for x in R.Planner(D, rb).problems() if x.where == "gear" and "Jousting" in x.text]
check("...and Eagle's Splendor's Cha counts towards the UMD to wear it", any("with your buffs covers" in t for t in gp), True)

# item wordings seen on real Arelith items
it = G.Item("Armour", "AC Bonus +3\nPassive Concealment 30%\nSkill Bonus: Hide +5\n18+ Hard Dexterity Requirement\nMundane")
check("Displacer Beast Raiment reads fully", (it.ac, it.skills, it.concealment, it.needs, it.unread),
      ([("armour", 3)], {"Hide": 5}, 30, {"Dex": 18}, []))
it = G.Item("Off hand", "Only Useable By: Blackguard OR Fighter OR Paladin\nBonus Feat: Alertness\nRunic Properties -1\n"
                        "Base strength 16+ Requirement\nLevel Requirement (21)\nAbility Score Penalty: Charisma -1")
check("Serpent's Woe Aegis wordings", (it.only_by, it.feats, it.runic, it.needs, it.abilities, it.unread),
      (["Blackguard", "Fighter", "Paladin"], ["Alertness"], -1, {"Str": 16, "level": 21}, {"Cha": -1}, []))

it = G.Item("Armour", "Immunity Damage Type: Bleeding [10%]\nAdditional Property: Use Magic Device 40\n"
                      "Divine Shield is ineffective while wearing this armour.\nArcane Spell Failure [-20%]")
check("Ichoret wordings (bracket immunity, UMD without a dash, a rule note)", (it.immunities, it.umd, it.notes, it.unread),
      (["Bleeding 10%"], 40, ["Divine Shield is ineffective while wearing this armour"], []))

it = G.Item("Armour", "Damage Immunity: 10% Slashing\nBonus Skill: +5 Hide\nWeight Reduction: 40% (12 lbs)\n"
                      "DEV Note: Elven chain counts as light armor for most interactions.")
check("Elven Chainmail wordings (percent first, Bonus Skill, DEV note)", (it.immunities, it.skills, len(it.notes), it.unread),
      (["Slashing 10%"], {"Hide": 5}, 1, []))

it = G.Item("Armour", "Armor Bonus: +4 (AC Armor Modifier)\nArmor Bonus vs.: Evil +5 (AC Armor Modifier)")
check("Mail of the Holy Knight: +5 armour vs Evil read apart", (it.ac, it.ac_vs, it.unread),
      ([("armour", 4)], [("Evil", "armour", 5)], []))

it = G.Item("Helmet", "Armor Bonus Vs: Evil +4 (AC Deflection Modifier)\nBonus Spell Slot: Paladin Level 1\nDarkvision\nHaste")
check("Celestial Crown wordings (Vs, spell slots, a feat line, a property line)",
      (it.ac_vs, it.spell_slots, it.feats, it.properties, it.unread),
      ([("Evil", "deflection", 4)], ["Paladin Level 1"], ["Darkvision"], ["Haste"], []))

# arcane spell failure: every wording the user has seen on items
for text, want in (("Arcane Spell Failure 20% increased", 20), ("Arcane Spell Failure [-20%]", -20),
                   ("Arcane Spell Failure +15%", 15), ("Arcane Spell Failure: -30%", -30), ("Arcane Spell Failure: +50%", 50),
                   ("Arcane Spell Failure: 25% increased", 25), ("Arcane Spell Failure: -05%", -5),
                   ("Arcane Spell Failure: 20% reduced", -20), ("Arcane Spell Failure: -15%", -15)):
    check(f"ASF wording '{text}'", G.Item("Cloak", text).asf, want)
check("Unsigned ASF in an armour header is its base", G.Item("Armour", "Arcane Spell Failure: 20%").asf_base, 20)
gg = G.Gear(D, {"Armour": {"text": "Base Armor Class: 3\nArcane Spell Failure: 20%\nArcane Spell Failure: +20%"},
                "Off hand": {"base": "Small Shield"}, "Cloak": {"text": "Arcane Spell Failure: -15%"}})
check("ASF total: studded 20 + 20, small shield 5, cloak -15, Auto Still II -10", gg.spell_failure({"Automatic Still Spell II"})[0], 20)

# spell failure and armour check penalty, from the user's PGCC equip messages (2026-11-22)
for name, base, text, want_asf, want_acp in (
        ("Ranger's Runic Studded Leather", None, "Base Armor Class: 3\nArmor Check Penalty: -1\nArcane Spell Failure: 20%\nArcane Spell Failure: +20%", 40, -1),
        ("Tower Shield (Steel)", "Tower Shield", "Armor Check Penalty: -10\nArcane Spell Failure: 50%", 50, -10),
        ("Large Shield (Greensteel)", "Large Shield", "Armor Check Penalty: -2\nArcane Spell Failure: 15%\nArcane Spell Failure: -10%", 5, -2),
        ("Spellbane Shield", "Large Shield", "Armor Check Penalty: -2\nArcane Spell Failure: 15%\nArcane Spell Failure: +50%", 65, -2)):
    slot = "Armour" if base is None else "Off hand"
    gg = G.Gear(D, {slot: {"name": name, "base": base, "text": text}})
    check(f"PGCC: {name} spell failure {want_asf}% (reductions count once)", gg.spell_failure()[0], want_asf)
    check(f"PGCC: {name} armour check {want_acp}", gg.armour_check()[0], want_acp)

# every property wording on the wiki's Melee Weapons page must be understood
wl = [x for x in open(os.path.join(HERE, "data", "tests", "item_wordings_melee_wiki.txt"), encoding="utf-8").read().splitlines()
      if x.strip() and not x.startswith("#")]
check(f"Melee Weapons wiki: all {len(wl)} wordings understood", [x for x in wl if G.Item("Main hand", x).unread], [])
check("'Use Magic Device +2' is a skill, not a UMD requirement", (G.Item("Ring 1", "Use Magic Device +2").skills,
      G.Item("Ring 1", "Use Magic Device +2").umd), ({"Use Magic Device": 2}, None))
check("'Alignment Requirement: Non-Evil' becomes 'not Evil'", G.Item("Main hand", "Alignment Requirement: Non-Evil").only_by, ["not Evil"])
check("'Attack Bonus vs Dwarf: +5' is conditional", G.Item("Main hand", "Attack Bonus vs Dwarf: +5").vs, ["Attack +5 vs Dwarf"])
check("'Damage Bonus: Divine 1d4 Damage'", G.Item("Main hand", "Damage Bonus: Divine 1d4 Damage").damage, ["1d4 Divine"])

# every wording on the wiki's Ranged Weapons and Armor pages that wasn't on Melee Weapons
wl = [x for x in open(os.path.join(HERE, "data", "tests", "item_wordings_armor_ranged_wiki.txt"), encoding="utf-8").read().splitlines()
      if x.strip() and not x.startswith("#")]
check(f"Ranged + Armor wiki: all {len(wl)} new wordings understood", [x for x in wl if G.Item("Armour", x).unread], [])
check("'Decreased Skill Modifer: Hide -2' lowers Hide", G.Item("Armour", "Decreased Skill Modifer: Hide -2").skills, {"Hide": -2})
check("'-3 Dodge AC' lowers dodge AC", G.Item("Armour", "-3 Dodge AC").ac, [("dodge", -3)])
check("'Immunity Damage Type: Fire, Cold, Acid, Electricity [5%]' is four immunities",
      len(G.Item("Armour", "Immunity Damage Type: Fire, Cold, Acid, Electricity [5%]").immunities), 4)

for line, field, want in (
        ("Armor Bonus vs.: Good +2 (AC Deflection Modifier", "ac_vs", [("Good", "deflection", 2)]),
        ("Armor Bonus: +1 (AC Deflection Modifier", "ac", [("deflection", 1)]),
        ("Armor Bonus: +1 AC (Shield Modifier)", "ac", [("shield", 1)]),
        ("Armor Bonus: +3 vs. Undead (AC Armor Modifier)", "ac_vs", [("Undead", "armour", 3)]),
        ("Armor Bonus: +5 AC vs Outsiders (AC Deflection Modifier)", "ac_vs", [("Outsiders", "deflection", 5)]),
        ("Class Requirement: Barbarian, Dragon Disciple, Druid, Ranger, Shaman", "only_by",
         ["Barbarian", "Dragon Disciple", "Druid", "Ranger", "Shaman"]),
        ("Damage Bonus: 1d8 Bleed Damage", "damage", ["1d8 Bleeding"]),
        ("Damage Immunity: 10% Slashing Immunity Bonus", "immunities", ["Slashing 10%"]),
        ("Bonus Feat: Spell Focus: Necromancy", "feats", ["Spell Focus (Necromancy)"]),
        ("Massive Criticals +2d12", "massive", "2d12"),
        ("Attack Bonus vs. Aberration, Elemental, Fey, Outsider, Undead +3", "vs",
         ["Attack +3 vs Aberration, Elemental, Fey, Outsider, Undead"])):
    check(f"Read right: '{line}'", getattr(G.Item("Armour", line), field), want)

# Mighty (wiki): ranged attacks use Dex; bows/slings: negative Str always, positive only up to Mighty;
# crossbows ignore Str; thrown weapons add all of it
mb = R.Build()
mb.race, mb.alignment = D.race_by_name["Human"]["id"], "TN"
for i in range(30):
    mb.levels[i]["class"] = D.class_by_name["Fighter"]["id"]
mb.base = {"Str": 18, "Dex": 14, "Con": 14, "Int": 10, "Wis": 10, "Cha": 8}
for lv in R.ABILITY_INCREASE_LEVELS:
    mb.levels[lv - 1]["increase"] = "Str"          # 18 + 7 = 25 hard, + Fighter soft 2 = 27: +8


def str_dmg(weapon, text=""):
    mb.gear = {"Main hand": {"base": weapon, "text": text}}
    wa = N.Geared(R.Planner(D, mb), 30).weapon_attack()
    return sum(v for w, v in wa["dparts"] if w.startswith("Str")), [w for w, v in wa["parts"]][1]


check("Longbow without Mighty: no Str damage, Dex to hit", str_dmg("Longbow"), (0, "Dex (ranged)"))
check("Longbow Mighty +6: Str damage capped at 6", str_dmg("Longbow", "Mighty +6")[0], 6)
check("Light Crossbow: no Str damage", str_dmg("Light Crossbow")[0], 0)
check("Throwing Axe: all of Str", str_dmg("Throwing Axe")[0], 8)
mb.base["Str"] = 8
for lv in R.ABILITY_INCREASE_LEVELS:
    mb.levels[lv - 1]["increase"] = "Dex"          # Str 8, no increases: -1 (Fighter soft +2 goes to Dex now)
check("Longbow with negative Str: the penalty applies", str_dmg("Longbow", "Mighty +6")[0] < 0, True)

# UMD covers a race restriction unless the item says it can't (Axe of the Yuirwood on a Half-Orc, UMD 31)
ab = R.Build()
ab.race, ab.alignment = D.race_by_name["Half-Orc"]["id"], "TN"
for i in range(30):
    ab.levels[i]["class"] = D.class_by_name["Ranger"]["id"]
ab.skills = {"Use Magic Device": 33}
ab.gear = {"Main hand": {"name": "Axe of the Yuirwood", "base": "Greataxe",
                         "text": "Additional Property: Use Magic Device - +30\nOnly Useable By: Half-Elf"}}
gp = [x.kind for x in R.Planner(D, ab).problems() if x.where == "gear"]
check("Half-Elf-only axe on a Half-Orc with UMD 31: covered (info, not error)", gp, ["info"])
ab.gear["Main hand"]["text"] += "\nThe racial restriction cannot be bypassed with UMD"
gp = [x.kind for x in R.Planner(D, ab).problems() if x.where == "gear"]
check("...unless the item says UMD can't bypass it", gp, ["error"])

# Vrigdish (Half-Orc Ranger 27 / Rogue 3, Str 30) with the Axe of the Yuirwood, a double axe: PGCC sheet
# +29/+24/+19/+14, 3-12 +10, 19-20 / x3 (user, 2026-11-22). Double weapons are dual-wielded, never 1.5 x Str;
# their other end isn't light; Exotic and not proficient: the sheet shows -4, combat -8 (log 2026-11-28), so 4 lower.
vb = R.Build()
vb.race, vb.alignment = D.race_by_name["Half-Orc"]["id"], "TN"
vb.base = {"Str": 17, "Dex": 8, "Con": 14, "Int": 13, "Wis": 14, "Cha": 8}
vb.gifts = ["Gift of Might", "Gift of Endurance"]
for i in range(30):
    vb.levels[i]["class"] = D.class_by_name["Ranger" if i < 27 else "Rogue"]["id"]
for lv in R.ABILITY_INCREASE_LEVELS:
    vb.levels[lv - 1]["increase"] = "Str"
vb.levels[20]["feats"]["general"] = D.feat_by_name["Great Strength"]["id"]
vb.levels[23]["feats"]["general"] = D.feat_by_name["Legendary Strength"]["id"]
vb.gear = {"Main hand": {"name": "Axe of the Yuirwood", "base": "Double Axe",
                         "text": "Attack Bonus: +4\nDamage Bonus: Piercing 2 Damage\nDamage Bonus: Slashing 2 Damage\nKeen\n"
                                 "Massive Criticals: 2d8 Damage"}}
vn = N.Geared(R.Planner(D, vb), 30)
wa = vn.weapon_attack()
check("Vrigdish double axe: the PGCC sheet's +29 less 4 more for not proficient (combat -8)", wa["seq"], "+25/+20/+15/+10")
check("Vrigdish double axe: damage 3d4 +10 (no 1.5 x Str)", wa["damage"], "3d4 +10")
check("Vrigdish double axe: critical 19-20 / x3", wa["crit"].split(" (")[0], "19-20 / x3")
check("Vrigdish double axe: the other end, half Str", vn.weapon_attack(double_offhand=True)["damage"], "3d4 +5")

# buffed and geared, against the user's buffed PGCC sheets (2026-11-21/22)
def bbuild(title, tabn, race, base, gifts, test_file, status="Free", domains=(), skills=None, extra=()):
    b, _ = I.from_rows(D, tab(title, tabn), title, D.race_by_name[race]["id"])
    b.base, b.gifts, b.status, b.domains = base, gifts, status, list(domains)
    js = json.load(open(os.path.join(HERE, "data", "tests", test_file), encoding="utf-8"))
    b.skills = dict(js["build"].get("skill_ranks", {})) or dict(skills or {})
    for lv, key, feat in extra:
        b.levels[lv - 1]["feats"][key] = D.feat_by_name[feat]["id"]
    return b, js["buffed"]


def show(label, b, want):
    n = N.Buffed(R.Planner(D, b), 30)
    check(f"{label} buffed AC", n.ac()[0], want["ac"])
    check(f"{label} buffed saves", tuple(x[1] for x in n.saves()), tuple(want["saves"].values()))
    hp = want["hp"] if isinstance(want["hp"], int) else int(str(want["hp"]).split("/")[1].split()[0])
    check(f"{label} buffed HP (without temporary)", n.hp()[0], hp)
    check(f"{label} buffed Str/Dex/Con/Int/Wis", tuple(n.ab[a] for a in ("Str", "Dex", "Con", "Int", "Wis")),
          tuple(want["abilities"][a][0] for a in ("Str", "Dex", "Con", "Int", "Wis")))
    wa = n.weapon_attack()
    # the sheet leaves out what Build Buddy marks "not on the sheet" (two-handed +1: in the log only - user, Ranger
    # 27 / Rogue 3 with Heavenly Fire: sheet +47, log +48)
    off = sum(v for w, v in wa["parts"] if "not on the sheet" in w)
    sheet = "/".join(f"+{int(x) - off}" for x in wa["seq"].replace("+", "").split("/"))
    check(f"{label} buffed attack (as the sheet shows it)", sheet, want["attack"].split()[0].rstrip(","))
    return n, wa


# Cleric 27 / Bard 3 (Human Slave), Plant/War, CL 27
b, want = bbuild("Cleric(27), Bard(3) STR", "Standard B.Cleric", "Human",
                {"Str": 15, "Dex": 8, "Con": 14, "Int": 14, "Wis": 16, "Cha": 8}, ["Gift of Might", "Gift of Insight"],
                "pgcc_cleric27_bard3.json", "Slave", ["Plant", "War"], skills={"Tumble": 30})
# the guide errors the user fixed in the PGCC: Extend Spell at 3, WF at 6; GSF at 24, EWF at 26
b.levels[2]["feats"]["general"] = D.feat_by_name["Extend Spell"]["id"]
b.levels[5]["feats"]["general"] = D.feat_by_name["Weapon Focus (One-Handed Edged)"]["id"]
b.levels[23]["feats"]["general"] = D.feat_by_name["Greater Spell Focus (Abjuration)"]["id"]
b.levels[25]["feats"]["bonus"] = D.feat_by_name["Epic Weapon Focus (One-Handed Edged)"]["id"]
b.gear = {"Armour": {"name": "Dragonbone Plate", "text": "Base Armor Class: 8\nArmor Bonus: +4 (AC Armor Modifier)"},
          "Off hand": {"name": "Serpent's Woe Aegis", "base": "Tower Shield",
                       "text": "Armor Bonus: +3 (AC Shield Modifier)\nImproved Saving Throws: Will +2\nReduced Saving Throws: Reflex -1\nAbility Score Penalty: Charisma -1"},
          "Main hand": {"name": "Masterly Scimitar (Damask)", "base": "Scimitar", "text": "Attack Bonus: +3\nDamage Bonus: Slashing 6 Damage"},
          "Boots": {"text": "+1 AC"}}
b.buffs = {"cl": 27, "potions": {"Str": 12, "Con": 12, "Wis": 12, "Dex": 5},
           "active": ["Haste", "Bless", "Deafening Clang", "Divine Favor", "Shield of Faith", "Mage Armor", "Aid",
                      "Barkskin", "Divine Power", "Magic Vestment (armour)", "Magic Vestment (shield)", "Prayer",
                      "Battletide", "War Cry"]}
show("Cleric 27 / Bard 3", b, want)

# Wizard 22 / LM 5 / Spec 3: Haste, GMA, EMA, Arcane Focus, boots +1, Int/Con to cap, +5 others
b, want = bbuild("Enchantment Wizard", "Enchanter", "Human", {"Str": 9, "Dex": 16, "Con": 14, "Int": 17, "Wis": 8, "Cha": 8},
                ["Gift of Endurance", "Gift of Learning", "Gift of the Sneak"], "pgcc_wiz22_lm5_spec3.json")
b.gear = {"Main hand": {"name": "Arcane Focus (Wizard)", "base": "Magic Staff", "text": "Ability Bonus: Intelligence +2\nAC Bonus +3"},
          "Boots": {"text": "+1 AC"}}
b.buffs = {"potions": {"Str": 5, "Dex": 5, "Con": 12, "Int": 12, "Wis": 5, "Cha": 5},
           "active": ["Haste", "Greater Mage Armor", "Epic Mage Armor"]}
show("Wizard 22 / LM 5 / Spec 3", b, want)

# Fighter 26 / LM 4: Dragonbone Plate, tower shield +3, Adamantine Helmet +3 deflection, boots +1, Despoiler; Barkskin +3, Haste
b, want = bbuild("Fighter 26 Loremaster", "Page 1", "Human", {"Str": 17, "Dex": 9, "Con": 14, "Int": 16, "Wis": 8, "Cha": 8},
                ["Gift of Might", "Gift of Endurance"], "pgcc_fighter26_lm4.json", extra=[(29, "bonus", "Secret Knowledge of Health")])
b.gear = {"Armour": {"name": "Dragonbone Plate", "text": "Base Armor Class: 8\nArmor Bonus: +4 (AC Armor Modifier)"},
          "Off hand": {"name": "Tower shield", "base": "Tower Shield", "text": "Armor Bonus: +3 (AC Shield Modifier)"},
          "Helmet": {"name": "Adamantine Helmet", "text": "Armor Bonus: +3 (AC Deflection Modifier)"},
          "Main hand": {"name": "Despoiler", "base": "Battleaxe", "text": "Enhancement Bonus: +4\nKeen"},
          "Boots": {"text": "+1 AC"}}
b.buffs = {"potions": {"Str": 12, "Con": 12, "Dex": 5, "Wis": 5}, "active": ["Barkskin (potion, +3)", "Haste"]}
n, wa = show("Fighter 26 / LM 4", b, want)
check("Fighter buffed damage 1d8 +21 (Fighter's +2 shown apart, like the sheet)", wa["damage"], "1d8 +21")
check("Fighter buffed critical 18-20 / x3 (Keen + Improved Critical)", wa["crit"].split(" (")[0], "18-20 / x3")

# Ranger 30: his real items, potions, Haste, Aid, Blade Thirst, Blood Frenzy, Barkskin at CL 30
b, want = bbuild("Ranger (30) Horc", "Build", "Half-Orc", {"Str": 17, "Dex": 8, "Con": 14, "Int": 13, "Wis": 14, "Cha": 8},
                ["Gift of Might", "Gift of Endurance"], "pgcc_ranger30_beastmaster.json", skills={"Tumble": 15})
b.gear = RANGER_GEAR
b.buffs = {"cl": 30, "potions": {"Str": 5, "Dex": 7, "Con": 5, "Wis": 5},
           "active": ["Haste", "Aid", "Blade Thirst", "Blood Frenzy", "Barkskin"]}
# the sheet is from 2026-11-21; KenC's Ranger patch (2026-12) gives a Ranger Blood Frenzy's -3 Reflex and -2 AC too
want = dict(want, ac=want["ac"] - 2, saves=dict(want["saves"], Ref=want["saves"]["Ref"] - 3))
n, wa = show("Ranger 30", b, want)
check("Ranger buffed damage 3d4 +24", wa["damage"], "3d4 +24")
check("Ranger Blood Frenzy: only the 1d4 bleed", [x for x in wa["extra"] if "Blood Frenzy" in x], ["1d4 Bleeding (Blood Frenzy)"])

# buff rules from the wiki pages the user pasted (2026-11-22)
import buffs as BF


def cleric30(path=None, feats=(), base=None, gear=None):
    cb = R.Build()
    cb.race, cb.alignment = D.race_by_name["Human"]["id"], "TN"
    cb.base = base or {"Str": 14, "Dex": 10, "Con": 14, "Int": 14, "Wis": 18, "Cha": 14}
    for i in range(30):
        cb.levels[i]["class"] = D.class_by_name["Cleric"]["id"]
    if path:
        cb.levels[2]["feats"]["bonus"] = D.feat_by_name[f"Path of the {path}"]["id"]
    for k, f in feats:
        cb.levels[k[0] - 1]["feats"][k[1]] = D.feat_by_name[f]["id"]
    cb.gear = gear or {}
    return cb


def buffed(b, active, cl=30, potions=None, custom=None):
    b.buffs = {"active": active, "cl": cl, "potions": potions or {}, "custom": custom or []}
    return N.Buffed(R.Planner(D, b), 30)


n = buffed(cleric30("Warpriest"), ["Divine Power"])
check("Warpriest Divine Power: 5 temp HP per CL", n.temp_hp(), ["150 (Divine Power)"])
check("Warpriest Divine Power: Str 14 raised to 18", n.ab["Str"], 18)
check("Warpriest Divine Power: fighter BAB", n.attack_unarmed()[1][0][1], 25)
n = buffed(cleric30("Cloistered"), ["Divine Power", "Divine Favor"])
check("Cloistered Divine Power: Int 14 raised to 18, no BAB change but half the gap as AB",
      (n.ab["Int"], n.attack_unarmed()[1][0][1], [v for w, v in n.attack_unarmed()[1] if w == "Divine Power"]), (18, 20, [2]))
check("Cloistered Divine Favor: +1 Will, no AB", [w for w, v in n.attack_unarmed()[1]].count("Divine Favor"), 0)
n = buffed(cleric30("Seeker", base={"Str": 14, "Dex": 16, "Con": 14, "Int": 14, "Wis": 16, "Cha": 8}), ["Divine Power"])
check("Seeker Divine Power: Dex 16 (14+) gets +2", n.ab["Dex"], 18)
n = buffed(cleric30("Healer"), ["Divine Power"])
check("Healer Divine Power: Con to 18, no BAB, physical resistance 5/-",
      (n.ab["Con"], n.attack_unarmed()[1][0][1], [x for it in n.buff_items for x in it.resist]), (18, 20, ["Physical 5/-"]))
n = buffed(cleric30(), ["Barkskin (wand, +4)"])
check("Barkskin from a wand: +4 natural", [v for w, v in n.ac()[1] if "Natural" in w], [4])
n = buffed(cleric30(), ["Bull's Strength"])
check("Bull's Strength: +5", n.ab["Str"], 19)
n = buffed(cleric30(feats=[((6, "general"), "Spell Focus (Transmutation)"), ((9, "general"), "Greater Spell Focus (Transmutation)")]),
           ["Bull's Strength"])
check("Bull's Strength with Greater Spell Focus (Transmutation): +6", n.ab["Str"], 20)
LONGSWORD = {"Main hand": {"base": "Longsword"}}
MAGIC_SWORD = {"Main hand": {"base": "Longsword", "text": "Enhancement Bonus: +2"}}
n = buffed(cleric30(gear=dict(LONGSWORD)), ["Greater Magic Weapon"])
check("Greater Magic Weapon on a plain sword: +5 at CL 30", [w for w, v in n.weapon_attack()["parts"] if w.startswith("Enhancement")], ["Enhancement (buff)"])
n = buffed(cleric30(gear=dict(MAGIC_SWORD)), ["Greater Magic Weapon"])
check("Greater Magic Weapon is restricted: not on a magical sword", [v for w, v in n.weapon_attack()["parts"] if w.startswith("Enhancement")], [2])
n = buffed(cleric30(gear=dict(MAGIC_SWORD)), ["Bless Weapon (scroll, +3)"])
check("Bless Weapon scroll: +3 beats the sword's +2 (not restricted)", [v for w, v in n.weapon_attack()["parts"] if w.startswith("Enhancement")], [3])
n = buffed(cleric30(gear=dict(LONGSWORD)), ["Keen Edge"])
check("Keen Edge at level 30: keen, +4 AB (on the weapon), 2d8 massive",
      (n.weapon_attack()["crit"], [v for w, v in n.weapon_attack()["parts"] if w == "Attack bonus (Keen Edge)"]),
      ("17-20 / x2 (+2d8 massive)", [4]))

# Attack Bonus vs Enhancement (user, 2026-11-22): only the higher counts to hit; only enhancement adds damage;
# weapon + spell attack bonuses are capped at +20; both count for getting through damage reduction
n = buffed(cleric30(gear={"Main hand": {"base": "Longsword", "text": "Attack Bonus: +5\nEnhancement Bonus: +3"}}), [])
wa = n.weapon_attack()
check("Attack +5 and Enhancement +3: +5 to hit (not +8)", [(w, v) for w, v in wa["parts"] if w.startswith(("Attack", "Enh"))],
      [("Attack bonus", 5)])
check("...but the +3 enhancement still adds damage", [x for x in wa["extra"] if "enhancement" in x], ["3 physical (enhancement)"])
check("...and it gets through DR up to +5", any("up to +5" in x for x in wa["notes"]), True)
n = buffed(cleric30(gear={"Main hand": {"base": "Longsword", "text": "Enhancement Bonus: +5"}}),
           ["Divine Favor", "Bless", "Prayer", "Aid", "War Cry", "Elemental Weapon"],
           custom=[{"name": "Big buff", "text": "+10 Attack Bonus"}])
wa = n.weapon_attack()
check("Weapon + spell attack bonuses capped at +20", sum(v for w, v in wa["parts"] if w not in ("Base attack bonus", "Str", "Weapon Focus")
                                                        and not w.startswith(("Base", "Not proficient"))), 20)
n = buffed(cleric30(), ["War Cry"], custom=[{"name": "Bard song", "text": "+2 Attack Bonus\n+4 dodge AC\nSaving Throw Bonus: +2 Will"}])
check("Custom buff read like an item: +2 AB to every attack", [v for w, v in n.attack_unarmed()[1] if w == "Bard song"], [2])
check("Custom buff: +4 dodge AC", [v for w, v in n.ac()[1] if "Bard song" in w], [4])

# importer: builders' shorthand, typos, several feats in one cell (user's Fighter/LM/Blackguard sheet, 2026-11-22)
fm = I.FeatMatcher(D)
for text, want in (("Experise", "Expertise"), ("Imp Expertise", "Improved Expertise"), ("SF: lore", "Skill Focus (Lore)"),
                   ("SF Abj", "Spell Focus (Abjuration)"), ("GSF Abj", "Greater Spell Focus (Abjuration)"),
                   ("AD Abj", "Arcane Defense (Abjuration)"), ("Planar Conuit", "Epic Spell: Planar Conduit"),
                   ("WF: 2Hand", "Weapon Focus (Two-Handed)"), ("EWF: 1h Conc", "Epic Weapon Focus (Concussion)"),
                   ("Imp Crit: 1h Edge", "Improved Critical (One-Handed Edged)"), ("TWF", "Two-Weapon Fighting"),
                   ("EDR II", "Epic Damage Reduction II"), ("Auto Still 3", "Automatic Still Spell III"),
                   ("FE: Halfling", "Favored Enemy: Halflings"), ("Great Str", "Great Strength"),
                   ("Skill Focus: Sleight of Hand", "Skill Focus (Sleight-of-hand)"), ("Blindfight", "Blind-Fight"),
                   ("Wepaon Focus: Polearm", "Weapon Focus (Polearm)"), ("WW Attack", "Whirlwind Attack")):
    fid = fm.find(text)
    check(f"Importer reads '{text}'", D.feat_name(fid) if fid is not None else None, want)
check("Importer class names: FvS, Pdk, CoT, Weaponmaster 3, RDD 1, Cleric (WP)",
      [D.classes[I.find_class(D, x)]["name"] for x in ("FvS", "Pdk", "CoT", "Weaponmaster 3", "RDD 1", "Cleric (WP)")],
      ["Favored Soul", "Knight", "Divine Champion", "Weapon Master", "Dragon Disciple", "Cleric"])
b, notes = I.from_rows(D, COMP["sheets"]["1mHc89MZgNYp05QF1GmFv8LTx3SD1cS1k"]["tabs"][0]["rows"], "Fighter LM BG")
check("Fighter LM BG level 1: Expertise, Improved Expertise, Power Attack",
      sorted(D.feat_name(x) for x in b.levels[0]["feats"].values()), ["Expertise", "Improved Expertise", "Power Attack"])
check("Fighter LM BG level 3: Skill Focus (Lore)", [D.feat_name(x) for x in b.levels[2]["feats"].values()], ["Skill Focus (Lore)"])
check("Fighter LM BG: 'Experise' flagged for checking", any("Experise" in n and "check" in n for n in notes), True)

# Entropy damage, damage "vs" at the end, Corrupt Weapon (user, 2026-11-22)
it = G.Item("Main hand", "Damage bonus: 1d4 Entropy\nDamage bonus: 2d6 slashing vs good\nKeen\nEnhancement bonus: +5")
check("Entropy damage is read", it.damage, ["1d4 Entropy"])
check("'2d6 slashing vs good' is only vs good", it.vs, ["2d6 Slashing vs Good"])
check("...and nothing is left unread", it.unread, [])
bg = R.Build()
bg.race, bg.alignment = D.race_by_name["Human"]["id"], "LE"
bg.base = {"Str": 16, "Dex": 10, "Con": 14, "Int": 10, "Wis": 10, "Cha": 14}
for i in range(30):
    bg.levels[i]["class"] = D.class_by_name["Fighter" if i < 6 else "Paladin" if False else "Blackguard" if i < 26 else "Fighter"]["id"]
bg.gear = {"Main hand": {"name": "Bronze Scimitar", "base": "Scimitar", "text": "Damage bonus: 1d4 Entropy\nKeen"}}
bg.buffs = {"active": ["Corrupt Weapon"]}
wa = N.Buffed(R.Planner(D, bg), 30).weapon_attack()
check("Corrupt Weapon at Blackguard 20 with Unholy Accuracy: +6", [v for w, v in wa["parts"] if w.startswith("Enhancement")], [6])
check("Corrupt Weapon: 2d6 vs good, outsiders, dragons", len([x for x in wa["extra"] if x.startswith("only") and "Corrupt" in x]), 3)

# race alignment and Slave/Outcast starts (wiki race pages; friend's report 2026-11-22)
def race_probs(race, al, status="Free", first=None):
    b = R.Build()
    b.race, b.alignment, b.status = D.race_by_name[race]["id"], al, status
    if first:
        b.levels[0]["class"] = D.class_by_name[first]["id"]
    return [x.text for x in R.Planner(D, b).race_alignment_problems()]


check("Drow can't be Lawful Good", any("Drow can't be Lawful Good" in t for t in race_probs("Drow", "LG")), True)
check("Drow Chaotic Evil is fine", race_probs("Drow", "CE"), [])
check("Human may be anything", race_probs("Human", "LG"), [])
check("Imp must be Lawful Evil", len(race_probs("Imp", "NE")), 1)
check("Avariel can't be Lawful...", len(race_probs("Avariel", "LG")), 1)
check("...unless a level 1 Paladin", race_probs("Avariel", "LG", first="Paladin"), [])
check("Human Outcast must be non-good", race_probs("Human", "NG", "Outcast"), ["Outcasts must be non-good."])
check("Human Outcast, Neutral Evil is fine", race_probs("Human", "NE", "Outcast"), [])
check("Drow can't start as an Outcast", any("can't start as an Outcast" in t for t in race_probs("Drow", "CE", "Outcast")), True)
check("Shadovar may start as a Slave", race_probs("Shadovar", "NE", "Slave"), [])
check("Elf can't start as a Slave", len(race_probs("Elf", "CG", "Slave")), 1)

# Riding (wiki Riding page, 2026-11-22)
def rider(mc=True, weapon="Longsword"):
    b = R.Build()
    b.race, b.alignment = D.race_by_name["Human"]["id"], "LN"
    b.base = {"Str": 16, "Dex": 14, "Con": 14, "Int": 12, "Wis": 10, "Cha": 8}
    for i in range(30):
        b.levels[i]["class"] = D.class_by_name["Fighter" if i < 20 else "Cavalier"]["id"]
    if mc:
        b.levels[0]["feats"]["general"] = [k for k, f in D.feats.items() if f["name"] == "Mounted Combat"][0]
    b.skills = {"Ride": 18, "Tumble": 30, "Hide": 10}
    b.gear = {"Main hand": {"name": "Sword", "base": weapon, "text": ""}}
    return b


foot, horse = N.Buffed(R.Planner(D, rider()), 30), N.Buffed(R.Planner(D, rider()), 30, state={"active": ["Mounted"]})
check("Mounted Combat: +1 AB on horseback", horse.weapon_attack()["ab"] - foot.weapon_attack()["ab"], 1)
check("Ride AC: (18 Ride + 10 Cavalier) / 7 = 4 dodge, no Tumble AC (6)", horse.ac()[0] - foot.ac()[0], 4 - 6)
check("Riding: Hide -50", horse.skill("Hide")[0] - foot.skill("Hide")[0], -50)
noMC = N.Buffed(R.Planner(D, rider(mc=False)), 30, state={"active": ["Mounted"]})
check("No Mounted Combat: 10% arcane spell failure while riding", noMC.spell_failure()[0], 10)
bow = N.Buffed(R.Planner(D, rider(weapon="Longbow")), 30, state={"active": ["Mounted"]})
check("Longbow while mounted: -8", ("Longbow while mounted", -8) in bow.weapon_attack()["parts"], True)
sbow = N.Buffed(R.Planner(D, rider(weapon="Shortbow")), 30, state={"active": ["Mounted"]})
sfoot = N.Buffed(R.Planner(D, rider(weapon="Shortbow")), 30)
check("Mounted Combat's +1 AB is melee only: not a shortbow", sbow.weapon_attack()["ab"] - sfoot.weapon_attack()["ab"], 0)

for race, cls, want in (("Goblin", "Fighter", True), ("Snow Goblin", "Knight", False), ("Fey", "Fighter", False)):
    gb = rider()
    gb.race = D.race_by_name[race]["id"]
    for lvl in gb.levels:
        lvl["class"] = D.class_by_name[cls]["id"]
    gn = N.Buffed(R.Planner(D, gb), 30, state={"active": ["Mounted"]})
    check(f"{race} {cls}: can't-ride note is {want}", any("ride" in x and ("goblin" in x or "can't" in x)
                                                            for it in gn.buff_items for x in it.notes), want)

check("Item typo 'Bonus Feat: Mounted Archer' reads as Mounted Archery",
      G.Item("Main hand", "Bonus Feat: Mounted Archer").feats, ["Mounted Archery"])

# item level: recipe items need their recipe's level (wiki Level column)
sw = rider(weapon="Shortbow")
sw.gear["Main hand"]["name"] = "Scourge of Wind (Tuigan Horse Mounted Archer Shortbow)"
check("Scourge of Wind needs level 21 (recipe level)", G.Gear(D, sw.gear).items["Main hand"].needs.get("level"), 21)
check("At level 15 it isn't worn yet", N.Geared(R.Planner(D, sw), 15).too_low, [(sw.gear["Main hand"]["name"], 21)])
check("At level 25 it is", N.Geared(R.Planner(D, sw), 25).too_low, [])
for lvl in sw.levels[15:]:
    lvl["class"] = None
check("A 15-level build gets the Problem 'needs level 21'",
      any("needs level 21" in x.text for x in R.Planner(D, sw).problems()), True)

# Bards (wiki Bard page, 2026-11-22): +1 dodge AC in medium or lighter armour for pure Bards or 20+ Bard
# levels (the user's Bard 20 / Knight 10: "Unknown Origin +1 Dodge, Permanent", naked AC 21);
# -20% arcane spell failure on the armour and on the shield, multiclass Bards from Bard 6
def bardb(split, armour=None, shield=None):
    b = R.Build()
    b.race = D.race_by_name["Human"]["id"]
    i = 0
    for cls, n in split:
        for _ in range(n):
            b.levels[i]["class"] = D.class_by_name[cls]["id"]
            i += 1
    b.gear = {}
    if armour:
        b.gear["Armour"] = {"name": "Armour", "text": f"Base Armor Class: {armour}"}
    if shield:
        b.gear["Off hand"] = {"name": shield, "base": shield, "text": ""}
    return b


def bard_ac(b):
    return [w for w, v in N.Geared(R.Planner(D, b), b.levels and R.Planner(D, b).last_level()).ac()[1] if "Bard" in w]


brando = bardb([("Bard", 20), ("Knight", 10)])
check("Bard 20 / Knight 10, naked: +1 dodge AC", [w for w, v in N.Numbers(R.Planner(D, brando), 30).ac()[1] if "Bard" in w],
      ["Bard, medium or lighter armour (dodge)"])
check("...in medium armour (base 5): still +1", bard_ac(bardb([("Bard", 20), ("Knight", 10)], armour=5)) != [], True)
check("...in heavy armour (base 6): no", bard_ac(bardb([("Bard", 20), ("Knight", 10)], armour=6)), [])
check("Bard 19 / Fighter 11: no", bard_ac(bardb([("Bard", 19), ("Fighter", 11)])), [])
check("Pure Bard 5: yes", bard_ac(bardb([("Bard", 5)])) != [], True)
asf = lambda b: N.Geared(R.Planner(D, b), R.Planner(D, b).last_level()).spell_failure()[0]
check("Bard 6 / Fighter 3, armour base 5 (30%) + large shield (15%): 45 - 20 - 15 = 10%",
      asf(bardb([("Bard", 6), ("Fighter", 3)], armour=5, shield="Large Shield")), 10)
check("Bard 5 / Fighter 3: not yet (multiclass from Bard 6): 45%",
      asf(bardb([("Bard", 5), ("Fighter", 3)], armour=5, shield="Large Shield")), 45)
check("Pure Bard 3, armour base 4 (20%): 0%", asf(bardb([("Bard", 3)], armour=4)), 0)

# Sure Striking (patch notes): beats DR up to its value; no AB
ss = G.Item("Main hand", "Attack Bonus: +3\nEnhancement Bonus: Sure Strike +4\nSure Striking +5")
check("Sure Strike / Sure Striking: no AB, DR bypass only", (ss.attack, ss.enhancement, ss.sure_strike), (3, 0, 5))
sw2 = rider(weapon="Shortbow")
sw2.gear["Main hand"]["text"] = "Attack Bonus: +3\nEnhancement Bonus: Sure Strike +4"
wa2 = N.Geared(R.Planner(D, sw2), 30).weapon_attack()
check("Scourge of Wind: +3 attack bonus, not +4", [v for w, v in wa2["parts"] if w == "Attack bonus"], [3])
check("...and beats DR up to +4", "Beats damage reduction up to +4 (Sure Striking)." in wa2["notes"], True)

# Sneak attack (wiki Rogue / Brutal Attack / Assassin pages, Seeker path; 2026-11-22)
def sneak(split, add=(), gear=None):
    b = bardb(split)
    b.gear = gear or {"Main hand": {"name": "Sword", "base": "Shortsword", "text": ""}}
    n = N.Geared(R.Planner(D, b), R.Planner(D, b).last_level())
    n.feats.update(add)
    return n.sneak_dice(n.gear.all_items())[0]


check("Rogue 30: 15d6 sneak attack", sneak([("Rogue", 30)]), 15)
check("Blackguard 20 / Fighter 10: 6d6 Brutal Attack", sneak([("Blackguard", 20), ("Fighter", 10)]), 6)
check("Rogue 15 / Blackguard 15: 8d6 + 4d6 stack", sneak([("Rogue", 15), ("Blackguard", 15)]), 12)
check("Assassin 20 / Rogue 10: Death Attack 10d6 + Sneak Attack 5d6", sneak([("Assassin", 20), ("Rogue", 10)]), 15)
check("Improved Sneak Attack I and II: +2d6", sneak([("Rogue", 30)], add={"Improved Sneak Attack I", "Improved Sneak Attack II"}), 17)
check("Seeker Cleric 27 / Rogue 3: 2d6 + 27 / 3 = 11d6", sneak([("Cleric", 27), ("Rogue", 3)], add={"Path of the Seeker"}), 11)
check("Vigilante 19, Cause of Vindication: 10d6 Brutal Attack",
      sneak([("Vigilante", 19), ("Fighter", 11)], add={"Cause of Vindication"}), 10)
check("Item 'Sneak Attack 3d6' on a Bard 20 / Knight 10: 3d6",
      sneak([("Bard", 20), ("Knight", 10)], gear={"Main hand": {"name": "Scourge", "base": "Shortbow", "text": "Sneak Attack 3d6"}}), 3)

ab20 = bardb([("Assassin", 20), ("Rogue", 10)])
ab20.base["Int"] = 18
ab20.gear = {"Main hand": {"name": "Sword", "base": "Longsword", "text": ""}}
wa3 = N.Geared(R.Planner(D, ab20), 30).weapon_attack()
check("Assassinate: Assassin 20 + Int +4 = 24 vs the marked target", any(x.startswith("24 Assassinate") for x in wa3["extra"]), True)

# the three sneak attack weapons (user, 2026-11-22), as the recipe list gives them
HC = "Attack Bonus: +1\nBonus Feat: Point Blank Shot\nBonus Feat: Rapid Shot\nBonus Feat: Rapid Reload\nBonus Feat: Sneak Attack (+1d6)"
SP = "Attack Bonus +4\nMighty +4\nBonus Feat: Point Blank Shot\nBonus Feat: Sneak Attack (+5d6)\nMassive Criticals 2d6"
xb = lambda t: {"Main hand": {"name": "x", "base": "Light Crossbow", "text": t}}
check("Hand Crossbow on a Bard 20 / Knight 10: 1d6", sneak([("Bard", 20), ("Knight", 10)], gear=xb(HC)), 1)
check("Sithyrr'tyne on a Bard 20 / Knight 10: 5d6", sneak([("Bard", 20), ("Knight", 10)], gear=xb(SP)), 5)
check("Sithyrr'tyne on a Rogue 5 (3d6): the bonus feat is the higher Sneak Attack, 5d6", sneak([("Rogue", 5), ("Fighter", 25)], gear=xb(SP)), 5)
check("...on a Rogue 30 (15d6): no more (one Sneak Attack feat line)", sneak([("Rogue", 30)], gear=xb(SP)), 15)
check("...but Brutal Attack still stacks with it", sneak([("Blackguard", 20), ("Fighter", 10)], gear=xb(SP)), 11)

# Knight (wiki Knight page, 2026-11-22)
def knight(path, cha=10):
    b = bardb([("Bard", 20), ("Knight", 10)])
    b.base["Cha"] = cha
    b.levels[20]["feats"]["bonus"] = [k for k, f in D.feats.items() if f["name"] == f"Knight {path}"][0]
    b.gear = {"Main hand": {"name": "Sword", "base": "Longsword", "text": ""}}
    return b


def kbuff(b, name):
    return [it for it in N.Buffed(R.Planner(D, b), 30, state={"active": [name]}).buff_items if it.name == name][0]


check("Rallying Cry, Valiant 10 with Cha 10: +1 (at least 1, at most Cha mod)", kbuff(knight("Valiant"), "Rallying Cry").ab_bonus, 1)
check("Rallying Cry, Valiant 10 with Cha 16: +3", kbuff(knight("Valiant", 16), "Rallying Cry").ab_bonus, 3)
check("Rallying Cry, Vanguard: +1", kbuff(knight("Vanguard", 16), "Rallying Cry").ab_bonus, 1)
check("Rallying Cry, Valiant 10 with Cha 10 and Eagle's Splendor: +2 (Cha with the other buffs on)",
      [it for it in N.Buffed(R.Planner(D, knight("Valiant")), 30, state={"active": ["Eagle's Splendor", "Rallying Cry"]})
       .buff_items if it.name == "Rallying Cry"][0].ab_bonus, 2)
check("Inspire Courage, Protector 10: +4 saves", kbuff(knight("Protector"), "Inspire Courage (Knight)").saves, {"Fort": 4, "Ref": 4, "Will": 4})
check("Inspire Courage, Valiant: +2 saves", kbuff(knight("Valiant"), "Inspire Courage (Knight)").saves["Will"], 2)
check("Oath of Wrath, Valiant 10: 3 magic damage vs the target's race",
      kbuff(knight("Valiant"), "Oath of Wrath (on your target)").vs, ["3 Magical vs your Oath target's race (you and allies)"])
kv = knight("Valiant")
prot = [k for k, f in D.feats.items() if f["name"] == "Knight Protector"][0]
check("Knight Valiant picked: Knight Protector isn't offered later",
      any("already follow Knight Valiant" in w for w in R.Planner(D, kv).check_feat(prot, 27)), True)

# "Add property…": every line the picker writes is read back (user, 2026-11-22)
G.Gear(D, {})                                   # loads the skill names
unread, lines = [], 0
for kind, (_, amts, _, takes_vs) in G.PROPERTY_KINDS.items():
    dets = G.property_details(kind) or ("",)
    if kind == "Bonus feat":
        dets = dets[:: max(1, len(dets) // 80)]
    for d in dets:
        for a in (amts or ("",)):
            for vs in ("",) + (("Evil", "Undead", "Dragon") if takes_vs else ()):
                lines += 1
                if G.Item("Main hand", G.property_line(kind, d, a, vs)).unread:
                    unread.append(G.property_line(kind, d, a, vs))
check(f"Add property: all {lines} picker lines are read", unread[:5], [])
check("Add property: Charisma +1 -> Enhancement Bonus: Charisma +1",
      G.property_line("Ability", "Charisma", "1"), "Enhancement Bonus: Charisma +1")
check("...and it adds Cha +1", G.Item("Helmet", G.property_line("Ability", "Charisma", "1")).abilities, {"Cha": 1})
check("Add property: 1d6 Entropy vs Undead is conditional",
      G.Item("Main hand", G.property_line("Damage", "Entropy", "1d6", "Undead")).vs, ["1d6 Entropy vs Undead"])
check("Add property: +3 dodge AC vs Evil", G.Item("Boots", G.property_line("Armour class", "Dodge", "3", "Evil")).ac_vs,
      [("Evil", "dodge", 3)])
# wordings people type that are now read
check("'Deflection Bonus +2' is deflection AC", G.Item("Helmet", "Deflection Bonus +2").ac, [("deflection", 2)])
check("'Str -2' / 'Strength -2' lower Str", (G.Item("Helmet", "Str -2").abilities, G.Item("Helmet", "Strength -2").abilities),
      ({"Str": -2}, {"Str": -2}))
check("'Damage Reduction: 5/-' is read", G.Item("Armour", "Damage Reduction: 5/-").dr, ["5/-"])

# starting casters need 11 in their casting ability at character creation (builder, 2026-11-22)
def start(cls, abil, v, second=None):
    b = R.Build()
    b.race = D.race_by_name["Human"]["id"]
    b.levels[0]["class"] = D.class_by_name[cls]["id"]
    if second:
        b.levels[0]["class"] = D.class_by_name[second]["id"]
        b.levels[1]["class"] = D.class_by_name[cls]["id"]
    b.base[abil] = v
    return len(R.Planner(D, b).starting_caster_problems())


for cls, abil in (("Bard", "Cha"), ("Cleric", "Wis"), ("Druid", "Wis"), ("Elementalist", "Cha"), ("Favored Soul", "Cha"),
                  ("Harbinger", "Cha"), ("Hemomancer", "Cha"), ("Paladin", "Cha"), ("Ranger", "Wis"), ("Shaman", "Wis"),
                  ("Sorcerer", "Cha"), ("Spellsword", "Int"), ("Warlock", "Cha"), ("Wizard", "Int")):
    check(f"{cls} at level 1 with {abil} 10: problem; with 11: fine", (start(cls, abil, 10), start(cls, abil, 11)), (1, 0))
check("Fighter 1 then Bard 2 with Cha 8: no problem (multiclassing later)", start("Bard", "Cha", 8, second="Fighter"), 0)
check("Fighter at level 1 with Cha 8: no problem", start("Fighter", "Cha", 8), 0)
se = R.Build()
se.race, se.base["Int"] = D.race_by_name["Sun Elf"]["id"], 9
se.levels[0]["class"] = D.class_by_name["Wizard"]["id"]
check("Sun Elf Wizard: point buy Int 9 + 2 racial = 11 is enough (screen: 29 points left)",
      (len(R.Planner(D, se).starting_caster_problems()), 30 - R.Planner(D, se).point_buy_used()), (0, 29))

# ammunition (user, 2026-11-22): an Ammo slot; its damage counts on bow / crossbow / sling shots only
def shooter(launcher, ammo_base, ammo_text, launcher_text="Attack Bonus: +3"):
    b = bardb([("Fighter", 30)])
    b.gear = {"Main hand": {"name": "Launcher", "base": launcher, "text": launcher_text},
              "Ammo": {"name": "Ammo", "base": ammo_base, "text": ammo_text}}
    return N.Geared(R.Planner(D, b), 30)


VK = "Damage Bonus: Acid 2d8 Damage\nDamage Bonus Piercing 4 Damage\nOnly Usable By: Elf\nOnly Usable By: Evil\nUMD Requirement 15"
wa4 = shooter("Heavy Crossbow", "Bolt", VK).weapon_attack()
check("Vlos'Khaliiz Bolts in a heavy crossbow: 2d8 acid and 4 piercing count",
      [x for x in wa4["extra"] if "Ammo" in x], ["2d8 Acid (Ammo)", "4 Piercing (Ammo)"])
check("...not in a longbow (bolts don't fit)", any("isn't used" in x for x in shooter("Longbow", "Bolt", VK).weapon_attack()["notes"]), True)
check("...and the ammo's own restrictions are checked",
      any("Ammo: only Elf" in t for k, t in shooter("Heavy Crossbow", "Bolt", VK).gear_problems()), True)
check("Ammo adds nothing to AC or anything else", shooter("Heavy Crossbow", "Bolt", "+5 Dodge AC").ac()[0],
      shooter("Heavy Crossbow", "Bolt", "").ac()[0])
check("Unlimited ammo launcher: the Ammo slot isn't used",
      any("Unlimited ammo" in x for x in shooter("Light Crossbow", "Bolt", VK, "Unlimited Ammo: Bolt Ammo: +1 Enhancement to Damage").weapon_attack()["notes"]), True)
check("Create Ammunition at level 30: Arrow (Masterly Damask), +5 piercing", G.created_ammo("Arrow", 30),
      ("Arrow (Masterly Damask)", "Damage Bonus: Piercing 5 Damage"))
check("...at level 12, bullets: Steel, +2 bludgeoning", G.created_ammo("Bullet", 12), ("Bullet (Steel)", "Damage Bonus: Bludgeoning 2 Damage"))
check("...at level 3: Bronze, no bonus", G.created_ammo("Bolt", 3), ("Bolt (Bronze)", ""))
ammo_recipes = [r for r in json.load(open(os.path.join(R.DATA, "recipes.json"), encoding="utf-8"))["recipes"] if r.get("group") == "Ammunition"]
check("Ammunition recipes are in the recipe list (Vlos'Khaliiz Bolt)", any(r["n"] == "Vlos'Khaliiz Bolt" for r in ammo_recipes), True)
check("...and every one of their properties is read",
      [r["n"] for r in ammo_recipes if r["pr"] and G.Item("Ammo", "\n".join(x.strip() for x in r["pr"].split(";"))).unread], [])

# Pale Master bone skin (wiki; Bard 20 / PM 10 in game: "Pale Master Bonus [+3 Dodge]: Permanent", 2026-11-24)
for pm, want in ((1, 1), (3, 1), (4, 2), (10, 3), (12, 4)):
    pb = bardb([("Wizard", 30 - pm), ("Pale Master", pm)])
    check(f"Pale Master {pm}: +{want} dodge AC", [v for w, v in N.Numbers(R.Planner(D, pb), 30).ac()[1] if "Pale Master" in w], [want])
hp = bardb([("Bard", 20), ("Pale Master", 10)])
check("Bard 20 / PM 10 naked: Pale Master +3 and Bard +1 dodge both count",
      sorted(v for w, v in N.Geared(R.Planner(D, hp), 30).ac()[1] if "Pale Master" in w or "Bard" in w), [1, 3])

# caster level, song level (in-game tests 2026-11-23/24: Haste / Mass Haste / Expeditious Retreat timers and the
# Bard Song debug line; data/wiki/synergy_notes.md), and the wiki's own worked examples
for cl, f, k, want, how in (
        ({"Bard": 20, "Fighter": 10}, set(), "Bard", 20, "in game"),
        ({"Bard": 20, "Pale Master": 10}, set(), "Bard", 25, "in game"),
        ({"Bard": 20, "Dirgesinger": 10}, set(), "Bard", 30, "in game"),
        ({"Bard": 10, "Dirgesinger": 10, "Fighter": 10}, set(), "Bard", 20, "in game"),
        ({"Cleric": 20, "Bard": 10}, {"Path of the Evangelist"}, "Cleric", 25, "in game"),
        ({"Cleric": 20, "Bard": 10}, {"Path of the Evangelist"}, "Bard", 20, "in game"),
        ({"Cleric": 20, "Fighter": 10}, {"Path of the Warpriest"}, "Cleric", 26, "in game"),
        ({"Cleric": 17, "Knight": 10, "Monk": 3}, {"Path of the Warpriest"}, "Cleric", 23, "wiki example"),
        ({"Cleric": 23, "Fighter": 4, "Monk": 3}, {"Path of the Warpriest"}, "Cleric", 26, "wiki example"),
        ({"Cleric": 21, "Fighter": 4, "Ranger": 5}, {"Path of the Warpriest"}, "Cleric", 26, "wiki example"),
        ({"Cleric": 23, "Rogue": 4, "Monk": 3}, {"Path of the Seeker"}, "Cleric", 29, "wiki example"),
        ({"Cleric": 23, "Rogue": 3, "Fighter": 4}, {"Path of the Seeker"}, "Cleric", 28, "wiki example"),
        ({"Sorcerer": 20, "Dragon Disciple": 10}, set(), "Sorcerer", 25, "in game"),
        ({"Wizard": 20, "Arcane Archer": 10}, set(), "Wizard", 30, "in game"),
        ({"Wizard": 14, "Arcane Archer": 6}, set(), "Wizard", 20, "in game"),
        ({"Wizard": 8, "Arcane Archer": 10}, set(), "Wizard", 18, "in game"),
        ({"Wizard": 10, "Arcane Archer": 20}, set(), "Wizard", 30, "in game"),
        ({"Sorcerer": 25, "Loremaster": 5}, set(), "Sorcerer", 28, "wiki example"),
        ({"Wizard": 30}, set(), "Wizard", 30, "wiki table"),
        ({"Wizard": 25, "Rogue": 5}, set(), "Wizard", 28, "wiki table"),
        ({"Sorcerer": 27, "Rogue": 3}, set(), "Sorcerer", 27, "user")):
    check(f"CL {k}: {' / '.join(f'{a} {b}' for a, b in cl.items())}{' ' + ' '.join(sorted(x[12:] for x in f)) if f else ''} = {want} ({how})",
          CA.caster_level(k, cl, f)[0], want)
for cl, f, song, curse, want in (
        ({"Bard": 20, "Knight": 10}, set(), "Sentinel's Song", False, 30),
        ({"Bard": 20, "Knight": 10}, set(), "Classic Chorus", False, 20),
        ({"Bard": 20, "Fighter": 10}, set(), "Draconic Dirge", False, 30),
        ({"Bard": 20, "Pale Master": 10}, set(), "Selfish Solo", False, 25),
        ({"Bard": 20, "Dirgesinger": 10}, set(), "Classic Chorus", False, 25),
        ({"Bard": 10, "Dirgesinger": 10, "Fighter": 10}, set(), "Classic Chorus", False, 15),
        ({"Cleric": 20, "Bard": 10}, {"Path of the Evangelist"}, "Classic Chorus", False, 23),
        ({"Bard": 20, "Dirgesinger": 10}, set(), "Venomous Verse", True, 30)):
    check(f"Song: {' / '.join(f'{a} {b}' for a, b in cl.items())}, {song} = {want} (in game)",
          CA.song_with_bonus(song, cl, f, curse)[0], want)
check("Song length: 20 / 25 rounds; 100 with Lasting Inspiration (in game)",
      (CA.song_rounds(20, set()), CA.song_rounds(25, set()), CA.song_rounds(25, {"Lasting Inspiration"})), (20, 25, 100))
check("Bard 20 with Cha 9: no spells above cantrips; Cha 16: level 6",
      ([x[4] for x in CA.spell_levels({"Bard": 20}, {"Cha": 9})], [x[4] for x in CA.spell_levels({"Bard": 20}, {"Cha": 16})]),
      ([-1], [6]))
check("Cleric 20 with Wis 13: only up to level 3 spells", [x[4] for x in CA.spell_levels({"Cleric": 20}, {"Wis": 13})], [3])

# Bard Songs as buffs: what each gave in game (2026-11-23/24, data/wiki/synergy_notes.md)
def sung(split, song, perform=70, esf=True):
    b = bardb(split)
    b.base["Cha"] = 16
    b.skills = {"Perform": perform}
    if esf:
        b.levels[21]["feats"]["general"] = [k for k, f in D.feats.items() if f["name"] == "Epic Skill Focus (Perform)"][0]
    n = N.Buffed(R.Planner(D, b), 30, state={"active": [f"Bard Song: {song}"]})
    it = [x for x in n.buff_items if x.name.startswith("Bard Song")][0]
    return {"ab": it.ab_bonus, "dodge": [v for t, v in it.ac], "save": it.saves["Will"], "dmg": it.dmg_bonus,
            "skills": it.skills.get("Hide"), "dr": it.dr, "vs": it.vs, "save_vs": it.saves_vs, "regen": it.regen,
            "imm": it.immunities, "ac_vs": it.ac_vs, "notes": it.notes}


def song_note(active, perform=7):
    b = bardb([("Bard", 20), ("Knight", 10)])
    b.base["Cha"], b.skills = 12, {"Perform": perform}
    n = N.Buffed(R.Planner(D, b), 30, state={"active": active + ["Bard Song: Selfish Solo"]})
    return [x for x in n.buff_items if x.name.startswith("Bard Song")][0].notes[0]


def armoured_song(split, song, armour=None, off=None, perform=70, ranks=None):
    """(the song's note, its skills, the Numbers tab's song level, rounds line) in this armour / shield."""
    b = bardb(split)
    b.base["Cha"] = 16
    b.skills = dict({"Perform": perform}, **(ranks or {}))
    if armour is not None:
        b.gear["Armour"] = {"name": "Test armour", "base": armour, "text": ""}
    if off:
        b.gear["Off hand"] = {"name": "Test shield", "base": off, "text": ""}
    n = N.Buffed(R.Planner(D, b), 30, state={"active": [f"Bard Song: {song}"]})
    it = [x for x in n.buff_items if x.name.startswith("Bard Song")][0]
    import classlines as _cl
    got = {}
    _cl.draw(n, lambda title, val, lines, notes=(): got.update({title: (val, list(notes))}))
    lvl, notes = got["Bard Song level"]
    return it.notes[0].split(",")[0], it.skills, lvl, notes[0]


_heavy = [armoured_song([("Bard", 20), ("Fighter", 10)], "Classic Chorus", a, s) for a, s in
          ((None, None), (5, None), (8, None), (None, "Tower Shield"), (8, "Tower Shield"), (None, "Large Shield"))]
check("wiki Bard page: Bard Song is 3 levels lower in heavy armour and / or with a tower shield (once, not twice)",
      [x[2] for x in _heavy], [20, 20, 17, 17, 17, 20])
check("...and so a song above level 10 is shorter (17 rounds, not 20)", ("20 rounds" in _heavy[0][3], "17 rounds" in _heavy[2][3]), (True, True))
check("...the song itself is sung at 17", _heavy[2][0], "sung at level 17 (20")
_low = armoured_song([("Bard", 5), ("Fighter", 25)], "Classic Chorus", 8)
check("...a low song keeps the 10 round minimum (Sythoril, 2026-12-24)", (_low[2], "10 rounds" in _low[3]), (2, True))
_sy = armoured_song([("Bard", 5), ("Paladin", 6), ("Dragon Disciple", 19)], "Selfish Solo", 8, perform=9)     # 9 + Cha 3 = 12
check("user, 2026-12-24: Sythoril sings at level 6 in heavy armour (9 - 3, then Perform 12), not 3",
      (_sy[0], _sy[2]), ("sung at level 6 (9", 6))
_rr = {r: armoured_song([("Bard", 30)], "Ranger's Round", ranks={"Animal Empathy": r})[1]["Animal Empathy"] - 5 for r in (0, 5, 20, 33)}
check("wiki Bard page: a song's own skill bonus grows with your ranks (Ranger's Round at 30: +7 Animal Empathy, +1 with 5 ranks)",
      _rr, {0: 0, 5: 1, 20: 4, 33: 7})
_a, _b = song_note([]), song_note(["Eagle's Splendor"])
check("A Bard Song's level uses Perform with Eagle's Splendor's Cha (Sythoril: level 4 -> 6 after the potion)", int(_b.split(", ")[1].split()[0]) > int(_a.split(", ")[1].split()[0]),
      True)

x = sung([("Bard", 20), ("Knight", 10)], "Sentinel's Song")
check("Sentinel's Song at 30 (Brando): AB 3, dodge 5, saves 2, bludgeoning 2, skills 5, DR 5/+5, See Invisibility",
      (x["ab"], x["dodge"], x["save"], x["dmg"], x["skills"], x["dr"], "See Invisibility" in x["notes"]),
      (3, [5], 2, ["2 Bludgeoning"], 5, ["5/+5"], True))
check("...Spot / Listen need ranks (+0 in game with none)", any(n.startswith("Spot +0 of +10") for n in x["notes"]), True)
x = sung([("Bard", 20), ("Knight", 10)], "Classic Chorus")
check("Classic Chorus at 20: AB 2, dodge 3, saves 3, bludgeoning 3, skills 3, +2 vs Mind / Death",
      (x["ab"], x["dodge"], x["save"], x["dmg"], x["skills"], x["save_vs"]), (2, [3], 3, ["3 Bludgeoning"], 3, ["+2 vs Mind", "+2 vs Death"]))
x = sung([("Bard", 20), ("Fighter", 10)], "Draconic Dirge")
check("Draconic Dirge at 30 (Barick): vs Dragon AC 4, AB 7, Divine 4; 15% elemental immunity; +4 vs Fear",
      (x["ac_vs"], x["vs"], x["imm"], x["save_vs"]),
      ([("Dragon", "dodge", 4)], ["Attack +7 vs Dragon", "4 Divine vs Dragon"],
       ["Fire 15%", "Acid 15%", "Cold 15%", "Electrical 15%"], ["+4 vs Fear"]))
x = sung([("Bard", 20), ("Pale Master", 10)], "Selfish Solo")
check("Selfish Solo at 25 (Hent): AB 2 (not 3), dodge 4 + 2, saves 3, 2 bludgeoning + 2 slashing, regeneration 4",
      (x["ab"], x["dodge"], x["save"], x["dmg"], x["regen"]), (2, [4, 2], 3, ["2 Bludgeoning", "2 Slashing"], 4))
x = sung([("Bard", 20), ("Pale Master", 10)], "Sea Shanty")
check("Sea Shanty at 25: +4 vs Electricity, 2 cold damage", (x["save_vs"], x["dmg"]), (["+4 vs Electricity"], ["2 Bludgeoning", "2 Cold"]))
x = sung([("Bard", 10), ("Dirgesinger", 10), ("Fighter", 10)], "Classic Chorus")
check("Classic Chorus at 15 (Mathan): AB 2, dodge 3, saves 2, bludgeoning 2, skills 2",
      (x["ab"], x["dodge"], x["save"], x["dmg"], x["skills"]), (2, [3], 2, ["2 Bludgeoning"], 2))
x = sung([("Bard", 20), ("Knight", 10)], "Sentinel's Song", perform=40, esf=False)
check("Perform 40 (+3 Cha): Sentinel's Song acts at 21, not 30", x["notes"][0], "sung at level 30, 21 with Perform 43 (level 30 needs 70)")
check("Perform needed: level 24 = 48, 25 = 60, 30 = 70", ([__import__("songs").perform_needed(l) for l in (24, 25, 30)]), [48, 60, 70])

# Ioun stones / Skleens (wiki recipe tables, 2026-11-24): same bonus; Ioun stone by class or UMD 15
import buffs as BFI
ioun = {k[12:k.index(")")]: k for k in BFI.BUFFS if k.startswith("Ioun stone (")}
check("Seven Ioun stones / Skleens", sorted(ioun), ["Blue", "Green", "Orange", "Purple", "Rainbow", "Red", "White"])


def stone(cls, colour, umd=0, also=None):
    b = bardb([(cls, 30)])
    b.skills = {"Use Magic Device": umd} if umd else {}
    act = [ioun[colour]] + ([ioun[also]] if also else [])
    nb = N.Buffed(R.Planner(D, b), 30, state={"active": act})
    return nb, [x for x in nb.buff_items if x.name.startswith("Ioun")]


nb, its = stone("Cleric", "Blue")
check("Blue: +2 Wis, and a Cleric can use the Ioun stone", (its[0].abilities, its[0].notes), ({"Wis": 2}, ["the Ioun stone works for you (Cleric)"]))
nb, its = stone("Fighter", "Blue")
check("A Fighter is told to use the Skleen", its[0].notes[0].startswith("use the Skleen (Blue)"), True)
nb, its = stone("Rogue", "Blue", umd=30)
check("...but UMD 15+ works the Ioun stone", its[0].notes[0].startswith("the Ioun stone works with your UMD"), True)
nb0 = N.Buffed(R.Planner(D, bardb([("Paladin", 30)])), 30, state={"active": []})
nb, its = stone("Paladin", "Rainbow")
check("Rainbow / Dusty Rose: +1 shield AC", nb.ac()[0] - nb0.ac()[0], 1)
nb, its = stone("Cleric", "Blue", also="Orange")
check("One stone at a time: the last one ticked counts", [x.name for x in its], [ioun["Orange"]])

# class requirements from the game's class tables (Arcane Archer wiki check, 2026-11-25)
def reqs(split, race):
    b = bardb(split)
    b.race = D.race_by_name[race]["id"]
    return [x.text for x in R.Planner(D, b).problems()
            if re.search(r"can't be taken with|is only for|levels in one of|spells of level|levels in an arcane", x.text)]


import re
check("Ranger / Arcane Archer: needs an arcane class (wiki: Ranger no longer qualifies)",
      any("levels in one of" in t for t in reqs([("Ranger", 6), ("Arcane Archer", 3)], "Elf")), True)
check("Human Arcane Archer: elves and half-elves only", any("only for Elf / Half-Elf" in t for t in reqs([("Wizard", 6), ("Arcane Archer", 3)], "Human")), True)
check("Drow Wizard / Arcane Archer: fine (drow count as elves)", reqs([("Wizard", 6), ("Arcane Archer", 3)], "Drow"), [])
check("Druid / Pale Master: can't be mixed", any("can't be taken with Druid" in t for t in reqs([("Druid", 6), ("Pale Master", 3)], "Human")), True)
# PGCC (the user, 2026-12-16): Pale Master at character level 4 after Wizard 3 - "Arcane Spellcasting: Level 3" is 3
# levels in an arcane casting class, not 3rd level spells
check("Wizard 3 / Pale Master: allowed (3 arcane caster levels)", any("Pale Master needs" in t for t in reqs([("Wizard", 3), ("Pale Master", 3)], "Human")), False)
check("Wizard 2 / Pale Master: not yet", any("needs 3 levels in an arcane" in t for t in reqs([("Wizard", 2), ("Pale Master", 3)], "Human")), True)
check("Liberator / Vigilante: can't be mixed", any("can't be taken with Liberator" in t for t in reqs([("Liberator", 6), ("Vigilante", 3)], "Human")), True)
check("Svirfneblin Earthkin Defender: fine (gnome)", reqs([("Fighter", 6), ("Earthkin Defender", 3)], "Svirfneblin"), [])
check("Arcane Archer bonus slots: Wizard 11 / AA 19 casts level 9 spells (wiki example: 18th-level slots)",
      [x[4] for x in CA.spell_levels({"Wizard": 11, "Arcane Archer": 19}, {"Int": 30})], [9])
check("Arcane Quiver: AA 20 / Ranger 10 = 20; Imbue Arrow 15d6 (wiki table)",
      (CA.arcane_quiver({"Arcane Archer": 20, "Ranger": 10})[0], CA.arrows(20, {})[0][:17]), (20, "Imbue Arrow: 15d6"))
check("Arcane Quiver: Bard 20 / AA 10 = 10 + 20 / 2", CA.arcane_quiver({"Bard": 20, "Arcane Archer": 10})[0], 20)

# Enchant Arrow, in game 2026-11-25: Sun Elf Wizard 10 / Arcane Archer 20, Masterly Longbow (AB +1, Mighty +1),
# Str 17, Dex 8, WF Missile, Epic Prowess. Sheet: +26/+21/+16, 1d8+6 (log +27: the usual missing 1).
ea = bardb([("Wizard", 10), ("Arcane Archer", 20)])
ea.race = D.race_by_name["Sun Elf"]["id"]
ea.gear = {"Main hand": {"name": "Masterly Longbow", "base": "Longbow", "text": "Attack Bonus: +1\nMighty +1"}}
ean = N.Geared(R.Planner(D, ea), 30)
ean.feats |= {"Weapon Focus (Missile)", "Epic Prowess"}
ean.mods["Str"], ean.mods["Dex"] = 3, -1
eaw = ean.weapon_attack()
check("Enchant Arrow V stacks with the bow's +1 AB; with Epic Prowess (left off the sheet) +27 as in the log",
      eaw["seq"], "+27/+22/+17")
check("...and adds its +5 to damage: 1d8 +6 (sheet)", eaw["damage"], "1d8 +6")

# bonuses the character sheet leaves out (user, 2026-11-25)
def small(race, weapon="Shortsword"):
    b = bardb([("Rogue", 30)])
    b.race = D.race_by_name[race]["id"]
    b.gear = {"Main hand": {"name": "w", "base": weapon, "text": ""}}
    n = N.Geared(R.Planner(D, b), 30)
    return n
for race, want in (("Lightfoot Halfling", True), ("Rock Gnome", True), ("Human", False)):
    n = small(race, "Short Sword" if "Short Sword" in G.weapons() else "Dagger")
    got = any("Small stature" in w for w, v in n.attack_unarmed()[1])
    check(f"{race}: small size +1 AB {'counted' if want else 'not counted'}", got, want)
n = small("Human", "Dagger")
check("Rogue 30: the leaving-stealth +2 AB is noted", any("Leaving stealth" in x for x in n.weapon_attack()["notes"]), True)
r20 = bardb([("Rogue", 20), ("Fighter", 10)]); r20.gear = {"Main hand": {"name": "w", "base": "Dagger", "text": ""}}
check("Rogue 20 / Fighter 10: +1 AB leaving stealth (combined 18+)",
      any("Leaving stealth: +1 AB" in x for x in N.Geared(R.Planner(D, r20), 30).weapon_attack()["notes"]), True)
r15 = bardb([("Rogue", 15), ("Fighter", 15)]); r15.gear = {"Main hand": {"name": "w", "base": "Dagger", "text": ""}}
check("Rogue 15: nothing yet", any("Leaving stealth" in x for x in N.Geared(R.Planner(D, r15), 30).weapon_attack()["notes"]), False)
ea.gear["Main hand"]["text"] = "Attack Bonus: +1\nMighty +1"
ean2 = N.Geared(R.Planner(D, ea), 30)
ean2.feats |= {"Point Blank Shot"}
check("Point Blank Shot: +1 AB and damage within 15 ft is noted on bows", any("Point Blank Shot" in x for x in ean2.weapon_attack()["notes"]), True)

# Small / Large Stature (wiki, 2026-11-25): +1 / -1 AB and AC, +4 / -4 Hide, Move Silently, Spot, Listen
def sized(race):
    b = bardb([("Fighter", 30)])
    b.race = D.race_by_name[race]["id"]
    b.skills = {"Hide": 10}
    n = N.Geared(R.Planner(D, b), 30)
    return (sum(v for w, v in n.attack_unarmed()[1] if "stature" in w),
            sum(v for w, v in n.ac()[1] if "stature" in w),
            sum(v for w, v in n.skill("Hide")[1] if "stature" in w))
check("Wild Dwarf is small (Small Stature in the race data): +1 AB, +1 AC, +4 Hide", sized("Wild Dwarf"), (1, 1, 4))
check("Lightfoot Halfling: +1 / +1 / +4", sized("Lightfoot Halfling"), (1, 1, 4))
check("Ogre is large: -1 AB, -1 AC, -4 Hide", sized("Ogre"), (-1, -1, -4))
check("Fire Half-Giant is large", sized("Fire Half-Giant"), (-1, -1, -4))
check("Human is medium: nothing", sized("Human"), (0, 0, 0))

# Assassin wiki page (2026-11-25)
def asn(split, weapon="Dagger", race="Human", armour=None, dex=None):
    b = bardb(split)
    b.race = D.race_by_name[race]["id"]
    b.gear = {"Main hand": {"name": "w", "base": weapon, "text": ""}}
    if armour:
        b.gear["Armour"] = {"name": "a", "text": f"Base Armor Class: {armour}"}
    n = N.Geared(R.Planner(D, b), 30)
    if dex:
        n.mods["Dex"] = dex
    return n


wa = asn([("Assassin", 20), ("Rogue", 10)]).weapon_attack()
check("Hidden Danger: Assassin 20 with a dagger, less the Rogue specialty: 4 - 2 = +2 (combined 30)",
      [v for w, v in wa["parts"] if w.startswith("Hidden Danger")], [2])
check("...and the specialty counts with combined levels (Assassin 20 + Rogue 10): +2",
      [v for w, v in wa["parts"] if w.startswith("Rogue weapon specialty")], [2])
wa = asn([("Assassin", 20), ("Fighter", 10)]).weapon_attack()
check("No Rogue levels: no combined bonuses, full Hidden Danger +4",
      ([v for w, v in wa["parts"] if w.startswith("Rogue weapon")], [v for w, v in wa["parts"] if w.startswith("Hidden Danger")]),
      ([], [4]))
check("Hidden Danger not with a rapier (medium)", [w for w, v in asn([("Assassin", 20), ("Fighter", 10)], "Rapier").weapon_attack()["parts"]
                                                   if w.startswith("Hidden Danger")], [])
check("Hidden Danger with a sling", any(w.startswith("Hidden Danger") for w, v in asn([("Assassin", 20), ("Fighter", 10)], "Sling").weapon_attack()["parts"]), True)
check("Assassin 20: +10 vs Poison", "+10 vs Poison (Assassin)" in asn([("Assassin", 20), ("Fighter", 10)]).saves_vs(), True)
check("Elf Assassin 7+: Improved Keen Sense +2 Spot", any("Improved Keen Sense" in w for w, v in asn([("Assassin", 20), ("Fighter", 10)], race="Moon Elf").skill("Spot")[1]), True)
check("Human Assassin: no Improved Keen Sense", any("Improved Keen Sense" in w for w, v in asn([("Assassin", 20), ("Fighter", 10)]).skill("Spot")[1]), False)
la = asn([("Rogue", 6), ("Assassin", 3), ("Fighter", 21)], armour=3, dex=9)
check("Lightly Armored with combined Rogue 6 + Assassin 3 (wiki example: 2 of the 5 lost Dex back)",
      [v for w, v in la.ac()[1] if w.startswith("Lightly Armored")], [2])
import buffs as BFA
check("Blinding Speed and Haste replace each other", BFA.active({"active": ["Haste", "Blinding Speed"]}), ["Blinding Speed"])

# Barbarian wiki page (Arelith's rewrite, 2026-11-25)
def barb(con, weapon="Greatsword", lvls=30, rage=False):
    b = bardb([("Barbarian", lvls)] + ([("Fighter", 30 - lvls)] if lvls < 30 else []))
    b.base.update({"Str": 18, "Con": con})
    b.gear = {"Main hand": {"name": "w", "base": weapon, "text": ""}}
    if rage:
        return N.Buffed(R.Planner(D, b), 30, state={"active": ["Barbarian Rage"]})
    return N.Geared(R.Planner(D, b), 30)


g18, g14 = barb(18), barb(14)
check("Barbarian Dodge: +4 at 28 with hard Con 18; +2 with Con 14 (capped by the modifier)",
      ([v for w, v in g18.ac()[1] if "Barbarian" in w], [v for w, v in g14.ac()[1] if "Barbarian" in w]), ([4], [2]))
check("Passive damage: +4 with Con 18; +2 with Con 14",
      ([v for w, v in g18.weapon_attack()["dparts"] if "passive" in w], [v for w, v in g14.weapon_attack()["dparts"] if "passive" in w]),
      ([4], [2]))
check("Barbarian 30: DR 7/-, +8 Reflex vs traps", (g18.barbarian_dr(), g18.saves_vs()[0]), (7, "+8 Reflex vs Traps (Barbarian)"))
r18, r14 = barb(18, rage=True), barb(14, rage=True)
it18 = [x for x in r18.buff_items if x.name == "Barbarian Rage"][0]
it14 = [x for x in r14.buff_items if x.name == "Barbarian Rage"][0]
check("Rage at 30: AB +2, Will +8, 10% physical immunity, 90 temp HP",
      (it18.ab_bonus, it18.saves["Will"], it18.immunities[0], it18.temp_hp), (2, 8, "Bludgeoning 10%", "90"))
check("...with hard Con under 16: AB +1, 5% immunity", (it14.ab_bonus, it14.immunities[0]), (1, "Bludgeoning 5%"))
check("Rage damage at 30: +12 two-handed, +8 one-handed, as its own line in the weapon's type",
      ([x for x in r18.weapon_attack()["extra"] if "Rage" in x],
       [x for x in barb(18, "Battleaxe", rage=True).weapon_attack()["extra"] if "Rage" in x]),
      (["12 Slashing (Barbarian Rage, x1.5 two-handed)"], ["8 Slashing (Barbarian Rage)"]))
# in game (user, 2026-11-25): Barbarian 30, Bronze Battleaxe: sheet +33 / 1d8+7, raging +35 / 1d8+7 and "+8 Slashing
# Damage"; hits 12, 11 unraged, 18, 19 raged
check("Raging Barbarian 30 with a battleaxe: +2 AB over not raging (sheet +33 -> +35)",
      barb(18, "Battleaxe", rage=True).weapon_attack()["ab"] - barb(18, "Battleaxe").weapon_attack()["ab"], 2)
check("Barbarian Dodge goes in heavy armour", barb(18).barbarian_dodge(6), 0)

# Bard page: song uses, cooldown, Song of the Heart, Lich Lyrics
check("Song cooldown (the wiki's examples): Bard 30 6 min / 5 min; level 25 with Extra Music 3:15 / 2:15; level 20 3:30",
      (CA.song_cooldown(30, set()), CA.song_cooldown(30, set(), True), CA.song_cooldown(25, {"Artist"}),
       CA.song_cooldown(25, {"Extra Music"}, True), CA.song_cooldown(20, {"Skill Focus (Perform)", "Extra Music"})),
      (360, 300, 195, 135, 210))
check("Song uses: Bard 30 20; Bard 10 / Pale Master 20 16; Bard 3 at least 3; Extra Music +4",
      (CA.song_charges({"Bard": 30}, set())[0], CA.song_charges({"Bard": 10, "Pale Master": 20}, set())[0],
       CA.song_charges({"Bard": 3}, set())[0], CA.song_charges({"Bard": 30}, {"Extra Music"})[0]), (20, 16, 3, 24))
check("Song uses: Bard 20 / Pale Master 10 = 18 Bard and 18 Curse Song uses (in game)",
      (CA.song_charges({"Bard": 20, "Pale Master": 10}, set())[0], CA.song_charges({"Bard": 20, "Pale Master": 10}, set(), True)[0]),
      (18, 18))
check("Song uses, Bard 8 / Dirgesinger 10 / Assassin 12: 14 Bard, 18 Curse (in game; rounded down once, at the end)",
      (CA.song_charges({"Bard": 8, "Dirgesinger": 10, "Assassin": 12}, set())[0],
       CA.song_charges({"Bard": 8, "Dirgesinger": 10, "Assassin": 12}, set(), True)[0]), (14, 18))
check("Curse Song uses: Dirgesinger 2:3 (Bard 10 / Dirgesinger 10: 6.67 + 6.67 = 13)",
      CA.song_charges({"Bard": 10, "Dirgesinger": 10}, set(), True)[0], 13)
check("Lich Lyrics DC: level 30, Cha mod 7, Perform 70 = 15 + 3 + 14", CA.lich_lyrics_dc(30, 7, 70), 32)

import songs as SG


class _It:
    def __init__(self):
        self.ac, self.ac_vs, self.vs, self.skills, self.saves_vs, self.notes = [], [], [], {}, [], []
        self.saves = {"Fort": 0, "Ref": 0, "Will": 0}
        self.regen = self.concealment = self.sr = 0
        self.resist, self.dr, self.immunities, self.dmg_bonus, self.ab_bonus = [], [], [], [], 0


def _sung(song, feats, level=30):
    return SG.apply(_It(), song, level, set(feats), [], {"Spot": 33, "Listen": 33})    # full ranks: the whole bonus


a, h = _sung("Sentinel's Song", []), _sung("Sentinel's Song", ["Song of the Heart"])
check("Song of the Heart (tables confirmed in game): baseline +1 AB/saves/dodge, Sentinel's DR 5/+5 -> 6/+5, Spot +10 -> +11",
      (h.ab_bonus - a.ab_bonus, h.saves["Will"] - a.saves["Will"], h.ac, h.dr, h.skills["Spot"]),
      (1, 1, [("dodge", 6)], ["6/+5"], 11))
a, h = _sung("Draconic Dirge", []), _sung("Draconic Dirge", ["Song of the Heart"])
check("Song of the Heart: Draconic Dirge immunity 15% -> 20%, Fear save unchanged",
      (h.immunities[0], [x for x in h.saves_vs if "Fear" in x] == [x for x in a.saves_vs if "Fear" in x]),
      ("Fire 20%", True))
a, h = _sung("Selfish Solo", []), _sung("Selfish Solo", ["Song of the Heart"])
check("Song of the Heart: Selfish Solo's own rows get nothing (only the baseline)",
      (h.regen == a.regen, h.dmg_bonus), (True, ["3 Bludgeoning", "3 Slashing"]))
check("Song of the Heart: Classic Chorus gains +1 vs Mind and Death; Frostbound +1 cold damage",
      (_sung("Classic Chorus", ["Song of the Heart"]).saves_vs, "1 Cold" in _sung("Frostbound Round", ["Song of the Heart"]).dmg_bonus),
      (["+1 vs Mind", "+1 vs Death"], True))

h = _sung("Arcane Anthem", ["Song of the Heart"])
check("Song of the Heart: Arcane Anthem's Spell Resistance 18 -> 19, Universal save +1 only from the baseline",
      (h.sr, h.saves["Will"] - _sung("Arcane Anthem", []).saves["Will"]), (19, 1))
check("Song of the Heart + ESF: Perform: Ranger's Round notes +1 vs Magical Beasts; without ESF it doesn't",
      (any("Magical Beasts" in x and "Heart" in x for x in _sung("Ranger's Round", ["Song of the Heart", "Epic Skill Focus (Perform)"]).notes),
       any("Magical Beasts" in x and "Heart" in x for x in _sung("Ranger's Round", ["Song of the Heart"]).notes)), (True, False))

# Blackguard wiki page (2026-11-25)
def bgb(split, cha=16, feats=()):
    b = bardb(split)
    b.base.update({"Cha": cha, "Str": 16})
    b.gear = {"Main hand": {"name": "w", "base": "Longsword", "text": ""}}
    return N.Geared(R.Planner(D, b), 30)


g = bgb([("Fighter", 10), ("Blackguard", 20)])
check("Blackguard 20: Dark Blessing adds Cha (+3) to every save",
      [v for s in g.saves() for w, v in s[2] if "Dark Blessing" in w], [3, 3, 3])
check("Blackguard 9+: immune to fear (Fearless)", any("Immune to Fear" in x for x in g.saves_vs()), True)
check("Blackguard 5: +4 vs fear", [x for x in bgb([("Fighter", 25), ("Blackguard", 5)]).saves_vs() if "Fear" in x],
      ["+4 vs Fear (Blackguard Fearless)"])
check("Divine Smite at Blackguard 20 with Great Smiting I: +3 AB, 30 damage, 3 uses (Extra Smiting)",
      g.divine_smite(), (3, 30, 1, 3, 1.5))
check("...shown on the melee weapon", any(x.startswith("Divine Smite: +3 AB (Cha), up to 30") for x in g.weapon_attack()["extra"]), True)
check("Divine Smite at Blackguard 5 / Fighter 25: 5 damage, 1 use every 3 min",
      bgb([("Fighter", 25), ("Blackguard", 5)]).divine_smite(), (3, 5, 0, 1, 3))
bs = N.Buffed(R.Planner(D, bardb([("Fighter", 10), ("Blackguard", 20)])), 30,
              state={"active": ["Bull's Strength", "Bull's Strength (Blackguard)"]})
check("Blackguard Bull's Strength stacks with the spell: +5 + 4 = +9 Str (in game)",
      bs.soft["Str"] - N.Geared(R.Planner(D, bardb([("Fighter", 10), ("Blackguard", 20)])), 30).soft["Str"], 9)


def cw(bg_lvls, weapon="Battleaxe"):
    b = bardb([("Fighter", 30 - bg_lvls), ("Blackguard", bg_lvls)])
    b.gear = {"Main hand": {"name": "w", "base": weapon, "text": ""}}
    it = [x for x in N.Buffed(R.Planner(D, b), 30, state={"active": ["Corrupt Weapon"]}).buff_items if x.name == "Corrupt Weapon"][0]
    return it.weapon_enh, it.vs


# PGCC (user, 2026-11-25): +2 at 6, outsiders at 7, +3 at 10, dragons at 12, +4 at 15, good (piercing) at 16, +6 at 20
check("Corrupt Weapon by Blackguard level (PGCC): +2 / +2 / +3 / +4 / +6",
      [cw(n)[0] for n in (6, 7, 10, 15, 20)], [2, 2, 3, 4, 6])
check("Corrupt Weapon damage: none at 6; Outsiders at 7; + Dragons at 12; + Good (Piercing on a battleaxe) at 16",
      [len(cw(n)[1]) for n in (6, 7, 12, 16)] + [cw(16)[1][-1]], [0, 1, 2, 3, "2d6 Piercing vs Good"])

# Cavalier (wiki page + Cavalier Overhaul Spreadsheet v3.2, 2026-11-25)
import cavalier as CV
cd = lambda w, t, h, d=3.5: CV.charge_damage(4, 30, 13, 0, w, t, h, d)[0]
check("Spirited Charge = the spreadsheet for other weapons (level 30, Cavalier 4, Str +13): slash 189, two-handed 202, "
      "bludgeon 176", (cd("Longsword", "Slashing", False), cd("Greatsword", "Slashing", True), cd("Mace", "Bludgeoning", False)),
      (189, 202, 176))
# in game (user, 2026-11-25): Fighter 20 / Cavalier 10, Str mod +8, Dex +0 - full charge ("before recalculation")
# Cavalry Hammer 172-178, Cavalry Sword 181-183, Longsword 163-166; hammer with Str +11 (Bull's Strength) 191
fc = lambda w, t, s, d, th=True: CV.charge_damage(10, 30, s, 0, w, t, False, d, twohand_mode=th and w != "Longsword")[0]
check("Full charge vs the game (average dice): hammer 175 (172-178), sword 182 (181-183), longsword 165 (163-166), "
      "hammer at Str +11 190 (191 seen)",
      (fc("Cavalry Hammer", "Bludgeoning", 8, 5), fc("Cavalry Sword", "Slashing", 8, 4), fc("Longsword", "Slashing", 8, 4.5),
       fc("Cavalry Hammer", "Bludgeoning", 11, 5)), (175, 182, 165, 190))
check("...with a shield (no two-handed mode): hammer 167 (165-169 in game, the spreadsheet exactly)",
      fc("Cavalry Hammer", "Bludgeoning", 8, 5, th=False), 167)
check("Devastating charge (in game): x3 150%, x2 125% (108 -> 135); with Increased Multiplier x2 -> 150%, x3 -> 175% (spreadsheet)",
      (CV.crit_factor(3), int(108 * CV.crit_factor(2)), CV.crit_factor(4)), (1.5, 135, 1.75))
check("Lance and Spear charge with 1d20; Bludgeoning/Piercing counts as bludgeoning (Morningstar, a cavalry weapon: 180)",
      (CV.charge_damage(10, 30, 0, 0, "Lance", "Piercing", False, 4.5)[1][-1], cd("Morningstar", "Bludgeoning/Piercing", False)),
      (("1d20", 10.5), 180))
check("Size Matters: a medium Cavalier can't charge with a short sword; Light Flail and Spear may",
      (CV.size_ok("Short Sword", 2, 3), CV.size_ok("Spear", 2, 3), CV.size_ok("Light Flail", 2, 3), CV.size_ok("Lance", 3, 3)),
      (False, True, True, True))
check("Mounts: Human Cavalier 10 in heavy armour - Plated Destrier; light - Thoroughbred Courser; Cavalier 4 + clothing - Palfrey",
      (CV.summon_mount("Human", "human", {"Cavalier": 10}, 8), CV.summon_mount("Human", "human", {"Cavalier": 10}, 3),
       CV.summon_mount("Human", "human", {"Cavalier": 4}, 0)), ("Plated Destrier", "Thoroughbred Courser", "Saddled Palfrey"))
check("Mounts: Shield Dwarf medium at Cavalier 7 - Saddled Boar; halfling - Riding Dog; Wizard / Cavalier 4 - Arcane Steed",
      (CV.summon_mount("Shield Dwarf", "dwarf", {"Cavalier": 7}, 4), CV.summon_mount("Lightfoot Halfling", "halfling", {"Cavalier": 7}, 8),
       CV.summon_mount("Human", "human", {"Cavalier": 4, "Wizard": 5}, 0)), ("Saddled Boar", "Riding Dog", "Arcane Steed"))
check("Knight + Cavalier levels stack for the mount tier (Knight 5 / Cavalier 2 = tier 3)", CV.mount_tier({"Knight": 5, "Cavalier": 2}), 3)
check("Special Steeds: LG Paladin 21 / Cavalier 5 - Plated White Charger; NE Blackguard 5 / Cavalier 7 - Armored Nightmare; "
      "CE Barbarian / Blackguard / Cavalier 4 - Nightmare; Pale Master - Dreadsteed",
      (CV.special_steed("Human", {"Paladin": 21, "Cavalier": 5}, "LG"), CV.special_steed("Human", {"Blackguard": 5, "Cavalier": 7}, "NE"),
       CV.special_steed("Human", {"Barbarian": 5, "Blackguard": 6, "Cavalier": 4}, "CE"),
       CV.special_steed("Elf", {"Pale Master": 5, "Cavalier": 4}, "NE")),
      ("Plated White Charger", "Armored Nightmare", "Nightmare", "Dreadsteed"))
check("Bull rush (spreadsheet example): Str 15 + medium 0 + heavy 3 + Cavalier 10 = 28", CV.bull_rush(15, 3, 8, 10), 28)
cvb = bardb([("Fighter", 20), ("Cavalier", 10)])
cvb.base.update({"Str": 18})
cvb.gear = {"Main hand": {"name": "w", "base": "Pike", "text": ""}}
cg = N.Geared(R.Planner(D, cvb), 30)
check("Cavalier 10 with a Pike: proficient, Spirited Charge on the weapon, fear immunity",
      (cg.proficient(G.weapons()["Pike"]), any(x.startswith("Spirited Charge (mounted, 12 s): +5 AB") and "every 30 s" in x for x in cg.weapon_attack()["extra"]),
       any("Immune to Fear (Cavalier" in x for x in cg.saves_vs())), (True, True, True))
check("Weapon damage types for the starred / renamed weapons", [G.weapon_damage_type(x) for x in ("Pike", "War Mace", "Mace (Light Mace)")],
      ["Piercing", "Bludgeoning", "Bludgeoning"])

# Two-handed mode (wiki Weapons page; in game: Cavalry Hammer 2d4 +12 at Str +8 with an empty off hand, +8 with
# -twohand off; Cavalry Sword +14 / +10)
def th(base, off=None, state=None, race="Human"):
    b = bardb([("Fighter", 20), ("Cavalier", 10)])
    b.race = D.race_by_name[race]["id"]
    b.base.update({"Str": 25, "Dex": 10})
    b.gear = {"Main hand": {"name": "w", "base": base, "text": ""}}
    if off:
        b.gear["Off hand"] = {"name": "s", "base": off, "text": ""}
    n = N.Buffed(R.Planner(D, b), 30, state=state) if state else N.Geared(R.Planner(D, b), 30)
    return sum(v for w, v in n.weapon_attack()["dparts"] if w.startswith("Str"))


check("Two-handed mode: Cavalry Hammer, empty off hand, Str +8: +12 (in game)", th("Cavalry Hammer"), 12)
check("...-twohand off: +8 (in game)", th("Cavalry Hammer", state={"active": ["One-handed (-twohand off)"]}), 8)
check("...with a shield: +8; a Longsword never: +8", (th("Cavalry Hammer", off="Large Shield"), th("Longsword")), (8, 8))
check("Large race, large weapon (Half-Giant, Greatsword): two-handed mode, 1.5 x Str", th("Greatsword", race="Stone Half-Giant") > 8, True)
check("Dwarven Waraxe: dwarves only (Shield Dwarf +12, Human +8)", (th("Dwarven Waraxe", race="Shield Dwarf"), th("Dwarven Waraxe")), (12, 8))

# Divine Champion (Champion of Torm) wiki page
def dcb(cha=16, lvls=20):
    b = bardb([("Fighter", 30 - lvls), ("Divine Champion", lvls)])
    b.base.update({"Cha": cha, "Con": 16, "Str": 16})
    b.gear = {"Main hand": {"name": "w", "base": "Longsword", "text": ""}}
    return N.Geared(R.Planner(D, b), 30)


check("Sacred Defense: Divine Champion 20 +10 to every save",
      [v for s in dcb().saves() for w, v in s[2] if "Sacred Defense" in w], [10, 10, 10])
check("Melee bonus: Divine Champion 20 with hard Cha 16 / 20 / 24: +2 / +3 / +4",
      [dcb(c).divine_champion_ab() for c in (16, 20, 24)], [2, 3, 4])
check("...on the longsword's AB", [v for w, v in dcb(24).weapon_attack()["parts"] if "Divine Champion" in w], [4])
dw = [x for x in N.Buffed(R.Planner(D, dcb().p.b), 30, state={"active": ["Divine Wrath"]}).buff_items if x.name == "Divine Wrath"][0]
check("Divine Wrath at 20: +4 AB / damage / saves / regeneration, DR 15/+5", (dw.ab_bonus, dw.dmg_bonus, dw.saves["Will"], dw.regen, dw.dr),
      (4, ["4 Divine"], 4, 4, ["15/+5"]))

check("Underdark races (user's list): Drow / Bugbear Cavalier - Dreadsteed; Svirfneblin - Riding Dog (gnome first); "
      "Ogre - can't ride", (CV.summon_mount("Drow", "elf", {"Cavalier": 7}, 8), CV.summon_mount("Bugbear", "", {"Cavalier": 7}, 8),
                            CV.summon_mount("Svirfneblin", "gnome", {"Cavalier": 7}, 8), CV.summon_mount("Ogre", "", {"Cavalier": 7}, 8)),
      ("Dreadsteed", "Dreadsteed", "Riding Dog", "none - this race can't ride"))
ob = R.Build()
ob.overrides = {"mount": "Destrier"}
check("A steed override is saved with the build", R.Build.from_json(json.loads(json.dumps(ob.to_json()))).overrides, {"mount": "Destrier"})

# Divine Champion on PGCC (user, 2026-11-26): Human LE Fighter 7 / DC 10 / Fighter 3 / DC 10, hard Cha 14, bronze
# battleaxe, WF (One-Handed Edged); sheet = combat log
def lw(lv, str_):
    order = ["Fighter"] * 7 + ["Divine Champion"] * 10 + ["Fighter"] * 3 + ["Divine Champion"] * 10
    b = R.Build()
    b.race = D.race_by_name["Human"]["id"]
    for i, c in enumerate(order):
        b.levels[i]["class"] = D.class_by_name[c]["id"]
    b.base.update({"Str": 18, "Dex": 10, "Con": 14, "Int": 10, "Wis": 8, "Cha": 14})
    p = R.Planner(D, b)
    g = N.Geared(p, lv)
    return p.bab(lv) + R.mod(str_) + 1 + g.divine_champion_ab(), p.base_saves(lv)


check("Divine Champion sheets: AB +18 / +22 / +30 / +33 at 12 / 17 / 25 / 30 (melee bonus +1 at DC 15, +2 at 20 with Cha 14)",
      [lw(lv, s)[0] for lv, s in ((12, 20), (17, 19), (25, 20), (30, 20))], [18, 22, 30, 33])
check("Epic saves come at even levels: base 16 / 12 / 8 at 25 (sheet 25 / 19 / 17 with Con 2, Sacred Defense 7, Iron Will)",
      lw(25, 20)[1], (16, 12, 8))
check("Level 30 saves 35 / 25 / 28 = base 19 / 15 / 11 + Con 2 / Dex 0 / Wis 1 + Sacred Defense 10 + Iron Will 2, "
      "Epic Fortitude 4, Epic Will 4", tuple(x + y + 10 + z for x, y, z in zip(lw(30, 20)[1], (2, 0, 1), (4, 0, 6))), (35, 25, 28))

# Cleric Paths: what they grant (wiki Cleric page + the game's feat texts, 2026-11-26)
def pathb(path, cleric=30, wf=None, domains=()):
    b = bardb([("Cleric", cleric)] + ([("Fighter", 30 - cleric)] if cleric < 30 else []))
    b.domains = list(domains)
    b.levels[2]["feats"]["bonus"] = D.feat_by_name[path]["id"]
    if wf:
        b.levels[0]["feats"]["general"] = D.feat_by_name[wf]["id"]
    return b


def owned(b):
    return {D.feat_name(f) for f in R.Planner(D, b).owned_all()}


o = owned(pathb("Path of the Cloistered", domains=("Magic", "Knowledge")))
check("Cloistered: simple weapons and light armour (the game's text leaves them out), Scribe Scroll, Spell Penetration, "
      "Greater Spell Penetration; Magic + Knowledge: Brew Potion and Craft Wand",
      all(x in o for x in ("Weapon Proficiency (simple)", "Armor Proficiency (light)", "Scribe Scroll", "Spell Penetration",
                           "Greater Spell Penetration", "Brew Potion", "Craft Wand")), True)
check("Cloistered with Knowledge only: Craft Wand, no Brew Potion (PGCC)",
      ("Craft Wand" in (o1 := owned(pathb("Path of the Cloistered", domains=("Knowledge", "Sun")))), "Brew Potion" in o1), (True, False))
check("Healer: simple weapons", "Weapon Proficiency (simple)" in owned(pathb("Path of the Healer")), True)
o = owned(pathb("Path of the Warpriest"))
check("Warpriest: Divine Smite, Combat Casting, Improved Combat Casting, Divine Synergy",
      all(x in o for x in ("Divine Smite", "Combat Casting", "Improved Combat Casting", "Divine Synergy")), True)
check("Warpriest 11: no Improved Combat Casting yet", "Improved Combat Casting" in owned(pathb("Path of the Warpriest", 11)), False)
wb = pathb("Path of the Warpriest", 12, wf="Weapon Focus (One-Handed Edged)")
check("Warpriest 12: Weapon Specialization for its Weapon Focus", N.Numbers(R.Planner(D, wb), 30).has("Weapon Specialization (One-Handed Edged)"), True)
check("Evangelist: Bard Song and Curse Song at 6, Inspiring Minstrel at 20",
      all(x in owned(pathb("Path of the Evangelist")) for x in ("Bard Song", "Curse Song", "Inspiring Minstrel")), True)
sp = lambda path: sum(R.Planner(D, pathb(path)).skill_points_at(lv) for lv in range(1, 31))
check("Skill points: Cloistered from Cleric 4 (+1 a level, +4 once at 4): 27 + 4 = 31 more by 30; Seeker 2 x that = 62",
      (sp("Path of the Seeker") - sp("Path of the Cleric"), sp("Path of the Cloistered") - sp("Path of the Cleric")), (62, 31))
hob = pathb("Path of the Cloistered")
hob.race = D.race_by_name["Half-Orc"]["id"]
hob.base.update({"Int": 10})
hp_ = R.Planner(D, hob)
check("PGCC (Half-Orc Cloistered, Int +0): 16 / 20 / 24 / 33 / 38 skill points at levels 1-5",
      [sum(hp_.skill_points_at(x) for x in range(1, lv + 1)) for lv in range(1, 6)], [16, 20, 24, 33, 38])
sb = pathb("Path of the Seeker")
sb.skills = {"Search": 10}
check("Seeker 18: +4 Search", [v for w, v in N.Numbers(R.Planner(D, sb), 30).skill("Search")[1] if "Seeker" in w], [4])

# domains (wiki domain pages, 2026-11-26)
def domb(domains, feats=(), cleric=30, school=None):
    b = bardb([("Cleric", cleric)] + ([("Fighter", 30 - cleric)] if cleric < 30 else []))
    b.domains, b.school = list(domains), school
    b.base.update({"Cha": 16})
    for i, f in enumerate(feats):
        b.levels[[0, 2, 5, 8, 11, 14][i]]["feats"]["general"] = D.feat_by_name[f]["id"]
    b.gear = {"Main hand": {"name": "w", "base": "Warhammer", "text": ""}}
    return b


def buff_cl(b, name, cl):
    return [x for x in N.Buffed(R.Planner(D, b), 30, state={"active": [name], "cl": cl}).buff_items if x.name == name][0]


def buff(b, name):
    return [x for x in N.Buffed(R.Planner(D, b), 30, state={"active": [name]}).buff_items if x.name == name][0]


check("Earth domain Stoneskin: DR 15/+5 (empowered); without Earth 10/+5",
      (buff(domb(["Earth", "Sun"]), "Stoneskin").dr, buff(domb(["Sun", "War"]), "Stoneskin").dr), (["15/+5"], ["10/+5"]))
check("Shield: Force 1/-; Protection domain 3/-; Greater Spell Focus (Abjuration) 6/-",
      (buff(domb(["Sun", "War"]), "Shield").resist, buff(domb(["Protection", "War"]), "Shield").resist,
       buff(domb(["Sun", "War"], ["Spell Focus (Abjuration)", "Greater Spell Focus (Abjuration)"]), "Shield").resist),
      (["Force 1/-"], ["Force 3/-"], ["Force 6/-"]))
check("Bull's Strength: 5; Strength domain (the cap x 1.5, in game) 7, with Greater Spell Focus 9, with Epic 10",
      (buff(domb(["Sun", "War"]), "Bull's Strength").abilities["Str"], buff(domb(["Strength", "War"]), "Bull's Strength").abilities["Str"],
       buff(domb(["Strength", "War"], ["Spell Focus (Transmutation)", "Greater Spell Focus (Transmutation)"]), "Bull's Strength").abilities["Str"],
       buff(domb(["Strength", "War"], ["Spell Focus (Transmutation)", "Greater Spell Focus (Transmutation)",
                                       "Epic Spell Focus (Transmutation)"]), "Bull's Strength").abilities["Str"]),
      (5, 7, 9, 10))
check("War domain Deafening Clang (in game): 1d10 at CL 21, 1d12 at 28; others 1d8 / 1d10",
      [buff_cl(domb(d), "Deafening Clang", c).dmg_bonus[0] for d in (["War", "Sun"], ["Sun", "Air"]) for c in (21, 28)],
      ["1d10 Sonic", "1d12 Sonic", "1d8 Sonic", "1d10 Sonic"])
g_ = N.Geared(R.Planner(D, domb(["Good", "Sun"])), 30)
check("Good domain: Cleric 30 smites with Cleric levels (capped at 20), one charge, 1-minute cooldown",
      g_.divine_smite(), (3, 20, 0, 1, 1))
check("Forge domain: proficient with hammers (Warhammer, Maul)",
      (g_.proficient(G.weapons()["Warhammer"]), N.Geared(R.Planner(D, domb(["Forge", "Sun"])), 30).proficient(G.weapons()["Maul"])),
      (False, True))

# Commoner (wiki page): level 1 only, then only Specialist
def cprobs(split):
    return [x for x in R.Planner(D, bardb(split)).problems() if x.kind == "error" or "Commoner" in x.text]


check("Fighter 1 / Commoner: 'Commoner must be your level 1 class'",
      any("must be your level 1 class" in x.text for x in cprobs([("Fighter", 3), ("Commoner", 3)])), True)
check("Commoner 3 / Fighter: Fighter can't be taken with Commoner",
      any("can't be taken with Commoner" in x.text for x in cprobs([("Commoner", 3), ("Fighter", 1)])), True)
check("Commoner: no confusing 'server-checked requirement' line", any("server-checked" in x.text for x in cprobs([("Commoner", 30)])), False)

# Dirgesinger (wiki page, 2026-11-26)
# in game (user, 2026-11-26): Bard 20 / Dirgesinger 10 with Skill Focus (Perform): Bard Song (level 25) 3:15,
# Curse Song (level 30) 30 s
check("Song cooldowns, Bard 20 / Dirgesinger 10 with Skill Focus (Perform): Bard Song 3:15, Curse Song 30 s (in game)",
      (CA.song_cooldown(25, {"Skill Focus (Perform)"}), CA.song_cooldown(30, {"Skill Focus (Perform)"}, True, {"Bard": 20, "Dirgesinger": 10})),
      (195, 30))
check("Bard caster level: Bard 15 / Dirgesinger 5 / Assassin 10 = 15 + 5 + 5",
      CA.caster_level("Bard", {"Bard": 15, "Dirgesinger": 5, "Assassin": 10}, set())[0], 25)
dgb = bardb([("Bard", 20), ("Dirgesinger", 10)])
dgb.skills = {"Perform": 33}
for i, f in ((2, "Spell Focus (Necromancy)"), (5, "Greater Spell Focus (Necromancy)")):
    dgb.levels[i]["feats"]["general"] = D.feat_by_name[f]["id"]
check("Dirgesinger 10 with Greater Spell Focus (Necromancy): Epic Spell Focus free",
      "Epic Spell Focus (Necromancy)" in {D.feat_name(f) for f in R.Planner(D, dgb).owned_all()}, True)
# PGCC, fresh characters (user, 2026-11-26): Bard 3 / Dirgesinger 10 - no grant without the foci, none with only
# Spell Focus (Necromancy), granted with Greater; and Greater picked on the Dirgesinger 10 level itself counts
def esf(split, picks):
    b = bardb(split)
    for lv, f in picks:
        b.levels[lv - 1]["feats"]["general"] = D.feat_by_name[f]["id"]
    p = R.Planner(D, b)
    return "Epic Spell Focus (Necromancy)" in {D.feat_name(f) for f in p.owned_before(p.last_level() + 1)}


check("Bard 3 / Dirgesinger 10: no foci - no Epic Spell Focus (Necromancy); only Spell Focus - none; with Greater - yes",
      (esf([("Bard", 3), ("Dirgesinger", 10)], []),
       esf([("Bard", 3), ("Dirgesinger", 10)], [(3, "Spell Focus (Necromancy)")]),
       esf([("Bard", 3), ("Dirgesinger", 10)], [(3, "Spell Focus (Necromancy)"), (6, "Greater Spell Focus (Necromancy)")])),
      (False, False, True))
check("Greater Spell Focus (Necromancy) picked on the Dirgesinger 10 level (30) still gives it",
      esf([("Bard", 20), ("Dirgesinger", 10)], [(3, "Spell Focus (Necromancy)"), (30, "Greater Spell Focus (Necromancy)")]), True)
me = buff(dgb, "Bard Song: Classic Chorus")
check("Macabre Eulogy III (Dirgesinger 9+): Bard Song +3 AC and AB vs undead, +3 vs fear and death",
      (("Undead", "dodge", 3) in me.ac_vs, "Attack +3 vs Undead (Macabre Eulogy)" in me.vs, "+3 vs Death (Macabre Eulogy)" in me.saves_vs),
      (True, True, True))
hv = buff(dgb, "Dirge of Harvest")
check("Dirge of Harvest at Dirgesinger 10: vampiric regeneration 5 (feat text), +3 magic damage",
      (hv.regen, hv.vampiric, hv.dmg_bonus), (0, 5, ["3 Magical"]))

# Dragon Disciple (wiki page, 2026-11-26)
ddb = bardb([("Sorcerer", 10), ("Dragon Disciple", 20)])
ddb.base.update({"Str": 10, "Con": 10, "Int": 10, "Cha": 16})
ddp = R.Planner(D, ddb)
check("Dragon Disciple 10 hard abilities: Str +8, Con +2, Int +2, Cha +2", (lambda a: (a["Str"], a["Con"], a["Int"]))(ddp.abilities(20)),
      (18, 12, 12))
check("Dragon Disciple HP by the wiki table: 6 18 26 34 44 84, epic d12 (96 at 11, 204 at 20)",
      [sum(R.rdd_hit_die(n) for n in range(1, k + 1)) for k in (1, 3, 4, 5, 6, 10, 11, 20)], [6, 18, 26, 34, 44, 84, 96, 204])
check("Dragon Disciple natural AC: +1 / +2 / +3 / +4 / +5 / +6 at 1 / 5 / 8 / 10 / 15 / 20",
      [R.rdd_natural_ac(n) for n in (1, 5, 8, 10, 15, 20)], [1, 2, 3, 4, 5, 6])
check("...on the naked AC", [v for w, v in N.Numbers(ddp, 30).ac()[1] if "Dragon Disciple" in w], [6])
check("Winged Character: nothing on the sheet's Climb (Sythoril: Climb 12 = Str 12)", [v for w, v in N.Numbers(ddp, 30).skill("Climb")[1] if "Winged" in w], [])
# Sythoril (user, 2026-11-26): Human Bard 5 / Paladin 6 / Dragon Disciple 19, Con 14, Epic Toughness I: HP 362
check("Sythoril's HP: Bard 5 d6 + Paladin 6 d10 + DD 19 (d6/d8/d10/d12) + Con 60 + Epic Toughness 20 = 362",
      5 * 6 + 6 * 10 + sum(R.rdd_hit_die(k) for k in range(1, 20)) + 60 + 20, 362)
bk = N.Buffed(ddp, 30, state={"active": ["Barkskin (spell)"], "cl": 30})
check("Draconic armour stacks with Barkskin (user)", [w for w, v in bk.ac()[1] if "Dragon Disciple" in w or "Natural" in w].__len__(), 2)

# Sythoril (user, 2026-11-26): Gift of Hardiness shows as 5% fire / cold / electrical / acid; AC 22 unarmed =
# 10 + Dex -1 + draconic armour 5 + Armor Skin 2 + Tumble 6
sy = R.Build()
sy.race, sy.alignment = D.race_by_name["Human"]["id"], "LG"
sy.gifts = ["Gift of Might", "Gift of Confidence", "Gift of Hardiness"]
for i, c in enumerate(["Bard"] * 5 + ["Paladin"] * 6 + ["Dragon Disciple"] * 19):
    sy.levels[i]["class"] = D.class_by_name[c]["id"]
sy.levels[20]["feats"]["general"] = D.feat_by_name["Armor Skin"]["id"]
sy.skills = {"Tumble": 31}
sg = N.Geared(R.Planner(D, sy), 30)
sy.overrides = {"dd_bloodline": "Silver"}
check("Silver bloodline at Dragon Disciple 10: immune to cold (in game), no 'Immunity to Fire' feat",
      ("Cold 100% (Dragon Disciple, silver bloodline)" in N.Geared(R.Planner(D, sy), 30).immunities(),
       "Immunity to Fire" in {D.feat_name(f) for f in R.Planner(D, sy).owned_all()}), (True, False))
sy.overrides = {}
check("Sythoril: AC 22 unarmed; Gift of Hardiness 5% to four elements",
      (sg.ac()[0], sorted(x.split(" (")[0] for x in sg.immunities())), (22, ["Acid 5%", "Cold 5%", "Electrical 5%", "Fire 5%"]))

# Druid (wiki page, 2026-11-26)
drb = bardb([("Druid", 30)])
drb.base.update({"Str": 14, "Dex": 14, "Con": 14, "Wis": 18})
check("Trackless Step isn't counted (wilderness only)", [w for w, v in N.Numbers(R.Planner(D, drb), 30).skill("Hide")[1] if "Trackless" in w], [])
drb.overrides = {"totem": "Bear"}
tn = N.Numbers(R.Planner(D, drb), 30)
check("Bear totem: hard Str / Dex / Con -4 (14 -> 10); +4 soft Str and Con", (tn.hard["Str"], tn.hard["Dex"], tn.soft["Str"], tn.soft["Con"]),
      (10, 10, 4, 4))
drb.overrides = {"totem": "Raven"}
check("Raven totem: +2 Int (hard), +10 Lore", (N.Numbers(R.Planner(D, drb), 30).hard["Int"] - 8,
      [v for w, v in N.Numbers(R.Planner(D, drb), 30).skill("Lore")[1] if "totem" in w]), (2, [10]))
ts = N.Buffed(R.Planner(D, drb), 30, state={"active": ["Totem shape"]})
check("Totem shape at Druid 30: Str / Dex / Con 38, +22 dodge as the sheet shows it, 110 temp HP",
      (ts.ab["Str"], [x for x in ts.buff_items if x.name == "Totem shape"][0].ac, [x for x in ts.buff_items if x.name == "Totem shape"][0].temp_hp),
      (38, [("shape", 22)], "110"))
# PGCC (user, 2026-11-26): fresh Druid 30, Bear totem, Str / Dex / Con 14: naked 14 / 10 / 14 (hard 10 + Bear's soft
# +4), HP 300; totem shape 42 / 38 / 42, AC 46, HP 720 (+110 temporary), AB +36
bb_ = bardb([("Druid", 30)])
bb_.base.update({"Str": 14, "Dex": 14, "Con": 14})
bb_.overrides = {"totem": "Bear"}
nk = N.Numbers(R.Planner(D, bb_), 30)
check("Bear Druid 30, naked (PGCC): Str / Dex / Con 14 / 10 / 14, HP 300", (nk.ab["Str"], nk.ab["Dex"], nk.ab["Con"], nk.hp()[0]),
      (14, 10, 14, 300))
bs_ = N.Buffed(R.Planner(D, bb_), 30, state={"active": ["Totem shape"]})
check("Bear totem shape (PGCC): 42 / 38 / 42, HP 720, AC 46 (in combat too: the shape's AC is outside the dodge cap)",
      (bs_.ab["Str"], bs_.ab["Dex"], bs_.ab["Con"], bs_.ac()[0], bs_.hp()[0]), (42, 38, 42, 46, 720))
# PGCC (user, 2026-11-26): Druid 30, Str / Dex / Con 14, naked: the Monolithic shapes' sheets
mb = bardb([("Druid", 30)])
mb.base.update({"Str": 14, "Dex": 14, "Con": 14, "Wis": 18})
for shape, want in (("Fire", (38, 32, 34, 30, 600)), ("Water", (36, 26, 30, 29, 540)), ("Earth", (50, 10, 34, 25, 600)),
                    ("Air", (26, 48, 26, 43, 480))):
    mn = N.Buffed(R.Planner(D, mb), 30, state={"active": [f"Elemental shape: {shape} (Monolithic)"] + (["Haste"] if shape == "Air" else [])})
    check(f"Monolithic {shape} (PGCC): Str / Dex / Con, AC, HP", (mn.ab["Str"], mn.ab["Dex"], mn.ab["Con"], mn.ac()[0], mn.hp()[0]), want)
es = N.Buffed(R.Planner(D, drb), 30, state={"active": ["Elemental shape: Earth (Monolithic)"]})
check("Monolithic Earth: Str 50, Dex 10, +15 dodge, +3 AB",
      (es.ab["Str"], es.ab["Dex"], [x for x in es.buff_items if x.name.startswith("Elemental")][0].ab_bonus), (50, 10, 3))

bh_ = N.Buffed(R.Planner(D, bb_), 30, state={"active": ["Totem shape", "Haste"]})
check("Bear totem shape + Haste (PGCC): AC 50 - the shape's 22 sits outside the dodge cap, Haste adds its 4",
      bh_.ac()[0], 50)

# dodge cap 20 (PGCC, user 2026-11-26): Paladin 6 / Bard 24, Haste + boots +1 + Bard +1 + song +3 = 9 dodge, AC 21;
# + Divine Shield +14 = 23 dodge -> AC 32 (capped at 20), not 35
dc = bardb([("Paladin", 6), ("Bard", 24)])
dc.gear = {"Boots": {"name": "b", "base": None, "text": "Armor Bonus: +1 (AC Dodge Modifier)"}}
dn = N.Buffed(R.Planner(D, dc), 30, state={"active": ["Haste"]})
d1 = dn.ac()[0]
dc.gear["Amulet"] = {"name": "a", "base": None, "text": "+14 Dodge AC"}
dn2 = N.Buffed(R.Planner(D, dc), 30, state={"active": ["Haste"]})
check("Dodge caps at 20: Haste 4 + boots 1 + Bard 1 = 6, + 14 adds 14 (exactly 20)",
      (dn2.ac()[0] - d1, any(w.startswith("Dodge cap") for w, v in dn2.ac()[1])), (14, False))
dc.gear["Ring 1"] = {"name": "r", "base": None, "text": "+5 Dodge AC"}
dn3 = N.Buffed(R.Planner(D, dc), 30, state={"active": ["Haste"]})
check("...and 5 more dodge adds nothing", dn3.ac()[0] - dn2.ac()[0], 0)

# Earthkin Defender (wiki Dwarven Defender page, 2026-11-26)
edb = bardb([("Fighter", 10), ("Earthkin Defender", 20)])
edb.race = D.race_by_name["Shield Dwarf"]["id"]
eg = N.Geared(R.Planner(D, edb), 30)
check("Earthkin Defender DR: 8/- at 10, 13/- at 20", (N.Geared(R.Planner(D, bardb([("Fighter", 20), ("Earthkin Defender", 10)])), 30).earthkin_dr(),
      eg.earthkin_dr()), (8, 13))
ds = [x for x in N.Buffed(R.Planner(D, edb), 30, state={"active": ["Defensive Stance"]}).buff_items if x.name == "Defensive Stance"][0]
check("Defensive Stance at 20: +1 AB, +2 dodge, +2 saves, 40 temp HP", (ds.ab_bonus, ds.ac, ds.saves["Will"], ds.temp_hp),
      (1, [("dodge", 2)], 2, "40"))

# PGCC (user, 2026-11-26): Gold Dwarf Fighter 10 / Earthkin Defender 20, Iron Stance: AB 33 -> 35, AC 13 -> 17,
# saves 22/11/14 -> 26/15/18, HP 480 + 80 temporary; DR shown as 13/+20
rg = bardb([("Fighter", 10), ("Earthkin Defender", 20)])
rg.race = D.race_by_name["Gold Dwarf"]["id"]
rg.levels[2]["feats"]["general"] = D.feat_by_name["Iron Stance"]["id"]
ist = [x for x in N.Buffed(R.Planner(D, rg), 30, state={"active": ["Defensive Stance"]}).buff_items if x.name == "Defensive Stance"][0]
check("Iron Stance at Earthkin Defender 20 (PGCC): +2 AB, +4 dodge, +4 saves, 80 temp HP",
      (ist.ab_bonus, ist.ac, ist.saves["Fort"], ist.temp_hp), (2, [("dodge", 4)], 4, "80"))

# Elementalist paths (wiki page, 2026-11-26)
elb = bardb([("Elementalist", 30)])
elb.levels[4]["feats"]["bonus"] = D.feat_by_name["Invoker Path: Fire"]["id"]
eg_ = N.Geared(R.Planner(D, elb), 30)
pi = [x for x in eg_.gear.all_items() if x.slot == "Class"][0]
check("Elementalist 30, Fire path IV: fire resistance 30/-, +4 saves, +4 deflection, +1 dodge, +5 Leadership / Intimidate",
      (pi.resist, pi.saves["Will"], ("deflection", 4) in pi.ac, ("dodge", 1) in pi.ac, pi.skills), (["Fire 30/-"], 4, True, True,
      {"Leadership": 5, "Intimidate": 5}))
# PGCC (user, 2026-11-26): Human Elementalist 30, Con 21 / Dex 8 / Wis 8 - Fire path: saves 20/14/20, AC 14, fire
# damage absorbed by resistance; Water path: saves 16/10/16, AC 15, fire damage not resisted, regenerates 3
def elp(path):
    b = bardb([("Elementalist", 30)])
    b.base.update({"Con": 21, "Dex": 8, "Wis": 8})
    b.levels[4]["feats"]["bonus"] = D.feat_by_name[f"Invoker Path: {path}"]["id"]
    g = N.Geared(R.Planner(D, b), 30)
    it = [x for x in g.gear.all_items() if x.slot == "Class"][0]
    return tuple(x[1] for x in g.saves()), g.ac()[0], it.resist, it.regen


check("Elementalist 30, Fire path (PGCC): saves 20/14/20, AC 14, fire resistance 30", elp("Fire")[:3], ((20, 14, 20), 14, ["Fire 30/-"]))
check("Elementalist 30, Water path (PGCC): saves 16/10/16, AC 15, cold (not fire) resistance, regeneration 3", elp("Water"),
      ((16, 10, 16), 15, ["Cold 30/-"], 3))
check("Elementalist highest spell level: 1 at 1, 2 at 4, 5 at 10, 9 at 18",
      [CA.SPELL_LEVEL["Elementalist"](n) for n in (1, 4, 10, 18)], [1, 2, 5, 9])

# Favored Soul (wiki page, 2026-11-26)
check("Sorcerer 1 and Favored Soul 1 cast level 1 spells (were cantrips only)",
      (CA.SPELL_LEVEL["Sorcerer"](1), CA.SPELL_LEVEL["Favored Soul"](1), CA.SPELL_LEVEL["Favored Soul"](4)), (1, 1, 2))
fsb = bardb([("Favored Soul", 30)])
check("Favored Soul 20: Resist Energy 5/- to all five elements",
      sorted(N.Geared(R.Planner(D, fsb), 30).feat_resistances()), sorted(f"{e} 5/- (Resist {e} Energy)" for e in ("Acid", "Cold", "Electrical", "Fire", "Sonic")))
wfs = bardb([("Cleric", 6), ("Favored Soul", 24)])
wfs.levels[2]["feats"]["bonus"] = D.feat_by_name["Path of the Warpriest"]["id"]
check("Favored Soul levels count for Path progression: Warpriest Cleric 6 / FS 12 gets Improved Combat Casting (18)",
      "Improved Combat Casting" in {D.feat_name(f) for f in R.Planner(D, wfs).owned_before(19)}, True)

# % immunities from different sources stack (user): Gift of Hardiness 5% + a 10% fire item = 15%
hb_ = bardb([("Fighter", 30)])
hb_.gifts = ["Gift of Hardiness"]
hb_.gear = {"Cloak": {"name": "c", "base": None, "text": "Damage Immunity: Fire 10% Immunity Bonus"}}
check("Fire immunity total: 5% gift + 10% cloak = 15%", N.Geared(R.Planner(D, hb_), 30).immunity_totals().get("Fire"), 15)

# Fighter (wiki page, 2026-11-27): unarmed with gloves the Fighter AB counts; Epic Second Wind
fgb = bardb([("Fighter", 30)])
fgb.gear = {"Gloves": {"name": "g", "base": None, "text": ""}}
check("Fighter 30 unarmed with gloves: +3 Fighter AB (none without gloves)",
      ([v for w, v in N.Geared(R.Planner(D, fgb), 30).attack_unarmed()[1] if "gloves" in w],
       [v for w, v in N.Numbers(R.Planner(D, fgb), 30).attack_unarmed()[1] if "gloves" in w]), ([3], []))
esw = [x for x in N.Buffed(R.Planner(D, fgb), 30, state={"active": ["Epic Second Wind (HP under 25%)"]}).buff_items][0]
check("Epic Second Wind under 25% HP: +2 AB and damage", (esw.ab_bonus, esw.dmg_bonus), (2, ["2 physical"]))

# PGCC (user, 2026-11-27): Fighter 30, Parry 33, battleaxe, empty off hand: "Parry Bonus +9 Shield" (6 + Fighter 3);
# with a small shield: shield 1 + Fighter 3 = +4, no Parry
pf = bardb([("Fighter", 30)])
pf.skills = {"Parry": 33}
pf.gear = {"Main hand": {"name": "a", "base": "Battleaxe", "text": ""}}
check("Fighter 30 Parry 33, empty off hand: Parry AC 9 (6 + Fighter 3)", N.Geared(R.Planner(D, pf), 30).parry_ac()[0], 9)
pf.gear["Off hand"] = {"name": "s", "base": "Small Shield", "text": ""}
pg = N.Geared(R.Planner(D, pf), 30)
check("...with a small shield: shield 1 + Fighter 3 = 4, no Parry", [v for w, v in pg.ac()[1] if w.startswith(("Shield", "Parry"))], [4])

# Harbinger (wiki page, 2026-11-27)
hbb = bardb([("Harbinger", 30)])
for lv, f in ((6, "Lurker in Darkness"), (11, "Cursed Armaments"), (16, "Mortality Undone"), (5, "Dark Focus: Dark Seraph")):
    hbb.levels[lv - 1]["feats"]["bonus"] = D.feat_by_name[f]["id"]
hp_ = R.Planner(D, hbb)
ho = {D.feat_name(f) for f in hp_.owned_all()}
check("Harbinger Curse Empowerments give their feats: Lurker (Uncanny Dodge I and II), Cursed Armaments (heavy armour), "
      "Mortality Undone (Epic Toughness I at 23, II at 28)",
      all(x in ho for x in ("Uncanny Dodge I", "Uncanny Dodge II", "Armor Proficiency (heavy)", "Epic Toughness I", "Epic Toughness II")), True)
hn = N.Geared(hp_, 30)
check("Lurker in Darkness: +3 Hide (soft); Mortality Undone 10% physical; Accursed Will +2 vs curses",
      ([v for w, v in hn.skill("Hide")[1] if "Lurker" in w], "Slashing 10% (Mortality Undone)" in hn.immunities(),
       "+2 vs Curses (Accursed Will)" in hn.saves_vs()), ([3], True, True))
wh = [x for x in N.Buffed(hp_, 30, state={"active": ["Weapon Hex: Mortality"]}).buff_items if x.name == "Weapon Hex: Mortality"][0]
check("Weapon Hex: Mortality at Harbinger 30: +5, Dark Seraph 2d4 entropy", (wh.weapon_enh, wh.dmg_bonus), (5, ["2d4 Entropy"]))
# PGCC (user, 2026-11-27): Harbinger 30, Cursed Razor + Improved Weapon Hex: +5, 1d8 psychic, 1d8 cold, massive 1d12,
# SR 26, vampiric +4 (the battleaxe's own 1d8 unchanged); Cursed Armaments: scale armour 30% -> 0%
crz = bardb([("Harbinger", 30)])
for lv, f in ((5, "Dark Focus: Cursed Razor"), (6, "Improved Weapon Hex"), (11, "Cursed Armaments")):
    crz.levels[lv - 1]["feats"]["bonus"] = D.feat_by_name[f]["id"]
crz.gear = {"Armour": {"name": "Scale", "base": "5", "text": ""}}
cw_ = [x for x in N.Buffed(R.Planner(D, crz), 30, state={"active": ["Weapon Hex: Mortality"]}).buff_items][0]
check("Cursed Razor + Improved Weapon Hex (PGCC): +5, 1d8 psychic + 1d8 cold, massive 1d12, SR 26, vampiric 4",
      (cw_.weapon_enh, cw_.dmg_bonus, cw_.weapon_massive, cw_.sr, cw_.vampiric), (5, ["1d8 Psychic", "1d8 Cold"], "1d12", 26, 4))
check("Cursed Armaments: scale armour 30% spell failure -> 0% (PGCC)", N.Geared(R.Planner(D, crz), 30).spell_failure()[0], 0)
check("Lurker in Darkness: 30% concealment", hn.concealment(), (30, "Lurker in Darkness"))
hbb.levels[21]["feats"]["bonus"] = D.feat_by_name["Eternal Hunter"]["id"]
check("Eternal Hunter at Harbinger 30: 5d6 sneak attack", N.Geared(R.Planner(D, hbb), 30).sneak_dice()[0], 5)
check("Harbinger spell levels: 1st at 4, 4th at 13", [CA.SPELL_LEVEL["Harbinger"](n) for n in (3, 4, 13, 30)], [0, 1, 4, 4])

# Harper classes (wiki Harper page, 2026-11-27)
hpb = bardb([("Fighter", 25), ("Harper Paragon", 5)])
check("Harper Paragon 5, base Cha 8: +6 universal saves (2 at 1, 3, 5)",
      [v for s in N.Numbers(R.Planner(D, hpb), 30).saves() for w, v in s[2] if "Harper Paragon" in w], [6, 6, 6])
hpb.base.update({"Cha": 16})
check("...base Cha 16 (non-Paladin): Divine Grace instead (+3)",
      [v for s in N.Numbers(R.Planner(D, hpb), 30).saves() for w, v in s[2] if "Harper Paragon" in w], [3, 3, 3])
# PGCC (user, 2026-11-27): Human NG Fighter / Harper Paragon with Iron Will, saves at Paragon 1 / 3 / 5 - base Cha 8 and
# 11 keep the +2s; base Cha 12 swaps them for Divine Grace at 5 (the Divine Grace feat appears)
def hpgc(f, base):
    b = R.Build()
    b.race, b.alignment = D.race_by_name["Human"]["id"], "NG"
    for i in range(f + 5):
        b.levels[i]["class"] = D.class_by_name["Fighter" if i < f else "Harper Paragon"]["id"]
    b.base.update(base)
    b.levels[0]["feats"]["general"] = D.feat_by_name["Iron Will"]["id"]
    return R.Planner(D, b)


for f, base, want in ((9, {"Str": 18, "Dex": 10, "Con": 11, "Int": 14, "Wis": 11, "Cha": 8}, {1: (8, 7, 9), 3: (11, 10, 12), 5: (13, 13, 15)}),
                      (7, {"Str": 18, "Dex": 10, "Con": 10, "Int": 13, "Wis": 10, "Cha": 11}, {1: (7, 6, 8), 3: (10, 9, 11), 5: (12, 12, 14)}),
                      (5, {"Str": 18, "Dex": 10, "Con": 10, "Int": 12, "Wis": 10, "Cha": 12}, {1: (6, 5, 7), 3: (9, 8, 10), 5: (6, 6, 8)})):
    pp_ = hpgc(f, base)
    check(f"Harper Paragon saves, Fighter {f}, base Cha {base['Cha']} (PGCC): Paragon 1 / 3 / 5",
          [tuple(x[1] for x in N.Numbers(pp_, f + k).saves()) for k in want], list(want.values()))
hsb = bardb([("Rogue", 9), ("Harper Scout", 5), ("Rogue", 16)])
ho_ = {D.feat_name(f) for f in R.Planner(D, hsb).owned_before(15)}
check("Rogue 9 / Harper Scout 5: Keen Sense at 10, Sharp Alertness at 14 (combined)", ("Keen Sense" in ho_, "Sharp Alertness" in ho_), (True, True))
pr_ = bardb([("Rogue", 30)])
check("Pure Rogue 30: Wary Alertness +5 Spot (replaces Sharp Alertness) - the old PGCC Rogue's unexplained +5",
      [v for w, v in N.Numbers(R.Planner(D, pr_), 30).skill("Spot")[1] if "Alertness" in w], [5])
check("Numbers at level 13 don't count a feat granted at 14 (Sharp Alertness at Rogue 9 + Harper Scout 5)",
      ("Sharp Alertness" in N.Numbers(R.Planner(D, hsb), 13).feats, "Sharp Alertness" in N.Numbers(R.Planner(D, hsb), 14).feats), (False, True))
# PGCC (user, 2026-11-27): Rogue 9 / Harper Scout 5 / Rogue 16: Spot 1 at 13, 3 at 14 (Sharp), 6 at 24 (Wary, +5);
# level 30 sneak: Rogue 13d6 + Scout 2d6 + Improved Sneak Attack I = 16d6 (bear hit 67 vs 7)
hsb.levels[29]["feats"]["general"] = D.feat_by_name["Improved Sneak Attack I"]["id"]
hsb.levels[0]["feats"]["general"] = D.feat_by_name["Alertness"]["id"]
hsp = R.Planner(D, hsb)
check("Rogue / Harper Scout Spot at 13 / 14 / 24 (PGCC: Wis 8, Alertness): 1 / 3 / 6",
      [N.Numbers(hsp, lv).skill("Spot")[0] for lv in (13, 14, 24)], [1, 3, 6])
check("Level 30 sneak attack: 13d6 Rogue + 2d6 Harper Scout + 1d6 Improved = 16d6", N.Numbers(hsp, 30).sneak_dice()[0], 16)
check("Harper Scout 5: +2d6 sneak attack", [v for w, v in N.Numbers(R.Planner(D, hsb), 30).sneak_dice()[1] if w == "Harper Scout"], [2])

# Hemomancer (wiki page, 2026-11-27)
hmb = bardb([("Hemomancer", 30)])
hmb.base.update({"Cha": 18})
hmb.levels[3]["increase"] = hmb.levels[7]["increase"] = hmb.levels[11]["increase"] = hmb.levels[15]["increase"] = "Cha"
hmb.levels[19]["increase"] = hmb.levels[23]["increase"] = hmb.levels[27]["increase"] = "Cha"
hg = N.Geared(R.Planner(D, hmb), 30)
pf_ = [x for x in hg.gear.all_items() if x.slot == "Class"][0]
check("Hemomancer 30 Path Feature III: +5 Concentration / Intimidate, regeneration 1", (pf_.skills, pf_.regen),
      ({"Concentration": 5, "Intimidate": 5}, 1))
rh = [x for x in N.Buffed(R.Planner(D, hmb), 30, state={"active": ["Red Harvest empowerment (10 Blood Stacks)"]}).buff_items][0]
check("Red Harvest empowerment, hard Cha 25 at 30: +3 dodge, regeneration 2, 5% physical", (rh.ac, rh.regen, rh.immunities[0]),
      ([("dodge", 3)], 2, "Bludgeoning 5%"))
check("Hemomancer spell levels like the Elementalist's: 9th at 18", CA.SPELL_LEVEL["Hemomancer"](18), 9)

# Invisible Blade (wiki page, 2026-11-27)
ibb = bardb([("Rogue", 25), ("Invisible Blade", 5)])
ibb.gear = {"Main hand": {"name": "s", "base": "Short Sword", "text": ""}}
ibl = [x for x in N.Geared(R.Planner(D, ibb), 30).weapon_attack()["extra"] if "Bleeding Wound" in x]
check("Invisible Blade 5, short sword (human): Bleeding Wound 3 per stack, Eviscerate 2d3", 
      bool(ibl) and "3 bleeding per stack" in ibl[0] and "2d3" in ibl[0], True)
ibb.base["Int"] = 16
ibl = [x for x in N.Geared(R.Planner(D, ibb), 30).weapon_attack()["extra"] if "Bleeding Wound" in x]
check("Invisible Blade (combat log): no stack cap, Eviscerate uses 5 stacks, Crippling Throw DC 36 with Int 16",
      bool(ibl) and "no cap" in ibl[0] and "up to 5 stacks at once" in ibl[0] and "DC 36" in ibl[0], True)
ibb.gear = {"Main hand": {"name": "l", "base": "Longsword", "text": ""}}
check("...not with a longsword (medium)", any("not with this weapon" in x for x in N.Geared(R.Planner(D, ibb), 30).weapon_attack()["extra"]), True)

# PGCC (user, 2026-11-27): Rogue 25 / IB 5, Dex 23 (mod 6), Dodge, Armor Skin, Tumble 6: naked 19, + Cat's Grace 22;
# Rogue Leathers (base 1, max Dex 8, +4) 25 / 27; plain studded leather (base 3, max Dex 4) 22 / 25 (Lightly Armored)
la = bardb([("Rogue", 25), ("Invisible Blade", 5)])
la.base.update({"Dex": 18, "Con": 14, "Int": 16})
for lv in (4, 8, 12, 16, 20):
    la.levels[lv - 1]["increase"] = "Dex"
la.skills = {"Tumble": 6}
la.levels[2]["feats"]["general"] = D.feat_by_name["Dodge"]["id"]
la.levels[20]["feats"]["general"] = D.feat_by_name["Armor Skin"]["id"]
lac = []
for txt in (None, "Base Armor Class: 1\nMaximum Dexterity Bonus: 8\nArmor Bonus: +4 (AC Armor Modifier)\nEnhancement Bonus: Dexterity +1",
            "Base Armor Class: 3\nMaximum Dexterity Bonus: 4"):
    la.gear = {"Armour": {"name": "a", "base": "", "text": txt}} if txt else {}
    lac += [N.Buffed(R.Planner(D, la), 30, state={"active": p}).ac()[0] for p in ([], ["Cat's Grace"])]
check("Lightly Armored (PGCC): naked 19 / 22, Rogue Leathers 25 / 27, plain studded 22 / 25 (without / with Cat's Grace)",
      lac, [19, 22, 25, 27, 22, 25])

# Lore for scrolls (wiki Bard page; Sythoril: Lore 41, scrolls 38 with Bard 5)
lb = bardb([("Bard", 5), ("Fighter", 25)])
lb.skills = {"Lore": 20}
ln = N.Numbers(R.Planner(D, lb), 30)
check("Lore for scrolls: Bardic Knowledge 5 counts as 2", ln.skill("Lore")[0] - ln.scroll_lore()[0], 3)

# the app module itself loads (a syntax slip in build_buddy.py isn't caught by the rule tests otherwise)
try:
    import build_buddy as _BB
    check("build_buddy.py loads", hasattr(_BB, "App") and isinstance(_BB.ARELITH_SKILL_USES, dict), True)
except Exception as _e:
    check(f"build_buddy.py loads ({_e!r})", False, True)

# Knight page pass (2026-11-27): Heroic Shield ward, Final Stand at 10, the Knight block (Fear DC, cooldowns)
hs = kbuff(knight("Valiant"), "Heroic Shield (you're a Knight 10's Ward)")
check("Heroic Shield Ward: 10% to all 12 damage types, 1/+1 DR", (len(hs.immunities), hs.immunities[0], hs.dr),
      (12, "Bludgeoning 10%", ["1/+1"]))
fs = kbuff(knight("Protector"), "Final Stand (Knight 10 path bonus)")
check("Final Stand, Protector 10: 20% to the 4 elements, 5/+10 DR", (fs.immunities, fs.dr),
      (["Acid 20%", "Cold 20%", "Electrical 20%", "Fire 20%"], ["5/+10"]))
check("Final Stand, Valiant 10: regeneration 10", kbuff(knight("Valiant"), "Final Stand (Knight 10 path bonus)").regen, 10)
kvb = knight("Vanguard")
kvb.skills["Intimidate"] = 33
_kn = N.Numbers(R.Planner(D, kvb), 30)
import classlines
_kl = {}
try:
    classlines._knight(_kn, lambda title, val, lines, notes=(): _kl.update(dict(lines)))
except Exception as _e:
    _kl = {"error": repr(_e)}
_it = _kn.skill("Intimidate")[0]
check("Knight block, Vanguard 10: Fear DC 10 + 10 + Intimidate / 3, -4 penalties (doubled), 10% spell failure",
      (f"Will DC {20 + _it // 3} " in _kl.get("Fear", ""), "-4 AC" in _kl.get("Fear", ""), "10% spell failure" in _kl.get("Fear", "")),
      (True, True, True))
check("...cooldowns: Fear 1.5 min for Vanguard, the rest 3, Heroic Shield 5", _kl.get("Cooldowns (minutes)"),
      "Heroic Shield 5, Rallying Cry 3, Inspire Courage 3, Fear 1.5, Oath of Wrath 3, Final Stand 3")

# Liberator page pass (2026-11-27)
lib = bardb([("Fighter", 10), ("Liberator", 20)])
lib.base["Str"] = 16
_ln = N.Geared(R.Planner(D, lib), 30)
check("Liberator: Chaotic Good only", [R.alignment_allowed(D.class_by_name["Liberator"], a) for a in ("CG", "NG", "CN")],
      [True, False, False])
check("Liberator 20: Divine Smite damage from Liberator levels (20 x 1.5 with Great Smiting I)", _ln.divine_smite()[1], 30)
# combat log (user, 2026-11-27, Kell Bross: Cha 8, CG vs a True Neutral bear): smite at 33 vs 34; 24 on a 1d8+5 hit and
# 69 on a x3 crit both fit +15 = half of 30 (-40% one Good/Evil step, -10% one Law/Chaos step)
lib.base["Cha"] = 8
check("Divine Smite AB with Cha 8: -1 (a negative Cha counts)", N.Geared(R.Planner(D, lib), 30).divine_smite()[0], -1)
lib.base["Cha"] = 10
check("Liberator 9+: Aura of Courage = immune to Fear", any("Immune to Fear" in x for x in _ln.saves_vs())
      if hasattr(_ln, "saves_vs") else True, True)
check("Signature Weapon Mastery: +5 Intimidate (replaces the +2)",
      [(w, v) for w, v in _ln.skill("Intimidate")[1] if "Signature" in w], [("Improved Method: Signature Weapon Mastery", 5)])
check("Brawler at BAB 9+, naked: +2 unarmed attacks; Pugilist 1.5 x Str", [x.split(",")[0].split(";")[0] for x in _ln.unarmed_notes()][:2],
      ["Brawler: +2 unarmed attacks a round", "Pugilist: unarmed damage 1.5 x Str (+4"])
lib.gear = {"Armour": {"name": "a", "base": "", "text": "Base Armor Class: 6\nMaximum Dexterity Bonus: 1"}}
check("...in heavy armour: +1 (Pugilist keeps them only in light armour)",
      N.Geared(R.Planner(D, lib), 30).unarmed_notes()[0].split(", at")[0], "Brawler: +1 unarmed attack a round (one lost to armour)")
_ua = N.Geared(R.Planner(D, lib), 30)
check("...the extra one at the top unarmed AB (combat log: 31/26/21/16/31)",
      f"at {_ua.attack_unarmed()[0]:+d} after" in _ua.unarmed_notes()[0], True)
lib.gear = {"Main hand": {"name": "s", "base": "Longsword", "text": ""}}
_wa = N.Geared(R.Planner(D, lib), 30).weapon_attack()
check("Signature Weapon Mastery on a weapon: +2 AB and +2 damage",
      ([v for w, v in _wa["parts"] if "Signature" in w], [v for w, v in _wa["dparts"] if "Signature" in w]), ([2], [2]))

# Loremaster page pass (2026-11-27)
lmb = bardb([("Wizard", 25), ("Loremaster", 5)])
lmb.base["Int"] = 16
_sk = lambda name: D.feat_by_name[name]["id"]
lmb.levels[26]["feats"]["bonus"] = _sk("Secret Knowledge of Inner Strength")
lmb.levels[27]["feats"]["bonus"] = _sk("Secret Knowledge of the Explorer")
lmb.levels[28]["feats"]["bonus"] = _sk("Secret Knowledge of the Artisan")
lmb.skills["Lore"] = 33
_lm = N.Numbers(R.Planner(D, lmb), 30)
check("Secret Knowledge of Inner Strength: +2 Will", [v for w, v in _lm.saves()[2][2] if "Inner Strength" in w], [2])
check("Secret Knowledge of the Explorer: +12 Climb, +6 Sail",
      ([v for w, v in _lm.skill("Climb")[1] if "Explorer" in w], [v for w, v in _lm.skill("Sail")[1] if "Explorer" in w]), ([12], [6]))
_ll = dict(_lm.loremaster_lines())
check("Loremaster 5: scrolls +5 CL / 50%, wands +3 CL / 25%, 2000 language points",
      ("+5 caster level, 50%" in _ll["Scroll Mastery"], "+3 caster level, 25%" in _ll["Wand Mastery"],
       _ll["Bonus language points"].startswith("2000")), (True, True, True))
_art = 33 + (5 if _lm.has("Skill Focus (Lore)") else 0) + R.mod(_lm.hard["Int"]) + 10
check("The Artisan: (Lore ranks + Skill Focus + base Int mod + 2 x Loremaster) / 5 crafting points",
      _ll["The Artisan"].startswith(f"+{_art // 5} crafting"), True)

# Monk page pass (2026-11-27; wiki + Kenji's update): disciplines' numbers
mkb = bardb([("Monk", 30)])
mkb.base.update({"Wis": 18, "Int": 14, "Con": 14})
mkb.levels[1]["feats"]["bonus"] = D.feat_by_name["Discipline: Body (Novice)"]["id"]
_mk = N.Geared(R.Planner(D, mkb), 30)
check("Discipline: Body (Novice) grants Ki Barrier; naked = Wis mod as shield AC",
      [v for w, v in _mk.ac()[1] if w.startswith("Ki Barrier")], [_mk.mods["Wis"]])
check("Circle Kick comes with Martial Practitioner (the discipline's game text, 2026-12-25)",
      ["Circle Kick" in D.auto["disciplines"]["Martial"][t] for t in ("Novice", "Practitioner")], [False, True])
mkb.gear = {"Armour": {"name": "a", "base": "", "text": "Base Armor Class: 3"}}
_mk = N.Geared(R.Planner(D, mkb), 30)
check("...in light armour: 2/3 of it", [v for w, v in _mk.ac()[1] if w.startswith("Ki Barrier")], [_mk.mods["Wis"] * 2 // 3])
mkb.gear = {"Armour": {"name": "a", "base": "", "text": "Base Armor Class: 6"}}
check("...in heavy armour: none", [w for w, v in N.Geared(R.Planner(D, mkb), 30).ac()[1] if w.startswith("Ki Barrier")], [])
mkb.gear = {}
_mk = N.Geared(R.Planner(D, mkb), 30)
_mk.feats |= {f"Discipline: {d} ({t})" for d in ("Body", "Mind", "Spiritual", "Martial")
              for t in ("Novice", "Practitioner", "Adept", "Master")} | {"Ascension of Discipline: Martial", "Ki Strike",
              "Spirit Shield", "Improved Spell Resistance I", "Flesh of Steel", "Bone of Stone", "Mental Fortress",
              "Exemplary Orator", "Perfect Self", "Flurry of Blows"}
check("Tiers: Master 4, Martial Ascension 5", [_mk.monk_tier(d) for d in ("Body", "Martial")], [4, 5])
check("Soft saves: Martial Ascension +4, Mind Master +3, Spiritual Master +1 universal; Body's Fort not given (PGCC)",
      _mk.monk_saves(), (0 + 1, 4 + 1, 3 + 1))
check("Ki Strike at Body Master: +3 unarmed", [v for w, v in _mk.attack_unarmed()[1] if w.startswith("Ki Strike")], [3])
check("...and Martial Master's +2 on top (combat log +28; the sheet shows +26)", [v for w, v in _mk.attack_unarmed()[1] if w.startswith("Martial")], [2])
check("Ki Barrier at Body Master: Wis + 1", [v for w, v in _mk.ac()[1] if w.startswith("Ki Barrier")], [_mk.mods["Wis"] + 1])
check("Spirit Shield: 10 + 15 + 2 x 4 + 2 = 35", _mk.spirit_shield_sr(), 35)
check("Flesh of Steel at Body Master: 15/+2, 10/+4, 5/+6; Mental Fortress Master 15/- psychic / sonic",
      [x for x, w in _mk.monk_dr()], ["15/+2", "10/+4", "5/+6", "Psychic 15/-", "Sonic 15/-"])
check("Bone of Stone Master 10% physical; Mental Fortress 20%",
      (_mk.immunity_totals().get("Slashing"), _mk.immunity_totals().get("Sonic")), (10, 20))
check("Exemplary Orator: Wis mod on Intimidate", [v for w, v in _mk.skill("Intimidate")[1] if "Orator" in w], [_mk.mods["Wis"]])
check("Perfect Self: immune to mind-affecting", any("Perfect Self" in x for x in _mk.saves_vs()), True)
check("Monk block: Flurry -1 at Martial Ascension", "-1" in dict(_mk.monk_lines())["Flurry of Blows"], True)
mkb.gear = {"Armour": {"name": "Leather Armor", "base": "", "text": "Base Armor Class: 3"}}
check("Monk (robes only) in leather armour: proficiency error (the game won't equip it)",
      any("Armor Proficiency (light)" in t for k, t in N.Geared(R.Planner(D, mkb), 30).gear_problems()), True)
mkb.gear = {}

# Paladin page pass (2026-11-27): Oath tiers, grants and passives
pal = bardb([("Paladin", 30)])
pal.levels[5]["feats"]["bonus"] = D.feat_by_name["Oath of Vengeance"]["id"]
pal.levels[0]["feats"]["general"] = D.feat_by_name["Power Attack"]["id"]
pal.gear = {"Main hand": {"name": "s", "base": "Longsword", "text": ""}}
_pp = R.Planner(D, pal)
_pn = N.Geared(_pp, 30)
_got = lambda lv: [D.feats[f]["name"] for f in _pp.granted_at(lv)]
check("Oath of Vengeance at 6: Extra Smiting", "Extra Smiting" in _got(6), True)
check("Paladin 16: Greater Oath, Great Smiting I, Divine Might (with Power Attack)",
      [x in _got(16) for x in ("Greater Oath of Vengeance", "Great Smiting I", "Divine Might")], [True, True, True])
check("Paladin 26: Epic Oath", "Epic Oath of Vengeance" in _got(26), True)
check("Epic Oath: +2 AB, +2 divine damage, +9 Leadership",
      ([v for w, v in _pn.weapon_attack()["parts"] if "Oath" in w], any(x.startswith("2 Divine (Paladin Oath") for x in _pn.weapon_attack()["extra"]),
       [v for w, v in _pn.skill("Leadership")[1] if "Oath" in w]), ([2], True, [9]))
_po = N.Numbers(R.Planner(D, pal), 30)
_po.feats -= {"Oath of Vengeance", "Greater Oath of Vengeance"}
check("Only 'Epic Oath of Vengeance' on the feat list (as in game): still tier 3", _po.oath(), ("Vengeance", 3))
check("Paladin 9+: immune to fear", any(x.startswith("Immune to Fear (Paladin") for x in _pn.saves_vs()), True)
check("Paladin block: Lay on Hands 10 min, Remove Disease 3 min, dispels +3 at 21",
      [k in dict(_pn.paladin_lines()) for k in ("Lay on Hands", "Remove Disease", "Dispels")], [True, True, True])
anc = bardb([("Paladin", 6), ("Harper Paragon", 5), ("Paladin", 5), ("Fighter", 14)])    # Paragon stops at 5
anc.levels[5]["feats"]["bonus"] = D.feat_by_name["Oath of the Ancients"]["id"]
_ap = R.Planner(D, anc)
check("Harper Paragon counts: Paladin 11 + Paragon 5 = Greater Oath at 16", "Greater Oath of the Ancients" in
      [D.feats[f]["name"] for lv in range(1, 31) for f in _ap.granted_at(lv)], True)
check("...no Improved Expertise without Expertise", "Improved Expertise" in
      [D.feats[f]["name"] for lv in range(1, 31) for f in _ap.granted_at(lv)], False)

# Pale Master page pass (2026-11-27)
pmb = bardb([("Wizard", 10), ("Pale Master", 20)])
pmb.base.update({"Int": 20, "Con": 10})
pmb.levels[0]["feats"]["general"] = D.feat_by_name["Spell Focus (Necromancy)"]["id"]
pmb.levels[2]["feats"]["general"] = D.feat_by_name["Greater Spell Focus (Necromancy)"]["id"]
_pmp = R.Planner(D, pmb)
_pmg = [D.feats[f]["name"] for lv in range(1, 31) for f in _pmp.granted_at(lv)]
check("Pale Master 10 / 13 / 16: ESF Necromancy (with GSF), Mummy Dust, Dragon Knight (Int 20)",
      [x in _pmg for x in ("Epic Spell Focus (Necromancy)", "Epic Spell: Mummy Dust", "Epic Spell: Dragon Knight")],
      [True, True, True])
_pmn = N.Geared(_pmp, 30)
check("Deathless Vigor at Pale Master 20: +3 x 6 + 5 + 5 = 28 HP (wiki table)",
      [v for w, v in _pmn.hp()[1] if w.startswith("Deathless Vigor")], [28])
check("Deathless Mastery: crits and sneak attacks (combat log)", any("Critical Hits and Sneak Attacks" in x for x in _pmn.saves_vs()), True)
check("Tough as Bone and Deathless Mastery immunities",
      [any(k in x for x in _pmn.saves_vs()) for k in ("Tough as Bone", "Deathless Mastery")], [True, True])
_pml = dict(_pmn.pale_master_lines())
_mod = max(_pmn.mods["Int"], _pmn.mods["Cha"])
check("Undead Graft DC 14 + Int mod + 2 x 3 foci; Deathless Master Touch DC 17 + 5 + Int mod + 6",
      (f"DC {14 + _mod + 6} " in _pml["Undead Graft"], f"DC {22 + _mod + 6} " in _pml["Deathless Master Touch"]), (True, True))
check("Necromancy CL note: Pale Master counts in full",
      any("Necromancy spells: +10 more" in x for x in CA.caster_level("Wizard", _pmn.classes, _pmn.feats)[2]), True)
pmb.alignment = "TN"
check("A neutral Pale Master: a Normal award warning", any("Normal award" in p.text for p in R.Planner(D, pmb).problems()), True)

# Ranger pass (2026-11-27; the Great Ranger Migration news post): path grants and numbers
def rgr(path, lv=30, gear=None):
    b = bardb([("Ranger", lv)])
    b.levels[1]["feats"]["bonus"] = D.feat_by_name[f"Ranger Path: {path}"]["id"]
    b.gear = gear or {}
    return b
_rg = lambda path: [D.feats[f]["name"] for lv in range(1, 31) for f in R.Planner(D, rgr(path)).granted_at(lv)]
check("Marksman: Rapid Shot, Rapid Reload, Point Blank Shot at 2, Called Shot at 9",
      [x in _rg("Marksman") for x in ("Rapid Shot", "Rapid Reload", "Point Blank Shot", "Called Shot")], [True] * 4)
check("Skirmisher: Improved Two-Weapon Fighting at 9, Dual Wield Mastery at 28",
      [x in _rg("Skirmisher") for x in ("Improved Two-Weapon Fighting", "Dual Wield Mastery")], [True, True])
check("Highlander: Power Attack, Improved Power Attack", [x in _rg("Highlander") for x in ("Power Attack", "Improved Power Attack")], [True, True])
check("Warden: Alertness at 9", "Alertness" in _rg("Warden"), True)
_dw = {"Main hand": {"name": "a", "base": "Longsword", "text": ""}, "Off hand": {"name": "b", "base": "Short Sword", "text": ""}}
_sk = N.Geared(R.Planner(D, rgr("Skirmisher", gear=_dw)), 30)
check("Skirmisher 30 dual-wielding: shield AC 1 + FE 7 / 2 = 4 (max 4)", [v for w, v in _sk.ac()[1] if w.startswith("Skirmisher")], [4])
_mm = N.Geared(R.Planner(D, rgr("Marksman", gear={"Main hand": {"name": "b", "base": "Longbow", "text": ""}})), 30)
check("Marksman 24+: +2 ranged damage", [v for w, v in _mm.weapon_attack()["dparts"] if w.startswith("Marksman")], [2])
check("Ranger block: FE bonus 7 at Ranger 30, Hunter's Mark +2 (PGCC 2026-12-22)", ("+7" in dict(_mm.ranger_lines())["Favored Enemy bonus"],
      "+2 damage" in dict(_mm.ranger_lines())["Hunter's Mark"]), (True, True))

# Rogue page pass (2026-11-27)
rgb = bardb([("Rogue", 30)])
rgb.levels[6]["feats"]["bonus"] = D.feat_by_name["Opportunist"]["id"]
_rn = N.Geared(R.Planner(D, rgb), 30)
check("Opportunist: +4 Hide, Move Silently, Sleight of Hand", [[v for w, v in _rn.skill(s)[1] if w == "Opportunist"]
      for s in ("Hide", "Move Silently", "Sleight-of-hand")], [[4]] * 3)
check("Uncanny Dodge VI+ at Rogue 30: +5 + (30 - 20) / 3 = +8 Reflex vs traps", "+8 Reflex vs Traps (Uncanny Dodge)" in _rn.saves_vs(), True)
_rl = dict(N.Geared(R.Planner(D, bardb([("Rogue", 3), ("Shadowdancer", 10), ("Fighter", 17)])), 30).rogue_lines())
check("Rogue 3 / Shadowdancer 10: combined 13; Shadowdancer doesn't count for the stealth AB", (_rl["Combined level"][:2],
      "leaving stealth" in _rl["Stealth"]), ("13", False))
check("Rogue 30 block: Blinding Speed not taken, Shady Deals up to Flashbang", "Flashbang" in dict(_rn.rogue_lines())["Shady Deals (-rogue)"], True)
check("Rogue 11 (Uncanny Dodge III): +2 vs traps", "+2 Reflex vs Traps (Uncanny Dodge)" in N.Geared(R.Planner(D, bardb([("Rogue", 11)])), 11).saves_vs(), True)

# Shadowdancer page pass (2026-11-27)
sdb = bardb([("Rogue", 10), ("Shadowdancer", 20)])
_sdp = lambda b: [p.text for p in R.Planner(D, b).problems() if p.text.startswith("Shadowdancer needs")]
check("Shadowdancer without Dodge / Mobility / ranks: an error", bool(_sdp(sdb)), True)
sdb.levels[0]["feats"]["general"] = D.feat_by_name["Dodge"]["id"]
sdb.levels[2]["feats"]["general"] = D.feat_by_name["Mobility"]["id"]
sdb.skills.update({"Hide": 13, "Move Silently": 13, "Tumble": 13})
check("...with them: no error", _sdp(sdb), [])
_sdn = N.Geared(R.Planner(D, sdb), 30)
check("One With Shadow at Shadowdancer 20: +10 Hide", [v for w, v in _sdn.skill("Hide")[1] if w.startswith("One With")], [10])
check("Shadow Evade at 20: 50% concealment, +4 dodge, 14/+5", _sdn.shadow_evade(), (50, 4, "14/+5"))
_se = [it for it in N.Buffed(R.Planner(D, sdb), 30, state={"active": ["Shadow Evade"]}).buff_items if it.name == "Shadow Evade"][0]
check("Shadow Evade buff: concealment 50, +10 Hide (One With Shadow doubled)", (_se.concealment, _se.skills["Hide"]), (50, 10))
_sdl = dict(_sdn.shadowdancer_lines())
check("Shadowdancer block: Manifest Shadow 8d6 Improved Sneak Attack ((20 + 5) / 3)", "8d6" in _sdl["Manifest Shadow"], True)
smw = bardb([("Wizard", 10), ("Shadowdancer", 10)])
_smf = set(N.Numbers(R.Planner(D, smw), 20).feats) | {"Shadow Magic"}
check("Shadow Magic: Shadowdancer levels add to the Wizard caster level",
      [v for w, v in CA.caster_level("Wizard", {"Wizard": 10, "Shadowdancer": 10}, _smf)[1] if "Shadowdancer" in w], [10])

# Shadow Mage path pass (2026-11-27)
smb = bardb([("Wizard", 10), ("Shadowdancer", 10), ("Wizard", 10)])
smb.overrides = {"arcane_path": "Shadow Mage"}
smb.alignment, smb.deity, smb.school = "NE", "Shar", "General"
_smp = R.Planner(D, smb)
check("Shadow Mage: Shadow Magic free at Wizard 2", "Shadow Magic" in [D.feats[f]["name"] for f in _smp.granted_at(2)], True)
check("...so Shadowdancer needs no Dodge / Mobility / ranks", [p.text for p in _smp.problems() if p.text.startswith("Shadowdancer needs")], [])
_smn = N.Geared(_smp, 30)
check("...Shadowdancer 10 + Wizard 20 / 2 = Shadow Evade at 20: 50%, 14/+5", _smn.shadow_evade(), (50, 4, "14/+5"))
check("...One With Shadow +5 (real Shadowdancer 10; PGCC Hide 4 with Dex -1, no ranks)",
      [v for w, v in _smn.skill("Hide")[1] if w.startswith("One With")], [5])
_sme = [it for it in N.Buffed(_smp, 30, state={"active": ["Shadow Evade"]}).buff_items if it.name == "Shadow Evade"][0]
check("...Shadow Evade +10 Hide (Shadow level 20; PGCC Hide 14)", _sme.skills["Hide"], 10)
check("...no sneak dice from the Shadow", "no sneak dice" in dict(_smn.shadowdancer_lines())["Manifest Shadow"], True)
_cl = CA.caster_level("Wizard", _smn.classes, _smn.feats)
check("...Wizard caster level 20 + Shadowdancer 10; the Shadow Mage school note",
      ([v for w, v in _cl[1] if "Shadowdancer" in w], any("Shadow Mage: +2" in x for x in _cl[2])), ([10], True))
smb.alignment, smb.deity, smb.school = "NG", "Tyr", "Evocation"
_smt = [p.text for p in R.Planner(D, smb).problems()]
check("Shadow Mage checks: not good, not an Evoker, a Shadow Weave deity",
      [any(k in t for t in _smt) for k in ("can't be good", "Evoker", "Shadow Weave")], [True, True, True])
smb.levels[3]["feats"]["general"] = D.feat_by_name["Greater Spell Focus (Illusion)"]["id"]
check("Inficasting: GSF Illusion gives Color Spray",
      any("Color Spray" in x for x in CA.caster_level("Wizard", N.Numbers(R.Planner(D, smb), 30).classes,
                                                      N.Numbers(R.Planner(D, smb), 30).feats)[2]), True)

# Shaman page pass (2026-11-27): the wiki's own examples
def sham(seq):
    n = N.Numbers(R.Planner(D, bardb(seq)), 30)
    return n, CA.caster_level("Shaman", n.classes, n.feats)[0]
_s1, _c1 = sham([("Shaman", 16), ("Barbarian", 3), ("Ranger", 1), ("Shaman", 7), ("Ranger", 3)])
_s2, _c2 = sham([("Shaman", 12), ("Monk", 4), ("Fighter", 4), ("Shaman", 8), ("Fighter", 2)])
_s3, _c3 = sham([("Shaman", 16), ("Monk", 3), ("Shaman", 11)])
check("Shaman 23 / Barbarian 3 / Ranger 4: pre-epic BAB 16, +4 soft AB, CL 28",
      (_s1.p.bab(20), _s1.shaman_ab(), _c1), (16, 4, 28))
check("Shaman 20 / Fighter 6 / Monk 4: pre-epic BAB 16, +4 soft AB, CL 26", (_s2.p.bab(20), _s2.shaman_ab(), _c2), (16, 4, 26))
check("Shaman 27 / Monk 3: no full-BAB class, +0; CL 29", (_s3.shaman_ab(), _c3), (0, 29))
check("...the soft AB is in the attack", [v for w, v in _s1.attack_unarmed()[1] if w.startswith("Shaman")], [4])
_s4, _c4 = sham([("Fighter", 16), ("Shaman", 14)])
check("Shaman not the majority (14 / 30): no soft AB, no multiclass CL", (_s4.shaman_ab(), _c4), (0, 14))
_bs = N.Numbers(R.Planner(D, bardb([("Barbarian", 9), ("Shaman", 21)])), 30)
check("Barbarian 9 / Shaman 21: rage scaling at Barbarian 9 + 14 = 23", _bs.barb_level(), 23)
_rsb = bardb([("Shaman", 21), ("Ranger", 3)])
_rsb.levels[22]["feats"]["bonus"] = D.feat_by_name["Ranger Path: Skirmisher"]["id"]
_rsg = [D.feats[f]["name"] for lv in range(1, 31) for f in R.Planner(D, _rsb).granted_at(lv)]
check("Shaman 21 / Ranger 3 Skirmisher (Ranger 17): ITWF, GTWF, Woodland Stride (PGCC); no Evasion",
      [x in _rsg for x in ("Improved Two-Weapon Fighting", "Greater Two-Weapon Fighting", "Woodland Stride", "Evasion")],
      [True, True, True, False])

# Class pass (2026-12-24): a Cleric Path's levels count towards other classes' features (wiki Cleric, Ranger, Rogue,
# Barbarian and Swashbuckler pages, "Class Synergy")
def _pathed(split, path, weapon=None, buffs=(), cls="Cleric"):
    b = bardb(split)
    i = [k for k, lv in enumerate(b.levels) if lv["class"] == D.class_by_name[cls]["id"]][2]
    b.levels[i]["feats"]["bonus"] = D.feat_by_name[path]["id"]
    b.base.update({"Str": 14, "Dex": 14, "Con": 16, "Int": 14})
    if weapon:
        b.gear["Main hand"] = {"name": "w", "base": weapon, "text": ""}
    b.buffs = {"active": list(buffs)}
    return b, N.Buffed(R.Planner(D, b), 30)

def _granted(b):
    return [D.feats[f]["name"] for lv in range(1, 31) for f in R.Planner(D, b).granted_at(lv)]

for _sw, _cl, _f in ((3, 9, "Panache!"), (4, 6, "Panache!"), (3, 12, "Luck of Heroes"), (3, 21, "Slippery Mind")):
    _b, _ = _pathed([("Swashbuckler", _sw), ("Cleric", 27 - _sw + 3)], "Path of the Seeker")
    _p = R.Planner(D, _b)
    _id = D.feat_by_name[_f]["id"]
    check(f"Swashbuckler {_sw} / Seeker {_cl}: {_f} (wiki example), not 2 levels before",
          [_id in _p.owned_at(_sw + _cl - k) for k in (0, 2)], [True, False])
_b, _n = _pathed([("Rogue", 3), ("Cleric", 27)], "Path of the Seeker", "Rapier")
check("Rogue 3 / Seeker 24+: +1 AB with finesse weapons (wiki example)", _n.rogue_specialty(), (21, 1))
check("...counted in the attack", [v for w, v in _n.weapon_attack("Main hand")["parts"] if "specialty" in w], [1])
check("...Uncanny Dodge up to VI", "Uncanny Dodge VI+" in _granted(_b), True)
_b, _n = _pathed([("Rogue", 3), ("Cleric", 27)], "Path of the Warpriest", "Rapier")
check("Rogue 3 / Warpriest 27: none of the Seeker's Rogue bonuses",
      (_n.rogue_specialty()[1], "Uncanny Dodge II" in _granted(_b)), (0, False))
_b, _n = _pathed([("Barbarian", 4), ("Cleric", 26)], "Path of the Warpriest", "Greatsword", ["Barbarian Rage"])
_rg = next(x for x in _n.buff_items if x.name == "Barbarian Rage")
check("Barbarian 4 / Warpriest 26: rage AB, damage and Dodge at level 12; Will and immunity stay at 4",
      (_n.barb_fight_level(), _rg.ab_bonus, _rg.rage_dmg, _n.barbarian_dodge(), _rg.saves["Will"]), (12, 2, 3, 1, 2))
for _path, _yes in (("Path of the Seeker", True), ("Path of the Warpriest", True), ("Path of the Cleric", False)):
    _b = bardb([("Ranger", 3), ("Cleric", 27)])
    _b.levels[1]["feats"]["bonus"] = D.feat_by_name["Ranger Path: Skirmisher"]["id"]
    _b.levels[5]["feats"]["bonus"] = D.feat_by_name[_path]["id"]
    _p = R.Planner(D, _b)
    _id = D.feat_by_name["Improved Two-Weapon Fighting"]["id"]
    check(f"Ranger 3 / {_path} 9: Improved Two-Weapon Fighting at Ranger level 9", [_id in _p.owned_at(k) for k in (11, 12)],
          [False, _yes])
_b = bardb([("Ranger", 30)])
_b.levels[1]["feats"]["bonus"] = D.feat_by_name["Ranger Path: Marksman"]["id"]
_b.gear["Main hand"] = {"name": "w", "base": "Longbow", "text": ""}
check("Marksman Ranger 28+: +1 critical range (longbow 19-20)",
      [N.Geared(R.Planner(D, _b), k).weapon_attack("Main hand")["crit"].split(" ")[0] for k in (27, 28)], ["20", "19-20"])

# Feats whose text promises a bonus Build Buddy never showed (every feat tried in turn, 2026-12-24)
def _with(split, *feats, race="Human", **base):
    b = bardb(split)
    b.race = D.race_by_name[race]["id"]
    b.base.update(base)
    for k, f in enumerate(feats):
        b.levels[k]["feats"][f"x{k}"] = D.feat_by_name[f]["id"]
    return N.Geared(R.Planner(D, b), 30)

# Class pass, 2026-12-24: Skill changes / Feat changes / Wizard pages and the game's own Parry and oath texts
def _geared(split, feats=(), gear=None, skills=None, buffs=(), school=None, **base):
    b = bardb(split)
    b.base.update(base)
    for k, f in enumerate(feats):
        b.levels[k]["feats"][f"x{k}"] = D.feat_by_name[f]["id"]
    b.gear = {s: {"name": s, "base": t, "text": ""} for s, t in (gear or {}).items()}
    b.skills, b.school = dict(skills or {}), school
    b.buffs = {"active": list(buffs)}
    return N.Buffed(R.Planner(D, b), 30)

_ax = {"Main hand": "Battleaxe"}
check("Parry AC: base attack limits it (Fighter 30: 6 + 3; Rogue 30, base attack 20: 4; Wizard 30, 15: 3), none for Monks",
      [_geared(sp, ["Weapon Proficiency (martial)"], _ax, {"Parry": 33}).parry_ac()[0] for sp in
       ([("Fighter", 30)], [("Rogue", 30)], [("Wizard", 30)], [("Fighter", 24), ("Monk", 6)])], [9, 4, 3, 0])
_dmg = lambda gear, *f: [x for x in _geared([("Paladin", 30)], ("Divine Might",) + f, gear, buffs=["Divine Might"], Cha=18)
                         .weapon_attack("Main hand")["extra"] if "Divine Might" in x]
check("Divine Might: x1.5 two-handed, plain with a shield; Epic Oath of Vengeance +2 / +3",
      [_dmg({"Main hand": "Greatsword"})[0][:2], _dmg({"Main hand": "Longsword", "Off hand": "Small Shield"})[0][:2],
       _dmg({"Main hand": "Greatsword"}, "Epic Oath of Vengeance")[0][:2],
       _dmg({"Main hand": "Longsword", "Off hand": "Small Shield"}, "Epic Oath of Vengeance")[0][:2]], ["6 ", "4 ", "9 ", "6 "])
_dsh = lambda gear, *f: [i.ac for i in _geared([("Paladin", 30)], ("Divine Shield",) + f, gear, buffs=["Divine Shield"], Cha=18)
                         .buff_items if i.name == "Divine Shield"][0][0][1]
check("Divine Shield: half with Epic Dodge; Epic Oath of Reckoning +2 with a shield",
      [_dsh({}), _dsh({}, "Epic Dodge"), _dsh({}, "Epic Oath of Reckoning"),
       _dsh({"Off hand": "Small Shield"}, "Epic Oath of Reckoning")], [4, 2, 4, 6])
_two = lambda sp: [v for w, v in _geared(sp, ["Improved Two-Weapon Fighting"], {"Main hand": "Dagger", "Off hand": "Dagger"})
                   .weapon_attack("Main hand")["parts"] if w.startswith("Improved Two-Weapon")]
check("Improved Two-Weapon Fighting: +1 AB dual-wielding, not with 9 Ranger levels",
      [_two([("Fighter", 30)]), _two([("Fighter", 22), ("Ranger", 8)]), _two([("Fighter", 21), ("Ranger", 9)])], [[1], [1], []])
_sfb = bardb([("Rogue", 30)])
_sfb.levels[0]["feats"]["general"] = D.feat_by_name["Skill Focus (Listen)"]["id"]
check("Skill Focus (Listen) gives Spot too", D.feat_by_name["Skill Focus (Spot)"]["id"] in R.Planner(D, _sfb).owned_at(1), True)
_wz = lambda school, feat, buff: next(i for i in _geared([("Wizard", 30)], [feat], buffs=[buff], school=school,
                                                          skills={"Leadership": 30}).buff_items if i.name == buff)
_gh = _wz("Enchantment", "Epic Spell Focus (Enchantment)", "Good Hope")
_te = _wz("Transmutation", "Epic Spell Focus (Transmutation)", "Tenser's Transformation")
check("Wizard specialists: Good Hope, Improved Invisibility, Protection from Spells, Tenser's",
      (_gh.saves["Will"], _gh.skills["Lore"], _gh.ab_bonus,
       _wz("Illusion", "Epic Spell Focus (Illusion)", "Improved Invisibility").concealment,
       _wz("Abjuration", "Greater Spell Focus (Abjuration)", "Protection from Spells").saves_vs, _te.ab_bonus, _te.abilities["Str"]),
      (4, 4, 2, 55, ["+10 vs Spells"], 3, 2))     # Str: 1 for the one focus here + the specialist's 1
check("...and Good Hope for anyone else: +2, no AB", (_wz("Evocation", "Skill Focus (Lore)", "Good Hope").saves["Will"],
      _wz("Evocation", "Skill Focus (Lore)", "Good Hope").ab_bonus), (2, 0))

check("Arcane Defense (Illusion): +2 vs Illusion spells",
      "+2 vs Illusion spells (Arcane Defense (Illusion))" in _with([("Wizard", 30)], "Arcane Defense (Illusion)").saves_vs(), True)
check("Druid 4: Resist Nature's Lure +2 vs Fear", "+2 vs Fear (Resist Nature's Lure)" in _with([("Druid", 30)]).saves_vs(), True)
check("Paladin: immune to disease; Perfect Health: poison too",
      ([x for x in _with([("Paladin", 30)]).saves_vs() if "Disease" in x],
       [x for x in _with([("Paladin", 30)], "Perfect Health").saves_vs() if "Disease" in x]),
      (["Immune to Disease (Divine Health)"], ["Immune to Disease and Poison (Perfect Health)"]))
check("Self-Concealment III: 30%", _with([("Rogue", 30)], *[f"Self-Concealment {r}" for r in ("I", "II", "III")]).concealment(),
      (30, "Self-Concealment"))
check("Stunning Fist DC: 10 + 15 + Wis 3, +2 per Improved Stunning Fist",
      (_with([("Fighter", 30)], "Stunning Fist", Wis=16).stunning_fist(),
       _with([("Fighter", 30)], "Stunning Fist", "Improved Stunning Fist I", "Improved Stunning Fist II", Wis=16).stunning_fist()),
      (28, 32))
check("Terrifying Rage DC: Intimidate / 5 + 15 + hard Con mod + 5", any("Will DC 23 " in x for x in
      _with([("Barbarian", 30)], "Terrifying Rage", Con=16, Cha=10).race_training()), True)
check("Epic Spell Penetration: +6 against spell resistance", any("+6 caster level against spell resistance" in x
      for x in CA.caster_level("Wizard", {"Wizard": 30}, {"Spell Penetration", "Epic Spell Penetration"})[2]), True)

# wiki Invoker, Warlock and Favored Soul pages (2026-12-24): what these classes switch off, and path notes that never showed
_inv = _with([("Elementalist", 20), ("Paladin", 10)], "Invoker Path: Air", Cha=20)
check("Elementalist / Paladin: no Charisma to saves", [s[1] for s in _inv.saves() if any("Grace" in w for w, _ in s[2])], [])
check("Paladin / Fighter: Charisma to saves", len([1 for s in _with([("Paladin", 10), ("Fighter", 20)], Cha=20).saves()
                                                   if ("Divine Grace (Cha)", 5) in s[2]]), 3)
check("Divine Shield: off for Invokers, Favored Souls and Epic Pacts; Divine Might on for Invokers",
      [bool(_with(s, *f).divine_feat_off(d)) for s, f, d in (
          ([("Hemomancer", 30)], (), "Divine Shield"), ([("Hemomancer", 30)], (), "Divine Might"),
          ([("Favored Soul", 30)], (), "Divine Might"), ([("Warlock", 30)], ("Epic Pact (Star)",), "Divine Shield"),
          ([("Warlock", 30)], ("Greater Pact (Star)",), "Divine Shield"), ([("Paladin", 30)], (), "Divine Shield"))],
      [True, False, True, True, False, False])
check("the Air path's speed and ranged concealment are shown", [x for x in _inv.other_lines() if "Air path" in x and
      ("speed" in x or "concealment" in x)], ["50% concealment vs ranged attacks (Elementalist Air path IV)",
                                              "+30% movement speed (Elementalist Air path IV)"])
check("Hemomancer 30: immune to fear is shown", any(x.startswith("Immune to fear") for x in
                                                    _with([("Hemomancer", 30)]).other_lines()), True)

# Shifter page pass (2026-11-27)
shb = bardb([("Druid", 10), ("Shifter", 20)])
check("Shifter: a DM token note", any("Prestige Class token" in p.text for p in R.Planner(D, shb).problems()), True)
_shl = dict(N.Numbers(R.Planner(D, shb), 30).shifter_lines())
check("Shifter 20: epic forms, Infinite Greater Wildshape IV", ("epic drow warrior" in _shl["Forms"], "IV" in _shl["Unlimited uses"]),
      (True, True))

# Sorcerer page pass (2026-11-27)
_sol = dict(N.Numbers(R.Planner(D, bardb([("Sorcerer", 30)])), 30).sorcerer_lines())
check("Arcane Flux note for Sorcerers", any("Arcane Flux: a cantrip or an inficast spell: 10%" in x for x in CA.caster_level("Sorcerer", {"Sorcerer": 30}, set())[2]), True)
check("Sorcerer 30: extra 3rd and 6th known, spell components", ("+1 6th-level" in _sol["Extra spells known"],
      "Spell components" in _sol), (True, True))

# Specialist page pass (2026-11-27)
check("Specialist before level 21: an error", any("20 character levels" in p.text for p in
      R.Planner(D, bardb([("Fighter", 10), ("Specialist", 10), ("Fighter", 10)])).problems()), True)
check("...at 21: fine", any("20 character levels" in p.text for p in R.Planner(D, bardb([("Fighter", 20), ("Specialist", 10)])).problems()), False)
check("Commoner 21 / Specialist 9: 120 trade skill points", "120 from levels" in
      dict(N.Numbers(R.Planner(D, bardb([("Commoner", 21), ("Specialist", 9)])), 30).specialist_lines())["Tradeworker"], True)

# Spellsword page pass (2026-11-27)
ssb = bardb([("Spellsword", 30)])
ssb.base.update({"Int": 18, "Str": 16, "Dex": 12})
ssb.gear = {"Main hand": {"name": "s", "base": "Longsword", "text": ""}}
_ssp = R.Planner(D, ssb)
_ssn = N.Geared(_ssp, 30)
check("Weave Affinity, Str primary, Spellsword 30, hard Int 18+: +4 AB and damage",
      ([v for w, v in _ssn.weapon_attack()["parts"] if w.startswith("Weave")], [v for w, v in _ssn.weapon_attack()["dparts"] if w.startswith("Weave")]),
      ([4], [4]))
_ssl = dict(_ssn.spellsword_lines())
check("Imbue Weapon 30 / Int 18+: +5 AB, 2d8 + 2; Elemental Strike +2d8", ("+5 AB, 2d8 + 2" in _ssl["Imbue Weapon"],
      _ssl["Elemental Strike"].startswith("+2d8")), (True, True))
_iw = [it for it in N.Buffed(_ssp, 30, state={"active": ["Imbue Weapon: Fire", "Imbue Armor: Cold"]}).buff_items]
check("Imbue buffs: weapon +5 / 2d8+2 Fire; armour Cold 30% / 15/-, +1 dodge (Greater, cold)",
      [(it.weapon_attack, it.dmg_bonus) for it in _iw if it.name.startswith("Imbue Weapon")] +
      [(it.immunities, it.resist, ("dodge", 1) in it.ac) for it in _iw if it.name.startswith("Imbue Armor")],
      [(5, ["2d8+2 Fire"]), (["Cold 30%"], ["Cold 15/-"], True)])
ssb.gear["Armour"] = {"name": "a", "base": "", "text": "Base Armor Class: 4\nArcane Spell Failure: 20%"}
_asf = N.Geared(R.Planner(D, ssb), 30).spell_failure()
check("...a medium armour's spell failure cut by the Spellsword's 20%", any(w.startswith("Spellsword") for w, v in _asf[1]), True)
bsb = bardb([("Spellsword", 30)])
bsb.race = D.race_by_name["Moon Elf"]["id"] if "Moon Elf" in D.race_by_name else bsb.race
bsb.base.update({"Int": 18, "Dex": 16})
bsb.levels[11]["feats"]["bonus"] = D.feat_by_name["Path of the Bladesinger"]["id"]
bsb.gear = {"Main hand": {"name": "r", "base": "Rapier", "text": ""}}
_bsp = R.Planner(D, bsb)
check("Bladesinger: Deflect Arrows, Automatic Quicken I / II, Ki Critical", [x in [D.feats[f]["name"] for lv in range(1, 31)
      for f in _bsp.granted_at(lv)] for x in ("Deflect Arrows", "Automatic Quicken Spell II", "Ki Critical")], [True] * 3)
check("Bladesinger 28: Ki Critical + Weapon of Choice (rapier): 18-20 becomes 16-20", N.Geared(_bsp, 30).weapon_attack()["crit"][:8],
      "16-20 / ")
check("Bladesinger with a rapier, empty off hand: shield AC 3 + min(Int mod, 30 / 8) = 6",
      [v for w, v in N.Geared(_bsp, 30).ac()[1] if w.startswith("Bladesinger")], [6])

# Swashbuckler page pass (2026-11-28)
sbb = bardb([("Swashbuckler", 30)])
sbb.base.update({"Dex": 18, "Int": 16, "Cha": 8})
sbb.gear = {"Main hand": {"name": "r", "base": "Rapier", "text": ""}}
_sbn = N.Geared(R.Planner(D, sbb), 30)
check("Swashbuckler 30: +4 soft Int (1 a 7 levels)", _sbn.soft.get("Int"), 4)
check("Grace +4 on Reflex at 29", [v for w, v in _sbn.saves()[1][2] if w.startswith("Grace")], [4])
check("Swashbuckler Dodge +3 at 30", [v for w, v in _sbn.ac()[1] if "Swashbuckler Dodge" in w], [3])
_sw = _sbn.weapon_attack()
check("Rapier: Elegant Strike +3 (30 / 10, Dex mod 4), Insightful Strike = Int mod",
      ([v for w, v in _sw["parts"] if w.startswith("Elegant")], [v for w, v in _sw["dparts"] if w.startswith("Insightful")]),
      ([3], [_sbn.mods["Int"]]))
check("Elegant Strike unarmed too (PGCC +32)", [v for w, v in _sbn.attack_unarmed()[1] if w.startswith("Elegant")], [3])
check("Panache: Int mod + 4 at Swashbuckler 30 (PGCC)", [v for w, v in _sbn.skill("Bluff")[1] if w.startswith("Panache")], [_sbn.mods["Int"] + 4])
sbb.gear["Off hand"] = {"name": "t", "base": "Tower Shield", "text": ""}
_sbt = N.Geared(R.Planner(D, sbb), 30)
check("...and no soft Int with it (PGCC: Int 20 -> 16)", _sbt.soft.get("Int", 0), 0)
check("...with a tower shield: no Grace, Dodge, Elegant Strike", (_sbt.grace(), _sbt.swash_dodge(), _sbt.elegant_strike(_sbt.gear.weapon("Main hand"))),
      (0, 0, 0))
sbb.gear = {"Main hand": {"name": "s", "base": "Spear", "text": ""}}
check("Spear isn't a Swashbuckler weapon", N.Geared(R.Planner(D, sbb), 30).elegant_strike(N.Geared(R.Planner(D, sbb), 30).gear.weapon("Main hand")), 0)

# Vigilante page pass (2026-11-28)
def vig(cause):
    b = bardb([("Fighter", 10), ("Vigilante", 20)])
    b.levels[12]["feats"]["bonus"] = D.feat_by_name[cause]["id"]
    return b
_vg = lambda c: [D.feats[f]["name"] for lv in range(1, 31) for f in R.Planner(D, vig(c)).granted_at(lv)]
check("Cause of Vigilance: Ki Barrier, Zen Archery, Signature Weapon (Mastery 15), Still / Slippery Mind, Keen Sense",
      [x in _vg("Cause of Vigilance") for x in ("Ki Barrier", "Zen Archery", "Improved Method: Signature Weapon Mastery",
                                                 "Slippery Mind", "Keen Sense")], [True] * 5)
check("Cause of Freedom: Evasion, Improved Evasion, Uncanny Dodge IV, Defensive Roll",
      [x in _vg("Cause of Freedom") for x in ("Evasion", "Improved Evasion", "Uncanny Dodge IV", "Defensive Roll")], [True] * 4)
check("Cause of Vindication: Skirmish, Guerilla Warfare, Crippling Strike",
      [x in _vg("Cause of Vindication") for x in ("Method: Skirmish Maneuver", "Improved Method: Guerilla Warfare", "Crippling Strike")], [True] * 3)
_vn = N.Numbers(R.Planner(D, vig("Cause of Vindication")), 30)
_vv = N.Numbers(R.Planner(D, vig("Cause of Vigilance")), 13)
check("Cause of Vigilance at Vigilante 3: +3 Spot and +3 Listen (PGCC)", ([v for w, v in _vv.skill("Spot")[1] if w.startswith("Cause")],
      [v for w, v in _vv.skill("Listen")[1] if w.startswith("Cause")]), ([3], [3]))
_ar = bardb([("Fighter", 30)]); _ar.levels[0]["feats"]["general"] = D.feat_by_name["Artist"]["id"]
check("Artist: +2 Leadership too (PGCC)", [v for w, v in N.Numbers(R.Planner(D, _ar), 30).skill("Leadership")[1] if w == "Artist"], [2])
check("Vindication 20: +6 Bluff / Intimidate, 10d6 Brutal Attack, +2 Ki Strike (game files, 2026-12-25)",
      ([v for w, v in _vn.skill("Bluff")[1] if w.startswith("Cause")], _vn.sneak_dice()[0], _vn.ki_strike()), ([6], 10, 2))

# Warlock page pass (2026-11-28)
wlb = bardb([("Warlock", 30)])
wlb.base.update({"Cha": 18, "Dex": 16})
wlb.levels[0]["feats"]["bonus"] = D.feat_by_name["Pact (Undying)"]["id"]
wlb.levels[9]["feats"]["bonus"] = D.feat_by_name["Greater Pact (Undying)"]["id"]
wlb.levels[19]["feats"]["bonus"] = D.feat_by_name["Epic Pact (Undying)"]["id"]
wlb.levels[4]["feats"]["bonus"] = D.feat_by_name["Pact (Star)"]["id"]
_wn = N.Geared(R.Planner(D, wlb), 30)
_wi = _wn.immunity_totals()
check("Epic Undying: 25% negative, regen 3, DR 5/+5; Star 5% psychic; Carapace II 10% physical",
      (_wi.get("Negative"), _wi.get("Psychic"), _wi.get("Slashing"),
       max(it.regen for it in _wn.gear.all_items()), any("5/+5" in it.dr for it in _wn.gear.all_items())), (25, 5, 10, 3, True))
check("Star Pact: +3 Spot", [v for w, v in _wn.skill("Spot")[1] if "Star" in w], [3])
check("Warlock 30 Eldritch Blast 15d6", dict(_wn.warlock_lines())["Eldritch Blast"].startswith("15d6"), True)
wlb.gear = {"Armour": {"name": "a", "base": "", "text": "Base Armor Class: 4\nArcane Spell Failure: 20%"}}
check("Warlock spell failure -20%", N.Geared(R.Planner(D, wlb), 30).spell_failure()[0], 0)

# Pacts give the hidden Pacted / Greater Pacted / Epic Pacted Warlock feats that invocations and blast feats need
# (a builder: "Precision Blast for warlock can't be taken even with prereqs", 2026-12-06)
_pb = bardb([("Warlock", 30)])
_pb.base.update({"Cha": 18, "Dex": 18})
for _i in (3, 7, 11, 15, 19, 23):
    _pb.levels[_i]["increase"] = "Dex"                                  # Dex 24 by level 24
_pb.levels[0]["feats"]["bonus"] = D.feat_by_name["Pact (Abyssal)"]["id"]
_PB = R.Planner(D, _pb)
_fid = lambda n: D.feat_by_name[n]["id"]
check("Pact (Abyssal): Devil's Sight and Eldritch Summon can be taken", (_PB.check_feat(_fid("Devil's Sight"), 5),
      _PB.check_feat(_fid("Eldritch Summon"), 5)), ([], []))
check("...See the Unseen still needs a Greater Pact", _PB.check_feat(_fid("See the Unseen"), 15), ["needs Greater Pacted Warlock"])
check("...Precision Blast still needs an Epic Pact", _PB.check_feat(_fid("Precision Blast"), 30), ["needs Epic Pacted Warlock"])
_pb.levels[9]["feats"]["bonus"] = D.feat_by_name["Greater Pact (Abyssal)"]["id"]
_pb.levels[19]["feats"]["bonus"] = D.feat_by_name["Epic Pact (Abyssal)"]["id"]
_PB = R.Planner(D, _pb)
check("Greater Pact: See the Unseen", _PB.check_feat(_fid("See the Unseen"), 15), [])
check("Epic Pact (Any) and Dex 24: Precision Blast (wiki Warlock page)", _PB.check_feat(_fid("Precision Blast"), 30), [])
check("...Agonizing Blast still needs Cha 24", _PB.check_feat(_fid("Agonizing Blast"), 30), ["needs Cha 24 (you'd have 18 hard)"])
check("Every pact, every tier, gives its Pacted Warlock feat",
      sorted({n for x in ("Abyssal", "Fathomless", "Infernal", "Night Hag", "Star", "Undying", "Unseelie Fey")
              for t in ("Pact", "Greater Pact", "Epic Pact") for n in _PB.pick_grants(_fid(f"{t} ({x})"))
              if "Pacted" in n}),
      ["Epic Pacted Warlock", "Greater Pacted Warlock", "Pacted Warlock"])
_pb.levels[23]["feats"]["bonus"] = _fid("Precision Blast")
check("Precision Blast taken at Warlock 24: no problems at that level",
      [p for p in R.Planner(D, _pb).check_feat(_fid("Precision Blast"), 24, R.Planner(D, _pb).owned_for_pick(24, "bonus"))], [])

# Smites: Arelith merged Smite Evil / Good into Divine Smite and stops Great Smiting at IV (wiki Feat changes, Paladin)
_ps = bardb([("Paladin", 30)])
_ps.base.update({"Str": 18, "Cha": 18, "Wis": 14})
for _i in (3, 7, 11, 15, 19, 23, 27):
    _ps.levels[_i]["increase"] = "Cha"
_PS = R.Planner(D, _ps)
check("Paladin: Divine Smite at 2, Great Smiting I at 30 (Cha 25)",
      (_fid("Divine Smite") in _PS.owned_before(3), _PS.check_feat(_fid("Great Smiting I"), 30)), (True, []))
check("Great Smiting V: not on Arelith (not 'needs Smite Evil')", _PS.check_feat(_fid("Great Smiting V"), 30),
      ["not available on Arelith (Great Smiting stops at IV on Arelith)"])
check("...and Feat search says so", dict((f["name"], w) for f, w in _PS.search_feats("great smiting x"))["Great Smiting X"],
      ["not on Arelith: Great Smiting stops at IV on Arelith"])

# path tokens: Knight 1 and Cleric 3 must pick their path at that level (wiki; in game the level-up is undone),
# so do Ranger 2 and 12 (PGCC); Spellsword paths are optional (PGCC) (a builder's Rogue 4 / Knight 10 / Liberator 16 with Knockdown at Knight 1)
_kt = bardb([("Rogue", 3), ("Knight", 7), ("Liberator", 20)])
_kt.levels[3]["feats"]["bonus"] = _fid("Knockdown")
_tp = lambda b: [(p.level, p.kind) for p in R.Planner(D, b).problems() if "path" in p.text]
check("Knockdown at Knight 1: error, must pick a Knightly Tradition", _tp(_kt), [(4, "error")])
_kt.levels[3]["feats"]["bonus"] = _fid("Knight Protector")
check("...Knight Protector there: fine", _tp(_kt), [])
_kt.levels[3]["feats"] = {}
check("...nothing picked yet: error too", _tp(_kt), [(4, "error")])
_ct = bardb([("Cleric", 30)])
check("Cleric 3 without a Path: error", _tp(_ct), [(3, "error")])
_ct.levels[2]["feats"]["bonus"] = _fid("Path of the Cleric")
check("...Path of the Cleric at 3: fine", _tp(_ct), [])
_rt = bardb([("Ranger", 30)])
check("Ranger 2 without a path, 12 without a specialization: errors (PGCC: the level-up is undone)", _tp(_rt),
      [(2, "error"), (12, "error")])
_rt.levels[1]["feats"]["bonus"] = _fid("Ranger Path: Marksman")
_rt.levels[14]["feats"]["bonus"] = _fid("Ranger Spec: Foe-Slayer")
_rt.levels[14]["feats"] = {}
check("...specialization at 15 instead of 12: still an error at 12", _tp(_rt), [(12, "error")])
_rt.levels[1]["feats"]["bonus"] = _fid("Ranger Path: Marksman")
_rt.levels[11]["feats"]["bonus"] = _fid("Ranger Spec: Foe-Slayer")
check("...path at 2, specialization at 12: fine", _tp(_rt), [])
_ct2 = bardb([("Barbarian", 17), ("Cleric", 13)])           # the PGCC test: Barbarian 17 / Cleric 3
_CP = R.Planner(D, _ct2)
check("Cleric 3's bonus slot takes only the Paths (PGCC: nothing else offered)",
      (_CP.slot_allows("bonus", D.class_by_name["Cleric"]["id"], _fid("Path of the Healer"), 20)[0],
       _CP.slot_allows("bonus", D.class_by_name["Cleric"]["id"], _fid("Automatic Quicken Spell I"), 20)),
      (True, (False, "Cleric 3's bonus feat is its path, nothing else")))
check("Spellsword: its paths are optional, nothing asked", _tp(bardb([("Spellsword", 15), ("Fighter", 15)])), [])
check("Rogue / Fighter: nothing", _tp(bardb([("Rogue", 15), ("Fighter", 15)])), [])

# prestige classes stop at 10 until the character is epic (wiki: the tables split at 11 under "Epic ..."; a builder's
# Blackguard 11 before level 21, 2026-12-08)
_ep = lambda split: [(p.level, p.text.split(" needs")[0]) for p in R.Planner(D, bardb(split)).problems() if "epic character" in p.text]
check("Blackguard 11 at character level 17: error", _ep([("Fighter", 6), ("Blackguard", 14), ("Fighter", 10)]), [(17, "Blackguard 11")])
check("Blackguard 11 at character level 21: fine", _ep([("Fighter", 10), ("Blackguard", 20)]), [])
check("Blackguard 10, Fighter, then Blackguard 11+ after 20: fine",
      _ep([("Fighter", 6), ("Blackguard", 10), ("Fighter", 4), ("Blackguard", 10)]), [])
check("Weapon Master 11 at 18 and Shadowdancer 11 at 20: errors",
      (_ep([("Fighter", 7), ("Weapon Master", 23)]), _ep([("Rogue", 9), ("Shadowdancer", 21)])),
      ([(18, "Weapon Master 11")], [(20, "Shadowdancer 11")]))
check("Base classes have no such cap: Fighter 20 then Rogue 10", _ep([("Fighter", 20), ("Rogue", 10)]), [])
check("Earthkin Defender 11 at 18: error (wiki table splits at 11 too)", _ep([("Fighter", 7), ("Earthkin Defender", 23)]),
      [(18, "Earthkin Defender 11")])
_kn = [p.text for p in R.Planner(D, bardb([("Fighter", 7), ("Knight", 13), ("Fighter", 10)])).problems() if "Knight" in p.text and p.level == 18]
check("Knight 11: only 'Knight only goes to level 10', not 'needs an epic character'", _kn, ["Knight only goes to level 10."])

# race Bloodlines (wiki Category:Race tables, "Other", read 2026-12-09): on top of the race's own changes
_og = bardb([("Fighter", 30)])
_og.race = D.race_by_name["Ogre"]["id"]
_og.base.update({"Str": 10, "Dex": 10, "Con": 10, "Int": 10, "Wis": 10, "Cha": 10})
check("Ogre: Str 16, Dex 8, Con 12, Int 8, Cha 6", R.Planner(D, _og).start_abilities(),
      {"Str": 16, "Dex": 8, "Con": 12, "Int": 8, "Wis": 10, "Cha": 6})
_og.overrides["bloodline"] = "Pact"
check("Ogre with the Bloodline Pact: Str 12, Dex 6, Con 12, Int 8, Cha 12", R.Planner(D, _og).start_abilities(),
      {"Str": 12, "Dex": 6, "Con": 12, "Int": 8, "Wis": 10, "Cha": 12})
_og.overrides = {"bloodline_pact": True}
check("...an Ogre saved with the earlier tick box still has its Pact", R.Planner(D, _og).bloodline_name(), "Pact")
_og.race = D.race_by_name["Human"]["id"]
check("...a Bloodline means nothing for a race without one", R.Planner(D, _og).start_abilities()["Cha"], 10)
_og.overrides = {"bloodline": "Seer"}
_og.race = D.race_by_name["Orog"]["id"]
check("Orog Seer: Str 0, Dex -2, Con 0, Int +2, Wis +2 (bloodlines.2da, 2026-12-25)", R.Planner(D, _og).race_abilities(),
      {"Str": 0, "Dex": -2, "Con": 0, "Int": 2, "Wis": 2, "Cha": 0})
check("...and it's saved with the build", R.Build.from_json(_og.to_json()).overrides.get("bloodline"), "Seer")
_og.overrides = {"bloodline": "Fire Praetor"}
_og.race = D.race_by_name["Fire Half-Giant"]["id"]
check("Fire Half-Giant Fire Praetor: Str +2, Dex -4, Con +2, Wis +2, Cha +2 (bloodlines.2da)", R.Planner(D, _og).race_abilities(),
      {"Str": 2, "Dex": -4, "Con": 2, "Int": 0, "Wis": 2, "Cha": 2})
_og.race, _og.overrides = D.race_by_name["Gith"]["id"], {}
check("Gith with no -yanki / -zerai: a reminder", [p.text for p in R.Planner(D, _og).problems() if "Gith" in p.text],
      ["Gith: pick Githyanki or Githzerai (under Race)."])
_og.overrides = {"bloodline": "Githzerai"}
check("...Githzerai: Wis +2, no reminder", (R.Planner(D, _og).race_abilities()["Wis"],
      [p.text for p in R.Planner(D, _og).problems() if "Gith" in p.text]), (2, []))
check("Every Bloodline is for a race Build Buddy knows", [r for r in R.RACE_BLOODLINES if r not in D.race_by_name], [])

# Weapon essences (user, 2026-12-10): melee weapons in a hand; no motes; Corrupt Weapon & co. remove the temporary one;
# a permanent essence replaces a built-in elemental damage property
import essences as ESS
check("Essences: a scimitar takes them; a tower shield, a longbow and throwing axes don't",
      [ESS.can_take(sl, b) for sl, b in (("Main hand", "Scimitar"), ("Off hand", "Tower Shield"),
                                         ("Main hand", "Longbow"), ("Main hand", "Throwing Axe"))],
      [True, False, False, False])
_es = bardb([("Fighter", 6), ("Blackguard", 10)])
_es.base.update({"Str": 16, "Cha": 16})
_es.levels[6]["feats"]["general"] = _fid("Power Attack")
_es.gear = {"Main hand": {"name": "Big blade", "base": "Scimitar", "text": "Keen\nDamage Bonus: Acid 1d10",
                          "essences": {"permanent": "1d6 Psychic", "temporary": "1d6 Sonic"}}}
_EP = R.Planner(D, _es)
_wa = N.Geared(_EP, 16).weapon_attack()
check("...both essences add their damage; the permanent one replaces the built-in 1d10 Acid, with a warning",
      ([x for x in _wa["extra"] if "essence" in x or "Acid" in x], [n for n in _wa["notes"] if "essence" in n]),
      (["1d6 Psychic (permanent essence)", "1d6 Sonic (temporary essence)"],
       ["The permanent essence wipes the weapon's own 1d10 Acid damage: that's worse than what it had. "
        "Built-in damage is usually better than an essence. Numbers leaves the old damage out."]))
_es.buffs = {"active": ["Elemental Weapon"]}
_wa = N.Buffed(R.Planner(D, _es), 16).weapon_attack()
check("...Elemental Weapon on: the temporary essence is gone, and a note says so",
      ("1d6 Sonic (temporary essence)" in _wa["extra"],
       [n for n in _wa["notes"] if "temporary essence" in n]),
      (False, ["Elemental Weapon removes the temporary essence (1d6 Sonic): Numbers leaves it out while that's on."]))
_es.buffs = {"active": ["Corrupt Weapon"]}
_wa = N.Buffed(R.Planner(D, _es), 16).weapon_attack()
check("The user, 2026-12-22: Corrupt Weapon and a temporary essence put on after it both count, with the order tip",
      ("1d6 Sonic (temporary essence)" in _wa["extra"], any("Corrupt" in x for x in _wa["extra"]),
       [n for n in _wa["notes"] if "temporary essence" in n]),
      (True, True, ["Put the temporary essence on after Corrupt Weapon, not before: Corrupt Weapon removes an essence "
                    "that's already on the weapon. Then both count."]))
_ess_was = dict(_es.gear["Main hand"]["essences"])
_es.gear["Main hand"]["essences"]["temporary"] = "1d6 Divine"
_es.buffs = {"active": ["Bless Weapon (Paladin)"], "cl": 16}
_wa = N.Buffed(R.Planner(D, _es), 16).weapon_attack()
check("...Bless Weapon too; a Divine essence doesn't stack with its Divine vs undead and outsiders (user, 2026-12-22)",
      ("1d6 Divine (temporary essence)" in _wa["extra"], [n for n in _wa["notes"] if "essence" in n and "permanent" not in n]),
      (True, ["Put the temporary essence on after Bless Weapon (Paladin), not before: Bless Weapon (Paladin) removes an "
              "essence that's already on the weapon. Then both count.",
              "Your Divine essence doesn't stack with Bless Weapon (Paladin)'s Divine damage vs undead, outsiders and dragons: "
              "against those, only the bigger one counts."]))
_es.buffs = {"active": ["Bless Weapon (Sun domain)"]}
_wa = N.Buffed(R.Planner(D, _es), 16).weapon_attack()
check("...Sun domain Bless Weapon: its 1d8 Fire or the essence, the last one put on; Numbers counts the Fire (user, 2026-12-22)",
      ("1d6 Divine (temporary essence)" in _wa["extra"], [x for x in _wa["extra"] if "Sun domain" in x],
       ["don't stack: the one put on last stays" in n for n in _wa["notes"] if "Sun domain" in n]),
      (False, ["1d8 Fire (Bless Weapon (Sun domain))", "only 1d8 Divine vs Undead (Bless Weapon (Sun domain))"], [True]))
for _bw in ("Darkfire", "Deafening Clang"):
    _es.buffs = {"active": [_bw]}
    check(f"...{_bw} still removes it", "1d6 Divine (temporary essence)" in N.Buffed(R.Planner(D, _es), 16).weapon_attack()["extra"], False)
_es.gear["Main hand"]["essences"] = _ess_was
check("...essences aren't item properties, so they use no motes (the item's text is untouched)",
      (_es.gear["Main hand"]["text"], [l for l in N.Geared(R.Planner(D, _es), 16).gear.items["Main hand"].damage]),
      ("Keen\nDamage Bonus: Acid 1d10", ["1d10 Acid"]))
check("...and they're saved with the build",
      R.Build.from_json(json.loads(json.dumps(dict(json.loads(json.dumps(_es.to_json())), gear={"Main hand": {
          "base": "Scimitar", "essences": {"temporary": "1d4 Fire"}}})))).gear["Main hand"]["essences"],
      {"temporary": "1d4 Fire"})

_es2 = bardb([("Fighter", 21)])
_es2.gear = {"Main hand": {"name": "Storm God's Drum Hammer", "base": "Warhammer",
                           "text": "Damage Bonus: 1d8 Electric\nDamage Bonus: 1d8 Sonic",
                           "essences": {"permanent": "1d6 Fire"}}}
_wa = N.Geared(R.Planner(D, _es2), 21).weapon_attack()
check("PGCC 2026-12-18: a permanent essence wipes both of Storm God's Drum Hammer's elements, with a warning",
      ([x for x in _wa["extra"] if "Sonic" in x or "Electric" in x or "Fire" in x],
       [n for n in _wa["notes"] if "wipes" in n]),
      (["1d6 Fire (permanent essence)"],
       ["The permanent essence wipes the weapon's own 1d8 Electrical and 1d8 Sonic damage: that's worse than what it "
        "had. Built-in damage is usually better than an essence. Numbers leaves the old damage out."]))
# defensive essences (wiki Alchemy; the user's PGCC test 2026-12-18): 5/- on any item but holdables and ammunition
_dg = G.Gear(D, {"Main hand": {"base": "Dagger", "text": "Damage Bonus: Cold 4 Damage",
                               "essences": {"permanent": "4 Cold", "defensive": "Acid 5/-"}},
                 "Helmet": {"name": "Hat", "essences": {"defensive": "Fire 5/-"}},
                 "Off hand": {"base": "Torch", "essences": {"defensive": "Cold 5/-"}}})
check("PGCC: a defensive essence gives 5/- on a dagger (with a damage essence) and a helmet, not on a torch",
      (_dg.items["Main hand"].resist, _dg.items["Helmet"].resist, _dg.items["Off hand"].resist),
      (["Acid 5/-"], ["Fire 5/-"], []))
check("shields and ammunition: defensive yes / no", (ESS.can_take_defensive("Off hand", "Tower Shield"),
      ESS.can_take_defensive("Ammo", "Arrow"), ESS.can_take("Off hand", "Tower Shield")), (True, False, False))

_es3 = bardb([("Fighter", 16)])
_es3.gear = {"Main hand": {"name": "My scimitar", "base": "Scimitar", "text": "Damage bonus: 1d4 psychic\nKeen",
                           "essences": {"permanent": "1d6 Sonic"}}}
_wa = N.Geared(R.Planner(D, _es3), 16).weapon_attack()
check("A 1d4 damage on a non-recipe weapon is an enchantment: the permanent essence doesn't replace it (Vorbulk)",
      ([x for x in _wa["extra"] if "Psychic" in x or "Sonic" in x], [n for n in _wa["notes"] if "replaces" in n]),
      (["1d4 Psychic", "1d6 Sonic (permanent essence)"], []))

# Gear shopping list (user, 2026-12-10): recipe items say how they're crafted, plain items what to enchant and the gold
import shopping as SHOP
import enchant as EN_R
_sb = bardb([("Fighter", 17)])
_sb.name = "Shop test"
_sb.gear = {"Armour": {"name": "Templar Armor", "base": 7,
                       "text": "Armor Bonus: +3 (AC Armor Modifier)\nDamage Immunity: 10% Slashing Immunity Bonus\n"
                               "Enhancement Bonus: Charisma +3"},
            "Ring 1": {"name": "My ring", "text": "Enhancement Bonus: Strength +1\nEnhancement Bonus: Charisma +1"}}
_st = SHOP.text(_sb, N.Geared(R.Planner(D, _sb), 17))
_es = {e["slot"]: e for e in SHOP.entries(_sb, 17, 0)}
check("Shopping list: Templar Armor is a Smithing recipe (level 14), nothing to enchant, no cap warning",
      (_es["Armour"]["how"], _es["Armour"]["get"], _es["Armour"]["over"]),
      ("Craft: Smithing, recipe level 14 (Half Plate Armor)", [], False))
check("...a plain ring: both lines to enchant, 16 motes and the gold",
      (_es["Ring 1"]["get"], _es["Ring 1"]["motes"], _es["Ring 1"]["gold"] > 0), (
          ["Enhancement Bonus: Strength +1", "Enhancement Bonus: Charisma +1"], 16, True))
check("...the text has both sections and a total",
      all(x in _st for x in ("CRAFTED FROM RECIPES", "MADE FROM A PLAIN BASE ITEM", "Enchanting: 16 motes")), True)
_sb.gear["Armour"]["text"] += "\nSkill Bonus: Discipline +2"
check("...a line the recipe doesn't have is to enchant", SHOP.entries(_sb, 17, 0)[0]["get"],
      ["Skill Bonus: Discipline +2"])

check("Rune items by their game names: Greater Bejeweled (ring), Masterwork Blade (scimitar), Lesser for a cloak",
      [EN_R.rune_item(2, "Ring 1"), EN_R.rune_item(3, "Main hand", "Scimitar"), EN_R.rune_item(1, "Cloak")],
      ["Greater Bejeweled Rune", "Masterwork Blade Rune", "Lesser Woven Rune"])
_sb.gear["Ring 1"]["text"] += "\nTier 2 Rune (crafted, Thorass)"
check("...and a crafted rune is on the shopping list",
      SHOP.entries(_sb, 21, 0)[1]["rune"], "Greater Bejeweled Rune (tier 2)")

# Divine Might / Divine Shield use Cha with the other buffs on (user, 2026-12-10: Vorbulk showed +8, Cha 32 = +11)
_dm = bardb([("Fighter", 6), ("Blackguard", 10)])
_dm.base.update({"Str": 16, "Cha": 16})
for _lv, _f in ((5, "Power Attack"), (8, "Divine Might"), (11, "Divine Shield")):
    _dm.levels[_lv]["feats"]["general"] = _fid(_f)
_dm.buffs = {"active": ["Divine Might", "Divine Shield"], "potions": {"Cha": 6}}
_DMB = N.Buffed(R.Planner(D, _dm), 16)
check("Divine Might and Divine Shield with a +6 Cha potion: Cha 22 -> +6, not the unbuffed +3",
      (_DMB.ab["Cha"], [i.dmg_bonus for i in _DMB.buff_items if i.name == "Divine Might"],
       [i.ac for i in _DMB.buff_items if i.name == "Divine Shield"]),
      (22, [["6 Divine (Cha)"]], [[("dodge", 6)]]))

# Weapon Master with an Ogre's Giant Armament (user, 2026-12-09: Fighter 10 / Weapon Master 20 Ogre "only 49 AB").
# Giant Armament is its own base item with its own Weapon of Choice; Colossal / Giant Armament Weapon of Choice feats
# are capitalised in the game data, where older ones are lower case
_wmo = bardb([("Fighter", 10), ("Weapon Master", 20)])
_wmo.race = D.race_by_name["Ogre"]["id"]
_wmo.base.update({"Str": 18, "Dex": 10, "Con": 12, "Int": 13, "Wis": 8, "Cha": 8})
for _lv, _f in ((0, "Weapon Focus (Two-Handed)"), (1, "Dodge"), (2, "Expertise"), (5, "Weapon Proficiency (Primitive)"),
                (10, "Weapon of Choice (Giant Armament)")):
    _slot = "general" if _lv in (0, 2, 5) else "bonus"
    if _lv == 10:
        _slot = next(iter(R.Planner(D, _wmo).slots_at(11)), "bonus")
    _wmo.levels[_lv]["feats"][_slot] = _fid(_f)
_wmo.gear = {"Main hand": {"name": "Ogre club", "text": "", "base": "Giant Armament"}}
_WMO = R.Planner(D, _wmo)
check("Giant Armament is a weapon Build Buddy knows (3d6, 20 / x2, Two-Handed)",
      {k: G.weapons()["Giant Armament"][k] for k in ("damage", "threat", "mult", "groups")},
      {"damage": "3d6", "threat": 20, "mult": 2, "groups": ["Two-Handed"]})
_woc = "Weapon of Choice (Giant Armament)" in N.Numbers(_WMO, 30).feats
_wa = N.Geared(_WMO, 30).weapon_attack()
check("Weapon Master 20 with Weapon of Choice (Giant Armament): +4 Superior Weapon Focus and x3",
      (_woc, dict(_wa["parts"]).get("Superior Weapon Focus (Weapon of Choice)"), _wa["crit"].split(" / ")[1][:2]),
      (True, 4, "x3"))
_wmo.gear = {"Main hand": {"name": "Big sword", "text": "", "base": "Colossal Sword"}}
_wa = N.Geared(R.Planner(D, _wmo), 30).weapon_attack()
check("...with a Colossal Sword instead: no Weapon Master bonus, and a note says why",
      ("Superior Weapon Focus (Weapon of Choice)" in dict(_wa["parts"]), [n for n in _wa["notes"] if "Choice" in n]),
      (False, ["Not your Weapon of Choice (Giant Armament): no Weapon Master bonuses with a Colossal Sword."]))

# An Oath's "with Power Attack" feat counts a free Power Attack too (an Orog's; same fix as the Minotaur Warpriest)
_ov = bardb([("Paladin", 20)])
_ov.race = D.race_by_name["Orog"]["id"]
_ov.levels[2]["feats"]["general"] = _fid("Oath of Vengeance")
_OV = R.Planner(D, _ov)
check("Orog Paladin, Oath of Vengeance: Divine Might at 16 from the race's free Power Attack, not before",
      (_fid("Divine Might") in _OV.owned_at(15), _fid("Divine Might") in _OV.owned_at(16)), (False, True))
_ov.race = D.race_by_name["Human"]["id"]
check("...a Human without Power Attack doesn't get it", _fid("Divine Might") in R.Planner(D, _ov).owned_at(20), False)

# Warpriest's free Weapon Specialization at Cleric 12 is a real feat, so Epic Weapon Specialization can follow
# (a builder: "can't pick Epic Weapon Spec", 2026-12-09). Epic WS is on the Fighter and Divine Champion lists only.
_wp = bardb([("Fighter", 2), ("Cleric", 28)])
_wp.base.update({"Str": 16, "Wis": 16})
_wp.levels[4]["feats"]["bonus"] = _fid("Path of the Warpriest")              # Cleric 3
_wp.levels[0]["feats"]["general"] = _fid("Weapon Focus (One-Handed Edged)")
_wp.levels[20]["feats"]["general"] = _fid("Epic Weapon Focus (One-Handed Edged)")
_wp.levels[23]["feats"]["general"] = _fid("Epic Weapon Specialization (One-Handed Edged)")
_WP = R.Planner(D, _wp)
_wsid = _fid("Weapon Specialization (One-Handed Edged)")
check("Warpriest: Weapon Specialization (One-Handed Edged) from Cleric 12 (level 14), not before",
      (_wsid in _WP.owned_at(13), _wsid in _WP.owned_at(14)), (False, True))
check("...so Fighter 2 / Cleric 28 Warpriest can take Epic Weapon Specialization at 24",
      [p.text for p in _WP.problems() if p.level == 24 and "Weapon" in p.text], [])
# ...and a free Weapon Focus counts too: a Minotaur's Two-Handed (bug report, 2026-12-15)
_wpm = bardb([("Cleric", 23), ("Fighter", 7)])
_wpm.race = D.race_by_name["Minotaur"]["id"]
_wpm.base.update({"Str": 16, "Wis": 16})
_wpm.levels[2]["feats"]["bonus"] = _fid("Path of the Warpriest")
_wpm.levels[22]["feats"]["bonus"] = _fid("Epic Weapon Focus (Two-Handed)")
_wpm.levels[23]["feats"]["general"] = _fid("Epic Weapon Specialization (Two-Handed)")
_WPM = R.Planner(D, _wpm)
check("Minotaur Warpriest: Weapon Specialization (Two-Handed) from the race's free Weapon Focus",
      _fid("Weapon Specialization (Two-Handed)") in _WPM.owned_at(12), True)
check("...so Epic Weapon Specialization (Two-Handed) can follow at 24",
      [p.text for p in _WPM.problems() if p.level == 24 and "Weapon" in p.text], [])
_wp2 = bardb([("Cleric", 20), ("Fighter", 10)])
_wp2.base.update({"Str": 16, "Wis": 16})
_wp2.levels[2]["feats"]["bonus"] = _fid("Path of the Warpriest")
_wp2.levels[14]["feats"]["general"] = _fid("Weapon Focus (Two-Handed)")             # at Cleric 15
_wp2.levels[21]["feats"]["bonus"] = _fid("Weapon Focus (One-Handed Edged)")         # at a Fighter level (22)
_W2 = R.Planner(D, _wp2)
check("Weapon Focus taken after Cleric 12 (at Cleric 15, and at a Fighter level) gets its Specialization too (PGCC)",
      [(_fid(n) in _W2.owned_at(lv - 1), _fid(n) in _W2.owned_at(lv)) for n, lv in
       (("Weapon Specialization (Two-Handed)", 15), ("Weapon Specialization (One-Handed Edged)", 22))],
      [(False, True), (False, True)])
check("...and it counts in Numbers (+2 damage from Weapon Specialization)",
      "Weapon Specialization (One-Handed Edged)" in N.Numbers(_WP, 30).feats, True)

# Weapon Master page pass (2026-11-28)
wmb = bardb([("Fighter", 10), ("Weapon Master", 20)])
wmb.levels[10]["feats"]["bonus"] = D.feat_by_name["Weapon of Choice (longsword)"]["id"]
wmb.gear = {"Main hand": {"name": "l", "base": "Longsword", "text": ""}}
_wma = N.Geared(R.Planner(D, wmb), 30).weapon_attack()
check("Weapon Master 20, longsword of choice: +4 AB (Superior + Epic Superior WF), 17-20 / x3",
      ([v for w, v in _wma["parts"] if w.startswith("Superior")], _wma["crit"]), ([4], "17-20 / x3"))
wmb.gear = {"Main hand": {"name": "r", "base": "Rapier", "text": ""}}
_wmr = N.Geared(R.Planner(D, wmb), 30).weapon_attack()
check("...not with another weapon", ([w for w, v in _wmr["parts"] if w.startswith("Superior")], _wmr["crit"]), ([], "18-20 / x2"))

# Wizard page pass (2026-11-28)
wzb = bardb([("Wizard", 30)]); wzb.school = "Illusion"
_wzp = R.Planner(D, wzb)
check("Illusion specialist: free Arcane Defense (Illusion) at 10", "Arcane Defense (Illusion)" in [D.feats[f]["name"] for f in _wzp.granted_at(10)], True)
check("...Bluff + Wizard / 3 = 10", [v for w, v in N.Numbers(_wzp, 30).skill("Bluff")[1] if w.startswith("Illusion")], [10])
check("...no Spell Clutch", "Spell Clutch" in [D.feats[f]["name"] for f in _wzp.granted_at(21)], False)
wzb.school = "General"
check("Generalist: Spell Clutch at 21", "Spell Clutch" in [D.feats[f]["name"] for f in R.Planner(D, wzb).granted_at(21)], True)

# Wild Mage path pass (2026-11-28)
wmg = bardb([("Wizard", 30)]); wmg.school = "General"; wmg.overrides = {"arcane_path": "Wild Mage"}
_wml = dict(N.Numbers(R.Planner(D, wmg), 30).wizard_lines())
check("Wild Mage 30: 9th-level replenish 50%, 6 Nahal uses, fate exact", ("9: 50%" in _wml["Wild Mage"],
      _wml["Nahal's Reckless Dweomer"].startswith("6 uses"), "exactly N" in _wml["Fatidical Manipulation"]), (True, True, True))
check("Wild Mage 9: 5th-level 77% (wiki table)", "5: 77%" in dict(N.Numbers(R.Planner(D, wmg), 9).wizard_lines())["Wild Mage"], True)
check("No Spell Clutch for Wild Mages", "Spell Clutch" in [D.feats[f]["name"] for f in R.Planner(D, wmg).granted_at(21)], False)
wmg.school = "Evocation"
check("Wild Mage specialist: an error", any("can't be a specialist" in p.text for p in R.Planner(D, wmg).problems()), True)

# Zhentarim page pass (2026-11-28)
def zh(base, z, n=5):
    b = bardb([(base, 25), (z, n)])
    return N.Numbers(R.Planner(D, b), 30)
_zn = zh("Wizard", "Zhentarim Naug-adar")
check("Naug-adar 5: +5 arcane caster level", [v for w, v in CA.caster_level("Wizard", _zn.classes, _zn.feats)[1] if "Naug" in w], [5])
_zf = zh("Cleric", "Zhentarim Fear Speaker")
check("Fear Speaker 5: +5 divine caster level", [v for w, v in CA.caster_level("Cleric", _zf.classes, _zf.feats)[1] if "Fear" in w], [5])
_ze = zh("Fighter", "Zhentarim Enforcer")
check("Enforcer 5, base Cha 10: +6 universal saves", [v for w, v in _ze.saves()[0][2] if "Enforcer" in w], [6])
_zo = zh("Rogue", "Zhentarim Operative")
check("Operative 5: +2d6 sneak; +3 CL to Bard-less casters (1, 3, 5)", (dict(_zo.sneak_dice()[1]).get("Zhentarim Operative"),
      [v for w, v in CA.caster_level("Wizard", {"Wizard": 25, "Zhentarim Operative": 5}, set())[1] if "Operative" in w]), (2, [3]))

# Gear overview totals (user, 2026-11-28)
_ov = G.overview_totals([G.Item("Helmet", "Strength +2\nDiscipline +4\nAC Bonus: +3", "Hat"),
                         G.Item("Belt", "Strength +3\nDiscipline +8\nAC Bonus: +5", "Belt"),
                         G.Item("Boots", "Strength +2\n+2 AC", "Boots"),
                         G.Item("Ring 1", "Armor Bonus: +1 (AC Dodge Modifier)", "Ring")])
_og = dict(_ov)
check("Overview: Str +7 from three items, Discipline +12; deflection best 5, dodge adds to 3",
      ([r[1] for r in _og["Abilities"] if r[0] == "Str"], [r[1] for r in _og["Skills"] if r[0] == "Discipline"],
       {r[0].split(" ")[0]: r[1] for r in _og["AC"]}), ([7], [12], {"deflection": 5, "dodge": 3}))

# Enchanter (Dweomercraft, 2026-11-28): the wiki's rules and the user's screenshots of 2026-11-21
import enchant as EN
_cb = G.Item("Armour", "AC Bonus: +4\nDamage Immunity: Bludgeoning 5% Immunity Bonus\nDamage Immunity: Slashing 10% "
             "Immunity Bonus\nSaving Throw Bonus: Will +3\nSkill Bonus: Intimidate +4\nSkill Bonus: Leadership +4\n"
             "Tier 3 Rune (Thorass)", "Commanding Brigandine")
_cc = EN.capacity(30, 3, _cb)
check("Commanding Brigandine (screenshot): 44 motes used, 8 free (its naturally runic T3 rune)", (_cc["used"], _cc["free"]), (44, 8))
check("...+1 Str there costs 20,000 gold (2,500 a mote past 21)", EN.gold(44, 8), 20000)
check("Cloak of the Sight with Spot +5 at level 30, tier 3: 21 free (screenshot)",
      EN.capacity(30, 3, G.Item("Cloak", "Skill Bonus: Spot +5", "Cloak of the Sight"))["free"], 21)
check("Blank gloves, level 30, tier 3, crafted T3 rune: 20 + 6 + 6 = 32 (the wiki's max)",
      EN.capacity(30, 3, G.Item("Gloves", "Tier 3 Rune (crafted, Thorass)", "g"))["free"], 32)
check("Keen motes by the weapon: dagger 6, scimitar 8, warhammer 8, club 4",
      [EN.keen_motes(G.weapons()[w]) for w in ("Dagger", "Scimitar", "Warhammer", "Club")], [6, 8, 8, 4])
_wz = N.Numbers(R.Planner(D, bardb([("Wizard", 30)])), 30)
check("Wizard 30: magic tier 3 (24 primary levels + Scribe Scroll)", EN.tier(_wz)[:2], (3, "magic"))
_db = N.Numbers(R.Planner(D, bardb([("Druid", 10), ("Bard", 20)])), 30)
check("Druid 10 / Bard 20: no tier (wiki example)", EN.tier(_db)[0], 0)
_rb = N.Numbers(R.Planner(D, bardb([("Ranger", 20), ("Bard", 8), ("Fighter", 2)])), 30)
check("Ranger 20 / Bard 8: magic tier 2 (28 hybrid levels)", EN.tier(_rb)[0], 2)
check("Can't add Str to an item that has Str", bool(EN.clash(G.Item("Belt", "Enhancement Bonus: Strength +2", "b"),
      {"group": "Ability"}, "Str")), True)
check("The aspect line for +1 Dex reads back as Dex +1",
      G.Item("Belt", EN.aspect_line({"group": "Ability", "name": "+1"}, "Dex", "Belt"), "b").abilities, {"Dex": 1})

# AC types by slot (user, 2026-11-28) and off-hand holdables
check("Plain +1 AC: boots dodge, amulet natural, ring deflection, armour armour, shield / tome shield, off-hand dagger deflection",
      [G.Item(sl, "+1 AC", "x", b).ac[0][0] for sl, b in (("Boots", None), ("Amulet", None), ("Ring 1", None),
       ("Armour", None), ("Off hand", "Small Shield"), ("Off hand", "Spell Tome"), ("Off hand", "Dagger"))],
      ["dodge", "natural", "deflection", "armour", "shield", "shield", "deflection"])
check("Add property AC defaults to the slot's own type (boots: dodge)",
      G.Item("Boots", G.property_line("Armour class", G.property_details("Armour class")[0], "2"), "b").ac, [("dodge", 2)])
_ht = bardb([("Fighter", 30)])
_ht.gear = {"Off hand": {"name": "Lantern", "base": "Forge Lantern", "text": "+2 AC"}}
check("A holdable's AC counts as shield AC", [v for w, v in N.Geared(R.Planner(D, _ht), 30).ac()[1] if w.startswith("Shield")], [2])

# the basin (user, 2026-11-28): Headband of Protection 33 motes (AC +2 = 12, SR 26 = 16, Force 5% = 5); AC replaces AC
_hp = G.Item("Helmet", "Armor Bonus: +2 (AC Deflection Modifier)\nDamage Immunity: Force 5% Immunity Bonus\n"
             "Quality: Masterwork\nSpell Resistance: 26", "Headband of Protection")
check("Headband of Protection: 33 motes as the basin shows", EN.item_motes(_hp)[0], 33)
check("Adding AC drops the item's own AC (+2 -> the new +1)", G.Item("Helmet", EN.without_ac(_hp.text, "Helmet") + "\n+1 AC", "h").ac,
      [("deflection", 1)])

_hr = G.Item("Helmet", "This item is inscribed with potent Thorass runes that glow with magic power.\n" + _hp.text, "Headband")
check("'runes that glow' = a naturally runic Tier 3 rune", EN.rune(_hr), (3, True))
check("Headband in the basin: 33 built in -> 8 free", EN.capacity(30, 3, _hr)["free"], 8)
_hr2 = G.Item("Helmet", EN.without_ac(_hr.text, "Helmet") + "\n+1 AC", "Headband")
check("...after swapping its AC +2 for an added AC +1: 7 free (as the basin showed)",
      EN.capacity(30, 3, _hr2, added=["+1 AC"])["free"], 7)

# the basin (user, 2026-11-29): Warded Leather Suit (no rune) 30 motes, "Motes Cap: -4"; blank boots 26
_wl = G.Item("Armour", """Base Armor Class: 1
Armor Bonus: +2 (AC Armor Modifier)
Improved Saving Throws: Death +2
Improved Saving Throws: Fear +2
Improved Saving Throws: Mind Affecting +2
Improved Saving Throws: Will +3
Material: Leather
Spell Resistance: 16""", "Warded Leather Suit")
check("Warded Leather Suit: every mote as the basin lists it (Death / Mind +2 are 2 each, SR 16 is 6)",
      (_wl.unread, sorted(v for _, v in EN.item_motes(_wl)[1]), EN.item_motes(_wl)[0]), ([], [2, 2, 2, 6, 6, 12], 30))
check("...no rune: the cap goes below 0 (26 - 30 = -4)", EN.capacity(30, 3, _wl)["free"], -4)
check("Blank boots: 26 free; SR 10 costs 2 to add and 2 once on the item",
      (EN.capacity(30, 3, G.Item("Boots", "", "Boots"))["free"],
       EN.item_motes(G.Item("Boots", "Spell Resistance: 10", "Boots"))[0]), (26, 2))

# the basin (user, 2026-11-29): Disease, Positive, Mind Affecting, Acid, Death +1 prepared = 7 motes, 2,100 gold
_sv = [(next(a for a in EN.data()["aspects"] if a["name"] == n), c) for n, c in
       (("Other +1", "Disease"), ("Other +1", "Positive"), ("Death / Mind +1", "Mind-affecting"), ("Other +1", "Acid"),
        ("Death / Mind +1", "Death"))]
check("Saves to add: Death / Mind +1 are 2 motes, the others 1 (7 in all, 2,100 gold)",
      ([EN.aspect_motes(a) for a, c in _sv], EN.gold(0, sum(EN.aspect_motes(a) for a, c in _sv))), ([1, 1, 2, 1, 2], 2100))
check("...and once on the item they count the same",
      [EN.item_motes(G.Item("Boots", EN.aspect_line(a, c, "Boots"), "Boots"))[0] for a, c in _sv], [1, 1, 2, 1, 2])

# the basin (user, 2026-11-29): Death +1 imbued on the blank boots, taken out and put back: [2] motes, cap 24, and
# preparing Mind Affecting +1 is 2 motes, 600 gold
_dl = EN.aspect_line(_sv[4][0], "Death", "Boots")
_dc = EN.capacity(30, 3, G.Item("Boots", _dl, "Boots"), added=[_dl])
check("Death +1 imbued on blank boots: 2 motes used, 24 free, Mind +1 next for 600 gold",
      (_dc["used"], _dc["free"], EN.gold(_dc["used"], EN.aspect_motes(_sv[2][0]))), (2, 24, 600))

# gold (user, 2026-11-29): boots with an imbued AC +1 (6 motes, 1,800 gold), then Dex +1 and Str +1 together cost
# 14,151; the wiki's per-mote table gives 14,148 (perhaps rounding in the table)
check("AC +1 on blank boots costs 1,800 gold", EN.gold(0, 6), 1800)
check("...then Dex +1 and Str +1 together: within 5 gold of the basin's 14,151", abs(EN.gold(6, 16) - 14151) <= 5, True)

# blank gauntlets (user, 2026-11-29): Con, Wis and Cha +1 = 24 motes, 20,951 gold (the wiki's table: 20,948), then
# cap 2; the boots with AC, Str and Dex +1: cap 4
check("Con + Wis + Cha on blank gauntlets: 24 motes, within 5 gold of the basin's 20,951", abs(EN.gold(0, 24) - 20951) <= 5, True)


def _imb(slot, lines):
    c = EN.capacity(30, 3, G.Item(slot, "\n".join(lines), "x"), added=lines)
    return c["used"], c["free"]


_ab = next(a for a in EN.data()["aspects"] if a["group"] == "Ability")
check("...once imbued: 24 used, cap 2", _imb("Gloves", [EN.aspect_line(_ab, x, "Gloves") for x in ("Con", "Wis", "Cha")]), (24, 2))
check("Boots with AC, Str and Dex +1 imbued: 22 used, cap 4",
      _imb("Boots", ["+1 AC"] + [EN.aspect_line(_ab, x, "Boots") for x in ("Str", "Dex")]), (22, 4))

# gloves at the basin (user, 2026-11-29, a blank gauntlet): every weapon aspect; thrown weapons: no damage; arrows: damage
_wa = ("Enhancement", "Attack Bonus", "Damage", "Keen", "Massive Critical", "Vampiric Regeneration")
_ga = {(a["group"], a["name"]): EN.aspect_motes(a) for _, a in EN.aspects("Gloves") if a["group"] in _wa}
check("Gloves take every weapon aspect, at the basin's motes", _ga,
      {("Enhancement", "+1"): 10, ("Attack Bonus", "+1"): 4, ("Damage", "1d4"): 8, ("Damage", "2"): 8, ("Keen", "Keen"): 4,
       ("Massive Critical", "4"): 8, ("Massive Critical", "1d8"): 8, ("Vampiric Regeneration", "+1"): 4})
_grp = lambda slot, w=None: {a["group"] for _, a in EN.aspects(slot, w)}
check("Rings take none of them", [g for g in _wa if g in _grp("Ring 1")], [])
check("Throwing axe: enhancement, no damage; arrows: damage",
      ("Enhancement" in _grp("Main hand", G.weapons()["Throwing Axe"]), "Damage" in _grp("Main hand", G.weapons()["Throwing Axe"]),
       "Damage" in _grp("Ammo")), (True, False, True))
check("Gold is for the whole stack: 1 axe 2,400, 50 axes 120,000 (Str +1) and 150,000 (enhancement +1)",
      (EN.gold(0, 8), EN.gold(0, 8, 50), EN.gold(0, 10, 50)), (2400, 120000, 150000))
_gu = bardb([("Fighter", 10)])
_gu.gear = {"Gloves": {"name": "Gauntlet", "text": "Enhancement Bonus: +1\nDamage Bonus: Cold 1d4"}}
check("Glove enhancement and damage are listed by the unarmed attack",
      "Gauntlet, unarmed damage: + 1 Bludgeoning (enhancement), + 1d4 Cold" in N.Geared(R.Planner(D, _gu), 10).unarmed_notes(), True)
# PGCC (user, 2026-11-29): Monk 23, Body Master, Dex 16: +23 / +18 / +13 bare; +24 / +19 / +14 with enhancement +1 gauntlets
_mk = bardb([("Monk", 23)])
_mk.base = {"Str": 13, "Dex": 16, "Con": 12, "Int": 8, "Wis": 13, "Cha": 8}
for _lv, _t in ((2, "Novice"), (7, "Practitioner"), (13, "Adept"), (21, "Master")):
    _mk.levels[_lv - 1]["feats"]["bonus"] = D.feat_by_name[f"Discipline: Body ({_t})"]["id"]


def _mkab(text):
    _mk.gear = {"Gloves": {"name": "Gauntlet", "text": text}} if text else {}
    n = N.Geared(R.Planner(D, _mk), 23)
    return n.attack_unarmed()[2], n.unarmed_notes()


check("Monk 23 (Body Master) bare: +23 / +18 / +13", _mkab("")[0], "+23/+18/+13")
_mk.gear = {}
check("...and 2-20 + 1, +3 Physical from Ki Strike (the sheet)", N.Geared(R.Planner(D, _mk), 23).unarmed_damage()["damage"], "2d10 +4")
check("...enhancement +1 gauntlets stack with Ki Strike: +24 / +19 / +14 (the sheet)",
      _mkab("On Hit: Unique Power (OnHit) Level 1 (Temporary)\nEnhancement Bonus: +1")[0], "+24/+19/+14")
check("...and so does an attack bonus (feat text); the higher one counts",
      [_mkab(t)[0] for t in ("Attack Bonus: +1", "Attack Bonus: +1\nEnhancement Bonus: +1")], ["+24/+19/+14"] * 2)
check("...keen gloves: unarmed criticals on 19-20", "Unarmed critical 19-20 / x2 (keen)" in _mkab("Keen")[1], True)
check("...Ki Strike doesn't count against damage reduction (feat text)", any("damage reduction only your gloves" in x for x in _mkab("")[1]), True)

# Assembly Templates (wiki, 2026-11-29)
import assembly as AT
check("Templates' slots (stable, unstable)", [(t["name"], t["stable"], t["unstable"]) for t in AT.data()["templates"]],
      [("Basic", 0, 1), ("Simple", 1, 1), ("Standard", 0, 3), ("Stable", 2, 1)])
check("For ammo and thrown weapons; not a sling, bow or ring",
      [AT.applies(s, b) for s, b in (("Ammo", None), ("Main hand", "Throwing Axe"), ("Off hand", "Dart"), ("Main hand", "Sling"),
                                     ("Main hand", "Longbow"), ("Ring 1", None))], [True, True, True, False, False, False])
check("Permanent essences only in stable slots; temporary essences and spells only in unstable ones",
      ("Permanent essence: 4 Fire" in AT.options("Stable"), "Darkfire" in AT.options("Stable"),
       "Permanent essence: 4 Fire" in AT.options("Unstable"), "Temporary essence: 1d6 Fire" in AT.options("Unstable"),
       "Darkfire" in AT.options("Unstable")), (True, False, False, True, True))
check("Physical spells: Slashing on arrows, bolts, darts, shuriken; Piercing on axes and bullets",
      [AT.physical_type(x) for x in ("Arrow", "Bolt", "Dart", "Shuriken", "Throwing Axe", "Bullet")],
      ["Slashing"] * 4 + ["Piercing"] * 2)
check("Every choice at every level reads back with nothing unread",
      [(o, lv) for k in ("Stable", "Unstable") for o in AT.options(k)[1:] for lv in (1, 7, 11, 14, 16, 18, 20, 21, 22, 24, 26, 28, 30)
       for r in [AT.result([o], lv, "Arrow")[0]] if not r or G.Item("Ammo", "\n".join(r), "x", "Arrow").unread], [])
_el = AT.effects("Elemental Weapon (Cold)", 17, "Arrow")["damage"]
check("An Elemental Weapon scroll (caster level 17): 1d6, as the wiki says", _el, [("1d6", "Cold", "")])
check("Keen Edge at 24: 1d6, wounding DC 24", (AT.effects("Keen Edge", 24, "Arrow")["damage"],
      AT.effects("Keen Edge", 24, "Arrow")["wounding"]), ([("1d6", "Slashing", "")], 24))
_df, _dn = AT.result(["Permanent essence: 4 Fire", "Darkfire"], 30, "Arrow")
_dfi = G.Item("Ammo", "\n".join(_df), "x", "Arrow")
check("4 fire essence + Darkfire: 4 fire, Darkfire's fire is lost, its negative counts",
      (_dfi.damage, len(_dn)), (["4 Fire", "3 Negative Energy"], 1))
check("No two essences of one type, Deafening Clang counts as sonic (PGCC); only one physical spell; Darkfire can join fire",
      [len(AT.problems(x, "Arrow")) for x in (["Permanent essence: 1d6 Sonic", "Deafening Clang"],
       ["Deafening Clang", "Temporary essence: 1d4 Sonic"], ["Permanent essence: 4 Acid", "Temporary essence: 1d6 Acid"],
       ["Keen Edge", "Magic Weapon"], ["Darkfire", "Keen Edge"], ["Permanent essence: 4 Fire", "Darkfire"], [AT.EMPTY, AT.EMPTY])],
      [1, 1, 1, 1, 0, 0, 0])
_bt = AT.result(["Blade Thirst"], 30, "Throwing Dagger")[0]
check("Blade Thirst at 30 on throwing daggers (the item's window, PGCC): 1d6 slashing, Bleeding Wound DC=22",
      (_bt[1:], G.Item("Main hand", "\n".join(_bt), "x", "Throwing Dagger").damage), (["On Hit: Bleeding Wound DC=22"], ["1d6 Slashing"]))
check("...and piercing on throwing axes", AT.effects("Blade Thirst", 30, "Throwing Axe")["damage"], [("1d6", "Piercing", "")])
check("A template takes each damage type once (PGCC): Keen Edge on GMW, a cold essence on Elemental Weapon (cold)...",
      [len(AT.problems(x, "Arrow")) for x in (["Greater Magic Weapon", "Keen Edge"], ["Elemental Weapon (Cold)", "Temporary essence: 1d6 Cold"],
       ["Blade Thirst", "Greater Magic Weapon"], ["Inflict Serious Wounds", "Temporary essence: 1d4 Negative"], ["Darkfire", "Darkfire"])],
      [1, 1, 1, 1, 1])
check("...different types, the wiki's exceptions (Darkfire + fire, divine + Bless Weapon / Holy Sword) are fine",
      [len(AT.problems(x, "Arrow")) for x in (["Elemental Weapon (Cold)", "Temporary essence: 1d6 Fire", "Greater Magic Weapon"],
       ["Permanent essence: 4 Fire", "Darkfire"], ["Permanent essence: 1d6 Divine", "Bless Weapon"],
       ["Permanent essence: 1d6 Divine", "Holy Sword"])], [0, 0, 0, 0])
check("Throwing axes do 1d6 (PGCC)", G.weapons()["Throwing Axe"]["damage"], "1d6")
check("Enhancement +1 imbued on blank gloves: 10 motes, 16 free", _imb("Gloves", ["Enhancement Bonus: +1"]), (10, 16))
# what you add keeps its cost to add (user, 2026-11-29), and what the item came with costs the same
_lsw = G.weapons()["Longsword"]


def _both(line):
    it = G.Item("Main hand", line, "x", "Longsword")
    return EN.capacity(30, 3, it, _lsw, added=[line])["used"], EN.capacity(30, 3, it, _lsw)["used"]


check("Imbued and built in on a longsword: enhancement 10, 1d4 fire 8, massive criticals 1d8 8, AB 4",
      [_both(x) for x in ("Enhancement Bonus: +1", "Damage Bonus: Fire 1d4", "Massive Criticals: 1d8", "Attack Bonus: +1")],
      [(10, 10), (8, 8), (8, 8), (4, 4)])
check("Built in, every aspect costs what it costs to add",
      [(sl, lbl, ch) for sl, w in (("Ring 1", None), ("Gloves", None), ("Main hand", _lsw))
       for lbl, a in EN.aspects(sl, w) for ch in EN.choices(a) or [""] if ch or a["group"] != "Skills"
       if EN.item_motes(G.Item(sl, EN.aspect_line(a, ch, sl), "x"), w)[0] != EN.aspect_motes(a, w)], [])
check("Every aspect, once imbued, uses exactly the motes it cost to add",
      [(sl, lbl, ch) for sl, w in (("Ring 1", None), ("Gloves", None), ("Ammo", None), ("Main hand", _lsw), ("Main hand", G.weapons()["Longbow"]))
       for lbl, a in EN.aspects(sl, w) for ch in EN.choices(a) or [""]
       if ch or a["group"] != "Skills"
       for ln in [EN.aspect_line(a, ch, sl)]
       if EN.capacity(30, 3, G.Item(sl, ln, "x"), w, added=[ln])["used"] != EN.aspect_motes(a, w)], [])
check("Built-in enhancement and an imbued 1d4: 10 + 8",
      [EN.capacity(30, 3, G.Item("Main hand", "Enhancement Bonus: +1\nDamage Bonus: Fire 1d4", "x", "Longsword"), _lsw,
                   added=["Damage Bonus: Fire 1d4"])[k] for k in ("native", "added", "free")], [10, 8, 8])

# the basin (user, 2026-11-29): real items with built-in properties (all on the cap of 26)


def _basin(name, base, text, **kw):
    it, w = G.Item("Main hand", text, name, base), G.weapons()[base]
    return sorted(v for _, v in EN.item_motes(it, w)[1]), EN.capacity(30, 3, it, w, **kw)["free"], it.unread


_AV = """This item is inscribed with potent Fiendish runes that glow with magic power. It may be more easily improved by a dweomercrafter knowledgeable of related languages.
Item Level Requirement: 21
Base Damage: 1d8
Base Critical Threat: 19-20/x2
Base Damage Type: Slashing
Weapon Size: Medium
Proficiency Required: Martial or Rogue
Weapon Focus: Edged
Finesse Size: Medium
Base Item: Longsword
Additional Property: Use Magic Device - +30
Damage Bonus vs.: Chaotic 1 Damage Bludgeoning
Damage Bonus vs.: Good 1d4 Damage Piercing
Damage Bonus: Fire 1d4 Damage
Damage Bonus: Magical 1d4 Damage
Enhancement Bonus: +4
Extra Melee Damage: Piercing
Keen
Material: Adamantine
Material: Gem, Orange Topaz
Material: Greensteel
Only Useable By: Evil"""
_DG = "Attack Bonus: +2\nDamage Bonus: Piercing 4 Damage"
check("Masterly Dagger (Steel): AB +2 6, piercing 4 12 = 18, cap 8", _basin("Masterly Dagger (Steel)", "Dagger", _DG), ([6, 12], 8, []))
check("Dire Maca (Driftwood): enhancement 10, keen 8, massive criticals 8 = 26, cap 0",
      _basin("Dire Maca (Driftwood)", "Dire Maca", "Enhancement Bonus: +1\nExtra Melee Damage: Bludgeoning\nKeen\n"
             "Massive Criticals: 1d8 Damage\nOn Hit: Wounding DC=16"), ([8, 8, 10], 0, []))
check("Avernus' Rebuttal: 8 + 8 + 2 + 4 + 22 + 6 = 50; naturally runic, but Fiendish can't be read: cap 0",
      _basin("Avernus' Rebuttal", "Longsword", _AV, can_read=False), ([2, 4, 6, 8, 8, 22], 0, []))
check("...its 8 rune motes for someone who can", _basin("Avernus' Rebuttal", "Longsword", _AV)[1], 8)
_avi = G.Item("Main hand", _AV, "Avernus' Rebuttal", "Longsword")
check("Scripts: Fiendish on Avernus' Rebuttal, Thorass on the headband, (Dethek) and (crafted, Thorass) as typed",
      [EN.script(x) for x in (_avi, _hr, G.Item("Belt", "Tier 2 Rune (Dethek)", "b"), G.Item("Belt", "Tier 3 Rune (crafted, Thorass)", "b"),
                              G.Item("Belt", "Keen", "b"))], ["Fiendish", "Thorass", "Dethek", "Thorass", ""])
check("Who reads Fiendish: no one by default, whoever knows it, or Improved Dweomercrafting; Thorass: anyone",
      [EN.reads("Fiendish"), EN.reads("Fiendish", known=["Fiendish"]), EN.reads("Fiendish", {"Improved Dweomercrafting"}),
       EN.reads("Fiendish", known=["Dethek"]), EN.reads("Thorass")], [False, True, True, False, True])
check("Suit + a crafted T3 rune: cap 2", EN.capacity(30, 3, G.Item("Armour", _wl.text + "\nTier 3 Rune (crafted, Thorass)", "s"))["free"], 2)
check("...an unread crafted rune adds nothing and has no floor",
      EN.capacity(30, 3, G.Item("Armour", _wl.text + "\nTier 3 Rune (crafted, Dethek)", "s"), can_read=False)["free"], -4)

_AB = """Base Damage: 1d8
Base Critical Threat: x3
Ammunitions: Arrows
Proficiency Required: Martial or Elf
Weapon Focus: Missile
Base Item: Longbow
Special Properties:
Attack Bonus: +3
Enhancement Bonus: Dexterity +2
Massive Criticals: 2d10 Damage
Material: Wood, Ancient Yew
Mighty +4"""
check("Ashwood Longbow: Dex +2 16, AB +3 8, massive criticals 2d10 22, mighty +4 8 = 54",
      _basin("Ashwood Longbow", "Longbow", _AB)[::2], ([8, 8, 16, 22], []))
check("...cap 8 with a natural Tier 3 rune (the rune isn't in the screenshots: worked out from the cap)",
      _basin("Ashwood Longbow", "Longbow", _AB + "\nTier 3 Rune (Thorass)")[1], 8)
check("Dire Maca: Concussion, One-Handed Edged and Two-Handed feats all count (PGCC; window and game data)",
      G.weapons()["Dire Maca"]["groups"], ["Concussion", "One-Handed Edged", "Two-Handed"])
check("Highest tier by level: 1 at 11, 2 at 12 and 20, 3 at 21", [EN.tier_cap(x) for x in (11, 12, 20, 21)], [1, 2, 2, 3])
check("A crafted rune needs level 16 / 21 / 26; a natural one or none adds nothing",
      [EN.rune_level(1), EN.rune_level(2), EN.rune_level(3), EN.rune_level(3, True), EN.rune_level(0)], [16, 21, 26, 0, 0])

# a new property replaces the same one that's there, even a better one (the basin, user, 2026-11-29)
_asp = lambda g, n=None: next(a for a in EN.data()["aspects"] if a["group"] == g and (n is None or a["name"] == n))


def _swap(text, a, choice, slot, w=None, base=None):
    gone = EN.replaced(text, a, choice, slot)
    line = EN.aspect_line(a, choice, slot)
    new = "\n".join([l for l in text.splitlines() if l not in gone] + [line])
    before = EN.capacity(30, 3, G.Item(slot, text, "x", base), w)
    after = EN.capacity(30, 3, G.Item(slot, new, "x", base), w, added=[line])
    return len(gone), after["used"], after["free"], EN.gold(before["used"], EN.aspect_motes(a, w))


check("Suit: Will +1 replaces Will +3: 26 motes, cap 0, 5,000 gold", _swap(_wl.text, _asp("General Saving Throws"), "Will", "Armour"),
      (1, 26, 0, 5000))
_ds = _swap(_DG, _asp("Attack Bonus"), "", "Main hand", G.weapons()["Dagger"], "Dagger")
check("Dagger: AB +1 replaces AB +2: 16 motes, cap 10, within 5 gold of 8,278", (_ds[:3], abs(_ds[3] - 8278) <= 5), ((1, 16, 10), True))
check("Only the same kind is replaced: not another save, a universal save, another damage type or 'vs' bonus",
      [len(EN.replaced(t, a, c, "Ring 1")) for t, a, c in (
          ("Saving Throw Bonus: Will +3", _asp("General Saving Throws"), "Reflex"),
          ("Improved Saving Throws: Universal +1", _asp("General Saving Throws"), "Will"),
          ("Damage Immunity: Fire 10% Immunity Bonus", _asp("Damage Immunity"), "Cold"),
          ("Attack Bonus: +5 vs Dwarf", _asp("Attack Bonus"), ""),
          ("+2 AC, +1 Str", _asp("Attack Bonus"), ""))], [0] * 5)
check("...the same kind is: mind save, fire immunity, SR, every spell slot of the class",
      [len(EN.replaced(t, a, c, "Ring 1")) for t, a, c in (
          ("Improved Saving Throws: Mind Affecting +2", _asp("Specific Saving Throws", "Death / Mind +1"), "Mind-affecting"),
          ("Damage Immunity: Fire 10% Immunity Bonus", _asp("Damage Immunity"), "Fire"),
          ("Spell Resistance: 26", _asp("Spell Resistance"), ""),
          ("Bonus Spell Slot: Wizard Level 3\nBonus Spell Slot: Wizard (Level 2)\nBonus Spell Slot: Bard Level 1",
           _asp("Bonus spell slots", "Level 1"), "Wizard"))], [1, 1, 1, 2])
check("Two identical lines, one built in and one added, are counted as one each",
      [EN.capacity(30, 3, G.Item("Ring 1", "Darkvision\nDarkvision", "x"), added=["Darkvision"])[k] for k in ("native", "added")], [2, 2])
check("A spell slot written (Level 3) costs 3 motes", EN.item_motes(G.Item("Ring 1", "Bonus Spell Slot: Wizard (Level 3)", "x"))[0], 3)
check("Throwing daggers are tiny and piercing (Base Item: Dart)",
      (G.weapons()["Throwing Dagger"]["size"], G.weapon_damage_type("Throwing Dagger")), (1, "Piercing"))
_td = bardb([("Ranger", 30)])
_td.gear = {"Main hand": {"name": "Daggers", "base": "Throwing Dagger", "text": "\n".join(_bt)}}
check("A throwing dagger's whole item window reads, with nothing unread",
      G.Item("Main hand", """Base Damage: 1d4
Base Critical Threat: x2
Base Damage Type: Piercing
Weapon Size: Tiny
Proficiency Required: Simple, Rogue, Druid, or Primitive
Weapon Focus: Thrown
Base Item: Dart
Weight: 0.0
Special Properties:
Damage Bonus: Slashing 1d6 Damage
On Hit: Bleeding Wound DC=22""", "Throwing Dagger (Bronze) (Physical)", "Throwing Dagger").unread, [])
check("Numbers: a thrown weapon's bleeding wound is noted",
      "On hit: Bleeding Wound, DC 22." in N.Geared(R.Planner(D, _td), 30).weapon_attack()["notes"], True)
_bl, _bn = AT.result(["Permanent essence: 1d6 Divine", "Bless Weapon"], 30, "Arrow")
check("Bless Weapon at 30: 2d6 divine vs undead, outsiders and dragons (PGCC); only the higher divine damage counts there",
      (G.Item("Ammo", "\n".join(_bl), "x", "Arrow").vs, [n for n in _bn if "higher divine damage counts (2d6)" in n][0][:14], len(_bn)),
      (["2d6 Divine vs Undead", "2d6 Divine vs Outsider", "2d6 Divine vs Dragon"], "Against Undead", 3))
check("Darkfire with both a fire and a negative essence is fine (PGCC): the 1d6s count",
      (AT.problems(["Darkfire", "Temporary essence: 1d6 Fire", "Temporary essence: 1d6 Negative"], "Arrow"),
       G.Item("Ammo", "\n".join(AT.result(["Darkfire", "Temporary essence: 1d6 Fire", "Temporary essence: 1d6 Negative"], 30, "Arrow")[0]),
              "x", "Arrow").damage), ([], ["1d6 Fire", "1d6 Negative Energy"]))
_own = "Damage Bonus: Piercing 5 Damage\nDamage Bonus: Fire 1d6"
check("The ammo's own equal damage: the template's isn't added", AT.result(["Temporary essence: 1d6 Fire"], 30, "Arrow", _own)[0], [])
check("Taking a template's lines off leaves the item's own identical line", AT.without("+1 AC\nKeen\n+1 AC", ["+1 AC"]), "+1 AC\nKeen")
check("Holy Sword has no wand or scroll: a Fighter is warned, a Paladin isn't",
      [AT.sources(["Holy Sword"], c)[0][1] for c in (("Fighter",), ("Paladin",))], [True, False])
_ab2 = bardb([("Ranger", 30)])
_ab2.gear = {"Main hand": {"name": "Bow", "base": "Longbow", "text": ""},
             "Ammo": {"name": "Arrows", "base": "Arrow", "text": "\n".join(AT.result(["Darkfire", "Keen Edge"], 30, "Arrow")[0])}}
_aw = N.Geared(R.Planner(D, _ab2), 30).weapon_attack()
check("Numbers: template damage and the bleeding wound on the bow's shots",
      ([x in _aw["extra"] for x in ("3 Negative Energy (Arrows)", "1d6 Slashing (Arrows)")],
       "Ammo on hit: Bleeding Wound, DC 26." in _aw["notes"]), ([True, True], True))

# shields and armour (user, 2026-11-28): base AC isn't a property - +1 AC adds; only an "Armor Bonus" line is replaced
_ts = G.Item("Off hand", "Base Armor Class: +3\nArmor Check Penalty: -10\nDamage Immunity: Piercing 5% Immunity Bonus",
             "Tower Shield (Bronze)", "Tower Shield")
check("Bronze tower shield: 'Base Armor Class: +3' read, 2 motes (piercing 5%), nothing to replace",
      (_ts.unread, EN.item_motes(_ts)[0], EN.without_ac(_ts.text, "Off hand") == _ts.text), ([], 2, True))
_mt = G.Item("Off hand", "Base Armor Class: +3\nArmor Bonus: +2 (AC Shield Modifier)\nDamage Immunity: Piercing 10% Immunity "
             "Bonus\nImproved Saving Throws: Universal +1\nWeight Reduction: 80% of Weight", "Tower Shield (Mithril)", "Tower Shield")
check("Mithril tower shield: AC +2 12 + universal +1 6 + piercing 10% 4 = 22 motes", EN.item_motes(_mt)[0], 22)

# Monk discipline tiers need Monk levels (user, 2026-11-28: Body (Practitioner) was offered at the 2nd Monk level)
_mdb = bardb([("Cleric", 27), ("Monk", 3)])
_mdb.levels[28]["feats"]["bonus"] = D.feat_by_name["Discipline: Body (Novice)"]["id"]
_mdp = R.Planner(D, _mdb)
check("Cleric 27 / Monk 2: Body (Practitioner) needs Monk 7; Novice is fine",
      ("needs Monk level 7" in _mdp.check_feat(D.feat_by_name["Discipline: Body (Practitioner)"]["id"], 30),
       [w for w in _mdp.check_feat(D.feat_by_name["Discipline: Mind (Novice)"]["id"], 30) if "Monk level" in w]), (True, []))
check("Ascension needs Monk 25", "needs Monk level 25" in R.Planner(D, bardb([("Monk", 30)])).check_feat(
      D.feat_by_name["Ascension of Discipline: Body"]["id"], 20), True)

# two-weapon fighting (2026-11-28): the off hand was +6 from TWF instead of +2. PGCC (user): Ranger 30 Skirmisher (Dual-
# Wield = TWF + Ambidexterity), Dex 23, two daggers: +30 / +25 ... in BOTH hands (25 + 6 - 2 + Dual Wield Mastery 1)
_tw = rgr("Skirmisher", gear={"Main hand": {"name": "d", "base": "Dagger", "text": ""}, "Off hand": {"name": "d2", "base": "Dagger", "text": ""}})
_tw.base["Dex"] = 18
for _lv in (4, 8, 12, 16, 20):
    _tw.levels[_lv - 1]["increase"] = "Dex"
_twn = N.Geared(R.Planner(D, _tw), 30)
check("Two light daggers, TWF + Ambidexterity: the same AB in both hands", _twn.weapon_attack()["ab"] == _twn.weapon_attack("Off hand")["ab"], True)
check("...-2 each (main -6 + 2 light + 2 TWF; off -10 + 2 + 2 + 4)",
      ([v for w, v in _twn.weapon_attack()["parts"] if w.startswith("Two-weapon")], [v for w, v in _twn.weapon_attack("Off hand")["parts"] if w.startswith("Two-weapon")]),
      ([-2], [-2]))

# adding up damage: the user ticks the lines (2026-11-29)
check("Dice averages are exact: 1d4 2.5, 2d12 13, 1d4+1 3.5, 2d6-1 6, 5, '1d6 +0' 3.5",
      [N.dice_average(x) for x in ("1d4", "2d12", "1d4+1", "2d6-1", "5", "1d6 +0")], [2.5, 13, 3.5, 6, 5, 3.5])
_ha = ["2 (Rallying Cry)", "2 Bludgeoning (Bard Song: Sentinel's Song)", "5 Piercing (Arrow (Masterly Damask))",
       "5 Slashing (Arrow (Masterly Damask))", "3 Fire (Arrow (Masterly Damask))", "3 Negative Energy (Arrow (Masterly Damask))",
       "5 Sonic (Arrow (Masterly Damask))"]
_sn = ("3d6 sneak attack: only vs flat-footed, flanked or can't-see-you targets within 30 ft; not on crits, not vs immune "
       "(Scourge of Wind (Tuigan Horse Mounted Archer Shortbow) 3d6)")
check("Horse archer (user): the 7 lines are +25, 28 a hit with the bow's 1d6 +0",
      N.damage_total("1d6 +0", [a for a, _ in N.damage_lines(_ha)]), (25, 28))
check("...with the sneak attack ticked too: +35 (25 + 10.5, rounded down)", N.damage_total("1d6 +0", [a for a, _ in N.damage_lines(_ha + [_sn])])[0], 35)
check("The total is rounded down once: three 1d6 are 10, a 1d4 2, a 1d8 4, 2d12 13",
      [N.damage_total("1d6 +0", [N.dice_average(x) for x in xs])[0] for xs in (["1d6"] * 3, ["1d4"], ["1d8"], ["2d12"])], [10, 2, 4, 13])
check("Situational lines can be ticked: sneak, Assassinate, only vs, Point Blank Shot, Divine Smite (its maximum)",
      [N.damage_line(x)[0] for x in (_sn, "30 Assassinate (bleeding / positive / magic), only vs your marked target; not on crits",
       "only 2d6 Divine vs Undead (Arrows)", "1d4 Piercing vs Good", "Point Blank Shot: +1 AB and damage within 15 feet (not on the character sheet).",
       "Divine Smite: -1 AB (Cha), up to 20 damage; full vs the opposite alignment, -40% per Good/Evil step")],
      [10.5, 30, 7, 2.5, 1, 20])
check("These can't: criticals, attack vs, Spirited Charge, the Invisible Blade's bleed, damage reduction",
      [N.damage_line(x) for x in ("Critical 19-20 / x3 (+2d6 massive)", "Attack +5 vs Dwarf",
       "Spirited Charge (mounted, 12 s): +5 AB; full charge about 153, landing as 45 (hit at once) to 91",
       "Bleeding Wound: +1 stack a hit, 3 bleeding per stack each round", "Beats damage reduction up to +4 (Sure Striking).")], [None] * 5)
check("A tick stays when the amount changes: 2 -> 3, 2 -> 1d6, sneak attack with other sources",
      [N.damage_line(a)[1] == N.damage_line(b)[1] for a, b in (("2 (Rallying Cry)", "3 (Rallying Cry)"), ("2 Fire (Axe)", "1d6 Fire (Axe)"),
       (_sn, "9d6 sneak attack: only vs flat-footed targets; not on crits (Brutal Attack 9d6)"))], [True] * 3)
check("...but not for another type, or 'only vs' instead of always; two equal lines are told apart",
      (N.damage_line("2 Fire (Axe)")[1] != N.damage_line("2 Cold (Axe)")[1],
       N.damage_line("only 2 Fire (Axe)")[1] != N.damage_line("2 Fire (Axe)")[1],
       len({n for _, n in N.damage_lines(["1 Fire (Ring)", "1 Fire (Ring)"])})), (True, True, 2))
_rc = bardb([("Bard", 20), ("Knight", 10)])
_rc.gear = {"Main hand": {"name": "Bow", "base": "Shortbow", "text": ""}}
_rc.buffs = {"active": ["Rallying Cry"]}
check("Rallying Cry is named once on the weapon's damage",
      [x for x in N.Buffed(R.Planner(D, _rc), 30).weapon_attack()["extra"] if "Rallying Cry" in x and x.count("Rallying Cry") == 1] != [], True)

# windows stay on the screen, above the taskbar (screens.py, 2026-12-01)
import screens as SC
_bad = []
for _sc in (1, 1.25, 1.5, 1.75, 2):
    for _sw, _sh in ((1366, 768), (1920, 1080), (1920, 1200), (2560, 1440), (3840, 2160)):
        for _ox in (0, -_sw):                                   # the main screen, and one on its left
            _area = (_ox, 0, _sw, _sh - int(48 * _sc))
            _fr = SC.frame_size(_sc)
            for _ww, _wh in ((760, 660), (900, 600), (1400, 860), (380, 150)):
                for _c in ((_ox + _sw // 2, _sh // 2), (_ox, 0), (_ox + _sw, _sh), (_ox + 5000, 5000)):
                    _w, _h, _x, _y = SC.fit(int(_ww * _sc), int(_wh * _sc), _area, _c, _fr)
                    if (_x < _ox or _y < 0 or _x + _w + _fr[0] > _ox + _sw or _y + _h + _fr[1] > _area[3]
                            or _w > _ww * _sc or _h > _wh * _sc or min(_w, _h) < 100):
                        _bad.append((_sc, _sw, _sh, _ww, _wh, _c))
check("Windows fit on every screen and scaling, wherever they'd open", _bad, [])
check("A window that fits keeps its size, centred", SC.fit(700, 500, (0, 0, 1920, 1032), (960, 516), (16, 40)), (700, 500, 602, 246))
check("The Enchanter at 150% on 1920x1080: shorter, all of it above the taskbar (1008)",
      (lambda r: (r[1] < 990, r[3] + r[1] + 60 <= 1008))(SC.fit(1140, 990, (0, 0, 1920, 1008), (960, 900), (24, 60))), (True, True))
_pos = []
for _g in ((1400, 860, 100, 50), (1401, 861, 101, 51), (1333, 700, -1900, 7)):       # opened and closed 20 times
    _now, _ar = _g, (-1920 if _g[2] < 0 else 0, 0, 1920, 1008)
    for _ in range(20):
        _now = SC.fit(_now[0], _now[1], _ar, SC.centre_of(*_now, (17, 39)), (17, 39))
    _pos.append(_now == _g)
check("A window that fits reopens exactly where it was, every time", _pos, [True] * 3)
check("Saved positions read (also left of or above the main screen); nonsense doesn't",
      [SC.parse(x) for x in ("1400x860+100+50", "1400x860+-1900+-8", "", None, "big", "1400x860")],
      [(1400, 860, 100, 50), (1400, 860, -1900, -8), None, None, None, None])

# never off screen: the friend's window opened with its menu above the screen and its tabs past the right edge
# (2026-12-06). pull_in() measures what's really showing; then the real window, on pretend smaller scaled screens.
check("Already inside: nothing to do", SC.pull_in((100, 100, 900, 700), (0, 0, 1920, 1152)), (0, 0, 0, 0))
check("Menu above the screen and tabs past its right edge: moved down and left",
      SC.pull_in((300, -120, 2300, 900), (0, 0, 2048, 1104)), (0, 0, -252, 120))
check("Bigger than the screen: shrunk to fit and moved in",
      SC.pull_in((-50, -60, 2560, 1440), (0, 0, 1707, 912)), (903, 588, 50, 60))
check("On a screen left of the main one", SC.pull_in((-1800, 900, -100, 1300), (-1920, 0, 1920, 1032)), (0, 0, 0, -268))
_bad = []
for _sc in (1, 1.25, 1.5, 1.75, 2):
    for _sw, _sh in ((1366, 768), (1920, 1080), (2560, 1440), (3840, 2160)):
        _ar = (0, 0, _sw, _sh - int(48 * _sc))
        for _seen in ((-500, -300, 3000, 1800), (200, -90, 200 + 2000, 1100), (_sw - 50, _sh - 20, _sw + 900, _sh + 600)):
            _dw, _dh, _dx, _dy = SC.pull_in(_seen, _ar)
            _l, _t, _r, _b = _seen[0] + _dx, _seen[1] + _dy, _seen[2] - _dw + _dx, _seen[3] - _dh + _dy
            if not (_l >= 0 and _t >= 0 and _r <= _ar[2] and _b <= _ar[3]):
                _bad.append((_sc, _sw, _seen))
check("pull_in() always lands inside, every screen and scaling", _bad, [])

import tempfile
import time
import tkinter as tk
import build_buddy as BB
_real_areas, _real_work, _real_frame = SC.monitor_areas, SC.work_area, SC.frame_size
BB.SETTINGS = os.path.join(tempfile.mkdtemp(), "build_buddy_settings.json")       # never the user's own


def _open(scale, area, settings, frame_wrong=False):
    """Build Buddy's real window, on a pretend screen (area) at this Windows scaling, with these saved settings."""
    with open(BB.SETTINGS, "w", encoding="utf-8") as f:
        json.dump(settings, f)
    SC.work_area = lambda x, y: area
    SC.monitor_areas = lambda root: (area, (area[0], area[1], area[2], area[3] + 48))
    if frame_wrong:                     # as if the frame estimate were badly off: only the measuring can save it
        SC.frame_size = lambda scale=1.0: (0, 0)
    root = tk.Tk()
    root.tk.call("tk", "scaling", scale * 96 / 72)
    app = BB.App(root)
    for _ in range(8):
        root.update()
        time.sleep(0.05)
    app.keep_on_screen()
    for _ in range(8):
        root.update()
        time.sleep(0.05)
    SC.frame_size = _real_frame
    return root, app


def _inside(root, area):
    l, t, r, b = SC.window_rect(root)
    return l >= area[0] and t >= area[1] and r <= area[0] + area[2] and b <= area[1] + area[3]


try:
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    _res = []
    for _scale, _area, _saved, _wrong in (
            (1.25, (0, 0, 1366, 720), "2560x1380+300+-200", False),     # saved on a big screen, opened on a laptop
            (1.5, (0, 0, 1280, 648), "1920x1145+0+0", False),           # saved maximised at 100%
            (1.5, (200, 100, 1500, 900), "2100x1290+-2500+-400", False),  # saved on a screen that's gone
            (1.25, (0, 0, 1600, 852), "", False),                         # first start: the default size
            (1.25, (0, 0, 1366, 720), "2560x1380+300+-200", True)):       # estimates wrong: measured and fixed
        _root, _app = _open(_scale, _area, {"geometry": _saved} if _saved else {}, _wrong)
        _res.append(_inside(_root, _area))
        _root.destroy()
    check("Opens fully on screen, title bar and menu showing: laptop, scaled, lost screen, first start, bad estimate",
          _res, [True] * 5)

    SC.monitor_areas, SC.work_area = _real_areas, _real_work
    _root, _app = _open(1.0, _real_work(100, 100), {"geometry": "900x600+120+80"})
    SC.monitor_areas, SC.work_area = _real_areas, _real_work
    _before = _root.geometry()
    _app.toggle_full_screen()
    for _ in range(6):
        _root.update()
        time.sleep(0.05)
    _mon = SC.monitor_areas(_root)[1]
    _l, _t, _r, _b = SC.window_rect(_root)
    check("F11: full screen, the whole monitor, no title bar",
          (bool(int(_root.attributes("-fullscreen"))), (_l, _t, _r - _l, _b - _t)), (True, _mon))
    _root.focus_force()
    _root.update()
    _root.event_generate("<Escape>", when="tail")
    for _ in range(6):
        _root.update()
        time.sleep(0.05)
    check("Esc: back to the size and place it had", (bool(int(_root.attributes("-fullscreen"))), _root.state(),
                                                      _root.geometry()), (False, "normal", _before))
    _app.toggle_full_screen()
    _app.toggle_full_screen()
    _app.fit_to_screen()
    _root.update()
    check("F11 twice, then Fit to screen: maximised", (bool(int(_root.attributes("-fullscreen"))), _root.state()),
          (False, "zoomed"))
    _app.toggle_full_screen()
    _app.dirty = False
    _app.quit()                                                  # closed while full screen
    _saved = json.load(open(BB.SETTINGS, encoding="utf-8"))
    check("Closed in full screen: remembers it was maximised, not the full-screen size", _saved.get("maximised"), True)
    _root, _app = _open(1.0, _real_work(100, 100), _saved)
    check("...and opens maximised again", _root.state(), "zoomed")
    _root.destroy()
except tk.TclError as _e:
    check(f"Build Buddy's window opens (no screen to test on? {_e})", False, True)
finally:
    SC.monitor_areas, SC.work_area, SC.frame_size = _real_areas, _real_work, _real_frame

# builders' own spreadsheets (2026-12-06): the compendium's real sheets, as pasted cells, .csv and .xlsx files,
# import exactly like the compendium itself
import csv as _csv
import zipfile as _zf
from xml.sax.saxutils import escape as _esc


def _xlsx(path, tabs):
    """A minimal real .xlsx (what Excel or Google Sheets' Download writes, cut down): shared strings, numbers, 2 tabs."""
    strings, idx = [], {}

    def cell(r, c, v):
        ref = ""
        n = c + 1
        while n:
            n, m = divmod(n - 1, 26)
            ref = chr(65 + m) + ref
        ref += str(r + 1)
        v = str(v)
        if re.fullmatch(r"\d+", v):
            return f'<c r="{ref}"><v>{v}.0</v></c>' if int(v) % 2 else f'<c r="{ref}"><v>{v}</v></c>'
        if v not in idx:
            idx[v] = len(strings)
            strings.append(v)
        return f'<c r="{ref}" t="s"><v>{idx[v]}</v></c>'
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with _zf.ZipFile(path, "w") as z:
        sheets = []
        for i, (name, rows) in enumerate(tabs, 1):
            body = "".join(f'<row r="{r + 1}">' + "".join(cell(r, c, v) for c, v in enumerate(row) if str(v) != "")
                           + "</row>" for r, row in enumerate(rows))
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet xmlns="{main}"><sheetData>{body}</sheetData></worksheet>')
            sheets.append(f'<sheet name="{_esc(name)}" sheetId="{i}" r:id="rId{i}"/>')
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets>{"".join(sheets)}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
                       f'<Relationship Id="rId{i}" Type="{rel}/worksheet" Target="worksheets/sheet{i}.xml"/>'
                       for i in range(1, len(tabs) + 1)) + "</Relationships>")
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{main}">' + "".join(
            f"<si><t>{_esc(x)}</t></si>" for x in strings) + "</sst>")


def _same(b1, b2):
    return ([(l["class"], l["increase"], sorted(l["feats"].items())) for l in b1.levels], b1.race) == \
           ([(l["class"], l["increase"], sorted(l["feats"].items())) for l in b2.levels], b2.race)


_tmp = tempfile.mkdtemp()
_diff, _n = [], 0
for _s in COMP["sheets"].values():
    for _t in _s["tabs"]:
        _rows = _t["rows"]
        if not I.level_rows(D, _rows):
            continue
        _n += 1
        _want, _ = I.from_rows(D, _rows, "x")
        _pasted = I.rows_from_text("\r\n".join("\t".join(str(c) for c in r) for r in _rows))
        with open(os.path.join(_tmp, "b.csv"), "w", encoding="utf-8-sig", newline="") as _f:
            _csv.writer(_f).writerows(_rows)
        _xlsx(os.path.join(_tmp, "b.xlsx"), [("Notes", [["About this build"], ["nothing here"]]), (_t["name"], _rows)])
        _xt = I.tabs_from_file(os.path.join(_tmp, "b.xlsx"))
        for _how, _r in (("pasted", _pasted), ("csv", I.tabs_from_file(os.path.join(_tmp, "b.csv"))[0][1]),
                         ("xlsx", _xt[1][1])):
            if not _same(I.from_rows(D, _r, "x")[0], _want):
                _diff.append((_s["title"], _t["name"], _how))
check(f"Every compendium sheet ({_n}) pasted, as .csv and as .xlsx imports the same as from the compendium", _diff, [])
check("...the .xlsx's tabs are read with their names; the notes tab has no levels, the build tab has",
      ([t[0] for t in _xt], I.level_rows(D, _xt[0][1]) == 0, I.level_rows(D, _xt[1][1]) > 0), (["Notes", _t["name"]], True, True))
check("A sheet's name comes from its title cell", I.sheet_title([["", "Barbarian 26 Fighter 4 - Horc"], ["", "1", "Barbarian"]]),
      "Barbarian 26 Fighter 4 - Horc")
_mine = I.rows_from_text("My Weapon Master\n\nLevel\tClass\tFeat\tFeat\tStat\n1\tFighter\tPower Attack\tWeapon Focus: Longsword\n"
                         "2\tFighter\tCleave\n3\tFighter\tDodge\n4\tFighter\t\t\tSTR +1\n")
_mb, _mn = I.from_rows(D, _mine, I.sheet_title(_mine))
check("A typed-up sheet: 4 levels of Fighter, Power Attack and Cleave, +1 Str at 4, named from its title",
      (I.level_rows(D, _mine), _mb.name, [l["class"] for l in _mb.levels[:4]] == [D.class_by_name["Fighter"]["id"]] * 4,
       _mb.levels[3]["increase"], {D.feat_name(f) for l in _mb.levels[:2] for f in l["feats"].values()} >= {"Power Attack", "Cleave"}),
      (4, "My Weapon Master", True, "Str", True))
check("Semicolon .csv (European Excel) reads too", I.rows_from_text("1;Fighter;Dodge\n2;Fighter;Mobility\n")[1], ["2", "Fighter", "Mobility"])
check("Not a sheet: no levels found", I.level_rows(D, I.rows_from_text("hello there\nthis is a shopping list")), 0)
try:
    I.tabs_from_file(os.path.join(_tmp, "b.csv").replace(".csv", ".ods"))
    _odsmsg = None
except ValueError as _e:
    _odsmsg = str(_e)
check("An .ods / .xls file: asks for .xlsx or .csv", "xlsx" in (_odsmsg or ""), True)

# Build Compendium Revamped (Top-Rated builds): starting stats, Gifts, skills as points, Paths, choices
def revamped(title, classes, feats=None, stats=None, skills=(), extra=None, n=30):
    """Rows laid out like a Revamped sheet: level | class | feat | feat | ability, skills as label | points,
    starting stats as name | score (race and Gift included) | 'Gift'."""
    rows = [["", title, "", "", "", "", "", "AB/AC/HP assuming capped +12 in the relevant stats"],
            ["", "", "", "", "", "", "", "(I.E. no aid potions)"],
            ["", "", "Class", "Feats", "", "Attributes", "", "Skillpoints: 100", "", "", "Starting Stats"]]
    stats = list(stats or [])
    skills = list(skills)
    for lv in range(1, n + 1):
        f = (feats or {}).get(lv, ("", ""))
        row = ["", str(lv), classes(lv), f[0], f[1] if len(f) > 1 else "", "", ""]
        sk = skills[lv - 1] if lv <= len(skills) else ("", "")
        st = stats[lv - 1] if lv <= len(stats) else ("", "", "")
        rows.append(row + [sk[0], str(sk[1]), ""] + [st[0], str(st[1]), st[2]])
    rows += [["", ""] + (extra or [])]
    return rows


def rv(rows, name="x", tab="", race="Human"):
    return I.from_rows(D, rows, name, D.race_by_name[race]["id"] if race else None, tab=tab)


_st = [("Strength", 17, "Gift"), ("Dexterity", 8, ""), ("Constitution", 14, ""), ("Intelligence", 14, ""),
       ("Wisdom", 8, ""), ("Charisma", 18, "Gift")]
b, notes = rv(revamped("Paladin (30), Human", lambda lv: "Paladin", stats=_st))
check("Revamped: scores minus 'Gift' marks give the point buy", (b.base["Str"], b.base["Cha"], b.base["Int"]), (15, 16, 14))
check("Revamped: 'Gift' marks become Gifts", sorted(b.gifts), ["Gift of Confidence", "Gift of Might"])
_st2 = [("Strength", 17, ""), ("Dexterity", 8, ""), ("Constitution", 14, ""), ("Intelligence", 14, ""),
        ("Wisdom", 8, ""), ("Charisma", 16, "")]
b, notes = rv(revamped("Paladin (30), Human", lambda lv: "Paladin", stats=_st2))
check("Revamped: an unmarked Gift that makes 30 points is found and noted",
      ("Gift of Might" in b.gifts, b.base["Str"], any("Gift" in x for x in notes)), (True, 15, True))
b, notes = rv(revamped("Paladin (30), Human", lambda lv: "Paladin", stats=_st,
                       skills=[("Discipline", 33), ("Hide", 10), ("Hide/MS", 20), ("", ""), ("Hitpoints: 400", "")]))
check("Revamped: skills are points; cross-class costs 2 a rank; Hide/MS splits the points",
      (b.skills.get("Discipline"), b.skills.get("Hide"), b.skills.get("Move Silently")), (33, 10, 5))
check("Revamped: the sheet's HP goes in the notes", "HP 400" in b.notes, True)
b, notes = rv(revamped("Cleric (30), Human", lambda lv: "Cleric", stats=_st), tab="Warpriest")
check("Revamped: the Cleric Path (at Cleric 3) comes from the tab name ('Warpriest')", D.feat_name(b.levels[2]["feats"].get("bonus")),
      "Path of the Warpriest")
b, notes = rv(revamped("Fighter (6), Paladin or Blackguard (24), Human",
                       lambda lv: "Fighter" if lv <= 6 else "Pal or BG",
                       feats={2: ("", "WF: 1h Edge or Conc")}, stats=_st))
check("Revamped: 'Pal or BG' puts in Paladin and notes the choice",
      (D.classes[b.levels[6]["class"]]["name"], any("player's choice" in x and "Pal or BG" in x for x in notes)),
      ("Paladin", True))
check("Revamped: 'WF: 1h Edge or Conc' puts in the first choice",
      D.feat_name(b.levels[1]["feats"].get("fighter") or b.levels[1]["feats"].get("bonus") or 0),
      "Weapon Focus (One-Handed Edged)")
b, notes = rv(revamped("Warlock (30), Human", lambda lv: "Warlock", feats={6: ("Pact II", "")}, stats=_st), name="Abyssal Blaster")
check("Revamped: 'Pact II' is the build's own Pact (from its name)",
      any(D.feat_name(f) == "Greater Pact (Abyssal)" for f in b.levels[5]["feats"].values()), True)
b, notes = rv(revamped("Monk (30), Human", lambda lv: "Monk", feats={25: ("", "Ki Strike 4"), 3: ("Dodge (Mandatory)*", "")},
                       stats=_st))
check("Revamped: 'Ki Strike 4' and 'Dodge (Mandatory)*' read",
      (D.feat_name(b.levels[24]["feats"].get("bonus") or b.levels[24]["feats"].get("monk") or 0),
       [D.feat_name(f) for f in b.levels[2]["feats"].values()]), ("Improved Ki Strike +4", ["Dodge"]))
b, notes = rv(revamped("Paladin (30)", lambda lv: "Paladin", stats=_st), race=None)
check("Revamped: no race on the sheet puts in Human, with a note",
      (D.races[b.race]["name"], any("Human" in x for x in notes)), ("Human", True))
check("Revamped: the title skips a stray '\"\" |' and the AB/AC/HP note",
      I.sheet_title([["", '"" | Paladin (27), Bard (3), Human', "AB/AC/HP assuming"]], ""), "Paladin (27), Bard (3), Human")

# Sorcerer / Favored Soul cast level 1 spells from class level 1 (wiki class tables), so Spell Focus can come at 1
_sb = R.Build()
_sb.race = D.race_by_name["Human"]["id"]
_sb.base.update({"Cha": 16})
_sb.levels[0]["class"] = D.class_by_name["Sorcerer"]["id"]
_sb.levels[0]["feats"]["general"] = D.feat_by_name["Spell Focus (Evocation)"]["id"]
check("Sorcerer 1 can take Spell Focus", [x.text for x in R.Planner(D, _sb).problems() if x.level == 1 and x.kind == "error"], [])

# the two build compendiums, saved in data/builds
import compendiums as CMP
check("Top-Rated builds are saved (100+ builds)", len(CMP.load("top")) >= 100, True)
check("Other builds are saved (60+ builds)", len(CMP.load("other")) >= 60, True)
import zipfile as _zf
_dx = os.path.join(_tmp, "dir.xlsx")
with _zf.ZipFile(_dx, "w") as _z:
    _z.writestr("xl/worksheets/sheet1.xml", '<f>HYPERLINK(&quot;https://docs.google.com/spreadsheets/d/ABC123/edit#gid=0&quot;,'
                                           '&quot;Paladins&quot;)</f><f>HYPERLINK(&quot;https://docs.google.com/spreadsheets/d/'
                                           + CMP.TOP_DIRECTORY + '/edit&quot;,&quot;Home&quot;)</f>')
check("The build directory's class links are read (not its own link)", CMP._directory_links(_dx), [("Paladins", "ABC123")])

# Top-Rated sheets with wrong starting stats, corrected (the user's PGCC point buys, 2026-12-16)
_top = {"  ·  ".join(CMP.split_label(l)): rows for l, rows, k in CMP.load("top")}
def _topb(label):
    return I.from_rows(D, _top[label], I.sheet_title(_top[label], ""), tab=CMP.split_label(label)[1])[0]
for _l, _want in (("Dragon Disciples  ·  WM", {"Str": 17, "Dex": 13, "Con": 12, "Int": 13, "Wis": 8, "Cha": 11}),
                  ("Liberators  ·  WM", {"Str": 16, "Dex": 13, "Con": 12, "Int": 13, "Wis": 8, "Cha": 14}),
                  ("Spellswords  ·  Str Marauder", {"Str": 16, "Dex": 8, "Con": 16, "Int": 16, "Wis": 8, "Cha": 8}),
                  ("Rangers  ·  WM", {"Str": 17, "Dex": 13, "Con": 14, "Int": 14, "Wis": 8, "Cha": 8}),
                  ("Palemasters  ·  Warlock EDR", {"Str": 9, "Dex": 8, "Con": 18, "Int": 8, "Wis": 8, "Cha": 17}),
                  ("Warlocks  ·  Dex HBlow", {"Str": 16, "Dex": 16, "Con": 12, "Int": 8, "Wis": 8, "Cha": 14})):
    check(f"Top-Rated {_l}: starting stats make a 30-point buy", _topb(_l).base, _want)
_b = _topb("Palemasters  ·  Warlock EDR")
check("Top-Rated Warlock EDR: an Orog with the Pact Bloodline, scores as on the sheet (its builder, 2026-12-26)",
      (_b.overrides.get("bloodline"), R.Planner(D, _b).start_abilities(), errors(R.Planner(D, _b))),
      ("Pact", {"Str": 9, "Dex": 8, "Con": 20, "Int": 8, "Wis": 4, "Cha": 21}, []))
check("Top-Rated Dex HBlow: the Charisma Gift the sheet forgot", _topb("Warlocks  ·  Dex HBlow").gifts, ["Gift of Confidence"])
check("No builder's own text ('Honest Assessment') in imported notes",
      sum("From the sheet" in _topb(l).notes for l in _top), 0)

def _picks(b, name):
    return [i + 1 for i, lv in enumerate(b.levels) for f in lv["feats"].values() if D.feat_name(f) == name]
check("Doubled-up builds are listed once", (len(_top), "Weapon Masters  ·  16 Sin" in _top,
      any("WM 16 Sin  (also in Weapon Masters)" in l for l, r, k in CMP.load("top"))), (len(_top), False, True))
_b = _topb("Bards  ·  LM Dirge")
check("'Epic Command' twice: two different command Secrets",
      (_picks(_b, "Secret Knowledge of Warding"), _picks(_b, "Secret Knowledge of Summoning")), ([16], [27]))
_b = _topb("Loremasters  ·  Wizard")
check("'Health Trick', 'Dodge Trick', 'Scry Secret' are Loremaster Secrets",
      (_picks(_b, "Secret Knowledge of Health"), _picks(_b, "Secret Knowledge of Dodge Trick"),
       _picks(_b, "Secret Knowledge of Divination")), ([19], [18], [20]))
check("'Bladesong Style' is the Bladesinger Path", _picks(_topb("Spellswords  ·  Bladesinger"), "Path of the Bladesinger"), [12])
check("'Disruptive Shot' is Disrupting Shot", _picks(_topb("Rangers  ·  Deep Archer (Old)"), "Disrupting Shot"), [10])
# the sheets' slips, mended (the user, 2026-12-16)
_b = _topb("Liberators  ·  PDK")          # the copy the builder hasn't mended yet (2026-12-26)
check("Liberator: Divine Shield moved after Liberator 3's Turn Undead", (_picks(_b, "Divine Shield"), _picks(_b, "Improved Expertise")), ([18], [12]))
_b = _topb("Loremasters  ·  Swash")
check("Swashbuckler: Epic Dodge moved after Swashbuckler 26's Improved Evasion", (_picks(_b, "Epic Dodge"), errors(R.Planner(D, _b))), ([30], []))
_b = _topb("Assassins  ·  WM 5 Sin")
check("Epic Weapon Specialization swapped to after Epic Weapon Focus",
      (_picks(_b, "Epic Weapon Focus (One-Handed Edged)"), _picks(_b, "Epic Weapon Specialization (One-Handed Edged)")), ([24], [27]))
_b = _topb("Rogues  ·  1h WM")
check("Weapon Master's Intimidate 4, left off the sheet, is added", _b.skills.get("Intimidate"), 4)
_b = _topb("Shadowdancers  ·  1h WM")
check("Shadowdancer's Hide 10 / Move Silently 8 / Tumble 5 are added",
      (_b.skills.get("Hide", 0) >= 10, _b.skills.get("Move Silently", 0) >= 8, _b.skills.get("Tumble", 0) >= 5), (True, True, True))
_b = _topb("Spellswords  ·  Bladesinger")
check("A feat picked again that the build already has is dropped", _picks(_b, "Dodge").count(15), 0)

_b = _topb("Barbarians  ·  Str")
check("Barbarian Str: Half-Orc, Str 21 / Con 20 with Gifts, as its builder mended it (2026-12-26)",
      (D.races[_b.race]["name"], _b.base["Str"], _b.base["Con"], _b.base["Dex"], sorted(_b.gifts), errors(R.Planner(D, _b))),
      ("Half-Orc", 17, 18, 9, ["Gift of Endurance", "Gift of Hardiness", "Gift of Might"], []))
_b = _topb("Barbarians  ·  Con")
check("Barbarian Con: a choice of races, read as the Half-Orc whose stats make 30 points",
      (D.races[_b.race]["name"], sum(R.POINT_COST[v] for v in _b.base.values()), errors(R.Planner(D, _b))), ("Half-Orc", 30, []))
# a sheet its builder has mended is read as it is: our old fixes used to swap his feats back (the live sheets, 2026-12-26)
def _live(label, cells):
    rows = [list(r) for r in _top[label]]
    for r in rows:
        for (lv, c), v in cells.items():
            if len(r) > c and str(r[1]).strip() == str(lv):
                r[c] = v
    return I.from_rows(D, rows, I.sheet_title(rows, ""), tab=CMP.split_label(label)[1])
_b, _n = _live("Druid  ·  Human", {(21, 3): "EDR I", (24, 3): "EDR II", (27, 3): "EDR III", (30, 3): "Elemental Meteor"})
check("A mended Druid sheet: Elemental Meteor stays at 30, no fix and no note",
      (_picks(_b, "Elemental Meteor"), errors(R.Planner(D, _b)), any("Great Wisdom" in x for x in _n)), ([30], [], False))
_b, _n = _live("Spellswords  ·  SD Abj Champ", {(1, 4): "SF Abj", (3, 3): "WF: 1h Edge", (6, 3): "Heavy Armor Prof"})
check("A mended Spellsword sheet: Weapon Focus stays at 3",
      (_picks(_b, "Weapon Focus (One-Handed Edged)"), errors(R.Planner(D, _b)), any("builder's fix" in x for x in _n)), ([3], [], False))
_b, _n = _live("Druid  ·  Human", {(21, 3): "Elemental Meteor", (24, 3): "EDR I", (27, 3): "EDR II", (30, 3): "EDR III"})
check("The old Druid sheet: Elemental Meteor swapped with Great Wisdom", (_picks(_b, "Elemental Meteor"), errors(R.Planner(D, _b))), ([29], []))
_b = _topb("Weapon Masters  ·  2h Rogue")          # the copy the builder hasn't mended yet (2026-12-26)
check("Rogue 2h WM: '1h Edge' read as Two-Handed", (_picks(_b, "Weapon Focus (One-Handed Edged)"), errors(R.Planner(D, _b))), ([], []))
_b = _topb("Liberators  ·  Dex Swash")
check("Liberator Dex Swash: Epic Weapon Focus moved to 21", (_picks(_b, "Epic Weapon Focus (One-Handed Edged)"), errors(R.Planner(D, _b))), ([21], []))
_b = _topb("Divine Champions  ·  Harb WM")
check("Harbinger: Divine Patronage at 6, Crimson Count moved to Harbinger 5",
      (_picks(_b, "Divine Patronage"), _picks(_b, "Dark Focus: Crimson Count(es)"), errors(R.Planner(D, _b))), ([6], [5], []))
_b = _topb("Warlocks  ·  Blaster")
check("'Pact I / II / III' with no Pact named: a Pact of choice, with its Greater and Epic Pact",
      (_picks(_b, "Pact (Abyssal)"), _picks(_b, "Greater Pact (Abyssal)"), _picks(_b, "Epic Pact (Abyssal)")), ([1], [10], [20]))
_b = _topb("Warlocks  ·  Fiend Summoner")
check("'Infernal/Abyssal II': the first Pact, its tiers in order",
      (_picks(_b, "Pact (Infernal)"), _picks(_b, "Greater Pact (Infernal)"), _picks(_b, "Epic Pact (Infernal)")), ([1], [10], [20]))
check("Old Monk / old Ranger builds are marked out of date",
      sorted({CMP.outdated(l) for l, r, k in CMP.load("top") if CMP.outdated(l)}),
      ["out of date: made before the Ranger update", "out of date: the old Monk class"])
check("An out-of-date mark doesn't spoil the label", CMP.split_label("Rangers  ·  WM (Old)  [out of date: x]"), ("Rangers", "WM (Old)"))

# the user's answers, 2026-12-16 (round 3)
_b = _topb("Assassins  ·  Rogue 16 Sin")
check("PGCC: Ambidexterity is a Fighter bonus feat (Rogue 3 / Fighter 2)", errors(R.Planner(D, _b)), [])
check("Shaman 18 casts 9th level spells (wiki Shaman table)", CA.SPELL_LEVEL["Shaman"](18), 9)
check("Shadowdancers · 2h WM and Weapon Masters · 2h SD are one build again (mended, 2026-12-26)",
      any(l == "Shadowdancers  ·  2h WM  (also in Weapon Masters)" for l, r, k in CMP.load("top")), True)
for _l in ("Clerics  ·  Str Warpriest", "Clerics  ·  Ranged Seeker", "Bards  ·  Pure SotH", "Palemasters  ·  Wiz Monk",
           "Earthkin Defenders  ·  WM", "Sorcerers  ·  SD BG", "Clerics  ·  Str TWF Seeker", "Shamans  ·  Barb Melee",
           "Rogues  ·  Vig", "Spellswords  ·  SD Abj Champ"):
    check(f"{_l}: no errors after the fixes", errors(R.Planner(D, _topb(_l))), [])
_b = _topb("Warlocks  ·  Fiend Summoner")
# the Epic Pact gives Greater Eldritch Summon to who has Eldritch Summon (its text; three sheets skip it and take Epic at 28)
check("Fiend Summoner keeps its Agonizing Blast at 24, as its builder wrote it", _picks(_b, "Agonizing Blast"), [24])
check("Fiend Summoner: Greater Eldritch Summon is free, Epic at 28", (_picks(_b, "Greater Eldritch Summon"),
      _picks(_b, "Epic Eldritch Summon"), _fid("Greater Eldritch Summon") in R.Planner(D, _b).owned_at(20),
      [e for e in errors(R.Planner(D, _b)) if not e.startswith("Skills")]), ([], [28], True, []))
check("Rogue Vig: Weapon Focus moved off level 1 (BAB 0)", 1 in _picks(_topb("Rogues  ·  Vig"), "Weapon Focus (One-Handed Edged)"), False)

for _l in ("Sorcerers  ·  SD BG", "Wizards  ·  SD"):
    _b = _topb(_l)
    check(f"{_l}: the Shadow Mage path opens Shadowdancer (wiki Shadowdancer page), the sheet's feats kept",
          (_b.overrides.get("arcane_path"), bool(_picks(_b, "Empower Spell")), errors(R.Planner(D, _b))), ("Shadow Mage", True, []))

_b = _topb("Sorcerers  ·  Normal Sorc")
_b.levels[27]["feats"]["bonus"] = D.feat_by_name["Ranger Path: Marksman"]["id"]
check("Sorcerers · Normal Sorc isn't out of date: it only needs a Ranger Path at 28 (its builder, 2026-12-26)",
      (any(CMP.outdated(l) and "Normal Sorc" in l for l, r, k in CMP.load("top")),
       "Ranger 2 now picks a Ranger Path" in _b.notes, errors(R.Planner(D, _b))), (False, True, []))
check("Shadowdancers · 2h WM: mended by its builder, so no note that it doesn't work",
      "doesn't work as written" in _topb("Shadowdancers  ·  2h WM").notes, False)
_b, _n = _live("Spellswords  ·  SD Abj Champ", {(1, 4): "WF: 1h Edge", (3, 3): "Heavy Armor Prof", (6, 3): "SF Abj"})
check("The old Spellswords · SD Abj Champ sheet: its builder's fix, Spell Focus: Abjuration at 1 and Weapon Focus at 6 (2026-12-26)",
      ([_picks(_b, n) for n in ("Spell Focus (Abjuration)", "Armor Proficiency (heavy)", "Weapon Focus (One-Handed Edged)",
                                "Greater Spell Focus (Abjuration)")], errors(R.Planner(D, _b))), ([[1], [3], [6], [9]], []))
_b = _topb("Wizards  ·  PM Monk")          # the copy the builder hasn't mended yet
_p = R.Planner(D, _b)
check("Wizards · PM Monk: its builder's fix, 9th level spells at 23 with the last Wizard level at 21 (2026-12-26)",
      ([D.classes[_b.levels[i - 1]["class"]]["name"] for i in (20, 21, 22, 26, 29, 30)],
       [_picks(_b, n) for n in ("Epic Spell Focus (Transmutation)", "Epic Spell: Epic Mage Armor", "Great Intelligence", "Armor Skin")],
       _p.abilities(30)["Int"] % 2, errors(_p)),
      (["Wizard", "Wizard", "Pale Master", "Pale Master", "Monk", "Pale Master"], [[24], [30], [], [21]], 0, []))
_b = _topb("Earthkin Defenders  ·  WM")
check("Earthkin Defenders · WM: its builder's fix, with Earthkin Defender's free Dodge at 8 (2026-12-26)",
      ([_picks(_b, n) for n in ("Blind-Fight", "Knockdown", "Improved Expertise", "Mobility", "Improved Critical (One-Handed Edged)",
                                "Dodge")], errors(R.Planner(D, _b))), ([[1], [3], [6], [9], [18], []], []))
_b = _topb("Shadowdancers  ·  2h WM")
check("Shadowdancers · 2h WM works with Weapon Master at 13 to 18, Epic Shadowlord at 27",
      ([D.classes[_b.levels[i]["class"]]["name"] for i in (11, 12, 17, 18)], errors(R.Planner(D, _b)),
       [i + 1 for i, lv in enumerate(_b.levels) if "Epic Shadowlord" in [D.feat_name(f) for f in lv["feats"].values()]]),
      (["Shadowdancer", "Weapon Master", "Weapon Master", "Shadowdancer"], [], [27]))

import json as _json
_clean = [v for v in _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "builds",
          "top_rated_notes.json"), encoding="utf-8"))["notes"].values() if v]
_bad = re.compile(r"\b(fuck\w*|shit\w*|piss|ass|cuck\w*|retard\w*|cancer\w*|pussy|cock\w*|waifu\w*|bullshit|af|idk|lowkey)\b", re.I)
check("builder's notes: no swearing or slang left", [v[:40] for v in _clean if _bad.search(v)], [])
check("builder's notes: no digs at Arelith's team ('nerf this')", [v[:40] for v in _clean if re.search(r"nerf this|devs?\b", v, re.I)], [])
_b = _topb("Palemasters  ·  Harb WM")
check("builder's notes: the cleaned note is shown with the build", "The builder's notes:\nIn my opinion, this is the strongest melee build" in _b.notes, True)
check("builder's notes: a rewritten note isn't shown", I.builder_notes([["This is a brand new note the builder wrote later, not cleaned up yet at all."]]), [])
_long = next(k for k, v in _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "builds",
             "top_rated_notes.json"), encoding="utf-8"))["notes"].items() if v)
check("builder's notes: a saved pointer brings its clean note back", len(I.builder_notes([[f"[builder's note {_long}]"]])), 1)
check("builder's notes: the saved sheets hold no swearing", len(re.findall(r"fuck|shit|bitch|cunt", open(os.path.join(os.path.dirname(
      os.path.abspath(__file__)), "data", "builds", "top_rated_compendium.json"), encoding="utf-8").read(), re.I)), 0)
check("builder's notes: swearing in a newly downloaded sheet is starred out", I.without_raw_notes([["Bull" + "shit build", 5]]), [["*** build", 5]])

# the problem list for a new build (user, 2026-12-27)
_b = R.Build()
check("an empty build: no legal fix to look for", R.fix_may_help(R.Planner(D, _b).problems()), False)
for _lv in _b.levels:
    _lv["class"] = D.class_by_name["Fighter"]["id"] if hasattr(D, "class_by_name") else 4
_all = R.Planner(D, _b).problems(); _short = R.problem_list(_all)
check("a new Fighter 30: what's left to pick is one line each",
      ([x.text for x in _short if "still to pick" in x.text], len(_all) > 30, len(_short) < 6, _short[0].text),
      (["27 feats still to pick: levels 1, 2, 3, 4, 6, 8...", "7 ability increases still to pick: levels 4, 8, 12, 16, 20, 24..."], True, True, "Pick a race."))
check("'Pick a race' is put right on Character", R.FIX_AT.get(_short[0].where), "character")


# races and Gifts (the user, 2026-12-18)
check("no plain Dwarf / Elf / Gnome / Halfling to pick, their subraces yes",
      ([n for n in ("Dwarf", "Elf", "Gnome", "Halfling") if n in D.playable_race_names], "Shield Dwarf" in D.playable_race_names), ([], True))
_b = R.Build(); _b.race = D.race_by_name["Elf"]["id"]
check("a build with a plain Elf: pick a subrace", any("no plain Elf" in x.text for x in R.Planner(D, _b).problems()), True)
_b = _topb("Warlocks  ·  Undying Blaster")
check("a sheet saying Halfling imports as a Lightfoot Halfling, with a note",
      (D.races[_b.race]["name"], any("sheet says Halfling" in n for n in _b.notes.split("\n"))), ("Lightfoot Halfling", True))
_rows = [["Strength", "15"], ["Dexterity", "8"], ["Constitution", "12"], ["Intelligence", "20"], ["Wisdom", "8"], ["Charisma", "8"]]
check("a sheet saying Elf whose stats add up with +2 Int -2 Con is a Sun Elf", I._plain_race_pick(D, _rows, "Elf"), ("Sun Elf", ["Sun Elf"]))
check("a sheet saying Elf with no stats: Moon Elf", I._plain_race_pick(D, [["Elf"]], "Elf"), ("Moon Elf", []))
for _r in ("Grodd Goblin", "Snow Goblin"):
    _b = R.Build(); _b.race = D.race_by_name[_r]["id"]
    check(f"PGCC 2026-12-18: {_r} takes 2 Major + 1 Minor Gifts", R.Planner(D, _b).gift_allowance(), (2, 1))
_b = R.Build(); _b.race = D.race_by_name["Firbolg"]["id"]; _b.overrides["bloodline"] = "Moon-Seer"; _b.gifts = ["Gift of the Gab"]
check("PGCC 2026-12-18: a Moon-Seer Firbolg still takes its 1 Minor Gift", [x.text for x in R.Planner(D, _b).problems() if "Gift" in x.text], [])
_b = R.Build(); _b.race = D.race_by_name["Fire Half-Giant"]["id"]; _b.overrides["bloodline"] = "Priest"; _b.gifts = ["Gift of the Gab"]
check("PGCC 2026-12-18: a Priest Fire Half-Giant takes 1 Minor Gift", (R.Planner(D, _b).gift_allowance(), [x.text for x in R.Planner(D, _b).problems() if "Gift" in x.text]), ((0, 1), []))
# user, PGCC 2026-12-24: an Orog can take only 1 Major Gift; the boxes used to offer a second
_b = R.Build(); _b.race = D.race_by_name["Orog"]["id"]
_go = lambda *g: [setattr(_b, "gifts", list(g)), [len([x for x in R.Planner(D, _b).gifts_open(i) if x in _maj]) > 0 for i in range(3)],
                  [len(R.Planner(D, _b).gifts_open(i)) > 0 for i in range(3)]][1:]
_maj = {g["name"] for g in D.gifts["gifts"] if g.get("major")}
check("Gift boxes, Orog: nothing picked, 1 Major, 1 Major + 1 Minor, 2 Minor ([Major offered], [anything offered] per box)",
      [_go(), _go("Gift of Might"), _go("Gift of Might", "Gift of the Gab"), _go("Gift of Hiding", "Gift of the Gab")],
      [[[True] * 3, [True] * 3], [[True, False, False], [True] * 3], [[True, False, False], [True, True, False]],
       [[True, True, False], [True, True, False]]])
_b.gifts = ["Gift of Might", "Gift of Endurance"]
check("...a second Major (an old save, a change of race) is said beside the boxes", R.Planner(D, _b).gift_warning(),
      "Too many Major Gifts: this race takes 1 Major and 1 Minor.")
check("the Bloodlines aren't in the Gift list", [g["name"] for g in D.gifts["gifts"] if g["name"].startswith("Bloodline")], [])
_b = R.Build.from_json({"race": D.race_by_name["Firbolg"]["id"], "gifts": ["Bloodline of the Moon Seer", "Gift of the Gab"]})
check("an old build's Bloodline Gift becomes its Bloodline", (_b.gifts, R.Planner(D, _b).bloodline_name()), (["Gift of the Gab"], "Moon-Seer"))

# award subraces on a base race (wiki race pages; Aasimar / Tiefling heritages from the PGCC, the user 2026-12-18)
def _tmpl(base, name, heritage=None, al="TN", cls="Fighter"):
    b = R.Build()
    b.race, b.alignment = D.race_by_name[base]["id"], al
    b.overrides["template"] = name
    if heritage:
        b.overrides["heritage"] = heritage
    b.levels = [{"class": D.class_by_name[cls]["id"], "increase": None, "feats": {}} for _ in range(30)]
    return b
_p = R.Planner(D, _tmpl("Human", "Aasimar", "Archon", "LG"))
check("Aasimar Archon (Human): its label, 2 Major + 1 Minor, +2 Listen from its Skill Affinity",
      (_p.race_label(), _p.gift_allowance(), dict(N.Numbers(_p, 30).skill("Listen")[1]).get("Skill Affinity (Listen)")),
      ("Aasimar (Human, Archon Heritage)", (2, 1), 2))
check("an Archon Aasimar can't be Chaotic", any("Archon Heritage can't be Chaotic" in x.text
      for x in R.Planner(D, _tmpl("Human", "Aasimar", "Archon", "CG")).problems()), True)
_p = R.Planner(D, _tmpl("Human", "Aasimar", "Eladrin", "CG"))
check("PGCC 2026-12-22: Eladrin Aasimar has Skill Affinity (Perform) +2, nothing left unchecked; Blur wasn't found",
      (dict(N.Numbers(_p, 30).skill("Perform")[1]).get("Skill Affinity (Perform)"),
       [x.text for x in _p.problems() if "not checked in game" in x.text],
       any("couldn't be found in the PGCC" in x for it in N.Geared(_p, 30).race_items() for x in it.notes)),
      (2, [], True))
_p = R.Planner(D, _tmpl("Human", "Tiefling", "Infernal", "LE"))
check("PGCC 2026-12-22: Infernal Tiefling confirmed, nothing left unchecked; Command wasn't found",
      ([x.text for x in _p.problems() if "not checked in game" in x.text],
       any("couldn't be found in the PGCC" in x for it in N.Geared(_p, 30).race_items() for x in it.notes)), ([], True))
_p = R.Planner(D, _tmpl("Human", "Tiefling", "Rakshasa", "LE"))
check("PGCC 2026-12-22: Rakshasa-heritage Tiefling: Skill Affinity (Bluff) +2, SR 12, nothing left unchecked; its powers not found",
      (dict(N.Numbers(_p, 30).skill("Bluff")[1]).get("Skill Affinity (Bluff)"), N.Geared(_p, 30).race_items()[0].sr,
       [x.text for x in _p.problems() if "not checked in game" in x.text],
       any("couldn't be found in the PGCC" in x for it in N.Geared(_p, 30).race_items() for x in it.notes)), (2, 12, [], True))
_p = R.Planner(D, _tmpl("Sun Elf", "Fey'ri", al="LN"))
check("PGCC 2026-12-22: Fey'ri: Cha +2, Greater Skill Affinity (Bluff) +4, Fire / Cold / Electrical immunity (not Acid)",
      (_p.abilities(1)["Cha"] - _p.b.base.get("Cha", 8), dict(N.Numbers(_p, 30).skill("Bluff")[1]).get("Greater Skill Affinity (Bluff)"),
       sorted(N.Geared(_p, 30).race_items()[0].immunities)), (2, 4, ["Cold 15%", "Electrical 15%", "Fire 15%"]))
check("an Aasimar with no Heritage: pick one", any("pick a Heritage" in x.text for x in R.Planner(D, _tmpl("Human", "Aasimar")).problems()), True)
_g = N.Geared(R.Planner(D, _tmpl("Moon Elf", "Tiefling", "Abyssal", "CE")), 30)
check("Abyssal Tiefling: 10% electrical immunity, 5/- acid, cold, electrical and fire (PGCC)",
      (_g.race_items()[0].immunities, _g.race_items()[0].resist), (["Electrical 10%"], ["Acid 5/-", "Cold 5/-", "Electrical 5/-", "Fire 5/-"]))
_p = R.Planner(D, _tmpl("Moon Elf", "Rakshasa", al="CE"))
check("PGCC: Rakshasa (Moon Elf): Dex +2 on the Moon Elf's +2, Cha +2, 0 Major + 1 Minor, must be Lawful Evil, +8 Bluff (Expert Skill Affinity)",
      (_p.race_abilities()["Dex"], _p.race_abilities()["Cha"], _p.gift_allowance(), any("must be Lawful Evil" in x.text for x in _p.problems()),
       dict(N.Numbers(_p, 30).skill("Bluff")[1]).get("Expert Skill Affinity (Bluff)")), (4, 2, (0, 1), True, 8))
check("PGCC: a Human can't be a Rakshasa", any("can't be made from a Human" in x.text for x in R.Planner(D, _tmpl("Human", "Rakshasa", al="LE")).problems()), True)
_v = _tmpl("Wood Elf", "Vampire", al="NE")
check("Vampire, fully fed (wiki Vampire page; PGCC 2026-12-22 fed at 30: Con +4, regeneration 6): at 1 / 10 / 20 / 30",
      [(lambda it: (it.abilities, it.regen, [x for x in it.notes if x.startswith("Movement")]))(
          N.Geared(R.Planner(D, _v), lv).race_items()[0]) for lv in (1, 10, 20, 30)],
      [({"Str": 1, "Dex": 1}, 1, []), ({"Str": 1, "Dex": 1, "Con": 2}, 3, ["Movement speed +5%"]),
       ({"Str": 2, "Dex": 2, "Con": 2}, 5, ["Movement speed +10%"]), ({"Str": 2, "Dex": 2, "Con": 4}, 6, ["Movement speed +15%"])])
check("...the notes say it's for a well-fed Vampire and what starving does",
      any("well-fed" in x and "30% miss chance" in x for x in N.Geared(R.Planner(D, _v), 30).race_items()[0].notes), True)
check("wiki Vampire page: a Vampire must be evil (PGCC: a True Neutral Human wasn't offered it)",
      [any(x.kind == "error" and x.where == "alignment" for x in R.Planner(D, _tmpl("Human", "Vampire", al=a)).problems())
       for a in ("TN", "NE")], [True, False])
_p = R.Planner(D, _tmpl("Duergar", "Durzagon", al="NE"))
check("PGCC 2026-12-18: a Durzagon is a Duergar with Str -2 Cha +4, and 1 Major + 1 Minor Gift",
      (_p.race_abilities()["Str"], _p.race_abilities()["Cha"], _p.gift_allowance()), (0, 0, (1, 1)))
check("PGCC 2026-12-22: a Neutral Evil Human can be a Vampire (a True Neutral one wasn't offered it)",
      any("can't be made from a Human" in x.text for x in R.Planner(D, _tmpl("Human", "Vampire", al="NE")).problems()), False)
check("Fey'ri is made from a Sun Elf only", any("can't be made from a Moon Elf" in x.text
      for x in R.Planner(D, _tmpl("Moon Elf", "Fey'ri", al="CE")).problems()), True)
# What a normal race gives beyond its abilities and feats (wiki Category:Race, read 2026-12-24; data/wiki/race_traits.json)
def _raced(name, cls="Fighter", level=30, al="NE", blood=None):
    b = R.Build()
    b.race, b.alignment = D.race_by_name[name]["id"], al
    if blood:
        b.overrides["bloodline"] = blood
    b.levels = [{"class": D.class_by_name[cls]["id"], "increase": None, "feats": {}} for _ in range(30)]
    return N.Geared(R.Planner(D, b), level)


check("race_traits.json only names real races, Bloodlines, feats, classes and skills",
      [k for k, v in D.race_traits.items() if k not in D.playable_race_names or
       any(x not in D.feat_by_name for t in [v] + list(v.get("bloodlines", {}).values()) for x in t.get("feats", [])) or
       set(v.get("bloodlines", {})) - set(R.RACE_BLOODLINES.get(k, {})) or set(v.get("no_class", [])) - set(D.class_by_name) or
       set(v.get("skills", {})) - set(D.skill_by_name)], [])
check("wiki: Drow, Svirfneblin and Gith have spell resistance 11 + level, up to 26",
      [_raced(r, level=lv).spell_resistance()[0] for r in ("Drow", "Svirfneblin", "Gith") for lv in (1, 15, 30)], [12, 26, 26] * 3)
check("wiki: Derro, Fey and Green Hag SR 16, Imp 10, a Human none",
      [_raced(r).spell_resistance()[0] for r in ("Derro", "Fey", "Green Hag", "Imp", "Human")], [16, 16, 16, 10, 0])
check("wiki: Ogre and Troglodyte +2 AC (an Orog has none)",
      [dict(_raced(r).ac()[1]).get(f"{r} (tough hide)") for r in ("Ogre", "Troglodyte", "Orog")], [2, 2, None])
check("wiki: Half-Orc 5% physical immunity; Fire Half-Giant 50% Fire, 20/- and weak to Cold",
      (_raced("Half-Orc").immunity_totals(), _raced("Fire Half-Giant").immunity_totals()["Fire"],
       [x for x in _raced("Fire Half-Giant").other_lines() if "20/-" in x or "Vulnerable" in x]),
      ({"Bludgeoning": 5, "Piercing": 5, "Slashing": 5}, 50,
       ["Damage resistance Fire 20/- (Fire Half-Giant)", "Vulnerable: Cold 25% (Fire Half-Giant)"]))
check("Firbolg Fast Healing (game text): regeneration 1, 2 at level 15, 3 at 30; Imp 2 (wiki)",
      [_raced("Firbolg", level=lv).race_items()[0].regen for lv in (1, 14, 15, 30)] + [_raced("Imp").race_items()[0].regen], [1, 1, 2, 3, 2])
check("wiki: Githyanki and Githzerai get their own feats",
      [sorted(f for f in ("Improved Combat Casting", "Still Mind (Githzerai)", "Skill Affinity (Intimidate)",
                          "Skill Affinity (Concentration)") if _raced("Gith", blood=x).has(f)) for x in ("Githyanki", "Githzerai")],
      [["Improved Combat Casting", "Skill Affinity (Intimidate)"], ["Skill Affinity (Concentration)", "Still Mind (Githzerai)"]])
check("wiki: Green Hag +4 Bluff and Leadership",
      (dict(_raced("Green Hag").skill("Bluff")[1]).get("Green Hag"),
       dict(_raced("Green Hag").skill("Leadership")[1]).get("Green Hag")), (4, 4))
check("wiki: a Shadovar can't be a Druid (a Wizard is fine)",
      [any("Shadovar can't be a Druid" in x.text for x in _raced("Shadovar", c).p.problems()) for c in ("Druid", "Wizard")], [True, False])
_ad = _raced("Arctic Dwarf", "Cleric").p
_ad.b.deity = "Moradin"
check("...as a warning, not an error: the PGCC allows it (user, 2026-12-26)",
      [x.kind for x in R.Planner(D, _ad.b).problems() if "Arctic Dwarf with a divine" in x.text], ["warning"])
check("wiki: an Arctic Dwarf Cleric can't follow the dwarven gods (a Fighter can)",
      (any("Arctic Dwarf with a divine" in x.text for x in R.Planner(D, _ad.b).problems()),
       (lambda b: (setattr(b, "deity", "Moradin"), any("Arctic Dwarf with a divine" in x.text for x in R.Planner(D, b).problems()))[1])(
           _raced("Arctic Dwarf").p.b)), (True, False))
check("the award a race needs: Imp Greater, Durzagon Greater, Half-Orc none",
      (_raced("Imp").p.race_award(), R.Planner(D, _tmpl("Duergar", "Durzagon", al="NE")).race_award(), _raced("Half-Orc").p.race_award()),
      ("Greater Award (400,000 points)", "Greater Award", None))


def _thrown(race, base):
    n = _raced(race)
    n.p.b.gear = {"Main hand": {"name": "Test", "base": base, "text": ""}}
    return dict(N.Geared(n.p, 30).weapon_attack("Main hand")["parts"]).get("Good Aim")


check("a halfling's Good Aim: +1 attack with throwing weapons (game text) and slings (PGCC, user, 2026-12-26)",
      [_thrown("Lightfoot Halfling", x) for x in ("Dart", "Throwing Axe", "Sling", "Dagger")] + [_thrown("Human", "Dart")],
      [1, 1, 1, None, None])
check("game text: race feats against fear, poison, mind spells and some enemies are listed",
      [[x for x in _raced(r).other_lines() if "Immune: " not in x] for r in ("Lightfoot Halfling", "Shield Dwarf", "Moon Elf")],
      [["+2 vs Fear (Fearless)"],
       ["+2 vs Poison (Hardiness vs. Poisons)", "+1 dodge AC vs giants (Battle Training)", "+1 attack vs goblinoids (Battle Training)",
        "+1 attack vs orcs (Battle Training)", "+2 Search indoors (Stonecunning)"],
       ["Immune to Sleep", "+2 vs Mind-affecting (Hardiness vs. Enchantments)"]])
check("...and an immunity replaces the save bonus (Duergar: Venom Immunity)",
      [x for x in _raced("Duergar").saves_vs() if "Poison" in x], ["Immune to Poison (Venom Immunity)"])
check("Minotaur Prowess: +4 Spot, Listen and Search",
      [dict(_raced("Minotaur").skill(s)[1]).get("Minotaur Prowess") for s in ("Spot", "Listen", "Search")], [4, 4, 4])


def _race_block(n):
    import classlines as _cl
    got = []
    _cl.draw(n, lambda title, val, lines, notes=(): got.append((title, list(lines), list(notes))) if title.startswith("Race:") else None)
    return got


check("the Numbers tab shows the race's powers and notes, naked too (they were kept but shown nowhere)",
      (_race_block(N.Numbers(_raced("Drow").p, 30))[0][:2], _race_block(_raced("Human")),
       any("couldn't be found in the PGCC" in x for _, x in _race_block(N.Geared(R.Planner(D, _tmpl("Human", "Aasimar", "Eladrin", "CG")), 30))[0][1])),
      (("Race: Drow", [("Innate", "Darkness (5 minute cooldown)")]), [], True))
check("a race's notes don't warn like an item's do (an elf Vampire has Keen Sense, and its notes name it)",
      [x for k, x in N.Geared(R.Planner(D, _tmpl("Wood Elf", "Vampire", al="NE")), 30).gear_problems() if "Vampire" in x], [])
check("Genasi: Earth Genasi gets Darkvision and +2 Search", [D.feat_name(x) for x in R.Planner(D, _tmpl("Human", "Earth Genasi")).granted_at(1)][-2:],
      ["Darkvision", "Skill Affinity (Search)"])
_b = R.Build.from_json(_tmpl("Human", "Aasimar", "Guardinal", "NG").to_json())
# Arelith update 2027-01-02: Gnoll free, Grodd Goblin Minor, Green Hag Normal, Firbolg and the Half-Giants Greater
with open(os.path.join(HERE, "data", "races.json"), encoding="utf-8") as _f:
    _tiers = {x["name"]: x["files"].get("award_tier") for x in json.load(_f)["races"] if x.get("files")}
_words = {"1": "Major", "2": "Greater", "3": "Normal", "4": "Minor"}
check("Every race's award is the one in the game files", [(n, t, _raced(n).p.race_award()) for n, t in _tiers.items() if n in D.race_by_name and n not in D.templates["templates"]
      and ((_raced(n).p.race_award() or "").split(" ")[0] or None) != _words.get(t)], [])
check("...the races the 2027-01-02 update made cheaper", [_raced(n).p.race_award() for n in ("Gnoll", "Grodd Goblin", "Green Hag", "Firbolg", "Storm Half-Giant")],
      [None, "Minor Award (40,000 points)", "Normal Award (100,000 points)", "Greater Award (400,000 points)", "Greater Award (400,000 points)"])
check("...and a Gnoll is a Gnoll from level 1, a Minotaur still starts as a Half-Orc", [(_raced(n).p.made_from() or {}).get("name") for n in ("Gnoll", "Minotaur")], [None, "Half-Orc"])
check("an award subrace is saved and loaded", R.Planner(D, _b).race_label(), "Aasimar (Human, Guardinal Heritage)")

# KenC's Ranger patches (Discord, 2026-12) and the Monk news page (2026-12-17)
_rb = bardb([("Ranger", 30)])
_rl = dict(N.Numbers(R.Planner(D, _rb), 30).ranger_lines())
check("Ranger: the maneuver DC line, and Hunter's Mark +2 vs a favored enemy at 30 (PGCC 2026-12-22)",
      (_rl["Maneuver DC"].startswith(f"{15 + 10 + R.mod(R.Planner(D, _rb).abilities(30)['Con'])},"), "+2 damage" in _rl["Hunter's Mark"]),
      (True, True))
_mb = bardb([("Monk", 30)])
_mb.gear = {"Main hand": {"base": "Quarterstaff"}}
_mg = N.Geared(R.Planner(D, _mb), 30)
_mg.feats = set(_mg.feats) | {"Technique: Beggar's Staff"}
check("Monk: Technique: Beggar's Staff gives +1 AB with a quarterstaff",
      dict(_mg.weapon_attack()["parts"]).get("Technique: Beggar's Staff"), 1)

# the level-up guide (levelguide.py; the game's order from the user's PGCC, 2026-12-18)
import levelguide as LG
_lb = bardb([("Fighter", 4), ("Rogue", 26)])
_lb.skills = {"Tumble": 30, "Discipline": 7}
_lp = R.Planner(D, _lb)
_sk, _sv, _short = LG.plan_skills(_lp)
_tum = {lv: t for lv, rows in _sk.items() for n, k, t in rows if n == "Tumble"}
check("guide: Tumble (cross-class for a Fighter) waits for the Rogue levels, then reaches 30",
      (min(_tum), max(_tum.values()), _short.get("Tumble")), (5, 30, None))
check("guide: Discipline (a Fighter class skill) is bought in the Fighter levels",
      max(lv for lv, rows in _sk.items() for n, k, t in rows if n == "Discipline") <= 4, True)
check("guide: never over level + 3 ranks", all(t <= lv + 3 for lv, rows in _sk.items() for n, k, t in rows), True)
_st = LG.steps(_lp)
check("guide: creation first (with its warning), then the level-ups from 2",
      (_st[0][0], "permanent" in _st[0][3], _st[1][0]), (0, True, 2))
check("guide: utility feats every class gets aren't listed", "Pray" in LG.as_text(_lp), False)
_lb2 = bardb([("Fighter", 30)])
_lb2.skills = {"Tumble": 30}
check("guide: a skill that can't be bought level by level is reported", LG.plan_skills(R.Planner(D, _lb2))[2],
      {"Tumble": 14})

import spells as _spk
# spells known: Sorcerer, Bard... pick a set number (counts: the wiki's "Known spells" tables, saved 2026-11-21)
_kb = bardb([("Sorcerer", 6), ("Fighter", 4), ("Sorcerer", 14)])
_kp = R.Planner(D, _kb)
check("spells known: Sorcerer 20", list(_kp.spells_to_know("Sorcerer", 20).values()), [8, 7, 7, 7, 6, 6, 6, 5, 5, 5])
check("spells known: Harbinger 8 (its wiki table has the known spells first)",
      list(_kp.spells_to_know("Harbinger", 8).values()), [4, 4, 2])
check("spells known: never more than the class's list (Elementalist: 6 cantrips)",
      _kp.spells_to_know("Elementalist", 30)[0], 6)
check("spells known: every class that learns has 30 levels, and they never go down",
      [c for c in D.spells["learns"] if len(D.spells["known"][c]) != 30 or any(
          len(b) < len(a) or any(y < x for x, y in zip(a, b))
          for a, b in zip(D.spells["known"][c], D.spells["known"][c][1:]))], [])
check("spells known: a build that hasn't picked any isn't nagged", _kp.spell_problems(), [])
for _n in ("Mage Armor", "Shield", "Magic Missile"):
    _kp.pick_spell("Sorcerer", 1, _n)
check("spells known: learned in the order picked", [_kp.spell_learned_at("Sorcerer", 1, x) for x in
                                                   ("Mage Armor", "Shield", "Magic Missile")], [1, 1, 3])
check("spells known: what a level teaches", (_kp.spells_learned(3), _kp.spells_learned(7), _kp.spells_learned(11)[1]),
      ([(1, 1, ["Magic Missile"])], [], (1, 1, [])))
check("spells known: a build keeps them when saved", R.Build.from_json(json.loads(json.dumps(_kb.to_json()))).spells_known,
      {"Sorcerer": {"1": ["Mage Armor", "Shield", "Magic Missile"]}})
check("spells known: the guide lists them", "Level 1: Mage Armor, Shield" in LG.as_text(_kp), True)
check("spells known: the buff's label knows it",
      (_spk.verb(D, _kb, "Sorcerer", "Shield"), _spk.verb(D, _kb, "Sorcerer", "Sleep")), ("knows it", "can learn it"))
for _s in [s["name"] for s in D.spells["spells"] if s["levels"].get("Sorcerer") == 1]:
    _kp.pick_spell("Sorcerer", 1, _s)
check("spells known: a full level takes no more", len(_kp.spells_picked("Sorcerer", 1)), 7)
_kb2 = bardb([("Sorcerer", 6), ("Fighter", 24)])
_kb2.spells_known = _kb.spells_known
check("spells known: fewer class levels than the picks need is a warning",
      [x.kind for x in R.Planner(D, _kb2).spell_problems()], ["warning", "info"])
for _s in _kp.spells_picked("Sorcerer", 1):
    _kp.pick_spell("Sorcerer", 1, _s, False)
check("spells known: forgetting them all leaves nothing behind", _kb.spells_known, {})

# "Find me a legal fix" (importer.fix_build): the player's own build, on a copy
_fb = bardb([("Fighter", 30)])
_fb.base.update(Str=14, Dex=14)
_ff = lambda n: D.feat_by_name[n]["id"]
_fb.levels[0]["feats"] = {"general": _ff("Power Attack"), "bonus": _ff("Weapon Specialization (One-Handed Edged)")}
_fb.levels[1]["feats"] = {"bonus": _ff("Weapon Focus (One-Handed Edged)")}
_fb.levels[2]["feats"] = {"general": _ff("Power Attack")}
_fx, _fn, _fbef, _faft = I.fix_build(D, _fb)
check("legal fix: a feat picked twice goes, Focus and Specialization swap, Specialization moves to Fighter 4",
      (_fbef, _faft, D.feat_name(_fx.levels[3]["feats"].get("bonus")), _fx.levels[2]["feats"].get("general")),
      (4, 0, "Weapon Specialization (One-Handed Edged)", None))
check("legal fix: the build itself isn't touched until it's applied", D.feat_name(_fb.levels[0]["feats"]["bonus"]),
      "Weapon Specialization (One-Handed Edged)")
check("legal fix: its notes speak of the build, not a sheet", any("sheet" in x for x in _fn), False)

# importing from a Google Sheets link (compendiums.sheet_from_link)
check("Google Sheets links: an ordinary one, a published one, and not one",
      [CMP.sheet_from_link(x) for x in ("https://docs.google.com/spreadsheets/d/1QQdN27KD-V_N75cnQH2fgxhAPrBrkGGyJaG3Y0IecD0/edit#gid=5",
                                         "https://docs.google.com/spreadsheets/d/e/2PACX-1vQabcdefghijklmnopqrstuvwxyz/pubhtml",
                                         "https://example.com/spreadsheets/d/x")],
      [("id", "1QQdN27KD-V_N75cnQH2fgxhAPrBrkGGyJaG3Y0IecD0"), ("pub", "2PACX-1vQabcdefghijklmnopqrstuvwxyz"), None])

# starting stats written "14 (16)": before and after the Gift (the user's Google Sheet, 2026-12-18)
_rows = [["", "Fighter (30), Human"], ["", "", "", "Feats", "", "Attributes", "", "Skillpoints"]]
_stats = [("Strength", "14 (16)"), ("Dexterity", "13"), ("Constitution", "14"), ("Wisdom", "8"), ("Intelligence", "13"),
          ("Charisma", "15 (17)")]
for _lv in range(1, 31):
    _r = ["", str(_lv), "Fighter", "", "", "", "", "", ""]
    if _lv == 13:
        _r[6] = "Starting Stats"
    if 14 <= _lv < 20:
        _r[6:8] = list(_stats[_lv - 14])
    if _lv == 22:
        _r[7:9] = ["Base Saves", ""]
    if _lv == 23:
        _r[7:9] = ["Fort", "27"]
    _rows.append(_r)
_rows[3][7:9] = ["Discipline", "33"]
_b, _n = I.from_rows(D, _rows, "x", D.race_by_name["Human"]["id"])
check("'14 (16)' stats: the point buy before the Gift, and the Gifts it shows",
      (_b.base, sorted(_b.gifts), any("Fort" in x for x in _n)),
      ({"Str": 14, "Dex": 13, "Con": 14, "Int": 13, "Wis": 8, "Cha": 15}, ["Gift of Confidence", "Gift of Might"], False))

# legal fix: a needed feat the build never takes goes in an empty slot before (the user's Rogue/Knight/Liberator,
# 2026-12-18: Divine Might at 15 and Divine Shield at 18 need Power Attack; level 12's general slot is empty)
_b = R.Build()
_b.race = D.race_by_name["Human"]["id"]
_b.base = {"Str": 15, "Dex": 13, "Con": 12, "Int": 13, "Wis": 8, "Cha": 14}
_cls = ["Rogue"] * 3 + ["Knight"] * 7 + ["Liberator"] * 8 + ["Knight"] * 3 + ["Liberator"] * 7 + ["Rogue", "Liberator"]
_b.levels = [{"class": D.class_by_name[c]["id"], "increase": "Str" if (i + 1) % 4 == 0 else None, "feats": {}}
             for i, c in enumerate(_cls)]
_P = R.Planner(D, _b)
for _lv, _f in [(9, "Divine Might"), (18, "Divine Shield")]:
    _fid = D.feat_by_name[_f]["id"]
    _k = next(k for k, kd, c in _P.slots_at(_lv) if _P.slot_allows(kd, c, _fid, _lv)[0])
    _b.levels[_lv - 1]["feats"][_k] = _fid
_c, _n, _bef, _aft = I.fix_build(D, _b)
check("Legal fix: Power Attack picked in an empty slot before Divine Might",
      (any("Power Attack picked in the empty slot" in x for x in _n),
       any(x.kind == "error" and "Power Attack" in x.text for x in R.Planner(D, _c).problems())), (True, False))

# "What could raise this?" (goals.py; the user's idea, 2026-12-18)
import goals as GOALS
_b = R.Build()
_b.race = D.race_by_name["Human"]["id"]
_b.base = {"Str": 16, "Dex": 14, "Con": 14, "Int": 12, "Wis": 8, "Cha": 8}
_b.levels = [{"class": D.class_by_name["Barbarian"]["id"], "increase": "Str" if (i + 1) % 4 == 0 else None, "feats": {}}
             for i in range(30)]
_was = _b.to_json()
_was = json.loads(json.dumps(_was))
_o, _now, _w = GOALS.raise_options(D, _b, "AB", full12=True)
check("Raise AB: the build itself isn't touched", json.loads(json.dumps(_b.to_json())) == _was, True)
check("Raise AB: Epic Prowess is +1, in an empty slot",
      [(x.gain, "an empty slot" in x.cost) for x in _o if x.title == "Epic Prowess"], [(1, True)])
check("Raise AB: Knight levels count Rallying Cry",
      any(x.title.startswith("Knight") and any("Rallying Cry" in n for n in x.notes) for x in _o), True)
_s = GOALS.Search(D, _b, "AB", full12=True)
_bad = []
for _x in _o:
    _c = GOALS.clone(_x.build)
    if _w:
        _c.gear["Main hand"] = {"name": "", "base": _w, "text": ""}
    _c.buffs = dict(_c.buffs, potions={a: 12 for a in R.ABILITIES})
    _p = R.Planner(D, _c)
    if GOALS.measure(_p, 30)["AB"] - _now != _x.gain or \
            [y for y in _s.new_errors(_p) if not y.text.startswith("Skills use")]:
        _bad.append(_x.title)
check("Raise AB: every option gives what it says and adds no error", (_bad, len(_o) > 10), ([], True))
check("Raise AB: the assumed weapon and +12s aren't put in the build",
      any(x.build.gear or any((x.build.buffs.get("potions") or {}).values()) for x in _o), False)
_o, _now, _w = GOALS.raise_options(D, _b, "Will")
check("Raise Will: Iron Will is offered; Paladin isn't (no alignment fits it and Barbarian)",
      (any(x.title == "Iron Will" and x.gain == 2 for x in _o), any(x.title.startswith("Paladin") for x in _o)), (True, False))

# Epic Mage Armor is an epic spell feat, for its caster only (its game text; the user's Sythoril was offered it, 2026-12-19)
check("Raise AC: no Epic Mage Armor without its feat",
      "Epic Mage Armor" in [x.title for x in GOALS.raise_options(D, _b, "AC")[0]], False)
_wz = R.Build()
_wz.race = D.race_by_name["Human"]["id"]
_wz.base = {"Str": 8, "Dex": 14, "Con": 14, "Int": 18, "Wis": 8, "Cha": 8}
_wz.levels = [{"class": D.class_by_name["Wizard"]["id"], "increase": "Int" if (i + 1) % 4 == 0 else None, "feats": {}}
              for i in range(30)]
_wz.skills = {"Spellcraft": 33}
check("Raise AC: a Wizard is offered the feat, counted as +20",
      [(x.group, x.gain) for x in GOALS.raise_options(D, _wz, "AC")[0] if "Epic Mage Armor" in x.title], [("Feats", 20)])

# goals saved with the build (the user's idea, 2026-12-18)
GOALS.set_targets(_b, {"AB": 50, "Will": 40, "HP": None}, True)
_back = R.Build.from_json(json.loads(json.dumps(_b.to_json())))
check("Goals: saved with the build and read back", GOALS.targets(_back), ({"AB": 50, "Will": 40}, True))
GOALS.set_targets(_b, {}, True)
check("Goals: cleared, nothing is left in the build", "targets" in _b.overrides, False)
_n1, _ = GOALS.progress_to(D, _b, ["AC", "ACx", "WillS", "Will"], False)
check("Goals: AC in Expertise is plain AC without the feat", _n1["AC"] == _n1["ACx"], True)
_x = GOALS.clone(_b)
_x.base["Int"] = 13
_x.levels[0]["feats"]["general"] = D.feat_by_name["Expertise"]["id"]
_x.skills = {"Spellcraft": 16}
_n2, _ = GOALS.progress_to(D, _x, ["AC", "ACx", "Will", "WillS"], False)
check("Goals: Expertise +5 AC", _n2["ACx"] - _n2["AC"], 5)
check("Saves vs spells: Spellcraft 16 gives +3 (+1 per 5 ranks, the game's skill text)", _n2["WillS"] - _n2["Will"], 3)
_x.levels[2]["feats"]["general"] = D.feat_by_name["Improved Expertise"]["id"]
check("Goals: Improved Expertise +10 AC", (lambda m: m["ACx"] - m["AC"])(GOALS.progress_to(D, _x, ["AC", "ACx"], False)[0]), 10)
check("Goals: the goal shows what the search starts from",
      GOALS.progress_to(D, _b, ["AB"], True)[0]["AB"], GOALS.raise_options(D, _b, "AB", full12=True)[1])
check("Raise Will vs spells: Spellcraft is offered",
      any(x.title.startswith("Spellcraft") for x in GOALS.raise_options(D, _b, "WillS")[0]), True)

# a "Skillpoints" heading one column to the side of the skills (Divine 2h WM, 2026-12-19)
_rows = [["", "Fighter (30), Human"], ["", "", "", "Feats", "", "Skillpoints"]] + \
    [["", str(i), "Fighter", "", "", ""] for i in range(1, 31)]
for _i, (_k, _v) in enumerate([("Discipline", "33"), ("Lore", "16"), ("Craft Mastery", "30")]):
    _rows[2 + _i] += [_k, _v]
check("Import: skills one column beside their heading",
      I.from_rows(D, _rows, "x", D.race_by_name["Human"]["id"])[0].skills.get("Discipline"), 33)

# the user, 2026-12-19: the complete Spellcraft total / 5. 30 ranks = +6; with +10 on gear, +8; Int counts too
_x.base["Int"] = 10
_x.skills = {"Spellcraft": 30}
check("Saves vs spells: 30 Spellcraft ranks", N.Buffed(R.Planner(D, _x), 30).spell_save_bonus()[0]["Will"], 6)
_x.gear = {"Ring 1": {"name": "Ring", "base": None, "text": "Spellcraft +10"}}
check("Saves vs spells: +10 Spellcraft on gear counts", N.Buffed(R.Planner(D, _x), 30).spell_save_bonus()[0],
      {"Fort": 8, "Ref": 8, "Will": 8})
_x.buffs = {"potions": {"Int": 10}}
check("Saves vs spells: Int counts (30 + 10 + 5 = 45)", N.Buffed(R.Planner(D, _x), 30).spell_save_bonus()[0]["Will"], 9)

# ---------------------------------------------------------------- spells: who casts what (data/spells.json)
import spells as SPL


def _src(levels, buff, **kw):
    b = bardb(levels)
    for k, v in kw.items():
        if k in ("Int", "Wis", "Cha"):
            b.base[k] = v
        else:
            setattr(b, k, v)
    return SPL.source(D, N.Buffed(R.Planner(D, b), sum(n for _, n in levels)), buff)


check("Spells: every casting class has spells and slots", sorted(set(D.spells["slots"]) ^ set(CA.CASTERS)), [])
check("Spells: Haste's levels come from the table, not its old text",
      {k: v for k, v in D.spell_by_name["Haste"]["levels"].items() if k in ("Bard", "Cleric", "Druid", "Paladin")},
      {"Bard": 3, "Cleric": 5, "Druid": 5})
check("Spells: no texts with the outdated Caster Level line",
      [x["name"] for x in D.spells["spells"] if "Caster Level(s)" in x["text"]], [])
check("Spells: spell levels reached match the game's slot tables",
      [c for c, t in D.spells["slots"].items() if c in CA.SPELL_LEVEL
       and [len(r) - 1 for r in t] != [CA.SPELL_LEVEL[c](n) for n in range(1, 31)]], [])
check("Paladin spell levels: 4, 8, 11, 14 (wiki table and the game's)",
      [CA.SPELL_LEVEL["Paladin"](n) for n in (3, 4, 7, 8, 10, 11, 13, 14)], [0, 1, 1, 2, 2, 3, 3, 4])
check("Buff source: a Cleric casts Divine Favor", _src([("Cleric", 20)], "Divine Favor", Wis=16)[:2], ("own", "Cleric 1"))
check("Buff source: a Fighter needs an item for Divine Favor (self-only)", _src([("Fighter", 20)], "Divine Favor")[:2],
      ("outside", "item"))
check("Buff source: a friend can cast Haste on a Fighter", _src([("Fighter", 20)], "Haste")[:2],
      ("outside", "item / friend"))
check("Buff source: a Cleric 5 is too low for Haste", "needs more levels" in _src([("Cleric", 5)], "Haste", Wis=16)[2], True)
check("Buff source: a Cleric 20 with Wis 12 needs Wis 15", "needs Wis 15" in _src([("Cleric", 20)], "Haste", Wis=12)[2], True)
check("Buff source: a Sorcerer learns spells", "can learn it" in _src([("Sorcerer", 20)], "Haste", Cha=16)[2], True)
check("Buff source: an Abjurer can't cast Mage Armor (Conjuration)",
      _src([("Wizard", 20)], "Mage Armor", Int=16, school="Abjuration")[0], "outside")
check("Buff source: Bless Weapon through the Sun domain",
      (_src([("Cleric", 10)], "Bless Weapon (Sun domain)", Wis=14, domains=["Sun"])[:2],
       _src([("Cleric", 10)], "Bless Weapon (Sun domain)", Wis=14, domains=["Air"])[0]), (("own", "Cleric 1"), "outside"))
check("Buff source: class abilities and feats have none", _src([("Fighter", 20)], "Divine Might"), ("", "", ""))
check("Buffs: spells the build can't cast still count when ticked (items cast them with UMD)",
      "Divine Favor" in BF.active({"active": ["Divine Favor"]}), True)

# the Spells tab (spells.spellbook)
def _book(levels, gear=None, **kw):
    b = bardb(levels)
    b.gear = gear or {}
    for k, v in kw.items():
        if k in ("Int", "Wis", "Cha"):
            b.base[k] = v
        else:
            setattr(b, k, v)
    lv = sum(n for _, n in levels)
    p = R.Planner(D, b)
    return SPL.spellbook(D, N.Buffed(p, lv), N.Geared(p, lv))


_bk = _book([("Cleric", 20), ("Fighter", 5)], Wis=16)
check("Spellbook: only casting classes", [x["class"] for x in _bk], ["Cleric"])
check("Spellbook: Cleric 20, Wis 16: base 6, +1 for levels 1 to 3, level 7 needs Wis 17",
      [_bk[0]["slots"][i][0] for i in range(10)], [6, 7, 7, 7, 6, 6, 5, 0, 0, 0])
check("Spellbook: a level 7 spell says what it needs", {w for _, w, _ in _bk[0]["levels"][7]}, {"needs Wis 17"})
check("Spellbook: bonus slots from gear, and Wis on gear",
      [_book([("Cleric", 20)], Wis=16, gear={"Ring 1": {"name": "r", "base": None, "text": t}})[0]["slots"][1][0]
       for t in ("Bonus Spell Slot: Cleric Level 1", "Wisdom +4", "Bonus Spell Slot: Druid Level 1")], [8, 8, 7])
check("Spellbook: slot lines in other layouts",
      [SPL.item_slots([type("I", (), {"spell_slots": [x]})], "Cleric")
       for x in ("Cleric Spell Slot: 3 x2, 4", "Spell Slot: Cleric 5, Druid 7", "Cleric Level 9")], [{3: 2, 4: 1}, {5: 1}, {9: 1}])
check("Spellbook: a specialist has one more slot a level, and a barred school",
      (_book([("Wizard", 20)], Int=14, school="Evocation")[0]["slots"][1][0],
       _book([("Wizard", 20)], Int=14, school="General")[0]["slots"][1][0],
       {w for s, w, _ in _book([("Wizard", 20)], Int=14, school="Evocation")[0]["levels"][1] if s["name"] == "Mage Armor"}),
      (6, 5, {"barred: you're an Evocation specialist"}))
check("Spellbook: low classes say when", {w for _, w, _ in _book([("Cleric", 5)], Wis=16)[0]["levels"][5]}, {"at Cleric 9"})
check("Spellbook: a domain adds its own spells", [(s["name"], d) for s, _, d in _book([("Cleric", 20)], Wis=16, domains=["Sun"])[0]
                                                 ["levels"][1] if d], [("Bless Weapon", "Sun")])
check("Spellbook: no casting class, no book", _book([("Fighter", 20)]), [])
check("Spellbook: Bear's Endurance is Endurance on the Buffs tab, Fireball isn't there",
      (SPL.buffs_for("Bear's Endurance"), SPL.buffs_for("Fireball"), SPL.buffs_for("Barkskin")),
      (["Endurance"], [], ["Barkskin (spell)", "Barkskin (wand, +4)", "Barkskin (potion, +3)"]))
check("Spell texts: what it does first, then the details",
      (SPL.text_parts(D.spell_by_name["Bless"]["text"])[0][:10], SPL.text_parts(D.spell_by_name["Bless"]["text"])[1][:15]),
      ("All allies", "Innate Level: 1"))
check("Spell texts: none lost", [x["name"] for x in D.spells["spells"] if not SPL.text_parts(x["text"])[0]], [])

# domain skill bonuses count once (the user's Cleric, 2026-12-20: Healing showed +6 Heal)
def _domain_skills(dom):
    b = R.Build()
    b.race = D.race_by_name["Human"]["id"]
    b.domains = [dom]
    for l in b.levels:
        l["class"] = D.class_by_name["Cleric"]["id"]
    n = N.Numbers(R.Planner(D, b), 30)
    return {s: sum(v for w, v in parts if "omain" in w) for s, (_, parts) in n.all_skills().items()
            if any("omain" in w for w, _ in parts)}


check("Healing domain: +3 Heal, once (PGCC 2026-12-22: Cleric 10, 5 ranks + Wis 4 + 3 = 12)", _domain_skills("Healing"), {"Heal": 3})
check("Travel domain: +3 Climb and Sail, once", _domain_skills("Travel"), {"Climb": 3, "Sail": 3})
check("Trickery domain: +2 each, once", set(_domain_skills("Trickery").values()), {2})
check("Air domain: its feat text doesn't say it, still +3 Sail", _domain_skills("Air"), {"Sail": 3})

# share as text (sharetext.py)
import sharetext as SHT
_sb = R.Build()
_sb.name, _sb.race, _sb.alignment = "Shared", D.race_by_name["Human"]["id"], "LG"
for _i, _l in enumerate(_sb.levels):
    _l["class"] = D.class_by_name["Fighter" if _i < 20 else "Cleric"]["id"]
_sb.levels[0]["feats"] = {"general": D.feat_by_name["Toughness"]["id"]}
_sb.levels[3]["increase"] = "Str"
_sb.skills = {"Discipline": 33}
_sp = R.Planner(D, _sb)
_sn = N.Numbers(_sp, 30)
_st = SHT.text(_sp)
check("Share: name, classes and race first", _st.split("\n")[:3], ["**Shared**", "Fighter 20 / Cleric 10", "Human, Lawful Good"])
check("Share: the end results are the default",
      [h for h in ("Numbers", "Skills", "Abilities", "Levels", "Feats", "Gear", "Buffs") if f"**{h}" in _st], ["Numbers", "Skills"])
check("Share: the numbers are the Numbers tab's", f"HP {_sn.hp()[0]} | AC {_sn.ac()[0]}" in _st, True)
check("Share: no weapon is the unarmed attack", f"Unarmed {_sn.attack_unarmed()[2]}" in _st, True)
_st = SHT.text(_sp, [k for k, _, _ in SHT.PARTS], "Plain text")
check("Share: levels, increases and feats when asked",
      [x in _st for x in ("1-20 Fighter, 21-30 Cleric", "Ability increases: Str +1", "1: Toughness", "**")], [True, True, True, False])
check("Share: no gear or buffs, no empty headings", [x in _st for x in ("\nGear", "\nBuffs")], [False, False])
_sb.gear = {"Main hand": {"name": "Old Blade", "base": "Longsword", "text": "Enhancement Bonus: +2"}}
_sb.buffs = {"active": ["Bull's Strength", "Ioun stone (White) / Skleen (White): +2 Strength"]}
_st = SHT.text(_sp, ["numbers", "gear", "buffs"], "WhatsApp")
_g, _b = N.Geared(_sp, 30).weapon_attack(), N.Buffed(_sp, 30).weapon_attack()
check("Share: buffed, with the gear-only number in brackets", f"Longsword {_b['seq']} ({_g['seq'].split('/')[0]})" in _st, True)
check("Share: gear and buffs by name", ["Main hand: Old Blade" in _st, "Bull's Strength, Ioun stone (+2 Strength)" in _st,
                                       "*Gear*" in _st], [True, True, True])
check("Share: nothing to share without classes", SHT.text(R.Planner(D, R.Build())), "")
check("A custom buff alone counts as buffs on", [BF.any_on({"custom": [{"name": "x", "text": "AC +2", "on": v}]}) for v in (True, False)],
      [True, False])

# export to spreadsheet (sheetexport.py), and back
import sheetexport as SE
_xf = os.path.join(_tmp, "export.xlsx")
_sb.deity, _sb.spells_known, _sb.gifts = "Torm", {}, ["Gift of Might", "Gift of the Hunter"]
_sb.notes = "=SUM(1,2) <notes> & more"
_sb.skills = {"Discipline": 23, "Perform": 10}                 # Perform is cross-class: 20 points
SE.export(D, _sb, _xf, "test")
_xt = I.tabs_from_file(_xf)
_xb, _xn, _xe = I.from_export(D, _xt)
check("Export: the whole build comes back, gear and buffs too", (_xb.to_json(), _xn, _xe), (_sb.to_json(), [], False))
check("Export: its tabs", [t[0] for t in _xt], ["Build", "Numbers", "Level by level", "Skills", "Gear", "Buffs", "Notes",
                                              I.DATA_TAB])
_xv, _ = I.from_rows(D, _xt[0][1], "x")
check("Export: the Build tab alone reads like a Compendium sheet",
      (_same(_xv, _sb), _xv.skills, _xv.base, sorted(_xv.gifts)), (True, _sb.skills, _sb.base, sorted(_sb.gifts)))
_xr = [r for r in _xt[0][1] if len(r) > 18 and r[18] in ("HP", "AC")]
_xn = N.Buffed(R.Planner(D, _sb), 30)
check("Export: the numbers are the Numbers tab's", [r[19] for r in _xr], [str(_xn.hp()[0]), str(_xn.ac()[0])])
check("Export: text is never a formula", "=SUM(1,2) <notes> & more" in [c for r in dict(_xt)["Notes"] for c in r], True)
_xt[0][1][5][3] = "Dodge"                                      # someone edits level 3's feat in the sheet
_xb, _, _xe = I.from_export(D, _xt)
check("Export: an edited Build tab counts, the gear and buffs stay",
      (_xe, [D.feat_name(f) for f in _xb.levels[2]["feats"].values()], _xb.gear == _sb.gear, _xb.buffs == _sb.buffs, _xb.deity),
      (True, ["Dodge"], True, True, "Torm"))
dict(_xt)[I.DATA_TAB][3][0] = ":broken"
check("Export: a damaged hidden tab is read like any other sheet", I.from_export(D, _xt), None)
check("Export: other people's sheets aren't Build Buddy's", I.from_export(D, [("Build", _rows)]), None)
# the compact gear list and the runes on the Build tab (the user, 2026-12-20)
_gi = G.Item("Cloak", "Enhancement Bonus: Wisdom +2\nUse: Mage Armor (2) 1 uses/day\nOnly Usable By: Cleric\nWeight: 3.0 lbs\n"
             "Tier 2 Rune (crafted, Thorass)\nSkill Bonus: Spot +2\nSaving Throw Bonus: Universal +1\n"
             "Damage Immunity: Fire 5% Immunity Bonus\nDarkvision", "c")
check("Gear list: only what changes a number", G.numbers_text(_gi), "Wis +2, All saves +1, Spot +2, 5% Fire immunity")
_rg = {"Armour": {"name": "Displacer Beast Hide Armor", "base": 2, "text": "Tier 2 Rune (crafted, Thorass)"},
       "Helmet": {"name": "Divine Diadem", "text": "Tier 3 Rune (Thorass)"},
       "Ring 1": {"name": "a", "text": "Tier 2 Rune (crafted, Thorass)"}, "Ring 2": {"name": "b", "text": "Tier 2 Rune (crafted, Thorass)"},
       "Main hand": {"name": "x", "base": "Longsword", "text": "Tier 1 Rune (crafted, Thorass)"}}
check("Runes: the ones you added, by kind; the Diadem's own isn't one", EN.runes_added(_rg),
      {"Greater Woven Rune": 1, "Greater Bejeweled Rune": 2, "Lesser Blade Rune": 1})
check("Runes: heavy armour takes a Forged one, a bow an Etched one",
      (EN.item_rune_kind("Armour", 8), EN.item_rune_kind("Main hand", "Longbow")), ("Forged", "Etched"))
_sb.gear = dict(_rg, Boots={"name": "Boots", "text": "Bonus Feat: Toughness\nBonus Feat: Combat Casting"})
SE.export(D, _sb, _xf, "test", SE.DEFAULT + ["gear_list", "runes"])
_gt = I.tabs_from_file(_xf)
_gc = [c for r in _gt[0][1] for c in r]
check("Export: gear and runes on the Build tab when ticked; a feat only if it counts",
      ("2 base AC" in _gc, "1 Greater Woven Rune, 2 Greater Bejeweled Runes, 1 Lesser Blade Rune" in _gc, "Toughness" in _gc), (True, True, True))
check("Export: with the gear list it still comes back whole", I.from_export(D, _gt)[0].to_json(), _sb.to_json())
check("Export: ...and its Build tab alone reads the same", (_same(I.from_rows(D, _gt[0][1], "x")[0], _sb),
                                                          I.from_rows(D, _gt[0][1], "x")[0].skills), (True, _sb.skills))
_sm = SE.Maker(D, _sb)
check("Breakdowns: short labels, slots for items, the same source added up", _sm.short_parts(
    [("Base", 10), ("Dex (armour max 1)", 1), ("Armour bonus (Displacer Beast Hide Armor)", 4), ("Dodge (Boots)", 1), ("Dodge (Haste)", 4),
     ("Natural (Barkskin (wand, +4))", 4), ("Dodge (Bard Song: Selfish Solo)", 1), ("Dodge (Bard Song: Selfish Solo)", 1),
     ("Armor Skin (natural)", 2), ("Tumble (30 ranks / 5, max 6)", 6), ("Str", 0)]),
    [("Base", 10), ("Dex (armour max 1)", 1), ("Armour bonus", 4), ("Boots (dodge)", 1), ("Haste (dodge)", 4), ("Barkskin (natural)", 4),
     ("Bard Song: Selfish Solo (dodge)", 2), ("Armor Skin (natural)", 2), ("Tumble", 6)])
SE.export(D, _sb, _xf, "test", ["breakdowns", "gear_list", "notes"])
_gt = I.tabs_from_file(_xf)
_gc = [c for r in _gt[0][1] for c in r]
check("Export: AC and AB breakdowns when ticked, and it comes back whole",
      ("AC Breakdown" in _gc, "AB Breakdown" in _gc, I.from_export(D, _gt)[0].to_json() == _sb.to_json()), (True, True, True))
_sv = I.from_rows(D, _gt[0][1], "x")[0]
check("Export: ...and they don't confuse reading the Build tab", (_same(_sv, _sb), _sv.skills, _sv.base), (True, _sb.skills, _sb.base))
check("Export: the breakdowns add up to the AC and AB", [(sum(v for _, v in _sm.short_parts(p)), t) for t, p in (
    _sm.n.ac()[:2], _sm.n.attack_unarmed()[:2])], [(_sm.n.ac()[0],) * 2, (_sm.n.attack_unarmed()[0],) * 2])
SE.export(D, _sb, _xf, "test", ["numbers"])
_gt = I.tabs_from_file(_xf)
check("Export: only the tabs ticked, and notes left out everywhere", ([t[0] for t in _gt], I.from_export(D, _gt)[0].notes),
      (["Build", "Numbers", I.DATA_TAB], ""))
check("Feat names word for word come first", D.feat_name(I.FeatMatcher(D).find("Ranger Spec: Horde-Breaker")), "Ranger Spec: Horde-Breaker")

# compare two builds, or two gear sets on one (compare.py)
import compare as CO
_ca = R.Build.from_json(json.loads(json.dumps(_sb.to_json())))
_ca.gear = {"Boots": {"name": "Old Boots", "text": "AC Bonus +1\nSkill Bonus: Discipline +2"}, "Cloak": {"name": "c", "text": "Con +2"}}
_ca.gear_sets = {"PvP": {"Boots": {"name": "New Boots", "text": "AC Bonus +3"}, "Cloak": {"name": "c", "text": "Con +2"}}}
check("Gear sets are saved with the build", R.Build.from_json(json.loads(json.dumps(_ca.to_json()))).gear_sets, _ca.gear_sets)
check("...and a build without any is saved as before", "gear_sets" in R.Build().to_json(), False)
_cb = CO.GO.clone(_ca)
_cb.gear = _ca.gear_sets["PvP"]


def crow(secs, label):
    return next(r for _, rs in secs for r in rs if r.label == label)


_cs = CO.rows(D, _ca, _cb, "gear")
check("Compare: better boots are +2 AC, by slot", (crow(_cs, "Armour class").diff, CO.why(crow(_cs, "Armour class"))), (2, "Boots (dodge) 1 \u2192 3"))
check("Compare: ...and cost 2 Discipline", (crow(_cs, "Discipline").diff, CO.why(crow(_cs, "Discipline"))), (-2, "Boots 2 \u2192 0"))
check("Compare: what's the same says so", (crow(_cs, "Hit points").same, crow(_cs, "Cloak").same, crow(_cs, "Boots").same), (True, True, False))
check("Compare: without gear they're the same build", [r.label for _, rs in CO.rows(D, _ca, _cb, "naked") for r in rs if not r.same], [])
_cs = CO.rows(D, _ca, _ca)
check("Compare: a build with itself has no differences", [r.label for _, rs in _cs for r in rs if not r.same], [])
_cn = N.Buffed(R.Planner(D, _ca), 30)
check("Compare: its numbers are the Numbers tab's", [crow(_cs, x).a for x in ("Hit points", "Armour class", "Fortitude", "Discipline")],
      [_cn.hp()[0], _cn.ac()[0], _cn.saves()[0][1], _cn.skill("Discipline")[0]])
_cw, _ = I.from_rows(D, next(r for n, r, _ in __import__("compendiums").load("top", D) if I.level_rows(D, r) == 30), "other")
check("Compare: gear against none counts neither; the same gear on both counts", (CO.best_mode(_ca, _cw), CO.best_mode(_ca, CO.with_gear_of(_cw, _ca))),
      ("naked", "full" if BF.any_on(_ca.buffs) else "gear"))
check("Compare: two different builds", all(CO.rows(D, _ca, _cw, m) for m, _ in CO.MODES), True)
_cb.gear = {"Main hand": {"base": "Longsword", "text": "Damage Bonus: Fire 1d6 Damage"}}
_ca.gear = {"Main hand": {"base": "Longsword", "text": "Damage Bonus: Cold 1d6 Damage"}}
_cr = crow(CO.rows(D, _ca, _cb, "gear"), "Bonus damage")
check("Compare: bonus damage shows the lines that differ", (_cr.a, _cr.b, _cr.same), ("1d6 Cold", "1d6 Fire", False))
check("Compare: what you don't have isn't a difference in points", CO._num("x", None, 27, zero=False).diff, None)

# critical hits and damage per round (damage.py; the logs in "Build tests for Claude")
import damage as DM
check("A round: +51 against AC 55 hits 85%, and an 18-20 threat crits 12.75%", [round(x, 4) for x in DM.chances(51, 55, 18)], [0.85, 0.1275])
check("...1 always misses, 20 always hits but doesn't crit an AC the second roll can't reach", (DM.chances(90, 20, 20), DM.chances(0, 50, 20)), ((0.95, 0.05), (0.05, 0.0)))


def dmgb(classes, weapon, feats=(), active=(), picks=(), **kw):
    b = bardb(classes)
    b.gear = {"Main hand": dict({"name": "W", "text": ""}, **weapon)}
    b.gear.update(kw.get("gear", {}))
    b.buffs = {"active": list(active)}
    b.overrides["damage_picks"] = {"Main hand": list(picks)} if picks else {}
    n = N.Buffed(R.Planner(D, b), 30)
    n.feats = set(n.feats) | set(feats)
    return b, n


_db, _dn = dmgb([("Fighter", 30)], {"base": "Longsword", "text": "Damage Bonus: Fire 1d6 Damage"}, picks=["Fire"])
_w = DM.weapons(_db, _dn)[0]
_flat = N.dice_average(_w.wa["damage"])
check("A critical multiplies the weapon's damage and its elemental dice (PGCC logs: Electrical 1-10, crits 19-21)",
      (_w.hit, _w.crit), (_flat + 3.5, 2 * (_flat + 3.5)))
check("...and with nothing ticked it's the weapon alone", (lambda w: (w.hit, w.crit))(DM.weapons(dmgb([("Fighter", 30)], {"base": "Longsword"})[0], _dn)[0]), (_flat, 2 * _flat))
_db, _dn = dmgb([("Rogue", 30)], {"base": "Dagger", "text": "Massive Criticals: 2d6"}, picks=["sneak attack"])
_w = DM.weapons(_db, _dn)[0]
_flat, _sn1 = N.dice_average(_w.wa["damage"]), 3.5 * _dn.sneak_dice()[0]
check("Sneak attack and massive criticals are added once (feat text; log: a Rogue 25's critical sneak did 67)",
      (_w.hit, _w.crit), (_flat + _sn1, 2 * _flat + _sn1 + 7))
_db, _dn = dmgb([("Fighter", 30)], {"base": "Longsword"}, feats=["Overwhelming Critical (One-Handed Edged)"])
check("Overwhelming Critical: 2d6 on a x2 critical, once", _dn.weapon_attack()["crit_dice"], [("2d6", "Overwhelming Critical")])
_w = DM.weapons(_db, _dn)[0]
check("...so a critical is twice the hit + 7", _w.crit, 2 * _w.hit + 7)
_db, _dn = dmgb([("Fighter", 30)], {"base": "Scythe"}, feats=["Overwhelming Critical (Polearm)"])
check("...and 3d6 on a Scythe's x3", (_dn.weapon_attack()["mult"], _dn.weapon_attack()["crit_dice"]), (3, [("3d6", "Overwhelming Critical")]))
_db, _dn = dmgb([("Fighter", 30)], {"base": "Longsword"}, active=["Haste"])
_rd, _ab = DM.per_round(_db, _dn, 40), _dn.weapon_attack()["ab"]
check("A round with Haste: 4 attacks and one more at the top AB", [a.ab - _ab for a in _rd.attacks], [0, -5, -10, -15, 0])
check("...and its total is what the attacks add up to", round(_rd.total, 6), round(sum(a.average for a in _rd.attacks), 6))
_db, _dn = dmgb([("Fighter", 30)], {"base": "Longbow"}, feats=["Rapid Shot"])
check("Rapid Shot: -2 on every attack and one more at the top", [a.ab - _dn.weapon_attack()["ab"] for a in DM.per_round(_db, _dn, 40, ["Rapid Shot"]).attacks],
      [-2, -7, -12, -17, -2])
check("...and it's only used when it's switched on", len(DM.per_round(_db, _dn, 40).attacks), 4)
_db, _dn = dmgb([("Fighter", 30)], {"base": "Heavy Crossbow"})
check("A crossbow without Rapid Reload fires once a round (feat text)", len(DM.per_round(_db, _dn, 40).attacks), 1)
_db, _dn = dmgb([("Fighter", 30)], {"base": "Longsword"}, picks=["Divine Smite"])


def fistb(classes, feats=(), gloves="", active=(), picks=(), race=None, **base):
    b = bardb(classes)
    b.base.update(base)
    if race:
        b.race = race
    b.gear = {"Gloves": {"name": "G", "base": "Gauntlet", "text": gloves}} if gloves else {}
    b.buffs = {"active": list(active)}
    b.overrides["damage_picks"] = {"Unarmed": list(picks)} if picks else {}
    n = N.Buffed(R.Planner(D, b), 30)
    n.feats = set(n.feats) | set(feats)
    return b, n


check("Fists by Monk level (wiki table; PGCC: a Monk 23's sheet shows 2-20)",
      [fistb([("Monk", m), ("Fighter", 30 - m)])[1].unarmed_damage()["damage"].split()[0] for m in (3, 4, 8, 12, 16, 23)],
      ["2d3", "2d4", "2d6", "2d8", "2d10", "2d10"])
_kb, _kn = fistb([("Fighter", 10), ("Liberator", 20)], ["Pugilist", "Brawler"])
_kn.mods["Str"] = 5
check("Kell Bross (combat logs): 1-3 + 7 with Pugilist, 8 to 10 a hit", _kn.unarmed_damage()["damage"], "1d3 +7")
check("...criticals 16 to 20 (logged: 16 to 19)", (lambda w: (w.hit, w.crit))(DM.weapons(_kb, _kn)[0]), (9, 18))
check("...six attacks a round, the last two at the top AB again", [a.ab - _kn.attack_unarmed()[0] for a in DM.per_round(_kb, _kn, 30).attacks], [0, -5, -10, -15, 0, -5])
_gb1, _gn = fistb([("Monk", 30)], gloves="Enhancement Bonus +1\nDamage Bonus: Cold 1d4 Damage\nKeen\nMassive Criticals: 2d4", picks=["Cold"])
_gu1, _w = _gn.unarmed_damage(), DM.weapons(_gb1, _gn)[0]
check("Gloves count unarmed: enhancement, damage, keen and massive criticals", (_gu1["extra"][:2], _gu1["crit"]),
      (["1 Bludgeoning (enhancement)", "1d4 Cold"], "19-20 / x2 (+2d4 massive)"))
check("...their dice double on a critical, the massive ones don't", _w.crit, 2 * _w.hit + 5)
check("Rage hurts unarmed only with Improved Unarmed Strike (wiki Barbarian page)",
      [any("Rage" in x for x in fistb([("Barbarian", 30)], f, active=["Barbarian Rage"])[1].unarmed_damage()["extra"]) for f in ([], ["Improved Unarmed Strike"])], [False, True])
check("Imbue Weapon isn't for fists, and a weapon spell only counts if you say it's on your gloves",
      [x for x in fistb([("Spellsword", 30)], active=["Imbue Weapon: Fire", "Darkfire"], gloves="Keen")[1].unarmed_damage()["extra"] if "Fire" in x],
      ["8 Fire (Darkfire, if it's on your gloves)"])


def thousand(al, gloves=True):
    b = bardb([("Monk", 30)])
    b.alignment = al
    if gloves:
        b.gear = {"Gloves": {"name": "Gauntlet", "base": "Gauntlet", "text": ""}}
    n = N.Geared(R.Planner(D, b), 30)
    n.feats = set(n.feats) | {"Technique: Thousand Hand Godly Fist", "Discipline: Martial (Novice)"} | {
        f"Discipline: Spiritual ({t})" for t in ("Novice", "Practitioner", "Adept")}
    return [x.split(" (")[0] for x in n.unarmed_damage()["extra"] if "Thousand" in x and "only" not in x]


check("Thousand Hand Godly Fist: by Spiritual tier (Adept 1d4) and alignment (news: The Way of the Monk)",
      [thousand(a) for a in ("LG", "LN", "LE")],
      [["1d4 Divine", "1d4 Positive"], ["1d4 Positive", "1d4 Negative"], ["1d4 Divine", "1d4 Negative"]])
check("...nothing without gloves (PGCC, user, 2026-12-25)", thousand("LE", gloves=False), [])


def open_hand(tiers, gloves=True):
    b = bardb([("Monk", 24)])
    if gloves:
        b.gear = {"Gloves": {"name": "Gauntlet", "base": "Gauntlet", "text": "Enhancement Bonus: +1"}}
    n = N.Geared(R.Planner(D, b), 24)
    n.feats = set(n.feats) | {"Technique: Open Hand of Deliverance"} | {f"Discipline: Spiritual ({t})" for t in tiers}
    u = n.unarmed_damage()
    return [x for x in u["extra"] if "Open Hand" in x], any("Open Hand" in x and "needs gloves" in x for x in u.get("notes", []))


check("PGCC 2026-12-22, Monk 24 Spiritual Novice: Open Hand of Deliverance +1 Force, on gloves only",
      (open_hand(["Novice"]), open_hand(["Novice"], gloves=False)),
      ((["1 Force (Open Hand of Deliverance, if it's on)"], False), ([], True)))
check("The totem shape fights with fists (PGCC 2026-12-22: Bear, 1d3 + Str)", DM.per_round(*fistb([("Druid", 30)], active=["Totem shape"]), 40).damage_known, True)
_db.overrides["round"] = {"ac": 55, "on": []}
check("The target's AC is saved with the build", DM.setup(R.Build.from_json(_db.to_json())), (55, []))
# the user's Sythoril in game, 2026-12-20: a Halberd, hasted, rolls 45/40/35/30/45; 2d4 massive isn't tripled by x3
_db, _dn = dmgb([("Fighter", 30)], {"base": "Halberd", "text": "Massive Criticals: 2d4"}, active=["Haste"])
_w = DM.weapons(_db, _dn)[0]
check("2d4 massive criticals on a x3 weapon: 3 x the hit + 5", (_w.wa["mult"], _w.crit), (3, 3 * _w.hit + 5))
check("A hasted weapon's last attack is at the top AB again", (lambda a: a[-1] - a[0])([x.ab for x in DM.per_round(_db, _dn, 40).attacks]), 0)

# several goals at once
_gb = bardb([("Bard", 20), ("Knight", 10)])
_now, _ = GOALS.progress_to(D, _gb, ["AB", "AC", "Will"], False)
_pl = GOALS.reach(D, _gb, {"AB": _now["AB"] + 3, "Will": _now["Will"] + 2}, uses=["buffs"])
check("Several goals: a plan that only uses the build's own buffs", {o.group for o in _pl.steps} <= {"Buffs"} and bool(_pl.steps), True)
check("...closer to the goals, with no new errors", (_pl.after["AB"] + _pl.after["Will"] > _now["AB"] + _now["Will"],
      [x.text for x in R.Planner(D, _pl.build).problems() if x.kind == "error"] == [x.text for x in R.Planner(D, _gb).problems() if x.kind == "error"]), (True, True))
check("...and the build itself is untouched", GOALS.progress_to(D, _gb, ["AB", "AC", "Will"], False)[0], _now)
_tg = GOALS.Together.of({"AB": 50, "AC": 60, "HP": 400})
check("Goals together: going past one doesn't make up for another; 20 HP count as 1",
      [_tg.score(m) for m in ({"AB": 50, "AC": 60, "HP": 400}, {"AB": 58, "AC": 57, "HP": 400}, {"AB": 50, "AC": 60, "HP": 380})], [0, -60, -20])
check("No goals short: no steps", GOALS.reach(D, _gb, {"AB": 1}, uses=["buffs"]).steps, [])

# feat search
hits = R.Planner(D, R.Build()).search_feats("epic dodge")
check("Search 'epic dodge' finds Epic Dodge", any(f["name"] == "Epic Dodge" for f, w in hits), True)

# ---------------------------------------------------------------- the phone version (mobile/phone.py)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mobile"))
import phone as PH

_ph = PH.Phone()


def phone(name, *args):
    return json.loads(PH.call(_ph, name, json.dumps(args)))


phone("do:class", 1, "Fighter", 4)
check("Phone: a class for 4 levels", phone("head")["classes"], "Fighter 4")
check("...another class too soon says why, and changes nothing",
      ("3 levels in a row" in phone("do:class", 2, "Wizard", 1), phone("head")["classes"]), (True, "Fighter 4"))
phone("do:set", "race", "Human")
phone("do:set", "alignment", "LG")
[phone("do:bump", "Str", 1) for _ in range(20)]
check("...point buy stops at 18", phone("character")["abilities"][0]["buy"], 18)
_slot = phone("level", 1)["slots"][0]
_pa = next(f["id"] for g in phone("feats", 1, _slot["key"], "power attack") for f in g["rows"])
phone("do:feat", 1, _slot["key"], _pa)
check("...a feat in its slot", phone("level", 1)["slots"][0]["feat"], "Power Attack")
phone("undo")
check("...undo takes it out, redo puts it back", (phone("level", 1)["slots"][0]["feat"], phone("redo"), phone("level", 1)["slots"][0]["feat"]),
      ("", None, "Power Attack"))
check("...gear lines are read as on the desktop", [x[2] for x in phone("read_lines", "Main hand", "Longsword", "Enhancement Bonus +3\nblah 7x")], ["ok", "bad"])
phone("do:item", "Main hand", "Sword", "Longsword", "Enhancement Bonus +3\nDamage Bonus: Fire 1d6 Damage", {"temporary": "1d4 Cold"})
phone("do:buff", "Bless", True)
phone("do:round", 20, [])
_d = phone("dump")
_n = N.Buffed(R.Planner(D, R.Build.from_json(_d)), 4)
_shown = {b["title"]: b["total"] for b in phone("numbers")["blocks"]}
check("...its numbers are bb_numbers' own", (_shown["Longsword (main hand)"], _shown["Armour class"].split()[0], _shown["Fortitude"]),
      (_n.weapon_attack("Main hand")["seq"], str(_n.ac()[0]), str(_n.saves()[0][1])))
check("...and the build opens the same on the PC", R.Build.from_json(_d).to_json(), _d)

check("Domains: nothing twice (Travel)", R.domain_short(D.domains["Travel"]),
      ["+3 Climb +3 Sail", "Wilderness Map gained at level 12.", "Cast Slow once per 30s."])
_vs = bardb([("Fighter", 10)])
_vs.gear = {"Ring 1": {"name": "R", "text": "AC Bonus: +3 deflection"}, "Cloak": {"name": "C", "text": "Armor Bonus: +5 AC vs Outsiders (AC Deflection Modifier)\nArmor Bonus: +3 vs. Undead (AC Deflection Modifier)"}}
check("AC against some: what it adds, or that it adds nothing", [x for x in N.Geared(R.Planner(D, _vs), 10).ac()[2] if x.startswith("Against")],
      ["Against Outsiders: AC +2 (C: deflection +5 instead of +3)", "Against Undead: no extra AC (C: deflection +3, but you already have +3)"])

# goals and spells on the phone: the desktop's own searches and spell lists
_b = bardb([("Bard", 12), ("Fighter", 8)])
phone("load", _b.to_json())
phone("do:goals", {"AC": 30, "AB": 0}, False)
check("Phone: goals are kept with the build", (phone("dump")["overrides"]["targets"], phone("goals")["rows"][1]["goal"], phone("goals")["full"]),
      ({"AC": 30, "full12": False}, 30, False))
_r = phone("raising", "AC", False)
_want = GOALS.raise_options(D, GOALS.clone(_ph.b), "AC")
check("...what could raise it: the desktop's answers", ([[o["title"], o["gain"]] for _, rows in _r["groups"] for o in rows], _r["now"]),
      ([[o.title, o.gain] for o in _want[0]], _want[1]))
phone("do:apply", phone("found", 0))
check("...trying one raises it by what it said, and undo puts it back",
      (phone("goals")["rows"][1]["now"], phone("undo"), phone("goals")["rows"][1]["now"]), (_want[1] + _want[0][0].gain, None, _want[1]))
_pl = phone("reach", ["buffs", "others"])
check("...a plan uses only what's ticked", bool(_pl["steps"]) and all("class" not in s["cost"].lower() or "cast" in s["cost"] for s in _pl["steps"]), True)
_bk = phone("spells")["books"]
check("...spells: casting classes only", [(x["class"], x["n"], x["learns"]) for x in _bk], [("Bard", 12, True)])
_l1 = next(x for x in _bk[0]["levels"] if x["k"] == 1)
_names = [x["name"] for x in _l1["rows"]]
check("...learns as many as the class knows, then says so", ([phone("do:spell", "Bard", 1, x, True) for x in _names[:_l1["know"]]],
      "Forget one first" in phone("do:spell", "Bard", 1, _names[_l1["know"]], True)), ([None] * _l1["know"], True))
phone("do:spell_sooner", "Bard", 1, _names[1])
check("...learn it sooner", (phone("dump")["spells_known"]["Bard"]["1"][:2], phone("spell", "Bard", 1, _names[1])["sooner"]), ([_names[1], _names[0]], False))
check("...and only picked ones", sum(len(x["rows"]) for x in phone("spells", "", "", False, True)["books"][0]["levels"]), _l1["know"])

# the Enchanter: the same workbench as the PC's window
_b = bardb([("Wizard", 30)])
_b.gear = {"Helmet": {"name": "Headband", "text": "Armor Bonus: +2 (AC Deflection Modifier)"}, "Cloak": {"name": "C", "text": ""}}
phone("load", _b.to_json())
_e = phone("enchanting", "Cloak")
_w = EN.Workbench(_b, "Cloak")
_w.who = (30, EN.tier(N.Numbers(R.Planner(D, _b), 30))[0])
check("Phone Enchanter: the free motes of the rules", _e["free"], _w.cap()["free"])
_list = [["Ability: +1", "Int"], ["Skills: +2", "Lore"]]
_e = phone("enchanting", "Cloak", 2, _list)
check("...motes and gold of what's prepared", (_e["motes"], _e["gold"], _e["ready"]), (10, EN.gold(0, 10), True))
_free = {p["choice"]: p["bad"] for g in phone("aspects", "Cloak", 0, _list)["groups"] if g["group"] == "Ability" for r in g["rows"] for p in r["picks"]}
check("...the same ability twice is refused, another isn't", (bool(_free["Int"]), bool(_free["Dex"])), (True, False))
phone("do:enchant", "Cloak", 2, _list)
check("...enchanting writes the lines, and marks what was added", (phone("dump")["gear"]["Cloak"]["text"].splitlines()[0], len(phone("dump")["gear"]["Cloak"]["added"])),
      ("Tier 2 Rune (crafted, Thorass)", 2))
check("...and the next time it counts what you added", phone("enchanting", "Cloak")["free"], _e["free"] - 10)
_ac = next(p for g in phone("aspects", "Helmet")["groups"] if g["group"] == "Armor" for r in g["rows"] for p in r["picks"])
phone("do:enchant", "Helmet", 0, [["Armor: +1", ""]])
check("...a new AC replaces a better one, and says so", ("even if that's better" in _ac["warn"], phone("dump")["gear"]["Helmet"]["text"]), (True, "+1 AC"))
check("...too many motes: nothing happens", (bool(phone("do:enchant", "Cloak", 0, [["Ability: +1", x] for x in ("Str", "Dex", "Con", "Wis")])),
                                             len(phone("dump")["gear"]["Cloak"]["added"])), (True, 2))
phone("do:crafter", True, 10, 3, False)
check("...someone else's level and tier count", phone("enchanting", "Boots")["free"], 12)

# gear sets, Compare and the level-up guide
import compare as COP
import levelguide as LGP
_b = bardb([("Fighter", 12)])
_b.gear = {"Boots": {"name": "Old boots", "text": "+1 Dex"}}
phone("load", _b.to_json())
phone("do:keep_set", "Old")
phone("do:item", "Boots", "New boots", "", "+3 Dex", {})
_g = phone("gear_sets")
check("Phone gear sets: what's kept, and that the new gear isn't", ([(x["name"], x["worn"], x["info"]) for x in _g["sets"]], _g["kept"]),
      ([("Old", False, "Old boots")], False))
_c = phone("compare", ["set", "Old"])
_row = next(r for s in _c["sections"] for r in s["rows"] if r["label"] == "Dex")
check("...compared with the set: Dex is 2 lower in it", (_c["mode"], _row["diff"], _row["same"], _c["worn"]), ("gear", -2, False, False))
_o = bardb([("Fighter", 10), ("Rogue", 2)])
_o.name = "Other"
_c = phone("compare", ["build", _o.to_json()], "full", False)
_me = R.Build.from_json(phone("dump"))
_want = COP.rows(D, _me, _o, "full")
check("...with another build: the PC's rows and text", ([(s["title"], len(s["rows"])) for s in _c["sections"]], _c["text"][1]),
      ([(t, len(r)) for t, r in _want], COP.text(_want, _me.name, "Other", "full", True)))
check("...it says one has no gear; not with the same gear on both", ("no gear" in _c["say"], "gear" in phone("compare", ["build", _o.to_json()], None, True)["say"]), (True, False))
check("...a Compendium build, without opening it", (bool(phone("compare", ["top", 0])["sections"]), phone("head")["name"]), (True, _me.name))
check("...nothing to compare with an empty build", phone("compare", ["build", R.Build().to_json()])["sections"], [])
phone("do:wear_set", "Old")
check("...wearing the set", (phone("dump")["gear"]["Boots"]["name"], phone("gear_sets")["sets"][0]["worn"]), ("Old boots", True))
phone("do:delete_set", "Old")
check("...deleting it keeps what you wear", (phone("gear_sets")["sets"], phone("dump")["gear"]["Boots"]["name"]), ([], "Old boots"))
_g = phone("guide")
check("Phone level-up guide: the PC's steps", (len(_g["steps"]), _g["done"], _g["text"]), (len(LGP.steps(R.Planner(D, _me))), 0, LGP.as_text(R.Planner(D, _me))))
phone("do:guide_done", 3)
check("...where you are is kept with the build", (phone("guide")["done"], phone("dump")["overrides"]["guide_done"]), (3, 3))
phone("do:guide_done", 0)
check("...and back to the start leaves nothing behind", "guide_done" in phone("dump")["overrides"], False)

# spreadsheets on the phone: the PC's file, and opening one
import base64 as B64
_b = R.Build.from_json(json.loads(json.dumps(_me.to_json())))
_b.notes = "Hi"
phone("load", _b.to_json())
_x = phone("make_sheet", SE.DEFAULT + ["gear_list"])
SE.export(D, _b, _xf, "(phone version)", SE.DEFAULT + ["gear_list"])
check("Phone spreadsheet: the same cells as the PC's", I.tabs_from_file("a.xlsx", B64.b64decode(_x)) == I.tabs_from_file(_xf), True)
phone("load", None)
check("...opened again: one build, with everything", (phone("read_sheet", "a.xlsx", _x), phone("sheet_build", 0)["build"]), ([["Build", 0]], _b.to_json()))
_x = B64.b64encode(b"My Fighter\r\n1,Fighter,Power Attack\r\n2,Fighter,Dodge\r\n").decode()
check("...a .csv: the levels it has", (phone("read_sheet", "x.csv", _x), [l["class"] for l in phone("sheet_build", 0)["build"]["levels"][:3]] != [None] * 3), ([["x", 2]], True))

# a build that stops early, and enchanting before its last level (the user, 2026-12-21: Vorbulk ends at 19, in game he's 17)
_b = bardb([("Fighter", 30)])
_b.levels[24]["feats"] = {"general": 1}
_b.clear_levels(20, 30)
check("Cleared levels 20-30: a level 19 build, nothing left behind", (R.Planner(D, _b).last_level(), _b.last_filled(), _b.levels[24]["feats"]), (19, 19, {}))
check("...it says so, but not as a problem", [(x.kind, x.level) for x in R.Planner(D, _b).problems() if "no class" in x.text], [("info", 20)])
_b.clear_levels(12, 12)
check("...a gap: the levels after it don't count", ([(x.kind, x.level) for x in R.Planner(D, _b).problems() if "no class" in x.text], _b.last_filled()), ([("warning", 12)], 19))
_b = bardb([("Fighter", 19)])
_b.skills = {"Craft Mastery": 22}
phone("load", _b.to_json())
check("Enchanting at the build's last level 19: 18 + tier 2", phone("enchanting", "Cloak")["free"], 22)
check("...at the level Numbers shows, 17: 20 motes, as in game", (phone("enchanting", "Cloak", 0, [], 1, 17)["free"], phone("enchanting", "Cloak")["level"]), (20, 19))
phone("do:enchant_level", 17)
check("...picked in the Enchanter: kept with the build", (phone("enchanting", "Cloak")["free"], phone("dump")["overrides"]["enchant_level"]), (20, 17))
phone("do:clear", 11, 19)
check("...never past the build's last level", (phone("enchanting", "Cloak")["level"], phone("head")["last"], phone("level", 10)["end"]), (10, 10, 10))


# the phone has what the PC has (the user, 2026-12-22: "get mobile up to par with PC before we release 2.0")
import shopping as SHOP
_b = bardb([("Ranger", 20)])
_b.gear = {"Main hand": {"name": "Bow", "base": "Longbow", "text": "Mighty: +4"}, "Cloak": {"name": "Cloak", "text": "+2 AC"}}
phone("load", _b.to_json())
check("Phone shopping list: the PC's", phone("shopping"), SHOP.text(_b, N.Geared(R.Planner(D, _b), 20)))
_r = phone("recipes", "Amulet")
_i = next(x["i"] for x in _r if x["pr"])
check("Phone recipes: the slot's, from gear.recipes(); one fills the slot as the PC's picker does",
      (len(_r), phone("do:recipe", "Amulet", _i), phone("dump")["gear"]["Amulet"]),
      (sum("Amulet" in x.get("slots", []) for x in G.recipes()), None, G.recipe_item(G.recipes()[_i])))
check("Phone Add property: the PC's wording and reading; no weapon kinds on a buff",
      (phone("property", "Ability", "charisma", "2", "", "Amulet"), "Keen" in phone("properties", True)["kinds"],
       "Keen" in phone("properties")["kinds"]),
      ({"line": "Enhancement Bonus: Charisma +2", "reads": "Abilities: Cha +2"}, False, True))
check("...a custom buff's lines read as on the PC", phone("custom_lines", "+2 Attack Bonus\nfoo"),
      [["+2 Attack Bonus", "+2 AB", "ok"], ["foo", "kept as words only: adds no numbers", "words"]])
phone("do:ammo")
check("Phone Create Ammo: arrows for the longbow, as Create Ammunition makes them at 20",
      phone("dump")["gear"]["Ammo"], dict(zip(("name", "text"), G.created_ammo("Arrow", 20)), base="Arrow"))
_t = phone("template", "Ammo", "Stable", 20, None)
_pk = [AT.EMPTY] * (len(_t["slots"]) - 1) + ["Temporary essence: 1d6 Fire"]
_t = phone("template", "Ammo", "Stable", 20, _pk)
phone("do:template", "Ammo", "Stable", 20, _pk)
check("Phone Assembly Template: the lines it adds, kept on the arrows with the template",
      (_t["lines"], _t["bad"], phone("dump")["gear"]["Ammo"]["template"]["lines"], "Piercing" in phone("dump")["gear"]["Ammo"]["text"]),
      (["Damage Bonus: Fire 1d6"], [], ["Damage Bonus: Fire 1d6"], True))
phone("load", _fb.to_json())                       # the PC's legal fix test above
_f = phone("legal_fix")
phone("do:legal_fix")
_bonus4 = lambda: D.feat_name(phone("dump")["levels"][3]["feats"].get("bonus"))
check("Phone Find me a legal fix: the PC's changes, as one change Undo takes back",
      ((_f["before"], _f["after"], _f["changes"]), _bonus4(), phone("undo") or phone("dump") == _fb.to_json()),
      ((_fbef, _faft, _fn), "Weapon Specialization (One-Handed Edged)", True))
_rows = CMP.load("top", D)[0][1]
check("Phone pasted cells: read like a spreadsheet", phone("read_pasted", "\n".join("\t".join(str(c) for c in r) for r in _rows))[0][1],
      I.level_rows(D, _rows))
check("...a Google Sheets link downloads as .xlsx; anything else is refused",
      (phone("sheet_url", "https://docs.google.com/spreadsheets/d/1j-WlmAedkzJnye_oPG_cyNSJFtaPY8ScIG5flp1BV4E/edit#gid=0"),
       "sheet_url" in PH.READS and not CMP.sheet_from_link("hello")),
      ("https://docs.google.com/spreadsheets/d/1j-WlmAedkzJnye_oPG_cyNSJFtaPY8ScIG5flp1BV4E/export?format=xlsx", True))


# the user's PGCC tests, 2026-12-22: slots a day (Cleric, Wizard, Sorcerer 10 with 18), Healing domain Heal +3 once,
# a Wizard's free spells (3 + Int bonus at Wizard 1, then 2 a level) and the level-up's last screens
def _caster10(cls, ab, n=10):
    b = bardb([(cls, n)])
    b.base[ab] = 18 - ((R.Planner(D, b).race() or {}).get("abilities") or {}).get(ab, 0)
    return b


for _cls, _ab, _want in (("Cleric", "Wis", [6, 6, 6, 5, 5, 3]), ("Wizard", "Int", [4, 5, 5, 4, 4, 2]),
                         ("Sorcerer", "Cha", [6, 7, 7, 7, 6, 3])):
    _b = _caster10(_cls, _ab)
    _P = R.Planner(D, _b)
    _bk = SPL.spellbook(D, N.Buffed(_P, 10), N.Geared(_P, 10))[0]
    check(f"PGCC 2026-12-22: {_cls} 10 with {_ab} {_P.abilities(10)[_ab]}: slots a day, spell levels 0-5",
          [_bk["slots"][k][0] for k in range(6)], _want)
_g = {lv: lines for lv, title, lines, _ in LG.steps(R.Planner(D, _caster10("Wizard", "Int", 5)))}
check("PGCC 2026-12-22: a Wizard picks 3 + Int bonus spells at 1 (7 with Int 18), then 2 a level; the familiar comes last",
      (_g[0][-2:], _g[2][-1]), (["  Pick 7 level 1 spells for your spellbook (3 + your Int bonus, with Int 18). You know every cantrip.",
                                 "Familiar: pick its type (the last screen)."],
                                "  Pick 2 new spells for your spellbook, of any spell level you can cast."))
_hm = lambda n: next(v for k, v in N.Numbers(R.Planner(D, bardb([("Ranger", n)])), n).ranger_lines() if k == "Hunter's Mark")
check("PGCC 2026-12-22 (combat log, Ranger 30 vs a human favored enemy): Hunter's Mark +2 damage; +1 below 21",
      [_hm(30).endswith("+2 damage for 3 minutes"), _hm(10).endswith("+1 damage")], [True, True])

# the user's PGCC Druid shapes, 2026-12-22 (character sheets and combat logs)
def _druid(n, buff, totem=None, **base):
    b = bardb([("Druid", n)])
    b.base.update(base)
    b.buffs = {"active": [buff]}
    if totem:
        b.overrides["totem"] = totem
    x = N.Buffed(R.Planner(D, b), n)
    w = DM.weapons(b, x)
    return [x.ac()[0], x.hp()[0], [s[1] for s in x.saves()], x.attack_unarmed()[0]] + ([w[0].name, w[0].hit] if w else [])


_pa = dict(Str=10, Dex=10, Con=10, Int=8, Wis=25, Cha=8)
_js = dict(Str=10, Dex=10, Con=10, Int=10, Wis=19, Cha=10)
check("PGCC 2026-12-22 Druid 21 shapes: AC, HP, saves, AB and the average hit (log)",
      [_druid(21, "Plant shape: Shambling Mound", **_pa), _druid(21, "Plant shape: Fungal Shambler", **_pa),
       _druid(21, "Plant shape: Deep Fungal Shambler", **_pa), _druid(21, "Elemental shape: Earth (Elder)", **_js),
       _druid(21, "Elemental shape: Air (Elder)", **_js)],
      # a Large shape is 1 AB and AC lower than its sheet: the logs rolled +35, +39, +33 and +30
      [[37, 357, [21, 14, 19], 35, "Shambler Slam", 29.5], [33, 336, [20, 10, 19], 39, "Shambler Slam", 33.5],
       [35, 294, [18, 12, 19], 33, "Deep Shambler Slam", 24.5], [19, 378, [22, 6, 16], 30, "Unarmed", 30.0],
       [33, 294, [18, 20, 16], 30, "Unarmed", 24.0]])
check("PGCC 2026-12-22 Druid 15, Bear totem shape: AC 28, AB +21, fists 1d3 + 10 (log: 12, 13, 12, 12)",
      _druid(15, "Totem shape", "Bear", Str=10, Dex=10, Con=10, Int=8, Wis=23, Cha=8)[3:], [21, "Unarmed", 12.0])
check("...and its AC 28", _druid(15, "Totem shape", "Bear", Str=10, Dex=10, Con=10, Int=8, Wis=23, Cha=8)[0], 28)
_hj = dict(Str=10, Dex=10, Con=10, Int=10, Wis=19, Cha=9)
check("PGCC 2026-12-22 Druid 16, Huge Fire / Water / Earth / Air: AC, HP, saves, AB",
      [_druid(16, f"Elemental shape: {s} (Huge)", **_hj)[:4] for s in ("Fire", "Water", "Earth", "Air")],
      [[20, 176, [13, 10, 14], 19], [22, 192, [14, 11, 14], 19], [16, 224, [16, 5, 14], 24], [27, 192, [14, 14, 14], 21]])
check("PGCC 2026-12-22 Druid 20, Elder Fire / Water: AC, HP, saves, AB",
      [_druid(20, f"Elemental shape: {s} (Elder)", **_js)[:4] for s in ("Fire", "Water")],
      [[25, 320, [20, 14, 16], 24], [22, 320, [20, 12, 16], 25]])
check("...Huge Fire: 25 a hit (PGCC logs: 14 normal hits, 24.6 on average)",
      _druid(16, "Elemental shape: Fire (Huge)", **_hj)[4:], ["Unarmed", 25.0])
check("...Elder Fire: about 31 a hit (PGCC logs: 14 normal hits, 24 to 39, 31.8 on average)",
      _druid(20, "Elemental shape: Fire (Elder)", **_js)[4:], ["Unarmed", 31.0])
_ma = dict(Str=10, Dex=10, Con=10, Int=10, Wis=19, Cha=12)
check("PGCC 2026-12-22 Druid 30, Monolithic Air (hasted): AC 43, HP 480, saves 25 / 30 / 21, AB +42 (log; sheet +39)",
      _druid(30, "Elemental shape: Air (Monolithic)", **_ma)[:4], [43, 480, [25, 30, 21], 42])


def _mono(*more):
    b = bardb([("Druid", 30)])
    b.buffs = {"active": ["Elemental shape: Air (Monolithic)"] + list(more)}
    return N.Buffed(R.Planner(D, b), 30)


check("...Haste on top adds no more AC; the shape gets its extra attack either way",
      (_mono("Haste").ac()[0] - _mono().ac()[0], DM.extra_attacks(_mono()).count("Haste"),
       DM.extra_attacks(_mono("Haste")).count("Haste")), (0, 1, 1))
check("PGCC 2026-12-22 Druid 30, Monolithic Fire / Water / Earth: AC, HP, saves, AB (log), average hit (log 44.75 / 37.7 / 31.9)",
      [_druid(30, f"Elemental shape: {s} (Monolithic)", **_ma) for s in ("Fire", "Water", "Earth", "Air")],
      [[30, 600, [29, 22, 21], 37, "Unarmed", 45.0], [29, 540, [27, 19, 21], 36, "Unarmed", 37.0],
       [25, 600, [29, 11, 21], 43, "Unarmed", 33.0], [43, 480, [25, 30, 21], 42, "Unarmed", 22.5]])

# race by race (2026-12-24): every race page read in full and its table compared with what Build Buddy works out
def _wields(race, *weapons, cls="Wizard", blood=None):
    n = _raced(race, cls, 1, blood=blood)
    return [w for w in weapons if n.proficient(_WEAPONS[w])]


_ws = json.load(open(os.path.join(os.path.dirname(os.path.abspath(R.__file__)), "data", "wiki", "weapons.json"), encoding="utf8"))
_ws = _ws.get("weapons", _ws)
_WEAPONS = {k: dict(v, name=k) for k, v in _ws.items()} if isinstance(_ws, dict) else {w["name"]: w for w in _ws}
_some = ("Longsword", "Longbow", "Spear", "Sling", "Trident", "Whip", "Dwarven Waraxe", "Hookhammer")
check("races wield what their proficiency feats say (each feat's game text), not what their name suggests",
      {r: _wields(r, *_some) for r in ("Human", "Moon Elf", "Drow", "Wild Elf", "Aquatic Elf", "Goblin", "Troglodyte",
                                       "Shield Dwarf", "Duergar", "Wild Dwarf", "Rock Gnome", "Svirfneblin")},
      {"Human": [], "Moon Elf": ["Longsword", "Longbow"], "Drow": ["Longsword", "Longbow", "Whip"],
       "Wild Elf": ["Spear", "Sling"], "Aquatic Elf": ["Longbow", "Spear", "Trident"], "Goblin": ["Spear", "Sling"],
       "Troglodyte": ["Spear", "Sling"], "Shield Dwarf": ["Dwarven Waraxe"], "Duergar": ["Dwarven Waraxe"],
       "Wild Dwarf": ["Spear", "Sling"], "Rock Gnome": ["Hookhammer"], "Svirfneblin": ["Hookhammer"]})
check("...a Githzerai has the Monk's weapons whatever its class", _wields("Gith", "Kama", "Shuriken", cls="Cleric", blood="Githzerai"),
      ["Kama", "Shuriken"])


def _may_follow(race, god):
    b = R.Build()
    b.race = D.race_by_name[race]["id"]
    return R.Planner(D, b).deity_race_ok(D.deities[god])


check("Fey can follow elven gods (wiki Category:Race); Kenku can't",
      (_may_follow("Fey", "Corellon Larethian"), _may_follow("Kenku", "Corellon Larethian")), (True, False))
check("extra summon streams and the Yuan-ti's forms show with the race",
      ("Extra summon stream: Air, Water" in _race_block(_raced("Storm Half-Giant"))[0][2],
       "Extra summon stream: Planar, Devil" in _race_block(N.Geared(R.Planner(D, _tmpl("Human", "Tiefling", "Infernal", "LE")), 30))[0][2],
       any("Gold Cobra" in x for x in _race_block(_raced("Yuan-ti Pureblood"))[0][2])), (True, True, True))

# themes (the user, 2026-12-22): Dark stays the default; every theme stays readable
import themes as THM
check("Themes: Dark is the default, with Build Buddy's own colours",
      (THM.DEFAULT, THM.theme("Nope") is THM.THEMES["Dark"], [THM.THEMES["Dark"][k] for k in ("BG", "PANEL", "TEXT", "DIM", "ACCENT")]),
      ("Dark", True, ["#1b1c1e", "#26282b", "#dcdde0", "#8c9099", "#6cc5bc"]))      # teal instead of orange (user, 2026-12-26)
check("...the web page's own colours are Dark's, and Ember keeps the orange",
      ("--accent: " + THM.THEMES["Dark"]["ACCENT"] in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mobile", "style.css"), encoding="utf-8").read(),
       THM.THEMES["Ember"]["ACCENT"]), (True, "#f2a541"))
check("...in every theme, text, hints and problem colours read well on the page and panels (4.5:1), and on buttons",
      [(n, k, s) for n, t in THM.THEMES.items() for k in ("TEXT", "DIM", "ERROR", "WARN", "OK", "INFO", "ACCENT", "READ_OK")
       for s in ("BG", "PANEL") if THM.contrast(t[k], t[s]) < 4.5] +
      [(n, "TEXT", "HOVER_BG") for n, t in THM.THEMES.items() if THM.contrast(t["TEXT"], t["HOVER_BG"]) < 4.5] +
      [(n, "ON_ACCENT", "ACCENT") for n, t in THM.THEMES.items() if THM.contrast(t["ON_ACCENT"], t["ACCENT"]) < 4.5], [])
check("...every theme has every colour", [n for n, t in THM.THEMES.items() if set(THM.NAMES) - set(t)], [])


def phone_refuses(*a):
    try:
        phone(*a)
    except ValueError:
        return True
    return False


check("...only the phone's own calls, and only builds", [phone_refuses("_p"), phone_refuses("change", "set", []), phone_refuses("load", {"x": 1}), phone_refuses("load", [1]),
                                                           phone_refuses("read_sheet", "x.csv", "aGVsbG8="), phone_refuses("read_sheet", "x.xlsx", "aGVsbG8=")], [True] * 6)
_bad = []
for _key in ("top", "other"):
    for _x in phone("compendium", _key)[::6]:
        try:
            phone("from_compendium", _key, _x["i"])
            [phone(s) for s in ("head", "character", "levels", "problems", "numbers", "skills", "gear", "buffs", "spells", "goals", "share_text", "guide", "gear_sets")]
        except Exception as e:
            _bad.append((_x["name"], repr(e)))
check("...every screen opens for Compendium builds", _bad, [])

# Full reading of the class, domain, Skill changes and Feat changes pages, 2026-12-24: what the feats' own game texts promise
_pn = lambda sp, *f, **k: _geared(sp, f, **k)
_ps = [n for n, f in D.feat_by_name.items() if re.match(r"(Greater |Epic )?Pact \(", n)]
check("Pacts give the feats their own texts name", [n for n in _ps for x in R.PACT_FEATS.get(n, [])
      if x.replace("Wild Shape", "Wildshape") not in D.feat_by_name[n]["description"]] +
      [n for n in _ps if re.search(r"gains the [^.]*\bfeats?\b", D.feat_by_name[n]["description"]) and n not in R.PACT_FEATS], [])
check("Greater Pact (Unseelie Fey): Beguiling Influence's +5 Bluff, and Wild Shape opens Shifter",
      (_pn([("Warlock", 30)], "Greater Pact (Unseelie Fey)").skill("Bluff")[0],
       [x.text for x in _pn([("Warlock", 20), ("Shifter", 10)], "Pact (Unseelie Fey)", "Alertness").p.problems()
        if "Wild Shape" in x.text]), (4, []))
check("Epic Pact (Undying): Deathless Mastery with 10 Pale Master levels, not 9 (else it comes at 15)",
      [_pn([("Warlock", 30 - n), ("Pale Master", n)], "Epic Pact (Undying)").has("Deathless Mastery") for n in (9, 10)], [False, True])
check("Dragon Disciple 10: immune to paralysis; not at 9",
      ["Immune to Paralysis (Dragon Disciple)" in _pn([("Sorcerer", 30 - n), ("Dragon Disciple", n)]).other_lines() for n in (10, 9)],
      [True, False])
_dc = _pn([("Cleric", 15), ("Fighter", 15)])
_dc.p.b.domains = ["Death", "Darkness"]
_dc = N.Buffed(R.Planner(D, _dc.p.b), 30)
check("Cleric domains: the power and the Cleric level it needs, from the game's text",
      ([x for x in _dc.domain_lines() if x[0].endswith("power")], "Immune to Darkness spells and effects (Darkness domain)" in _dc.other_lines()),
      ([("Death power", "Death's Touch (5-minute cooldown) - needs Cleric 20"), ("Darkness power", "Darkness (3-minute cooldown)")], True))
_every = _pn([("Cleric", 30)])
_every.p.b.domains = list(D.domains)
check("...all 34 domains have a power", len([x for x in _every.domain_lines() if x[0].endswith("power") and x[1] != "none"]), 34)
_sp = lambda *a, **k: re.search(r"for (\d+) rounds \((\d+)", dict(_pn(*a, **k).sprint_lines())["Sprint"]).groups()
check("Sprint: the wiki's own examples (Fighter / Weapon Master 13 rounds, Sorcerer / Paladin 4, mounted Commoner 5)",
      [_sp([("Fighter", 25), ("Weapon Master", 5)], Con=16)[0], _sp([("Sorcerer", 27), ("Paladin", 3)], Con=16)[0],
       _sp([("Commoner", 30)], Con=10)[1]], ["13", "4", "5"])
check("Studied enemies: Ranger 30 has 8 slots, 11 with a Wis modifier of 3",
      [dict(_pn([("Ranger", 30)], Wis=w).ranger_lines())["Studied enemies"].split()[0] for w in (8, 16)], ["8", "11"])

# Wiki audit (2026-12-25): what the game files said otherwise
_au = R.Build()
_au.race, _au.overrides = D.race_by_name["Minotaur"]["id"], {"bloodline": "Mystic"}
check("Minotaur Mystic: 1 more ECL (bloodlines.2da)", R.Planner(D, _au).bloodline()["ecl"], 1)
check("Vampire: also Venom Immunity and Keen Sense (subraces.2da)",
      {"Venom Immunity", "Keen Sense"} <= set(D.templates["templates"]["Vampire"]["feats"]), True)
_vk = {lv: N.Numbers(R.Planner(D, vig("Cause of Vindication")), lv) for lv in (17, 18, 24)}
check("Vigilante 7 / 8 / 14 (after Fighter 10): Ki Strike 0 / 1 / 2, named so in the unarmed attack",
      ([_vk[lv].ki_strike() for lv in (17, 18, 24)],
       [w for w, v in _vk[18].attack_unarmed()[1] if w.startswith("Ki Strike")]),
      ([0, 1, 2], ["Ki Strike (Vigilante 8 and 14)"]))


def _finn(race, base):
    b = bardb([("Fighter", 30)])
    b.race = D.race_by_name[race]["id"]
    b.base.update({"Dex": 18, "Str": 8})
    b.levels[0]["feats"]["general"] = D.feat_by_name["Weapon Finesse"]["id"]
    b.gear = {"Main hand": {"name": "w", "base": base, "text": ""}}
    return N.Geared(R.Planner(D, b), 30).weapon_attack()


def _fin(race, base):
    return any(w == "Dex (Weapon Finesse)" for w, v in _finn(race, base)["parts"])


check("Weapon Finesse: a Halfling not with a rapier, longsword, scimitar or quarterstaff, yes with a short sword; a Human "
      "with a rapier (baseitems.2da; the item window: 'Finesse Size: Medium')",
      ([_fin("Lightfoot Halfling", x) for x in ("Rapier", "Longsword", "Scimitar", "Quarterstaff", "Short Sword", "Dagger")],
       _fin("Human", "Rapier")), ([False] * 4 + [True] * 2, True))
check("...and the Halfling's rapier says why",
      any("too big for you to finesse" in x for x in _finn("Lightfoot Halfling", "Rapier")["notes"]), True)
check("...a Large creature too with a katana (a smallest size, no largest)", _fin("Ogre", "Katana"), True)
check("Maca: 1d8 (baseitems.2da)", G.weapons()["Maca"]["damage"], "1d8")
_bw = [[x for x in _x.buff_items if x.name.startswith("Bless Weapon")][0].vs for _x in
       (N.Buffed(R.Planner(D, bardb([("Paladin", 30)])), 30, state={"active": ["Bless Weapon (Paladin)"], "cl": c}) for c in (12, 13, 18))]
check("Bless Weapon (Paladin): vs outsiders at caster level 13, dragons at 18 (the spell's text)", [len(x) for x in _bw], [1, 2, 3])
_t0 = next(i for i in _geared([("Wizard", 30)], ["Skill Focus (Lore)"], buffs=["Tenser's Transformation"]).buff_items
           if i.name == "Tenser's Transformation")
check("Tenser's without Transmutation foci: no Str or Dex, Wizard level d6 HP (the spell's text)",
      ([_t0.abilities.get(a, 0) for a in ("Str", "Dex")], _t0.temp_hp), ([0, 0], "30d6"))

# PGCC tests, part A (user, 2026-12-25)
_pk = lambda base, *f: _geared([("Rogue", 30)], f, {"Main hand": base}, {"Parry": 30}).parry_ac()[0]
check("PGCC: Rogue 30, Parry 30: +4 with a dagger or a club, none with a battleaxe without the proficiency",
      [_pk("Dagger"), _pk("Club"), _pk("Battleaxe")], [4, 4, 0])
_pt = lambda *on: _geared([("Rogue", 30)], ["Weapon Proficiency (exotic)"], {"Main hand": "Katana"}, {"Parry": 30}, on)
check("PGCC: a katana with -twohand on has no Parry AC and says why; +4 and 4 more AC with it off",
      ([_pt(*on).parry_ac()[0] for on in ((), ("One-handed (-twohand off)",))],
       _pt("One-handed (-twohand off)").ac()[0] - _pt().ac()[0], any("-twohand is on" in str(x) for x in _pt().ac())),
      ([0, 4], 4, True))
_dv = lambda split, *f: [x.split(" (")[0] for x in _geared(split, ("Divine Might",) + f, {"Main hand": "Greatsword"},
                         buffs=["Divine Might"], Cha=28).weapon_attack("Main hand")["extra"] if "Divine (" in x]
check("PGCC: Divine Might two-handed, Cha +9: 13; Paladin 29 with the Epic Oath of Vengeance 16, and 2 always",
      [_dv([("Paladin", 10), ("Fighter", 20)]), _dv([("Paladin", 29), ("Fighter", 1)], "Epic Oath of Vengeance")],
      [["13 Divine"], ["16 Divine", "2 Divine"]])

# PGCC tests, part B (user, 2026-12-25)
def _tw(lv, n, on):
    b = bardb([("Wizard", 30)])
    for k, x in enumerate(("", "Greater ", "Epic ")[:n]):
        b.levels[k]["feats"][f"x{k}"] = D.feat_by_name[f"{x}Spell Focus (Transmutation)"]["id"]
    b.school, b.buffs = "Transmutation", {"active": ["Tenser's Transformation"] if on else []}
    b.gear = {"Main hand": {"name": "d", "base": "Dagger", "text": ""}}
    return N.Buffed(R.Planner(D, b), lv)


_tg = lambda lv, n: (_tw(lv, n, 1).ab["Str"] - _tw(lv, n, 0).ab["Str"], _tw(lv, n, 1).ab["Dex"] - _tw(lv, n, 0).ab["Dex"],
                     _tw(lv, n, 1).buff_items[0].temp_hp)
check("PGCC: Tenser's for a Transmutation Wizard, 0 to 3 focuses at 12, 12, 15, 21, 30: Str, Dex, HP (all of it with the Epic one)",
      [_tg(*x) for x in ((12, 0), (12, 1), (15, 2), (21, 3), (30, 3))],
      [(0, 0, "12d6"), (1, 1, "12d6"), (2, 2, "15d6"), (4, 4, "126"), (4, 4, "180")])
_ta = lambda lv, on: sum(v for w, v in _tw(lv, 3, on).weapon_attack("Main hand")["parts"])
check("PGCC: ...and its AB with a melee weapon: +14 at Wizard 21, +15 at 30", [_ta(lv, 1) - _ta(lv, 0) for lv in (21, 30)], [14, 15])
_ew20 = bardb([("Fighter", 14), ("Wizard", 6), ("Fighter", 10)])
_ew20.buffs = {"active": ["Elemental Weapon"]}
_ew20 = N.Buffed(R.Planner(D, _ew20), 20).buff_items[0]
check("PGCC: Fighter 14 / Wizard 6, Elemental Weapon goes by character level: +3 attack, 8 fire",
      (_ew20.weapon_attack, _ew20.dmg_bonus), (3, ["8 Fire"]))


def _bless(lv, oath):
    b = bardb([("Paladin", 30)])
    b.gear = {"Main hand": {"name": "d", "base": "Dagger", "text": ""}}
    b.levels[5]["feats"]["x"] = D.feat_by_name[f"Oath of {oath}"]["id"]
    if lv >= 16:
        b.levels[15]["feats"]["x"] = D.feat_by_name[f"Greater Oath of {oath}"]["id"]
    i = next(i for i in N.Buffed(R.Planner(D, b), lv, state={"active": ["Bless Weapon (Paladin)"], "cl": lv}).buff_items
             if i.name == "Bless Weapon (Paladin)")
    return i.weapon_enh, [x.replace(" Divine vs", "").split(" (")[0] for x in i.vs], any("Giths" in x for x in i.vs)


check("PGCC: Bless Weapon with the Oath of Inquisition, Paladin 12, 13, 17, 18: what it hits, and 2d10 from the Greater Oath",
      [_bless(lv, "Inquisition") for lv in (12, 13, 17, 18)],
      [(2, ["2d6 Undead"], False), (2, ["2d6 Undead", "2d6 Outsiders"], True), (3, ["2d10 Undead", "2d10 Outsiders"], True),
       (3, ["2d10 Undead", "2d10 Outsiders", "2d10 Dragons"], True)])
check("...2d6 with another Oath", _bless(18, "Vengeance")[1][0], "2d6 Undead")

_bn = bardb([("Fighter", 7), ("Earthkin Defender", 1)])
_bn.race = D.race_by_name["Shield Dwarf"]["id"]
_bn.levels[7]["feats"]["x"] = D.feat_by_name["Banner"]["id"]
_bn.gear = {"Main hand": {"name": "d", "base": "Dagger", "text": ""}}
_bno, _bnn = (N.Buffed(R.Planner(D, _bn), 8, state={"active": a}) for a in (["Banner (Earthkin Defender)"], []))
check("PGCC: Earthkin Defender's Banner I: +1 AB, saves and skills, 1 Magical damage",
      (sum(v for w, v in _bno.weapon_attack("Main hand")["parts"]) - sum(v for w, v in _bnn.weapon_attack("Main hand")["parts"]),
       _bno.buff_items[0].saves["Will"], _bno.skill("Discipline")[0] - _bnn.skill("Discipline")[0], _bno.buff_items[0].dmg_bonus),
      (1, 1, 1, ["1 Magical"]))

_m7 = bardb([("Monk", 30)])
_m7.race, _m7.alignment = D.race_by_name["Human"]["id"], "LE"
_m7.base.update({"Str": 10, "Dex": 17, "Con": 14, "Int": 14, "Wis": 14, "Cha": 8})
for _k, _f in ((0, "Weapon Finesse"), (0, "Toughness"), (1, "Discipline: Martial (Novice)"), (2, "Discipline: Spiritual (Novice)"),
               (4, "Technique: Thousand Hand Godly Fist"), (6, "Discipline: Martial (Practitioner)")):
    _m7.levels[_k]["feats"][_f] = D.feat_by_name[_f]["id"]
_m7.gear = {"Gloves": {"name": "Gauntlet", "base": "Gauntlet", "text": ""}}
_m7 = N.Geared(R.Planner(D, _m7), 7)
_mu = _m7.unarmed_damage()
check("PGCC: Lawful Evil Monk 7's whole sheet: HP, AC, saves, AB, 2-8 damage, Thousand Hand 1 Divine and 1 Negative",
      (_m7.hp()[0], _m7.ac()[0], [s[1] for s in _m7.saves()], _mu["ab"], _mu["damage"],
       [x.split(" (")[0] for x in _mu["extra"] if "Thousand" in x and "only" not in x]),
      (77, 13, [6, 8, 6], 8, "2d4 +1", ["1 Divine", "1 Negative"]))


def _mfist(lv, *feats):
    b = bardb([("Monk", 30)])
    b.base.update({"Str": 10})
    for k, f in feats:
        b.levels[k]["feats"][f] = D.feat_by_name[f"Discipline: {f}"]["id"]
    return N.Geared(R.Planner(D, b), lv).unarmed_damage()["damage"]


_b13 = ((1, "Body (Novice)"), (2, "Martial (Novice)"), (6, "Body (Practitioner)"), (8, "Martial (Practitioner)"))
check("PGCC: at Monk 13 Body Adept makes it +2, Martial Adept leaves it at +1",
      [_mfist(13, *_b13, (12, x))[-2:] for x in ("Body (Adept)", "Martial (Adept)")], ["+2", "+1"])
check("PGCC: a Monk 7 without Body or Martial has no +1", _mfist(7, (1, "Mind (Novice)"), (6, "Mind (Practitioner)"))[-2:], "+0")
_bm = ((1, "Body (Novice)"), (2, "Martial (Novice)"), (6, "Body (Practitioner)"), (8, "Martial (Practitioner)"))
check("PGCC: +1 unarmed from Ki Strike at Monk 7, still +1 with Martial Practitioner at 9; +1 from Martial alone, none at Novice",
      [_mfist(7, *_bm)[-2:], _mfist(9, *_bm)[-2:], _mfist(7, (1, "Martial (Novice)"), (6, "Martial (Practitioner)"))[-2:],
       _mfist(6, (1, "Martial (Novice)"))[-2:]], ["+1", "+1", "+1", "+0"])

def _sfd(lv, wis):
    b = bardb([("Monk", 30)])
    b.base.update({"Wis": wis})
    b.levels[0]["feats"]["x"] = D.feat_by_name["Stunning Fist"]["id"]
    return N.Geared(R.Planner(D, b), lv).stunning_fist()


check("PGCC: Stunning Fist DC 17 at Monk 11 with Wis 14, 21 at Monk 15 with Wis 18 (the log)", [_sfd(11, 14), _sfd(15, 18)], [17, 21])

def _inv5(lv):
    b = bardb([("Elementalist", 3), ("Paladin", 27)])
    b.race, b.alignment = D.race_by_name["Human"]["id"], "LG"
    b.base.update({"Str": 13, "Dex": 8, "Con": 14, "Int": 14, "Wis": 8, "Cha": 18})
    n = N.Geared(R.Planner(D, b), lv)
    return n.hp()[0], n.ac()[0], [s[1] for s in n.saves()], n.unarmed_damage()["ab"]


check("PGCC: Elementalist 3 / Paladin 1 and 2, Cha 18: no Charisma in the saves; the whole sheet matches",
      [_inv5(4), _inv5(5)], [(36, 9, [5, 0, 2], 3), (48, 9, [6, 0, 2], 4)])

_m28 = {lv: N.Geared(R.Planner(D, rgr("Marksman", gear={"Main hand": {"name": "c", "base": "Light Crossbow", "text": ""}})), lv)
        for lv in (20, 21, 27, 28)}
check("PGCC: Marksman with a light crossbow: 19-20 at Ranger 27, 18-20 at 28; base attack 24",
      [(_m28[lv].weapon_attack()["crit"], dict(_m28[lv].weapon_attack()["parts"])["Base attack bonus"]) for lv in (27, 28)],
      [("19-20 / x2", 24), ("18-20 / x2", 24)])
check("PGCC: Marksman gets Manyshot (21) and no Dual-Wield; Skirmisher has Dual-Wield",
      ([_m28[lv].has("Manyshot") for lv in (20, 21)], _m28[28].has("Dual-Wield"), N.Geared(R.Planner(D, rgr("Skirmisher")), 30).has("Dual-Wield")), ([False, True], False, True))
_mb = rgr("Marksman", gear={"Main hand": {"name": "b", "base": "Longbow", "text": ""}})
check("...and Manyshot is in a Marksman's damage per round with a longbow",
      any("Manyshot" in a.what for a in DM.per_round(_mb, N.Geared(R.Planner(D, _mb), 30), 30).attacks),
      True)

# numbers that were only described in a note (the user, 2026-12-25: "find any more notes that don't actually add anything")
def _nb(split, feats=(), gear=None, buffs=(), level=30, **base):
    b = bardb(split)
    b.base.update(base)
    for i, f in enumerate(feats):
        b.levels[1 + i]["feats"][f"n{i}"] = D.feat_by_name[f]["id"]
    b.gear = gear or {}
    b.buffs = {"active": list(buffs)}
    return N.Buffed(R.Planner(D, b), level)
def _ni(n, name):
    return next(x for x in n.buff_items if x.name == name)
_held = lambda main, off=None: dict({"Main hand": {"name": "m", "base": main, "text": ""}},
                                    **({"Off hand": {"name": "o", "base": off, "text": ""}} if off else {}))
_hl = ["Ranger Path: Highlander"]
_pa = lambda weapon, buff, lv: _ni(_nb([("Ranger", 30)], _hl, _held(weapon), [buff], lv), buff)
check("Highlander, two-handed Power Attack: FE / 3 less penalty and 1% immunity a point at 16, FE / 2 and 2% at 28 (feat text)",
      [(x.ab_bonus, x.immunities[:1]) for x in (_pa("Greatsword", "Power Attack", 15), _pa("Greatsword", "Power Attack", 16),
                                                _pa("Greatsword", "Improved Power Attack", 30), _pa("Longsword", "Power Attack", 30))],
      [(-5, []), (-4, ["Bludgeoning 4%"]), (-7, ["Bludgeoning 14%"]), (-5, [])])
_bt = lambda feats, buffs: _ni(_nb([("Ranger", 30)], feats, _held("Greatsword"), ["Blade Thirst"] + buffs), "Blade Thirst")
check("Blade Thirst heals a Ranger its bonus on every hit; Highlander: x1.5 with Power Attack, 2d8 massive criticals",
      [(x.vampiric, x.weapon_massive) for x in (_bt([], []), _bt(_hl, []), _bt(_hl, ["Power Attack"]))],
      [(5, ""), (5, "2d8"), (7, "2d8")])
_fe = [x for x in _nb([("Ranger", 30)], ["Bane of Enemies"], _held("Greatsword")).weapon_attack()["extra"] if "favored" in x]
check("Favored Enemy +7 (PGCC), Bane of Enemies and Hunter's Mark are damage lines to tick", _fe,
      ["only 7 physical vs your favored enemies (Favored Enemy)", "only 2d6 damage vs your favored enemies (Bane of Enemies)",
       "only Attack +2 vs your favored enemies (Bane of Enemies)", "only 2 physical vs a favored enemy you marked (Hunter's Mark)"])
check("...and a Fighter has none", [x for x in _nb([("Fighter", 30)], [], _held("Greatsword")).weapon_attack()["extra"]
                                    if "favored" in x], [])
def _gt(path, lv):
    n = _nb([("Ranger", 30)], [f"Ranger Path: {path}"], _held("Longsword", "Short Sword"), level=lv)
    a = DM.per_round(n.p.b, n, 20).attacks
    off = [x for x in a if "off hand" in x.what]
    return [(x.ab - off[0].ab, 0 < x.share <= 1) for x in a if "Greater Two-Weapon" in x.what]
check("Greater Two-Weapon Fighting is in the damage a round: -10 at 16, -5 at 24, Skirmishers only",
      [_gt("Skirmisher", 15), _gt("Skirmisher", 16), _gt("Skirmisher", 24), _gt("Marksman", 30)], [[], [(-10, True)], [(-5, True)], []])
check("Sprint: a Skirmisher 21's dodge AC is 1 + FE / 3",
      [_ni(_nb([("Ranger", 30)], ["Ranger Path: Skirmisher"], {}, ["Sprint (Skirmisher 21)"], lv), "Sprint (Skirmisher 21)").ac
       for lv in (20, 21, 30)], [[], [("dodge", 2)], [("dodge", 3)]])
_ws = _nb([("Ranger", 30)], ["Ranger Spec: Wild-Stalker"], _held("Longsword"), ["Predator"])
check("Predator: 20% concealment, a Wild-Stalker 30's 3d6 Improved Sneak Attack",
      (_ws.concealment()[0], [x[:16] for x in _ws.weapon_attack()["extra"] if "sneak" in x]), (20, ["3d6 sneak attack"]))
check("...only for the Wild-Stalker", [x for x in _nb([("Ranger", 30)], [], _held("Longsword"), ["Predator"]).weapon_attack()["extra"]
                                       if "sneak" in x], [])
_shp = lambda buffs: _nb([("Druid", 28), ("Monk", 2)], ["Ki Barrier"], {}, buffs, Wis=20)
check("Polymorphed: no +10 on Bluff and Perform themselves (PGCC 2026-12-28: it is for disguises), no Ki Barrier",
      [_shp(["Totem shape"]).skill(s)[0] - _shp([]).skill(s)[0] for s in ("Bluff", "Perform", "Heal")] +
      [any("Ki Barrier" in w for w, _ in _shp(x).ac()[1]) for x in ([], ["Totem shape"])], [0, 0, 0, True, False])
check("Inspire Courage's regeneration (Knight Protector 10: 6, Valiant: 2) and Epic Second Wind's (10, or 5 under 25% HP)",
      [kbuff(knight(p), "Inspire Courage (Knight)").regen for p in ("Protector", "Valiant")] +
      [_ni(_nb([("Fighter", 30)], [], {}, [x]), x).regen for x in ("Epic Second Wind (HP 25-50%)", "Epic Second Wind (HP under 25%)")],
      [6, 2, 10, 5])
_ps = _nb([("Paladin", 30)], ["Oath of Perseverance"], {}, ["Inspire Courage (Knight)"])
check("The Epic Oath of Perseverance gives Inspire Courage: +2 saves, no regeneration (wiki Paladin page)",
      (_ps.has("Inspire Courage"), _ps.buff_items[0].saves["Will"], _ps.buff_items[0].regen), (True, 2, 0))
_hs = lambda split, feats: _ni(_nb(split, feats, _held("Longsword"), ["Holy Sword"]), "Holy Sword")
check("Holy Sword: +5 and SR 16 for a Paladin, 1d6 vs evil (Vengeance), 5 regeneration (Reckoning), nothing for a Fighter",
      [(x.weapon_enh, x.sr, x.vs, x.regen) for x in (_hs([("Paladin", 30)], ["Oath of Vengeance"]),
                                                     _hs([("Paladin", 30)], ["Oath of Reckoning"]), _hs([("Fighter", 30)], []))],
      [(5, 16, ["1d6 Divine vs Evil"], 0), (5, 16, [], 5), (0, 0, [], 0)])
_oa = "Remove Disease (Oath of the Ancients)"
check("Oath of the Ancients: Remove Disease's barkskin +4, +5 at 26",
      [_ni(_nb([("Paladin", 30)], ["Oath of the Ancients"], {}, [_oa], lv), _oa).ac for lv in (16, 26)],
      [[("natural", 4)], [("natural", 5)]])
_ac = _nb([("Spellsword", 30)], ["Path of the Abjurant Champion"], _held("Longsword", "Small Shield"), ["Imbue Shield: Fire"], Int=18)
_ai = _ni(_ac, "Imbue Shield: Fire")
check("Abjurant Champion 30, Int 18: shield +4, 5/+4, half of Imbue Armor (wiki Spellsword page)",
      (_ai.ac, _ai.dr, _ai.immunities, _ai.resist), ([("shield", 4)], ["5/+4"], ["Fire 15%"], ["Fire 7/-"]))
_ts = lambda split: DM.extra_attacks(_nb(split, [], _held("Longsword"), ["True Strike"]))
check("True Strike: +1 attack a round at 80% Spellsword only",
      ["True Strike" in _ts(x) for x in ([("Spellsword", 24), ("Fighter", 6)], [("Spellsword", 23), ("Fighter", 7)])], [True, False])
def _fs(school, feats):
    n = _nb([("Wizard", 30)], feats)
    n.p.b.school = school
    return BFI.items({"active": ["Shield"]}, n)[0].resist
check("Shield's force resistance: an Abjuration specialist counts as having the next focus (wiki Wizard page)",
      [_fs(s, f) for s, f in (("General", []), ("Abjuration", []), ("Abjuration", ["Greater Spell Focus (Abjuration)"]),
                              ("Abjuration", ["Epic Spell Focus (Abjuration)"]))],
      [["Force 1/-"], ["Force 3/-"], ["Force 12/-"], ["Force 16/-"]])
_dc = _ni(_nb([("Harbinger", 30)], ["Hex of Acedia"], {}, ["Dark Claim on your target (Hex bonuses)"]), "Dark Claim on your target (Hex bonuses)")
check("Hex of Acedia: +2 skills as well as saves (Harbinger 21+)", (_dc.saves["Will"], _dc.skills.get("Discipline")), (2, 2))
_kd = "Deflect (Martial Katas)"
check("Katas: Deflect +2 dodge AC (+3 with Improved Katas), -2 AB",
      [(x.ac, x.ab_bonus) for x in (_ni(_nb([("Monk", 30)], f, {}, [_kd]), _kd) for f in (["Martial Katas"], ["Martial Katas", "Improved Katas"]))],
      [([("dodge", 2)], -2), ([("dodge", 3)], -2)])
check("Tymora's Smile: +2 to all saves", _ni(_nb([("Harper Scout", 5)], [], {}, ["Tymora's Smile"], 5), "Tymora's Smile").saves,
      {"Fort": 2, "Ref": 2, "Will": 2})

# PGCC (user, 2026-12-25): Sun Elf Ranger 28 Highlander, Str 10 Dex 23 Con 12 Wis 14, Bronze Greatsword: sheet AB 26, with Improved
# Power Attack 18 (the two-handed +1 isn't on the sheet beside an AB buff); physical immunity 12%, 14% at Ranger 30
_hi = lambda buffs, lv=28: _nb([("Ranger", 30)], _hl + ["Epic Prowess"], _held("Greatsword"), buffs, lv, Str=10)
_hs = lambda n, hidden: sum(v for w, v in n.weapon_attack()["parts"] if hidden or "not on the sheet" not in w)
check("PGCC: Highlander 28, greatsword: AB 26, 18 with Improved Power Attack", (_hs(_hi([]), True), _hs(_hi(["Improved Power Attack"]), False)), (26, 18))
check("PGCC: ...and +19 in the combat log", _hs(_hi(["Improved Power Attack"]), True), 19)
check("PGCC: ...physical immunity 12% at Ranger 28, 14% at 30",
      [_ni(_hi(["Improved Power Attack"], lv), "Improved Power Attack").immunities for lv in (28, 30)],
      [[f"{t} {v}%" for t in ("Bludgeoning", "Piercing", "Slashing")] for v in (12, 14)])
check("PGCC: a Highlander has Dual-Wield in the feat list", _hi([]).has("Dual-Wield"), True)

# PGCC test 21 (user, 2026-12-25): Human Cleric 6 / Rogue 1, Seeker: "Sneak Attack (+1d6)" and "Improved Sneak Attack II" in the feat
# list; Human Barbarian 10 / Cleric 3, Warpriest: no damage reduction in the log, AC 10 with +1 dodge (Barbarian Dodge)
_t21 = _nb([("Rogue", 1), ("Cleric", 6)], ["Path of the Seeker"], level=7, Str=15, Dex=10, Con=12, Int=14, Wis=17)
check("PGCC test 21: Seeker Cleric 6 / Rogue 1: 3d6 sneak, HP 63, saves 6 / 4 / 8, AC 10",
      (_t21.sneak_dice()[0], _t21.hp()[0], [x[1] for x in _t21.saves()], _t21.ac()[0]), (3, 63, [6, 4, 8], 10))
_t21 = _nb([("Barbarian", 10), ("Cleric", 3)], ["Toughness"], level=13, Str=19, Dex=9, Con=16, Wis=15)
_t21.p.b.levels[10]["feats"]["path"] = D.feat_by_name["Path of the Warpriest"]["id"]
_t21 = N.Buffed(R.Planner(D, _t21.p.b), 13)
check("PGCC test 21: Warpriest Cleric 3 / Barbarian 10: HP 196, saves 13 / 3 / 8, AC 10, no damage reduction",
      (_t21.hp()[0], [x[1] for x in _t21.saves()], _t21.ac()[0], [f for f in _t21.feats if f.startswith("Damage Reduction")]),
      (196, [13, 3, 8], 10, []))

# PGCC test 22 (user, 2026-12-25): Human Wizard 30, Illusion with Epic Spell Focus: "Improved Invisibility [55%]" in the log
_t22 = _nb([("Wizard", 30)], [], level=30, Str=12, Dex=8, Con=16, Int=25, Wis=8, Cha=8).p.b
_t22.school = "Illusion"
for _i, _f in enumerate(("Epic Spell Focus (Illusion)", "Armor Skin")):
    _t22.levels[20 + 3 * _i]["feats"]["x"] = D.feat_by_name[_f]["id"]
_t22.buffs = {"active": ["Improved Invisibility"]}
_t22 = N.Buffed(R.Planner(D, _t22), 30)
check("PGCC test 22: Illusion Wizard 30: Improved Invisibility 55%, HP 210, saves 14 / 10 / 16, AC 11, AB +16/+11",
      (_ni(_t22, "Improved Invisibility").concealment, _t22.hp()[0], [x[1] for x in _t22.saves()], _t22.ac()[0], _t22.attack_unarmed()[2]),
      (55, 210, [14, 10, 16], 11, "+16/+11"))

# PGCC test 22 (user, 2026-12-25): Human Wizard 30, Enchantment with Epic Spell Focus: Good Hope with 0 and 16 Leadership ranks
def _t22e(lead, buffs):
    b = _nb([("Wizard", 30)], [], level=30, Str=12, Dex=8, Con=16, Int=25, Wis=8, Cha=8).p.b
    b.school, b.skills, b.buffs = "Enchantment", {"Leadership": lead}, {"active": buffs}
    b.levels[20]["feats"]["x"] = D.feat_by_name["Epic Spell Focus (Enchantment)"]["id"]
    return N.Buffed(R.Planner(D, b), 30)
_t22x = [(n, _ni(n, "Good Hope")) for n in (_t22e(0, ["Good Hope"]), _t22e(16, ["Good Hope"]))]
check("PGCC test 22: Good Hope: saves 16 / 12 / 18, AB +16/+11; with 16 Leadership 17 / 13 / 19, +17/+12, +3 skills, +1 Magical",
      [([x[1] for x in n.saves()], n.attack_unarmed()[2], g.skills["Lore"], g.dmg_bonus) for n, g in _t22x],
      [([16, 12, 18], "+16/+11", 2, []), ([17, 13, 19], "+17/+12", 3, ["1 Magical"])])

# PGCC test 23 (user, 2026-12-25): Human Warlock 9 with Pact (Unseelie Fey), then 10 with the Greater Pact: sheets and feat lists
_t23 = _nb([("Warlock", 10)], [], level=10, Str=10, Dex=14, Con=14, Int=14, Wis=8, Cha=18).p.b
for _lv, _f in ((5, "Pact (Unseelie Fey)"), (10, "Greater Pact (Unseelie Fey)")):
    _t23.levels[_lv - 1]["feats"]["bonus"] = D.feat_by_name[_f]["id"]
check("PGCC test 23: Unseelie Fey Warlock 9 / 10: Wild Shape with the Pact, Beguiling Influence with the Greater; HP, saves, AC, AB",
      [(n.has("Wild Shape"), n.has("Beguiling Influence"), n.hp()[0], [x[1] for x in n.saves()], n.ac()[0], n.attack_unarmed()[2])
       for n in (N.Geared(R.Planner(D, _t23), lv) for lv in (9, 10))],
      [(True, False, 72, [5, 8, 5], 12, "+8/+3"), (True, True, 80, [5, 9, 6], 12, "+9/+4")])

# PGCC test 24 (user, 2026-12-25): Search isn't a class skill for a Dragon Disciple (the wiki says it is)
check("PGCC test 24: Dragon Disciple: no Search class skill", "Search" in D.class_by_name["Dragon Disciple"]["class_skills"], False)

check("PGCC test 24: Harper Mage: no Use Traps class skill", "Use Traps" in D.class_by_name["Harper Mage"]["class_skills"], False)

# PGCC test 25 (user, 2026-12-25): Human Wizard 7, Str 12, Maca, not proficient: sheet "1-8 + 1 (Critical: 20 / x3)" and AB -4
_t25 = _nb([("Wizard", 7)], ["Iron Will"], _held("Maca"), level=7, Str=12, Dex=8, Con=16, Int=19, Wis=8, Cha=8)
_t25w = _t25.weapon_attack()
check("PGCC test 25: Maca 1d8, not proficient -8 AB; HP 49, saves 5 / 1 / 6, AC 9",
      (_t25w["damage"], _t25w["crit"], sum(v for _, v in _t25w["parts"]), _t25.hp()[0], [x[1] for x in _t25.saves()], _t25.ac()[0]),
      ("1d8 +1", "20 / x3", -4, 49, [5, 1, 6], 9))

# PGCC tests 26 and 30 (user, 2026-12-25): Ogre Fighter 1 and 2, Str 14 Dex 16 Con 17, Toughness: sheet AC 15, 18 with a Barkskin potion
# (the racial +2 stays), katana -3 (Dex, -8 not proficient), unarmed +4; the wolf's hit: "Damage Immunity absorbs 1 point(s)"
def _t26(lv, gear=None, buffs=()):
    b = _nb([("Fighter", 2)], ["Toughness"], gear, buffs, lv).p.b
    b.race, m = D.race_by_name["Ogre"]["id"], D.race_by_name["Ogre"]["abilities"]
    b.levels[0]["feats"], b.levels[1]["feats"] = b.levels[1]["feats"], {}
    b.base = {a: v - m[a] for a, v in dict(Str=14, Dex=16, Con=17, Int=12, Wis=8, Cha=4).items()}
    return N.Buffed(R.Planner(D, b), lv)
_shown = lambda parts: sum(v for w, v in parts if "not on the character sheet" not in w)
check("PGCC test 26: Ogre: AC 15, with a Barkskin potion 18, unarmed +4, katana -3 with Dex (as the sheet shows them); HP 14, saves 5 / 3 / -1",
      (_shown(_t26(1).ac()[1]), _shown(_t26(1, buffs=["Barkskin (potion, +3)"]).ac()[1]), _shown(_t26(1).attack_unarmed()[1]),
       _shown(_t26(2, _held("Katana")).weapon_attack()["parts"]), _t26(1).hp()[0], [x[1] for x in _t26(1).saves()]),
      (15, 18, 4, -3, 14, [5, 3, -1]))
check("PGCC test 26: in combat the Ogre's AC is 1 lower", _t26(1).ac()[0], 14)
check("PGCC test 30: Ogre: physical immunity", _t26(1).immunities()[:1], ["Bludgeoning 5% (Ogre)"])

check("PGCC: an Ogre can't two-hand a katana: 1-10 + 2 at Str 14, with -twohand on or off; a Human can (Str x 1.5)",
      (_t26(2, _held("Katana")).weapon_attack()["damage"], _nb([("Fighter", 2)], [], _held("Katana"), level=2, Str=14).weapon_attack()["damage"]),
      ("1d10 +2", "1d10 +3"))

# weapons a race can't hold, or not together (the user, 2026-12-25: warn beginners; sizes as the user explained them; Monkey Grip: feat text)
def _hold(race, main, off=None, feats=()):
    b = _nb([("Fighter", 30)], feats, _held(main, off)).p.b
    b.race = D.race_by_name[race]["id"]
    return N.Buffed(R.Planner(D, b), 30)
_bad = lambda *a: len(_hold(*a).hand_problems())
check("Hands: fine: Human greatsword; longsword and shield; two short swords; sling and shield; spear and shield; Ogre greatsword and shield; "
      "Ogre Colossal Sword; Halfling longsword, shortbow",
      [_bad("Human", "Greatsword"), _bad("Human", "Longsword", "Large Shield"), _bad("Human", "Short Sword", "Short Sword"),
       _bad("Human", "Sling", "Small Shield"), _bad("Human", "Spear", "Large Shield"), _bad("Ogre", "Greatsword", "Large Shield"),
       _bad("Ogre", "Colossal Sword"), _bad("Lightfoot Halfling", "Longsword"), _bad("Lightfoot Halfling", "Shortbow")], [0] * 9)
check("Hands: warned: Human greatsword and shield, Colossal Sword, longbow and shield, double axe and dagger; Ogre Colossal Sword and shield; "
      "Halfling greatsword, longsword and shield, tower shield",
      [_bad("Human", "Greatsword", "Large Shield"), _bad("Human", "Colossal Sword"), _bad("Human", "Longbow", "Small Shield"),
       _bad("Human", "Double Axe", "Dagger"), _bad("Ogre", "Colossal Sword", "Large Shield"), _bad("Lightfoot Halfling", "Greatsword"),
       _bad("Lightfoot Halfling", "Longsword", "Small Shield"), _bad("Lightfoot Halfling", "Dagger", "Tower Shield")], [1] * 8)
_mg = lambda *a: [v for w, v in _hold(*a, ["Monkey Grip"]).weapon_attack()["parts"] if w == "Monkey Grip"]
check("Monkey Grip: greatsword and shield, or a Colossal Sword, at -2 AB; nothing for a longsword; still no bow with a shield",
      ([_bad(*a, ["Monkey Grip"]) for a in (("Human", "Greatsword", "Large Shield"), ("Human", "Colossal Sword", None),
                                            ("Human", "Longbow", "Small Shield"), ("Human", "Greatsword", "Dagger"))],
       _mg("Human", "Greatsword", "Large Shield"), _mg("Human", "Colossal Sword", None), _mg("Human", "Longsword", "Large Shield")),
      ([0, 0, 1, 1], [-2], [-2], []))
check("Hands: the warning is in the build's Problems, also for a weapon with only a type picked",
      any("needs both hands" in x.text for x in _hold("Human", "Greatsword", "Large Shield").p.problems()), True)

# PGCC test 27 (user, 2026-12-25): a Firbolg is made from a Human in game: level 1 keeps the Human's extra feat and skill points, levels 2
# and 3 (Fighter) give 4 points, and Quick To Master is gone
_t27 = _nb([("Fighter", 3)], [], level=3, Int=10).p.b
_t27.race = D.race_by_name["Firbolg"]["id"]
_t27 = R.Planner(D, _t27)
check("PGCC test 27: Firbolg: 2 general feats at 1, 1 at 3; skill points 20 / 4 / 4; no Quick To Master",
      ([sum(k == "general" for _, k, _c in _t27.slots_at(lv)) for lv in (1, 3)], [_t27.skill_points_at(lv) for lv in (1, 2, 3)],
       D.feat_by_name["Quick To Master"]["id"] in _t27.owned_at(3)), ([2, 1], [20, 4, 4], False))

# PGCC (user, 2026-12-25): that Firbolg at Fighter 3: Str 21 Dex 11 Con 16 Wis 8, Toughness, and Dodge (Dex 13): taken at 1 as a Human. Not legal
# on the game servers (an experienced builder, 2026-12-25)
def _t27b(dodge_at):
    b = _nb([("Fighter", 3)], [], level=3, Str=17, Dex=13, Con=14, Int=10, Wis=8, Cha=12).p.b
    b.race = D.race_by_name["Firbolg"]["id"]
    b.levels[0]["feats"]["general"] = D.feat_by_name["Toughness"]["id"]
    b.levels[dodge_at - 1]["feats"]["race1" if dodge_at == 1 else "general"] = D.feat_by_name["Dodge"]["id"]
    return R.Planner(D, b)
check("A Firbolg with Dex 11 can't have Dodge, also not at 1 as a Human with 13: the PGCC allows it, the game servers delete the character",
      [[(x.kind, "deleted" in x.text) for x in _t27b(lv).problems() if "Dodge" in x.text] for lv in (1, 3)],
      [[("error", True)], [("error", False)]])
_t27n = N.Geared(_t27b(1), 3)
check("PGCC test 27: Firbolg Fighter 3: HP 42, saves 6 / 1 / 0; AC 10 and AB +8 as the sheet shows them",
      (_t27n.hp()[0], [x[1] for x in _t27n.saves()], _shown(_t27n.ac()[1]), _shown(_t27n.attack_unarmed()[1])), (42, [6, 1, 0], 10, 8))
check("Every race in MADE_FROM is a race here", [x for kv in R.MADE_FROM.items() for x in kv if x not in D.race_by_name], [])

# PGCC test 28 (user, 2026-12-25): sheets after picking the bloodline, from the scores bought (30 points each)
def _t28(race, bloodline, *bought):
    b = R.Build()
    b.race, b.base = D.race_by_name[race]["id"], dict(zip(R.ABILITIES, bought))
    b.overrides = {"bloodline": bloodline} if bloodline else {}
    p = R.Planner(D, b)
    return [p.start_abilities()[a] for a in ("Str", "Dex", "Con", "Int", "Wis", "Cha")], p.point_buy_used()
check("PGCC test 28: Orog, before and after Seer (the wiki leaves out Str -2 and Con -2)",
      [_t28("Orog", x, 12, 14, 10, 12, 16, 12) for x in (None, "Seer")], [([14, 14, 12, 12, 12, 12], 30), ([12, 12, 10, 14, 18, 12], 30)])
check("PGCC test 28: Fire Half-Giant, before and after Fire Praetor",
      [_t28("Fire Half-Giant", x, 14, 14, 14, 12, 12, 12) for x in (None, "Fire Praetor")],
      [([18, 12, 16, 12, 12, 10], 30), ([16, 10, 16, 12, 14, 14], 30)])

# PGCC test 29 (user, 2026-12-25): Githyanki Wizard 1 (made from a Half-Elf, all scores bought at 13): sheet and whole feat list
_t29 = _nb([("Wizard", 1)], [], level=1, **{a: 13 for a in R.ABILITIES}).p.b
_t29.race, _t29.overrides = D.race_by_name["Gith"]["id"], {"bloodline": "Githyanki"}
_t29 = N.Geared(R.Planner(D, _t29), 1)
check("PGCC test 29: Githyanki: Str 15; HP 5, AC 11, saves 1 / 1 / 3, AB +2; Martial weapons, Improved Combat Casting, Intimidate affinity",
      (_t29.p.start_abilities()["Str"], _t29.hp()[0], _t29.ac()[0], [x[1] for x in _t29.saves()], _t29.attack_unarmed()[2],
       [_t29.has(f) for f in ("Weapon Proficiency (martial)", "Improved Combat Casting", "Skill Affinity (Intimidate)", "Darkvision")]),
      (15, 5, 11, [1, 1, 3], "+2", [True] * 4))

_t29b = _t29.p.b
_t29b.levels[1]["class"] = D.class_by_name["Wizard"]["id"]
check("PGCC test 29: Githyanki: spell resistance 13 at level 2", N.Geared(R.Planner(D, _t29b), 2).spell_resistance()[0], 13)

# PGCC test 29 (user, 2026-12-25): Githzerai Wizard 1 and 2, Lawful Neutral, all scores bought at 13
_t29z = _nb([("Wizard", 2)], [], level=2, **{a: 13 for a in R.ABILITIES}).p.b
_t29z.race, _t29z.overrides = D.race_by_name["Gith"]["id"], {"bloodline": "Githzerai"}
_t29z = N.Geared(R.Planner(D, _t29z), 2)
check("PGCC test 29: Githzerai: Wis 15; HP 10, AC 11, saves 1 / 1 / 5, AB +2, spell resistance 13; its three feats",
      (_t29z.p.start_abilities()["Wis"], _t29z.hp()[0], _t29z.ac()[0], [x[1] for x in _t29z.saves()], _t29z.attack_unarmed()[2],
       _t29z.spell_resistance()[0], [_t29z.has(f) for f in ("Weapon Proficiency (monk)", "Still Mind (Githzerai)", "Skill Affinity (Concentration)")]),
      (15, 10, 11, [1, 1, 5], "+2", 13, [True] * 3))
def _gith(bl, al):
    b = R.Build()
    b.race, b.overrides, b.alignment = D.race_by_name["Gith"]["id"], {"bloodline": bl}, al
    return any(x.where == "alignment" for x in R.Planner(D, b).race_alignment_problems())
check("Githyanki: not Good; Githzerai: Neutral on one side (wiki; PGCC: Lawful Evil isn't offered Githzerai)",
      [[al for al in ("LG", "NG", "CG", "LN", "TN", "CN", "LE", "NE", "CE") if _gith(bl, al)] for bl in ("Githyanki", "Githzerai")],
      [["LG", "NG", "CG"], ["LG", "CG", "LE", "CE"]])

check("Githzerai: Still Mind counts, +2 vs mind spells (feat text)", [x for x in _t29z.saves_vs() if "ind" in x and "+2" in x] != [], True)

# Every race's and award subrace's alignment rule, against the wiki race pages (2026-12-25); Fey'ri's was missing
def _aligns(race, template=None):
    out = []
    for al in ("LG", "NG", "CG", "LN", "TN", "CN", "LE", "NE", "CE"):
        b = R.Build()
        b.race, b.alignment, b.overrides = D.race_by_name[race]["id"], al, ({"template": template} if template else {})
        if not any(x.where == "alignment" and x.kind == "error" for x in R.Planner(D, b).problems()):
            out.append(al)
    return " ".join(out)
_any, _nong, _evil = "LG NG CG LN TN CN LE NE CE", "LN TN CN LE NE CE", "LE NE CE"
_want = {**dict.fromkeys(("Duergar", "Goblin", "Kobold", "Gnoll", "Orog", "Drow", "Hobgoblin", "Troglodyte", "Minotaur", "Shadovar",
                          "Snow Goblin", "Bugbear"), _nong), **dict.fromkeys(("Ogre", "Yuan-ti Pureblood", "Green Hag"), _evil),
         "Fey": "NG CG TN CN NE CE", "Avariel": "NG CG TN CN NE CE", "Imp": "LE", "Derro": "TN CN NE CE", "Grodd Goblin": "LN TN LE NE"}
check("Race alignments match the wiki", {n: _aligns(n) for n in D.race_by_name if _aligns(n) != _want.get(n, _any)}, {})
check("Award subrace alignments match the wiki (Fey'ri: non-good)",
      {n: _aligns(D.templates["templates"][n].get("bases", ["Human"])[0], n) for n in D.templates["templates"]},
      {**dict.fromkeys(D.templates["templates"], _any), "Fey'ri": _nong, "Durzagon": "LE NE", "Rakshasa": "LE", "Vampire": _evil})

# PGCC tests 31 and 32 (user, 2026-12-25): Drow Wizard with a longsword at 2, 4 and 30: no proficiency penalty; spell resistance stops at 26
_t32 = _nb([("Wizard", 30)], [], level=30, Str=12, Dex=8, Con=16, Int=18, Wis=8, Cha=8).p.b
_t32.race = D.race_by_name["Drow"]["id"]
_t32.gear = {"Main hand": {"name": "Longsword", "base": "Longsword", "text": ""}}
_t32 = {lv: N.Geared(R.Planner(D, _t32), lv) for lv in (2, 4, 30)}
check("PGCC tests 31, 32: Drow Wizard 2 / 4 / 30, longsword: AB, saves and spell resistance",
      [(_shown(n.weapon_attack()["parts"]), [x[1] for x in n.saves()], n.spell_resistance()[0]) for n in _t32.values()],
      [(2, [2, 0, 2], 13), (3, [3, 1, 3], 15), (16, [13, 11, 16], 26)])

# PGCC test 32 (user, 2026-12-25): Wizard 2 Goblin with a spear (no penalty; sheet AC 10, so Small's +1 is hidden) and Aquatic Elf with a
# longsword (-8); the Drow at 30 with a whip (Attack Bonus +2, 4 slashing): no penalty
def _t32w(race, weapon, lv, text="", **base):
    b = _nb([("Wizard", lv)], [], level=lv, **base).p.b
    b.race, b.gear = D.race_by_name[race]["id"], {"Main hand": {"name": weapon, "base": weapon, "text": text}}
    n = N.Geared(R.Planner(D, b), lv)
    w = n.weapon_attack()
    return n.hp()[0], _shown(n.ac()[1]), [x[1] for x in n.saves()], _shown(w["parts"]), w["damage"], bool(w["notes"] and "Not prof" in w["notes"][0])
check("PGCC test 32: Goblin with a spear, as the sheet shows it", _t32w("Goblin", "Spear", 2, Str=12, Dex=8, Con=16, Int=18, Wis=8, Cha=8),
      (14, 10, [3, 0, 2], 1, "1d6 +0", False))
check("PGCC test 32: Aquatic Elf with a longsword: -8", _t32w("Aquatic Elf", "Longsword", 2, Str=12, Dex=8, Con=16, Int=18, Wis=8, Cha=8),
      (16, 9, [4, -1, 2], -6, "1d8 +1", True))
check("PGCC test 32: Drow with a whip: no penalty",
      _t32w("Drow", "Whip", 30, "Attack Bonus: +2\nDamage Bonus: Slashing 4 Damage", Str=12, Dex=8, Con=16, Int=18, Wis=8, Cha=8)[3:],
      (18, "1d2 +1", False))

# PGCC tests 33 and 34 (user, 2026-12-25): Wizard 1 Gloaming, Avariel and Kenku: sheets, skills (no ranks) and feats
def _t33(race, *scores):
    b = _nb([("Wizard", 1)], [], level=1, **dict(zip(("Str", "Dex", "Con", "Int", "Wis", "Cha"), scores))).p.b
    b.race = D.race_by_name[race]["id"]
    n = N.Geared(R.Planner(D, b), 1)
    return n, (n.hp()[0], _shown(n.ac()[1]), [x[1] for x in n.saves()], _shown(n.attack_unarmed()[1]))
_t33g, _t33a, _t33k = _t33("Gloaming", 12, 8, 16, 18, 8, 8), _t33("Avariel", 12, 8, 16, 18, 8, 8), _t33("Kenku", 12, 8, 16, 18, 8, 8)
check("PGCC tests 33, 34: Gloaming, Avariel, Kenku: HP, AC, saves and AB", [x[1] for x in (_t33g, _t33a, _t33k)],
      [(7, 10, [3, 0, 0], 0), (6, 10, [2, 0, 2], 1), (7, 10, [3, 0, 1], 0)])
_t33s = ("Appraise", "Bluff", "Climb", "Concentration", "Craft Mastery", "Discipline", "Heal", "Hide", "Intimidate", "Leadership", "Linguistics",
         "Listen", "Lore", "Move Silently", "Parry", "Perform", "Ride", "Sail", "Search", "Spot", "Taunt")
check("PGCC tests 33, 34: their skills (Gloaming's screenshot stops at Move Silently)",
      [[_shown(dict(x[0].all_skills())[s][1]) for s in _t33s[:k]] for x, k in ((_t33g, 14), (_t33a, 21), (_t33k, 21))],
      [[4, 0, 0, 3, 4, 0, -2, 0, 0, 0, 4, -2, 4, 4],
       [4, -1, 1, 2, 4, 1, 0, 0, -1, -1, 4, 4, 4, 0, 0, -1, 0, 0, 6, 4, -1],
       [4, 3, 0, 3, 4, 0, -1, 2, -1, -1, 4, -1, 4, 2, 0, 4, 0, -1, 6, -1, -1]])
check("PGCC tests 33, 34: a Gloaming isn't immune to sleep, an Avariel is; Hollow Bones: 10% more bludgeoning damage",
      ([x[0].has("Immunity To Sleep") for x in (_t33g, _t33a)],
       [any("Vulnerable: Bludgeoning 10%" in y for y in x[0].other_lines()) for x in (_t33g, _t33a, _t33k)]), ([False, True], [False, True, True]))

# PGCC tests 35 and 36 (user, 2026-12-25): Wizard 2 Green Hag and Imp: sheets, skills, and the Imp's AC 12 in combat (a 11 missed, a 12 hit)
def _t35(race, *scores):
    b = _nb([("Wizard", 2)], [], level=2, **dict(zip(("Str", "Dex", "Con", "Int", "Wis", "Cha"), scores))).p.b
    b.race = D.race_by_name[race]["id"]
    n = N.Geared(R.Planner(D, b), 2)
    return n, (n.hp()[0], _shown(n.ac()[1]), [x[1] for x in n.saves()], _shown(n.attack_unarmed()[1]), n.spell_resistance()[0]), \
        [_shown(dict(n.all_skills())[s][1]) for s in _t33s]
_t35h, _t35i = _t35("Green Hag", 12, 8, 16, 18, 8, 8), _t35("Imp", 12, 8, 16, 18, 8, 8)
check("PGCC test 35: Green Hag's sheet", _t35h[1:], ((14, 8, [3, -2, 3], 2, 16),
      [4, 4, 1, 3, 4, 1, 0, -2, 0, 4, 4, 0, 4, -2, -2, 0, -2, 0, 4, 0, 0]))
check("PGCC test 36: Imp's sheet", _t35i[1:], ((14, 10, [3, 0, 2], 0, 10),
      [4, 1, -1, 3, 4, -1, -1, 0, 1, 1, 4, -1, 4, 0, 0, 1, 0, -1, 4, -1, 1]))
check("PGCC test 36: the Imp's AC in combat is 12: Tiny's +2", _t35i[0].ac()[0], 12)
check("PGCC tests 35, 36: damage reduction, resistance, regeneration; the Hag's Bluff isn't a feat",
      ([any(w in x for x in n.other_lines()) for n, w in ((_t35h[0], "Damage reduction 5/+2"), (_t35i[0], "Damage reduction 5/+1"),
                                                          (_t35i[0], "Fire 20/-"), (_t35i[0], "Regeneration +2"))],
       _t35h[0].has("Greater Skill Affinity (Bluff)")), ([True] * 4, False))

# PGCC test 37 (user, 2026-12-26): Lightfoot Halfling Fighter 2 with Toughness, all bonuses 0 but Int, Wis 2, Cha 3: unarmed +2, sling +3 on
# the sheet and +4 in the log (Small), +2 against a running target
_t37 = _nb([("Fighter", 2)], ["Toughness"], level=2, Str=12, Dex=8, Con=10, Int=15, Wis=14, Cha=16).p.b
_t37.race, _t37.gear = D.race_by_name["Lightfoot Halfling"]["id"], {"Main hand": {"name": "Sling", "base": "Sling", "text": ""}}
_t37 = N.Geared(R.Planner(D, _t37), 2)
_t37w = _t37.weapon_attack()
check("PGCC test 37: Halfling Fighter 2: abilities, HP, AC, saves, unarmed and sling AB, the log's AB",
      ([_t37.p.start_abilities()[a] for a in ("Str", "Dex", "Con", "Int", "Wis", "Cha")], _t37.hp()[0], _shown(_t37.ac()[1]),
       [x[1] for x in _t37.saves()], _shown(_t37.attack_unarmed()[1]), _shown(_t37w["parts"]), _t37w["ab"], _t37w["damage"]),
      ([10, 10, 10, 15, 14, 16], 22, 10, [4, 1, 3], 2, 3, 4, "1d4 +0"))
def _t37x(base):
    b = _t37.p.b
    b.gear = {"Main hand": {"name": base, "base": base, "text": ""}}
    w = N.Geared(R.Planner(D, b), 2).weapon_attack()
    return _shown(w["parts"]), w["ab"]
check("PGCC test 37: sling, darts and throwing axes: +3 on the sheet, +4 in the log", [_t37x(x) for x in ("Sling", "Dart", "Throwing Axe")], [(3, 4)] * 3)
check("PGCC test 37: its skills", [_shown(dict(_t37.all_skills())[s][1]) for s in _t33s],
      [2, 3, 0, 0, 2, 0, 2, 0, 3, 3, 2, 4, 2, 2, 0, 3, 0, 2, 2, 2, 3])
def _close(*feats):
    b = _nb([("Fighter", 2)], list(feats), level=2).p.b
    b.gear = {"Main hand": {"name": "Sling", "base": "Sling", "text": ""}}
    return any("-4 AB in melee range" in x for x in N.Geared(R.Planner(D, b), 2).weapon_attack()["notes"])
check("...and shooting in melee is noted as -4, unless you have Point Blank Shot", (_close(), _close("Point Blank Shot")), (True, False))

# PGCC test 38 (user, 2026-12-26): Rakshasa made from a Shield Dwarf, Fighter 2 with Toughness, no skill ranks
_t38 = _nb([("Fighter", 2)], ["Toughness"], level=2, Str=17, Dex=13, Con=14, Int=14, Wis=8, Cha=8).p.b
_t38.race, _t38.overrides, _t38.alignment = D.race_by_name["Shield Dwarf"]["id"], {"template": "Rakshasa"}, "LE"
_t38 = N.Geared(R.Planner(D, _t38), 2)
check("PGCC test 38: Rakshasa: abilities, HP, AC, saves, AB, spell resistance; Listen and Spot affinity, Keen Sense",
      ([_t38.p.start_abilities()[a] for a in ("Str", "Dex", "Con", "Int", "Wis", "Cha")], _t38.hp()[0], _t38.ac()[0],
       [x[1] for x in _t38.saves()], _t38.attack_unarmed()[2], _t38.spell_resistance()[0],
       [_t38.has(f) for f in ("Skill Affinity (Listen)", "Skill Affinity (Spot)", "Keen Sense", "Expert Skill Affinity (Bluff)")]),
      ([17, 15, 16, 14, 8, 8], 28, 12, [6, 2, -1], "+5", 26, [True] * 4))
check("PGCC test 38: the Rakshasa's skills", [_shown(dict(_t38.all_skills())[s][1]) for s in _t33s],
      [2, 7, 3, 3, 2, 3, -1, 2, -1, -1, 2, 1, 4, 2, 2, -1, 2, -1, 4, 1, -1])

# PGCC test 38 (user, 2026-12-26): Vampire made from a Human, Fighter 2 with Toughness, no skill ranks: Str and Dex +1 (Vampire Abilities)
_t38v = _nb([("Fighter", 2)], ["Toughness"], level=2, Str=17, Dex=13, Con=14, Int=14, Wis=8, Cha=8).p.b
_t38v.race, _t38v.overrides, _t38v.alignment = D.race_by_name["Human"]["id"], {"template": "Vampire"}, "LE"
_t38v = N.Geared(R.Planner(D, _t38v), 2)
check("PGCC test 38: Vampire: HP, AC, saves, AB; Venom Immunity, Keen Sense, Darkvision and a Human's Quick To Master",
      (_t38v.hp()[0], _t38v.ac()[0], [x[1] for x in _t38v.saves()], _t38v.attack_unarmed()[2],
       [_t38v.has(f) for f in ("Venom Immunity", "Keen Sense", "Darkvision", "Vampire Menu", "Quick To Master")]),
      (26, 12, [5, 2, -1], "+6", [True] * 5))
check("PGCC test 38: the Vampire's skills", [_shown(dict(_t38v.all_skills())[s][1]) for s in _t33s],
      [2, -1, 4, 2, 2, 4, -1, 2, -1, -1, 2, -1, 2, 2, 2, -1, 2, -1, 2, -1, -1])

# PGCC (user, 2026-12-26): Wild Dwarf Hemomancer 2, Dex 10: sheet AC 10 and AB +2; a rat's 10 missed 4 times and its 11 hit 4 times, so
# Small's hidden +1 AC comes with the Small Stature feat, though the race's look in the files is Medium
_wd = R.Build()
_wd.race, _wd.alignment = D.race_by_name["Wild Dwarf"]["id"], "NE"
for _lv in _wd.levels[:2]:
    _lv["class"] = D.class_by_name["Hemomancer"]["id"]
_wd.base.update(Str=13, Dex=10, Con=12, Int=14, Wis=8, Cha=17)
_wd = N.Geared(R.Planner(D, _wd), 2)
check("PGCC: Wild Dwarf Hemomancer 2: HP 16, real AC 11, saves 5 / 0 / 2, +4 vs disease (the log's 9)",
      (_wd.hp()[0], _wd.ac()[0], [x[1] for x in _wd.saves()], "+4 vs Disease (Wild Dwarf)" in _wd.saves_vs()), (16, 11, [5, 0, 2], True))

# PGCC (user, 2026-12-26): the Green Hag of test 35 (Dex 6, sheet AC 8): a rat's 7 missed twice and its 8 hit 6 times: no hidden size
# penalty, though her look in the files is Large
check("PGCC: a Green Hag's AC in combat is 8 at Dex 6: Medium, no size penalty", _t35h[0].ac()[0], 8)

# tools/arelith_snapshot.py: comparing two snapshots of Arelith's files, on made-up ones (no game files needed)
_tools = os.path.join(os.path.dirname(os.path.abspath(R.__file__)), "tools")
if os.path.exists(os.path.join(_tools, "arelith_snapshot.py")):
    import struct
    sys.path.insert(0, _tools)
    import arelith_snapshot as AS

    def _tlk(*texts):
        out, body = b"", b""
        for x in texts:
            x = x.encode("cp1252")
            out, body = out + struct.pack("<I16sIIIIf", 1, b"", 0, 0, len(body), len(x), 0.0), body + x
        return b"TLK V3.0" + struct.pack("<III", 0, len(texts), 20 + len(out)) + out + body

    def _2da(*lines):
        return "\r\n".join(("2DA V2.0", "") + lines).encode()

    _c = AS.g.CUSTOM_TLK
    _feat = ("   LABEL FEAT DESCRIPTION ICON MINDEX", f"0 Dodge {_c} {_c + 1} i1 13", f"1 Aim {_c + 2} {_c + 3} i2 ****", "2 **** **** **** **** ****")
    _monk = ("   FeatLabel FeatIndex List GrantedOnLevel", "0 a 0 3 1", "1 b 1 3 2")
    _snap = lambda feat, monk, tlk, **more: AS.Snapshot({"arelith/feat.2da": _2da(*feat), "arelith/cls_feat_monk.2da": _2da(*monk),
                                                         "arelith.tlk": _tlk(*tlk), **more})
    _txt = ("Dodge", "Gives +1 AC.", "Good Aim", "Gives +1 attack.", "A menu text")
    _s1 = _snap(_feat, _monk, _txt)
    check("snapshots: the same files give no changes", [t for _, t in AS.compare(_s1, _snap(_feat, _monk, _txt))[0]], [[], []])
    _s2 = _snap((_feat[0], f"0 Dodge {_c} {_c + 1} i9 15", _feat[2], f"2 New {_c + 5} {_c + 6} i3 11"), (_monk[0], "0 b 1 3 4"),
                ("Dodge", "Gives +1 AC.", "Good Aim", "Gives +2 attack.", "Another menu text", "Lucky Shot", "Hits more."),
                **{"arelith/placeables.2da": _2da("  Label", "0 x")})
    _out, _looks, _visual = AS.compare(_s1, _s2)
    check("snapshots: a changed number, a text changed in place, a new feat, a feat taken from a class and one moved to another level",
          dict(_out[0][1]),
          {"cls_feat_monk": ["CHANGED: Good Aim, at level 4", "    GrantedOnLevel: 2 -> 4", "REMOVED: Dodge, at level 1"],
           "Feats (feat)": ["CHANGED: Dodge (row 0)", "    MINDEX: 13 -> 15", "CHANGED: Good Aim (row 1)",
                            '    DESCRIPTION: "Gives +1 attack." -> "Gives +2 attack."', "NEW: Lucky Shot (row 2)", "    Hits more.",
                            "    MINDEX: 11"]})
    check("snapshots: other texts are listed too; looks are only counted", (_out[2][1][0][1], _looks, _visual),
          (["Text 4:", "    - A menu text", "    + Another menu text"], 1, ["placeables"]))

# ---- maker.py: Build Buddy makes a build
import maker as MK
_mkh = MK.Habits(D)
_mkc = lambda *runs: [D.class_by_name[n]["id"] for n, k in runs for _ in range(k)]


def _made(main, style, runs, stats=0, **kw):
    j = MK.Judge(D, _mkh, main, style, **kw)
    m = MK.Maker(D, j)
    got = m.whole(_mkc(*runs), MK.start_stats(style)[stats], True)
    if not got:
        return None
    m.tidy(got[1])
    p = R.Planner(D, got[1])
    return got[1], j.measure(got[1]), [x.text for x in p.problems() if x.kind == "error" or "Empty" in x.text], {D.feat_name(f) for f in p.owned_at(30)}


_mb, _mm, _me, _mf = _made("Rogue", "dual", (("Rogue", 13), ("Fighter", 5), ("Rogue", 12)))
check("maker: a two-weapon Rogue 25 / Fighter 5 is legal, with every feat slot used", _me, [])
check("...it learns two-weapon fighting and what Fighter 4 is for", {"Two-Weapon Fighting", "Ambidexterity",
      "Epic Weapon Specialization (One-Handed Edged)"} <= _mf, True)
check("...sneak attacks count in its damage", _mm["sneak"] > _mm["plain"] + 50, True)
_mb, _mm, _me, _mf = _made("Fighter", "twohand", (("Fighter", 12), ("Weapon Master", 7), ("Fighter", 11)), 1)
check("maker: Weapon Master's entry feats and skill, and its Weapon of Choice for the weapon in hand",
      (_me, {"Whirlwind Attack", "Weapon of Choice (Falchion)"} <= _mf, _mb.skills["Intimidate"] >= 4), ([], True, True))
check("...no feats for other weapons", [f for f in _mf if f.startswith(("Weapon Specialization", "Epic Weapon Focus")) and "Two-Handed" not in f], [])
check("...and it wears the heaviest armour, even where that barely matters", _mb.gear["Armour"]["base"], 8)
check("maker: Dex 10 can't become a Weapon Master", _made("Fighter", "twohand", (("Fighter", 12), ("Weapon Master", 7), ("Fighter", 11))), None)
_mb, _mm, _me, _mf = _made("Warlock", "blast", (("Warlock", 30),), pact="Star")
check("maker: a Warlock finds room for an Epic Pact and Precision Blast, with one pact only",
      (_me, {"Epic Pact (Star)", "Precision Blast"} <= _mf, len([f for f in _mf if f.startswith("Pact (")])), ([], True, 1))
_mb = R.Build()
_mb.race = D.race_by_name["Human"]["id"]
for _i, _c in enumerate(_mkc(("Warlock", 25), ("Paladin", 5))):
    _mb.levels[_i]["class"] = _c
check("maker: no alignment allows a Warlock Paladin", MK.set_alignment(D, _mb), False)

# Wild Shape's animals (Arelith's polymorph.2da and the base game's claws, 2026-12-28)
def _wild(n, buff, gear=None, feats=(), more=(), totem=None, **base):
    b = bardb([("Druid", n)])
    b.base.update(base)
    b.gear = {k: ({"text": v} if isinstance(v, str) else v) for k, v in (gear or {}).items()}
    b.buffs = {"active": [buff] + list(more)}
    if totem:
        b.overrides["totem"] = totem
    x = N.Buffed(R.Planner(D, b), n)
    x.feats |= set(feats)
    return x, DM.weapons(b, x)


_j10 = dict(Str=10, Dex=10, Con=10, Int=10, Wis=14, Cha=10)
_w11, _w12 = _wild(11, "Animal shape: Bear", **_j10), _wild(12, "Animal shape: Bear", **_j10)
check("Animal shapes: a Druid 11's Brown Bear, a Druid 12's Dire Brown Bear (abilities, AC, temporary HP, AB, claws)",
      [([x.ab[a] for a in ("Str", "Dex", "Con")], x.ac()[0], x.temp_hp(), x.attack_unarmed()[0], w[0].name, w[0].hit) for x, w in (_w11, _w12)],
      [([27, 13, 19], 12, ["10 (Animal shape: Bear)"], 15, "Claws and bite", 10.5),
       ([31, 13, 19], 15, ["40 (Animal shape: Bear)"], 18, "Claws and bite", 14.5)])
import shapes as SHP
_an = dict(Str=12, Dex=8, Con=16, Int=14, Wis=19, Cha=8)
_wa = [_wild(12, f"Animal shape: {s}", feats=("Weapon Finesse",), **_an) for s in ("Bear", "Badger", "Panther", "Wolf", "Boar")]
check("PGCC 2026-12-28, Druid 12 as a Dire Bear, Badger, Panther, Wolf and Boar: abilities, AC and AB from the log (sheet 16, 23, 20, 20, 20; +19, +12, +16, +16, +17), HP, saves, hit",
      [([x.ab[a] for a in ("Str", "Dex", "Con")], x.ac()[0], x.attack_unarmed()[2], x.hp()[0], [s[1] for s in x.saves()], w[0].wa["damage"]) for x, w in _wa],
      [([31, 13, 19], 15, "+18/+13", 144, [12, 5, 12], "1d8 +10"), ([14, 17, 19], 24, "+13/+8", 144, [12, 7, 12], "1d8 +2"),
       ([25, 15, 17], 20, "+16/+11", 132, [11, 6, 12], "1d8 +7"), ([25, 15, 17], 19, "+15/+10", 132, [11, 6, 12], "1d8 +7"),
       ([27, 10, 17], 20, "+17/+12", 132, [11, 4, 12], "1d8 +8")])
check("...a shape's +10 is for disguises, not Bluff or Perform", [_wa[2][0].skill(s)[0] for s in ("Bluff", "Perform")], [-1, -1])
check("...a shape's size replaces the race's", [(SHP.SIZE.get(f, "Medium"), SHP.SIZE_MOD[SHP.SIZE.get(f, "Medium")]) for f in
      ("Badger", "Dire Wolf", "Dire Panther", "Air (Elder)")], [("Tiny", 2), ("Large", -1), ("Medium", 0), ("Medium", 0)])
_wg = {"Armour": {"base": "8", "text": "+3 AC\n+2 Str\n+2 Con"}, "Helmet": "+4 AC\n+3 Str", "Off hand": {"base": "Small Shield", "text": "+1 AC"},
       "Gloves": "+5 Str", "Belt": "+1 Str", "Boots": "+5 AC", "Ring 1": "+2 Con", "Cloak": "+2 Str"}
_wg = {k: v for k, v in _wg.items() if k in __import__("gear").SLOTS}
_ws, _wt = _wild(30, "Animal shape: Boar", _wg, **_j10)[0], _wild(30, "Totem shape", _wg, **_j10)[0]
check("In an animal shape only armour, helmet and shield count: the highest of each, all AC one deflection bonus (wiki Druid page)",
      ([_ws.ab[a] for a in ("Str", "Con")], _ws.ac()[0], [p for p in _ws.ac()[1] if "Deflection" in p[0]]),
      ([30, 19], 24, [("Deflection (Merged gear)", 4)]))
check("...the totem shape merges rings, cloak and boots too, never the gloves",
      ([_wt.ab[a] for a in ("Str", "Con")], [p for p in _wt.ac()[1] if "Deflection" in p[0]]), ([41, 40], [("Deflection (Merged gear)", 5)]))
check("Claws don't use unarmed feats, a totem's fists do",
      [_wild(30, s, feats=("Weapon Focus (Unarmed)",), **_j10)[0].attack_unarmed()[0] - _wild(30, s, **_j10)[0].attack_unarmed()[0]
       for s in ("Animal shape: Wolf", "Totem shape")], [0, 1])
_wc = _wild(20, "Animal shape: Badger", {"Main hand": {"base": "Longsword", "text": "Enhancement Bonus: +5"}}, more=["Bull's Strength"], **_j10)
check("A sword in hand isn't used while shaped; a spell's Str still adds", ([w.name for w in _wc[1]], _wc[0].ab["Str"] > 14), (["Claws and bite"], True))

# animal companions: real ones, before the Ranger's changes (HP, AC, Str, Dex, Con, sheet AB, Fort, Ref, Will)
import companions as CP
def _comp(a, lv):
    c = CP.Companion(a, lv)
    # these lists are from before every companion had Tumble; the badger's was there from 22 on
    return (c.hp, c.ac - (0 if a == "Badger" else c.tumble), c.ab["Str"], c.ab["Dex"], c.ab["Con"], c.bab + c.mods["Dex" if c.finesse else "Str"], *c.saves.values())


check("The app, page, guide and README say Claude Code wrote all the code, and none links the removed forum thread",
      [("wrote all of" in " ".join(t.split()), "t=51253" in t) for t in
       (open(os.path.join(HERE, f), encoding="utf-8").read() for f in
        ("sharetext.py", "mobile/app.js", "Build Buddy - How to use.txt", "tools/make_guide_pdf.py", "README.md"))], [(True, False)] * 5)
# the damage graph (compare.graph)
_ga, _gb = CO.GO.clone(_ca), CO.GO.clone(_ca)
_gb.gear = {"Main hand": {"base": "Longsword", "text": "Damage Bonus: Cold 1d6 Damage\nDamage Bonus: Fire 2d6 Damage"}}
_gg, _gs = CO.graph(D, _ga, _gb, "gear"), CO.Side(D, _ga, "gear")
_gh = DM.weapons(_gs.b, _gs.armed, ticks=False)
check("Damage graph: every AC from 20 to 80, each the same as the damage round's own answer", (_gg["acs"], _gg["a"]),
      (list(range(20, 81)), [DM.per_round(_gs.b, _gs.armed, ac, held=_gh).total for ac in range(20, 81)]))
check("...more damage never does less, higher AC never takes more", (all(x <= y for x, y in zip(_gg["a"], _gg["b"])),
      all(x >= y for x, y in zip(_gg["a"], _gg["a"][1:]))), (True, True))
check("...a build with itself is about the same everywhere", CO.graph(D, _ga, _ga, "gear")["say"], "They do about the same damage at every AC shown.")
check("...says where one overtakes the other", CO.overtakes([40, 41, 42, 43], [9, 7, 5, 1], [5, 5, 5, 4]),
      "AC 40 to 41: yours does more. AC 42: they're about the same. AC 43: the other one does more.")
check("...and who's ahead when it's always the same one", [CO.overtakes([40, 41], [9, 7], [5, y]) for y in (5, 7)],
      ["Yours does more damage at every AC shown.", "Yours does the same or more damage at every AC shown."])
check("...a shape whose damage isn't covered isn't drawn", CO.overtakes([40], None, [5]), "Yours can't be drawn: that shape's damage isn't covered yet.")
check("...says when a build has no weapon and one is made up", [bool(CO.graph(D, _ga, x, "gear")["guess"]) for x in (_ga, _cw)], [False, True])
check("...lower ACs for low levels", [(x[0], x[-1]) for x in (CO.graph_acs(5, 8), CO.graph_acs(5, 30))], [(10, 50), (20, 80)])
check("...round numbers up the side", [CO.scale(x) for x in (0, 4.2, 61, 125)], [[0, 1], [0, 1, 2, 3, 4, 5], [0, 20, 40, 60, 80], [0, 50, 100, 150]])
_gr = R.Build.from_json(json.loads(json.dumps(_ca.to_json())))
_gr.levels = [dict(x, **{"class": next(k for k, c in D.classes.items() if c["name"] == "Rogue"), "feats": {}}) for x in _gr.levels]
_g0, _g1 = (CO.graph(D, _gr, _ga, "gear", s) for s in (False, True))
check("...sneak attack only when it's ticked, once on a critical", (_g0["sneaks"], _g1["a"][0] > _g0["a"][0] + 20), (True, True))
# the target's concealment and Blind-Fight (feat text: one reroll; combat logs, December 2026: rolled on every attack)
class _Bf:
    """The same numbers with or without Blind-Fight."""
    def __init__(self, n, yes): self._n, self._yes = n, yes
    def has(self, f): return self._yes if f == "Blind-Fight" else self._n.has(f)
    def __getattr__(self, k): return getattr(self._n, k)
_bn, _by = (_Bf(_gs.armed, y) for y in (False, True))
_cr = lambda n, c, ac=50: DM.per_round(_gs.b, n, ac, held=_gh, conceal=c)
check("Concealment 50%: half the attacks are lost, a quarter with Blind-Fight, none at 0%",
      [round(_cr(n, c).total / _cr(n, 0).total, 6) for n, c in ((_bn, 50), (_by, 50), (_bn, 20), (_by, 20), (_by, 0))], [0.5, 0.75, 0.8, 0.96, 1.0])
check("...it stops natural 20s and criticals the same", [round(x, 6) for x in (_cr(_by, 50, 200).attacks[0].hits, _cr(_by, 50, 20).attacks[0].crits / _cr(_by, 0, 20).attacks[0].crits)], [0.0375, 0.75])
check("...saved with the build, and builds saved before it have none", (lambda b: (DM.save_setup(b, 55, [], 50), DM.setup(R.Build.from_json(b.to_json())), DM.target_concealment(R.Build.from_json(b.to_json())),
      DM.target_concealment(R.Build.from_json(_db.to_json())))[1:])(CO.GO.clone(_ga)), ((55, []), 50, 0))
check("...says what Blind-Fight does for you, or would do", (DM.about_concealment(_by, 50), DM.about_concealment(_bn, 50), DM.about_concealment(_by, 0)),
      ("Blind-Fight rerolls the 50% concealment, so 75% of your attacks get past it.",
       "50% concealment stops 50% of your attacks. With the Blind-Fight feat it would stop only 25%.", ""))
_g50 = CO.graph(D, _ga, _gb, "gear", conceal=50)
check("...the damage graph counts it, by each build's own Blind-Fight, and always starts at 0", (_g50["a"], _g50["conceal"], CO.graph(D, *[(DM.save_setup(x, 55, [], 50), x)[1] for x in (CO.GO.clone(_ga), _gb)], "gear")["conceal"]),
      (DM.best_rounds(_gs.b, _gs.armed, _g50["acs"], conceal=50), 50, 0))
check("...and says who has Blind-Fight", [CO.blind_fight(x, y).split(",")[0] for x in (_by, _bn) for y in (_by, _bn)],
      ["Both have Blind-Fight", "Yours has Blind-Fight", "The other one has Blind-Fight", "Neither has Blind-Fight"])
# PGCC test 2027-01-02: 26 of 106 longbow shots lost to 50% concealment with Blind-Fight, so the reroll works at range
_lb = CO.GO.clone(_ga)
_lb.gear = {"Main hand": {"base": "Longbow", "text": ""}}
_ln = CO.Side(D, _lb, "gear").armed
_lr = [DM.per_round(_lb, _Bf(_ln, True), 30, conceal=c).attacks[0].hits for c in (0, 50)]
check("...Blind-Fight rerolls it for a bow too: about 25% lost, as in the PGCC", (round(1 - _lr[1] / _lr[0], 4), abs(26 / 106 - 0.25) < 0.01), (0.25, True))
# how often you're hit (damage.Taken)
class _Def:
    """A build with this AC, concealment and maybe Epic Dodge."""
    def __init__(self, ac, conceal=0, ranged=0, dodge=False): self._x = ac, conceal, ranged, dodge
    def ac(self): return self._x[0], [], []
    def concealment(self): return self._x[1], "Displacement"
    def ranged_concealment(self): return max((self._x[2], "Empty Body"), self.concealment())
    def has(self, f): return f == "Epic Dodge" and self._x[3]
    def stature(self): return []
_t0, _t50, _td = DM.Taken(_Def(55), 50), DM.Taken(_Def(55, 50), 50), DM.Taken(_Def(55, 0, 80, True), 50)
check("AB 50 against AC 55 hits 80%, 55%, 30% and 5% of the time", [round(x[1], 4) for x in _t0.rows], [0.8, 0.55, 0.3, 0.05])
check("...half of that against 50% concealment, three quarters with Blind-Fight", [tuple(round(y, 4) for y in x[1:]) for x in _t50.rows[:2]], [(0.4, 0.6), (0.275, 0.4125)])
check("...Epic Dodge takes the first hit of the round away", (round(_t0.average(), 3), round(_td.average(), 3)), (1.7, 0.76))
check("...says which AB only hits on a 20, and ranged concealment when there's more of it", (DM.chances(35, 55, 21)[0], DM.chances(36, 55, 21)[0], "AB 35 or less" in _t0.lines()[0],
      [any("ranged attacks it's 80%" in x for x in t.lines()) for t in (_t50, _td)]), (0.05, 0.1, True, [False, True]))
_eb = CO.GO.clone(_ga)
DM.save_enemy_ab(_eb, 50)
check("...the enemy's AB is saved with the build, and Compare shows it then", (DM.enemy_ab(R.Build.from_json(_eb.to_json())), DM.enemy_ab(_ga),
      [any("first attack hits you" in r.label for _, rs in CO.rows(D, x, _gb, "gear") for r in rs) for x in (_eb, _ga)]), (50, None, [True, False]))
check("Concealment that only works against ranged attacks is read from buffs", (_inv.concealment()[0], _inv.ranged_concealment()[0]), (0, 50))
# debuffs on the enemy (debuffs.py)
import debuffs as DB
def _dbn(split, feats=(), perform=0, wis=8):
    """(build, numbers) for these classes, with these feats put in at their last levels."""
    b = CO.GO.clone(_ga)
    ids = {c["name"]: k for k, c in D.classes.items()}
    order = [c for c, k in split for _ in range(k)]
    b.levels = [dict(x, **{"class": ids[c], "feats": {}}) for x, c in zip(b.levels, order)]
    for i, f in enumerate(feats):
        b.levels[-1]["feats"][f"try{i}"] = D.feat_by_name[f]["id"]
    b.skills = dict(b.skills, Perform=perform)
    b.base = dict(b.base, Wis=wis)
    return b, N.Geared(R.Planner(D, b), 30)
def _row(x, name): return next(r for r in DB.listing(*x) if r.name == name)
_bd = _dbn([("Bard", 20), ("Dirgesinger", 10)], perform=33)
check("Curse Song by level (wiki table; PGCC 2026-11-24, level 30: -3 AB and -5 dodge AC)",
      [(SG.num(SG.at(DB.CURSE_AC, x)), SG.num(SG.at(DB.CURSE_AB, x))) for x in (4, 9, 14, 15, 27, 28, 30)], [(0, 1), (1, 1), (2, 2), (3, 2), (4, 2), (5, 3), (5, 3)])
_bl = DB.curse_level(_bd[1])
check("...yours counts your own level, as far as your Perform allows", ((_row(_bd, "Curse Song").ac, _row(_bd, "Curse Song").who), _bl <= 30, SG.perform_needed(_bl) <= _bd[1].skill("Perform")[0]),
      ((SG.num(SG.at(DB.CURSE_AC, _bl)), "own"), True, True))
check("...a Fighter's comes from a friend, at level 30", (lambda r: (r.who, r.ac, r.ab, r.on))(_row(_dbn([("Fighter", 30)]), "Curse Song")), ("friend", 5, 3, False))
check("Knight's Fear: 1, 2 from Knight 8 (feat text), and Hex of Rust 1 per 8 Harbinger levels, at most 2",
      [_row(_dbn(s), x).ac for s, x in (([("Fighter", 25), ("Knight", 5)], "Knight's Fear"), ([("Fighter", 20), ("Knight", 10)], "Knight's Fear"),
                                        ([("Fighter", 20), ("Harbinger", 10)], "Hex of Rust"), ([("Harbinger", 30)], "Hex of Rust"))], [1, 2, 1, 2])
_kn = lambda path, k: _dbn([("Fighter", 30 - k), ("Knight", k)], [path] if path else [])
check("Oath of Wrath takes 2 AC (feat text), and a Protector's 1 AB per 5 Knight levels too", [(r.name, r.ac, r.ab) for x in (_kn(None, 4), _kn("Knight Protector", 10), _kn("Knight Protector", 5))
      for r in DB.listing(*x) if r.who == "own" and "Wrath" in r.name], [("Oath of Wrath", 2, 0), ("Oath of Wrath (Knight Protector)", 2, 2), ("Oath of Wrath (Knight Protector)", 2, 1)])
check("...a Vanguard's Fear doubles at Knight 7", [(r.name, r.ac, r.ab) for k in (6, 7, 10) for r in DB.listing(*_kn("Knight Vanguard", k)) if r.who == "own" and "Fear" in r.name],
      [("Knight's Fear", 1, 1), ("Knight's Fear (Knight Vanguard)", 2, 2), ("Knight's Fear (Knight Vanguard)", 4, 4)])
_kb = _dbn([("Fighter", 30)])
DB.save(_kb[0], {"Oath of Wrath": "friend", "Oath of Wrath (Knight Protector)": "friend"})
# class buffs from a friend, and the debuffs, on the Buffs tab (the user, 2027-01-02)
_tb = R.Build()
_tb.levels = [dict(x, **{"class": next(k for k, c in D.classes.items() if c["name"] == "Bard")}) for x in _tb.levels]
_tb.gear = {"Main hand": {"base": "Longsword", "text": ""}}
def _with(*on, **more):
    _tb.buffs = dict({"active": list(on)}, **more)
    return N.Buffed(R.Planner(D, _tb), 30)
_t0 = _with()
_ab0, _ac0, _wi0 = int(_t0.weapon_attack()["seq"].split("/")[0]), _t0.ac()[0], _t0.saves()[2][1]
_got = lambda n: (int(n.weapon_attack()["seq"].split("/")[0]) - _ab0, n.ac()[0] - _ac0, n.saves()[2][1] - _wi0)
check("A Knight friend's Rallying Cry counts on a Bard: +1 AB, a Valiant 10's +3 (feat texts)",
      [_got(_with(x)) for x in ("Knight's Rallying Cry", "Knight Valiant's Rallying Cry")], [(1, 0, 0), (3, 0, 0)])
check("...and its damage, with the Ward's 2 more", [x for x in _with("Knight's Rallying Cry", "Rallying Cry as the Knight's Ward").weapon_attack()["extra"] if "Rallying" in x],
      ["1 physical (Knight's Rallying Cry)", "2 physical (Rallying Cry as the Knight's Ward)"])
check("...two Rallying Cries don't add up: the last one ticked counts", _got(_with("Knight's Rallying Cry", "Knight Valiant's Rallying Cry")), (3, 0, 0))
check("A friend's Inspire Courage and Banner", [_got(_with(x)) for x in ("Knight Protector's Inspire Courage", "Earthkin Defender's Greater Banner")], [(0, 0, 4), (3, 0, 3)])
check("A friend's Bard Song: at 30, and at the level typed in", [_got(_with("Bard's Sea Shanty")), _got(_with("Bard's Sea Shanty", song_level=12))], [(3, 5, 2), (2, 2, 1)])
check("...one song at a time, yours or theirs", BF.active({"active": ["Bard Song: Sea Shanty", "Bard's Classic Chorus"]}), ["Bard's Classic Chorus"])
check("Every friend's buff says what it gives and whose it is",
      [x for x in BF.FRIEND if not BF.describe(x, 30, 30) or not __import__("spells").source(D, _t0, x)[2].startswith("from a friend who's a")], [])
check("Selfish Solo isn't offered as a friend's", "Bard's Selfish Solo" in BF.BUFFS, False)
_tb.buffs = {"active": []}
DB.toggle(_tb, _t0, "Oath of Wrath")
DB.toggle(_tb, _t0, "Oath of Wrath (Knight Protector)")
check("Ticking a debuff on the Buffs tab is the same list, and one Oath at a time", sorted(DB.saved(_tb)[0]), ["Oath of Wrath (Knight Protector)"])
_phb = PH.Phone.__new__(PH.Phone)
_phb.d, _phb.b = D, _tb
_bf = _phb.buffs()
_rows = {g["name"]: [r["name"] for r in g["rows"]] for g in _bf["groups"]}
check("The web version's Buffs: a friend's buffs, the debuffs, and what only other classes have",
      ("Knight's Rallying Cry" in _rows["From a friend"], any("Rallying Cry" == r["name"] for r in _bf["rest"]), any(r["name"] == "Barbarian Rage" for r in _bf["rest"]),
       [r["name"] for r in _bf["foe"]["rows"] if r["on"]], "Bard Song: Sea Shanty" in _rows["Bard Song"]),
      (True, False, True, ["Oath of Wrath (Knight Protector)"], True))
# a click on a line that redraws the text doesn't highlight what's below it (the user, 2027-01-02)
try:
    import tkinter as _tk
    _tr = _tk.Tk()
except Exception:
    _tr = None                     # no screen here
if _tr:
    import bb_style as _ST
    _tt = _tk.Text(_tr, width=30, height=8)
    _tt.pack()
    _ST.links_dont_select(_tt)
    _hits = []
    def _fill(e=None):
        _hits.append(1)
        _tt.delete("1.0", "end")
        _tt.insert("end", "a line to tick\n", "tick")
        _tt.insert("end", "plain text\n" * 5)
    _tt.tag_bind("tick", "<Button-1>", _fill)
    _fill()
    _tr.update()
    def _drag(line):
        x, y, w, h = _tt.bbox(f"{line}.2")
        _tt.event_generate("<Motion>", x=x, y=y + 3)
        for ev, at in (("<Button-1>", 0), ("<B1-Motion>", 40), ("<ButtonRelease-1>", 40)):
            _tt.event_generate(ev, x=x + at, y=y + 3)
            _tr.update()
        return bool(_tt.tag_ranges("sel"))
    check("Clicking a tick line ticks and selects nothing; plain text still selects", (_drag(1), len(_hits), _drag(3)), (False, 2, True))
    _tr.destroy()
_eb = R.Build()
_eb.levels = [dict(x, **{"class": next(k for k, c in D.classes.items() if c["name"] == "Fighter")}) for x in _eb.levels]
_eb.gear = {"Main hand": {"base": "Longsword", "text": ""}}
_en = N.Geared(R.Planner(D, _eb), 30)
_eab, _eac = int(_en.weapon_attack("Main hand")["seq"].split("/")[0]), _en.ac()[0]
_er, _ew = DB.effective(_eb, _en)
check("Effective AB and AC are your own with nothing on the enemy, and it says so",
      (_er[0][1], _er[1][1], "Nothing is on the enemy" in _ew[0]), (_en.weapon_attack("Main hand")["seq"], str(_eac), True))
DB.save(_eb, {"Curse Song": "friend", "Oath of Wrath": "friend"}, 1, 0)
_er, _ew = DB.effective(_eb, _en)
check("...debuffs on their AC add to your AB, on every attack, and those on their AB to your AC",
      ([int(x) for x in _er[0][1].split("/")], _er[1][1], _ew),
      ([int(x) + 8 for x in _en.weapon_attack("Main hand")["seq"].split("/")], str(_eac + 3), []))
check("...with each one named, adding up to it", [(len(x[2]), sum(v for _, v in x[2])) for x in _er], [(4, _eab + 8), (2, _eac + 3)])
check("...and hit chances agree: effective AB against their own AC is the same",
      DM.chances(_eab + 8, 50, 20), DM.chances(_eab, 50 - DB.totals(_eb, _en)[0], 20))
check("...and the same Oath never counts twice", DB.totals(*_kb), (2, 2))
_wd = _dbn([("Ranger", 30)], ["Ranger Path: Warden"])
check("Warden's shield and torch: the Ranger block's own numbers, and the most a friend's can be", ([(r.ac, r.ab) for r in DB.listing(*_wd) if "Warden" in r.name],
      [d[1] for d in DB.ALL if "Warden" in d[0]]), ([(2 + _wd[1].fe_bonus() // 3, 0), (0, 1 + _wd[1].fe_bonus() // 3)],) * 2)
check("...and a Cleric casts Doom, a Fighter's friend does", [_row(x, "Doom").who for x in (_dbn([("Cleric", 30)], wis=16), _dbn([("Fighter", 30)]))], ["own", "friend"])
_fb, _fn = _dbn([("Fighter", 30)])
check("Nothing is on the enemy to start with", DB.totals(_fb, _fn), (0, 0))
DB.save(_fb, {"Curse Song": "friend", "Doom": "friend", "Knight's Fear": "own", "Not a debuff": "own"}, 1, 0)
_fb2 = R.Build.from_json(json.loads(json.dumps(_fb.to_json())))
check("...ticked ones add up, are saved with the build, and one you can't do any more counts nothing", (DB.totals(_fb2, _fn), sorted(DB.saved(_fb2)[0])), ((6, 5), ["Curse Song", "Doom", "Knight's Fear"]))
DB.save(_fb, {})
check("...and clearing them leaves nothing in the build", "debuffs" in _fb.overrides, False)
check("Every debuff's feat and spells exist", [x for d in DB.ALL for x in ((d[3],) if d[3] else d[4]) if x not in (D.feat_by_name if d[3] else D.spell_by_name)], [])
_tw = DM.Taken(_Def(55), 50, 5)
check("-5 AB on the enemy: AB 50 hits AC 55 as AB 45 would", ([x[:2] for x in _tw.rows] == [x[:2] for x in DM.Taken(_Def(55), 45).rows], _tw.lines()[0]), (True, "Your debuffs take 5 off their AB: 50 becomes 45."))
check("...and the words for the target", (DM.against(50, 50, 5), DM.against(50, 0)), ("against AC 50 (your debuffs make it 45) and 50% concealment", "against AC 50"))
_sm = CO.GO.clone(_ga)
DB.save(_sm, {}, 5, 0)
DM.save_setup(_sm, 45, [])
_s5 = CO.GO.measure(R.Planner(D, _sm), 30, "DPR")["DPR"]
DB.save(_sm, {})
DM.save_setup(_sm, 40, [])
check("...raising your damage counts the debuffs too", _s5, CO.GO.measure(R.Planner(D, _sm), 30, "DPR")["DPR"])
# the web version's Debuffs sheet
_pw = PH.Phone()
_pd = lambda name, *a: json.loads(PH.call(_pw, name, json.dumps(a)))
_pd("load", _dbn([("Cleric", 30)], wis=16)[0].to_json())
_pd("do:round", 50, [], 0), _pd("do:enemy_ab", 50), _pd("do:debuff", "Curse Song", None), _pd("do:debuff", "Doom", None), _pd("do:debuff_extra", 1, 0)
_ps, _pb = _pd("debuffs", None), {x["title"]: x for x in _pd("numbers")["blocks"]}
check("Phone: debuffs are ticked as yours or a friend's, and add up", (_ps["sum"], [(r["name"], r["own"]) for r in _ps["rows"] if r["on"]]), ("-6 AC, -5 AB", [("Doom", True), ("Curse Song", False)]))
check("...both blocks count them", (_pb["Damage per round"]["round"]["debuffs"], "make it 44" in _pb["Damage per round"]["total"], _pb["How often you're hit"]["foe"]["debuffs"], _pb["How often you're hit"]["foe"]["rows"][0][0]),
      ("-6 AC", True, "-5 AB", "+45"))
_pd("do:debuff", "Doom", None)
check("...and a second click takes one off", _pd("debuffs", None)["sum"], "-6 AC, -3 AB")
# how often you're hit, as a graph
_ha = CO.hit_graph(D, _ga, _gb, "gear")
check("The other graph: each point is the same as the window's own answer", (_ha["acs"], _ha["a"]),
      (CO.hit_abs(_gs.n.ac()[0], _gs.n.ac()[0]), [round(100 * DM.Taken(_gs.n, x).rows[0][1], 1) for x in _ha["acs"]]))
check("...drawn where the builds differ: from hit only on a 20 to almost always", [(x[0], x[-1]) for x in (CO.hit_abs(12, 17), CO.hit_abs(55, 68), CO.hit_abs(60, 60))], [(0, 30), (30, 70), (40, 70)])
check("...a higher AB never hits less, and the lower line is the better one", (all(x <= y for x, y in zip(_ha["a"], _ha["a"][1:])),
      CO.overtakes([40, 41, 42], [50, 50, 50], [30, 50, 60], CO.HIT_WORDS), CO.overtakes([40, 41], [30, 30], [30, 30], CO.HIT_WORDS)),
      (True, "AB 40: the other one is hit less. AB 41: they're about the same. AB 42: yours is hit less.", "They are hit about equally often at every AB shown."))
# "What could raise my damage?" (goals.py's DPR)
def _dpr(conceal):
    b = CO.GO.clone(_ga)
    for lv in b.levels:
        lv["feats"] = {k: v for k, v in lv["feats"].items() if D.feat_name(v) != "Blind-Fight"}
    DM.save_setup(b, 40, [], conceal)
    s = CO.GO.Search(D, b, "DPR")
    c = CO.GO.clone(s.start)
    c.levels[29]["feats"]["try"] = D.feat_by_name["Blind-Fight"]["id"]
    return s.base["DPR"], s.gain(c)[0]
(_d0, _g0b), (_d5, _g5b) = _dpr(0), _dpr(50)
check("Raise damage: Blind-Fight adds half as much again against 50% concealment, nothing against none", (_d0 > 5, _g0b, abs(_d5 * 1.5 - _d5 - _g5b) < 0.2), (True, 0, True))
_bk = CO.GO.clone(_ga)
_bk.levels[29]["feats"] = {"general": D.feat_by_name["Blind-Fight"]["id"]}
_ks = CO.GO.Search(D, _bk, "DPR")
check("...and it's never the feat to give up", [x for c in ("Epic Prowess", "Toughness", "Iron Will", "Dodge") for _, done in _ks.places([D.feat_by_name[c]["id"]])
      for x in done if x[2] is not None and D.feat_name(x[2]) == "Blind-Fight"], [])
check("...damage isn't offered as a goal, because it depends on the target", ("DPR" in CO.GO.METRICS, "DPR" in CO.GO.RAISES), (False, True))
check("...ticked lines count as well as the ones that always do", (lambda w: {d[1] for d in w("both")[0].lines} >= {d[1] for d in w(False)[0].lines})(lambda t: DM.weapons(_gs.b, _gs.armed, ticks=t)), True)
check("The graph's lines stand out on every theme's panel (3:1)",
      [n for n, t in THM.THEMES.items() if min(THM.contrast(c, t["PANEL"]) for c in THM.LINES[t["LIGHT"]]) < 3], [])
# a player's list, forum 2026-03-19 (its hawk's and panther's saves are swapped: Hawk 16 / 25 / 13 fits its Dex and Wis)
_c30 = {"Badger": (430, 27, 18, 17, 19, 24, 21, 20, 12), "Boar": (320, 21, 42, 10, 13, 36, 18, 17, 12),
        "Brown Bear": (360, 21, 45, 13, 17, 37, 20, 18, 12), "Dire Rat": (320, 22, 10, 32, 12, 31, 12, 28, 12),
        "Dire Wolf": (270, 30, 28, 34, 13, 29, 18, 29, 12), "Giant Spider": (320, 20, 25, 17, 12, 27, 18, 14, 11),
        "Hawk": (260, 25, 10, 27, 8, 28, 16, 25, 13), "Panther": (240, 23, 16, 35, 11, 32, 11, 29, 12),
        "Wolf": (290, 27, 23, 31, 11, 26, 17, 27, 12)}
# (the list's Wolf has 299 HP and +27: 31 hit dice. It has 30, so 290 and +26, now, PGCC 2026-12-29)
# the wiki's level 24 snapshot (the Dire Rat's and Panther's HP left out: d6 a level then, d8 in the newer list)
_c24 = {"Badger": (288, 25, 16, 17, 16, 20, 17, 17, 9), "Boar": (240, 20, 40, 10, 13, 32, 15, 14, 9),
        "Brown Bear": (264, 20, 43, 13, 17, 33, 17, 15, 9), "Dire Wolf": (216, 29, 26, 34, 13, 25, 15, 26, 9),
        "Giant Spider": (240, 19, 23, 17, 12, 23, 15, 11, 8), "Hawk": (192, 24, 10, 25, 8, 24, 13, 21, 10),
        "Wolf": (245, 26, 21, 31, 11, 23, 14, 24, 9)}
check("Animal companions at 30 match a player's list (forum 2026-03-19)", {a: _comp(a, 30) for a in _c30}, _c30)
check("Animal companions at 24 match the wiki's snapshot", {a: _comp(a, 24) for a in _c24}, _c24)
check("...and the Dire Rat's and Panther's too, but for HP", [_comp(a, 24)[1:] for a in ("Dire Rat", "Panther")],
      [(21, 10, 30, 12, 27, 9, 24, 9), (21, 16, 31, 11, 27, 8, 24, 9)])
check("A Ranger's companion as the wiki has it: Badger +4 Str, Dex and Con, Boar -6 Str, Giant Spider +6 Str",
      [[CP.Companion(a, 30, 30, live=False).ab[x] - CP.Companion(a, 30).ab[x] for x in ("Str", "Dex", "Con")] for a in ("Badger", "Boar", "Giant Spider")],
      [[4, 4, 4], [-6, 0, 0], [6, 0, 0]])
# the live game, bugs and all: PGCC 2026-12-29 (HP, sheet AC, Str, Dex, Con, sheet attack, Fort, Ref, Will)
def _live(a, lv=30, ranger=30, training=()):
    c = CP.Companion(a, lv, ranger, training)
    return (c.hp, c.ac, c.ab["Str"], c.ab["Dex"], c.ab["Con"], c.sheet_ab, *c.saves.values())


_l30 = {"Boar": (320, 27, 30, 10, 13, 30, 18, 17, 12), "Dire Wolf": (270, 26, 28, 14, 13, 29, 18, 19, 12),
        "Brown Bear": (360, 27, 33, 13, 17, 31, 20, 18, 12), "Panther": (240, 29, 16, 35, 11, 32, 11, 29, 12),
        "Giant Spider": (320, 26, 37, 17, 12, 33, 18, 14, 11), "Wolf": (290, 23, 23, 11, 11, 26, 17, 17, 12),
        "Badger": (550, 31, 26, 25, 27, 28, 25, 24, 12), "Dire Rat": (320, 32, 10, 40, 12, 35, 12, 32, 12),
        "Hawk": (260, 35, 10, 35, 8, 32, 16, 29, 13)}
check("A Ranger 30's nine companions match their real sheets (PGCC 2026-12-29)", {a: _live(a) for a in _l30}, _l30)
check("...and the fight log's attack and AC", {a: (CP.Companion(a, 30, 30).attack, CP.Companion(a, 30, 30).true_ac) for a in _l30},
      {"Boar": (33, 27), "Dire Wolf": (31, 25), "Brown Bear": (33, 26), "Panther": (35, 29), "Giant Spider": (37, 25), "Wolf": (29, 23),
       "Badger": (33, 33), "Dire Rat": (41, 33), "Hawk": (38, 36)})
check("A Druid 30's match theirs, and aren't bugged", [_live(a, 30, 0) for a in ("Boar", "Giant Spider", "Dire Wolf")],
      [(320, 27, 42, 10, 13, 36, 18, 17, 12), (320, 26, 25, 17, 12, 27, 18, 14, 11), (270, 36, 28, 34, 13, 32, 18, 29, 12)])
_sets = [["Savage Assault", "Mauling Beast", "Quickened Beast", "Executioner's Fang", "Rampaging Beast", "Apex Predator", "Elusive Beast"],
         ["Hardy Beast", "Iron Hide", "Savage Assault", "Unbreakable Beast", "Titanic Endurance", "Apex Predator", "Elusive Beast"],
         ["Quickened Beast", "Razor Instincts", "Hardy Beast", "Elusive Beast", "Untouchable Hunter", "Apex Predator", "Rampaging Beast"],
         ["Primal Fortune", "Bestial Resolve", "Hardy Beast", "Unbroken Instinct", "Apex Predator", "Unbreakable Beast", "Untouchable Hunter"]]
check("Four full sets of training on the Boar match (PGCC 2026-12-29)", [_live("Boar", training=x) for x in _sets],
      [(320, 31, 38, 18, 13, 35, 18, 21, 12), (710, 31, 30, 14, 21, 31, 29, 19, 13), (380, 31, 34, 18, 17, 33, 21, 27, 13),
       (460, 27, 30, 10, 21, 31, 28, 26, 24)])
check("...its criticals with Weapon Master too (about 115 in the log)", [(round((c.flat + 13) * c.mult + c.over), c.threat) for c in
      [CP.Companion("Boar", 30, 30, _sets[0])]], [(115, 19)])
_grow = ["Iron Hide", "Hardy Beast", "Primal Fortune", "Titanic Endurance", "Unbreakable Beast", "Apex Predator", "Untouchable Hunter"]
check("The Boar level by level with Iron Hide: HP (PGCC 2026-12-29)",
      [CP.Companion("Boar", lv, lv, _grow[:n]).hp for lv, n in ((4, 0), (7, 1), (13, 2), (14, 2), (23, 4), (24, 5), (30, 7))],
      [36, 114, 238, 254, 398, 590, 710])
check("...AC and Str at 4, 7 and 13", [(c.ac, c.ab["Str"]) for c in (CP.Companion("Boar", lv, lv) for lv in (4, 7, 13))], [(17, 5), (19, 9), (21, 17)])
_bad = ["Iron Hide", "Hardy Beast", "Savage Assault", "Titanic Endurance", "Unbreakable Beast", "Apex Predator", "Executioner's Fang"]
check("The biggest Badger (PGCC 2026-12-29)", _live("Badger", training=_bad), (1130, 33, 26, 25, 35, 29, 36, 24, 13))
check("A Ranger's companion says what's bugged; a Druid's has nothing to say", [dict(CP.Companion("Boar", 30, r).lines()).get("Bugged: not what the wiki says")
      for r in (30, 0)], ["Str 30 instead of 36", None])
check("Companion training picks by Ranger level", [CP.tokens(x) for x in (6, 7, 13, 20, 21, 30)], [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 4)])
check("Every ready-made training fits Ranger 30's picks and earns its completion bonus",
      [(len(CP.picks(v, 30)), CP.Companion("Wolf", 30, 30, CP.picks(v, 30)).bonuses) for v in CP.STYLES.values()], [(7, [k]) for k in CP.STYLES])
check("Companion level: Ranger and Druid levels together; a Ranger's comes at 4",
      [CP.level_of(x) for x in ({"Ranger": 3}, {"Ranger": 4}, {"Ranger": 20, "Druid": 5}, {"Druid": 1}, {"Fighter": 30})], [0, 4, 25, 1, 0])
_rb = bardb([("Ranger", 30)])
_ct = lambda **s: (CP.save(_rb, **s), CP.Table(N.Numbers(R.Planner(D, _rb), 30), _rb))[1]
check("Flanking makes the Panther the hardest hitter; face to face it isn't",
      [_ct(flank=True).rows[0][0].animal, _ct(flank=False).rows[0][0].animal == "Panther"], ["Panther", False])
_cb1 = R.Build.from_json(json.loads(json.dumps(_rb.to_json())))
_cd = lambda b: CP.Table(N.Numbers(R.Planner(D, b), 30), b).card()
check("Companion card: nothing for a build without one, a pick to make for a Ranger", (_cd(bardb([("Fighter", 30)])), _cd(_cb1)["animal"], _cd(_cb1)["tiles"]), (None, "", []))
CP.save(_cb1, animal="Boar", style="Weapon Master", ac=40, flank=False)
check("...the picked animal's numbers, kept with the build", _cd(R.Build.from_json(json.loads(json.dumps(_cb1.to_json()))))["tiles"],
      [["HP", "320"], ["AC", "31"], ["Attack", "+35/+30/+25"], ["Damage vs AC 40", "92"]])
CP.save(_cb1, animal="Dragon")
check("...an animal that isn't one of the nine is refused", CP.setup(_cb1)["animal"], "")
# buffs on the companion: the Badger "Big Boy Badger", PGCC 2026-12-29, calm / raging / raging with every buff
class _Pet:
    """A Ranger 30's numbers, as far as the buffs ask."""
    def __init__(self, *feats, con=16):
        self.classes, self.level, self.feats = {"Ranger": 30}, 30, feats
        self.hard, self.mods = {"Con": con}, {"Con": R.mod(con + 4)}
    def has(self, x):
        return x in self.feats
_all4 = ("Badger's rage", "Awaken", "Greater Magic Fang", "Greater druidic sequencer")
def _bb(*on, nums=None, animal="Badger", training=_bad):
    return CP.Companion(animal, 30, 30, training, buffs=CP.Buffs(on, nums or _Pet()))
_sheet = lambda c: (c.hp, c.ac, c.ab["Str"], c.ab["Dex"], c.ab["Con"], c.sheet_ab, c.saves["Fort"], c.saves["Ref"])
check("The Badger raging (PGCC 2026-12-29)", _sheet(_bb("Badger's rage")), (1280, 33, 35, 25, 44, 33, 41, 24))
check("...with Awaken, Greater Magic Fang and the druidic sequencer too: its whole sheet", _sheet(_bb(*_all4)), (1310, 51, 38, 30, 47, 43, 42, 27))
check("...4 attacks a round, 5 with haste, 1d10+20 and +5 on a hit (and its claws' 3)", (_bb(*_all4).attacks, _bb(*_all4, "Haste").sequence(), _bb(*_all4).flat),
      (4, "+43/+38/+33/+28/+23", 28))
check("Blood Lust and Call of the Wild work through Awaken: regeneration from hard Con, AC from Con with buffs",
      [(c.regen, c.ac) for c in (_bb("Awaken", nums=_Pet("Blood Lust", "Call of the Wild")), _bb("Awaken"), _bb(nums=_Pet("Blood Lust", "Call of the Wild")))],
      [(6, 38), (3, 33), (3, 33)])
check("The Badger's rage does nothing for a Boar", _sheet(_bb("Badger's rage", animal="Boar")), _sheet(_bb(animal="Boar")))
check("An arcane sequencer's concealment halves the hits it takes", _bb("Lesser arcane sequencer").lasts(200) > 1.9 * _bb().lasts(200), True)
_cb2 = R.Build.from_json(json.loads(json.dumps(_rb.to_json())))
for _x in ("Greater druidic sequencer", "Awaken", "Lesser arcane sequencer"):
    CP.tick(_cb2, _x, True)
_cb2 = R.Build.from_json(json.loads(json.dumps(_cb2.to_json())))
import buffs as _BFc
check("Companion buffs are kept with the build, one sequencer counts, and they aren't the player's own buffs",
      (CP.buffs_on(_cb2), _BFc.any_on(_cb2.buffs), N.Buffed(R.Planner(D, _cb2), 30).hp()[0] == N.Buffed(R.Planner(D, _rb), 30).hp()[0]),
      (["Awaken", "Lesser arcane sequencer"], False, True))
for _x in list(_cb2.buffs["companion"]):
    CP.tick(_cb2, _x, False)
check("...and unticking them all leaves nothing behind", "companion" in _cb2.buffs, False)
_bbf = bardb([("Fighter", 30)])
check("The Buffs tab has them for a Ranger, not for a Fighter", [bool(CP.buff_rows(D, b, N.Buffed(R.Planner(D, b), 30))) for b in (_rb, _bbf)], [True, False])
phone("load", json.loads(_rb.to_json()) if isinstance(_rb.to_json(), str) else _rb.to_json())
phone("do:companion_buff", "Awaken", True)
check("Phone: a companion buff ticks and shows on the card", ([r["name"] for r in phone("buffs")["companion"] if r["on"]], "Awaken" in phone("numbers", None)["companion"]["buffs"]),
      (["Awaken"], True))
# marked and favored enemies: a Beast-Master 30 with Bane of Enemies, PGCC 2026-12-29
def _bm(animal, training, *on, live=True):
    return CP.Companion(animal, 30, 30, training, 7, True, live, CP.Buffs(on, _Pet()) if on else None)
_boar5 = _bm("Boar", ["Iron Hide", "Hardy Beast", "Primal Fortune", "Titanic Endurance", "Unbreakable Beast", "Apex Predator", "Untouchable Hunter"])
check("A Beast-Master's Boar in the log: +34 against anything, +35 marked, +36 against a favored enemy",
      [_boar5.attack + _boar5.against(x)[0] for x in ("", "marked", "favored")], [34, 35, 36])
_bb5 = _bm("Badger", _bad, "Badger's rage")
check("...the raging Badger: sheet +33, +34 with the half its sheet lists, log +40 against favored bears",
      (_bb5.sheet_ab, _bb5.sheet_ab + _bb5.against("marked")[0], _bb5.attack + _bb5.against("favored")[0]), (33, 34, 40))
check("...+50 with every buff", _bm("Badger", _bad, *_all4).attack + _bb5.against("favored")[0], 50)
check("...and its hits on them: 39.6 on average in the log, 16 hits", 38 < _bb5.flat + sum(N.dice_average(_bb5.dice(i)) for i in range(3)) / 3 + 6 + 7 < 42, True)
check("As the wiki has it, a favored enemy gives no more than the half", _bm("Boar", [], live=False).against("favored"), (1, 3, 1))
CP.save(_cb1, animal="Boar")
check("Without Beast-Master there's nothing, and the card says so", (CP.Companion("Boar", 30, 30).against("favored"), bool(_cd(_cb1)["foe_note"]), _cd(_cb1)["foes"]),
      ((0, 0, 0), True, []))
class _BMn:
    """Ranger 30's numbers as a Beast-Master with Bane of Enemies."""
    classes, fe_bonus = {"Ranger": 30}, staticmethod(lambda: 7)
    has = staticmethod(lambda x: x in ("Ranger Spec: Beast-Master", "Bane of Enemies"))
CP.save(_cb1, animal="Boar", style="Weapon Master", foe="favored")
_bc = CP.Table(_BMn, _cb1).card()
check("The card has a line for each kind of enemy, whatever is picked on the Compare screen",
      ([x[:2] for x in _bc["foes"]], 92 == int(_bc["tiles"][3][1]) < int(_bc["foes"][0][2]) < int(_bc["foes"][1][2])),
      ([["Marked enemy", "+36/+31/+26"], ["Favored enemy", "+37/+32/+27"]], True))
_cb1.overrides["companion"] = {"marked": True}
check("A build saved with the old mark tick still opens", CP.setup(_cb1)["foe"], "marked")
check("The companions screen warns a Ranger, not a Druid", [bool(CP.Table(N.Numbers(R.Planner(D, b), 30), b).warning) for b in (_rb, bardb([("Druid", 30)]))], [True, False])
phone("load", json.loads(_rb.to_json()) if isinstance(_rb.to_json(), str) else _rb.to_json())
phone("do:companion", {"style": CP.OWN, "own": ["Iron Hide", "Apex Predator", "Nonsense"], "ac": 0, "ab": 50})
_cp = phone("companions")
check("Web version: the companion page keeps the picks, and refuses what isn't training or a sensible number",
      (len(_cp["rows"]), _cp["training"], _cp["setup"]["ac"], _cp["setup"]["ab"]), (9, ["Iron Hide", "Apex Predator"], 1, 50))
# the page itself has data-tab too: without #nav, widening the window on the Numbers tab hid everything (2026-12-28)
check("Web version: only the tab buttons are looked up by data-tab, never the whole page",
      re.findall(r'querySelector\("\[data-tab', open(os.path.join(HERE, "mobile", "app.js"), encoding="utf-8").read()), [])

# class colours (the user's idea, 2026-12-30)
import classcolours as CCO
import sheetexport as _SEX
_cc = CCO.colours(["Fighter", "Blackguard", "Rogue"], {"Rogue": CCO.PALETTE["Green"]})
check("Class colours: a pick stays, and the others get different ones", (_cc["Rogue"], len(set(_cc.values()))), (CCO.PALETTE["Green"], 3))
check("...orange and red are never given out: they look like problems",
      {CCO.PALETTE["Orange"], CCO.PALETTE["Red"]} & set(CCO.colours([str(i) for i in range(30)], {}).values()), set())
check("...only real colours are read from a build", R.Build.from_json({"class_colours": {"Fighter": "#AABBCC", "Rogue": "red;x:url(y)", "Bard": 5}}).class_colours,
      {"Fighter": "#aabbcc"})
check("...a build without picks is saved as before", "class_colours" in R.Build().to_json(), False)
_hard = list(CCO.PALETTE.values()) + ["#ffffff", "#000000", "#ffff00", "#00ff00"]
check("...every row stays readable in every theme, problems too",
      [(n, c, pg) for n, t in THM.THEMES.items() for c in _hard for pg in ("BG", "PANEL") for row in [CCO.row_tint(c, n, pg)]
       if THM.contrast(t["TEXT"], row) < 7 or any(THM.contrast(CCO.readable(t[k], row, t["TEXT"]), row) < 4.5 for k in ("ERROR", "WARN", "INFO"))], [])
check("...the palette's shades can be told from the page and from each other", [n for n in THM.THEMES
      if len({CCO.row_tint(c, n) for c in CCO.PALETTE.values()} | {THM.THEMES[n]["BG"]}) != len(CCO.PALETTE) + 1], [])
phone("load", _rb.to_json())
phone("do:colour", "Ranger", "#123456")
_cl = phone("colours")["classes"]
check("Web version: a class's colour can be picked, undone and left to Build Buddy",
      ([(c["colour"], c["picked"]) for c in _cl if c["name"] == "Ranger"], phone("dump")["class_colours"], phone("do:colour", "Ranger", None),
       "class_colours" in phone("dump")), ([("#123456", True)], {"Ranger": "#123456"}, None, False))
check("...it has a shade for every theme", {t for c in _cl for t in c["tint"]}, set(THM.THEMES))
_rc = R.Build.from_json(_rb.to_json())
_rc.class_colours = {"Ranger": CCO.PALETTE["Pink"]}
_sx = _SEX.Maker(D, _rc)
check("The spreadsheet uses the same colours", _sx.fills.get("Ranger"), CCO.sheet_fill(CCO.PALETTE["Pink"]))

# ---- the feat picker's list (feathelp.py)
import feathelp as FH
_pickable = [f for f in D.feats.values() if (f["requires"].get("spell_level") or 0) < 100 and (f["all_classes"] or f["id"] in D.feat_classes)
             and not re.match(r"(DM|Player) Tool", f["name"])]
_known = {f["name"] for f in _pickable} | {FH.family(f["name"]) for f in _pickable}
check("Feat picker: every short text and heading is for a feat that exists", [x for x in list(FH.SHORT) + list(FH.IN_GROUP) if x not in _known], [])
_rg = bardb([("Rogue", 30)])
_fs = lambda lv, kind: FH.Slot(R.Planner(D, _rg), lv, *next(s for s in R.Planner(D, _rg).slots_at(lv) if s[1] == kind))
_names = lambda groups: [x["name"] for _, rows in groups for r in rows for x in r.get("rows", [r])]
_f1 = _fs(1, "general")
check("...every feat that fits is under one heading, once, the same ones as without headings",
      sorted(_names(_f1.rows())) == sorted(_names(_f1.rows(grouped=False))) and len(set(_names(_f1.rows()))) == len(_names(_f1.rows())) > 70, True)
check("...in the headings' order, and Toughness is Defence",
      ([g for g, _ in _f1.rows()], [g for g, rows in _f1.rows() if "Toughness" in [r.get("name") for r in rows]]),
      (["Attack and damage", "Combat moves", "Defence and hit points", "Saving throws", "Skills", "Magic"], ["Defence and hit points"]))
check("...the 29 Skill Focuses are one line that opens, named by their skill",
      [(len(r["rows"]), r["rows"][0]["label"]) for _, rows in _f1.rows() for r in rows if r.get("family") == "Skill Focus"], [(29, "Animal Empathy")])
check("...a bonus slot starts with the class's own feats", _fs(10, "bonus").rows()[0][0], "Rogue feats")
check("...feats you can't take only when asked for, with what's missing", ("Divine Might" in _names(_f1.rows()),
      [r["why"][0] for _, rows in _f1.rows("divine might", True) for r in rows if r["name"] == "Divine Might"]), (False, ["needs Turn Undead"]))
check("...a search finds names first, then what feats do", (_names(_f1.rows("iron")), _names(_f1.rows("will saves"))[:3], _f1.rows("zzz")),
      (["Iron Will"], ["Bullheaded", "Iron Will", "Strong Soul"], []))
check("...each feat's game text is there without the lines shown elsewhere", [x in _f1.about(D.feat_by_name["Toughness"]["id"])["text"]
      for x in ("Prerequisite", "Type of Feat", "bonus hit point per level")], [False, False, True])
# the short texts say the same as the maths
check("...short texts agree with the numbers: saves", [n for n, (a, b, c) in N.SAVE_FEATS.items() if n in FH.SHORT and f"+{max(a, b, c)}" not in FH.SHORT[n]]
      , [])
check("Phone: the picker's list and one feat", ([g["group"] for g in phone("feats", 1, _slot["key"], "", False, True)][:1] != [""],
      phone("feat", 1, _slot["key"], D.feat_by_name["Power Attack"]["id"])["short"].startswith("A mode you switch on: +5 damage, -5 attack")), (True, True))

_rg.levels[0]["feats"] = {"general": D.feat_by_name["Toughness"]["id"]}
_rg.levels[1]["feats"] = {"bonus": D.feat_by_name["Crippling Strike"]["id"]}
_ls = lambda lv: [(s["feat"] or s["ask"], s["label"]) for s in FH.level_slots(R.Planner(D, _rg), lv)]
check("Levels list: picked feats first, then what's still to pick; a pick with no slot is kept in sight",
      (_ls(1), _ls(10), _ls(2), _ls(5)), ([("Toughness", "General feat"), ("+ Race feat", "Race bonus feat")], [("+ Rogue feat", "Rogue bonus feat")],
                                       [("Crippling Strike", "No slot for this any more")], []))
check("...the web version gets the same slots", {k for x in phone("levels") for s in x["slots"] for k in s} <= {"key", "label", "ask", "feat"}, True)

# the Next line (rules.next_step): one step at a time, in the order you make a character
_nb = R.Build()


def _next():
    p = R.Planner(D, _nb)
    x = R.next_step(p, p.problems())
    return x["kind"], x["text"], x["where"]


check("Next: race first", _next(), ("step", "Pick your race", "race"))
_nb.race = D.race_by_name["Human"]["id"]
check("Next: then a class", _next(), ("step", "Pick a class for level 1", "class"))
for _x in _nb.levels:
    _x["class"] = D.class_by_name["Fighter"]["id"]
check("Next: then the ability points", _next(), ("step", "Spend your ability points: 30 left", "abilities"))
_nb.base.update(Str=16, Dex=14, Con=14, Wis=10, Int=14, Cha=8)
check("Next: 30 points spent", R.Planner(D, _nb).point_buy_used(), 30)
check("Next: then Gifts", _next()[1], "Pick your Gifts")
_nb.gifts = ["Gift of Might"]
check("Next: then feats, by level", _next()[1:], ("Pick a feat at level 1", "general"))
_nb.levels[3]["feats"] = {"general": D.feat_by_name["Toughness"]["id"]}
check("Next: something against the rules comes before what's still to pick", _next()[0], "error")
_nb.levels[3]["feats"] = {}
for _lv in range(1, 31):
    for _s in FH.level_slots(R.Planner(D, _nb), _lv):       # fill the slots with whatever the rules allow
        _c = FH.Slot(R.Planner(D, _nb), _lv, _s["key"], _s["kind"], _s["cid"]).rows("", False, False)
        _nb.levels[_lv - 1]["feats"][_s["key"]] = next(r["id"] for _, rs in _c for r in rs if "id" in r and r.get("can", True))
    if _lv in R.ABILITY_INCREASE_LEVELS:
        _nb.levels[_lv - 1]["increase"] = "Str"
_nx = _next()
check("Next: every slot filled, only skills are left", _nx[1:] if _nx[0] == "step" else _nx, (_nx[1], "skills"))
check("...the web version says the same", {"kind", "text", "level", "where", "more", "go", "slot"} == set(phone("next")), True)

print(f"\n{passed} passed, {failed} failed")
