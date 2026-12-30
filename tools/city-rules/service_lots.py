"""Original lots that can be copied for each service a town needs, such as a fuel station or a clinic. service_lots.py

Writes data/city-rules/service_lots.json: {service: [[city, model, name]]}. pe_neighbourhood_plan.py places the services of a
region's plan from it, before any house.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]


LARGE = {"shopping mall": [["las-venturas", 6947, "vgnmall258"], ["las-venturas", 7531, "vgnlowmall2"], ["las-venturas", 8495, "mall01_lvs"], ["san-fierro", 10974, "mall_01_sfs"]]}  # looked at one by one: closed on all sides, with a front to a street


SMALL = {"school or college": [["san-fierro", 11015, "drivingschoolex_sfs"]]}  # the survey has it as a public building; fits blocks too small for the others


NONE = {"dwtn_builds23"}  # offered by the survey, but an ordinary building


def sound_on_level(lot, places):
    """Whether a building has walls down to level ground on every side. Some hang free where the original has a slope or a terrace, and would be refused at every place."""
    import pe_building_sound as sound
    from pe_neighbourhood_plan import OPEN, SOLID
    h = places[lot["id"]]
    faces = [t for q in (h, *(places[i] for i in lot["parts"] if places[i]["type"] in SOLID)) for t in sound.moved(q["model"], q["pos"], q["quat"])]
    through, hang = sound.looks(faces, h["ring"], lambda x, y: lot["base"])
    return through <= OPEN+.05 and hang <= .5


def lots_of(city):
    """{service: [[city, model, name]]} of one city."""
    from pe_neighbourhood_plan import cities, usable
    offered = json.loads((ROOT/"data/city-survey/plan.json").read_text("utf-8"))["offered"]
    kinds = {}
    for service, models in offered.items():
        for m in models:
            kinds.setdefault(int(m), []).append(service)
    out = {k: [] for k in offered}
    for path in [ROOT/f"analysis/neighbourhoods/{city}.pickle"]:
        lots, places, _ = cities({path.stem})[path.stem]
        for lot in lots.values():
            main = lot["main"]
            if main["model"] in kinds and lot["slope"] < 4 and usable(lot, dict(districts=[main["district"]]), places, set()) and places[lot["id"]]["name"] not in NONE and sound_on_level(lot, places):
                for service in kinds[main["model"]]:
                    if [path.stem, main["model"], places[lot["id"]]["name"]] not in out[service]:
                        out[service].append([path.stem, main["model"], places[lot["id"]]["name"]])
    return out


def main():
    from concurrent.futures import ThreadPoolExecutor
    from subprocess import run
    if sys.argv[1:]:
        return print(json.dumps(lots_of(sys.argv[1])))
    names = sorted(p.stem for p in (ROOT/"analysis/neighbourhoods").glob("*.pickle") if (ROOT/f"data/city-survey/{p.stem}/places.json").exists())
    with ThreadPoolExecutor(3) as pool:  # a process for each city, so that its memory is given back
        parts = list(pool.map(lambda c: json.loads(run([sys.executable, "-B", __file__, c], capture_output=True, text=True, encoding="utf-8", check=True).stdout), names))
    out = {k: [r for p in parts for r in p[k]] for k in parts[0]}
    out |= LARGE
    for service, rows in SMALL.items():
        out[service] += rows
    (ROOT/"data/city-rules/service_lots.json").write_text(json.dumps(out, separators=(",", ":")), "utf-8")
    print({k: len(v) for k, v in out.items()})


if __name__ == "__main__":
    main()
