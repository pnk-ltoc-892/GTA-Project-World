"""The older releases in a small store: pe_history.py add <folder> ... | check | list [prefix] | restore <prefix> | tidy

Every install left the whole world as a new package of up to 0.8 GB, nearly the same as the one before. pe_patch.py still needs
these packages: it compares a region with the states before and after it was built. analysis/history keeps them without repeats, model by
model, and need(path) puts one back at its old place when a tool asks for it.

add      stores all files of these folders. It never deletes anything; run check before removing a folder by hand.
check    unpacks every stored file in memory and compares it with its SHA-256.
restore  writes all files whose path starts with the prefix back to their places. A file that is there already must be equal.
tidy     removes the files that need() or restore wrote, if they are still equal to the store.
Paths are named from the project folder, so the store works in any place.
"""
from compression import zstd
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from struct import iter_unpack, unpack_from
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
STORE = "analysis/history"
BLOCK = 16 << 20  # pieces are packed together in blocks of this size
PART = 400 << 20  # and blocks into files of about this size


def digest(data):
    return sha256(data).hexdigest()


def named(path, root):
    """A file's name in the store. as_posix() alone is not enough: MSYS2's Python can keep a backslash in it."""
    return path.relative_to(root).as_posix().replace("\\", "/")


def pieces(raw):
    """A file in pieces that repeat between releases: the members of an archive one by one, any other file whole."""
    if raw[:4] != b"VER2" or len(raw) < 8:
        return [raw]
    count = unpack_from("<I", raw, 4)[0]
    if 8+32*count > len(raw):
        return [raw]
    cuts = {0, len(raw)}
    for start, long, short, _ in iter_unpack("<IHH24s", raw[8:8+32*count]):
        cuts |= {start*2048, (start+(long or short))*2048}
    cuts = sorted(c for c in cuts if c <= len(raw))
    return [raw[a:b] for a, b in zip(cuts, cuts[1:])]


