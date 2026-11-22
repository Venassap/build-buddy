# Animal companions: what we have (2026-11-21)

**ON HOLD (user, 2026-11-21): summons and companions are left out of Build Buddy for now.** Doing them properly needs every companion summoned in the PGCC at each Ranger level to see how Arelith scales them. Kept here for a possible later version.

## Have
- Arelith feat texts (nwsync feat.2da + TLK): Animal Companion (Ranger 6 / Druid 1 in the old text; the wiki Ranger table says Ranger 4),
  Companion Training (Ranger 7, 13, 19) and Epic Companion Training (21, 24, 27, 30), the 16 "Ranger Companion: X" feats,
  Ranger Spec: Beast-Master (half FE + Bane, Pack Strike by animal, Predator = 1 + Ranger level / 12 vampiric regen), Hunter's Mark.
- Base game companions: hen_companion.2da (Badger, Wolf, Bear, Boar, Hawk, Panther, Spider, Dire Wolf, Dire Rat) and
  each one's creature file for levels 1-40 (nw_ac_wolf01..40 etc.), readable with the GFF reader in this session's scratch gff.py.
  Example base wolf: wolf20 = Beast 21, HP 136, Str 13 Dex 31 Con 11, Nat AC 2; wolf40 = Beast 40, HP 231.

## Don't have
- Arelith's companion creatures: nwsync carries no creature files (they're server-side), and the wiki says
  "Animal companion stats are changed on Arelith" (link: "Ranger Animal (24) Snapshot", not saved).
- How Arelith picks the companion's level from Ranger/Druid levels (server script).

## Text mismatches inside Arelith's own files
- Companion Training's list says Fleet Instincts, Fleet Beast, Spirit of the Wilds; the feats are named Razor Instincts,
  Quickened Beast, Primal Fortune.
- Epic Companion Training's list says Rampaging/Elusive/Unbreakable Beast give +4 Str/Dex/Con; the feats themselves say +2.

## The Ranger rework post (pasted by the user, 2026-11-21)
- Agrees with the Companion Training list: Fleet Instincts, Fleet Beast, Spirit of the Wilds (the feats' own names
  Razor Instincts / Quickened Beast / Primal Fortune look like later renames), and +4 Str/Dex/Con for
  Rampaging / Elusive / Unbreakable Beast. So two sources say +4, the individual feat texts say +2.
- Apex Predator: Epic Prowess only; the game's feat text adds Versatility.
- Beast-Master text matches the game's.
- Settle in the PGCC: one epic ability training (+2 or +4?) and whether Apex Predator gives Versatility.

## Measured: Arelith bear at Ranger 30, no trainings, no buffs (PGCC, 2026-11-21)
- Str 39, Dex 13, Con 17, Int 3, Wis 12, Cha 6; AC 27; HP 360 (max d8 x 30 + Con 90 + Toughness 30); BAB 20; saves 20/18/12.
- Compared with the base game's nw_ac_bear30: Str +4, AC +11 (base 16). Arelith's own changes; how they scale with level is unknown.
- Sheet AB 34 (20 + Str 14); combat log 36, so the sheet leaves out about +2 from the bear's natural weapons.
- With buffs: AC 37, AB 39 (Greater Magic Fang +5 as an attack effect), log 41.

## To test in the PGCC (Ranger Beastmaster)
- Each companion's sheet at Ranger 30 with no training, then with the chosen trainings: abilities, HP, AC, BAB/attack,
  damage, saves, feats. One animal is enough to start; ideally two (e.g. wolf and bear).
