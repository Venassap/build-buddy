# Class synergies — what the wiki says (read from the saved class pages, wiki read 2026-11-21)

Not built yet. Gathered 2026-11-23 for the "synergies" job. Sources: data/wiki/arelith_wiki_pages.json
(all class pages). Each item: where it's written, and whether Build Buddy uses it now.

## 1. Caster level (CL) and CL vs dispels  — Build Buddy works out NO caster levels yet
Buffs now use the CL typed on the Buffs tab, or the character level.

| Source | Rule (wiki wording, shortened) |
|---|---|
| Cleric Warpriest | If Warpriest levels are the majority: Paladin, Blackguard, Liberator, Harbinger, Ranger, Barbarian, Knight, Divine Champion, Fighter give 1/2 their levels to CL, full to CL vs dispel. Examples: WP17/Knight10/Monk3 = CL 23, dispel 28; WP23/Ftr4/Monk3 = 26 / 28; WP21/Ftr4/Rgr5 = 26 / 30. User: Ftr10/WP20 = CL 25. |
| Cleric Seeker | +3 CL at level 21. 3/4 of Rogue levels as CL (Cleric 23/Rogue 4/Monk 3 = 29; Cleric 23/Rogue 3/Ftr 4 = 28). |
| Cleric -> Favored Soul | 2/3 Cleric levels count toward Favored Soul CL (not the other way). FS levels count toward Cleric path progression. FS 21: +3 dispel resistance (not with Warpriest synergy or Seeker epic CL; the higher counts). |
| Cleric Evangelist | Bard levels give 1/2 CL and full CL vs dispel. |
| Wizard | +3 CL from Wizard 21; from 28 it turns into CL vs dispel: 28 = +2/+1, 29 = +1/+2, 30 = +0/+3. |
| Paladin / Ranger 21 | +3 CL vs dispels. Paladin 21 + Harper Priest 3: 2 less CL vs dispels. |
| Bard 21+ | +3 vs dispels unless also Paladin, Blackguard, Zhent Enforcer, Harper Paragon, Cleric or Harbinger. |
| Arcane Archer | AA levels count as CL if AA >= caster levels, else half (Wizard/Sorcerer); always full vs dispel. Spell slots: 11 Wiz / 19 AA = 18th-level slots, CL 30. Synergises with Bard, Sorcerer, Spellsword, Warlock, Wizard. |
| Pale Master | Bonus spells per day at PM 1,3,5...19 as a level in the highest caster class (not spells known). +1 CL for necromancy per PM level (Arelith). Full levels vs dispel. Adds to Undead caster level. |
| Red Dragon Disciple | Sorcerer: half RDD levels as CL, full vs dispel. Bard: see the Bard table. |
| Loremaster | CL bonus (25 Sorc / 5 LM = CL 28, dispel 28); scroll / wand mastery CL. |
| Shadowdancer (Shadow Mage) | Shadowdancer levels count toward the primary caster level (not slots / spells known): 4 Sorc / 10 SD = CL 14, circle 2 spells. |
| Harper Scout | Levels 1, 3, 5 add caster level (DC, penetration, dispel; Wizard and divine slots, not Sorcerer). |
| Harper Mage / Priest / Master Harper | Each level +1 arcane / divine CL (DC, penetration, dispel). Master Harper 1: song and arcane CL as if Bard one level higher. |
| Dirgesinger | +1 CL to Evangelist, Herald of the Grave Harbinger and Bard; 1:2 CL with Assassin if Bard levels. |
| Shaman (majority levels) | Each multiclass: more CL for its first 2 levels, then 1/3 per level; examples 23 Sha/3 Barb/4 Rgr = 28; 20 Sha/6 Ftr/4 Monk = 26; 27 Sha/3 Monk = 29. 1/3 Bard and 1/3 Ranger levels to CL vs dispel. |
| Divine Champion domain | Domain power CL = 10 + Champion levels, at most the total level. |
| Warlock | Harbinger: +1 Eldritch Blast CL per 2 Harbinger levels (only that). |
| Spellsword | 2 Spellsword counts as Wizard/Sorcerer levels for Tenser's 80% requirement. |

## 2. Bard Song / Curse Song level and charges
Bard page "Bard Synergies" table (song level, charges, Bard CL, dispel CL per class): Bard 1:1; Arcane Archer
(1:2 / 1:3 / 1:4 by which has more levels); Assassin 2:3 (needs Dirgesinger); Cleric Evangelist 2:3 song, 1:3
charges, 1:2 CL; Dirgesinger 1:2 Bard Song, 1:1 Curse Song; Dragon Disciple (like AA; needs 4 more Bard levels for
CL); Harper Paragon 1:5; Master Harper 1:1; Loremaster +1 at LM 4, +2 at LM 5; Pale Master 1:2; Shaman 1:3;
Warlock 1:3 / 2:3 with (Greater) Eldritch Euphony; Zhent Enforcer 1:5; Zhent Operative 1:1.
Also: Harbinger Herald of the Grave 2/3 to Curse Song power, 1/2 to curse charges (user: Harb 26 / Bard 4 = Curse
Song 17). Unremitting Cadence I and II +3 song levels each. Band: +2 song levels per other singer with 10+, up to 30.

Per-song synergy class ("Synergy Bonus": scales 1:1 with that class, up to the song's own level; wiki says this is
UNCONFIRMED / test on the PGCC): Pilfering Poem - Rogue; Sea Shanty - Swashbuckler; Draconic Dirge - Fighter;
Frostbound Round - Barbarian; Sentinel's Song - Knight; Traveler's Tune - Ranger; Purser's Piece - Loremaster;
Deceptive Ditty - Shadowdancer; Miner's Melody - Earthkin Defender; Ranger's Round - Ranger.
Example on the page: Bard 20 / Fighter 10 sings Draconic Dirge at 30, all other songs at 20 (Perform requirement
still applies: 70 for level 30). User: Bard 20 / Knight 10 sings Sentinel's Song as Bard 30.
The song tables (18 Bard Songs, 9 Curse Songs, bonuses per effective level 1-30, Perform requirement 2 per level)
are on the Bard page: enough to build a "songs" buff with real numbers.

## 3. Class features that count other classes' levels (not CL)
- Rogue-likes (Assassin, Harper Scout, Invisible Blade, Rogue, Shadowdancer, Zhent Operative) stack with Rogue for
  Lightly Armored dodge AC, specialty weapon AB (+1 at 19, +2 at 24), stealth speed; Rogue levels needed.
- Seeker Cleric: 2/3 Cleric levels toward Ranger, Rogue, Assassin, Swashbuckler progressions (sneak attack already in).
- Warpriest: 1/3 Cleric toward Ranger and Barbarian (rage AB/damage, dodge AC), 2/3 toward Monk Whirlwind / Ki Strike.
- Shaman (majority): pre-epic BAB lost regained as soft AB with a full-BAB class; 2/3 Shaman levels toward Barbarian
  rage / dodge / tribal path and Ranger progressions.
- Knight + Cavalier stack for horse tier. Harper Priest / Paragon count for Paladin oath tiers (16, 26).
- Harbinger patronages: Lurker (Harbinger/6 for Shadowdancer abilities), Eternal Hunter (sneak 1d6 per 6 Harbinger
  levels, not with Blackguard), Divine Patronage (Divine Synergy at 23).
- Divine Synergy feat: Blackguard 17, Liberator 16, Paladin 21, Warpriest 21, Harbinger Divine Patronage 23.

## Confirmed in game (user, 2026-11-23, Brando: Bard 20 / Knight 10, Perform 70, Epic Skill Focus: Perform)
- The game prints a debug line when singing: "Effective song level is [30] due to Effective Bard Level: [20] and
  Bonus Levels: [10]" (Sentinel's Song) / "[20] ... Bonus Levels: [0]" (Classic Chorus). Use it for every song test.
- Per-song synergy is real: Knight levels count 1:1 for Sentinel's Song only.
- Sentinel's Song at 30 gave: +5 dodge AC, +5 all skills, +2 universal saves, +3 AB, +2 bludgeoning (the Bardic
  Rhythm baseline at its top values), DR 5/+5, See Invisibility (the "ESF: Perform Bonus" column = what Epic Skill
  Focus: Perform adds), Ultravision. Spot/Listen +0: the user has no ranks in them (song skill bonus needs ranks?).
- Classic Chorus at 20 gave: +3 dodge, +3 all skills, +3 universal saves, +2 AB, +3 bludgeoning, +2 vs Mind and
  +2 vs Death (its ESF: Perform bonus).
- The saved wiki text lost the song tables' column spans (merged cells), so which level each value starts at isn't
  in it: re-read the Bard page's HTML (Claude in Chrome, action=render) when building the songs.

## Caster level can't be read in game (user, 2026-11-23)
Players just take their caster class level as their CL (Sorcerer 27 / Rogue 3 = CL 27). Working it out from all the wiki rules is where Build Buddy helps most. Check it in game only indirectly: a spell whose duration is per caster level (e.g. Mage Armor, 1 hour per level), timed by Arelith Buddy's buff timer from the icon click.

## Test 1: Bard 20 / Fighter 10 (Barick Krows, 2026-11-24; Build tests for Claude\bard20 fight10 songs and cl test.txt)
- Draconic Dirge: "Effective song level is [30] due to Effective Bard Level: [20] and Bonus Levels: [10]" (Fighter
  synergy, as the wiki says). Gave: +5 dodge, +5 all skills, +2 universal saves, +3 AB, +2 bludgeoning (baseline at
  30), and the song: +4 dodge vs Dragon, +4 saves vs Fear, +7 AB vs Dragon, +4 Divine damage vs Dragon, Fear
  immunity, 15% immunity to electrical / cold / acid / fire.
