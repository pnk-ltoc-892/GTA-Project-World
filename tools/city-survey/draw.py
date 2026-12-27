"""Draw the catalogue's models in their real textures, buildings with their front towards the viewer: draw.py [part parts]

Only models whose picture is missing or out of date are drawn. Roads, ground and whole-block detail layers are left out.
"""
from math import radians
from multiprocessing import Pool
import json
import sys
import time

from city import DATA, ROOT, index, load, workers
from models import picture, textures
from sort_models import parents

DRAWN = {"building", "building with ground", "small structure", "structure", "street object", "sign", "roof part", "fence or wall", "plant", "night light"}
STAMP = DATA/"pictures.json"


def work(job):
    from common import model_faces
    m, dff, txds, turn = job
    path, off, size = index(ROOT).execute("select path,byte_offset,stored_bytes from asset where id=?", (dff,)).fetchone()
    try:
        with (ROOT/path).open("rb") as f:
            f.seek(off or 0)
            faces = model_faces(f.read(size))
        look = {}
        for t in txds:
            look.update(textures(t))
        picture(faces, look, DATA/f"models/{m}.png", None if turn is None else radians(turn))
        return m, turn
    except Exception as error:
        return m, repr(error)[:80]


def main(part=1, parts=1):
    start = time.time()
    done = json.loads(STAMP.read_text()) if STAMP.exists() else {}
    above, jobs = parents(), []
    for m, v in load("models.json").items():
        if v["type"] in DRAWN and "box" in v:
            turn = v["axis"]+90*v["front"] if v.get("front") is not None else None
            if done.get(m, "none") != turn or m not in done:
                jobs.append((m, v["dff"], [t for t in (above.get(v["dictionary"]), v["txd"]) if t], turn))
    jobs.sort(key=lambda j: j[2][-1] if j[2] else 0)  # models sharing a dictionary stay together
    jobs = jobs[:len(jobs)//(parts-part+1)]
    with Pool(workers()) as pool:
        for m, turn in pool.imap_unordered(work, jobs, chunksize=12):
            done[m] = turn
    STAMP.write_text(json.dumps(done))
    print(len(jobs), "drawn,", sum(isinstance(v, str) for v in done.values()), "failed,", round(time.time()-start), "s")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
