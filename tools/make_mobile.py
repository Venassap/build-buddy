"""Build the phone version's web page: py tools\\make_mobile.py
Puts mobile/, the rules (the desktop version's own Python files) and the data in mobile_site/, ready for any static
host. To try it on this PC: py tools\\make_mobile.py --serve, then open http://localhost:8765.
--publish puts it online: the gh-pages branch, which GitHub shows at https://venassap.github.io/build-buddy/."""
import functools
import hashlib
import http.server
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_release import FILES

SRC, OUT = os.path.join(ROOT, "mobile"), os.path.join(ROOT, "mobile_site")
PYODIDE_VERSION = "314.0.8"
PYODIDE_HOST = "https://cdn.jsdelivr.net"
PYODIDE = f"{PYODIDE_HOST}/pyodide/v{PYODIDE_VERSION}/full/"
# the desktop's windows stay out
WINDOWS = {"build_buddy.py", "dialogs.py", "bb_style.py", "screens.py", "shortcuts.py"}
PAGES = ("index.html", "app.js", "worker.js", "sw.js", "style.css", "manifest.webmanifest")
PORT = 8765


def rules():
    """[(name in the zip, path)]: what phone.py needs."""
    keep = [f for f in FILES if f not in WINDOWS and f.endswith((".py", ".json"))]
    return [(f, os.path.join(ROOT, f)) for f in keep] + [("phone.py", os.path.join(SRC, "phone.py"))]


def phone_themes():
    """themes.py as the page's colour variables (style.css), for app.js."""
    import json
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import themes
    names = {"BG": "--bg", "PANEL": "--panel", "TEXT": "--text", "DIM": "--dim", "HOVER_BG": "--edge",
             "SELECTED_BG": "--on", "ERROR": "--error", "WARN": "--warn", "OK": "--ok", "INFO": "--info",
             "ACCENT": "--accent", "ON_ACCENT": "--on-accent"}
    return json.dumps({n: {"about": t["about"], "light": t["LIGHT"], "vars": {**{v: t[k] for k, v in names.items()},
                           **dict(zip(("--line-a", "--line-b"), themes.LINES[t["LIGHT"]]))}}
                       for n, t in themes.THEMES.items()}, separators=(",", ":"))


def build():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    files = rules()
    # the version is a fingerprint of everything in it: phones fetch again only when something changed
    mark = hashlib.sha256(PYODIDE_VERSION.encode())
    for path in [p for _, p in files] + [os.path.join(SRC, f) for f in PAGES]:
        with open(path, "rb") as f:
            mark.update(f.read().replace(b"\r\n", b"\n"))
    version = mark.hexdigest()[:12]
    with zipfile.ZipFile(os.path.join(OUT, "rules.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, path in files:
            z.write(path, name)
    words = {"THEMES": phone_themes(), "VERSION": version, "PYODIDE": PYODIDE, "PYODIDE_HOST": PYODIDE_HOST, "PYODIDE_VERSION": PYODIDE_VERSION}
    for f in PAGES:
        with open(os.path.join(SRC, f), encoding="utf-8") as src:
            text = re.sub(r"@([A-Z_]+)@", lambda m: words[m.group(1)], src.read())
        with open(os.path.join(OUT, f), "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
    for size in (192, 512):
        shutil.copy(os.path.join(SRC, f"icon-{size}.png"), OUT)
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(OUT, version, total // 1024, "KB")


def publish():
    """Commit mobile_site/ to the gh-pages branch and push it, without touching the branch or files you work on."""
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    index = os.path.join(ROOT, ".git", "pages-index")

    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, env={**os.environ, "GIT_INDEX_FILE": index}, check=True,
                              stdout=subprocess.PIPE, text=True).stdout.strip()

    try:
        git("fetch", "-q", "origin", "gh-pages")
        git("--work-tree", OUT, "add", "-A", "-f", ".")
        made = git("commit-tree", git("write-tree"), "-p", git("rev-parse", "FETCH_HEAD"),
                   "-m", "Phone version, from " + git("rev-parse", "--short", "HEAD"))
        git("push", "-q", "origin", made + ":refs/heads/gh-pages")
    finally:
        if os.path.exists(index):
            os.remove(index)
    print("published", made[:7])


if __name__ == "__main__":
    build()
    if "--publish" in sys.argv:
        publish()
    if "--serve" in sys.argv:
        http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(
            http.server.SimpleHTTPRequestHandler, directory=OUT)).serve_forever()
