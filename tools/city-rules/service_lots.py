"""Original lots that can be copied for each service a town needs, such as a fuel station or a clinic. service_lots.py

Writes data/city-rules/service_lots.json: {service: [[city, model, name]]}. pe_neighbourhood_plan.py places the services of a
region's plan from it, before any house.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]


def main():
    from pe_neighbourhood_plan import cities, usable
    offered = json.loads((ROOT/"data/city-survey/plan.json").read_text("utf-8"))["offered"]
    kinds = {}
    for service, models in offered.items():
        for m in models:
            kinds.setdefault(int(m), []).append(service)
    out = {k: [] for k in offered}
    for path in sorted((ROOT/"analysis/neighbourhoods").glob("*.pickle")):
        if not (ROOT/f"data/city-survey/{path.stem}/places.json").exists():
            continue
        lots, places, _ = cities({path.stem})[path.stem]
        for lot in lots.values():
            main = lot["main"]
            if main["model"] in kinds and lot["slope"] < 4 and usable(lot, dict(districts=[main["district"]]), places, set()):
                for service in kinds[main["model"]]:
                    if [path.stem, main["model"], places[lot["id"]]["name"]] not in out[service]:
                        out[service].append([path.stem, main["model"], places[lot["id"]]["name"]])
    (ROOT/"data/city-rules/service_lots.json").write_text(json.dumps(out, separators=(",", ":")), "utf-8")
    print({k: len(v) for k, v in out.items()})


if __name__ == "__main__":
    main()