- Classic Chorus: [20] + [0]: +3 dodge, +3 skills, +3 saves, +2 vs Mind, +2 vs Death, +2 AB, +3 bludgeoning
  (same as Brando's Bard 20 / Knight 10).
- Caster level: Mass Haste (1 round = 6 s per caster level) showed 1min 59sec two seconds after casting = about
  120 s = CL 20. Fighter adds no Bard CL, as expected.

## Test 2: Bard 20 / Pale Master 10 (Hent Goodman, 2026-11-24; bard20 pm10 songs and cl test.txt)
- Every song: "Effective song level is [25] due to Effective Bard Level: [25] and Bonus Levels: [0]". So Pale Master
  counts 1:2 into the EFFECTIVE BARD LEVEL (all songs), not as per-song "bonus levels" like Fighter / Knight.
- Song length: 2min 28sec two seconds in = 150 s = 25 rounds (at 20 it was 120 s): 1 round per effective song level.
- At 25 the baseline gave +4 dodge, +4 skills, +2 saves, +2 AB, +2 bludgeoning.
  Classic Chorus: +1 saves, +1 bludgeoning more, +2 vs Mind, +2 vs Death.
  Sea Shanty: +4 saves vs Electricity, +2 Cold damage, Sail +0 (no ranks).
  Selfish Solo: +2 dodge AC more, +1 saves (3 total), +2 slashing, +10% move speed, regeneration +4, Search +0 (no ranks).
- Caster level: Mass Haste 2min 29sec two seconds in = about 150 s = CL 25 (Pale Master 10 adds 5 to the Bard CL).
- "Pale Master Bonus [+3 Dodge]: Permanent" = Arelith's Bone Skin (+1 at PM 1, +1 every 4th level): added to
  Build Buddy 2026-11-24.

## Test 2b: Bard 20 / Dirgesinger 10 (Piel Addams, 2026-11-24; bard20 dirge10 songs and cl test.txt)
- Bard Song (Classic Chorus): "Effective song level is [25] due to Effective Bard Level: [25] and Bonus Levels: [0]"
  = Dirgesinger 1:2 into the effective Bard level, as the wiki table says.
- Extra on Bard Song: +3 dodge AC vs Undead, +3 AB vs Undead, +3 saves vs Death, +3 vs Fear = Dirgesinger's Macabre
  Eulogy (I, II, III at Dirgesinger 3, 6, 9: +1 each).
- Song length 9 min (not 25 rounds): fits Lasting Inspiration without Lingering Song (wiki: with Lasting
  Inspiration the song level adds no rounds; 10 rounds x 10 = 100 rounds = 10 min, seen 2 s in as "9min"). The
  user clicked "recommended" feats, so he may have it.
- Curse Song (Trapper's Tune): "[DEBUG] Base Curse Song Level: 20, gaining 0 bonus levels, capped at 30".
  (SETTLED in test 2d below: the wiki is RIGHT, the debug line shows only the Bard part.)
  CONFLICT: the wiki says Dirgesinger counts 1:1 for Curse Song (would be 30). In game: 20. To check with
  Bard 10 / Dirgesinger 20.
- Caster level: Mass Haste 2min 59sec two seconds in = about 180 s = CL 30: Dirgesinger 1:1 to Bard CL (wiki table).
  The page's extra "+1 CL to Bard" didn't show (or CL is capped at 30).

## Test 2c: Bard 10 / Dirgesinger 10 / Fighter 10 (Mathan Marniman, 2026-11-24)
- Bard Song (Classic Chorus): [15] = Bard 10 + Dirgesinger 10 / 2. Macabre Eulogy +3 vs Undead / Death / Fear again.
- Curse Song (Trapper's Tune): "Base Curse Song Level: 10, gaining 0 bonus levels, capped at 20".
  With Piel (Bard 20 / Dirge 10: base 20, cap 30): (WRONG, see test 2d) BASE CURSE LEVEL = BARD LEVELS ONLY; Dirgesinger adds nothing to
  it (the wiki's "Dirgesinger 1:1 Curse Song" doesn't show). The cap is base x 2, at most 30 = the "Synergy Bonus"
  rule (bonus at most the song's own level). Bonus 0 because Trapper's Tune's synergy class is RANGER (Curse Song
  table: Venomous Verse - Assassin, Trapper's Tune - Ranger; the rest none).
- Caster level: Haste (1 round per level, like Mass Haste) 1min 59sec one second in = 120 s = CL 20 = Bard 10 +
  Dirgesinger 10 (1:1). Fighter adds nothing.

## Test 2d: Bard 20 / Dirgesinger 10 (Mathan rebuilt), Venomous Verse on a hostile (2026-11-24, pasted log)
- Debug: base 20, 0 bonus, cap 30 (same as Piel).
- Hit for 27 Poison (the curse's own damage) and 27 Entropy (Dirgesinger's curse damage, 1d4 per Dirgesinger level =
  10d4, average 25: fits). Poison save DC 26 (the wiki: ~26 from Bard 16 up: doesn't tell 20 from 30).
- The poison dice go up about 1d4 per 2 curse levels (table: 1d4 at 2 ... 14d4 at 28-29): level 20 = about 10d4
  (average 25), level 29-30 = about 14d4 (average 35). 27 fits 20 better; one roll isn't proof: more hits asked for.
- Curse Song rule still UNRESOLVED (builders say 30).
- MORE HITS (same session): Poison 27, 34, 34, 33, 27 (average 31); Entropy 27, 28, 25, 25, 23 (average 25.6 =
  Dirgesinger's 10d4, so the rolls are honest). A level-20 curse (about 10d4 poison, average 25) averaging 31 over
  five hits is very unlikely. The target saw Dodge AC -5 every time: the baseline song only reached 5 dodge at
  level 30 in the Bard Song tests (3 at 20, 4 at 25, 5 at 30). So the curse ACTS ABOVE 20, most likely 30, and the
  debug line's "Base Curse Song Level" leaves Dirgesinger out: the builders look right.
  To pin the exact level: read the Curse Song table's real layout (merged cells) from the wiki's HTML.
- READ FROM THE WIKI'S REAL TABLE (HTML with merged cells, 2026-11-24). Curse baseline (Bardic Rhythm) by curse
  level: AB 1 (1-9), 2 (10-27), 3 (28-29); Bludgeoning 1 (1-19), 2 (20-29); Uni saves 1 (1-19), 2 (20-29);
  Dodge AC 0 (1-4), 1 (5-9), 2 (10-14), 3 (15-24), 4 (25-27), 5 (28-29); All skills 0 (1-5), 1 (6-11), 2 (12-17),
  3 (18-23), 4 (24-29). Venomous Verse: Poison 1d4 per 2 levels (1d4 at 2-3 ... 10d4 at 20-21, 12d4 at 24-25,
  14d4 at 28-29); Save vs Poison 1 (5-9) ... 5 (25-29). Perform needed: 2 per level to 24 (48), then 60, 62 ... 68.
- So the target's Dodge -5 means the curse acted at level 28 or more: Dirgesinger DOES count for Curse Song (30,
  as the builders say); the debug line shows only the Bard part. The poison average (31 over 5 hits vs 35 for 14d4)
  is on the low side but possible. A second check: the target's AB penalty (-3 = 28+, -2 = below 28).
- CONFIRMED: the target's AB was -3 too (baseline curse -3 AB only at 28+). Curse Song level for Bard 20 /
  Dirgesinger 10 = 30: Bard + Dirgesinger levels (wiki table right; the curse debug line shows Bard levels only).

## Test 4: Cleric 20 (Evangelist) / Bard 10 (Gert Milliams, 2026-11-24)
- Classic Chorus: "[23] due to Effective Bard Level: [23]" = Bard 10 + 2/3 x Cleric 20 (13.3 rounded DOWN). Song
  length 2min 14sec three seconds in = about 138 s = 23 rounds.
- Haste (a CLERIC spell here: Clerics get Haste at spell level 5 on Arelith; the user picks Cleric or Bard spells): 2min 29sec one second in = 150 s = CL 25 = Cleric 20 + Bard 10 / 2. That is the Evangelist
  rule "Bard level provides 1/2 Caster Level" (Bard levels added at half onto the CLERIC CL). The Bard
  synergy table's "Cleric (Evangelist) Bard CL +1:2" is for BARD spells: Bard 10 + Cleric 20 / 2 = 20, not tested
  yet (cast Light, 1 hour per level, from the Bard spellbook; an Arelith hour = 20 real minutes, so CL = minutes / 20).
- BARD spells, CONFIRMED: Resistance gave DR 3/+3 (CL 14-20 on its scale) and, after re-levelling with Cha 11+,
  Expeditious Retreat (1 round per level) lasted 2 minutes = 20 rounds = Bard CL 20 = Bard 10 + Cleric 20 / 2.
  So each spellbook has its own CL: Evangelist Cleric 20 / Bard 10 = Cleric spells CL 25, Bard spells CL 20.
- Reminder (user): casting a spell of level N needs the casting ability at 10 + N (Bard Cha, Wizard Int, Cleric
  Wis...). With Cha 9 the Bard had cantrips only. Build Buddy could show the highest spell level each class can
  cast from its ability score (idea, not built).

## Test 5: Cleric 20 (Warpriest) / Fighter 10 (Nathello Asen, 2026-11-24)
- Haste (Cleric spell): 2min 34sec two seconds in, 2min 35sec right away = 156 s = 26 rounds = CL 26 (not 25).
- The Cleric page explains it: Warpriest "+1 Full Caster Level granted at majority of effective cleric levels, as
  soon as level 3" (effective cleric levels = Cleric + Favored Soul). So Warpriest CL = Cleric + 1/2 of the listed
  martial classes (Fighter, Knight, Paladin, Blackguard, Liberator, Harbinger, Ranger, Barbarian, Divine Champion),
  rounded down each, + 1 when Warpriest levels are the majority. The wiki's examples all fit: WP17/Knight10/Monk3 =
  17+5+1 = 23; WP23/Ftr4/Monk3 = 23+2+1 = 26; WP21/Ftr4/Rgr5 = 21+2+2+1 = 26. Monk adds nothing.

## Test 6: Sorcerer 20 / Red Dragon Disciple 10 (2026-11-24, screenshot)
- Haste clicked straight away: 2min 29sec = 150 s = CL 25 = Sorcerer 20 + RDD 10 / 2 (wiki: "Sorcerers receive half
  RDD levels as Caster Level"). As predicted.

## Test 7: Wizard 20 / Arcane Archer 10 (Anyndur Ju'enfallen, 2026-11-24, screenshot)
- Haste clicked straight away: 2min 59sec = 180 s = CL 30. NOT the wiki's 25 ("AA adds its levels as CL if AA >=
  caster levels, if not 1/2"): here AA 10 < Wizard 20 and AA still counted in full.
- The engine's own classes.2da values (ArcSpellLvlMod: AA 3, Pale Master 2, Dirgesinger 2, Harper Mage 1...) are
  for spell slots, not this CL: AA 3 would give +4 at AA 10, not +10. Arelith's scripts set the CL.
- Open: is AA always full now, or is the wiki's condition something else? Check: Wizard 25 / AA 5 -> 30 if full,
  27 if half. Or Expeditious Retreat (1 round per level) on the same character, to rule out a Haste quirk.
- Wizard 25 / AA 5: Haste 2min 59sec = CL 30 too. INCONCLUSIVE (my test was badly chosen): Wizard 21+ gets +3 CL
  (wiki table: +3 at Wizard 21-27), so half AA = 25 + 3 + 2 = 30, and full AA = 33, maybe capped at 30.
  Clean check: a character level 20 (no epic bonus, no cap), Wizard 14 / AA 6: full = CL 20 (Haste 2:00),
  half = CL 17 (Haste 1:42).
- Wizard 10 / AA 20: Haste = CL 30 (AA >= Wizard: full on any reading).
- DECISION (2026-11-24): Arcane Archer adds its levels to CL IN FULL, whatever the split. The one clean "fewer AA
  levels" test (Wizard 20 / AA 10, no epic bonus, no cap) gave full. The wiki's "half if AA < caster levels" is
  marked unconfirmed / probably out of date.
- CONFIRMED (user, 2026-11-24): Wizard 14 / AA 6 (character level 20) = CL 20; Wizard 8 / AA 10 = CL 18.
  Arcane Archer adds its levels IN FULL in every case. The wiki's half rule is wrong / out of date.

## Enchant Arrow (user, 2026-11-25, in game)
Sun Elf Wizard 10 / AA 20, Masterly Longbow (AB +1, Mighty +1), Str 17, Dex 8, WF Missile, Epic Prowess: sheet +26/+21/+16 (log +27) and 1d8+6. Enchant Arrow V = +5 enhancement on the arrows: replaces the bow's AB when higher, adds +5 damage. Passive (no activating). Built in 2026-11-25.

## Sheet vs log (user, 2026-11-25)
Arelith sheets often leave out bonuses (Arelith customisation): Rogue out of stealth +2 AB, small size +1 AB, Point Blank Shot +1 within 15 ft (all in Build Buddy now). Still unexplained: Wizard 10 / AA 20 with a Masterly Longbow: log +1 over the sheet at any range (28 close = sheet 26 + PBS + 1); unarmed sheet and log match (+24). So it's bow / arrow / AA. Test idea: damage at range (7-14 = AB only; up to 15 = +1 damage too).

## SOLVED (user, 2026-11-25): the Arcane Archer +1
Epic Prowess is left off the character sheet with ranged weapons (shown unarmed). NWN wiki: "not always listed on the character sheet - especially with ranged weapons. The bonus will always be used in combat". So Enchant Arrow +5 STACKS with the bow's Attack Bonus +1 (arrows vs launcher). Sheet 26, log 27; Build Buddy now gives 27 with a note.

## Assassin pass checks (user, 2026-11-25)
- Hidden Danger applies to darts and throwing axes (thrown) - as built.
- Poison save: Rogue 6 / Assassin 9 / Fighter 1, sheet Fortitude 9, log vs poison 13 = 9 + 4 (Assassin 9 // 2): the column is a save bonus vs poison - as built.
- Improved Keen Sense works (+2 Spot / Listen) - as built.

## Barbarian pass checks (user, 2026-11-25)
- Barbarian 30, Bronze Battleaxe: sheet +33 / 1d8+7; raging +35 and "+8 Slashing Damage" as its own line (1h value at 30); hits 12, 11 then 18, 19. As built.
- Rage physical immunity is bludgeoning / piercing / slashing. As built.
- Barbarian Dodge follows the table and the hard Con cap, also naked (the game only refreshes the AC on equipping something).

## Bard page pass (2026-11-25)
- Added from the wiki: song uses per the synergy table (each class rounded down, at least 3,
  Extra Music +4); cooldown 7.5 min - 15 s at song level 5/10/15/20/25/28 - 3 min with Extra Music,
  Skill Focus (Perform) or Artist, Curse Song 1 min faster (matches the wiki's three examples);
  Song of the Heart = the table's SOTH column (+1 per row, +5% immunity/concealment/speed, +1 soak on DR;
  Selfish Solo's own rows and the "-" rows get nothing); Lich Lyrics DC = level/2 + Cha mod/2 + Perform/5.
- In game (user, 2026-11-25): Bard 20 / Pale Master 10 has 18 Bard and 18 Curse Song uses (as
  calculated); the Song of the Heart tables are right; Greater Eldritch Euphony gives the better ratio.
- Was unclear: Warlock's Bard Song uses "+1:2/+1:3" (read as 1:2 with Greater Eldritch Euphony, 1:3 with
  Eldritch Euphony - confirmed); the Song of the Heart page settles ESF: Classic Chorus' +1 vs Mind/Death needs no ESF; only Lunar
  Lullaby (Mind), Ranger's Round (Magical Beasts) and Blacksmith's Ballad (Fire) need it. Arcane Anthem SR 18 -> 19.
- Not added: Bardic Knowledge (half its Lore counts for scrolls), languages, Band Mechanics (+2 song levels
  per other singer with 10+), CL vs dispels +3 at Bard 21 (pinned with dispels).

## Blackguard page pass (2026-11-25)
- Added: Dark Blessing (Cha to all saves; with Divine Grace too it counts once - untested), Fearless
  +2/+4/+6 vs fear and immunity at 9, Divine Smite line on melee weapons (Cha AB; combined Paladin / DC /
  BG / Harper Paragon / Zhent Enforcer levels up to 20 x (1 + Great Smiting tier / 2); uses and refresh),
  Blackguard Bull's Strength buff (+4 Str, replaces the spell), Aura of Despair buff note.
- Corrupt Weapon, tested on PGCC (user): the wiki page is right, the feat text wrong. +2 at 6, +3 at 10,
  +4 at 15, +5 at 20 (+6 with Unholy Accuracy); 2d6 divine vs Outsiders at 7 (sheet lists Imps, Gloamings,
  Giths, Outsiders), vs Dragons at 12, 2d6 vs Good at 16 in a type the weapon lacks (battleaxe -> Piercing).
- Blackguard Bull's Strength stacks with the spell / potion (+5 + 4 = +9), inside the +12 ability cap
  (user, in game).
- Not added: summons (pinned), poison DC, piety, Divine Synergy.

## Cavalier page pass (2026-11-25) - cavalier.py
- From the wiki page and the Cavalier Overhaul Spreadsheet v3.2 (Google Sheets, linked from the page), untested:
  Spirited Charge damage = Cavalier levels x 4 (x 5 with a cavalry weapon) + other levels x 4 + Str mod x
  (4, +1 slashing/piercing, +1 two-handed) + Dex mod at half that + dice (1d20 Lance/Spear); crit 150% (x2) /
  175% (x3); AB +2/+3/+4/+5 mounted, +1/+2/+3 on foot, +1/+1/+2 non-cavalry weapons; daze/stun/bull rush
  0.5-2 s; Size Matters (Light Flail, Spear exempt); bull rush Str mod + size + armour 0-3 + Cavalier level.
  Matches every row of the spreadsheet's damage table.
- Wiki conflict: the page's example "Cavalry Hammer at 30: 2d4 + 5 x 30" ignores Str and counts all 30 levels
  x 5; the spreadsheet counts Cavalier levels x 5, the rest x 4, plus Str. We use the spreadsheet.
- Unclear: momentum ("30% of charge damage at once, up to 60% over 2 seconds") - shown as full damage;
  x4 crit assumed 200%; which races are "Underdark characters" for the Dreadsteed (guessed Drow, Duergar, Derro).
- Mounts: Summon Mount by race / armour / arcane class and tier (Cavalier + Knight levels); Special Steeds
  priority list; Summon Mount cooldown 12 min - 1 per Cavalier level.
- Fixed on the way: Cavalier weapon proficiency now covers Pike; damage types for the weapon table's
  renamed / starred weapons (Pike, War Mace, Light Mace, Naginata, Cavalry weapons...) were "Physical".

### Cavalier charge test 1 (user, 2026-11-25; Human Fighter 20 / Cavalier 10, Str 27 on the sheet = hard 25 + 2
Fighter, Dex 10; bronze Cavalry Hammer 2d4 x3, Cavalry Sword 2d3 x2; logs in "Build tests for Claude")
- Debug lines: "Charge Str Multiplier" 4 hammer / 5 sword (matches); "Charge Crit Multiplier" 150 hammer (x3),
  125 sword (x2): 100% + 25% per multiplier step. The spreadsheet isn't wrong: its tabs are "Dev WM 5 / WM 7"
  (Weapon Master builds, Increased Multiplier +1 step; its header row says 125% for a plain weapon).
  A "devastating charge" is the charge crit: 108 -> 135. Test 5: it's its own roll - two attack crits gave a
  normal charge, a normal hit gave the devastating one.
- "Before recalculation" (full charge): hammer 172-178 = 170 + 2d4; sword 181-183 (base 177-179 + 2d3).
  Our formula gives 162 + 2d4 and 170 + 2d3: about 8 short. Fits: (hard Str mod 7, constant 142), (sheet mod 8,
  constant 138) or (mod 9, constant 134); not settled. Next test: Bull's Strength potion (sheet Str up, hard
  not) and a non-cavalry Longsword.
- "After recalculation" (what lands, then DR): 59-60% of the full number after momentum, 36% for a hit right
  after activating (182 -> 65): the wiki's "30% up to 60%". Cooldown 30 seconds.

### Cavalier charge tests 5-7 (user, 2026-11-25)
- Test 6: Bull's Strength (sheet Str 27 -> 32, mod +11): hammer full charge 191 (resting then removed the
  potion; later charges 175, 178). Test 7: plain Longsword (not a cavalry weapon) 163-166 = the spreadsheet
  exactly (40 + 80 + 5 x 8 + 1d8). Cavalry weapons get more than the spreadsheet, growing with Str: the Str
  modifier once more fits all 26 charges (used); "4 + Str mod / 2" fits too. A low-Str test would separate them.
- Second potion charge (screenshot): hammer at Str +11 188 (both formulas allow 185-193).
- The charge uses the sheet's Str (with potions), not the hard score.
- Seen on the way: the sheet gives the Cavalry Hammer / Sword 1.5 x Str damage (+12 at Str +8, +16 at +11;
  the sword +14 = 12 + Weapon Specialization) - Answer (user): Arelith's two-handed mode - with an empty off hand some one-handed
  weapons are held in both hands (-twohand toggles it; wiki Weapons page: Bastard Sword, Cavalry Axe/Hammer/Sword,
  Katana, Spear, War Mace, Dwarven Waraxe for dwarves), 1.5 x Str, no +1 AB. -twohand off: hammer +8, sword +10.
  Added. Open: does the cavalry charge's extra Str come from two-handed mode? (charge with -twohand off)

### Two-handing and the charge (user, 2026-11-26)
- Test 8: Cavalry Hammer with a shield (no two-handed mode), 5 charges: full charge 165-169 = the spreadsheet
  exactly (164-170). So the extra Str on cavalry charges comes from two-handed mode (empty off hand), not from
  being a cavalry weapon. Rule used: two-handed mode adds the Str modifier once more to the charge.
- Two-handed +1 AB (wiki Weapons page): true two-handed weapons only, not -twohand mode or double weapons. It is
  in the combat log but not on the sheet: Ranger 27 / Rogue 3 (Vrigdish Bamug), Heavenly Fire buffed: sheet
  +47, log +48. The old Ranger 30 Beastmaster record (+48 sheet) fits the same way.
- Releveled Ranger 30 with Epic Prowess, buffed (Str mod 15): sheet 47 = 25 + 15 + 1 + Aid 1 + Blade Thirst 5,
  log 48 (+1 two-handed). With a one-handed weapon sheet and log match. The user once saw the sheet include the
  +1, so: always in the log, the sheet sometimes leaves it out.

## Divine Champion (Champion of Torm) page pass (2026-11-26; saved copy of 2026-11-21, Chrome was offline)
- Added: Sacred Defense +1 all saves per 2 levels (+10 at 20); melee weapon AB +1 per 5 levels, -2 with hard
  Cha under 20, -1 under 24, min 0; Divine Wrath buff (5/10/15/20: +1..+4 AB, damage, saves, regeneration;
  DR 5/+3, 5/+3, 10/+4, 15/+5; duration 3 + level/2 + Cha mod rounds; cooldown 50 - 2 per hard Con mod rounds;
  Divine Might from 15). Divine Smite was already in (shared with Paladin / Blackguard).
- Already checked: the Weapon Focus (melee or unarmed) requirement. Any alignment on Arelith.
- Not added: Domain feat at 10 (-domain: one domain's passives, CL 10 + levels), Lay on Hands (10 min cooldown).
- Open: is the melee AB on the character sheet? Does Sacred Defense show on the sheet? Damage type of Divine
  Wrath's damage (shown as Divine - guess).

### Mounts follow-up (user, 2026-11-26)
- Underdark races for the Dreadsteed: the user's list (Andunor start, Undercommon, no surface start) - Svirfneblin,
  Gloaming, Bugbear, Drow, Duergar, Goblins, Hobgoblin, Kobold, Gnoll, Orog, Ogre, Minotaur, Imp, Troglodyte,
  Derro. Races that can't ride (Riding page) now get "none - this race can't ride".
- Arcane Steed: a Wizard / AA (ex-Knight) on a summoned steed had 0% arcane spell failure without Mounted
  Combat, but so did an ex-Knight Barbarian's mount - PGCC may keep old effects. Doesn't matter much: summoning
  classes grant Mounted Combat.
- New: "Wrong steed? Pick your own..." in the Cavalier block; saved in the build as overrides {"mount",
  "special_steed"} - a general place for the user's corrections.

### Divine Champion on PGCC (user, 2026-11-26; Loris Wetter, Human LE, F7 / DC10 / F3 / DC10, hard Cha 14)
- Sheet AB = combat log: +18 / +22 / +30 / +33 at 12 / 17 / 25 / 30 = BAB + Str + WF 1 + the melee bonus
  (0, 0, +1, +2: DC/5 - 2 for hard Cha under 20). Confirmed, and it is on the sheet.
- Saves 12: 13/8/6 and 17: 19/14/11 match (Sacred Defense on the sheet). Level 25: 25/19/17 showed the epic save
  bug - epic +1 saves come at even levels (22, 24 ...), Build Buddy had odd (21, 23 ...). Fixed.
- Level 30: 35 / 25 / 28 match - Loris has Iron Will, Epic Fortitude and Epic Will (user): 19 + Con 2 + Sacred
  Defense 10 + 4 = 35; 15 + 10 = 25; 11 + Wis 1 + 10 + 2 + 4 = 28.
- Divine Wrath adds Divine damage (user).

## Cleric page pass (2026-11-26) - the Paths
- Already in: each Path's Divine Power / Divine Favor (buffs.py), Seeker / Warpriest / Evangelist caster levels and
  song levels (tested), Seeker Improved Sneak Attack dice, proficiencies read from the Path feat texts.
- Fixed: the game's Cloistered text has no proficiency lines and the Healer's says "limited to simple" - Build
  Buddy gave them nothing. Now Cloistered simple + light armour, Healer simple (wiki).
- Added (rules.PATH_GRANTS, by Cleric level): Cloistered Scribe Scroll (3), Spell Penetration (6), Greater Spell
  Penetration (18), Brew Potion / Craft Wand from Magic, Knowledge, Forge domains; Warpriest Divine Smite (3),
  Combat Casting (6), Weapon Specialization for each Weapon Focus (12), Improved Combat Casting (18), Divine
  Synergy (21); Seeker Uncanny Dodge I (12), +2 Spot/Hide/Move Silently, +4 Open Lock/Disable Trap/Search (18);
  Evangelist Bard Song + Curse Song (6), Inspiring Minstrel (20); Healer Respite (23).
- Skill points, PGCC (user): Half-Orc Cloistered, Int +0: 16 / 20 / 24 / 33 / 38 at levels 1-5. The Path is picked
  after the level 3 skill window, so the bonus starts at Cleric 4 (+1 a level) and Cleric 4 also gets a one-time
  +4 (looks like level 1's x4). Seeker (+2) assumed to work the same way (+2 a level, +8 once) - untested.
- Cloistered crafting, PGCC (user): Knowledge gave Craft Wand; Knowledge + Magic gave Craft Wand and Brew Potion
  (the wiki is right, the game's text is the wrong way round).
- Conflict: Warpriest Ranger synergy: game text 2/3, wiki 1/3 - can't test; user: assume the wiki.
- Not added: spell DC changes (Cloistered +1/+2 domain, Evangelist +2 enchantment, Seeker +2 divination /
  illusion, Warpriest -3 all) - Build Buddy doesn't show spell DCs yet; spontaneous spells; refunds.

## Domains pass (2026-11-26; 34 domains, the live category matches the saved pages)
- Already in: domain skill bonuses (Air, Animal, Healing, Knowledge, Magic, Storm, Strength, Travel, Trickery,
  Vermin, Water), War martial proficiency, the granted "Domain Power" feats, Sun / Moon Bless Weapon buffs.
- Added: Earth - Stoneskin empowered (DR 15/+5, absorbs 150); Protection - Shield's Force DR at least 3/- (Shield
  now shows Force 1/- / 3/- SF / 6/- GSF / 12/- ESF / 16/- ESF Abjuration specialist, wiki Shield page);
  Strength - Bull's Strength empowered (cap 7 + foci; the order of x1.5 and foci is unknown); ability spell cap
  +1 for a Transmutation specialist (wiki Bull's Strength page); Good / Evil / Law / Chaos - Cleric levels count
  for Divine Smite, and the domain power is one smite charge with its own 1-minute cooldown even without the
  feat; Forge - proficient with all hammers (Light Hammer, Warhammer, Cavalry Hammer, Colossal Hammer, Maul,
  Hookhammer).
- Not added (no build numbers): domain power spells, languages (6 Cleric levels; Storm 18, Sun 12, Ooze 24,
  Undeath 18), turn undead, summon streams / tiers, healing / inflict scaling, Lifeline / Soul Shackle, Death
  Armor, Elemental Swarm types, crafting points (Forge +10, Knowledge / Magic +5), Luck resources.
- In game (user): Strength domain Bull's Strength caps at 7 / 9 / 10 with no focus / Greater / Epic Spell Focus
  (Transmutation) = (5 + foci) x 1.5 rounded down; plain Spell Focus adds nothing. War domain Deafening Clang:
  1d4 / 1d6 / 1d8 / 1d10 / 1d12 at CL 1 / 7 / 14 / 21 / 28. Both added.
- Domain powers need the spell's innate level x 2 Cleric levels (not shown).

## Commoner page pass (2026-11-26)
- Added: "Commoner must be your level 1 class" error (the game's tables don't say it). The other direction was
  already right: every other class is refused with Commoner, except Specialist (needs its own Skill Focus).
- Hidden: Commoner's "server-checked requirement (CLASS_TYPE_FIGHTER)" info line - it's the module's switch
  for the class (2da_allowcom), mislabelled in the table.
- Not added: XP rules (no kill or writ XP, +20 XP per game hour, x10 first-craft adventure XP), 4 trade skill
  points a level (2 extra, kept through Specialist) - Build Buddy doesn't plan trade skills. Harper / Zhentarim
  with Commoner need a DM application, so Build Buddy refuses them.

## Dirgesinger page pass (2026-11-26)
- Already in (tested): Bard Song 1:2 / Curse Song 1:1, Bard caster level 1:1, song uses (Bard 1:3, Curse 2:3),
  Assassin 2:3 song levels with Dirgesinger; Curse Song and Skill Focus (Perform) granted at 1, Inspiring Minstrel
  at 10 (class data); requirements Lore 5, Intimidate 5, Iron Will, Curse Song or SF Perform.
- Added: Curse Song cooldown -1 round per Dirgesinger level, -1 more per level after Nocturne Crescendo (6-10) -
  in game (user): Bard 20 / DG 10 with SF Perform: Bard Song 3:15 (level 25), Curse Song 30 s (level 30);
  Bard caster level + Assassin / 2 with Dirgesinger (synergy table); Evangelist caster level + Dirgesinger levels
  (was a flat +1; the page says it works as for Bard - untested); Macabre Eulogy I-III on every Bard Song (+1 AC
  and AB vs undead, +1 vs fear and death per tier); free Epic Spell Focus (Necromancy) at 10 with Greater; Dirge
  of Harvest (regen DG/2, +1 + DG/5 magic damage) and Dirge of Reprisal (thorns 1d4 + DG) buffs; Memento Mori
  (+1d4 Entropy per DG level, d6 vs undead) on the Curse Song block.
- Song uses, in game (user, Bard 8 / Dirgesinger 10 / Assassin 12): 14 Bard Song, 18 Curse Song. Assassin counts
  1:2 (the Bard table is right, not the Dirgesinger page's 2/3), and the game adds the fractions and rounds down
  once at the end (14.67 -> 14, 18.00 -> 18; per-class rounding gave 17). Fixed.
- Free Epic Spell Focus (Necromancy), fresh PGCC characters (user): granted at Dirgesinger 10 only with Greater
  Spell Focus (Necromancy) - none with no foci or only Spell Focus; a pre-epic Bard 3 / DG 10 gets it too; Greater
  picked on the DG 10 level itself counts. The releveled character's ESF without GSF was a relevel leftover.
- Not added: the enemy dirges (Woe, Damnation, Terror), Danse Macabre, Echo, Requiem, Ghastly Resonance,
  Misericorde, Dirge of Awakening; Harbinger + Herald of the Grave caster level (with the Harbinger pass).

## Dragon Disciple page pass (2026-11-26)
- Already in: Sorcerer CL + DD/2, Bard CL + DD/2 with 4 more Bard levels, song level / uses synergies; the
  requirements (Lore 8, Bard or Sorcerer, arcane spells) from the class table.
- Added: hard ability increases (Str +2 at 2, +2 at 4, +4 at 10; Con +2 at 7; Int +2 at 9; Cha +2 at 10) - Build
  Buddy had none; hit die by DD level (d6, d8 from 4, d10 from 6, d12 epic: 6/18/26/34/44/84/96/204 as the wiki);
  natural AC +1/+2/+3/+4/+5/+6 at 1/5/8/10/15/20 (best natural counts, so not with Barkskin - untested; the wiki
  column says "AC (other)"); Winged Character Climb + hit dice; a Dragon Disciple block (breath damage
  15 x level + level d4, DC 10 + level + Cha mod, 10-minute cooldown; half-dragon immunities at 10; Major
  Award / Kobold note; bloodline and relevel notes).
- Not modelled: the bloodline (breath element, immunity) - not saved in builds yet.
- Sythoril (user, 2026-11-26; Human LG Bard 5 / Paladin 6 / DD 19, silver bloodline): HP 362 matches the new hit
  dice exactly; AB +34 unarmed = BAB 21 + Str 12 + Epic Prowess 1 (Str 34 hard incl. DD +8). Draconic armour
  stacks with Barkskin and everything (user) - now its own AC line. Climb 12 = Str only on the sheet; the climb skill's
  own panel says 41 = 12 + Dex -1 + 30 hit dice (Arelith's climb checks use Str and Dex, plus Winged). The 5% acid / cold / fire / electrical is his Gift of
  Hardiness (now listed in Numbers - gift immunities weren't shown). AC 22 unarmed = 10 + Dex -1 + draconic 5 +
  Armor Skin 2 + Tumble 6: matches. His feats have no "Immunity to Cold" (silver) nor the class table's "Immunity
  to Fire", but he is immune to cold (user): a hidden effect. Added a bloodline picker (saved in the build's
  overrides, "dd_bloodline"): breath element, 100% immunity at 10, and the fire feat only for fire bloodlines.
- Numbers "Other" (immunities, saves vs, DR) now shows without gear too.
- Lore for scrolls (user, Sythoril): Lore 41, scrolls 38 = Lore - Bardic Knowledge 5 + 5 / 2 (wiki Bard page:
  half the Bardic Knowledge bonus counts). Added as "Lore for scrolls" in the Casting panel.

## Druid page pass (2026-11-26) - shapes.py
- Already in: alignment (any neutral), nature deity rules, no Pale Master; Blood Lust / Call of the Wild feats.
- Fixed: Trackless Step's +4 Hide / Move Silently was counted always - it's wilderness-only (situational).
- Added: Totem Druid (a totem picker in the Druid block, saved as overrides "totem"): -4 hard Str / Dex / Con,
  the totem's boons (Int / Wis / Cha hard, Str / Dex / Con soft, skills, immunities); a "Druid shapes" buff group:
  Totem shape by Druid level (Str = Dex = Con 18 ... 38, dodge 2 ... 22 counted up to 20, temp HP 10 ... 110),
  the 12 Elemental shapes (Huge 16, Elder 20, Monolithic 28 pure Druid +3 AB) and the 3 Plant shapes (Epic Plant
  Shape: dodge 20, regen 3, +2 soft from the staff). A shape replaces Str / Dex / Con; item soft bonuses still add.
- Not modelled: spell slots (+1 per level, like Clerics - Build Buddy doesn't count slots), totem item merging
  (only the highest of each property counts), AC from items becoming one deflection bonus in totem shape,
  polymorph's +10 Bluff / Perform (PGCC 2026-12-28: for disguises only, the skills don't change), the animal companion.
- PGCC (user, 2026-11-26), Druid 30, Str / Dex / Con 14, naked: all four Monolithic shapes match - Str / Dex / Con
  replaced, AC 10 + Dex + the shape's dodge (Fire 30, Water 29, Earth 25, Air 43 with its Haste), HP and saves
  follow the new Con / Dex. The +3 AB isn't in the sheet's AB (Fire +34 = BAB 20 + Str 14; Air +39 = 20 + Dex 19
  via Weapon Finesse unarmed) - an "Attack Increased" effect; the combat log has it
  (Air: sheet +39/+34/+29, log +42/+37/+32/+27 with the shape's Haste) - confirmed. The shape attacks show as
  unarmed (1-3 + Str) on the sheet.
- Totem Druid, PGCC (user): fresh Druid 30, Bear, Str / Dex / Con 14: naked 14 / 10 / 14 (hard 10 + the Bear's soft
  +4 on Str and Con), HP 300. Totem shape: 42 / 38 / 42 (38 + Bear +4), HP 720 + 110 temporary, AB +36, AC 46 =
  10 + Dex 14 + dodge 22. In combat too: attacks missed on 44 and 45, hit on 46. But there IS a dodge cap of 20
  (PGCC, user: Paladin 6 / Bard 24, 9 dodge AC 21, + Divine Shield 14 -> AC 32 not 35). So the shape's AC isn't
  ordinary dodge: Build Buddy keeps the cap and counts Druid shape AC outside it. Confirmed: Bear shape + Haste
  potion = AC 50 (46 + 4) - the shape's AC and the other dodge don't share the cap.

## Dwarven Defender page pass = Earthkin Defender (2026-11-26)
- Already in (class data): d12, requirements (dwarf / gnome / halfling base races, Toughness, BAB 7; no Dodge needed),
  granted Dodge (1), Evasion (9), Armor Skin (15), the class feat pool as bonus-only feats.
- Added: damage reduction 1/- per 2 levels + 3 at 10 (8/- at 10, 13/- at 20) in Numbers "Other"; Magebane SR 16 +
  level; buffs: Defensive Stance (+1 AB, +2 dodge, +2 saves, 2 x level temp HP; Iron Stance +2 / +4 / +4 / 4 x;
  Mounting Resistance +3 / +6 / +9 regeneration in stance), Banner I-III (+1/2/3 AB, saves, damage, skills; SR
  10/16/26), Safeguard I-III (10/15/20% physical immunity, SR 0/16/26), Aegis (6 x level temp HP).
- Arctic Dwarf and Derro (not on the wiki's list, dwarves in the class table): allowed (user - award races, not worth
  an award to test). Aegis "total class level" = Earthkin Defender levels (user).
- PGCC (user, 2026-11-26), Gold Dwarf Fighter 10 / ED 20 with Iron Stance: stance +2 AB, +4 dodge, +4 saves, 80
  temporary HP (4 x 20) - matches. The damage reduction shows as 13/+20 (soak 13, +20 weapons get through), not
  13/-: fixed. Magebane, Banner, Safeguard, Aegis still untested.

## Elementalist page pass (2026-11-26)
- Added: highest spell level (1 at 1, 2 at 4, +1 every 2 levels: 9 at 18); the four Invoker Paths' passives by tier
  at 5 / 10 / 15 / 20 (energy resistance 10/10/20/30 to the path's element - fire / electrical / acid / cold - taken
  as that element; Fire saves + deflection, Leadership / Intimidate, dodge; Air ranged concealment and speed, dodge,
  Climb; Earth DR 2..5/+5, poison immunity, piercing / slashing 5%, Discipline; Water regeneration, natural AC 2/3/5,
  Sail, dodge; the dodge not with Monk levels) - as a "class item" in Numbers, like gear.
- Not modelled: Focus (the mana-like pool), theme spell discounts, Overcharge, Elemental Hammer / Annihilation
  damage, the free elemental summon stream, spell components.
- PGCC (user, 2026-11-26), Elementalist 30: Fire path saves 20/14/20 and AC 14 (deflection 4 + dodge 1), an elder fire
  elemental's fire damage fully absorbed by "Damage Resistance"; Water path saves 16/10/16, AC 15 (natural 5 + dodge
  1), fire damage not resisted, "Healed 3 hit points" (regeneration 3). So each path resists its own element only.
  Water = cold confirmed (user: a wizard's Ray of Frost was largely resisted; water elementals only deal physical).
  Air = electrical and Earth = acid by their spells (user agrees; Air could also be sonic - untested).

## Favored Soul page pass (2026-11-26)
- Already in: all-high saves, proficiencies, Cha casting, CL synergy with Cleric (2/3), no Divine Might / Shield.
- Fixed: Sorcerer and Favored Soul at class level 1 showed no spells above cantrips (n // 2) - both cast level 1
  spells from level 1 (wiki tables).
- Added: feat energy resistances in Numbers "Other": Resist X Energy 5/- (the Favored Soul's free ones at 4 / 8 /
  12 / 16 / 20: fire, cold, electrical, acid, sonic) and Epic Energy Resistance 10/- a tier; the epic one
  supersedes (wiki - confirmed by the user after a first 'they stack').
  PGCC (user): a Favored Soul 8 with Gift of Hardiness hit by a fire elemental: "Damage Resistance absorbs 5" (Resist
  Fire Energy) and "Damage Immunity absorbs 1 point of Fire" (the gift's 5%) on the same hit - both apply. Favored Soul levels now count for Cleric Path progression (wiki Cleric page): the Path's
  feats come at effective Cleric (Cleric + FS) levels.
- Epic Energy Resistance (Fire) I is resistance 10/- (PGCC, user: the same Favored Soul at 24 - every fire hit fully
  absorbed by "Damage Resistance" (1, 6, 4), the gift's 5% immunity still taking its point). Epic Dispel Resistance +3 at 21 (pinned with dispels).

- % damage immunities from different sources always stack (user, 2026-11-26): Numbers now adds an "Immunity total"
  line per damage type (capped at 100%) when more than one source gives the same type.

## Fighter page pass (2026-11-27)
- Already in: the item AC table (armour 5/26/28, shield 10/24/28, helmet deflection 15/25/28 - on worn items only),
  AB / damage +1 at 23 / 26 / 28 with a weapon, soft Str or Dex +1 at 10 and 20, Discipline +10 at 28.
- Added: unarmed with gloves on, the Fighter AB counts too (wiki: "the gloves receive the bonus"); Epic Second Wind
  buffs (HP 25-50%: +1 AB / damage; under 25%: +2), and a Fighter block (Second Wind heal = Fighter level x Con
  mod every 10 min, Field Maintenance, Armored Vigil).
- Parry + Fighter (PGCC, user): Fighter 30, Parry 33, battleaxe, empty off hand: "Parry Bonus +9 Shield" = 33 / 5 +
  the Fighter's shield bonus 3. With a small shield: +4 (shield 1 + Fighter 3 on it), Parry off. So the Fighter shield
  AC goes onto Parry when there's no shield - fixed.

## Harbinger page pass (2026-11-27)
- Already in (class data): requirements (non-good, not with Elementalist / Hemomancer), d8, full BAB, grants (Dark
  Claim, Hex of Rust, Accursed Will, Weapon Hex, Mobility, Darkvision, Auto Silent I...); Herald of the Grave's curse
  song synergy (casting.py).
- Added: spell levels (1st at 4 ... 4th at 13, like a Paladin); spell failure -20% on armour and shield with a
  majority of Harbinger levels, -50% with Cursed Armaments (class reductions don't stack - the best counts);
  Accursed Will +1 / +2 (21) vs curses; Curse Empowerments: soft skills (+3s), granted feats (Lurker Uncanny Dodge I /
  Trackless Step, epic UD II + Hidden Persona; Divine Patronage Turn Undead, Dark Blessing at 26; Eternal Hunter
  Fearless +4, epic Keen Sense; Knight of Dragon Down Mounted Combat; Herald of the Grave SF Perform, epic Extra
  Music; Mortality Undone ET I at 23, ET II at 28; Cursed Armaments heavy armour + exotic; Misfortune Favor Evasion),
  immunities (Dragon Down 10% elements, epic 10% negative; Herald epic 10% sonic; Mortality Undone 5% / 10% at 16
  physical; Malady Shield 5% per 7 levels of the path's energy), saves vs (Herald +2 mind, Malady +2 death / traps /
  curses); buffs: Weapon Hex: Mortality (+1 per 6 levels, max 5, path energy damage, Improved Weapon Hex massive
  1d12 / vampiric 2 / 4 / SR 26 at 26), Dark Claim Hex self-bonuses (Rust AC, Hallucination AB, Acedia saves +1 / +2),
  Death Knell (+2 AB / AC / saves), the path's Atrocity kill bonus.
- Also added: Eternal Hunter sneak attack 1d6 per 6 levels (not with Blackguard's), Misfortune Favor +2 saves (not
  with Cha to saves), Lurker 30% concealment.
- Not added: refunds and synergies, Malady Shield's Shield force DR, Atrocities and curses on enemies.
- PGCC (user, 2026-11-27), Harbinger 30 Cursed Razor: Weapon Hex +33 -> +38 AB; with Improved Weapon Hex the HEX
  dice step up (1d6 -> 1d8 psychic and cold; the battleaxe's 1d8 stays) - fixed; massive 1d12, SR 26, vampiric +4;
  the energy shows on the sheet. Cursed Armaments: scale 30% -> 0% (item shows "-50% (Temporary)"), -20% without.
  Eldritch Patronage: +3 Lore / Concentration / Spellcraft, Improved Combat Casting, level 1 spells always refunded.
  Divine Patronage: Turn Undead, Dark Blessing (saves 26 / 14 / 13 match). Lurker in Darkness untested.

## Harper page pass (2026-11-27; one page for Scout, Mage, Priest, Paragon, Master Harper - a DM-token class)
- Already in: caster levels (Mage / Priest / Master Harper +1 every level, Scout at 1 / 3 / 5, Paragon for Paladin-like
  synergies), Master Harper song level / uses, Paragon smite levels, Scout with Rogue for Lightly Armored / specialty /
  stealth AB, granted feats from the class tables, Bardic Knowledge with Harper Scout levels.
- Added: Harper Paragon +2 universal saves at 1, 3 and 5 (stacking, +6); at 5 a non-Paladin with base Cha 12+ gets
  Divine Grace instead - confirmed (PGCC, user: Fighter 9 / 7 / 5 with base Cha 8 / 11 / 12, saves at Paragon 1, 3, 5
  all match; Cha 11 keeps +6, Cha 12 gets Divine Grace +1 and the feat shows); Harper Scout sneak attack +1d6 at 2 and 4 - stacks:
  in game they show as Improved Sneak Attack I / II (PGCC, user: Rogue 25 / HS 5 + ISA I = 16d6, a bear hit 67 vs 7); Keen Sense / Sharp Alertness / Wary Alertness at combined Rogue + Harper Scout / Zhentarim
  Operative 10 / 14 / 24 - for pure Rogues too: that's the old PGCC Rogue 25's unexplained +5 Spot / Listen (Wary
  Alertness, which replaces Sharp's +2). Confirmed (PGCC, user): Rogue 9 / HS 5 / Rogue 16 - Keen Sense at combined 10,
  Spot 1 / 3 / 6 at 13 / 14 / 24.
- Not added: voting, Harper Pin, languages, trap DCs, grenades, potions from Craft Harper Item.

## Hemomancer page pass (2026-11-27)
- Already in (class data): non-good, d6, half BAB, Cha caster, Great Fortitude at 10, Silent Spell, Auto Quicken I.
- Added: spell levels (the Elementalist's table); the Path Features at 10 / 15 / 20 as a class item (Concentration
  and Intimidate +3 / +5 / +5, vs Fear +2 / +4 / immune, regeneration 1 and disease immunity from 15, See
  Invisibility at 20); a Red Harvest empowerment buff (10 Blood Stacks) by hard Cha and level: dodge +1..+3 (not with
  Monk), regeneration +1..+3, physical immunity 2..5%.
- Not modelled: Focus, Blood Stacks, Red Harvest damage / healing, Massacre, Soul Shriek, Blood Magic Surge.
- PGCC (user, 2026-11-27), Hemomancer 30, Cha 25: Concentration 11 (4 ranks + Con 2 + Path 5) and Intimidate 12
  (Cha 7 + 5) match; Red Harvest on an enemy with 10 Blood Stacks: AC 11 -> 14 (+3 dodge), physical immunity absorbing
  1 point, overheal capped at 60 (2 x CL with hard Cha 20+). All match.

## Invisible Blade page pass (2026-11-27)
- Already in: requirements (BAB 4, Dirty Fighting) from the class table; Invisible Blade levels with Rogue for Lightly
  Armored, specialty weapons (+1 / +2 AB at combined 19 / 24) and stealth speed (not the leaving-stealth AB).
- Added: an Invisible Blade line on each weapon - Bleeding Wound (+1 stack a hit, 1 / 1 / 2 / 2 / 3 bleeding per stack a
  round at IB 1-5), Eviscerate (up to 5 stacks, 1d3 each, 2d3 at IB 5), Crippling Throw DC (level + 3 + Int mod); only
  with an Invisible Blade weapon (smaller than you, not Lance / Magic Staff / Spear; tiny thrown weapons bleed on 1/3)
  and clothing or light armour - otherwise the line says why not.
- Not modelled: Arcane Bleed (breach), Blinding Speed's cooldown reduction by combined levels.
- Lightly Armored, PGCC (user, 2026-11-27, Rogue 25 / IB 5, Dex mod 6, Cat's Grace for 9): it shows as a TEMPORARY
  (blue) "Armor Bonus" on the armour = the armour's own bonus + the Dex lost to its cap (plain studded leather: +2,
  +5 with the potion; Rogue Leathers +4 -> +5 with 1 lost). AC naked 19 / 22, leathers 25 / 27, studded 22 / 25 - all
  match Build Buddy. (Blue lines in an item's properties are temporary - don't type them in as the item's own.)
- Combat logs (2026-11-27, Rogue 25 / IB 5, short sword vs Ancient Dire Bear; damask dagger vs Barbarian): Bleeding Wound
  ticks 3 x stacks every 6 s (9, 18, 30, 42, 54, 66...), every hit is one stack (crits and attacks of opportunity too),
  ticks go on while not hitting, no cap seen (60 at 20 stacks; a builder says it stacks forever, each hit refreshes it).
  Eviscerate is instant: 21 / 17 bleeding (34 on a crit) and takes 5 stacks off (8 -> 3, 10 -> 5); its own hit adds no
  stack; 10 s cooldown. Crippling Throw DC 36 at 30 with Int 16 (30 + 3 + 3), 2 minute timer. A spear: no bleed.
  Unexplained: in the Barbarian log 2 hits first ticked 12, two ticks went missing after a knockdown, and 4 hits then
  ticked 12 again - maybe stacks from before the log started and an expiry; not modelled.

## Knight page pass (2026-11-27)
- Already in: requirements, d10, 6 skill points, class skills, max level 10, Mounted Combat 1 / Summon Mount 5,
  Rallying Cry (Valiant +2 / +3, Cha cap), Inspire Courage (Protector +4 saves, regen 4 / 6), Oath of Wrath by path.
- Added: Heroic Shield as a buff for a Knight 10's Ward (10% all 12 damage types, 1/+1 DR); Final Stand at Knight 10
  (Valiant regen 10; Protector 20% elemental + 5/+10 DR); a Knight block in Casting: tradition, cooldowns (3 min,
  1.5 for the path's own ability, Heroic Shield 5), Fear DC 10 + Knight + best of Leadership / Intimidate / 3 with its
  penalties (-1, -2 at 8, doubled for Vanguard 7; 5% spell failure per 4 levels), Final Stand healing.
- User: Rallying Cry is instant and can't be dispelled (all Knight abilities are extraordinary).
- PGCC (user): Knight 1 does grant Weapon Finesse (feat list of a wizard's first Knight level), as the game data says.
- PGCC (user): Fighter 3 / Knight 4, Leadership 9, Intimidate 4: Fear DC 17 = 10 + 4 + 9 / 3 (totals, not ranks);
  'Knight Fear has a timer of 3 minutes' (no Vanguard). Heroic Shield: user knows it works, not measured.

## Liberator page pass (2026-11-27)
- Already in (game data): Chaotic Good only, BAB 6, not with Vigilante, d10, 4 skill points, class skills, bonus
  feats 6 / 9 / 13 / 16 / 19, the grants table (Weapon Finesse at 1 too), Brutal Attack dice, Bull's Strength +4.
- Added: Liberator levels count for Divine Smite damage; Aura of Courage at 9 = immune to Fear (like Blackguard);
  Signature Weapon +1 AB and damage (Mastery +2), +2 Intimidate (Mastery +5); Brawler / Pugilist notes on the
  unarmed attack (+1 attack at BAB 4, +2 at 9, one lost in armour - light is fine with Pugilist - one with a shield;
  Pugilist 1.5 x Str).
- Not modelled: Method feats' Gruesome Technique fear (DC 20 + Intimidate / 5), Grenadier, Hidden Persona; piety.
- PGCC (user, Kell Bross: Fighter 10 / Liberator 20, CG, Str 20 buffed, Cha 8):
  - Divine Smite vs a True Neutral Ancient Dire Bear: rolled at 33 against 34 for the first attack, so a negative Cha
    modifier counts (fixed: it was floored at 0). Hit 24 = 1d8 + 5 + 15; x3 crit 69 = 3 x (1d8 + 5 + 15): +15 = half of
    30, as the alignment rule says (-40% one Good/Evil step, -10% one Law/Chaos step). Liberator levels count.
  - Signature Weapon Mastery on a battleaxe: sheet AB +34 -> +36, "+2 Physical Damage", Intimidate -1 -> 4 (+5).
  - Pugilist: unarmed damage on the sheet is 1-3 + 5 and "+2 Bludgeoning Damage" (Str 5 x 1.5 = 7).
  - Brawler: the sheet's unarmed sequence stays +31/+26/+21/+16 naked, in leather, full plate, plate + shield -
    the extra attacks don't show there; a combat log would count them.
  - Brawler combat logs (BAB 25, unarmed +31): naked 31/26/21/16/31/26, leather 31/26/21/16/31/26 (Pugilist keeps
    both in light armour), full plate 31/26/21/16/31, plate + shield 31/26/21/16. Extra attacks: top AB, then -5.
  - Signature Weapon on gloves: +2 AB / +2 damage appear on the sheet when the gloves go on, and stay on the sheet
    after taking them off (sheet refresh or real - unknown).
  - Signature Weapon on gloves, follow-up (Derich Willomein, same build): unarmed +33 in the combat log with gloves on
    and off, after resting and relogging. Debug lines: "Signature Weapon Mastery bonuses applied", "Base unarmed
    damage applied on gauntlets" / "on fists", "Pugilist unarmed bonus damage added", "Unarmed Bonus Attacks
    applied: 2 Haste APR". So gloves are needed only to pick it (the wiki says needed to apply - outdated?). The
    sheet's +2 Bludgeoning (Pugilist) blinks off and back when gloves change - the script reapplies it.
  - Open: Brawler's extra attacks are "Haste APR" in the debug line - whether real Haste adds one more is untested.
  - Brawler + Haste (Potion of Speed, +33 unarmed, naked): 33/28/23/18/33/28/23 each round - Haste stacks with the two
    "Haste APR" and its attack comes after them, 5 lower again (so 7 attacks).

## Loremaster page pass (2026-11-27)
- Already in: base Int 16 / Lore 8 / Skill Focus: Lore, d6, 8 skill points, class skills, Secret Knowledge bonus feats
  (Greater Secrets need Loremaster 4), Loremaster's Knowledge (+2 Lore a level, scrolls too), caster level +1 at 3, 4
  and 5 (counts vs dispels), Health +30 HP, Weapon Trick +1 AB, Dodge Trick +1 dodge AC.
- Added: Inner Strength / True Stamina / Avoidance +2 Will / Fort / Ref (they were missing); Explorer +12 Climb,
  +6 Sail; a Loremaster block in Casting: Scroll Mastery (+X CL, X x 10% not used), Wand Mastery (+1/1/2/2/3 CL,
  X x 5% charge kept), language points (1000 at 2 and 4, unteachable language at 5), the Artisan's crafting points.
- Not modelled: Exploration XP, Gathering yields, the Greater Secrets' commands (ward, yoink, scry, teleport...).
- PGCC (user): Fighter 6 / Loremaster 1 Will 3 -> Loremaster 2 + Inner Strength Will 6 (+1 class save, +2 Secret).
  Explorer: Climb and Sail went up as expected on the sheet. The Artisan: PGCC shows crafting points 50/50 whatever
  the build, so it can't be checked there; taken as the wiki says.

## Monk page pass (2026-11-27) - see monk_rework_notes.md
- Added: discipline tiers (Ascension = "Ascension of Discipline: X"); soft saves (Body Fort, Martial Ref, Mind Will +1
  a tier from Practitioner; Spiritual +1 / +2 vs Death, Master +1 / Ascension +2 universal); Ki Barrier as shield AC
  (Wis; 2/3 in light armour or for Cloistered / Evangelist / Healer; off in medium / heavy, with a shield; Body
  Master +1; the highest shield AC counts vs Parry / a shield); Ki Strike (Body tier - 1, Improved +1); Martial
  Adept / Master +1 / +2 AB unarmed or with monk weapons; Spirit Shield SR; Bone of Stone / Skin of Bronze immunities,
  Flesh of Steel DR, Mental Fortress; Exemplary Orator / Skilled Rhetorician on social skills (capped by Monk level);
  Still Mind, Perfect Self, Diamond Body, Purity of Body; Empty Body buff; a Monk block (Flurry, Ki Sprint,
  Wholeness, Empty Body, Harden DC / cooldown, Quivering Palm DC, Meridian Flow, Techniques). Circle Kick at Martial
  Novice (Kenji).
- Not modelled: unarmed base damage by level, katas, Techniques' procs, Drunken stance.
- PGCC (user, Roman Floud: Monk 30, Str 16 Dex 16 Con 12 Int 8 Wis 18 Cha 8; Body Master, Martial Master,
  Spiritual Practitioner, Spirit Shield, Flesh of Steel, Bone of Stone; no Mind):
  - Matches: AC 18 = 10 + Dex 3 + Ki Barrier 5 (debug "Ki Barrier Passive AC applied: 5 Shield AC" = Wis 4 + 1
    Master); Reflex 20 = 14 + 3 + Martial 3; Will 18; SR 29 = 10 + 15 + 2 x 2; Intimidate / Leadership / Bluff /
    Perform 3 (Cha -1 + Exemplary Orator 4); unarmed "+3 Physical" (Ki Strike) and "+1 Bludgeoning" (Pugilist).
  - Fortitude 15 = 14 + Con 1: Body's soft Fortitude (+1 a tier on the wiki) isn't there. Followed the game.
    Combat log confirms: "Fortitude Save : *success* : (14 + 15 = 29 vs. DC: 12)" - +15, not 18.
    Relevel (user): no Body tier (Practitioner at 11, Adept at 13, Master at 21) gave any Fortitude. User is
    reporting it to the devs - if they fix it, put Body's +1 a tier back in monk_saves().
  - Unarmed: the sheet shows +26/+21/+16 (20 + 3 + Ki Strike 3), but the combat log rolls at +28 / +23: Martial
    Master's +2 stacks, it just isn't on the sheet (like other soft AB before).
  - A Monk (robes only) can't equip leather armour or a shield: "You do not have the proficiencies required to
    equip that item". Build Buddy now flags armour / shield proficiency as an error for every class.

## Paladin page pass (2026-11-27)
- Already in: LG, Paladin deities, d10, spells (Cha, 4th at 13 by the (n-1)//3 rule), Divine Grace, Divine Smite (Cha
  AB, levels to 20 x Great Smiting, alignment %), Fearless, Divine Synergy and Improved Turning at 21, +3 CL vs
  dispels at 21 (-2 with Harper Priest 3).
- Added: the Greater / Epic Oath at Paladin + Harper Priest + Harper Paragon 16 / 26 (they were never granted) and
  each Oath's free feats (Inquisition: Improved Turning, Planar Turning, GSF Abjuration with SF; Perseverance: the
  other of Divine Shield / Might; Reckoning: Heroic Shield, Divine Shield with Power Attack; Vengeance: Extra
  Smiting, Great Smiting I, Divine Might with Power Attack; Ancients: Woodland Stride, Improved Expertise with
  Expertise, Nature Sense); Oath passives: skill +3 / +6 / +9, AB +1 / +2 (Ancients +1), divine damage +1 / +2;
  immune to fear at Paladin 9 (Aura of Courage - it wasn't counted for Paladins); a Paladin block (Oath, Lay on
  Hands 10 / 5 min, Remove Disease 3 min, the Oath's abilities, dispels).
- PGCC (user, Milio Siger: Paladin 30 Vengeance, Str 22 Dex 8 Con 14 Cha 16, Power Attack, no skill points): feat list
  has Epic Oath of Vengeance only (each tier replaces the last), Divine Might, Extra Smiting, Great Smiting I.
  Leadership 12 = Cha 3 + Oath 9. Unarmed +33 = 25 + Str 6 + Oath 2, "+2 Divine Damage" (shown +1 from 16, +2 from 26
  while levelling) - the sheet shows the Oath AB / damage. Fort 22 / Ref 13 / Will 13 with Divine Grace +3, HP 490.
  Harper Paragon / Priest stop at 5 levels, so Paladin 11 + Paragon 5 reaches 16.
- PGCC (user): Paladin 6 / Harper Paragon 5 / Paladin 5 (Paladin 11) got the Greater Oath of Vengeance, Great Smiting
  I and Divine Might at character level 16 - Paragon levels count. +1 Divine Damage, unarmed +21 = 16 + Str 4 + 1,
  Leadership 17 = 8 + 3 + 6, Fort 19 / Ref 15 / Will 17 (Iron Will), HP 208 (Toughness): all as Build Buddy.

## Pale Master page pass (2026-11-27)
- Already in: requirements (3 arcane caster levels from the listed classes, no Druid, not good), d6, skills, bonus feats
  13 / 16 / 19, Bone Skin +1 dodge at 1 and every 4th level (in game "+3 Dodge" at 10), caster level 1:2.
- Added: Deathless Vigor HP (the wiki table: +3 a level at Pale Master 5-10, +5 at 15 and 20 - the feat text says
  "+3 per level": to check); free Epic Spell Focus (Necromancy) at 10 with GSF, Mummy Dust at 13 and Dragon Knight at
  16 with Int or Cha 20; Tough as Bone (stun, hold, paralysis) and Deathless Mastery (crits, at 15) immunities;
  necromancy CL note (+1 a Pale Master level, full vs dispels); a neutral Pale Master's Normal award warning; a Pale
  Master block (Bone Skin, Undead Graft DC 14 + Int / Cha + 2 per necromancy focus, Deathless Master Touch DC 17 + 1
  per 2 levels past 10 + ..., undead summon SR 6 + PM, the free epic spells, the 6-level relevel rule).
- PGCC (user, Isendel: Sun Elf Wizard 10 / Pale Master, Con 10, Int 20, GSF Necromancy): HP 64 at PM 4 (Wizard d4 x 10
  + d6 x 4), 124 at PM 11 = 106 + 18: Deathless Vigor is +3 a level at Pale Master 5-10 only (the wiki table), not
  every level as the feat text says. Epic Spell Focus (Necromancy) arrived free at PM 10. +5 at 15 / 20 unchecked.
- PGCC follow-up (user): HP 73 at PM 5, 124 at 11, 188 at 20 (the +5 at 15 and 20 confirmed). Tough as Bone at 7; Epic
  Spell Focus (Necromancy) and Deathless Master Touch at 10; Mummy Dust at 13; Deathless Mastery at 15 - combat log
  "Immune to Critical Hits." AND "Immune to Sneak Attacks." (the wiki only says crits); Dragon Knight (Dracolich
  variant) at 16.

## Ranger pass (2026-11-27; the Great Ranger Migration news post, 2026-11-05 - see ranger_migration_notes.md)
- Already in (game data): path token at 2, Hunter's Mark at 6, specialization token at 12, Bladethirst, Companion
  Training feats, Skirmisher's Dual-Wield as Two-Weapon Fighting + Ambidexterity in light armour, Blood Frenzy bleed.
- Added: the path feats were never granted - Marksman Rapid Shot / Rapid Reload / Point Blank Shot (2), Called Shot
  (9); Skirmisher Improved Two-Weapon Fighting (9), Dual Wield Mastery (28); Highlander Power Attack (2), Improved
  Power Attack (9); Warden Alertness (9). Skirmisher dual-wielding shield AC 1 + FE / 2 (max 4; the highest shield AC
  counts); Marksman +2 ranged damage at 24; a Ranger block (FE bonus = 1 + Ranger / 5, Hunter's Mark, path
  features by level, the specialization).
- PGCC (user, Kriane Cain: Ranger 30 Skirmisher, Dex 23): path feats there; AC 18 with one dagger -> 22 dual-wielding
  (+4 shield AC, the cap); daggers +30/+25 both hands (25 + 6 - 2 + Dual Wield Mastery 1). Favored enemy (Bard) hits
  9-11 after 5 DR with a 1d4 dagger and Str 0, crit 16 = 2 x 8: FE bonus +7 = 1 + 30 / 5, confirmed. Marksman longbow:
  no bonus at Ranger 23, "+2 Piercing Damage" at 24.

## Rogue page pass (2026-11-27)
- Already in: d8, 10 skill points, Weapon Finesse at 2, sneak dice, Keen Sense / Sharp / Wary Alertness with Harper
  Scout / Zhentarim Operative 1:1, stealth AB (Rogue / HS / ZO only), Lightly Armored and specialty weapons by
  combined level (Rogue levels needed; Seeker removes Lightly Armored), Skill Mastery +4.
- Added: Opportunist +4 Hide / Move Silently / Sleight of Hand (the feat text says "competence bonus to", which the
  reader missed) and its +4 AB on AoO note; Uncanny Dodge Reflex vs traps (II +1 ... VI+ +5, +1 per 3 epic Rogue
  levels) for every class, not only Barbarian; a Rogue block (combined level, stealth speed 10 / 20 / 30% (-10% with
  Monk levels), specialty AB, Lightly Armored cap, trap DC +1 per 5 levels, Blinding Speed cooldown 8 - 1 per 6
  combined levels incl. Swashbuckler, Shady Deals by Rogue level).
- PGCC (user): Opportunist's +4 Hide / Move Silently / Sleight of Hand show on the sheet. Traps vs Uncanny Dodge: not
  testable in PGCC. Shadowdancer can't be a first class (prestige), so no pure-Shadowdancer comparison.
- For the Shadowdancer pass: the game's requirement text is Hide 10, Move Silently 8, Tumble 5 ranks, Dodge and
  Mobility - OR the Shadow Mage class; classes.json only has a script variable (X1_AllowShadow) and BAB 2.

## Shadowdancer page pass (2026-11-27)
- Already in: d8, 8 skill points, grants table, bonus feats 13 / 16 / 19, Shadowdancer in the combined Rogue level
  (Lightly Armored, specialty, stealth speed; not the stealth AB).
- Added: the entry requirement (Dodge, Mobility, Hide 10, Move Silently 8, Tumble 5 - or the Shadow Magic feat;
  the game's data only has a script switch); One With Shadow +1 Hide / Move Silently per 2 levels; a Shadow Evade
  buff (5-50% concealment, +1..+4 dodge, 5/+1..14/+5 DR by level, One With Shadow doubled); Shadow Magic adds
  Shadowdancer levels to the main arcane class's caster level; a Shadowdancer block (Shadow Points 1 + SD / 2 + best
  of Cha / Int (+5 Epic Shadowlord), Manifest Shadow hit dice and Improved Sneak Attack (SD + 5 (+5 ES)) / 3 d6,
  Shadow Jump / Displacement, Shadow Magic DC).
- Shadow Mage (the next pass) is where Shadow Magic comes from (Shadow Mage 2).
- PGCC (user, Timonan Wennen: Rogue 10 / Shadowdancer 20, Epic Shadowlord, Opportunist; Hide 10 / MS 8 / Tumble 5
  ranks): the game only allowed Shadowdancer with 10 invested Hide ranks (7 ranks + Dex 3 total wasn't enough) -
  ranks, as Build Buddy checks. Hide 28 = 10 + Dex 4 + One With Shadow 10 + Opportunist 4; MS 26. Shadow Evade:
  "[50%]", "[14/+5]", "[+4 Dodge]", "[+10 Hide]", "[+10 Move Silently]" -> Hide 38 / MS 36. Sneak attacks with the
  Shadow out hit 64 on a non-crit (5d6 + 1d3 + 2 tops out at 35), so the Improved Sneak Attack near the Shadow is
  real; the exact dice (10d6 with Epic Shadowlord) weren't separable - the Shadow shares your name in the log.

## Shadow Mage path pass (2026-11-27)
- A Wizard (not Evoker) / Sorcerer path picked in game with -path, not a feat or class: saved in build.overrides
  ["arcane_path"] = "Shadow Mage" (a "Shadow Mage path? Pick it..." link in the Casting panel).
- Added: Shadow Magic free at Wizard / Sorcerer 2; checks (Wizard or Sorcerer levels, not good, no Druid, not an
  Evoker, a Shadow Weave deity - else attune); caster level note (+2 CL and DC Illusion / Enchantment / Necromancy,
  Evocation -6 CL and DC except Darkness / shadow spells, Transmutation -6 DC); Shadow Magic: the main arcane class
  adds half its levels to the Shadowdancer level for Shadow Evade and the Shadow (max 20); a Shadow Mage's Shadow
  gives no sneak dice (Shadow Magic without Dodge and Mobility: none either); Inficasting for every Wizard /
  Sorcerer / Spellsword with Greater Spell Focus (Abjuration: Endure Elements ... Transmutation: Burning Hands).
- PGCC (user, Wizard 20 / Shadowdancer 10 Shadow Mage): Shadow Magic at Wizard 2; Shadow Evade "[50%]", "[14/+5]",
  "[+4 Dodge]", "[+10 Hide]", "[+10 Move Silently]" - the Shadowdancer-20 values, so the half-Wizard scaling is real,
  but One With Shadow itself doesn't: re-test (Dond Swift, same build, no skill ranks, Dex -1): Hide 4 = -1 + One
  With Shadow 5 (real SD 10 / 2), with Shadow Evade Hide 14 = -1 + 5 + 10 (Evade's extra uses the Shadow level 20 /
  2). School CL / DC and inficasting: user confirms from play.

## Shaman page pass (2026-11-27)
- Already in: d8, Wis spells, Bard Song + Shaman / 3.
- Added (wiki Shaman page; its three examples are tests): with Shaman levels the majority and a full-BAB class, the
  lost pre-epic BAB comes back as soft AB (no extra attacks); the multiclass caster level: other classes' first 2
  levels count, then 1 per 3 of all their levels past 2 (23 / 3 Barbarian / 4 Ranger = 28; 20 / 6 Fighter / 4 Monk
  = 26; 27 / 3 Monk = 29); Bard / Ranger 1/3 vs dispels as a note; 2/3 of Shaman levels add to Barbarian levels for
  rage bonuses, Barbarian Dodge and passive damage (not DR / traps / rage feats); 2/3 to Ranger level for the path
  features in the Ranger block (the wiki names the old Archer / Slayer paths - untested with the new ones).
- PGCC (user, Ando Fynolds, no skill ranks): Shaman 23 / Barbarian 3 / Ranger 4 in the wiki's order: unarmed +27 =
  BAB 21 + Str 2 + 4 soft (sheet and log); Haste 2 min 47 s = CL 28. Shaman 21 / Barbarian 9: "Shaman Bonus [+4]",
  "Barbarian Bonus [+2 Dodge]" and "[+2 Slashing]" (capped by hard Con 14); rage +5 slashing, +6 Will, +69 temporary
  HP (3 x 23), +1 AB, 5% physical immunity - all at Barbarian 9 + 14 = 23 with hard Con 14. All as Build Buddy.
- PGCC (user): Shaman 21 / Ranger 3 Skirmisher (Ranger 3 + 14 = 17): Improved Two-Weapon Fighting, Greater Two-Weapon
  Fighting and Woodland Stride on the feat list - the synergy works with the new paths and grants the path feats
  (now granted by that level; Greater Two-Weapon Fighting is a real feat at Skirmisher 16). No Evasion / Uncanny
  Dodge (not on the wiki's list). Unarmed +24 = BAB 17 + Str 2 + 5 soft (Shaman majority, Ranger is full BAB).

## Shifter page pass (2026-11-27)
- Already in (game data): Alertness + Wild Shape + 3rd-level spells, the Greater / Infinite Wildshape feats by level,
  bonus feats 13 / 16 / 19; +10 Bluff / Perform while polymorphed (Buffs).
- Added: a DM token note (Prestige Class token, Astrolabe request); a Shifter block (forms by level, unlimited uses).
- Not modelled: the shapes' stats (NWN's default creature forms).

## Sorcerer page pass (2026-11-27)
- Already in: d6, Cha spells, Brew Potion at 1, Dragon Disciple CL (half, full vs dispels), Shadow Mage path,
  inficasting. Added: a Sorcerer block (extra spells known: +1 3rd at 13, +1 6th at 17; spell components for 7th-9th;
  metamagic on spellbound wands). Spell slots / spells known tables wait for the roadmap's spellcaster numbers.
- Arcane Flux (wiki Arcane Flux page; user confirms from play): scripted, not a feat in the files. Wizard / Sorcerer
  cantrips 10% (Generalist Wizard 15%, Wild Mage 5%); Spellsword Elemental Strike 10%, critical / Maelstrom 20%; the
  next hostile spell from that spellbook (list on the page; not dispels / breaches) costs no slot. A caster level
  note now. User (from play): inficast spells (e.g. GSF Enchantment's Blindness/Deafness) trigger it too - the
  wiki only says cantrips; whether other spells can is unknown. True Frost path: dropped in 2022.

## Specialist page pass (2026-11-27)
- Already in (game data): any Skill Focus, BAB 2 (script), d6, 8 skill points, all skills as class skills (Climb
  too in the files - the wiki's roleplay text says "except climb"), max 10 levels, bonus feats 3 / 6 / 9, epic-only
  BAB / saves. Added: the 20-character-levels requirement; a Specialist block (bonus feats, Commoner Tradeworker:
  4 trade skill points a level, Specialist levels too).
- PGCC (user): Climb shows as "(Class skill)" at a Specialist level-up - the files are right, the wiki's "except climb" is old.

## Spellsword page pass (2026-11-27)
- Already in (game data): d8, Int spells to 8th, proficiencies, Imbue Weapon 1, Elemental Strike 6, Uncanny Dodge 10,
  Imbue Armor + path token 11, Combat Casting 12, Improved Combat Casting 24, Maelstrom (Whirlwind feats) 26, bonus
  feats 6 / 12 / 18 / 23 / 26 / 29; Arcane Flux and inficasting notes.
- Added: spell failure -20% on armour and shield (pure, or 6+ levels; not stacking with Bard / Harbinger;
  Bladesinger only in its stance); Weave Affinity (+1 a 7 levels, max hard Int mod: Str primary AB + damage, Dex AB +
  dodge; off with Monk levels; Arcane Marauder only two-handed) - "primary" taken as the higher hard Str / Dex
  (PGCC confirmed); Imbue Weapon / Imbue Armor buffs by element (weapon +1 AB a 6 levels, 1d4+1 ... 2d8+2 by level and hard
  Int; armour +1 AC a 6 levels, 5-30% / 2-15/- by level and Int, Greater at 26: retaliation, cold +1 dodge, fire +1
  AB, electrical +20% speed, negative regeneration); path feats (Abjurant: Auto Still I / II, ESF Abjuration;
  Marauder: Power Attack 21; Bladesinger: Deflect Arrows, Auto Quicken I / II, Ki Critical, Weapon of Choice longsword /
  rapier); Bladesinger shield AC 3 + min(hard Int mod, SS / 8), max 6; Marauder physical resistance hard Int mod
  (max 5/-); a Spellsword block (Elemental Strike damage / DC, Maelstrom, epic features, 80% Spellsword perks, paths).
- Marauder's Weapon Specialization (14) / Epic (28) aren't granted automatically (which weapon is the player's).
- PGCC (user, Justan Datson: Spellsword 30, hard Int 18, WF + EWF One-Handed Edged, no skill ranks): Str 21 / Dex 16:
  longsword +32 = 20 + 5 + 3 + Weave 4, "+4 Physical Damage", AC 13. Relevelled Dex 21 / Str 16: longsword (finessable
  on Arelith) and dagger +32 = 20 + Dex 5 + 3 + 4, damage +3 only, AC 19 = 10 + 5 + 4 dodge. Weave Affinity is passive
  and follows the higher hard Str / Dex. All as Build Buddy.
  Warhammer (not finessable, no Weapon Focus) with Dex primary: +27 = 20 + Str 3 + Weave 4 - the AB goes on any weapon.

## Weapons page re-check (2026-11-28)
- weapons.json (read 2026-11-21) still matches the live table: 69 weapons, finesse, sizes, damage, crits, groups.
- Unproficient weapons: -8 AB in combat (log: "Weapon Proficiency Penalty [-8]: Permanent"; Damask Cavalry Hammer
  +22 / +17 / +12 vs Damask Warhammer +30 / +25 / +20, same group). It replaces the base game's -4, which is all the
  character sheet shows (Vrigdish's +29 sheet = +25 in combat). Build Buddy now uses -8. (2026-12-25: a Maca's sheet had all -8.)
- Path timing (user, 2026-11-28): the Spellsword Path Token comes at 11, but after level 11's picks, and every path
  feat needs Spellsword 12 - so the path is always picked at 12, as the wiki says. Build Buddy checks the path's level
  12 requirement ("needs Spellsword level 12" at 11). Tokens granted at a level aren't usable until the next pick.
- PGCC (user, same Spellsword 30, hard Int 18): Imbue Weapon fire: weapon "Attack Bonus +5 (Temporary)", "Fire 2d8"
  on the weapon and "+2 Fire Damage" as an effect (AB 32 -> 37). Imbue Armor cold: "Armor Bonus +5 (AC Armor
  Modifier)" and +1 dodge (AC 15 -> 21); Ray of Frost: "Damage Immunity absorbs 9" + "Damage Resistance absorbs 15",
  8 taken (32 raw: 30% then 15/-); without it 27 cold taken. Spell failure: "Arcane Spell Failure -20% (Temporary)"
  put on the armour (chain 20% -> sheet 0%; on clothing too). All as Build Buddy.
- PGCC (user, Cararyldur: Sun Elf Spellsword 30 Bladesinger, Str 22 Dex 13 Int 18): Deflect Arrows at 12, Automatic
  Quicken Spell II (replaces I on the list), Ki Critical, Weapon of Choice longsword / rapier. AC 11 unarmed, 17 with a
  longsword and empty off hand (+6), 11 dual-wielding, 15 in chain (Bladesinger AC gone, and no -20% spell failure
  on the chain). Longsword 17-20: Ki Critical +2 threat with the Weapon of Choice - added (it was missing).

## Swashbuckler page pass (2026-11-28)
- Already in (game data): every feat by level (Grace +1..+4, Insightful Strike, Mobility, Panache!, Elegant Strike,
  Swashbuckler Dodge +1..+3, Luck of Heroes, Uncanny Dodge, Skill Focus / Epic Skill Focus Sail, Acrobatic Skill
  Mastery, Feint, Evasion, Slippery Mind, Second / Third Intention, Improved Evasion).
- Added (none of their numbers counted): +1 soft Int a 7 levels; Grace on Reflex; Swashbuckler Dodge; Elegant Strike
  +1 at 10 / 20 / 30 (max Dex mod) and Insightful Strike damage = Int mod (max Swashbuckler level) with a Swashbuckler
  weapon (finesse for your size, not spear / magic staff, Str-wielded is fine); Panache = best of Int / Cha on Bluff,
  Intimidate, Leadership, Perform; Acrobatic Skill Mastery + level / 2 Climb; all but Int and Climb off in medium /
  heavy armour (Elven chainmail counts as light) or with a large / tower shield; a Swashbuckler block (Feint and
  Second Intention DCs, Third Intention cooldown, Acrobatics).
- PGCC (user, Arto Alley: Human Swashbuckler 30, Str 19 Dex 18 hard Int 16, rapier): the game says "Gaining 4
  intelligence, 3 attack bonus, 3 dodge AC and 4 reflex bonus from wearing light or no armor". Int 20 (16 with a
  large shield: the soft Int follows the armour rule too); AB +32 rapier AND unarmed (Elegant Strike unarmed - fixed),
  +29 with the shield; AC 17 = 10 + 4 + 3 dodge (16 with the shield's +2 instead); Reflex 26 (22 with the shield);
  rapier "+5 Piercing" (Insightful, Int mod 5) - still shown with the shield (sheet stale? unchecked). Climb 4 = Str
  only: Acrobatics' +15 isn't on the Climb skill (removed; it's for climbing / rope checks). Bluff / Intimidate /
  Leadership / Perform 8, -1 with the shield: Panache +9. Follow-up (rested and re-equipped before each reading - the
  script only recalculates then; Fox's Cunning without a rest once showed a stale 6): Int mod 5 / Cha -1: Bluff 8;
  Int 7 / Cha -1: 10; Int 7 / Cha +1 (Eagle's Splendor): 12 -> Bluff = Cha mod + Int mod + 4. Feat text: "bonus to
  social skills from charisma is doubled". Panache = Int mod + Swashbuckler / 7 (the class's soft Int again) -
  confirmed at Swashbuckler 14: Bluff 5 (Int 4, Cha -1), 7 (Fox's: Int 6), 9 (+ Eagle's: Cha +1) = Cha + Int + 2. Same
  sheet: +19 = 14 + 4 + Elegant 1, AC 15, Reflex 16 (Grace +2), Insightful +4 -> +6 with Fox's Cunning.

## Vigilante page pass (2026-11-28)
- Already in (game data): d10, Brawler / Pugilist, Fearless, Aura of Courage, Brutal Attack 1d6..6d6, Uncanny Dodge I at
  11, bonus feats 6 / 9 / 13 / 16 / 19; Vindication's own Brutal Attack table (up to 10d6).
- Added: the Causes' feats were never granted - Vigilance (Ki Barrier, Zen Archery 3; Signature Weapon 5; Still Mind 8;
  Slippery Mind 12; Signature Weapon Mastery 15; Keen Sense 18), Freedom (Evasion, Uncanny Dodge I 3; Gruesome
  Technique + Use Poison 5; UD II 8; Improved Evasion 10; UD III 13; Defensive Roll 16; UD IV 19), Vindication (Use
  Poison 3; Skirmish Maneuver 5; Guerilla Warfare 12; Crippling Strike 15); the Causes' skills +3 (+6 from 11):
  Vigilance Spot, Freedom Climb / Sail, Vindication Bluff / Intimidate; Vigilante Ki Strike +1 at 8, +2 at 14 (wiki)
  even without the Monk's "Ki Strike" feat.
- PGCC (user, Dichan Kelm, Fighter 10 / Vigilante 2-14, Vigilance, unarmed with gloves): AB = BAB + Str 5 at Vigilante
  2, 3, 4, 7, 8, 10, 11, 13, 14 (sheet and log), damage 1d3 + 7 (Str + Pugilist) - no Ki Strike at all (wiki 8 / 14,
  feat text 7 / 13, game data "Ki Strike +1" at 4: none of them show). Removed. Cause skills: Spot 6 / Listen 4 at 10,
  9 / 7 at 11 (+3 -> +6, both). Brawler: "2 Haste APR" each level.
- PGCC (user, Dichan Kelm: Human Fighter 10 / Vigilante 3 Vigilance, Artist + Alertness, ranks only in Bluff): Ki
  Barrier and Zen Archery on picking the Cause at 3. Spot 6 = -1 + Alertness 2 + Artist 2 + Cause 3. Listen 1 up to
  Vigilante 2, 4 at 3: Cause of Vigilance gives +3 Listen too (the wiki names only Spot). Leadership 1 = Cha -1 + 2
  from level 1: Artist also gives +2 Leadership (the old Persuade bonus; its text names Perform and Spot). Unarmed +18
  = 13 + Str 5 at Vigilante 3 (no Ki Strike yet, as expected).
- PGCC (user, Mardo Leonard: Human Paladin 5 -> 6 Oath of Inquisition): Spot -1 -> 2 (+3), Listen -1 -> -1 - the Oath
  is Spot only (no hidden Listen pair, unlike Cause of Vigilance); Improved Turning at 6.
  User: the feat list gets "Ki Strike +1" at Vigilante 4 (with Brutal Attack) and it stays the only Ki Strike feat to
  Fighter 10 / Vigilante 20 - it adds nothing to unarmed AB or damage (old feat, apparently inert). Build Buddy lists it
  as a feat but gives it no numbers.
  The "Ki Strike +1" text (base game Monk feat): unarmed counts as a +1 magic weapon vs damage reduction - so it may
  work, just never on AB / damage. To test: unarmed vs DR 5/+1 with plain gloves (absorb lines or not). A note now.

## Warlock page pass (2026-11-28)
- Already in: d6, Cha spells, Eldritch Blast at 2, Uncanny Dodge / familiar at 10, class feats 1 / 5 / 10 / 15 / 20 /
  24 / 25 / 28 / 30, Beguiling Influence / Deceive Item / Otherworldly Whispers skills (from their texts), Eldritch
  Euphony song levels, Dark Blessing.
- Added: Pact passives by tier for all 7 pacts (5 / 10 / 15% immunity and 5/- .. 15/- resistance to the first element,
  the second from Greater; Undying 5 / 15 / 25% negative, regeneration 1 / 2 / 3, DR 5/+1 / +3 / +5; Night Hag SR 10 /
  18 / 26; skills +3 / +6 / +9; immunities as notes); Eldritch Carapace I / II (20 / 30: 5% / 10% physical, scripted);
  spell failure -20% (pure from 3, or 6+ levels; Eldritch Armor -50%); a Warlock block (Eldritch Blast dice 2d6 at 2,
  then (level + 1) / 2 from 5, + Harbinger / 4, + Mastery 2 / 6 / 12d6, touch AB BAB + Dex (x2 Precision) + 1 / 3 /
  6; pacts; Eldritch Summon tier; pact spell tiers).
- Assumed: Greater / Epic Pacts are counted as the highest tier owned (whether the game replaces the lower feat, like
  the Paladin Oaths, or keeps both).
- PGCC (user, Norio Hull: Warlock 30, Epic Pact (Undying) + Pact (Star), Beguiling Influence, Otherworldly Whispers,
  Dex 14, Cha 18, Con 18): feat list shows only "Epic Pact (Undying)" (+ "Epic Pacted Warlock"; lower tiers replaced)
  and "Venom Immunity". Bear hits: "Damage Reduction absorbs 5" (5/+5), physical immunity 10% (30 -> 3 absorbed:
  Eldritch Carapace II), "Healed 3 hit points" a round (regen 3). Spot -1 -> 2 with Star; Bluff / Intimidate /
  Leadership / Taunt 9 = Cha 4 + 5; Lore 7 = 2 + 5. Eldritch Blast: ranged touch +22 = 20 + Dex 2; magic type 32-40
  (15d6 at 80%); heals of 4-12 between blasts = Epic Undying's 1d4 / 6 levels. Epic Pact (Undying) needed Con 18
  (Build Buddy checks it from the feat data). Negative / psychic immunity not testable here.

## Weapon Master page pass (2026-11-28)
- Arelith only changed class skills. Already in: requirements, d10, grants (Ki Damage 1, Increased Multiplier and
  Superior Weapon Focus 5, Ki Critical 7 - its +2 threat was added in the Bladesinger pass, Epic Superior WF 13).
- Added: Superior Weapon Focus +1 AB and Epic Superior WF +1 at 13 and every 3 levels (+4 at 19) with a Weapon of
  Choice; Increased Multiplier +1 crit multiplier with it (it was only in the Cavalier charge); a Ki Damage note.
- PGCC (user, Dert Marndt: Fighter 10 / Weapon Master 20, Weapon of Choice longsword, Improved Critical 1H Edged, Str 20
  with Fighter's +1 soft): longsword +38 = 25 + 5 + WF 1 + EWF 2 + Prowess 1 + 4 (Superior WF), 15-20 / x3; with Keen
  13-20 / x3; a dagger +34 (no +4), 17-20 / x2 (no Ki Critical / multiplier). All as Build Buddy.

## Wizard page pass (2026-11-28)
- Already in: d4, Int spells, epic caster level (+3 at 21-27, 2 / 1 / 0 at 28-30), Arcane Flux, inficasting, Shadow
  Mage path.
- Added: specialists' free Arcane Defense (school) at 10; generalists' (and Shadow Mages', not Wild Mages') Spell
  Clutch at 21; Illusion specialist Bluff / Perform + Wizard / 3; a Wizard block (opposed school, passive, signature
  spells at 15, GSF / ESF school bonuses, Arcane Flux on all school spells at 21, CL vs dispels +1 / 2 / 3 at 28-30,
  spell components).
- PGCC (user): Illusion Wizard 10: Arcane Defense (Illusion) on the feat list, Bluff / Perform 2 = Cha -1 + 3; Wizard
  30: 9 = -1 + 10; generalist Wizard 21: Spell Clutch. All as Build Buddy.

## Wild Mage path pass (2026-11-28)
- A -path choice (overrides["arcane_path"] = "Wild Mage", the same picker as Shadow Mage). Added: checks (Wizard, General
  school only, Wizard the main class); no Spell Clutch; a Wild Mage part in the Wizard block: 5% Greater Wild Surge,
  replenish chance by spell level (levels 1-4 always; 5-9: 100 - (35 / 50 / 65 / 80 / 95 - level - 3 per 6 levels) -
  matches the wiki table, 50% for 9th at 30), Nahal's Reckless Dweomer 1 + level / 6 uses, Chaotic Affinity (Prismatic
  Spray twice), Fatidical Manipulation at 21 (range +7 down to exact at 28); Arcane Flux 5%.
- User (from play): -fate used to allow Time Stop -> fate 100 (Avascular Mass) combos; a later update made -fate root
  the caster for a round.

## Zhentarim page pass (2026-11-28)
- Already in (game data): the four classes' grants (Skill Focuses, Spell Penetrations, Hidden Persona / Secret
  Identity, Planar Turning, Armor Skin, Turn Undead, Gruesome Technique, Loviatar's Whip...), Operative with Rogue for
  Alertness / stealth / Lightly Armored / specialty, Operative 1:1 Bard song level, Enforcer smite levels.
- Added: Naug-adar +1 arcane CL a level; Fear Speaker +1 divine CL a level; Operative +1 CL at 1 / 3 / 5 (1:1 for
  Bards); Operative +1d6 sneak at 2 and 4; Enforcer +2 universal saves at 1 / 3 / 5, or Dark Blessing at 5 for a
  non-Blackguard with base Cha 12+ (like Harper Paragon); Loviatar's Whip +5 vs poison (game data grants it at
  Operative 3, the wiki says 5 - PGCC (user): at 3). All need a DM token.

## Gear: AC types and holdables (2026-11-28)
- User: only dodge AC adds up (to the +20 cap); every other type takes the best one. Enchanted / plain AC by slot:
  helmet, cloak, belt, gloves, rings, weapons (main or off hand) deflection; amulet natural; armour armour; boots dodge;
  shield and off-hand holdables shield. Add property... now defaults to "(this slot's type)" (it used to default to
  Armour, so boots AC came out as armour AC).
- Holdables (wiki Art Crafting / Carpentry / Tailoring): lanterns, bells, censers, candles, goblets, tomes, fiddle /
  harp / lute, poppets (+ Torch) - off-hand items in the "Torch" category for feats and Dweomercraft; in the Off hand
  type list now.

## Dweomercraft basin check (user, 2026-11-28, Headband of Protection)
- Built in: Armor Bonus +2 (AC Deflection Modifier), Force 5% immunity, Spell Resistance 26; the basin shows "Imbued
  Dweomer Motes: [33]" = AC +2 12 + SR 26 16 + Force 5% 5. So SR 26 = 16 motes (the wiki's "SR - 8" would be 18):
  Build Buddy uses SR - 10, at least 2.
- Only one AC aspect, and it replaces the item's own AC: the headband's +2 became +1 after adding AC.
- Solved (character tier 3, the headband naturally runic: "inscribed with potent Thorass runes that glow" = T3, 8
  motes): free = max(0, level + tier - motes it came with) + rune - motes you added. 33 built in -> 8; AC +2 swapped
  for an added AC +1 -> 21 built in, 6 added -> 5 + 8 - 6 = 7. Build Buddy keeps the imbued lines in
  gear[slot]["added"] so later sessions count them as added.

## Dweomercraft basin check (user, 2026-11-29, Warded Leather Suit and blank boots; cap 26 = level 20 + tier 6)
- Warded Leather Suit (no rune; taken as all built in): AC +2 12, Death +2 2, Fear +2 2, Mind Affecting +2 2, Will +3 6,
  SR 16 6, Material 0 = "Imbued Dweomer Motes: [30]". SR - 10 confirmed (the wiki's SR - 8 is wrong), so Force 5% is 5.
  Death / Mind +2 cost 2 in all (the wiki says 2 per +1 = 4): Build Buddy uses max(2, bonus). Adding them (blank item): only +1
  is offered; Death / Mind +1 2 motes, Disease / Positive / Acid +1 1 each, together "Motes to Add: 7", 2,100 gold.
  Death +1 imbued, boots taken out and put back: still 2 motes, "Motes Cap: 24" (26 - 2), then Mind +1 is 2 motes,
  600 gold. "Revert Recent Dweomers" is clickable after that imbue, even with the item taken out and put back . It
  lists what it undoes ("Added: Saving Throw Bonus (Death): +1") and asks first; that cost 500 gold ("Lost 500GP", no
  refund shown for the 600 paid), and the boots were blank again: 0 motes, cap 26, the button greyed out. 
- Gold (same day): AC +1 imbued on the blank boots (6 motes, 1,800), then Dex +1 and Str +1 imbued in one go: 14,151
  (user's figure). The running total incl. the motes already imbued (7-22 by the wiki's table) gives 14,148; 3 off,
  perhaps rounding in the table. Not a price per aspect, and the imbued motes count towards it.
- Revert, same boots: 500 gold each for AC, Dex and Str, whatever they cost to add, one property at a time - even for
  Dex and Str imbued together. It goes from the bottom of the imbued list up: boots listed AC, Str, Dex -> Dex first;
  gauntlets listed Con, Wis, Cha -> Cha, Wis, Con. The gauntlets were prepared Con, Wis, Cha, shown newest on top (Cha,
  Wis, Con) and listed Con, Wis, Cha once imbued, so that's newest first.
- Blank gauntlets: Con, Wis and Cha +1 = 24 motes, 20,951 gold (the table: 20,948), cap 2 after. 3 off again, like the
  boots' 14,151: both cover all of motes 14-21, so the 3 gold is in those prices (which of them isn't known).
  The boots with AC, Str and Dex: cap 4.
- Death / Mind saves: built-in +3 and up not checked.
- "Motes Cap: -4" = 26 - 30: without a rune the cap isn't stopped at 0. The naturally runic items (Brigandine, headband)
  still get all 8. Open: a crafted T3 rune on this suit - 2 free (just +6) or 6 (like a natural rune)? Build Buddy: 2.
- Blank boots: cap 26, and it stays 26 with an aspect prepared ("Motes to Add" counts those). SR can only be added as 10
  (2 motes, 600 gold; aspect and motes greyed out). The basin has a "Revert Recent Dweomers" button.
- Gauntlets (blank) take every weapon aspect: enhancement +1 10, AB +1 4, damage 2 / 1d4 8, keen 4, massive criticals 4
  / 1d8 8, vampiric +1 4. Bracers work the same (user).
- Glove enchants unarmed (PGCC, Monk 23, Body Master, Dex 16): +23 / +18 / +13, 2-20 + 1, +3 Physical bare; enhancement
  +1 gauntlets: +24 / +19 / +14 and "+1 Bludgeoning Damage". Keen works (user; the range is worked out as for weapons).
  Ki Strike's feat text: its AB stacks with Gauntlet AB; DR piercing uses only the Gauntlet AB. Not tested: both
  enhancement and AB on one pair (the higher is used, as on weapons). Enhancement +1
  costs 10 to add on gloves and weapons; on the gauntlets, taken out and put back, "Imbued Dweomer Motes: [10]", cap 16.
- User: what you add always takes off the motes it cost to add; putting the item back never changes the cap. So Build
  Buddy counts imbued lines at their cost to add (added_motes: enhancement 10, 1d4 damage 8, massive criticals 1d8 8),
  and built-in ones at the wiki's "already on the item" costs (6 / 9 / 9, not tested: needs an item that came with one).
- Gold is per item in the stack: Throwing Axe (Bronze), Str +1: 2,400 for 1, 120,000 for 50; enhancement +1 150,000 for
  50. Axes don't get damage, arrows do (2 acid = 8 motes; 500 arrows: Coin Cost Sum blank, 1.2 million by this rule).
- Players enchant ammunition and thrown weapons with Assembly Templates (wiki Assembly_Template, read 2026-11-29):
  assembly.py + data/wiki/assembly_template.json. PGCC (user, same day):
  - Darkfire, Greater Magic Weapon and Deafening Clang are as the wiki says.
  - Blade Thirst isn't (wiki: negative damage and vampiric). At level 30, cast or from a scroll, on Stable and Standard
    templates: physical 1d6 (slashing on piercing weapons, piercing on slashing ones), Wounding DC 22; on the item
    "Damage Bonus: Slashing 1d6 Damage", "On Hit: Bleeding Wound DC=22". Not tested: lower levels.
  - Elemental Weapon by -stream: Fire fire, Water cold, Earth acid, Air electrical, Ooze acid.
  - Throwing daggers work: "Base Item: Dart", Tiny, piercing, 1d4 (the wiki's weapon table says small: fixed).
  - Temporary sonic essence and Deafening Clang: refused, "This template already has an essence of that energy type."
    The same message for Keen Edge on a template with Greater Magic Weapon, and a cold essence on one with Elemental
    Weapon (cold). So each damage type fits once (physical is one type): Build Buddy blocks every repeat. Kept from the
    wiki, not tested: Darkfire can join a fire essence; Bless Weapon / Holy Sword can join a divine one.
  - Throwing axes are all 1d6 on the PGCC (the wiki and the game data say 1d8): changed to 1d6. Live isn't checked.

## Dweomercraft and templates, second round (user, 2026-11-29; cap 26; replaces the open points above)
- Built-in and added properties cost the same motes. Dice averages are rounded down. Masterly Dagger (Steel): AB +2 6,
  piercing 4 12 = 18, cap 8. Dire Maca (Driftwood): enhancement +1 10, keen 8, massive criticals 1d8 8, extra melee
  damage type and On Hit wounding 0 = 26, cap 0. Avernus' Rebuttal: fire 1d4 8, magical 1d4 8, 1 vs Chaotic 2, 1d4 vs
  Good 4, enhancement +4 22, keen 6 = 50. So AB = 2 x bonus + 2 (the wiki: 4 per +1) and enhancement = 4 x bonus + 6
  (the wiki: 6 per +1; AB + damage of that size). Fitted to AB +1 / +2 and enhancement +1 / +4: other values not seen.
- Avernus' Rebuttal is naturally runic (Fiendish, "runes that glow"); the Paladin doesn't know Infernal: cap 0. So an
  unread rune gives no motes, but a naturally runic item still stops at 0 (26 - 50 would be -24).
- Warded Leather Suit + a Masterwork Woven Rune (crafted, Thorass, T3): cap -4 -> 2. It just adds 6.
- A new property replaces the same one, even a better one: Will +1 over Will +3 on the suit (cap -4, yet allowed; 5,000
  gold; 26 motes, cap 0), AB +1 over AB +2 on the dagger (8,278 gold, 16 motes, cap 10), AC before. The gold goes by the
  motes before the swap (dagger: 19-22, the table gives 8,277). Build Buddy does the same for enhancement, SR,
  immunities, vampiric, massive criticals and specific saves (not tested) and spell slots of a class (wiki).
- Templates: Darkfire takes fire and negative essences with it (all three in one Standard template); Bless Weapon / Holy
  Sword take a divine essence. Against their targets only the higher divine damage counts. Bless Weapon is "Divine (2d6)
  vs Undead, Outsiders and Dragons", not the wiki's 2d4.
- Dire Maca: Concussion alone works and One-Handed Edged alone works (PGCC, user; One-Handed Edged with Exotic proficiency tested again 2026-12-30); its window says "Weapon Focus:
  Edged or Two-Handed", the wiki's table Concussion + Two-Handed, the game data Two-Handed. Build Buddy: all three.
- Ashwood Longbow: Dex +2 16, AB +3 8, massive criticals 2d10 22, Mighty +4 8, materials 0 = 54, cap 8 (so it must be
  naturally runic T3 and readable: the rune isn't in the screenshots). Confirms AB = 2 x bonus + 2 on a new value.
- Players can only add +1 enhancement; the user found no weapons with built-in +2, +3 or +5, so the formula stands.

## Second class pass: do the numbers change? (2026-12-24; every class, domain, Skill changes and Feat changes page)
- Feats that now count: Resist Nature's Lure, Deneir's Eye, Lliira's Heart, Defensive Awareness (3), the eight Arcane
  Defenses, Perfect Health / Divine Health, Self-Concealment I-V, Spell Penetration (a caster level note), Stunning Fist
  and Terrifying Rage DCs, movement and situational lines.
- Invokers (Elementalist, Hemomancer): no Charisma to saves, no Divine Shield, no path dodge AC with Monk levels or Cause
  of Vigilance. Favored Souls and Warlocks with an Epic Pact: no Divine Might / Shield.
- Parry's shield AC is limited by base attack (+1 per 5, +5 / +6 from 21) and needs proficiency; none for Monks (game
  text and wiki agree). It doesn't count with -twohand on: shown as a note.
- Divine Might x1.5 two-handed (not bows); Epic Oath of Vengeance +2 / +3. Divine Shield: half with Epic Dodge, cut by Ki
  Barrier's AC, Epic Oath of Reckoning +2 with a shield.
- Improved Two-Weapon Fighting: +1 AB dual-wielding, not with 9+ Ranger levels (wiki only; the game's text doesn't say).
- Skill Focus and Epic Skill Focus: Hide / Move Silently and Listen / Spot come in pairs (was only Epic Hide / MS).
- Wizard specialists in Buffs: Good Hope (new buff), Improved Invisibility up to 55%, Protection from Spells +10,
  Tenser's AB / Str / Dex.
- Wiki and game text disagree: Meridian Flow (wiki 4/11/20/25, text 4/10/18/22) - on the class PGCC sheet; Imbue Armor (wiki 10/15/20/25, text
  11/16/21/26): Build Buddy follows the game text for both weapon and armour.
- Not worked out as a number: caster level vs dispels (many class rules; pinned).

## Full reading (2026-12-24): the pages the second pass had only skimmed, read whole
Pages: Wizard, Wild Mage, Shadow Mage, Pale Master, Sorcerer, Warlock, Druid, Shaman, Ranger, Shifter, Cavalier, Arcane Archer, Dragon
Disciple, Loremaster, Specialist, Commoner, Harper, Zhentarim, 34 domains, Skill changes, Feat changes, Paths.
- Warlock Pacts give feats (each Pact's game text): none were given. Unseelie Fey: Wild Shape (so Shifter is open), Greater:
  Beguiling Influence, Epic: Woodland Stride; Night Hag: Darkvision, Greater: Deceive Item; Infernal / Abyssal: Darkvision,
  then Devil's Sight; Star: Hex and See the Unseen, Epic: Hex of Acedia, Otherworldly Whispers. Epic Abyssal / Infernal +
  Eldritch Summon: Greater Eldritch Summon free (three Compendium sheets skip it and take Epic at 28); Epic Undying + Pale
  Master 10: Deathless Mastery.
- Harbinger's Elusive Shadow gives Mobility (its game text).
- Shown now: Cleric domains (game text; the power's Cleric level from the wiki), Darkness immunity, Dragon Disciple 10
  paralysis immunity, Sprint and Dirty Fighting, Ranger studied enemy slots, companion training, climbing, wilderness speed.
- Wiki and game files disagree on class skills: the wiki gives Dragon Disciple Search and Harper Mage Use Traps; the game files don't.
  Build Buddy follows the files; on the class PGCC sheet.
- Wiki and game text disagree on Healing / Suffering overheal (wiki: 1 per level; game: up to 30 / 60 / 90). The game text is shown.

## Wiki audit (2026-12-25): every wiki-sourced number against the current game files
Compared: bloodlines, subraces, racial types, domains, deities, award tiers, enchanting, weapons, and the game's text of every feat,
spell and class feature that has a wiki-sourced rule in the code.
- Fixed from the tables: Orog Seer also Str -2, Con -2; Fire Praetor also Wis +2; Minotaur Mystic +1 ECL; Vampire also Venom Immunity
  and Keen Sense; Maca 1d8 (wiki 2d4); finesse needs a smallest size (a Small character can't finesse a longsword, rapier, scimitar or
  quarterstaff; an examined longsword reads "Finesse Size: Medium") and there's no largest size.
- The game's Monk data was newer than ours: Circle Kick at Martial Practitioner; Vigilantes are given Ki Strike at 8 (+1, +2 at 14);
  Improved Ki Strike needs Ki Strike, and with it Ki Strike counts against damage reduction.
- Fixed from spell texts: Tenser's +1 Str and Dex per Transmutation focus and Wizard level d6 HP; Bless Weapon vs dragons at caster
  level 18 (was 13); Bless and Aid's +1 vs fear.
- Feat texts can be out of date, the class tables less so: Iron Stance (+2 AB, +4 saves in game, the text says +1 / +2), Swashbuckler
  Dodge (granted at 10 / 20 / 30, the text says every 5 levels), Corrupt Weapon. So these stay as the wiki has them until tested:
  Banner damage and skills, Epic Second Wind, Flesh of Steel Novice (text 5/+1, 5/+3; here 10/+1, 5/+3).
- Same in both: deities, award tiers, domain spells, enchanting costs, all other weapons and bloodlines, and the other feats and spells.
- Not in the files at all (scripted): caster level rules, song tables, mounts, domain powers' Cleric levels.
- Lythari (Wood Elf, DM only) is in the files but not in Build Buddy.

## PGCC tests, part A (user, 2026-12-25): all ten match Build Buddy
- Halfling Fighter with Weapon Finesse: rapier and longsword use Str, short sword uses Dex (the files are right, the wiki wrong).
- Improved Two-Weapon Fighting: +1 AB with two daggers (12 -> 13).
- Rogue 30, Parry 30: +4 shield AC with a dagger or a club, with or without -twohand; none with a battleaxe, most likely for want of
  the proficiency. A club isn't a -twohand weapon on the wiki's list. A katana with -twohand on: the Parry AC drops (fixed; it was
  only a note).
- Divine Might two-handed, Cha +9: 13; Paladin 29 with the Oath of Vengeance: 16, plus its permanent 2 divine.
- Divine Shield with Epic Dodge: half of Cha (+4 -> AC +2). Listen / Spot and Hide / Move Silently: the focus raises both.
- Circle Kick at Martial Practitioner. Flesh of Steel, Body Novice: 10 off each hit from a bear, so 10/+1 (the feat's text, 5/+1, is
  out of date); its 5/+3 part not seen. The game's character sheet doesn't list it.
- Vigilante Ki Strike: listed at 7 but does nothing; +1 AB unarmed at 8, one more at 14.
- Cause of Vigilance gives Zen Archery and Ki Barrier, and Ki Barrier works (it was missing from the feat list earlier).

## PGCC tests, part B (user, 2026-12-25)
- 11 Tenser's, Transmutation Wizard: no focus: no Str / Dex; Spell Focus +1, Greater +2, Epic +4 (3 focuses + the specialist's 1).
  HP 48 -> 92 at 12 and 60 -> 123 at 15 (Wizard level d6), 84 -> 210 at 21 and 120 -> 300 at 30 (all of it: 6 a level; was shown as
  dice, fixed). AB 12 -> 26 at 21, 15 -> 30 at 30: match.
- 12 Elemental Weapon, Fighter 14 / Wizard 6: +3 attack, 8 fire: by character level, so the spell's text (caster level) is out of date.
- 13 Paladin's Bless Weapon, sheet and dagger: 12 undead (+2); 13 outsiders too, which on the sheet are Outsiders, Imps, Gloamings and
  Giths; 18 dragons too. From 16 (+3) it was 2d10, not 2d6: the Greater Oath of Inquisition's feat text. Added; the short summary said
  dragons from 13, fixed.
- 14 Banner I (Fighter / Earthkin Defender): Discipline 4 -> 5, +1 magical damage, +1 AB, +1 saves, +10% speed: the wiki is right, the
  feat's text (+2 / +2) isn't. The damage was shown as physical and the skills weren't in the totals: both fixed. II and III not tested.
- 11 again: with no focus Tenser's still gives the HP (44 -> 90 at Wizard 11).
- 15 Epic Second Wind: +1 AB under half HP, +2 under a quarter: match.
- 16 Thousand Hand Godly Fist, Lawful Evil Monk 7 (Spiritual Novice, Martial Practitioner): 1 Divine and 1 Negative on the gauntlets and in
  the log, 1 Magical vs Aberration, Fey, Outsider, Undead: Spiritual's tier sets it. The whole sheet matches (HP 77, AC 13, saves 6 / 8 / 6,
  AB +8, 2-8). It needs gloves (user). With one technique it's always on; with more, only the one you activate.
- The "+1 Physical Damage" on that Monk 7's sheet (gloves off too) first shows at Martial Practitioner; no feat text says so. Not Pugilist:
  Kell Bross (Fighter / Liberator) had it without the line. Another Monk: Body Practitioner (Ki Strike) at 7: +1; Martial Practitioner too
  at 9: still +1. So they don't add up, and Roman Floud's +3 (both Master) fits. At Monk 13 Body Adept made it +2, Martial Adept left it at +1.
  A Monk 7 with no Body or Martial has no +1, so it isn't the level.
- "vs Outsider" on an item shows on the sheet as Outsiders, Imps, Gloamings and Giths (and Fey as Fey, Feys, Firbolgs).
- 17 Meridian Flow: skipped; the numbers are caster level against dispels, not levels.
- 18 Stunning Fist (log): DC 17 at Monk 11 with Wis 14, DC 21 at Monk 15 with Wis 18 = 10 + half the level + Wis: match.
- 19 Elementalist 3 / Paladin 1 and 2, Cha 18: saves 5 / 0 / 2 and 6 / 0 / 2, no Charisma: match, as do HP, AC and AB. Hemomancer and
  Blackguard levels not tested (same rule on the wiki).
- 20 Marksman Ranger with a light crossbow (19-20): 19-20 at 27, 18-20 at 28: 1 wider: match, and the +2 damage. The feat list at 28 has
  Manyshot (was never granted here: fixed, from 21) and no Dual-Wield (the class table gives it to all; only the Skirmisher's, wiki: fixed).
  Open: does Manyshot work with a crossbow? Its text says arrows, the wiki any ranged attack. Counted for bows only.

## Numbers that were only in a note (audit asked for by the user, 2026-12-25)
Every feat was added to a build to see whether any number moved, and every note in the class lines and buffs was read.
- Now counted, from feat texts and the wiki, NOT tested in game: Highlander's Power Attack Mastery and Blade Thirst's massive criticals;
  Blade Thirst's healing on a hit; Bane of Enemies; Greater Two-Weapon Fighting in the damage a round; Relentless Motion (Sprint buff); the
  Wild-Stalker's Predator dice; polymorph's +10 Bluff / Perform and no Ki Barrier; Inspire Courage's and Epic Second Wind's regeneration;
  Hex of Acedia's skills; Knight of Dragon Down's 1d6; an Abjuration specialist's Shield below Epic focus.
- Tested before, but only a note until now: Favored Enemy damage (+7 at Ranger 30), Hunter's Mark (+2 at 30).
- New ticks in Buffs: Holy Sword, True Strike, Predator, Imbue Shield (Abjurant Champion), Sprint (Skirmisher 21), Deflect (Martial Katas),
  Remove Disease (Oath of the Ancients), Tymora's Smile. The Epic Oath of Perseverance now gives Inspire Courage.
- Fixed: Dirge of Harvest is vampiric regeneration (feat text), was plain regeneration. Foe-Slayer's bleeding is half the Favored
  Enemy bonus (feat text and wiki), the note said all of it.
- Still notes: anything on a cooldown or on the enemy, DCs, movement speed; Open Hand of Deliverance above Spiritual Novice (unknown); the
  Horde-Breaker's free attack (on another enemy); bleeding over time; Empty Body's 80% against ranged attacks; Divination's Premonition +7
  (Premonition isn't a buff here); what a Druid shape does with item AC.
- The wiki has the Abjurant Champion's shield at 5/+(hard Int modifier + 1), the feat text without the + 1: the wiki's is used.
- PGCC (user, 2026-12-25), Sun Elf Ranger 28 Highlander, greatsword: HP 376, saves 17 / 16 / 12, AC 18, AB 26: match. Improved Power
  Attack: immunity 12% (14% at Ranger 30): match. Sheet AB 18, combat log +19: -7, match. The sheet drops the two-handed +1 beside an AB
  buff, as it did with Aid and Blade Thirst (2026-11-26).
- Same Ranger has Dual-Wield; the Marksman of 2026-12-25 didn't. So: all Rangers but Marksmen list it (Warden not seen), only Skirmishers
  get its effect.
- 21 Seeker Cleric 6 / Rogue 1: Sneak Attack (+1d6) and Improved Sneak Attack II (1 per 3 Cleric levels): match. Warpriest Cleric 3 /
  Barbarian 10: no damage reduction in the log: match. HP, saves, AC, AB of both: match. Their lists also show Weapon Proficiency (Whip)
  (Rogue) and (Heavy Flail) (Barbarian; the Highlander Ranger too), free: Build Buddy counts both weapons as usable already.
- 22 Illusion Wizard 30, Epic Spell Focus: Improved Invisibility 55% (log; concealment 59 min, invisibility 29 min): match, as do HP, saves,
  AC, AB. Its lasting "Skill Increased" effect fits the specialist's +10 Bluff and Perform (skill totals not seen).
- 22 Enchantment Wizard 30, Epic Spell Focus, Good Hope: +2 saves and skills with little Leadership; with 16 ranks +3, and +1 AB and +1
  Magical damage (was physical here: fixed). The +4 / +2 at 30 ranks not seen (a pure Wizard stops at 16).
- 23 Warlock 9 with Pact (Unseelie Fey): Wild Shape in the feat list; at 10 with the Greater Pact Beguiling Influence too: match, as do
  the whole feat lists, HP, saves, AC and AB. (The Greater Pact replaces the first one in the list.)
- 24 Search is NOT a class skill for a Dragon Disciple (level-up screen): the game files are right, the wiki isn't: match.
  Use Traps is NOT a class skill for a Harper Mage either: the same.
- 25 Maca: the sheet says 1-8: 1d8, as baseitems.2da: match. Its item window says 2d4 (so does the wiki): the window's "Base Damage" is
  written text, not the table: don't trust it for dice. Dire Maca 2d6 x3 in the window, as here. Not proficient: -8 on the sheet too.
- 26 / 30 Ogre Fighter 1-2, Str 14 Dex 16: sheet AC 15 = 10 + Dex 3 + tough hide 2; Barkskin +3 on top: 18. A wolf's critical confirmed with
  14 against the flat-footed Ogre (18 - 3 = 15 on the sheet): Large's -1 AC counts but isn't on the sheet (label fixed), like its -1 AB.
  Katana with Weapon Finesse: Dex: match. Physical immunity: 1 of 8 absorbed, in the log only, not in the effects list: fits 5% (at least 1).
  The katana's damage is Str x 1 with -twohand on or off: a Large creature can't two-hand a Medium weapon (fixed; tested with the katana,
  applied to the other Medium -twohand weapons too). Open: the Maca's window says "Additional Property: Two-hand Medium -...", and the Maca isn't on our list.
- Warnings for weapons a race can't hold (asked for by the user, 2026-12-25): `hand_problems()`. Not warned about, for want of a source: the
  Magic Staff, Lance and spears with a shield. Monkey Grip (feat text, not tested): -2 AB when it's what lets you hold the weapon, and the
  off-hand weapon counts as light. Its -1 dodge AC with a tower shield for small races isn't counted.
- 27 Firbolg (made from a Human in the award dialog, no relevel): keeps the Human's extra feat and skill points of level 1; then 4 points a
  level as a Fighter and no Quick To Master (the wiki lists both, the files neither; fixed: `HUMAN_AT_1`).
  The PGCC let it take Dodge at 1 with the Human's Dex 13 (11 as a Firbolg). Not legal: the game servers delete such characters (an
  experienced builder, through the user), so it's an error that says so (`MADE_FROM`: every award race's base race, wiki).
- 28 Orog Seer (Str -2, Dex -2, Con -2, Int +2, Wis +6) and Fire Half-Giant Fire Praetor (Str -2, Dex -2, Wis +2, Cha +4): match
  bloodlines.2da. The wiki's Orog Seer lacks the Str and Con.
- 29 Githyanki Wizard 1: feats, HP, saves, AC, AB, Str +2: match. Spell resistance 13 at level 2 = 11 + level: match (the sheet had 0
  at level 1, but nobody plays Arelith at level 1: you level to 2 before entering, user). Githzerai wasn't offered to a Lawful Evil character (wiki: any Neutral).
  Githzerai Wizard 1-2, Lawful Neutral: feats, HP, saves, AC, AB, Wis +2, spell resistance 13: match. The list also shows Weapon
  Proficiency (Katana) and (Katar) from level 2: both are usable here through (monk). Alignment by Heritage is checked now.
- Race alignments, all wiki race pages against Build Buddy (2026-12-25): the only gap was Fey'ri (non-good), now checked. Heritage limits
  (Archon, Eladrin, Abyssal, Infernal, Rakshasa) were right.
- 31 Drow Wizard: spell resistance 13 at 2, 15 at 4, then +1 a level up to 26, and 26 at 30: match.
- 32 the same Drow with a longsword: no penalty (Weapon Proficiency (Elf)): match. Its list at level 2 has no Weapon Proficiency
  (Whip), but it wields a whip without a penalty (at 30: +18 = 15 + 1 + 2), as the wiki says: match.
  Goblin Wizard 2 with a spear: no penalty; Aquatic Elf Wizard 2 with a longsword: -8: match, as do HP, saves and both feat lists. The
  Goblin's list also shows Weapon Proficiency (Maca), which its Primitive one covers. Its sheet AC is 10 with Dex 10: Small's +1 AC is
  hidden like Large's -1 (label fixed); a Dire Rat's total of 10 missed it twice, so it counts in combat. It has Greater Skill Affinity (Move Silently): test 33's Goblin is +4 by feat (files), not +2.
- 33 Gloaming Wizard 1: Move Silently +4 (files right, wiki +1); no Immunity To Sleep in its list or the race dialog (the wiki lists it):
  removed. The dialog says Psychic 20% and 5/-, Sunlight Sensitivity, Shadow Affinity: match.
- 34 Avariel Wizard 1: Listen +4, Search +2, Spot +4 (files right, wiki wrong). Hollow Bones (Avariel, Kenku) isn't a feat: the dialog says
  Damage Vulnerability (Bludgeoning) 10%: added. Kenku's feats, skills and sheet match.
  Small's +4 Hide / Listen / Spot / Move Silently (wiki) isn't on the Gloaming's sheet: labelled so. That it counts in the rolls, like the
  hidden AC and AB, hasn't been seen in game.
- 35 Green Hag Wizard 2: sheet, skills (Bluff and Leadership +4, not feats: fixed), SR 16, 5 damage absorbed; dialog 5/+2: match.
- 36 Imp Wizard 2: sheet, skills, SR 10, 20 fire absorbed, dialog 5/+1 and regeneration 2: match. The feat is Small Stature, but a rat's 11
  missed and 12 hit: AC 12, Tiny's +2, and also 12 against a Goblin, a Bugbear and a Minotaur (user), so it's flat, not by
  the attacker's size (was +1: fixed, AB too by the base game's rule, not seen). Open: both show an effect "Damage
  Immunity Increased" on the sheet; UNTESTED, probably Venom Immunity, as immunity to poison
  damage (the user's guess too; no way known to take poison damage in the PGCC). Not physical, fire or entropy: no "absorbs" line in the logs.
- 37 Lightfoot Halfling Fighter 2, sling: sheet +3 = base attack 2 + Good Aim 1, so Good Aim counts for slings (fixed); log +4 with Small's
  +1. Darts and throwing axes: the same +3 and +4. The log said +2 against an enemy running closer: the base game's
  -2 at a running target (NWN:EE wiki, found by the user): match. In melee range -4 (not with Point Blank Shot), at a prone target -4:
  noted under ranged weapons, not seen. HP, saves, AC, skills and feats: match.
- 38 Rakshasa from a Shield Dwarf, Fighter 2: sheet, all skills, feats (Listen and Spot affinity, Keen Sense) and the race dialog: match.
  Its effects list says Damage Reduction and Spell Resistance Increased, not Damage Immunity Increased: that one isn't damage reduction
  (tests 35, 36), so Venom Immunity stays the best guess.
- 38 Vampire from a Human, Fighter 2, rested: Str and Dex +1, sheet, all skills, feats (Venom Immunity, Keen Sense, Quick To Master kept)
  and the race dialog: match. Its effects list has Damage Immunity Increased beside the negative one. All three races seen with it (Green
  Hag, Imp, Vampire) have Venom Immunity; the Rakshasa, with damage reduction but no Venom Immunity, doesn't. What it does is untested.
- 39 A True Neutral Human Druid isn't offered Shadovar: match. A Lawful Good Shield Dwarf Cleric of Moradin is offered Arctic Dwarf, though
  the wiki says "Cannot worship the Mordinsamman if Divine Classes are present": a warning that the game servers may
  refuse it (they are stricter about gods than the PGCC: user). Not checked on a game server. The Arctic Dwarf dialog (Dex -2, Con +2, Small Stature, Primitive, Climb +4,
  Cold 25%, 10/-, +2 saves): match.

## Sizes: Small Stature or the race's look? (2026-12-26)
- In the files, Arctic Dwarf, Wild Dwarf, Derro and Gloaming have Small Stature but a Medium look. PGCC (user), Wild Dwarf with Dex 10: a rat's
  10 missed (4 times) and its 11 hit (4 times): AC 11, so the feat gives the +1. The other three have the same feat, not tested.
- Green Hag has no size feat, but its look in the files is Large. PGCC (user), the Wizard 2 of test 35, Dex 6, sheet AC 8: a rat's 7 missed
  (twice) and its 8 hit (6 times): AC 8, so it's Medium, as here. The default look in the files doesn't decide the size.
- All fairy and pixie looks are Small, as is the Fey here (not tested). The Imp's look is Tiny, and so is its +2.
- The Wild Dwarf Hemomancer 2's list also shows Invoker's Element, which the class table only gives Elementalists; it changes no number.
