# Build Buddy Bot Kit

Made from Build Buddy {VERSION}. This is everything Build Buddy knows about Arelith builds, with no window,
for a Discord bot or any other script. It needs Python 3.10 or newer and nothing else. It works offline.

## What's in here

| | |
|---|---|
| `check_build.py` | **Checks a build file.** It prints the rule problems ("Level 14: needs 13 Str for Cleave") and the numbers: HP, AC, saves and attacks, with gear and buffs if the build has them. Run `python check_build.py "Some Build.json"` to try it, or `import` it in a bot and call `summary()`. It also takes a spreadsheet exported from Build Buddy (.xlsx). |
| `compendium_to_json.py` | **Turns the build compendiums into build files.** It writes Build Buddy `.json` builds to `builds/`, plus `builds/index.json` with each build's list (**Top-Rated** or **Other**), class group (and `also_in`: other class sections listing the same build, which is saved once; `outdated` says why a build predates a class update, else null), race, classes, error count, a link to its Google Sheet and `builder_notes`: the builder's own notes on how to play it (Top-Rated builds; tidied up for Build Buddy, and only shown once checked, so a note the builder has rewritten since is left out until Build Buddy is updated). That's a ready-made library for `/build paladin`: show the Top-Rated ones first. `--update` fetches the Top-Rated builds again from Google Sheets. It also imports your own spreadsheets laid out like the Compendium's (`import_file()`). |
| `engine/` | **Build Buddy's rules and maths** (the same files Build Buddy uses, minus the window). |
| `engine/data/` | **The game data** as plain JSON: every class, feat, race, skill and base item, the crafting recipes, deities, domains, gifts and weapon rules. They come from Arelith's game files and the Arelith wiki. |

## The build file (.json)

This is the file Build Buddy saves and opens (File > Open, or Ctrl+O), so a bot can hand one out and people can
open it straight away.

```jsonc
{
 "format": "Build Buddy build", "version": 1,
 "name": "Paladin McSmiteFace",
 "race": 6,                                        // id in engine/data/race_feats.json (6 = Human)
 "gifts": [],
 "base_abilities": {"Str": 16, "Dex": 8, "Con": 14, "Int": 8, "Wis": 10, "Cha": 16},   // point buy, before race
 "levels": [                                       // 30 entries, level 1 first
  {"class": 6, "increase": null, "feats": {"general": 28, "race1": 106}},   // 6 = Paladin, 28 = Power Attack
  ...
  {"class": 6, "increase": "Str", "feats": {}}     // "increase" only counts on levels 4, 8, 12...
 ],
 "skills": {"Discipline": 33, "Taunt": 33},        // ranks at level 30
 "alignment": "LG", "deity": "Tyr", "domains": [], "school": null, "status": "Free",
 "gear": {"Main hand": {"name": "...", "base": "Longsword", "text": "Enhancement Bonus: +7\n..."}},
 "buffs": {"active": ["Haste", "Bull's Strength"], "cl": 30, "potions": {}},
 "spells_known": {"Sorcerer": {"1": ["Mage Armor", "Shield"]}},   // classes that learn a set number; spell level -> names
 "gear_sets": {"PvP": {"Boots": {"name": "...", "text": "..."}}},  // optional: other gear kept with the build
 "overrides": {}, "notes": ""
}
```

- **Class, race and feat ids** are numbers. Look them up in `engine/data/classes.json`, `race_feats.json` and `feats.json`,
  or let the engine do it (`DATA.feat_name(id)`, `DATA.feat_by_name["Power Attack"]["id"]`,
  `DATA.class_by_name["Paladin"]["id"]`).
- **Feat slot names:** `general` (levels 1, 3, 6, 9...), `bonus` (a class's bonus feat), `race1` (Humans' extra feat
  at level 1).
- **Gear `text`** is the item's properties, one per line, as the game words them.

## Using the engine from Python

