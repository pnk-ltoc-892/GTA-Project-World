"""Put our pause map into the game, or take it out again.

pe_map_install.py [dry-run | install]      the atlas map (pe_atlas_map.py): only what stands in the game, no marks
pe_map_install.py back                     the map that was in the game before the atlas map first came in
pe_map_install.py restore                  the original's map
pe_map_install.py [dry-run | install] --working [--plain] [--no-regions]
    the working map of the map viewer (pe_latest_map.py), to find places while building
    --plain        without the pink marks of what is still to build
    --no-regions   without the marks that tell which regions are ready to test (pe_test_marks.py)

The game holds the map three times: radar.img (close up, and the map on the screen while driving), ProperRadarSA.txd (each image
small, shown until the large one is loaded) and "map" in models/fronten2.txd (the overview, key Z). The atlas map goes into all
three, each picture with all its smaller sizes, so that it stays clear from afar. With every other map the two small ones are the
original's. A script of our own, CLEO/PE_Map.cs, changes the running game only: the wheel zooms by a quarter a notch instead of by
a fixed step, the map blends between the sizes, hides its icons from afar, and has our sea's colour where there is no image. restore removes it.
The originals come from pe_originals/. The game must be closed. After pe_artwork.py install, run this again: it makes
fronten2.txd anew.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import pickle
import subprocess
from struct import pack

from pe_baseline_verify import update_working_copy_baseline
from pe_prototype_patch import walk_file
from pe_world_formats import img_directory
from pe_world_radar import radar_texture
from pe_original import keep, original_file
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "S&S/Cdimages/default/radar.img"
SMALL, MENU, SCRIPT = "ProperRadarSA.txd", "models/fronten2.txd", "CLEO/PE_Map.cs"
SIZE = 32768
BEFORE = ROOT/"analysis/atlas_map/before.pickle"  # the map images in the game before the atlas map


def digest(data):
    return sha256(data).hexdigest()


def places(data):
    """{tile number: (start, size)} of the map images in the archive."""
    return {int(name[5:-4]): (start, size) for _, name, start, size in img_directory(BytesIO(data), len(data))
            if name.startswith("radar") and name.endswith(".txd") and name[5:-4].isdigit()}


def patched(data, tiles):
    """The archive with new pictures for some tiles."""
    out, where = bytearray(data), places(data)
    for number, picture in tiles.items():
        start, size = where[number]
        entry = data[start:start+size]
        old = radar_texture(entry)[1]
        at = entry.find(old)
        if len(picture) != SIZE or at < 0 or entry.find(old, at+1) >= 0:
            raise ValueError(f"Map image {number} can't be replaced safely")
        out[start+at:start+at+SIZE] = picture
    return bytes(out)


def differences(a, b):
    """Tiles whose entry differs between two archives. Refuses changes anywhere else."""
    where = places(a)
    if len(a) != len(b) or where != places(b):
        raise ValueError("The archives are laid out differently")
    changed, end = [], 0
    for number, (start, size) in sorted(where.items(), key=lambda q: q[1]):
        if a[end:start] != b[end:start]:
            raise ValueError("Something outside the map images changed")
        if a[start:start+size] != b[start:start+size]:
            changed.append(number)
        end = start+size
    if a[end:] != b[end:]:
        raise ValueError("Something outside the map images changed")
    return sorted(changed)


def pictures(corrected, own):
    """The corrected pause map with the latest map's own images over it."""
    return {**corrected, **own}


def latest_map(active, plain):
    """The latest map's own images. They are drawn on the corrected map, so that has to be installed first."""
    import pe_latest_map as latest
    if not active:
        print("Installing the corrected map only; run pe_latest_map.py and install again to add what stands today")
        return {}
    if not latest.fresh():
        raise SystemExit("The latest map is out of date; run pe_latest_map.py first")
    return latest.tiles(marks=not plain)


def working_map(original, known, args):
    """The map viewer's map over the corrected one, with the marks that are wanted."""
    tiles = pictures(pickle.loads((ROOT/"analysis/map_correction/tiles.pickle").read_bytes()), latest_map(known.get("active"), args.plain))
    if known.get("active") and not args.no_regions:
        import pe_test_marks
        where, before = places(original), dict(tiles)
        tiles.update(pe_test_marks.marked(lambda t: before[t] if t in before else radar_texture(original[where[t][0]:sum(where[t])])[1]))
    return tiles


def atlas_map():
    import pe_atlas_map as atlas
    if not atlas.fresh():
        raise SystemExit("The atlas map is out of date; run pe_atlas_map.py build first")
    return atlas.tiles()


