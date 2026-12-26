"""Draw cross-sections of chosen roads: slices.py name x,y ... The nearest measured link to each point is cut. Vertical scale is doubled."""
from math import dist
import sys

from classes import kind, tally
from common import ROOT, World, cached
from draw import COLOR, OUT
from pe_simple_png import png
from profiles import profiles


def main():
    rows = [r for r in profiles() if "width" in r]
    votes = dict(tally(cached("sections.pickle", None)[0]))
    W, H, reach = 520, 170, 50
    panels = []
    for a in sys.argv[2:]:
        x, y = map(float, a.split(","))
        r = min(rows, key=lambda q: dist((q["x"], q["y"]), (x, y)))
        world = World((r["x"]-60, r["y"]-60, r["x"]+60, r["y"]+60))
        img = [bytearray(b"\xf4\xf4\xf0"*W) for _ in range(H)]
        s = W/(2*reach)
        for t0, z0, t1, z1, tex, own, up in world.cut(r["x"], r["y"], r["dy"], -r["dx"], reach):
            if world.names[own][1] == "vegetation" and not up:
                continue
            c = COLOR[kind(tex, votes)]
            n = int(max(abs(t1-t0)*s, abs(z1-z0)*s*2, 1))+1
            for k in range(n+1):
                q, v = int((t0+(t1-t0)*k/n+reach)*s), int(H*.6-(z0+(z1-z0)*k/n-r["z"])*s*2)
                for d in range(3 if up else 1):
                    if 0 <= q < W and 0 <= v+d < H:
                        img[v+d][3*q:3*q+3] = bytes(c)
        for v in range(0, H, 6):
            img[v][3*(W//2):3*(W//2)+3] = b"\xd0\x40\x40"
        panels.append(img)
        print(a, r["type"], r["place"], r["surface"], "width", r["width"], "L", r["L"].get("h"), "R", r["R"].get("h"))
    while len(panels) % 3:
        panels.append([bytearray(b"\xff"*3*W)]*H)
    lines = []
    for i in range(0, len(panels), 3):
        lines += [b"".join(bytes(p[v])+b"\xff"*12 for p in panels[i:i+3]) for v in range(H)]
        lines += [b"\xff"*len(lines[0])]*8
    png(OUT/f"{name_}.png", lines)


name_ = sys.argv[1] if len(sys.argv) > 1 else "slices"
if __name__ == "__main__":
    main()
