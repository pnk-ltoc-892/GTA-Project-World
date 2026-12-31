"""City people and cars in the new towns: pe_zones.py plan <region> | install | restore

The game picks walkers and cars by the kind of the zone one stands in ("business", "average homes"). The main script sets that kind, and
our towns lie in zones it never sets. "plan" looks at the houses of a city and gives every standing zone the kind of most of its blocks;
what no zone covers is named. "install" writes one small CLEO script that sets the kinds of all installed regions whenever a game
starts. No zone is added and no file of the original changes, so saved games stay as they are, and the place names that
show today go on showing.
Writes analysis/regions/<region>/zones.json; the script is CLEO/PE_zones.cs.
"""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
from pe_where import game as game_folder
GAME, SCRIPT, REGIONS = game_folder(ROOT), "CLEO/PE_zones.cs", ROOT/"analysis/regions"
KIND, RACE, WAIT, END = 0x0767, 0x0874, 0x0001, 0x0A93


def script(rows):
    """The compiled script. rows: {zone: (kind number, race or None)}."""
    two = lambda n: n.to_bytes(2, "little")
    out = two(WAIT)+b"\x04\x00"
    for zone, (kind, race) in sorted(rows.items()):
        name = zone.encode("ascii")
        if not 0 < len(name) < 8:
            raise ValueError(f"A zone's name has 1 to 7 letters: {zone}")
        name = name.ljust(8, b"\0")
        out += two(KIND)+b"\x09"+name+b"\x04"+bytes([kind])
        if race is not None:
            out += two(RACE)+b"\x09"+name+b"\x04"+bytes([race])
    return out+two(END)


def chosen(blocks, set_already=()):
    """{zone: (kind number, race)} by the land of its blocks. blocks: [(zone or None, land, kind number, race)]."""
    votes = defaultdict(Counter)
    for zone, land, kind, race in blocks:
        if zone and zone not in set_already:
            votes[zone][kind, race] += land
    return {z: v.most_common(1)[0][0] for z, v in votes.items()}


def plan(region):
    from pe_open_blocks import size
    from people import script as main_script, zone_at
    from pe_settings import settings
    city = json.loads((REGIONS/f"{region}-city/city.json").read_text("utf-8"))
    paper = defaultdict(list)  # one area can lie in several places, each with a code of its own
    for z in json.loads(gzip.decompress((ROOT/f"data/region-plans/{region}.json.gz").read_bytes()))["zones"]:
        paper[z["area"]].append(z)
    names = {a["name"]: a for a in settings(ROOT, "region_builds")[region+"-city"]["areas"]}
    filled, blocks, covered = {l["plot"] for l in city["lots"]} | {int(n) for n in city.get("grounds", {})}, [], defaultdict(set)
    for n in sorted(filled):
        ring, area = [tuple(p[:2]) for p in city["plots"][n]], paper.get(city["kinds"][n].removeprefix("open land by "))
        if not area or city["kinds"][n] not in names:
            continue
        zone = zone_at(sum(p[0] for p in ring)/len(ring), sum(p[1] for p in ring)/len(ring))
        blocks.append((zone, size(ring), area[0]["number"], area[0]["race"]))
        for z in area:
            covered[z["code"]].add(zone)
    done = {z for z, v in main_script().items() if v.get("kind") is not None}
    kinds = chosen(blocks, done)
    out = dict(kinds=kinds, codes={c: sorted(z for z in v if z) for c, v in covered.items() if v-{None}}, bare=sorted(c for c, v in covered.items() if v == {None}), empty=sorted(z["code"] for a in paper.values() for z in a if z["code"] not in covered))
    (REGIONS/region/"zones.json").write_text(json.dumps(out), "utf-8")
    print(f"{len(blocks)} blocks in {len({b[0] for b in blocks if b[0]})} standing zones: {len(kinds)} get their kind, {len({b[0] for b in blocks} & done)} have one;",
          f"{sum(b[0] is None for b in blocks)} blocks in no zone; {len(out['empty'])} planned areas without a block")
    return 0


def main(action):
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    from pe_baseline_verify import update_working_copy_baseline
    target, rows = GAME/SCRIPT, {}
    for file in sorted(REGIONS.glob("*/zones.json")):
        if (REGIONS/f"{file.parent.name}-city/installed.json").exists() or file.parent.name in sys.argv[2:]:
            rows |= json.loads(file.read_text("utf-8"))["kinds"]
    if action == "restore":
        target.unlink(missing_ok=True)
    else:
        temporary = target.with_suffix(".new")
        temporary.write_bytes(script(rows))
        os.replace(temporary, target)
    active = json.loads((ROOT/"analysis/active_construction_receipt.json").read_text())["manifest_sha256"]
    update_working_copy_baseline(ROOT, GAME, active, [SCRIPT])
    print(action, len(rows), "zones with a kind of ours")
    return 0


if __name__ == "__main__":
    raise SystemExit(plan(sys.argv[2]) if sys.argv[1] == "plan" else main(sys.argv[1]))
