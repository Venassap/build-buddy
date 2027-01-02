# Working on Build Buddy

This guide is for programmers and for AI coding assistants. Read it before changing anything.

Build Buddy is an offline Arelith (NWN:EE) build planner in Python. It uses Tkinter and nothing outside Python's
standard library. Many of its users are not programmers, so everything they see is written in plain, friendly
English.

## Layout

| File | What it is |
|---|---|
| `rules.py` | **The rules.** `GameData` loads `data/`. `Build` is a build: race, abilities and 30 levels of class, feats and ability increase; it saves and loads JSON. `Planner` answers rule questions: `problems()`, `owned_at(level)`, `granted_at(level)`, `slots_at(level)`, `abilities(level)`. |
| `bb_numbers.py` | **The maths.** `Numbers` (naked) → `Geared` (with gear) → `Buffed` (with gear and buffs): `hp()`, `ac()`, `saves()`, `weapon_attack(slot)`, `attack_unarmed()`, `all_skills()`. Each value comes with its breakdown. Also `gear_problems()`. |
| `gear.py` | Item properties as the game words them, read into effects. `Gear`, `Item`, `SLOTS`. |
| `buffs.py` | Buffs (spells, songs, potions, class abilities). Each turns into a pseudo-item for `Buffed`. `FRIEND` has the class buffs another player can put on you (from their game text). `READS_BUFFED` lists buffs rebuilt after the other buffs, because they depend on buffed scores. |
| `casting.py`, `songs.py`, `cavalier.py`, `shapes.py` | Caster levels, Bard Songs, Cavalier, Druid shapes and totems. |
| `companions.py` | Animal companions: the nine animals' numbers (`data/companions.json`, made by `tools/companion_data.py`), the Ranger's companion training, and which does a job best. A Ranger's companions are bugged in the live game: the numbers are the live ones (measured in the PGCC), `live=False` gives what the wiki describes. `Table.card()` is the card on the Numbers tab, with the animal the player picked. Its own buffs (`BUFFS`, ticked at the bottom of the Buffs tab) are in `build.buffs["companion"]`, apart from the player's. |
| `enchant.py`, `assembly.py`, `essences.py`, `shopping.py` | Dweomercraft (enchanting, runes; `enchant.Workbench` is one item at the basin, for the window and the phone), assembly templates, weapon essences and the shopping list. |
| `spells.py` | Who casts which spell (`data/spells.json`), and where each buff can come from: the build's own classes, an item or a friend. It labels, it never locks. `spellbook()` is what the Spells tab shows: spells by class and level, and slots a day. Picked spells of classes that learn a set number are in `Build.spells_known`; the rules for them are in `rules.py` (`spells_to_know()`, `spell_problems()`). |
| `feathelp.py` | The feat picker's list, for the window and the web version: feats under headings, search, and short descriptions in plain words (`SHORT`; the other feats show the game's own text). When a rule changes, change its text here too. |
| `goals.py` | "What could raise this?": tries legal changes (feats, abilities, skills, buffs, class levels) on a copy and measures them with `bb_numbers`. |
| `maker.py` | Build Buddy makes a build (a rough first version: Rogue, Warlock and Fighter; no window yet). It tries legal builds and scores them with the Numbers maths in the same plain gear, plus how often the compendium builds pick a feat. `py -B tools/make_builds.py` writes them out. |
| `sharetext.py` | "Share as text": the finished build as a short text for a chat or forum, with the parts asked for. |
| `sheetexport.py`, `xlsxwrite.py` | "Export to spreadsheet": the build as an `.xlsx` (written with `zipfile`). The first tab keeps the Compendium's layout; a hidden tab holds the whole build, which `importer.from_export()` reads back. |
| `compare.py` | "Compare": two builds, or two gear sets on one build (`Build.gear_sets`), side by side, with where each difference comes from, and the damage graph (`graph()`: damage a round against every AC). The window and the phone both use it. |
| `damage.py` | Average hits and criticals (what multiplies and what doesn't), and damage per round against a target's AC and concealment (with Blind-Fight). `Taken` is the other way round: how often an enemy with a given AB hits you. |
| `debuffs.py` | What you or a friend can put on the enemy to lower their AC and AB (Curse Song, Curse of Doubt...), for `damage.py`'s numbers. It's on the Buffs tab as well as in its own window. Ticks are in `build.overrides["debuffs"]`; none are on to start with. |
| `classlines.py` | What each class brings besides the plain numbers (songs, mounts, dragon breath...), for the Numbers tab and the spreadsheet. |
| `importer.py` | Reads Build Compendium spreadsheets (`.xlsx` / `.csv`) into a `Build`: levels, feats, starting stats, Gifts, skills (as points) and the sheet's notes. |
| `compendiums.py` | The two saved build libraries in `data/builds`: Top-Rated (Build Compendium Revamped, updatable from Google Sheets) and Other (the older Compendium). |
| `themes.py` | Colour themes (Dark is the default). `bb_style.py` takes the one picked in the window (☰ > Theme, saved in the settings; `App.set_theme()` recolours open windows); the phone gets them through `tools/make_mobile.py` and picks one in Your builds. A new theme must pass the contrast test. |
| `classcolours.py` | Class colours on the Levels list, the web version and the spreadsheet: which class gets which, and the soft row shade for each theme. A player's own picks are in `Build.class_colours`; showing them or not is a setting. |
| `build_buddy.py` | The main window (`App`). It has two views, Simple (new players) and Full: `_apply_view()` says what each shows, and new things on screen need a place in both. Simple's "Next" line is `rules.next_step()`, which the web version shows too. `dialogs.py` holds the dialogs, `bb_style.py` the colours and scaling, `screens.py` window placement, `shortcuts.py` Windows shortcuts. |
| `mobile/` | The web version, for phones and computers: one page that fits itself to the window (from 1000px wide: tabs on top, Problems and Numbers at the side, what you open beside the list; `big` in `app.js` and the media queries in `style.css` must agree). It runs the same Python rules in the browser (Pyodide). `phone.py` gives the screens what they show, as JSON (no tkinter, no browser); `app.js` draws them; `worker.js` runs Python; `sw.js` keeps it all for offline use. `py tools/make_mobile.py --serve` builds it into `mobile_site/` and serves it on this PC. |
| `test_rules.py` | The tests. Run `python test_rules.py`; it ends with "N passed, 0 failed". |
| `data/` | Game data as JSON, made by `tools/` (see below). `data/wiki/` has what the wiki says, plus notes. `data/tests/` has real PGCC characters for the tests. `data/builds/` has a saved copy of the Build Compendium. |
| `tools/` | Data builders and makers: `make_release.py` (the zip), `make_guide_pdf.py` (the picture guide), `make_bot_kit.py` (the Discord bot kit), `make_report.py`. |
| `Build tests for Claude/` | Character sheets from real PGCC tests: what the game showed, to check numbers against. |

Only the window files import tkinter. Everything else works headless, for bots, scripts and websites.

## Where the data comes from

- `tools/gamedata.py`, `class_data.py`, `feat_data.py`, `item_data.py`, `spell_data.py` read Arelith's 2DA tables from an NWN:EE
  install with Arelith's nwsync data. They write `data/classes.json`, `feats.json`, `skills.json`,
  `race_feats.json`, `base_items.json` and `spells.json`. They only read, and must never run while NWN is running. You don't
  need them unless the game files change: the JSON is committed.
- `tools/spells_known.py` writes how many spells each class knows (`known` in `data/spells.json`) from the saved wiki
  pages; it needs no game files.
- After an Arelith update, `py -B tools/arelith_snapshot.py` saves a snapshot of Arelith's game files in `Arelith snapshots/` and
  writes what changed since the last one, announced or not. NWN must have joined Arelith once (to download the update) and be
  closed again. The snapshots stay on this PC: they're Arelith's and BioWare's files, so never put them on GitHub.
- Wiki data (`data/wiki/`) was read from wiki.nwnarelith.com.
- Recipes come from Arelith Buddy's crafting data (`tools/recipe_data.py`).

## House rules

1. **The PGCC is the truth.** When the wiki, the game files and a real character disagree, the real character
   wins. Say where each rule comes from in a comment, for example `# wiki Cleric page` or
   `# PGCC test 2026-12-09: Rogue 25 had +5 Spot`. Don't guess at numbers. If something can't be checked,
   say so in the UI ("not covered yet") and in the code.
2. **Tests pass before every commit.** Add a test for every rule you fix or add (`check("what", got, want)`).
3. **Standard library only**, and it must run on **Python 3.10 and newer**. No f-strings that reuse their own
   quote character inside (that's 3.12+ only): `f"{x['a']}"` is fine, `f"{x["a"]}"` is not.
4. **Never touch the user's own files:** `build_buddy_settings.json` and the `Builds/` folder. Test with
   scratch copies in a temporary folder.
5. **Write UI text for players, not programmers:** short, plain, and in Arelith's own words for things.
6. **Free feats count:** a rule that asks "does the character have feat X?" must use `owned_at()` /
   `granted_at()`, not only the feats picked in level slots. Races and classes grant feats too.
7. **Buffs that read buffed scores** (Bard Song from Perform, Divine Might from Cha...) go in
   `buffs.READS_BUFFED`.

## Releases

1. Bump `VERSION` in `build_buddy.py`.
2. Run `python test_rules.py`: it must show 0 failed.
3. Update `Build Buddy - How to use.txt`: the version and "What's new", keeping the last 2 or 3 versions. Run
   `py -B tools/make_guide_pdf.py` to rebuild the PDF (it needs Microsoft Edge).
4. Commit as "Alpha X.Y.Z" and run `py tools/make_release.py`. Add new files to its `FILES` list first.
5. Unzip the release into an empty folder and run it from there (`python -I -B`) before sharing it.
