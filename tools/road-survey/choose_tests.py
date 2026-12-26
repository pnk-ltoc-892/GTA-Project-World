"""Pick two sets of test places by fixed seed, before any learning. Refuses to overwrite an existing choice."""
import random

from common import CITIES, DATA, ROOT, fmt, index, network, place, save

MARGIN = 150


def main():
    if (DATA/"holdout.json").exists():
        raise SystemExit("holdout.json exists; the choice is locked")
    rng = random.Random(20261226)
    nodes, links = network()
    db = index(ROOT)
    road = {}
    for x, y, name in db.execute("""select p.x,p.y,lower(i.name) from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id
            where p.is_lod=0 and p.interior in (0,13) and p.category='road'"""):
        road.setdefault((int(x//100), int(y//100)), []).append(name)

    def built(n):
        return (int(n[1]//100), int(n[2]//100)) in road
    cars = sorted(i for i, n in nodes.items() if n[0] == "car" and built(n))
    two = [i for i in cars if len(links.get(i, ())) == 2]
    many = [i for i in cars if len(links.get(i, ())) in (3, 4)]
    pools = {
        "city road": [i for i in two if not nodes[i][4] & 8192 and place(*nodes[i][1:3]) in CITIES],
        "country road": [i for i in two if not nodes[i][4] & 8192 and place(*nodes[i][1:3]) not in CITIES],
        "highway": [i for i in two if nodes[i][4] & 8192],
        "junction": many,
    }
    pieces = {
        "bridge": "p.category='bridge' and lower(i.name) not like '%neon%' and lower(i.name) not like '%\\_nt%' escape '\\' and lower(i.name) not like '%alpha%'",
        "track": "p.category='road' and (lower(i.name) like '%dirt%' or lower(i.name) like '%diroad%')",
    }
    for kind, where in pieces.items():
        pools[kind] = [(x, y, z, n) for x, y, z, n in db.execute(f"""select p.x,p.y,p.z,lower(i.name) from placement p join model_binding b on b.id=p.binding_id
            join ide i on i.id=b.ide_id where p.is_lod=0 and p.interior in (0,13) and {where} order by p.id""")]
    rail = []
    for path in sorted((ROOT/"game/data/Paths").glob("tracks*.dat")):
        if path.name != "tracksbw.dat":
            rail += [(*map(float, r.split()[:3]), path.name) for r in path.read_text().splitlines()[1:] if len(r.split()) > 2]
    pools["rail"] = rail
    want = {"city road": 4, "country road": 4, "highway": 4, "junction": 6, "bridge": 2, "rail": 2, "track": 3}
    sets, used = {}, []
    for name in ("A", "B"):
        chosen = []
        for kind, count in want.items():
            regions = set()
            tries = 0
            while count:
                tries += 1
                pick = rng.choice(pools[kind])
                node = None
                if isinstance(pick, int):
                    node, (x, y, z), label = pick, nodes[pick][1:4], None
                else:
                    x, y, z, label = pick
                region = place(x, y)
                if any(abs(x-a)+abs(y-b) < 600 for a, b in used) or region in regions and tries < 200:
                    continue
                used.append((x, y))
                regions.add(region)
                chosen.append(dict(id=f"{name}{len(chosen)+1}", kind=kind, x=round(x, 2), y=round(y, 2), z=round(z, 2), region=region, node=node, name=label, margin=MARGIN))
                count -= 1
        sets[name] = chosen
    save("holdout.json", {"seed": 20261226, "note": "Locked before learning. Set B is only for the second round.", "sets": sets})
    for name, rows in sets.items():
        print(name, [(r["id"], r["kind"], r["region"], round(r["x"]), round(r["y"])) for r in rows])


if __name__ == "__main__":
    main()
