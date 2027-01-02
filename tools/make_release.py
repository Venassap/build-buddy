"""Build the release zip: py tools\\make_release.py
Only what Build Buddy needs to run (no tests, tools, screenshots or the user's own settings and builds)."""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["build_buddy.py", "rules.py", "bb_numbers.py", "gear.py", "buffs.py", "casting.py", "songs.py", "cavalier.py", "shapes.py", "companions.py", "enchant.py", "assembly.py", "importer.py", "shortcuts.py", "screens.py", "shopping.py", "levelguide.py", "sharetext.py", "compare.py", "damage.py", "debuffs.py", "sheetexport.py", "xlsxwrite.py", "classlines.py", "goals.py", "feathelp.py", "spells.py", "essences.py", "dialogs.py", "bb_style.py", "themes.py", "classcolours.py", "compendiums.py",
         "build_buddy_logo.png", "build_buddy.ico", "LICENSE",
         "Build Buddy - How to use.txt", "Build Buddy - How to use.pdf",
         "data/classes.json", "data/feats.json", "data/base_items.json", "data/skills.json", "data/race_feats.json", "data/recipes.json", "data/spells.json", "data/companions.json",
         "data/wiki/gifts.json", "data/wiki/auto_granted.json", "data/wiki/arelith_deities.json",
         "data/wiki/deity_rules.json", "data/wiki/race_rules.json", "data/wiki/race_templates.json", "data/wiki/race_traits.json", "data/wiki/domains.json", "data/wiki/weapons.json", "data/wiki/dweomercraft.json", "data/wiki/assembly_template.json",
         "data/builds/arelith_build_compendium.json", "data/builds/top_rated_compendium.json",
         "data/builds/top_rated_notes.json"]


def main():
    src = open(os.path.join(ROOT, "build_buddy.py"), encoding="utf-8").read()
    version = re.search(r'^VERSION = "(.+?)"', src, re.M).group(1)
    out = os.path.join(ROOT, f"Build Buddy {version}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            path = os.path.join(ROOT, f)
            if not os.path.exists(path):
                sys.exit(f"missing: {f}")
            arc = "Build Buddy/" + f
            if f.endswith(".txt"):                  # Windows line endings for Notepad
                text = open(path, encoding="utf-8").read().replace("\r\n", "\n").replace("\n", "\r\n")
                z.writestr(arc, text.encode("utf-8"))
            else:
                z.write(path, arc)
    print(out, os.path.getsize(out) // 1024, "KB,", len(FILES), "files")


if __name__ == "__main__":
    main()
