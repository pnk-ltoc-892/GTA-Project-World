"""Quick look at stored sections: texture votes and surface coverage by region."""
from collections import Counter, defaultdict
from common import cached, network, place

nodes, links = network()
out, names, failed = cached("sections.pickle", None)
have, total, votes, where = Counter(), Counter(), Counter(), defaultdict(Counter)
for r in out:
    p = place(r["x"], r["y"])
    total[p] += r["length"]
    if "z" in r and r["right"]:
        t = r["right"][0][0]
        votes[t] += r["length"]
        where[t][p] += 1
        have[p] += r["length"]
print("km of links, share with a surface")
for p, v in total.most_common():
    print(f"  {p}: {v/1000:.0f} km {have[p]/v:.0%}", end=";")
print("\nunreadable", Counter(v.split("'")[0][:50] for v in failed.values()).most_common(4), list(failed)[:5])
print(len(votes), "centre textures")
for t, v in votes.most_common(110):
    print(f"{t}:{v/1000:.1f}:{where[t].most_common(1)[0][0]}/{len(where[t])}", end=" | ")
