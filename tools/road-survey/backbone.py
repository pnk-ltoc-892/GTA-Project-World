"""The shortest set of missing roads that joins every built part of the road network. Writes backbone.json. Reads the viewer's data."""
from collections import Counter, defaultdict
from heapq import heappop, heappush
import gzip
import json

from common import ROOT, save

BIG = 5000  # a built part this long is worth joining


def main():
    read = lambda n: json.loads(gzip.open(ROOT/f"data/road-network/viewer/{n}.json.gz").read())
    meta, segs = read("meta"), read("segments")
    types, status = meta["types"], meta["statuses"]
    rows = {s[0]: s for s in segs if types[s[1]] not in ("rail", "airport runway") and status[s[2]] != "extra"}
    near = defaultdict(set)
    for i, s in rows.items():
        for end in s[10]:
            for j in end:
                if j in rows:
                    near[i].add(j)
                    near[j].add(i)
    cost = lambda i: 0 if status[rows[i][2]] == "built" else rows[i][3]-rows[i][4]+1

    def parts(member):
        seen, out = set(), []
        for i in rows:
            if i in seen or not member(i):
                continue
            seen.add(i)
            group = [i]
            for a in group:
                for b in near[a]:
                    if b not in seen and member(b):
                        seen.add(b)
                        group.append(b)
            out.append(group)
        return sorted(out, key=lambda g: -sum(rows[i][3] for i in g))
    size = lambda g: sum(rows[i][3] for i in g)
    now, final = parts(lambda i: cost(i) == 0), parts(lambda i: True)
    big = [g for g in now if size(g) >= BIG]
    home = {i: n for n, g in enumerate(big) for i in g}
    joined, chosen, order = set(big[0]), set(), []
    left = set(range(1, len(big)))
    while left:  # always the nearest part next
        heap = [(0, i) for i in joined]
        best, back, hit = {i: 0 for i in joined}, {}, None
        while heap:
            d, i = heappop(heap)
            if d > best[i]:
                continue
            if home.get(i) in left:
                hit = i
                break
            for j in near[i]:
                e = d+cost(j)
                if e < best.get(j, 1e18):
                    best[j], back[j] = e, i
                    heappush(heap, (e, j))
        if hit is None:
            break
        n, path, i = home[hit], [], hit
        while i in back:
            path.append(i)
            i = back[i]
        new = [i for i in path if cost(i) and i not in chosen]
        chosen |= set(new)
        joined |= set(path) | set(big[n])
        left.discard(n)
        mid = rows[big[n][len(big[n])//2]]
        order.append(dict(joins=mid[6] if isinstance(mid[6], str) else meta["regions"][mid[6]] if isinstance(mid[6], int) and mid[6] < len(meta["regions"]) else str(mid[6]), at=mid[11][1], size_km=round(size(big[n])/1000, 1), new_km=round(sum(cost(i) for i in new)/1000, 2)))
    kinds = Counter()
    for i in chosen:
        kinds[types[rows[i][1]]] += cost(i)/1000
    out = dict(parts_now=len(now), big_parts=len(big), largest_km=[round(size(g)/1000) for g in now[:12]], parts_when_all_built=[round(size(g)/1000, 1) for g in final[:8]], unreachable=[[rows[big[n][0]][11][1], round(size(big[n])/1000, 1)] for n in left],
               backbone_km=round(sum(kinds.values()), 1), kinds={k: round(v, 1) for k, v in kinds.items()}, order=order, segments=sorted(chosen))
    save("backbone.json", out)
    print({k: v for k, v in out.items() if k not in ("segments", "order")})
    for o in order:
        print(o)


if __name__ == "__main__":
    main()
