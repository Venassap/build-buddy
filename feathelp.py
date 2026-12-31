"""The feat picker's list, for the window and the web version: feats under plain headings, a search, and short descriptions.

SHORT holds descriptions in plain words for the feats builders pick most. Their numbers are the game's own feat text,
corrected where Arelith's wiki (page "Feat changes") or bb_numbers.py (PGCC tests) says otherwise. Every other feat shows
the game's own text. No tkinter in here."""
import re

import rules as R

# the headings, in the order they're shown; your classes' own feats come before all of them
ATTACK, MOVES, DEFENCE, SAVES, ABILITIES, SKILLS, MAGIC, EPIC_SPELLS, SONGS, OTHER = GROUPS = (
    "Attack and damage", "Combat moves", "Defence and hit points", "Saving throws", "Ability scores", "Skills", "Magic",
    "Epic spells", "Bard songs", "Other")

# family (the name without its brackets or number) -> heading, for feats every class can take
IN_GROUP = {name: group for group, names in {
    ATTACK: "Weapon Focus;Epic Weapon Focus;Improved Critical;Overwhelming Critical;Epic Prowess;Weapon Finesse;Weapon Specialization;"
            "Epic Weapon Specialization;Two-Weapon Fighting;Improved Two-Weapon Fighting;Ambidexterity;Cleave;Great Cleave;Divine Might;"
            "Bane of Enemies;Improved Sneak Attack;Point Blank Shot;Rapid Reload;Zen Archery;Brawler;Pugilist;Monkey Grip;Weapon Proficiency;"
            "Extra Smiting;Great Smiting;Mighty Rage;Terrifying Rage;Thundering Rage;Mounted Combat;Mounted Archery;Improved Unarmed Strike;"
            "Improved Ki Strike +4;Improved Ki Strike +5;Blind-Fight;Blinding Speed",
    MOVES: "Power Attack;Improved Power Attack;Expertise;Improved Expertise;Knockdown;Improved Knockdown;Disarm;Improved Disarm;"
           "Whirlwind Attack;Improved Whirlwind Attack;Called Shot;Stunning Fist;Improved Stunning Fist;Extra Stunning Attacks;Rapid Shot;"
           "Ricochet;Disrupting Shot;Dirty Fighting;Circle Kick;Improved Circle Kick;Intimidate;Hunter's Vigil",
    DEFENCE: "Armor Skin;Toughness;Epic Toughness;Dodge;Mobility;Spring Attack;Epic Dodge;Divine Shield;Epic Damage Reduction;"
             "Self-Concealment;Deflect Arrows;Improved Parry;Armor Proficiency;Shield Proficiency;Energy Resistance, Acid;"
             "Energy Resistance, Cold;Energy Resistance, Electrical;Energy Resistance, Fire;Energy Resistance, Sonic;Resist Acid Energy;"
             "Resist Cold Energy;Resist Electrical Energy;Resist Fire Energy;Resist Sonic Energy;Improved Spell Resistance",
    SAVES: "Iron Will;Great Fortitude;Lightning Reflexes;Epic Will;Epic Fortitude;Epic Reflexes;Luck of Heroes;Strong Soul;Bullheaded;"
           "Snake Blood;Resist Poison;Resist Disease;Perfect Health;Arcane Defense",
    ABILITIES: ";".join(f"{a} {b}" for a in ("Great", "Legendary")
                        for b in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")),
    SKILLS: "Skill Focus;Epic Skill Focus;Alertness;Artist;Blooded;Stealthy;Thug;Silver Palm;Courteous Magocracy;Epic Reputation;"
            "Improved Dweomercrafting;Use Poison;Improved Initiative;Superior Initiative",
    MAGIC: "Spell Focus;Greater Spell Focus;Epic Spell Focus;Spell Penetration;Greater Spell Penetration;Epic Spell Penetration;"
           "Combat Casting;Improved Combat Casting;Extend Spell;Empower Spell;Maximize Spell;Quicken Spell;Silent Spell;Still Spell;"
           "Automatic Quicken Spell;Automatic Silent Spell;Automatic Still Spell;Brew Potion;Craft Wand;Scribe Scroll;Eschew Materials;"
           "Improved Turning;Planar Turning",
    EPIC_SPELLS: "Elemental Meteor",
    SONGS: "Curse Song;Extra Music;Lasting Inspiration;Lingering Song;Song of the Heart;Unremitting Cadence",
}.items() for name in names.split(";")}

_FOCUS = "The groups are Unarmed, Concussion, One-Handed Edged, Two-Handed, Polearm, Missile and Thrown."
SHORT = {
    # ---- attack and damage
    "Weapon Focus": "+1 attack with one group of weapons. " + _FOCUS,
    "Epic Weapon Focus": "+2 more attack with your Weapon Focus group: +3 with both.",
    "Improved Critical": "Doubles how often you threaten a critical hit with one group of weapons: 19-20 becomes 17-20. It adds up with a "
                         "keen weapon.",
    "Overwhelming Critical": "Your critical hits deal 1d6 more damage: 2d6 with a x3 weapon, 3d6 with a x4 one.",
    "Epic Prowess": "+1 attack with every weapon, always on.",
    "Weapon Finesse": "Uses Dexterity instead of Strength for attack rolls, when it's higher, with light and quick weapons and touch attacks. "
                      "Most fighting classes give it free at level 1.",
    "Weapon Specialization": "+2 damage with one group of weapons.",
    "Epic Weapon Specialization": "+4 more damage with your specialized group: +6 with both.",
    "Two-Weapon Fighting": "2 less attack penalty on both hands when you fight with two weapons.",
    "Ambidexterity": "4 less attack penalty on your off hand when you fight with two weapons.",
    "Improved Two-Weapon Fighting": "A second attack with your off hand, at -5, and +1 attack while you use two weapons. Rangers get it free "
                                    "at level 9: with 9 or more Ranger levels, don't pick it.",
    "Cleave": "When you kill an enemy, you get a free attack on another one next to you.",
    "Great Cleave": "Like Cleave, but with no limit: every kill gives another free attack.",
    "Divine Might": "Spends a Turn Undead to add your Charisma bonus to weapon damage, for as many rounds as that bonus. Half as much again "
                    "with a two-handed weapon. A Warlock's Epic Pact turns it off.",
    "Bane of Enemies": "+2 attack and 2d6 damage against your favored enemies.",
    "Improved Sneak Attack": "1d6 more sneak attack damage. You can take it several times.",
    "Point Blank Shot": "No -4 penalty for shooting at enemies next to you, and +1 attack and damage within 15 feet.",
    "Rapid Reload": "Crossbows get as many attacks a round as a bow would.",
    "Zen Archery": "Uses Wisdom instead of Dexterity for ranged attacks, when it's higher. It works for ranged touch spells too.",
    "Blind-Fight": "When you miss because the target is concealed, you get a second roll to hit. Unseen enemies get no attack bonus against "
                   "you in melee.",
    "Blinding Speed": "Your own Haste, as an instant action: +1 attack a round, +4 dodge AC and faster running for 3 turns. Then it needs 8 "
                      "turns to come back, less with Rogue-like levels. The game's own text is out of date here.",
    "Brawler": "Extra attacks when you fight unarmed: 1 from base attack 4, 2 from base attack 9. Any armor costs one, and so does a shield.",
    "Pugilist": "For Brawlers: you can wear light armor without losing attacks, and unarmed hits get 1.5 times your Strength bonus.",
    "Monkey Grip": "Wield a weapon one size too big for you, or a two-handed one with a shield, at -2 attack.",
    "Weapon Proficiency": "Lets you use these weapons. Without it you can't equip them.",
    "Weapon Proficiency (exotic)": "Lets you use exotic weapons, such as the katana, bastard sword, kukri and scythe. Without it you can't "
                                   "equip them.",
    "Mounted Combat": "+1 attack while you're riding, and your mount no longer makes arcane spells fail.",
    "Extra Smiting": "Up to 3 Divine Smites ready at once, and they come back faster.",
    "Mighty Rage": "Your rage lasts a turn longer, heals you every round and shakes off bad effects.",
    "Terrifying Rage": "While you rage, enemies who come close must save against fear, or panic. It uses your Intimidate.",
    "Thundering Rage": "While you rage: 1 more attack a round, 2d6 more damage on critical hits, and a chance to deafen.",
    # ---- combat moves
    "Power Attack": "A mode you switch on: +5 damage, -5 attack. Other good feats need it, such as Cleave, Divine Might and Divine Shield.",
    "Improved Power Attack": "A mode you switch on: +10 damage, -10 attack.",
    "Expertise": "A mode you switch on: +5 AC, -5 attack. Casting a spell switches it off.",
    "Improved Expertise": "A mode you switch on: +10 AC, -10 attack. Casting a spell switches it off.",
    "Knockdown": "An attack at -4 that can knock the enemy to the ground, if they fail a Discipline check. Hard to do to anyone bigger than you.",
    "Improved Knockdown": "Your Knockdown counts you as one size bigger, so it works better and on larger enemies.",
    "Disarm": "An attack at -4 that can take the enemy's weapon out of play for 6 seconds, if they fail a Discipline check.",
    "Improved Disarm": "Disarm at -2 instead of -4, and the enemy gets no free attack at you for trying.",
    "Whirlwind Attack": "Hits every enemy around you once, at your best attack bonus. It's an instant attack, and costs one attack in the "
                        "round after it.",
    "Called Shot": "An attack at -4 on the arms or legs. Legs: slower, and -2 Dexterity. Arms: -2 to their attack rolls.",
    "Stunning Fist": "An unarmed attack at -4 that can hold the target for a round, if they fail a Fortitude save. It uses your Wisdom.",
    "Rapid Shot": "1 more attack a round with bows, slings and thrown weapons, but -2 on all of them. Not for crossbows.",
    "Ricochet": "Your shot bounces to other enemies: 1 bounce for every 6 levels, each at 5 less attack.",
    # ---- defence and hit points
    "Armor Skin": "+2 AC, always on. It adds to everything else.",
    "Toughness": "+1 hit point for every level you have: +30 at level 30.",
    "Epic Toughness": "+20 hit points. You can take it several times.",
    "Dodge": "+1 dodge AC against the enemy you're fighting. Other feats and classes need it first.",
    "Mobility": "+4 dodge AC against the free attacks enemies get when you move past them.",
    "Spring Attack": "Enemies get no free attacks at you when you move around in a fight.",
    "Epic Dodge": "You avoid the first attack that would hit you each round. It halves the AC you get from Divine Shield.",
    "Divine Shield": "Spends a Turn Undead to add your Charisma bonus to your AC, for as many rounds as that bonus. It doesn't add up with a "
                     "Monk's Wisdom AC, and a Warlock's Epic Pact turns it off.",
    "Epic Damage Reduction": "Takes 3 off every physical hit. You can take it 3 times, for 9 in all.",
    "Self-Concealment": "Attacks miss you 10% of the time. You can take it several times, for 10% more each.",
    "Deflect Arrows": "Once a round, you can knock an arrow or bolt aside with a Reflex save (DC 20).",
    "Armor Proficiency": "Lets you wear this kind of armor.",
    "Shield Proficiency": "Lets you use shields.",
    # ---- saving throws
    "Iron Will": "+2 Will saves.", "Great Fortitude": "+2 Fortitude saves.", "Lightning Reflexes": "+2 Reflex saves.",
    "Epic Will": "+4 Will saves.", "Epic Fortitude": "+4 Fortitude saves.", "Epic Reflexes": "+4 Reflex saves.",
    "Luck of Heroes": "+1 on all three saves.",
    "Strong Soul": "+1 Fortitude and Will saves, and +1 more against death magic.",
    "Bullheaded": "+1 Will saves, and +2 against Taunt.",
    "Snake Blood": "+1 Reflex saves, and +2 Fortitude against poison.",
    "Resist Poison": "+4 Fortitude saves against poison.",
    "Perfect Health": "You can't be poisoned or catch a disease.",
    "Arcane Defense": "+2 on saves against spells of one school.",
    "Arcane Defense (Abjuration)": "+2 on saves against Abjuration spells, and your spells are harder to dispel (2 caster levels higher).",
    # ---- skills
    "Skill Focus": "+5 on one skill.",
    "Epic Skill Focus": "+10 on one skill. It adds to Skill Focus, for +15 with both.",
    "Alertness": "+2 Spot and Listen.", "Artist": "+2 Perform and Spot.", "Stealthy": "+2 Hide and Move Silently.",
    "Blooded": "+2 initiative and Spot.", "Thug": "+2 initiative and Leadership.",
    "Epic Reputation": "+4 Bluff, Intimidate, Leadership and Taunt, and you count as a noble in some places.",
    "Improved Initiative": "+4 initiative: you more often act first in a fight.",
    "Superior Initiative": "+8 initiative: you more often act first in a fight.",
    # ---- magic
    "Spell Focus": "+2 to the save DC of your spells from one school, so enemies resist them less.",
    "Greater Spell Focus": "+4 in all to the save DC of your spells from one school, instead of Spell Focus's +2.",
    "Epic Spell Focus": "+6 in all to the save DC of your spells from one school. Some schools get extras on Arelith: see the game's text.",
    "Spell Penetration": "+2 to get your spells through spell resistance.",
    "Greater Spell Penetration": "+4 to get your spells through spell resistance.",
    "Epic Spell Penetration": "+6 to get your spells through spell resistance.",
    "Combat Casting": "No -4 penalty to Concentration when you cast close to an enemy.",
    "Improved Combat Casting": "Enemies get no free attack at you when you cast next to them.",
    "Extend Spell": "Lets you prepare spells that last twice as long, in a slot 1 level higher.",
    "Empower Spell": "Lets you prepare spells with half as much damage or effect again, in a slot 2 levels higher.",
    "Maximize Spell": "Lets you prepare spells that always roll the highest, in a slot 3 levels higher.",
    "Quicken Spell": "Lets you prepare spells that go off at once and leave you time for another action, in a slot 1 level higher.",
    "Silent Spell": "Lets you prepare spells you can cast while silenced, in a slot 1 level higher.",
    "Still Spell": "Lets you prepare spells that armor can't make fail, in a slot 1 level higher.",
    "Automatic Still Spell I": "Armor can't make your spells of level 0 to 3 fail, and all your spells fail 5% less.",
    "Automatic Still Spell III": "Armor can't make any of your spells fail.",
    "Scribe Scroll": "Make scrolls of the spells you know, for gold and a little XP.",
    "Brew Potion": "Make potions of spells up to level 3, for gold and a little XP.",
    "Craft Wand": "Make wands of spells up to level 4, for gold and XP.",
    "Improved Turning": "6 more Turn Undead uses, and stronger ones. They come back twice as fast. Good fuel for Divine Might and Divine Shield.",
    # ---- epic spells
    "Epic Spell: Epic Mage Armor": "A spell on yourself: +20 AC, 5 of each kind (armor, shield, natural and deflection).",
    "Epic Spell: Planar Conduit": "Summons a powerful creature from another plane.",
    "Epic Spell: Elemental Avatar": "A stance that wraps you in an element: damage reduction, shield AC, regeneration and damage to those around "
                                    "you. You can't summon, and it switches off Divine Might and Divine Shield.",
    "Epic Spell: Hellball": "A huge blast that hurts everything in it, with no save. Without Epic Spell Focus (Evocation) it hurts you too.",
    "Epic Spell: Greater Ruin": "45d6 + 10 damage to one target, with no save. Without Epic Spell Focus (Evocation) it hurts you too.",
    "Epic Spell: Mummy Dust": "Summons a strong mummy warrior.", "Epic Spell: Dragon Knight": "Summons an adult red dragon to fight for you.",
    "Elemental Meteor": "20d6 damage in a huge area (Reflex for half; Evasion doesn't help), and leaves an elemental to fight for you.",
    # ---- songs
    "Curse Song": "A song that weakens the enemies around you: less attack, damage, saves and AC. Stronger with Perform and Bard levels.",
    "Lasting Inspiration": "Your songs last ten times longer.", "Lingering Song": "Your songs last 5 rounds longer.",
    "Extra Music": "4 more bard songs, and they come back 3 minutes sooner.",
    "Song of the Heart": "Makes your Bard Song one step stronger. Curse Song isn't changed.",
    "Unremitting Cadence I": "Your Bard spells up to level 3 last twice as long, and your songs count as 3 levels higher.",
    "Unremitting Cadence II": "All your Bard spells last twice as long, and your songs count as 3 more levels higher.",
    # ---- class feats
    "Slippery Mind": "When you fail a Will save against mind magic, you get a second try.",
    "Defensive Roll": "Once a day, a Reflex save halves a blow that would have killed you.",
    "Improved Evasion": "No damage at all when you make a Reflex save for half, and only half when you fail it.",
    "Crippling Strike": "Your sneak attacks also take 2 Strength off the target.",
    "Skill Mastery": "+4 and an automatic 20 on Disable Trap, Open Lock and Set Trap, even in a fight.",
    "Opportunist": "+4 attack on the free attacks you get when enemies move past you, and +4 to stealth skills for them.",
    "Method: Signature Weapon": "More attack and Intimidate with one kind of weapon that you choose in game.",
    "Method: Grenadier Basics": "Opens up the Rogue's grenades, a new one every couple of levels from Rogue 12.",
    "Method: Skirmish Maneuver": "+2 Hide and Move Silently, and better Dirty Fighting.",
    "Method: Gruesome Technique": "Enemies near you may flee when you kill someone, set off a trap or throw a grenade.",
    "Epic Fiendish Servant": "Your Blackguard's summoned fiend becomes a much stronger one.",
    "Epic Shadowlord": "Your summoned shadow becomes a much stronger one, and grows with your Shadowdancer levels.",
    "Weapon of Choice": "The weapon your Weapon Master feats work with. Pick the one this build fights with.",
    "Secret Knowledge of Health": "+30 hit points.", "Secret Knowledge of Dodge Trick": "+1 dodge AC.",
    "Secret Knowledge of Weapon Trick": "+1 attack.",
    "Pact": "Your Warlock's patron. It decides which damage your Eldritch Blast can do, some bonuses, and the spells you cast at will.",
    "Greater Pact": "A stronger bond with your patron: more kinds of blast damage, better bonuses and more spells at will.",
    "Epic Pact": "The strongest bond with your patron: more blast damage types, bonuses and spells at will. It switches off Divine Might and "
                 "Divine Shield.",
    "Eldritch Mastery": "2d6 more Eldritch Blast damage and +1 on its attack rolls.",
    "Greater Eldritch Mastery": "4d6 more Eldritch Blast damage and +2 on its attack rolls. It adds to Eldritch Mastery.",
    "Epic Eldritch Mastery": "6d6 more Eldritch Blast damage and +3 on its attack rolls. It adds to the other two Masteries.",
    "Agonizing Blast": "Adds your Charisma bonus to Eldritch Blast damage.",
    "Eldritch Spear": "Your Eldritch Blast reaches much further.",
    "Eldritch Chain": "Your Eldritch Spear jumps to up to 2 more targets, for less damage.",
    "Precision Blast": "Adds your Dexterity bonus to Eldritch Blast attack rolls, and concealment no longer stops them.",
}
for _g in R.GREAT_ABILITY:
    for _a in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"):
        SHORT[_g + _a] = f"+1 {_a} for good. It counts for everything, like the +1 at every fourth level."
# extras that come with one skill (wiki, Feat changes)
for _g in ("Skill Focus", "Epic Skill Focus"):
    _n = "+5" if _g == "Skill Focus" else "+10"
    for _a, _b in (("Hide", "Move Silently"), ("Listen", "Spot")):
        for _x, _y in ((_a, _b), (_b, _a)):
            SHORT[f"{_g} ({_x})"] = f"{_n} {_x}, and the same feat for {_y} comes free with it."
    SHORT[f"{_g} (Craft Mastery)"] = f"{_n} crafting points, and you can enchant one tier higher."
SHORT["Skill Focus (Perform)"] = "+5 Perform, and your bard songs come back 3 minutes sooner."


def family(name):
    """The name without its brackets or number: "Skill Focus" of "Skill Focus (Hide)", "Epic Toughness" of "Epic Toughness II"."""
    return re.sub(r"\s*\([^)]*\)$|\s+[IVX]+$", "", name)


def short(name):
    """A feat in a line or two of plain words, or "" for the ones that only have the game's own text."""
    return SHORT.get(name) or SHORT.get(family(name), "")


def text(feat):
    """The game's own words, without the lines the picker already shows another way."""
    t = re.sub(r"(?im)^\s*(type of feat|prerequisites?|required for)\s*:[^\n]*\n?", "", feat["description"])
    return re.sub(r"(?m)^\s*Specifics:\s*", "", t).strip()


def group(planner, level, feat):
    """The heading a feat goes under: the class of yours it comes from, or what it's for."""
    d, fam = planner.d, family(feat["name"])
    if not feat["all_classes"] and fam not in IN_GROUP:
        lists = d.feat_classes.get(feat["id"], {})
        mine = planner.classes_up_to(level)
        cid = next((c for c in sorted(mine, key=lambda c: -mine[c]) if c in lists), None)
        return d.classes[cid]["name"] if cid is not None else OTHER
    return IN_GROUP.get(fam) or (EPIC_SPELLS if fam.startswith("Epic Spell:") else OTHER)


def level_slots(planner, level):
    """The feat slots of a level, picked ones first, for the Levels list: [{"key", "kind", "cid", "label", "ask", "feat"}]. "ask" is
    what an empty one says; a feat whose slot is gone (its class changed) has no kind."""
    d, picks, out = planner.d, planner.b.levels[level - 1]["feats"], []
    slots = planner.slots_at(level) if planner.class_level_at(level)[0] is not None else []
    for key, kind, cid in slots:
        race = key.startswith("race")
        who = "" if kind == "general" and not race else "Race" if race else d.classes[cid]["name"]
        out.append({"key": key, "kind": kind, "cid": cid, "label": f"{who} bonus feat" if who else "General feat",
                    "ask": f"+ {who} feat" if who else "+ Pick a feat", "feat": d.feat_name(picks[key]) if picks.get(key) is not None else ""})
    have = {s[0] for s in slots}
    out += [{"key": k, "kind": None, "cid": None, "label": "No slot for this any more", "ask": "", "feat": d.feat_name(f)}
            for k, f in picks.items() if k not in have]
    return sorted(out, key=lambda s: not s["feat"])


class Slot:
    """One feat slot of a build: what can go in it."""

    def __init__(self, planner, level, key, kind, cid):
        self.p, self.level, self.key, self.kind, self.cid = planner, level, key, kind, cid
        self.owned = planner.owned_for_pick(level, key)
        d, self.feats = planner.d, []
        for f in d.feats.values():
            if (f["requires"].get("spell_level") or 0) >= 100 or re.match(r"(DM|Player) Tool \d", f["name"]):
                continue
            fits, why = planner.slot_allows(kind, cid, f["id"], level)
            if not fits and kind == "general" and not f["all_classes"] and f["id"] not in d.feat_classes:
                continue                                        # nobody can take it (DM tools and the like)
            reasons = ([] if fits else [why]) + planner.check_feat(f["id"], level, self.owned)
            hard = any(not x.startswith("~") for x in reasons)
            self.feats.append({"id": f["id"], "name": f["name"], "label": f["name"], "can": not hard, "warn": bool(reasons) and not hard,
                               "why": [x.lstrip("~") for x in reasons], "short": short(f["name"]), "group": group(planner, level, f)})
        self.feats.sort(key=lambda r: (not r["can"], r["name"]))

    def rows(self, search="", every=False, grouped=True):
        """[(heading, [feat, or {"family": name, "rows": [feat, ...]}])]. A search leaves the headings out: names first, then feats
        whose description has the words. Many of one kind (Skill Focus) go together under their name."""
        q = search.lower().split()
        got = [r for r in self.feats if every or r["can"]]
        if q:
            hit = [(0 if all(w in r["name"].lower() for w in q) else 1 if all(w in (r["name"] + " " + r["short"]).lower() for w in q) else 2, r)
                   for r in got]
            return [("", [r for n in (0, 1) for m, r in hit if m == n])] if any(m < 2 for m, _ in hit) else []
        if not grouped:
            return [("", got)] if got else []
        by = {}
        for r in got:
            by.setdefault(r["group"], []).append(r)
        mine = [g for g in by if g not in GROUPS]
        names = [self.p.d.classes[self.cid]["name"]] if self.kind == "bonus" and self.cid is not None else []
        mine.sort(key=lambda g: (g not in names, g))
        return [(g + " feats" if g in mine else g, self._families(by[g])) for g in mine + [g for g in GROUPS if g in by]]

    @staticmethod
    def _families(rows):
        kinds, out = {}, []
        for r in rows:
            if r["name"].endswith(")") or r["name"].startswith("Favored Enemy: "):
                kinds.setdefault(re.sub(r"\s*\([^)]*\)$|: .*$", "", r["name"]), []).append(r)
        kinds = {k: v for k, v in kinds.items() if len(v) > 2}
        done = set()
        for r in rows:
            k = re.sub(r"\s*\([^)]*\)$|: .*$", "", r["name"])
            if k not in kinds or r not in kinds[k]:
                out.append(r)
            elif k not in done:
                done.add(k)
                out.append({"family": k, "can": any(x["can"] for x in kinds[k]), "short": SHORT.get(k, ""),
                            "rows": [dict(x, label=x["name"][len(k):].strip(" ():")) for x in kinds[k]]})
        out.sort(key=lambda r: (not r["can"], r.get("family") or r["name"]))
        return out

    def about(self, fid):
        """Everything the picker says about one feat."""
        f, r = self.p.d.feats[fid], next((x for x in self.feats if x["id"] == fid), None)
        return {"id": fid, "name": f["name"], "why": r["why"] if r else [], "can": bool(r and r["can"]), "short": short(f["name"]),
                "requires": "; ".join(self.p.describe_requirements(fid)) or "nothing", "text": text(f)}
