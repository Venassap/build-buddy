"""Read NWN:EE's own tables (base game) and Arelith's (nwsync), read-only.
Never run while NWN is running."""
import os
import re
import sqlite3
import struct
import sys

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Neverwinter Nights"
DOCS = [os.path.expanduser(r"~\OneDrive\Documents\Neverwinter Nights"),
        os.path.expanduser(r"~\Documents\Neverwinter Nights")]
T_2DA, T_TLK = 2017, 2018
CUSTOM_TLK = 16777216


# ---------------------------------------------------------------- base game: KEY + BIF
class BaseGame:
    """The base game's resources, from data\\nwn_base.key and its BIFs."""

    def __init__(self, game=GAME):
        self.game = game
        key = os.path.join(game, "data", "nwn_base.key")
        with open(key, "rb") as f:
            k = f.read()
        if k[:8] != b"KEY V1  ":
            raise ValueError("not a KEY file: " + key)
        bif_count, key_count, file_ofs, key_ofs = struct.unpack("<IIII", k[8:24])
        self.bifs = []
        for i in range(bif_count):
            size, name_ofs, name_size, drives = struct.unpack("<IIHH", k[file_ofs + 12 * i:file_ofs + 12 * i + 12])
            name = k[name_ofs:name_ofs + name_size].rstrip(b"\0").decode().replace("\\", os.sep)
            self.bifs.append(name)
        self.index = {}
        for i in range(key_count):
            e = k[key_ofs + 22 * i:key_ofs + 22 * i + 22]
            ref = e[:16].rstrip(b"\0").decode("ascii", "replace").lower()
            rtype, rid = struct.unpack("<HI", e[16:22])
            self.index[(ref, rtype)] = (rid >> 20, rid & 0xFFFFF)
        self._bif = {}

    def _open_bif(self, n):
        if n not in self._bif:
            path = os.path.join(self.game, self.bifs[n])
            if not os.path.exists(path):
                path = os.path.join(self.game, "data", os.path.basename(self.bifs[n]))
            with open(path, "rb") as f:
                data = f.read()
            var_count, fix_count, var_ofs = struct.unpack("<III", data[8:20])
            table = {}
            for i in range(var_count):
                rid, off, size, rtype = struct.unpack("<IIII", data[var_ofs + 16 * i:var_ofs + 16 * i + 16])
                table[rid & 0xFFFFF] = (off, size)
            self._bif[n] = (data, table)
        return self._bif[n]

    def get(self, ref, rtype=T_2DA):
        hit = self.index.get((ref.lower(), rtype))
        if not hit:
            return None
        data, table = self._open_bif(hit[0])
        off, size = table[hit[1]]
        return data[off:off + size]

    def tlk(self):
        with open(os.path.join(self.game, "lang", "en", "data", "dialog.tlk"), "rb") as f:
            return f.read()


# ---------------------------------------------------------------- Arelith: nwsync
def nwsync_dir():
    for d in DOCS:
        p = os.path.join(d, "nwsync")
        if os.path.exists(os.path.join(p, "nwsyncmeta.sqlite3")):
            return p
    sys.exit("Couldn't find Arelith's nwsync folder in Documents\\Neverwinter Nights.")


class Arelith:
    """Arelith's downloaded resources (nwsync), opened read-only."""

    def __init__(self, base=None):
        base = base or nwsync_dir()
        self.m = sqlite3.connect("file:" + os.path.join(base, "nwsyncmeta.sqlite3") + "?mode=ro&immutable=1", uri=True)
        self.d = sqlite3.connect("file:" + os.path.join(base, "nwsyncdata_0.sqlite3") + "?mode=ro&immutable=1", uri=True)
        # after an update the old files can still be there beside the new: use the newest Arelith list only
        r = self.m.execute("select sha1, created_at from manifests where origin_url like '%nwnarelith%' "
                           "order by created_at desc limit 1").fetchone()
        if not r:
            sys.exit("Arelith's files aren't in the nwsync folder: join the server once with NWN first.")
        self.manifest, self.manifest_time = r

    def get(self, ref, rtype=T_2DA):
        r = self.m.execute("select resref_sha1 from manifest_resrefs where manifest_sha1=? and resref=? and "
                           "restype=?", (self.manifest, ref.lower(), rtype)).fetchone()
        if not r:
            return None
        row = self.d.execute("select data from resrefs where sha1=?", (r[0],)).fetchone()
        if not row:
            return None
        blob = row[0]
        magic, ver, algo, size = struct.unpack("<4sIII", blob[:16])
        if algo == 2:
            from compression import zstd            # Python 3.14+ (only for reading the game's files)
            return zstd.decompress(blob[24:])
        return blob[16:]

    def names(self, rtype=T_2DA):
        return sorted(r[0] for r in self.m.execute(
            "select distinct resref from manifest_resrefs where manifest_sha1=? and restype=?", (self.manifest, rtype)))


# ---------------------------------------------------------------- formats
def tlk_reader(data):
    n, strofs = struct.unpack("<II", data[12:20])

    def s(i):
        if not 0 <= i < n:
            return ""
        _, _, _, _, off, size, _ = struct.unpack("<I16sIIIIf", data[20 + 40 * i:60 + 40 * i])
        return data[strofs + off:strofs + off + size].decode("cp1252", "replace")
    return s


def parse_2da(data):
    """A 2DA's rows as dicts (index in '#'); '****' becomes None."""
    if data is None:
        return None
    lines = data.decode("cp1252", "replace").splitlines()
    i = 0
    while i < len(lines) and not lines[i].strip().startswith("2DA"):
        i += 1
    i += 1
    while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith("DEFAULT")):
        i += 1
    head = lines[i].split()
    rows = []
    for line in lines[i + 1:]:
        parts = [p.strip('"') for p in re.findall(r'"[^"]*"|\S+', line)]
        if not parts:
            continue
        r = {"#": parts[0]}
        for h, v in zip(head, parts[1:]):
            r[h] = None if v == "****" else v
        for h in head[len(parts) - 1:]:
            r[h] = None
        rows.append(r)
    return rows


class Texts:
    """strref -> text: the base game's dialog.tlk, or Arelith's own TLK above 16777216."""

    def __init__(self, base_game, arelith):
        self.base = tlk_reader(base_game.tlk())
        custom = arelith.get("arelith", T_TLK) if arelith else None
        self.custom = tlk_reader(custom) if custom else (lambda i: "")

    def __call__(self, ref):
        if ref in (None, "", "****"):
            return ""
        try:
            v = int(ref)
        except ValueError:
            return ""
        return self.custom(v - CUSTOM_TLK) if v >= CUSTOM_TLK else self.base(v)
