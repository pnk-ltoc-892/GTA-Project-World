"""Proves what is in the finished zip: scan.py   Reads artifacts/launch/package/GTA-Project-1.1.zip, as a player gets it.

1. No file in it is a file of the original game (by SHA-256), neither packed nor unpacked.
2. Our own bytes are searched against every byte position of all original files, this time in blocks of 16 as well as 64 bytes:
   match.c is built again with that size. Repetitions, such as one colour a thousand times, are
   found too; so it prints how much the fullest piece really holds.
3. No name of a person, no folder of this computer, no mail address, no key.
"""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile
import getpass
import io
import json
import re
import subprocess
import sys
from zlib import compress

ROOT = Path(__file__).resolve().parents[2]
WORK, HERE = ROOT/"artifacts/launch/package", Path(__file__).resolve().parent
PRIVATE = re.compile(rb"[A-Za-z]:\\+Users|/Users/|[\w.]{3,}@(?:gmail|outlook|hotmail|yahoo)\.|sk-[A-Za-z0-9]{20}|ghp_[A-Za-z0-9]{20}|Desktop[\\/]Project", re.I)


def main(block):
    originals = {s for _, s in json.loads((ROOT/"config/original_files.json").read_text("utf-8")).values()}
    people = [w.encode() for w in {getpass.getuser(), *subprocess.run(["git", "config", "user.name"], capture_output=True, text=True, cwd=ROOT).stdout.split()} if len(w) > 3]
    bad, mail, folder = [], [], WORK/f"scan{block}"
    folder.mkdir(exist_ok=True)
    with ZipFile(WORK/"GTA-Project-1.1.zip") as z:
        outer = {i.filename: z.read(i) for i in z.infolist()}
    data = next(k for k in outer if k.endswith("data.zip"))
    inner = ZipFile(io.BytesIO(outer[data]))
    with (folder/"own.bin").open("wb") as own:
        for name, get in [(n, lambda n=n: outer[n]) for n in outer if n != data]+[(n, lambda n=n: inner.read(n)) for n in inner.namelist()]:
            b = get()
            if b and sha256(b).hexdigest() in originals:
                bad.append(name)
            if PRIVATE.search(b) or any(re.search(rb"(?<![A-Za-z])"+re.escape(w)+rb"(?![A-Za-z])", b, re.I) for w in people):
                mail.append(name)
            if not name.endswith(".steps"):
                own.write(b)
    print("files:", len(outer), "and", len(inner.namelist()), "inside; original files among them:", bad or "none", "; private words in:", mail or "none")
    code = (HERE/"match.c").read_text("utf-8").replace("BLOCK = 32", f"BLOCK = {block}")
    (folder/"match.c").write_text(code, "utf-8")
    subprocess.run(["gcc", "-O3", "-march=native", "-o", folder/"match.exe", folder/"match.c"], check=True)
    (folder/"own.txt").write_text((folder/"own.bin").as_posix(), "utf-8")
    print(subprocess.run([folder/"match.exe", WORK/"originals.txt", folder/"own.txt", folder/"own.ops", "6"], check=True, capture_output=True, text=True).stdout.strip())
    ops = (folder/"own.ops").read_bytes()
    most = 0
    with (folder/"own.bin").open("rb") as own:
        pieces = [unpack_from("<QIQQ", ops, 4+k*28) for k in range(unpack_from("<I", ops)[0])]
        for start, _, _, length in pieces:
            own.seek(start)
            most = max(most, len(compress(own.read(length), 9)))
    # a long piece that holds almost nothing is one colour or zero again and again
    print(f"blocks of {block}: {len(pieces)} pieces; the fullest holds {most} bytes when compressed:", "only repetitions, PASS" if most <= 64 else "LOOK AT IT")


if __name__ == "__main__":
    main(int(sys.argv[1]))
