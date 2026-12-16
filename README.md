# Build Buddy

**An offline character build planner for [Arelith](https://nwnarelith.com/), the Neverwinter Nights: Enhanced
Edition server.**

You plan a character level by level, like in a builder's spreadsheet. The difference is that Build Buddy knows
the rules: it checks every class, feat, skill and ability pick as you make it, and works out HP, attack, damage,
AC, saves and skills with your gear and buffs. Its numbers are checked against real characters made in the PGCC.

![Build Buddy's main window](docs/screenshots/main.png)

## What it does

- **Checks every pick as you make it:** classes, prestige requirements, feats, skills, abilities, races,
  Paths, Oaths and bloodlines. Anything the PGCC would refuse is flagged, with the reason why.
- **Does the maths:** HP, AB, AC, saves, skills, damage and critical range, naked, geared and buffed.
- **Gear:** paste in an item's properties or pick from crafting recipes. Enchant with runes and essences, and
  get a shopping list of everything to craft, buy and enchant.
- **Buffs:** spells, Bard Songs, Divine Might, potions and more, stacking the way the game does.
- **Imports builds** from the Discord Build Compendium, or from any spreadsheet laid out like its builds.
- **Checked against real PGCC characters:** Wizards, Fighters, Clerics, Bards, Rogues, Rangers, Blackguards,
  Monks and more match, naked, geared and buffed.

| Numbers | Gear | Enchanter |
|---|---|---|
| ![Numbers tab](docs/screenshots/numbers.png) | ![Gear tab](docs/screenshots/gear.png) | ![Enchanter](docs/screenshots/enchanter.png) |

## Download and run

**Players:** get the latest zip from the [Releases](../../releases) page. It includes a picture guide
(`Build Buddy - How to use.pdf`) and install steps (`Build Buddy - How to use.txt`). In short:

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). Nothing else is needed.
2. Unzip, then double-click `build_buddy.py`.

**From the source:** clone this repository and run `python build_buddy.py`. It uses only Python's standard
library (Tkinter for the window).

Build Buddy is a planning aid, not an official Arelith tool. **The PGCC is the final word on what's legal.**

## Found something wrong?

[Open an issue](../../issues) with:

- your build (the `.json` file from the `Builds` folder),
- what Build Buddy says and what the PGCC or the game says, ideally with a screenshot of the character sheet,
- for an item that isn't read right, its properties text.

## For programmers (and AI helpers)

Start with **[AGENTS.md](AGENTS.md)**: how the code is laid out, how to run the tests, and the house rules. It's
written for people and for AI coding assistants (Claude Code, Copilot, Cursor and so on).

- The rules engine (`rules.py`, `bb_numbers.py`, `gear.py`, `buffs.py`...) has no window code, so you can
  use it from your own scripts, a Discord bot or a website.
- `python test_rules.py` runs the test suite (850+ checks, many taken from real PGCC characters).
- `py tools/make_bot_kit.py` makes a ready-to-use kit for a Discord build bot: the engine, the data, a build
  checker, the Compendium turned into build files, and a README.

## Where the rules come from

- **Arelith's game files** (its 2DA tables), read by the scripts in `tools/` into `data/*.json`.
- **The [Arelith wiki](https://wiki.nwnarelith.com/)** and its editors: class pages, races, deities, weapons
  and crafting recipes.
- **The Arelith Discord Build Compendium** and the builders who wrote its builds.
- **Real characters made in the PGCC**, by the players who tested them.

Arelith's game data and the wiki's content belong to their owners. They're included so that Build Buddy can
work offline.

## Licence

Build Buddy is free software under the **[GNU General Public License v3](LICENSE)**. You can use, copy, change
and share it, including your own versions. If you share a changed version, it must be open source under the
same licence too.
