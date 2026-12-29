"""Shared readers for the study of how finished cities are put together. Reads the original game only; writes to data/city-rules."""
from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, hypot
from pathlib import Path
import json
import os
import pickle
import sys

ROOT = Path(__file__).resolve().parents[2]
for folder in ("tools", "tools/road-survey", "tools/city-survey"):
    sys.path.insert(0, str(ROOT/folder))
from common import cached, network, quantiles  # noqa: E402,F401
from city import inside, workers  # noqa: E402,F401

OUT = ROOT/"data/city-rules"
SURVEY = ROOT/"data/city-survey"
# Finished places that may teach us something. Unfinished and self-built ones are left out.
CITIES = ("los-santos", "san-fierro", "las-venturas", "vice-city", "liberty-city", "carcer-city", "rose-city", "independence", "cottonmouth", "bullworth", "jackalope")
TOWNS = ("sa-countryside", "sa-desert", "upstate-liberty", "redland-05", "redland-06", "redland-07", "redland-04", "cheyenne-frostwater", "unzoned", "rose-city-countryside")
NAMES = {"los-santos": "Los Santos", "san-fierro": "San Fierro", "las-venturas": "Las Venturas", "vice-city": "Vice City", "liberty-city": "Liberty City", "carcer-city": "Carcer City",
         "rose-city": "Rose City", "independence": "Independence", "cottonmouth": "Cottonmouth", "bullworth": "Bullworth", "jackalope": "Jackalope", "sa-countryside": "SA countryside",
         "sa-desert": "SA desert", "upstate-liberty": "Upstate Liberty", "redland-05": "Redland 05", "redland-06": "Redland 06", "redland-07": "Redland 07", "redland-04": "Redland 04",
         "cheyenne-frostwater": "Cheyenne/Frostwater", "unzoned": "Unzoned", "rose-city-countryside": "Rose City countryside"}


def save(name, value, indent=1):
    path = OUT/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=indent), "utf-8", newline="\n")


@lru_cache(None)
def load(name):
    return json.loads((OUT/name).read_text("utf-8"))


def keep(name, value):
    path = OUT/"cache"/name
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    temp.write_bytes(pickle.dumps(value, 4))
    os.replace(temp, path)


def kept(name):
    return pickle.loads((OUT/"cache"/name).read_bytes())


@lru_cache(None)
def survey(name):
    return json.loads((SURVEY/name).read_text("utf-8"))


def places(city):
    return survey(f"{city}/places.json")


def q(values, qs=(.1, .25, .5, .75, .9), digits=2):
    v = sorted(values)
    return [round(v[min(len(v)-1, int(p*len(v)))], digits) for p in qs] if v else None


def mid(values, digits=2):
    v = sorted(values)
    return round(v[len(v)//2], digits) if v else None


class Grid:
    """Things by place."""
    def __init__(self, size=40):
        self.size, self.cells = size, defaultdict(list)

    def add(self, x, y, thing):
        self.cells[floor(x/self.size), floor(y/self.size)].append((x, y, thing))

    def near(self, x, y, reach):
        s, n = self.size, int(reach//self.size)+1
        i, j = floor(x/s), floor(y/s)
        for a in range(i-n, i+n+1):
            for b in range(j-n, j+n+1):
                for u, v, t in self.cells.get((a, b), ()):
                    d = hypot(u-x, v-y)
                    if d <= reach:
                        yield d, t
