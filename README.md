# Build Buddy

**An offline character build planner for [Arelith](https://nwnarelith.com/), the Neverwinter Nights: Enhanced
Edition server.**

You plan a character level by level, like in a builder's spreadsheet. The difference is that Build Buddy knows
the rules: it checks every class, feat, skill and ability pick as you make it, and works out HP, attack, damage,
AC, saves and skills with your gear and buffs. Its numbers are checked against real characters made in the PGCC.

> **Made with AI: [Claude Code](https://claude.com/claude-code) wrote all of the code.** It didn't just help with the coding,
> it did all of it. Venassap runs the project: deciding what Build Buddy should do, and testing it against real
> characters in the PGCC.

**[▶ Open it in your browser](https://venassap.github.io/build-buddy/)**: nothing to install, on a computer or a phone. Or
[download the desktop version](../../releases/latest) for Windows.

![Build Buddy's main window](docs/screenshots/main.png)

## What it does

- **Checks every pick as you make it:** classes, prestige requirements, feats, skills, abilities, races,
  Paths, Oaths and bloodlines. Anything the PGCC would refuse is flagged, with the reason why.
- **Simple or Full:** new players get a tidy window with a "Next" line that says what to do next and takes them there.
  One click shows everything.
- **Helps you pick feats:** under headings, with what each one does in plain words.
- **Does the maths:** HP, AB, AC, saves, skills, damage and critical range, naked, geared and buffed.
- **Gear:** paste in an item's properties or pick from crafting recipes. Enchant with runes and essences, and
  get a shopping list of everything to craft, buy and enchant.
- **Buffs:** spells, Bard Songs, Divine Might, potions and more, stacking the way the game does.
- **Spells:** what your classes can cast, slots a day, and the spells you'll learn.
- **"What could raise this?"** Set goals such as AB 50 and AC 60, and it looks for legal changes that get you there.
- **Compare** two builds or two gear sets: where each difference comes from, and a graph of their damage against every AC.
- **Animal companions and Druid shapes**, with the numbers they really have in the game.
- **Imports builds** from the Build Compendiums (both are built in), or from any spreadsheet laid out like them.
- **Share** a build as a file, a spreadsheet, a short text for Discord or (in the browser version) a link.
- **Checked against real PGCC characters:** Wizards, Fighters, Clerics, Bards, Rogues, Rangers, Blackguards,
  Monks and more match, naked, geared and buffed.

| Numbers | Gear | Enchanter |
|---|---|---|
| ![Numbers tab](docs/screenshots/numbers.png) | ![Gear tab](docs/screenshots/gear.png) | ![Enchanter](docs/screenshots/enchanter.png) |

## Use it

**In your browser:** open **[venassap.github.io/build-buddy](https://venassap.github.io/build-buddy/)**. The first visit takes
a little longer; after that it also works offline. Builds are saved in that browser, on that device only, and clearing
the browser's data deletes them, so save the ones you care about as a file (click the build's name, then *Share this
build*). The desktop version opens the same files. The browser version is still a test version.

**On your PC:** get the latest zip from the [Releases](../../releases) page. It includes a picture guide
(`Build Buddy - How to use.pdf`) and install steps (`Build Buddy - How to use.txt`). In short:

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). Nothing else is needed.
2. Unzip, then double-click `build_buddy.py`.

**From the source:** clone this repository and run `python build_buddy.py`. It uses only Python's standard
library (Tkinter for the window).

Build Buddy is a planning aid, not an official Arelith tool. **The PGCC is the final word on what's legal.**

## Found something wrong?

[Open an issue](../../issues) here on GitHub (it needs a free account), with:

- your build (the `.json` file from the `Builds` folder, or *Share this build* in the browser version),
- what Build Buddy says and what the PGCC or the game says, ideally with a screenshot of the character sheet,
- for an item that isn't read right, its properties text.

## For programmers (and AI helpers)

Start with **[AGENTS.md](AGENTS.md)**: how the code is laid out, how to run the tests, and the house rules. It's
written for people and for AI coding assistants (Claude Code, Copilot, Cursor and so on).

- The rules engine (`rules.py`, `bb_numbers.py`, `gear.py`, `buffs.py`...) has no window code, so you can
  use it from your own scripts, a Discord bot or a website.
- `python test_rules.py` runs the test suite (over 1,400 checks, many taken from real PGCC characters).
- `py tools/make_bot_kit.py` makes a ready-to-use kit for a Discord build bot: the engine, the data, a build
  checker, the Compendium turned into build files, and a README.

## Where the rules come from

- **Arelith's game files** (its 2DA tables), read by the scripts in `tools/` into `data/*.json`.
- **The [Arelith wiki](https://wiki.nwnarelith.com/)** and its editors: class pages, races, deities, weapons
  and crafting recipes.
- **The Arelith Discord Build Compendium, the Build Compendium Revamped** and the builders who wrote their builds.
- **Real characters made in the PGCC**, by the players who tested them.

Arelith's game data and the wiki's content belong to their owners. They're included so that Build Buddy can
work offline.

## Licence

Build Buddy is free software under the **[GNU General Public License v3](LICENSE)**. You can use, copy, change
and share it, including your own versions. If you share a changed version, it must be open source under the
same licence too.
