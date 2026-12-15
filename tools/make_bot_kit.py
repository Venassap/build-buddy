"""Build "Build Buddy Bot Kit.zip": the rules engine and game data without the window, for a Discord bot.

    py tools\\make_bot_kit.py

Engine files and data come from make_release.FILES (so the kit stays in step with releases); the kit's own
scripts and README are in tools/bot_kit.
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_release  # noqa: E402

WINDOW_ONLY = {"build_buddy.py", "dialogs.py", "bb_style.py", "shortcuts.py", "screens.py"}
ENGINE = [f for f in make_release.FILES
          if (f.endswith(".py") and f not in WINDOW_ONLY) or f.startswith("data/")]
KIT = ["README.md", "check_build.py", "compendium_to_json.py"]


def main():
    src = open(os.path.join(ROOT, "build_buddy.py"), encoding="utf-8").read()
    version = re.search(r'^VERSION = "(.+?)"', src, re.M).group(1)
    out = os.path.join(ROOT, "Build Buddy Bot Kit.zip")
    top = "Build Buddy Bot Kit/"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in KIT:
            text = open(os.path.join(ROOT, "tools", "bot_kit", f), encoding="utf-8").read()
            z.writestr(top + f, text.replace("{VERSION}", version).encode("utf-8"))
        for f in ENGINE:
            path = os.path.join(ROOT, f)
            if not os.path.exists(path):
                sys.exit(f"missing: {f}")
            z.write(path, top + "engine/" + f)
        z.writestr(top + "builds/README.txt",
                   "Run  python compendium_to_json.py  to fill this folder with the Compendium's builds.\n")
    print(out, os.path.getsize(out) // 1024, "KB,", len(KIT) + len(ENGINE) + 1, "files")


if __name__ == "__main__":
    main()
