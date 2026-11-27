# Monk rework (Arelith) — notes

Source: "Monk Rework Public Details (NWN Arelith)", a published Google Doc (last updated 16 November 2026), read 2026-11-21:
https://docs.google.com/document/d/e/2PACX-1vTHOkFH7x6XLz_cit6IfodbMVwjo_dfnSO-rc8N0Vjo7o2_3rtV7aUpylDAxcetwplZcQv9SPuRQzcj/pub

Notes in my own words, for Build Buddy. Newer than the wiki's Monk page.

## Core
- Saves: no primary save; "medium" on all three. Matches Arelith's game files (CLS_SAVTHR_MONK2: +1 at level 1, +9 at 20). The wiki page (all three good) is out of date.
- Hit die d8; BAB 3/4; skill points 6 + Int (x4 at level 1). Lawful only.
- Class skills: Climb, Concentration, Craft Mastery, Discipline, Heal, Hide, Intimidate, Listen, Lore, Move Silently, Perform, Parry, Ride, Sail, Spot, Tumble.
- Monk bonuses only in light or no armour, never with a shield; some are reduced in light armour.
- Monk weapons: Cane, Club, Great Club, Quarterstaff, Giant Club, Kama, Katana, Wakizashi, Nodachi, Sai, Katar, Shuriken, Spear, Naginata, Pike, Yari, Giant Spear.
- Unarmed attacks per round still rise earlier than usual; Flurry of Blows +1 attack at -2 AB (the old -3 is now -5 for monk weapons).
- Removed: Ki Strike 2/3, Improved Ki Strike 5, Perfect Self's DR, Diamond Soul (its SR moves to Spirit Shield), the old +1 AC every 5 monk levels. Many former free feats now taken as bonus feats.

## Disciplines (Spirit, Martial, Body, Mind)
Tiers by monk level: Novice 2, Practitioner 7, Adept 11, Master 21, Ascension 25 (one discipline only).
Soft saves: Martial Reflex +1/+2/+3/+4, Body Fortitude +1/+2/+3/+4, Mind Will +1/+2/+3/+4 (Practitioner to Ascension); Spirit Death +1/+2 then universal +1/+2.
- Ki Barrier (Body): Wisdom bonus as shield AC with no armour; 2/3 in light armour; up to half monk level of it applies vs touch (all of it at Adept); +1 at Master; 1:1 in light armour at Ascension.
- Ki Strike (Body, from Adept): unarmed AB and damage +(tier - 1); stacks with gauntlet AB but not for piercing DR. Improved Ki Strike (epic): +1 more.
- Spirit Shield: SR = 10 + 1 per 2 monk levels + 2 per discipline tier + 2 per Improved Spell Resistance (max 5).
- Martial Art of War: +1 AB unarmed or with monk weapons at Adept and Master; Ascension +1 AB more and Flurry costs 1 AB.
- Drunken Self stance: +2 dodge AC, +2 AB, +3 saves with -1 AC, -1 AB, -2 saves disadvantages (Master two advantages, Ascension no disadvantages).
- Plus many actives (Quivering Palm, Empty Body, Wholeness of Body, katas, Harden, Meditation...) that don't change a build's static numbers.

## Not read yet
The doc links two Google Sheets: the discipline feat list (which feats at which level) and the saves table (exact save values). Build Buddy needs both.

## The sheets (read 2026-11-21)
Source: "Monk Overhaul Discipline Feat List (NWN Arelith)", a published Google Sheet (dated 11/14/2026):
https://docs.google.com/spreadsheets/d/e/2PACX-1vTN1j_i-gM-C6AXaXklIQ2GTVb7pYy-fQJILTmteoNSKUtftKmdYHS2bfjZeRCT7RfFw_5T-_FnqxzT/pubhtml

- Saving Throw Progression tab: Arelith's monk uses the "Adjusted Medium" column for all three saves:
  levels 1-20 = 1, 2, 2, 3, 3, 3, 4, 4, 5, 5, 5, 6, 6, 7, 7, 7, 8, 8, 9, 9.
  Identical to the game files (CLS_SAVTHR_MONK2). (Low = floor(L/3); Medium = floor(5L/12 + 1); High = floor(L/2 + 2).)
- Bonus feats at monk levels 2, 3, 5, 7, 9 ... 29 (and 30): identical to the game files.
- Discipline tiers: Novice (level 2), Practitioner (7), Adept (13 in the sheet; 11 in the doc: conflict), Master (21), Ascension (25).
- Discipline feats by tier (Body / Mind / Spirit / Martial):
  - Novice: Ki Barrier, Ki Sprint / Skilled Rhetorician, Innovation, Still Mind / Exemplary Orator, Meditation, Mantra / Improved Unarmed Strike, Brawler, Two-Weapon Fighting.
  - Practitioner: Ki Strike, Wholeness of Body, Empty Body, Evasion / Brilliance, Slippery Mind, Mental Fortress / Worship, Prayer / Pugilist, Deflect Arrows, Martial Katas, Circle Kick.
  - Adept: Improved Evasion, Diamond Body, Purity of Body / Perfect Self / Serendipity / Defensive Roll, Improved Two-Weapon Fighting, Advanced Katas, Uncanny Dodge.
  - Master: Keen Senses (Spirit column), Reincarnation (Martial column) as the sheet lays it out.
- Taken with general or bonus feats (monk-only and others): Stance: Equipoise, Techniques (Drunken Fist, Open Hand of Deliverance, Thousand Hand Godly Fist, Beggar's Staff, Eight Trigram Spear, Dragon Sundering Eighteen Palm, Nine Sword of the Recluse, Blooming Blood Lotus, Night Fang Piercer Art), Quivering Palm, Stunning Fist, Grasp of Hu Sen, Improved Ki Strike, Spirit Shield, Flurry of Blows, Flesh of Steel, Skin of Bronze, Bone of Stone, Hymn, Meridian Flow Yin/Yang, Improved Meridian Flow I-X; plus Arcane Defense, Spell Focus, Greater/Epic Spell Focus, resistances, Epic Damage Reduction, Epic Toughness, Great Smiting.
- Monk weapons column adds Dagger, Dart, Handaxe, Light Crossbow, Sling and Colossal Spear to the doc's list.

## Kenji's update (Discord, pasted by the user 2026-11-27) and the wiki page (read 2026-11-27)
- Body: Ki Strike and Evasion at Practitioner, Purity of Body at Adept. Martial: Circle Kick and Two-Weapon Fighting at
  Novice, Deflect Arrows at Practitioner, Uncanny Dodge at Adept (the wiki still lists Circle Kick at Practitioner).
- Harden actives: 50% immunity to all damage (was 25%). Flesh of Steel DR: Novice 10/+1 5/+3; Practitioner 10/+2 5/+4;
  Adept 15/+1 10/+3 5/+5; Master 15/+2 10/+4 5/+6; Ascension 20/+1 15/+3 10/+5 5/+7.
- Wholeness of Body: Spirit Ascension heals allies in a colossal area. Empty Body: Spirit Master +1 turn.
- Martial: Adept +1 AB unarmed or with a monk weapon (not Sure Strike); Ascension makes Flurry -1 instead of -2.
- Adept tier is at Monk 13 (the wiki table and the feats' prerequisites).