class Store:
    """paths: {path: sha of the file}; files: {sha: [numbers of its pieces]}; pieces: [[block, start, size]]; blocks: [[part, start, size]]"""

    def __init__(self, root=ROOT):
        self.root, self.folder, self.blocks_read = Path(root), Path(root)/STORE, {}
        index = self.folder/"index.json.zst"
        empty = dict(paths={}, files={}, pieces=[], blocks=[], restored=[])
        self.data = json.loads(zstd.decompress(index.read_bytes())) if index.is_file() else empty

    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        new = self.folder/"index.json.new"
        new.write_bytes(zstd.compress(json.dumps(self.data, separators=(",", ":")).encode(), 10))
        new.replace(self.folder/"index.json.zst")

    def block(self, n):
        if n not in self.blocks_read:
            if len(self.blocks_read) > 24:
                self.blocks_read.pop(next(iter(self.blocks_read)))
            part, start, size = self.data["blocks"][n]
            with (self.folder/f"part{part:03}.bin").open("rb") as f:
                f.seek(start)
                self.blocks_read[n] = zstd.decompress(f.read(size))
        return self.blocks_read[n]

    def file(self, sha):
        out = b"".join(self.block(b)[s:s+n] for b, s, n in (self.data["pieces"][i] for i in self.data["files"][sha]))
        if digest(out) != sha:
            raise ValueError(f"The store is damaged: {sha[:12]}")
        return out

    def add(self, paths, workers=8):
        """Stores files; returns how many and their bytes."""
        d = self.data
        self.folder.mkdir(parents=True, exist_ok=True)
        known, waiting, held, total = {}, [], 0, 0
        part = max((b[0] for b in d["blocks"]), default=-1)+1
        out, seen = None, self.folder/"pieces.bin"
        if seen.is_file():
            raw = seen.read_bytes()
            known = {raw[i:i+20]: n for n, i in enumerate(range(0, len(raw), 20))}
        names, position = [], 0
        def read(path):
            raw = path.read_bytes()
            sha = digest(raw)
            fresh = None if sha in d["files"] else [(sha256(p).digest()[:20], p) for p in pieces(raw)]
            return path, sha, len(raw), fresh
        def flush(pool):
            nonlocal waiting, held, part, out, position
            groups, group, size = [], [], 0
            for p in waiting:
                group.append(p); size += len(p)
                if size >= BLOCK:
                    groups.append(group); group, size = [], 0
            if group:
                groups.append(group)
            for group, packed in zip(groups, pool.map(lambda g: zstd.compress(b"".join(g), 9), groups)):
                if out is None or position > PART:
                    if out:
                        out.close(); part += 1
                    out, position = (self.folder/f"part{part:03}.bin").open("wb"), 0
                out.write(packed)
                start = 0
                for p in group:
                    d["pieces"].append([len(d["blocks"]), start, len(p)]); start += len(p)
                d["blocks"].append([part, position, len(packed)]); position += len(packed)
            waiting, held = [], 0
        with ThreadPoolExecutor(workers) as pool:
            paths = sorted(paths)
            for k in range(0, len(paths), 48):  # a few files at a time, so memory stays small
                for path, sha, size, fresh in pool.map(read, paths[k:k+48]):
                    total += size
                    d["paths"][named(path, self.root)] = sha
                    if sha in d["files"]:
                        continue
                    row = []
                    for name, p in fresh:
                        if name not in known:
                            known[name] = len(known)
                            names.append(name); waiting.append(p); held += len(p)
                        row.append(known[name])
                    d["files"][sha] = row
                if held > 8*BLOCK:
                    flush(pool)
            flush(pool)
        if out:
            out.close()
        with seen.open("ab") as f:
            f.write(b"".join(names))
        self.save()
        return len(paths), total

    def check(self, workers=6):
        """Compares every distinct file with its SHA-256; returns how many."""
        order = sorted(self.data["files"], key=lambda s: self.data["files"][s][:1])
        def some(shas):
            own = Store.__new__(Store)
            own.root, own.folder, own.data, own.blocks_read = self.root, self.folder, self.data, {}
            return sum(1 for s in shas if own.file(s) is not None)
        step = max(1, len(order)//workers+1)
        with ThreadPoolExecutor(workers) as pool:
            return sum(pool.map(some, [order[i:i+step] for i in range(0, len(order), step)]))

    def restore(self, prefix):
        """Writes the files under a path back; returns how many were missing."""
        prefix, wrote = prefix.rstrip("/"), 0
        for path, sha in self.data["paths"].items():
            if path != prefix and not path.startswith(prefix+"/"):
                continue
            target = self.root/path
            if target.exists():
                if digest(target.read_bytes()) != sha:
                    raise ValueError(f"{path} is there already and differs from the store")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.file(sha))
            self.data["restored"].append(path)
            wrote += 1
        if wrote:
            self.save()
        return wrote

    def tidy(self):
        gone = 0
        for path in self.data["restored"]:
            target = self.root/path
            if target.is_file() and digest(target.read_bytes()) == self.data["paths"][path]:
                target.unlink(); gone += 1
                for folder in target.parents:
                    if folder == self.root or any(folder.iterdir()):
                        break
                    folder.rmdir()
        self.data["restored"] = []
        self.save()
        return gone


def need(path, root=ROOT):
    """A folder of an older release, put back from the store if it is gone."""
    path = Path(path)
    if not path.exists() and path.is_relative_to(root) and (Path(root)/STORE/"index.json.zst").is_file():
        Store(root).restore(named(path, root))
    return path


def package(checksum, root=ROOT):
    """The kept package with this checksum, or None."""
    end = f"trial_packages/{checksum}"
    found = next((p for p in (Path(root)/"analysis").glob(f"regions/*/release/*/cumulative/{end}")), None)
    if found or not (Path(root)/STORE/"index.json.zst").is_file():
        return found
    store = Store(root)
    name = next((p for p in store.data["paths"] if p.endswith(f"{end}/manifest.json")), None)
    return need(Path(root)/name.removesuffix("/manifest.json"), root) if name else None


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("add", "check", "list", "restore", "tidy") or (sys.argv[1] in ("add", "restore") and len(sys.argv) < 3):
        raise SystemExit(__doc__)
    store, what = Store(), sys.argv[1]
    if what == "add":
        files = [p for name in sys.argv[2:] for p in (ROOT/name).rglob("*") if p.is_file()]
        print("%d files, %d bytes stored" % store.add(files))
    elif what == "check":
        print(store.check(), "files equal their SHA-256")
    elif what == "list":
        ends = sorted({p.split("/trial_packages/")[0]+"/trial_packages/"+p.split("/trial_packages/")[1].split("/")[0] if "/trial_packages/" in p else p for p in store.data["paths"]})
        print("\n".join(e for e in ends if e.startswith(sys.argv[2] if len(sys.argv) > 2 else "")))
    elif what == "restore":
        print(store.restore(sys.argv[2]), "files put back")
    else:
        print(store.tidy(), "restored files removed again")
