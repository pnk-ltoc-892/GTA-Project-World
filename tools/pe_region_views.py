"""Take aimed screenshots of a region from the flying carpet, and put them on one sheet.

Start the game with pe_game_tour.py first, and be in the world with no menu open.
places.json holds rows of [name, x, y, yaw, pitch, climb]: yaw 0 looks north and positive turns west,
pitch is negative to look down, climb is seconds of rising (1.0 is about 60 units).
Heights come from the region's plan. About 20 seconds per place.
"""
from argparse import ArgumentParser
from math import asin, atan2, degrees
from pathlib import Path
from struct import unpack
from time import sleep
import ctypes
import json
import pickle
import subprocess

import pe_game_tour as tour
from pe_region_surfaces import Bins

ROOT = Path(__file__).resolve().parents[1]
CAMERA, MENU, PLAYER, AREA = 0xB6F028, 0xBA67A4, 0xB6F5F0, 0xB72914  # GTA SA 1.0 US
SHEET = """
param($dir,$out,[string]$names)
Add-Type -AssemblyName System.Drawing
$n=@($names -split ',' | ? {Test-Path "$dir\\$_.png"});$b=New-Object Drawing.Bitmap 1600,([int][math]::Ceiling($n.Count/2)*450);$g=[Drawing.Graphics]::FromImage($b);$f=New-Object Drawing.Font 'Segoe UI',18
for($i=0;$i -lt $n.Count;$i++){$im=[Drawing.Image]::FromFile("$dir\\$($n[$i]).png");$x=($i%2)*800;$y=[math]::Floor($i/2)*450;$g.DrawImage($im,$x,$y,800,450);$g.DrawString($n[$i],$f,[Drawing.Brushes]::White,$x+8,$y+6);$im.Dispose()}
$b.Save($out)
"""


def on_ground(region, places):
    """Move each place to the nearest point of the region's new land and add its height. A seventh value is the
    ground height itself, for releases that have no terrain plan."""
    if all(len(place) == 7 for place in places):
        return [(*place[:6], place[6]+2.5) for place in places]
    plan = pickle.loads((ROOT/"analysis/regions"/region/"plan.pickle").read_bytes())
    (ox, oy), step, ours = plan["origin"], plan["step"], Bins()
    for t in plan["triangles"]:
        ours.add([plan["points"][i][:3] for i in t])
    rows = []
    for name, x, y, yaw, pitch, climb in places:
        k = min(plan["land"], key=lambda k: abs(ox+k[0]*step-x)+abs(oy+k[1]*step-y))
        x, y = ox+k[0]*step, oy+k[1]*step
        rows.append((name, x, y, yaw, pitch, climb, max([z for z, _ in ours.heights(x+.01, y+.01)] or [plan["z"][k]])+2.5))
    return rows


class Eye:
    def __init__(self, pid):
        tour.KEYS.update(o=79)
        self.game, self.kernel = tour.Game(pid), ctypes.WinDLL("kernel32")
        self.kernel.OpenProcess.restype = ctypes.c_void_p
        self.handle = self.kernel.OpenProcess(0x10, False, pid)  # read only

    def read(self, address, size):
        data = ctypes.create_string_buffer(size)
        self.kernel.ReadProcessMemory(ctypes.c_void_p(self.handle), ctypes.c_void_p(address), data, size, None)
        return data.raw

    def facing(self):
        x, y, z = unpack("<3f", self.read(unpack("<I", self.read(CAMERA+0x14, 4))[0]+0x10, 12))
        return degrees(atan2(-x, y)), degrees(asin(max(-1, min(1, z))))

    def place(self):
        matrix = unpack("<I", self.read(unpack("<I", self.read(PLAYER, 4))[0]+0x14, 4))[0]
        return unpack("<3f", self.read(matrix+0x30, 12))

    def press(self, *names, **options):
        for name in names:
            if self.read(MENU, 1)[0]:
                raise SystemExit("A menu is open; stopping before sending keys")
            self.game.press(name, **options)

    def aim(self, yaw, pitch):
        for _ in range(45):
            a, b = self.facing()
            turn, tilt = (yaw-a+180) % 360-180, pitch-b
            if abs(turn) < 4 and abs(tilt) < 4:
                return
            self.game.front()
            for _ in range(5):
                tour.user.mouse_event(1, int(max(-30, min(30, -turn*.8))), int(max(-12, min(12, tilt*.8))), 0, 0)
                sleep(.016)
            sleep(.15)


def main(pid, region, places):
    out, eye = ROOT/"analysis/regions/tour"/region, Eye(pid)
    out.mkdir(parents=True, exist_ok=True)
    rows = on_ground(region, places)
    with tour.Teleporter() as slot:
        for name, x, y, yaw, pitch, climb, z in rows:
            slot.set(x, y, z, 0)
            for attempt in range(3):
                eye.press("ctrl+k", "down", "down", "space", "space", "down", "space")
                sleep(3.5)
                if unpack("<I", eye.read(AREA, 4))[0]:  # a wrong line of the teleporter's menu was taken; the world outside stays hidden
                    raise SystemExit(f"{name}: the game thinks the player is indoors; start it again and go on from here")
                if max(abs(a-b) for a, b in zip(eye.place(), (x, y))) < 30:
                    break
                eye.press("o")  # the carpet was still out, and it blocks the teleporter
                sleep(1.5)
            else:
                raise SystemExit(f"{name}: the player is still at {eye.place()}; look at the screen before going on")
            eye.press("o")  # carpet on
            sleep(1.2)
            if climb:
                eye.press("space", hold=climb)
            eye.aim(yaw, pitch)
            sleep(1.2)
            eye.game.shot(out/f"{name}.png", 2)
            print(name, "at", round(x), round(y), round(z), flush=True)
            eye.press("o")
            sleep(1)
    script = out/"sheet.ps1"
    script.write_text(SHEET, encoding="utf-8")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), str(out), str(out/"_sheet.png"), ",".join(r[0] for r in rows)], check=True)
    print(out/"_sheet.png")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("pid", type=int)
    parser.add_argument("region")
    parser.add_argument("places", type=Path)
    args = parser.parse_args()
    main(args.pid, args.region, json.loads(args.places.read_text("utf-8")))
