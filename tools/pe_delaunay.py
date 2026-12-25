"""Delaunay triangulation of scattered points in plain Python."""
from math import floor


def triangulate(points):
    """Return counter-clockwise index triples. Points should not be exactly duplicated."""
    n = len(points)
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    span = max(max(xs)-min(xs), max(ys)-min(ys), 1)*40
    pts = [(x-cx, y-cy) for x, y in zip(xs, ys)]+[(-span, -span), (span, -span), (0, span)]
    tri = [(n, n+1, n+2)]
    near = [(-1, -1, -1)]  # neighbour opposite each corner
    alive = [True]
    # Visit in a snake over small squares so each search starts beside the last point.
    size = max(1., (max(xs)-min(xs)+1)*(max(ys)-min(ys)+1)/max(1, n)*8)**.5
    def order(i):
        a, b = floor(pts[i][0]/size), floor(pts[i][1]/size)
        return a, b if a % 2 == 0 else -b
    last = 0
    for i in sorted(range(n), key=order):
        x, y = pts[i]
        t = last
        while True:
            a, b, c = tri[t]
            moved = False
            for k, (p, q) in enumerate(((b, c), (c, a), (a, b))):
                px, py = pts[p]
                qx, qy = pts[q]
                if (qx-px)*(y-py)-(qy-py)*(x-px) < -1e-9 and near[t][k] >= 0:
                    t = near[t][k]
                    moved = True
                    break
            if not moved:
                break
        bad, stack, rim = {t}, [t], []
        while stack:
            s = stack.pop()
            corners, sides = tri[s], near[s]
            for k in range(3):
                o = sides[k]
                p, q = corners[(k+1) % 3], corners[(k+2) % 3]
                if o in bad:
                    continue
                if o >= 0:
                    a, b, c = tri[o]
                    ax, ay = pts[a][0]-x, pts[a][1]-y
                    bx, by = pts[b][0]-x, pts[b][1]-y
                    dx, dy = pts[c][0]-x, pts[c][1]-y
                    det = ((ax*ax+ay*ay)*(bx*dy-dx*by)-(bx*bx+by*by)*(ax*dy-dx*ay)+(dx*dx+dy*dy)*(ax*by-bx*ay))
                    if det > 1e-7:
                        bad.add(o)
                        stack.append(o)
                        rim = [r for r in rim if r[2] != o]
                        continue
                rim.append((p, q, o))
        rim = [r for r in rim if r[2] not in bad]
        first, last_of = {}, {}
        base = len(tri)
        for k, (p, q, o) in enumerate(rim):
            tri.append((i, p, q))
            alive.append(True)
            first[p], last_of[q] = base+k, base+k
            if o >= 0:
                a = tri[o]
                near[o] = tuple(base+k if {a[(m+1) % 3], a[(m+2) % 3]} == {p, q} else near[o][m] for m in range(3))
        for p, q, o in rim:
            near.append((o, first[q], last_of[p]))
        for s in bad:
            alive[s] = False
        last = base
    return [t for t, ok in zip(tri, alive) if ok and max(t) < n]
