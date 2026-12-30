"""The map as it will look when the kept regions are finished: pe_finished_map.py [picture]

Everything still to build is drawn in the game map's own colours and widths over the latest map, without any mark, border or name:
  designed regions  roads as the builder cuts them, houses, plots, parks and paved blocks of the design (analysis/regions/<region>-city)
  elsewhere         the lines and houses the draft layout keeps (analysis/latest_map/trim.json)
Removed regions stay as they are today, but the sea of pe_sea_border.py lies between them and the rest. Writes data/road-network/viewer/finished.json.gz for the map viewer. "picture" also saves
data/design/finished-map.png, taken from the running viewer with Chrome.
"""
from pathlib import Path
import gzip
import json
import os
import pickle
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_house_plots as hp  # noqa: E402
import pe_map_regions as areas  # noqa: E402
STORE = ROOT/"data/road-network/viewer"
BLACK, GREY, LIGHT, WHITE, BROWN, RAIL = "#000000", "#989898", "#7b8a39", "#ffffff", "#736152", "#4a0000"  # colours of the pause map
SEA, SAND = "#7186ac", "#debe63"
ROAD, TWIN, RUNWAY, TRACK, RAILS = 15, 36, 26, 9, 9.5  # widths of the pause map, measured along roads that stand
ORDER = ("sand", "sea", "dirt", "paving", "green", "track", "rail", "road", "median", "house")
KIND = {"highway": 0, "ramp": 1, "runway": 2, "street": 3, "road": 4, "track": 5, "rail": 6}


def flat(points):
    return [round(float(v), 1) for p in points for v in p[:2]]


def style(kind, double=False):
    """(layer, colour, width) of a line."""
    if kind == 5:
        return "track", BROWN, TRACK
    if kind == 6:
        return "rail", RAIL, RAILS
    return "road", BLACK, RUNWAY if kind == 2 else TWIN if double else ROAD


def collect():
    from pe_map_things import designs
    import pe_sea_border as border
    sea_ = json.loads(border.OUT.read_text("utf-8"))
    sea = border.Sea(sea_["way"])
    layers = {k: [] for k in ORDER}
    def line(kind, points, double=False):
        layer, colour, width = style(kind, double)
        for p in sea.split(points) if any(sea.far(*q[:2]) < 380 for q in points) else [points]:
            if not border.beyond(*p[len(p)//2][:2], sea.way):
                layers[layer].append([colour, width, flat(p)])
                if double:
                    layers["median"].append([GREY, 4, flat(p)])
    fill = lambda layer, colour, ring: layers[layer].append([colour, 0, flat(ring)])
    layers["sand"] += [[SAND, 16, flat(p)] for p in sea_["shore"]]
    layers["sea"].append([SEA, sea_["width"], flat(sea_["way"])])
    built = set()  # lines that a designed region draws as they will be cut
    for region, city in designs().items():
        settings = json.loads((ROOT/f"config/region_settings/{region}.json").read_text("utf-8"))
        for part in [a["add"] for a in settings["road_areas"].values()]+[a["lines"] for a in settings["highways"].values()]:
            built |= set(part)
        for e in pickle.loads((ROOT/f"analysis/regions/{region}/roads.pickle").read_bytes())["edges"].values():
            line(KIND.get(e["type"], 4), e["points"])
        high = ROOT/f"analysis/regions/{region}-highways/highway.pickle"
        for name, l in (pickle.loads(high.read_bytes())["lines"] if high.exists() else {}).items():
            line(5 if "tr-" in name else 0, l["points"], l.get("half", 0) > 9)
        paved = {a["name"]: a.get("paved") for b in settings["region_builds"].values() for a in b["areas"]}
        filled = {l["plot"] for l in city["lots"]}
        grounds = {int(k): v["kind"] for k, v in city["grounds"].items()}
        for n, ring in enumerate(city["plots"]):
            if n in grounds:
                fill("green" if grounds[n] in ("park", "slope park") else "paving", LIGHT if grounds[n] in ("park", "slope park") else GREY, ring)
            elif n in filled and str(n) in {str(k) for k in city["between"]}:
                fill("paving", GREY, ring)
        for l in city["lots"]:
            plot = hp.Plot(l)
            fill("green", GREY if paved.get(l["area"]) else LIGHT, plot.corners())
            for box in l["boxes"]:
                fill("house", WHITE, plot.corners(box))
    for kind, name, points, _ in json.loads((ROOT/"analysis/latest_map/trim.json").read_text("utf-8"))["stay"]:
        if name.split("/")[-1] not in built and name not in built:
            line(kind, points, kind == 0 and "/" in name)
    shown, removed = json.loads(gzip.decompress((STORE/"latest.json.gz").read_bytes())), {int(k) for k, v in areas.choice().items() if v == "remove"}
    for a in shown["areas"]:
        if a[-1] not in removed:
            layers["dirt"].append([BROWN, 0, *(flat(r) for r in a[:-1])])  # an outline and its holes
    for h in shown["homes"]:  # those of a design lie at the same place already
        if h[8] not in removed:
            layers["house"].append([WHITE, 0, h[:8]])
    return dict(version=shown["version"], draw=[r for k in ORDER for r in layers[k]])


def build(report=print):
    made = collect()
    (STORE/"finished.json.gz").write_bytes(gzip.compress(json.dumps(made, separators=(",", ":")).encode(), 6, mtime=0))
    report(f"the finished map: {len(made['draw'])} shapes over the latest map")


def picture(port=8765, view="6750/2050/0.17", size="4000,4510"):
    out = ROOT/"data/design/finished-map.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    chrome = next(p for p in (Path(os.environ.get("ProgramFiles", ""))/"Google/Chrome/Application/chrome.exe", Path(os.environ.get("ProgramFiles(x86)", ""))/"Microsoft/Edge/Application/msedge.exe") if p.exists())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        subprocess.run([str(chrome), "--headless=new", "--disable-gpu", f"--user-data-dir={folder}", f"--window-size={size}", "--virtual-time-budget=60000", f"--screenshot={out}", f"http://127.0.0.1:{port}/?picture#{view}"], check=True, capture_output=True, timeout=170)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    build()
    if "picture" in sys.argv:
        picture()
