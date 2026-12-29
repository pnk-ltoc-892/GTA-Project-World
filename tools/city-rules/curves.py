"""The bends of the original game's roads, as shapes our own roads can take over: curves.py

Follows the traffic lanes' middle lines between junctions, finds every stretch that keeps turning to one side, and saves its
total turn, length, tightest radius and how the turn is spread along it. Writes data/city-rules/curves.json, read by
tools/pe_curves.py. No game files are changed.
"""
from collections import defaultdict
from math import atan2, degrees, hypot, pi
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
STEP, SLOW, LEAST = 5., 600., 12.  # sampling; a radius above SLOW counts as straight; smallest turn kept, in degrees
PARTS = 10
wrap = lambda a: (a+pi) % (2*pi)-pi


def sampled(pts, step=STEP):
    from pe_road_net import smooth, spaced
    return spaced(smooth(pts, 3, 12.), step)


def bends(pts):
    """Stretches that turn to one side: (turn in degrees, length, tightest radius over 20, shares of the turn, middle)."""
    p = sampled(pts)
    head = [atan2(b[1]-a[1], b[0]-a[0]) for a, b in zip(p, p[1:])]
    turn = [wrap(b-a) for a, b in zip(head, head[1:])]
    out, run = [], []
    def close():
        total = sum(turn[k] for k in run)
        if len(run) > 2 and abs(degrees(total)) >= LEAST:
            local = [abs(sum(turn[max(0, k-1):k+3])) for k in run]
            tight = min((4*STEP/v for v in local if v > 1e-6), default=9999)
            s, shares = 0., []
            whole = [turn[k]/total for k in run]
            for i in range(PARTS+1):  # share of the turn done at each tenth of the length
                at = i/PARTS*len(run)
                shares.append(round(sum(whole[:int(at)])+(whole[int(at)]*(at-int(at)) if int(at) < len(run) else 0), 3))
            m = p[run[len(run)//2]+1]
            out.append(dict(turn=round(abs(degrees(total)), 1), length=round(len(run)*STEP), radius=round(tight), shares=shares, at=[round(m[0]), round(m[1])]))
        run.clear()
    for k, t in enumerate(turn):
        if abs(t) < STEP/SLOW or run and t*turn[run[-1]] < 0:
            close()
        if abs(t) >= STEP/SLOW:
            run.append(k)
    close()
    return out


def main():
    from network import chains, major, points
    found = defaultdict(list)
    for path in chains():
        kind = major(path)
        rows, run = points(path)+[None], []
        for q in rows:
            if q is not None:
                if not run or hypot(q[0]-run[-1][0], q[1]-run[-1][1]) > 1:
                    run.append(q[:2])
                continue
            if kind and len(run) > 3:
                found[kind] += bends(run)
            run = []
    out = {k: sorted(v, key=lambda b: b["turn"]) for k, v in found.items()}
    (ROOT/"data/city-rules/curves.json").write_text("{\n"+",\n".join(f'"{k}": [\n'+",\n".join(json.dumps(b) for b in v)+"\n]" for k, v in sorted(out.items()))+"\n}\n", "utf-8", newline="\n")
    for k, v in out.items():
        for low, high in ((12, 30), (30, 60), (60, 100), (100, 200)):
            r = sorted(b["radius"] for b in v if low <= b["turn"] < high)
            if r:
                print(f"{k:16} turn {low:3}-{high:3}: {len(r):4} bends, tightest radius 5% {r[len(r)//20]}, 25% {r[len(r)//4]}, middle {r[len(r)//2]}, 75% {r[len(r)*3//4]}")


if __name__ == "__main__":
    main()