```python
import sys; sys.path.insert(0, "engine")
import rules as R, bb_numbers as N

DATA = R.GameData()                       # load once (about a second)
build = R.Build.from_json(json_dict)      # e.g. a Discord attachment, parsed
p = R.Planner(DATA, build)
p.problems()                              # [Problem(level, kind "error"/"warning"/"info", text)]
p.owned_at(30)                            # feat ids the character has at 30, free ones included
n = N.Buffed(p, 30)                       # or N.Geared(p, 30) without buffs, N.Numbers(p, 30) naked
n.hp(), n.ac(), n.saves(), n.weapon_attack("Main hand"), n.all_skills()
```

`check_build.py` shows all of this working. It's the best place to start.

The engine can also do what Build Buddy's own windows do. Each of these gives plain text or a file, ready to post:

```python
import sharetext, compare, levelguide, sheetexport, spells

sharetext.text(p)                                  # a short summary, in Discord's formatting (under 2,000 characters
                                                   # for most builds); sharetext.PARTS lists what else it can show
mode = compare.best_mode(build, other)             # the fair way to count: with gear and buffs, gear only, or neither
compare.text(compare.rows(DATA, build, other, mode), build.name, other.name, mode)      # two builds, what differs
levelguide.as_text(p)                              # the build as steps to click through in the PGCC (long: post it as a file)
sheetexport.export(DATA, build, "build.xlsx", "my bot")    # the whole build as a spreadsheet; Build Buddy can import it
spells.spellbook(DATA, n, n)                       # what the build can cast: spells by class and level, slots a day
```

## Good to know

- **A few imported builds still show "errors".** Most Top-Rated builds import clean (sheets' slips are mended,
  and each change is listed in `import_notes`). The rest leave a choice to the player (a Ranger Spec, a Dark
  Focus), are a few skill points over, or predate a rules change (`outdated`). The older Compendium's builds have
  more. Those builds are a starting point, not a finished file.
- **The PGCC is the final word.** Build Buddy is checked against real characters, but it's still an alpha.
- **Please credit the sources:** the Arelith wiki and its editors, Arelith's game files, and the Compendium
  builders whose work the builds come from. If you plan to re-host the game data publicly, ask Arelith staff first.
- **The Compendium copy** is dated (see `"saved"` in `engine/data/builds/top_rated_compendium.json` and
  `arelith_build_compendium.json`). For new builds, add your own `.json` files to the library. For the newest
  importer and fixes, download Build Buddy from https://github.com/Venassap/build-buddy and run
  `py tools/make_bot_kit.py`.

## A prompt for your AI helper

Paste this into Claude (or another AI coding helper), with this folder open:

> I'm making a Discord bot for Arelith (a Neverwinter Nights server) builds. In this folder is the Build Buddy
> Bot Kit: a Python rules engine (`engine/`), game data as JSON (`engine/data/`), `check_build.py`, which checks
> a build file and prints its problems and numbers, and `compendium_to_json.py`, which turns the build compendiums
> (Top-Rated and Other) into build files plus `builds/index.json`. Read README.md, check_build.py and compendium_to_json.py
> first. Don't change anything in `engine/`: treat it as a library.
>
> Please build me a bot with discord.py and slash commands:
> 1. `/build <class> [race] [keyword]` searches `builds/index.json` (plus any `.json` files I add to `builds/`)
>    for builds containing that class (prestige classes too), Top-Rated ones first, and shows up to 10 as an embed: name, race, class
>    split, a link to the Compendium sheet, and a button or follow-up that sends the `.json` file, which opens
>    in Build Buddy.
> 2. `/check` takes an uploaded Build Buddy `.json`, runs `check_build.summary()` on it, and replies with
>    `check_build.as_text()` (split it if it's over Discord's 2,000 characters).
> 3. `/show` takes an uploaded Build Buddy `.json` or `.xlsx` (`check_build.load_build()` reads both) and replies with
>    `sharetext.text()`, plus a button that sends the build as a spreadsheet (`sheetexport.export()`).
> 4. `/compare` takes two uploaded builds and replies with `compare.text()`. If it's over 2,000 characters, send it as
>    a .txt file.
> 5. `/feat <name>` looks the feat up in `engine/data/feats.json` and shows its description.
>
> Load `R.GameData()` once at startup, not per command. Keep the bot token in an environment variable or a
> `.env` file that is never committed. Explain each step simply, because I'm learning as I go, and tell me
> how to run it on my PC first before putting it on a server.
