"""Makes the download from Version 1 in root/: make.py   Writes artifacts/launch/package/GTA-Project-1.1/ and the zip beside it.

Needs the test copy of the original (test_copy.py) and match.exe (match.c). It only reads root/.
Every file of ours is written as pieces: our own bytes, and places in the player's own files to copy the rest from. So no byte run
that stands in the original is passed on, except very short ones (match.c says which).
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import Struct, pack, unpack_from
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
import json
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
WORK, HERE = ROOT/"artifacts/launch/package", Path(__file__).resolve().parent
GAME, BASE, NAME = ROOT/"root", WORK/"testgame", "GTA-Project-1.1"
# Names and a logo inside other people's programs: the map does not need them
LEFT_OUT = {"gta_sa.exe", "gta_pe.exe", "PECore.asi", "CLEO/rich_presence.cs"}
COPY, STEP = Struct("<QIQQ"), Struct("<IHQI")  # as match.c writes them; own bytes before it, source, place, length
STAMP = (2027, 1, 1, 0, 0, 0)


def entry(name):
    from zipfile import ZipInfo
    info = ZipInfo(name, STAMP)
    info.compress_type = ZIP_DEFLATED
    return info


def main():
    ours = json.loads((ROOT/"config/v1_files.json").read_text("utf-8"))
    original = json.loads((ROOT/"config/original_files.json").read_text("utf-8"))
    wanted = sorted(n for n, r in ours.items() if r and n not in LEFT_OUT and not n.startswith("pe_originals/") and not n.endswith(("_journal.json", ".off")))
    gone = sorted(n for n, r in ours.items() if not r)
    names = sorted(original)
    (WORK/"originals.txt").write_text("\n".join((BASE/n).as_posix() for n in names), "utf-8", newline="\n")
    (WORK/"targets.txt").write_text("\n".join((GAME/n).as_posix() for n in wanted), "utf-8", newline="\n")
    print(subprocess.run([WORK/"match.exe", WORK/"originals.txt", WORK/"targets.txt", WORK/"all.ops", "8"], check=True, capture_output=True, text=True).stdout.strip(), flush=True)
    ops, at, plans = (WORK/"all.ops").read_bytes(), 0, []
    for _ in wanted:
        count = unpack_from("<I", ops, at)[0]
        plans.append([COPY.unpack_from(ops, at+4+k*COPY.size) for k in range(count)])
        at += 4+count*COPY.size
    used = sorted({s for plan in plans for _, s, _, _ in plan})
    place = {s: k for k, s in enumerate(used)}

    out = WORK/NAME
    if out.exists():
        shutil.rmtree(out)
    (out/"program").mkdir(parents=True)

    def pieces(k):
        data, own, steps, end = (GAME/wanted[k]).read_bytes(), [], [], 0
        for start, source, there, length in plans[k]:
            own.append(data[end:start])
            steps.append(STEP.pack(start-end, place[source], there, length))
            end = start+length
        own.append(data[end:])
        return k, b"".join(steps)+STEP.pack(len(data)-end, 0, 0, 0), b"".join(own)

    table = []
    with ZipFile(out/"program/data.zip", "w", ZIP_DEFLATED, compresslevel=6) as z, ThreadPoolExecutor(3) as pool:
        for first in range(0, len(wanted), 24):  # a few at a time, for the memory
            for k, steps, own in pool.map(pieces, range(first, min(first+24, len(wanted)))):
                z.writestr(entry(f"{k}.steps"), steps)
                z.writestr(entry(f"{k}.own"), own)
                table.append([wanted[k], *ours[wanted[k]], *original.get(wanted[k], ["-", "-"]), len(own), len(plans[k])])
    lines = ["\t".join(["file", *map(str, r[:5])]) for r in table]+["\t".join(["remove", n, "0", "-", *map(str, original[n])]) for n in gone]
    lines += ["\t".join(["source", names[s], *map(str, original[names[s]]), "-", "-"]) for s in used]
    (out/"program/files.txt").write_text("\n".join(lines)+"\n", "utf-8", newline="\n")
    for f in sorted((HERE/"files").iterdir()):
        target = out/f.name if f.suffix in (".cmd", ".txt") else out/"program"/f.name
        target.write_bytes(f.read_text("utf-8").replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8-sig" if f.suffix == ".ps1" else "utf-8"))
    (WORK/"table.json").write_text(json.dumps(table), "utf-8")
    final = WORK/f"{NAME}.zip"
    with ZipFile(final, "w", ZIP_STORED) as z:
        for f in sorted(p for p in out.rglob("*") if p.is_file()):
            info = entry(f"{NAME}/{f.relative_to(out).as_posix()}")
            if f.suffix == ".zip":
                info.compress_type = ZIP_STORED
            z.writestr(info, f.read_bytes())
    print(len(wanted), "files,", len(gone), "taken out,", len(used), "original files to copy from;", round(final.stat().st_size/1e6, 1), "MB")


if __name__ == "__main__":
    main()