def images(data, numbers):
    """{tile: picture} of some map images of an archive."""
    where = places(data)
    return {t: radar_texture(data[where[t][0]:sum(where[t])])[1] for t in numbers}


def keep_before(original, current):
    """Saves what the game shows now, once, so that "back" can bring it back."""
    if BEFORE.exists() or current == original:
        return
    tiles = images(current, differences(original, current))
    if patched(original, tiles) != current:
        raise SystemExit("The installed map can't be saved exactly; nothing changed")
    BEFORE.parent.mkdir(parents=True, exist_ok=True)
    BEFORE.write_bytes(pickle.dumps(tiles))


def packed(entries):
    """An IMG archive of [(name, data)]."""
    sector, at = 2048, (8+32*len(entries)+2047)//2048
    rows, body = [], []
    for name, data in entries:
        size = (len(data)+sector-1)//sector
        rows.append(pack("<I2H24s", at, size, 0, name.encode("ascii")))
        body.append(data.ljust(size*sector, b"\0"))
        at += size
    head = b"VER2"+pack("<I", len(entries))+b"".join(rows)
    return head.ljust((len(head)+sector-1)//sector*sector, b"\0")+b"".join(body)


def side(levels):
    """Pixels across a picture with all its sizes."""
    return 1 << len(levels)-1


def archive(original, tiles):
    """The archive anew, every map image with all its sizes. tiles: {number: [largest, next ...]}. Images that are left out don't get
    into it: there the game shows its own plain colour, which the script sets to that of our sea."""
    from pe_artwork import exchanged
    where, out = places(original), []
    for number, levels in sorted(tiles.items()):
        start, size = where[number]
        name = f"radar{number:02}"
        out.append((name+".txd", exchanged(trimmed(original[start:start+size]), {name: (side(levels), side(levels), levels)})))
    return packed(out)


def trimmed(entry):
    """A TXD without the filling up to the next sector."""
    return entry[:12+int.from_bytes(entry[4:8], "little")]


def levels_of(data, start):
    """All sizes of the texture that starts there."""
    at, out = start+112, []
    for _ in range(data[start+24+85]):
        size = int.from_bytes(data[at:at+4], "little")
        out.append(data[at+4:at+4+size])
        at += 4+size
    return out


def sizes_in(data):
    """{number: [largest picture, next ...]} of an archive."""
    from pe_artwork import pieces
    out = {}
    for number, (start, size) in places(data).items():
        entry = data[start:start+size]
        (a, _, name), = pieces(entry)
        if name != f"radar{number:02}":
            raise ValueError(f"{name} lies in the place of map image {number}")
        out[number] = levels_of(entry, a)
    return out


def with_piece(data, source, name):
    """A TXD with one texture taken whole from another."""
    from pe_artwork import pieces
    cut = lambda d: next((a, b) for a, b, n in pieces(d) if n.lower() == name)
    (a, b), (c, d) = cut(data), cut(source)
    out = data[:a]+source[c:d]+data[b:]
    return out[:4]+pack("<I", int.from_bytes(data[4:8], "little")+(d-c)-(b-a))+out[8:]


def small_maps(copy, tiles, known):
    """{file: new contents} of the two small maps: of the atlas map (tiles with all sizes), or the original's (None)."""
    original = {n: original_file(ROOT, n).read_bytes() for n in (SMALL, MENU)}
    now = {n: walk_file(copy, n).read_bytes() for n in (SMALL, MENU)}
    if digest(now[SMALL]) not in (digest(original[SMALL]), known.get("small")):
        raise SystemExit(f"{SMALL} is neither the original nor a build of this tool; nothing changed")
    if tiles is None:
        return {SMALL: original[SMALL], MENU: with_piece(now[MENU], original[MENU], "map")}
    import pe_atlas_map
    from pe_artwork import exchanged
    sea = pe_atlas_map.open_sea()
    far = {f"radar{t:02}": tiles[t][2:] if t in tiles else sea for t in range(96*96)}  # from 64 pixels on
    return {SMALL: exchanged(original[SMALL], {n: (side(v), side(v), v) for n, v in far.items()}),
            MENU: exchanged(now[MENU], {"map": (1024, 1024, pe_atlas_map.saved()["overview"])})}


KEY, NOTCH = 1.018, 1.228  # zoom for each frame with Page Up or Down held; a notch of the wheel gives both, 1.25 together
NEAR, FAR = 0x5776CB, 0x858FD8  # where the game holds the closest zoom (the limit adjuster writes 8800 there) and the farthest (300)
FIRST = 0x577660, bytes.fromhex("4664d81d")  # the game's code before our change


def zoom(start, end, wheel, limit, inside, key, notch):
    """Code for one direction: zoom = zoom * key, * notch when the wheel was turned, never past the limit. It takes the place of
    "add a fixed step" in the game's menu (0x57765F closer, 0x57798E farther) and ends where the map's centre is put right."""
    at = end-8
    code = b"\xd9\x46\x64"+b"\xd8\x0d"+pack("<I", at)  # fld [esi+64h]; fmul key
    code += b"\x80\x3d"+pack("<I", wheel)+b"\0\x74\x06"+b"\xd8\x0d"+pack("<I", at+4)  # wheel turned? fmul notch
    code += b"\xd8\x15"+pack("<I", limit)+b"\xdf\xe0\xf6\xc4\x05"+inside+b"\x08"  # fcom limit; inside it: keep
    code += b"\xdd\xd8\xd9\x05"+pack("<I", limit)+b"\xd9\x5e\x64"  # otherwise the limit; fstp [esi+64h]
    code += b"\xeb"+bytes([end-start-len(code)-2])
    return code.ljust(at-start, b"\x90")+pack("<2f", key, notch)


ICONS = 800.  # below this zoom, the five farthest notches, the map shows no gang areas and no icons but the player's place and the chosen target
ROOM = 0x856CA0  # unused end of the program's code, 870 zeros long
HOOKS = 0x57549D, 0x5882F9, 0x5759CE  # where the game draws the sea, the icons and the gang areas
STATES = b"\xa1"+pack("<I", 0xC97B24)  # mov eax, the renderer
FILTER = lambda how: STATES+b"\x6a"+bytes([how])+b"\x6a\x09\xff\x50\x20\x83\xc4\x08"  # its texture filter: 2 one size, 6 blend between the sizes


def jump(at, to, code=b"\xe9"):
    return code+pack("<i", to-(at+len(code)+4))


def additions():
    """{address: bytes}: code of our own at ROOM, and the three jumps to it (HOOKS)."""
    tiles = FILTER(6)
    tiles += jump(ROOM+len(tiles), 0x727B60)  # then the sea's rectangle, which the game draws before the map images
    at = ROOM+32
    icons = FILTER(2)  # some icons turn black with the blend
    icons += b"\x80\x3d"+pack("<I", 0xBA67A1)+b"\0\x74\x10"  # not in the pause map: go on as ever
    icons += b"\x81\x3d"+pack("<If", 0xBA67AC, ICONS)
    icons += jump(at+len(icons), 0x5883A2, b"\x0f\x8c")  # far away: past the icons, to the target
    icons += jump(at+len(icons), 0x588300)
    there = at+64
    gangs = b"\xa0"+pack("<I", 0xBA8270)  # what the jump replaced
    gangs += b"\x81\x3d"+pack("<If", 0xBA67AC, ICONS)
    gangs += jump(there+len(gangs), 0x5759D3, b"\x0f\x8d")  # near: go on as ever
    gangs += b"\x84\xc0\x75\x0a\x80\x7f\x78\0"  # the game's own question, whether anything is drawn on the map
    gangs += jump(there+len(gangs), 0x575B54, b"\x0f\x85")
    gangs += b"\x6a\x01"+jump(there+len(gangs)+2, 0x5759E9)  # past the gang areas
    return {ROOM: tiles, at: icons, there: gangs, **dict(zip(HOOKS, (jump(HOOKS[0], ROOM, b"\xe8"), jump(HOOKS[1], at), jump(HOOKS[2], there))))}


def changes(colour):
    """{address: bytes} of what the script changes in the running game."""
    out = {0x57765F: zoom(0x57765F, 0x5776A1, 0xB7341B, NEAR, b"\x7b", KEY, NOTCH), 0x57798E: zoom(0x57798E, 0x5779D0, 0xB7341C, FAR, b"\x7a", 1/KEY, 1/NOTCH),
           0x577658: b"\0", 0x57798B: b"\0",  # look at the wheel in every frame, not every 20 ms: a notch lasts one frame
           **additions()}
    for blue in (0x575487, 0x586438):  # push blue, push green, push red: the colour where the world has no map image
        out.update({blue: bytes([colour[2]]), blue+5: bytes([colour[1]]), blue+10: bytes([colour[0]])})
    return out


def writes(patch):
    """[(address, size)] of the script's single writes, 4 bytes at most."""
    return [(a+k, min(size, len(b)-k)) for a, b in patch.items() for k, size in parts(len(b))]


def parts(n):
    """Cuts n bytes into pieces of 4, 2 and 1."""
    at = 0
    while at < n:
        size = 4 if n-at >= 4 else 2 if n-at >= 2 else 1
        yield at, size
        at += size


def script(colour):
    """The CLEO script: looks whether the game's code is the known one, writes the changes and ends."""
    number = lambda v: b"\1"+pack("<I", v & 0xFFFFFFFF)
    last = lambda a: a in HOOKS  # when what they lead to is there
    body = b"".join(b"\x8c\x0a"+number(a+k)+number(size)+number(int.from_bytes(b[k:k+size], "little"))+number(1)
                    for a, b in sorted(changes(colour).items(), key=lambda q: (last(q[0]), q[0])) for k, size in parts(len(b)))
    head = b"\xa4\x03\x0e\x06PE_MAP"+b"\x01\x00"+number(0)  # name, wait 0
    head += b"\x8d\x0a"+number(FIRST[0])+number(4)+number(0)+b"\3\0\0"  # 0@ = read memory
    head += b"\xd6\x00\4\0"+b"\x39\x00\3\0\0"+number(int.from_bytes(FIRST[1], "little"))  # if 0@ is the known code
    end = len(head)+2+5+len(body)
    return head+b"\x4d\x00"+number(-end)+body+b"\x93\x0a"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="dry-run", choices=("dry-run", "install", "back", "restore"))
    parser.add_argument("--working", action="store_true")
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--no-regions", action="store_true")
    args = parser.parse_args()
    action = args.action
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    copy = game_folder(ROOT)
    target, receipt = walk_file(copy, ARCHIVE), ROOT/"analysis/map_correction/receipt.json"
    original, current = original_file(ROOT, ARCHIVE).read_bytes(), target.read_bytes()
    known = json.loads(receipt.read_text()) if receipt.exists() else {}
    ours = known.get("installed")
    if digest(current) not in (digest(original), ours):
        raise SystemExit("The installed map is neither the original nor a build of this tool; nothing changed")
    if action == "back" and not BEFORE.exists():
        raise SystemExit("No earlier map is saved; nothing changed")
    atlas = atlas_map() if action in ("dry-run", "install") and not args.working else None
    if atlas:
        wanted, changed = archive(original, atlas), atlas
        if sizes_in(wanted) != atlas:
            raise SystemExit("The new archive doesn't hold exactly the wanted images; nothing changed")
        import pe_atlas_map
        colour = pe_atlas_map.sea()
    else:
        tiles = {} if action == "restore" else pickle.loads(BEFORE.read_bytes()) if action == "back" else working_map(original, known, args)
        wanted, colour = patched(original, tiles), (111, 137, 170)  # the game's own
        changed = differences(original, wanted)
        if not set(changed) <= set(tiles) or images(wanted, tiles) != tiles:
            raise SystemExit("The new archive doesn't hold exactly the wanted images; nothing changed")
    small = small_maps(copy, atlas, known)
    if action != "dry-run":
        for name in small:
            keep(ROOT, name)
        if atlas and not known.get("small"):
            keep_before(original, current)
        if action != "restore":
            receipt.write_text(json.dumps(dict(archive=ARCHIVE, original=digest(original), installed=digest(wanted), tiles=len(changed), small=digest(small[SMALL]), active=True)))
        files = {target: wanted, **{walk_file(copy, n): d for n, d in small.items()}, copy/SCRIPT: script(colour)}
        for file, data in files.items():
            file.with_name(file.name+".new").write_bytes(data)
        for file in files:
            os.replace(file.with_name(file.name+".new"), file)
        if any(file.read_bytes() != data for file, data in files.items()):
            raise SystemExit("A written file differs; run restore")
        if action == "restore":
            (copy/SCRIPT).unlink()
        active = json.loads((ROOT/"analysis/active_construction_receipt.json").read_text())["manifest_sha256"]
        kept = json.loads(receipt.read_text())
        receipt.write_text(json.dumps(dict(kept, active=action != "restore")))  # the map tools read the picture that is installed
        update_working_copy_baseline(ROOT, copy, active, [baseline_name(n) for n in (ARCHIVE, SCRIPT, *small)])
    print(json.dumps(dict(action=action, images_changed=len(changed), megabytes=len(wanted) >> 20, sha256=digest(wanted), written=action != "dry-run")))


def baseline_name(name):
    """A file's path as the baseline spells it."""
    rows = json.loads((ROOT/"analysis/working_copy_sha256_baseline.json").read_text("utf-8"))["files"]
    return next((r["rel_path"] for r in rows if r["rel_path"].replace("\\", "/").lower() == name.lower()), name)


if __name__ == "__main__":
    main()
