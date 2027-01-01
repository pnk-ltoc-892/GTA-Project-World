"""Build one region from its plan with a handful of commands: build_region.py <region> <stage>   (or: build_region.py list)

  start    plan again, check the plan, write the drafts, and make config/region_settings/<region>.json from them
  fresh    new settings from the draft: decisions made by hand (tools/city-rules/by_hand/<region>.py), small blocks joined, loose
           ends led on. Use it before the first "roads", and again after changing those decisions
  roads    close holes of the original ground and give blank models a texture, finish the half-built roads, join highways to the original road ends and to the region's streets, interchanges, highways and bridges, cut the
           roads, and test them. Memory and analysis/ only. The log of "links" names what still meets nothing
  city     give the plots to their areas, plan the houses, test them and compare them with the copied cities.
           "nothing lost" compares all of it with the plan: what isn't built needs a written reason
  stage    write the release of the roads with their highways and guard the terrain. Starts only after "roads" has passed
  check    objects against roads and bridges, on what is staged
  install  put the roads into the working copy, then write and install the city, the trims and the road grass on top of them. Only after roads, city and
           stage have all passed, and once config/region_plans.json says "approved": true

Each stage stops at the first step that fails and says what to do; run it again to go on from there (--again repeats all).
Regions of one round can go through start, roads and city side by side: each has its own settings file and its own model
numbers. stage and install are for one region at a time, because every release builds on the one before.
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PLANS, DRAFTS, OWN = ROOT/"config/region_plans.json", ROOT/"data/region-plans/build", ROOT/"config/region_settings"
SPARE = 2.5  # buildings to choose from, as a multiple of the street front to fill
DRAFT_ONLY = ("still_needed", "looks_by_place")  # for the builder to read, not for the tools


def names(region):
    return dict(roads=region, high=f"{region}-highways", city=f"{region}-city")


def steps(region):
    n = names(region)
    rules, tool = "tools/city-rules/", "tools/"
    return dict(
        start=[["plan", rules+"plan_region.py", region], ["faults", rules+"check_plan.py", region], ["ground", rules+"ground_plans.py"], ["draft", rules+"plan_to_build.py", region], ["settings", adopt, region]],
        fresh=[["draft", rules+"plan_to_build.py", region], ["new settings", fresh, region]],
        roads=[["mended ground", tool+"pe_mend_ground.py", region], ["half-built roads", rules+"half_built.py", region, "--write"], ["tracks on original land", tool+"pe_draped_tracks.py", region, "--write"], ["curves", tool+"pe_curves.py", region, "--write"], ["border", rules+"border_ends.py", region, "--write"], ["original ends", tool+"pe_original_ends.py", n["high"], "--write"], ["links", tool+"pe_raised_links.py", region, "--write"], ["interchanges", tool+"pe_interchange.py", n["high"], "--write"], ["passes", tool+"pe_passes.py", region, "--write"], ["highways", tool+"pe_highway.py", n["high"]], ["highway check", tool+"pe_highway_check.py", n["high"]], ["cut", tool+"pe_road_cut.py", n["roads"]], ["ground moved", rules+"ground_moved.py", n["roads"]], ["loose ends", rules+"loose_ends.py", n["roads"]], ["road look", tool+"pe_look.py", region, "roads"]],
        city=[["plots", plots, region], ["houses", tool+"pe_neighbourhood_plan.py", n["city"]], ["city check", tool+"pe_region_complete.py", n["city"], "check"], ["like the originals", rules+"check_region.py", n["city"], n["roads"]], ["town look", tool+"pe_look.py", region], ["people", tool+"pe_zones.py", "plan", region], ["nothing lost", rules+"nothing_lost.py", region]],
        stage=[["original limits", tool+"pe_engine_limits.py", "restore"], ["trim", tool+"pe_original_trim.py", n["high"]], ["stage roads", tool+"pe_road_cut.py", n["roads"], "--stage"], ["guard", tool+"pe_terrain_guard.py", n["roads"]]],
        check=[["objects", tool+"pe_object_clear.py", n["high"], n["roads"]]],
        install=[["original limits", tool+"pe_engine_limits.py", "restore"], ["install roads", tool+"pe_region_install.py", "install", n["roads"]], ["stage city", tool+"pe_region_complete.py", n["city"], "stage"],  # a release builds on what is installed, so the city waits for its roads
                 ["city in package", rules+"nothing_lost.py", region, "package"], ["install city", tool+"pe_region_install.py", "install", n["city"]], ["people", tool+"pe_zones.py", "install", region], ["second trim", tool+"pe_original_trim.py", n["high"], "after", n["city"]], ["install trim", tool+"pe_region_install.py", "install", n["city"]+"-trim", "--if-staged"],
                 ["road grass", tool+"pe_road_grass.py", n["high"], "--stage"], ["install grass", tool+"pe_region_install.py", "install", n["high"]+"-grass", "--if-staged"], ["make way", tool+"pe_make_way.py", region], ["install way", tool+"pe_region_install.py", "install", region+"-way", "--if-staged"], ["traffic", tool+"pe_paths.py", "install"], ["house shapes", tool+"pe_region_complete.py", n["city"], "map"], ["Real-map", tool+"pe_real_map.py"], ["map data", tool+"pe_map_build.py"], ["plan lines", rules+"plan_proposal.py"], ["gaps", rules+"gap_survey.py"], ["latest map", tool+"pe_latest_map.py"], ["atlas map", tool+"pe_atlas_map.py", "build"], ["pause map", tool+"pe_map_install.py", "install"],
                 ["engine limits", tool+"pe_engine_limits.py", "install"], ["objects", tool+"pe_object_clear.py", n["high"], n["roads"]], ["wetland plants", tool+"pe_wetland_clear.py", n["roads"], n["high"]], ["baseline", tool+"pe_baseline_verify.py"], ["state", rules+"state.py"]])


def adopt(region, anew=False):
    """The region's own settings file, from its draft. What was changed by hand since stays: only new parts are added."""
    draft, n = json.loads((DRAFTS/f"{region}.json").read_text("utf-8")), names(region)
    clean = lambda part: {k: v for k, v in part.items() if k not in DRAFT_ONLY}
    fresh = dict(road_areas={n["roads"]: {**clean(draft["road_area"]), "meets": True}}, highways={n["high"]: {"light": {}, "trim": {"parts": {}}, **clean(draft["network"])}}, region_builds={n["city"]: clean(draft["region_build"])},
                 paths=dict(areas=[dict(area=n["roads"], leave=[], one_way={}, joins={}, raised=n["high"], unbuilt=[], ends=True)]))
    path = OWN/f"{region}.json"
    OWN.mkdir(exist_ok=True)
    if path.exists() and not anew:
        old = json.loads(path.read_text("utf-8"))
        fresh = {k: old.get(k, v) for k, v in fresh.items()}
    path.write_text(json.dumps(fresh, ensure_ascii=False, indent=None, separators=(",", ":")).replace('},"', '},\n"')+"\n", "utf-8", newline="\n")
    needed = [f"{part}: {v}" for part in ("network", "road_area", "region_build") for v in draft[part].get("still_needed", ())]
    print("settings in", path.relative_to(ROOT), "| still by hand:", "; ".join(needed), "|", len(draft["by_hand"]), "pieces no builder makes, listed in the draft")
    return True


# Cities that look alike: where a block stays empty because nothing of its own city fits its ground, these are asked next.
SECOND = {"san-fierro": ("los-santos", "las-venturas"), "los-santos": ("san-fierro", "las-venturas"), "las-venturas": ("los-santos", "san-fierro"),
          "liberty-city": ("carcer-city", "los-santos"), "carcer-city": ("liberty-city", "los-santos"), None: ("los-santos", "san-fierro")}


def second(area, city, own, like, need, paved):
    """The districts of another city that are most like an area, for blocks where nothing of its own city fits."""
    from collections import Counter
    from pe_neighbourhood_plan import cities, usable
    lots, places, _ = cities({city})[city]
    mix = {}
    for v in lots.values():
        mix.setdefault(v["main"]["district"], Counter())[v["main"]["use"]] += 1
    rule = dict(area, city=city, districts=[])
    for d in sorted((d for d in mix if d), key=lambda d: -like(own, mix[d])):
        if sum(v["span"][1]-v["span"][0] for v in lots.values() if usable(v, rule, places, paved)) >= need or len(rule["districts"]) >= 8:
            break
        rule["districts"].append(d)
    return dict(city=city, districts=rule["districts"]) if rule["districts"] else None


def widen(build, roads):
    """Give an area more districts of the same city, the most similar first, when its own have too few buildings for its streets."""
    import pickle
    from collections import Counter
    from math import hypot
    from pe_neighbourhood_plan import cities, rule_book, usable
    from pe_plots import area as size, rings
    rim = pickle.loads((ROOT/f"analysis/regions/{roads}/roads.pickle").read_bytes())["rim"]
    outlines = sorted((r for r in rings(rim) if size(r) < -build["smallest"]), key=lambda r: (round(min(p[0] for p in r)), round(min(p[1] for p in r))))+[[tuple(p) for p in r["ring"]] for r in build["open"]]
    round_ = lambda r: sum(hypot(p[0]-q[0], p[1]-q[1]) for p, q in zip(r, r[1:]))
    paved = {t for c in rule_book()["cities"].values() for t in c["road"]}
    for city in sorted({a["city"] for a in build["areas"]}):
        lots, places, _ = cities({city})[city]
        mix = {}
        for v in lots.values():
            mix.setdefault(v["main"]["district"], Counter())[v["main"]["use"]] += 1
        def like(a, b):
            top = sum(a[k]*b[k] for k in a)
            return top/(sum(v*v for v in a.values())*sum(v*v for v in b.values()))**.5
        for a in build["areas"]:
            if a["city"] != city or not a.get("build", True) or not a["plots"]:
                continue
            a["districts"] = a.setdefault("planned_districts", a["districts"])[:]
            need = sum(round_(outlines[n]) for n in a["plots"])
            have = lambda: sum(v["span"][1]-v["span"][0] for v in lots.values() if usable(v, a, places, paved))*a.get("repeat", 2)
            own = sum((mix.get(d, Counter()) for d in a["districts"]), Counter())
            for d in sorted((d for d in mix if d not in a["districts"] and d and sum(mix[d].values()) > 9), key=lambda d: -like(own, mix[d]))[:4]:
                if have() >= SPARE*need:
                    break
                a["districts"].append(d)
            a["second"] = [r for c in SECOND.get(city, SECOND[None]) if (r := second(a, c, own, like, need, paved))]
            if a["districts"] != a["planned_districts"]:
                print(f"{a['name']}: also copies {', '.join(a['districts'][len(a['planned_districts']):])}")


def sites_of(region):
    """The special places of a region's plan, such as a stadium."""
    import gzip
    path = ROOT/f"data/region-plans/{region}.json.gz"
    return json.loads(gzip.decompress(path.read_bytes())).get("sites", []) if path.exists() else []


FILL = 1200., 26000.  # size of a block between streets that gets houses though the plan left it open


def own_blocks(name, build):
    """The closed outlines between our own new streets, numbered as the planner does. Those of the settings follow."""
    import pickle
    from pe_plots import area, rings
    rows = [r for r in rings(pickle.loads((ROOT/f"analysis/regions/{name}/roads.pickle").read_bytes())["rim"]) if area(r) < -build["smallest"]]
    return sorted(rows, key=lambda r: (round(min(p[0] for p in r)), round(min(p[1] for p in r))))


def plots(region):
    """Number the closed outlines between the built roads and give each to the planned area it lies in."""
    sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
    from pe_settings import save, settings
    from highway_blocks import blocks
    import pickle
    n = names(region)
    build, folder = settings(ROOT, "region_builds")[n["city"]], ROOT/"analysis/regions"
    beside = blocks(pickle.loads((folder/n["roads"]/"roads.pickle").read_bytes()), pickle.loads((folder/n["high"]/"highway.pickle").read_bytes())["lines"]) if (folder/n["high"]/"highway.pickle").exists() else []
    from pe_open_blocks import large
    from pe_roadside import add, strip
    strip(build)  # the places beside country roads are found anew below
    build["open"] = [r for r in build.get("open", ()) if r.get("by") != "highway"]+[dict(ring=r, by="highway") for r in beside]  # land that streets and a highway close together
    from pe_original_blocks import add as original
    known = original(n["roads"], build, pickle.loads((folder/n["roads"]/"roads.pickle").read_bytes()))
    save(ROOT, "region_builds", n["city"], build)
    print(len(beside), "blocks between streets and a highway,", known, "between original streets")
    out = subprocess.run([sys.executable, "-B", "tools/city-rules/plan_to_build.py", "plots", region, n["roads"]], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        print(out.stderr[-1500:])
        return False
    found = json.loads(out.stdout)
    draft = json.loads((DRAFTS/f"{region}.json").read_text("utf-8"))["region_build"]
    for key in ("open", "lowest", "map_file", "street_things"):
        if build.get(key) is None:
            build[key] = draft.get(key, dict(street_things=True, lowest=2.2, map_file=f"{region}.json", open=[])[key])
    if build.get("original_blocks") or build.get("fill_blocks"):  # a finished city has no empty blocks between its streets: houses along every frontage where the land allows
        own = own_blocks(n["roads"], build)
        first = len(own)
        ring = lambda k: own[k] if k < first else build["open"][k-first]["ring"]
        fits = lambda k: build.get("fill_blocks") if k < first else build["open"][k-first].get("by") in ("original", "land")
        size = lambda r: abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(r, r[1:]+r[:1])))/2
        for name, numbers in list(found["open"].items()):
            fill = [k for k in numbers if fits(k) and FILL[0] <= size(ring(k)) <= FILL[1]]
            found["built"].setdefault(name, []).extend(fill)
            found["open"][name] = [k for k in numbers if k not in fill]
        found["open"] = {k: v for k, v in found["open"].items() if v}
    build.setdefault("original_things", True)  # lamps, signs and plants along the original streets as well
    build.setdefault("lot_rise", 3.)  # houses only where the ground differs by no more from their street; steep blocks become slope parks
    build["areas"] = [a for a in build["areas"] if a.get("build", True)]
    for area in build["areas"]:
        area["plots"] = found["built"].get(area["name"], [])
    build["areas"] += [dict(next(a for a in build["areas"] if a["name"] == name), name="open land by "+name, build=False, plots=plots, blocks=[]) for name, plots in found["open"].items()]
    widen(build, n["roads"])
    build["essential"] = [e for e in build.get("essential") or () if not e.get("alone")]
    build["essential"] += [e for e in large(build, sites_of(region)) if e["service"] not in {q["service"] for q in build["essential"]} | set(build.get("stands", ()))]  # stands: large buildings the original has there already
    save(ROOT, "region_builds", n["city"], build)
    print(sum(map(len, found["built"].values())), "plots given to", len(found["built"]), "areas,", sum(map(len, found["open"].values())), "stay open land")
    add(region)
    from pe_old_roadside import add as beside_old_roads
    beside_old_roads(region)  # only where the city's settings have "old_roads"
    build = settings(ROOT, "region_builds")[n["city"]]
    lacking = sorted(c for c in {a["city"] for a in build["areas"]} if not (ROOT/f"analysis/neighbourhoods/{c}.pickle").exists())
    if lacking:
        print("first survey the neighbourhoods of:", *lacking, " (pe_neighbourhoods.py <city>)")
        return False
    return True


def fresh(region):
    """New settings from the draft with the decisions made by hand, small blocks joined and loose ends led on. The old settings are kept."""
    path, old = OWN/f"{region}.json", ROOT/"analysis/regions"/region/"old-settings"
    if path.exists():
        old.mkdir(parents=True, exist_ok=True)
        (old/f"{time.strftime('%Y%m%d-%H%M%S')}.json").write_bytes(path.read_bytes())  # the file never goes missing: other regions read it
    adopt(region, True)
    hand, rules = ROOT/f"tools/city-rules/by_hand/{region}.py", "tools/city-rules/"
    for args in ([str(hand)] if hand.exists() else None, [rules+"plan_layout.py", "apply", region], [rules+"standing_streets.py", region, "--write"], [rules+"merge_blocks.py", region, "--write"], [rules+"bridge_ends.py", region, "--write"], [rules+"near_ground.py", region, "--write"], [rules+"open_ends.py", region, "--write"], ["tools/pe_highway.py", names(region)["high"]]):
        if args:
            out = subprocess.run([sys.executable, "-B", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
            print(out.stdout[-3000:], out.stderr[-1500:])
            if out.returncode and "pe_highway" not in args[0]:  # that run only finds the heights the links go to
                return False
    return True


# Steps that only look: a failed one still blocks the next stage, but the steps after it run too, so that everything wrong is known at once.
LOOKS = {"highway check", "ground moved", "loose ends", "road look", "town look", "city check", "like the originals", "nothing lost", "guard", "objects", "wetland plants"}
MAKES = dict(start=(), fresh=("roads", "city", "stage", "check", "install"), roads=("city", "stage", "check", "install"), city=("check", "install"), stage=("check", "install"), check=(), install=())


def outdated(region, stage, title):
    """A step and all that is made from it: the later steps of its stage and of the stages that build on this one."""
    rows = steps(region)
    own = [f"{stage}: {s[0]}" for s in rows[stage]]
    return own[own.index(f"{stage}: {title}"):]+[f"{later}: {s[0]}" for later in MAKES[stage] for s in rows[later]]


def needed_before(region, stage):
    """The steps that must have passed before a stage may start. Nothing goes into the game with a failed check behind it."""
    before = {"stage": ("roads",), "install": ("roads", "city", "stage")}.get(stage, ())
    return [f"{s}: {step[0]}" for s in before for step in steps(region)[s]]


def on_original_land(region):
    """How many planned houses stand on ground of the original game without the plate they need there (planned before 2026-12-30)."""
    sys.path.insert(0, str(ROOT/"tools"))
    from pe_settings import settings
    file = ROOT/f"analysis/regions/{region}-city/city.json"
    if not file.exists():
        return 0
    build = settings(ROOT, "region_builds").get(names(region)["city"], {})
    if not any(r.get("by") == "land" or r.get("land") for r in build.get("open") or ()):
        return 0
    city = json.loads(file.read_text("utf-8"))
    land = {city["closed"]+i for i, r in enumerate(build["open"]) if r.get("by") == "land" or r.get("land")}
    return sum(l["plot"] in land and not l.get("over") for l in city["lots"])


def kept(region, title):
    """Whether a step of the stage "city" can keep its result: the houses' plan of an earlier run is there."""
    return title in ("plots", "houses") and (ROOT/f"analysis/regions/{region}-city/city.json").exists()


def up_to(rows, last):
    """The steps of a stage up to and with the one named last; all of them without a name."""
    names = [r[0] for r in rows]
    if last and last not in names:
        raise SystemExit(f"No step {last!r} here; the steps are: {', '.join(names)}")
    return rows[:names.index(last)+1] if last else rows


def run(region, stage, again, keep=False, until=None):
    folder = ROOT/"analysis/regions"/region
    folder.mkdir(parents=True, exist_ok=True)
    book = folder/"build.json"
    done = json.loads(book.read_text("utf-8")) if book.exists() else {}
    missing = [k for k in needed_before(region, stage) if k not in done]
    if stage in ("stage", "install") and (n := on_original_land(region)):
        print(f"{stage} not started: {n} houses on the original's own land were planned without a plate under them: run its city step again")
        return False
    if missing:
        print(f"{stage} not started: these steps have not passed since the last change:", ", ".join(missing))
        return 1
    failed, rows = [], up_to(steps(region)[stage], until)
    for title, what, *args in rows:
        key = f"{stage}: {title}"
        if key in done and not again:
            print(f"{title}: done before")
            continue
        for old in outdated(region, stage, title):
            done.pop(old, None)
        if keep and stage == "city" and kept(region, title):
            done[key] = round(time.time())
            print(f"{title}: kept as they were planned; the checks below judge them anew")
            continue
        book.write_text(json.dumps(done, indent=1), "utf-8")  # a step that fails now must not count as passed from an earlier run
        start = time.time()
        if callable(what):
            good = what(*args)
        else:
            log = folder/f"build-{stage}-{title.replace(' ', '-')}.log"
            with open(log, "w", encoding="utf-8") as f:
                good = subprocess.run([sys.executable, "-B", what, *args], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}).returncode == 0
            print("   ", "\n    ".join(v[:200] for v in log.read_text("utf-8", "replace").strip().splitlines()[-(3 if good else 14):]))
        print(f"{title}: {'ok' if good else 'FAILED'}, {time.time()-start:.0f} s", flush=True)
        if not good and title in LOOKS:
            failed.append(title)
            continue
        if not good:
            print("Stopped. Put it right and run the same command again.")
            return 1
        done[key] = round(time.time())
        book.write_text(json.dumps(done, indent=1), "utf-8")
    if failed:
        print("Not passed:", ", ".join(failed), "- put all of it right, then run the same command again.")
    return int(bool(failed))


def main():
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("region")
    parser.add_argument("stage", nargs="?", choices=("start", "fresh", "roads", "city", "stage", "check", "install"))
    parser.add_argument("--until", metavar="STEP", help="pause after this step; the same command without it goes on from there")
    parser.add_argument("--again", action="store_true")
    parser.add_argument("--keep-plan", action="store_true", help="city: keep plots and houses, run only the checks again. For a small change of the roads away from all houses")
    args = parser.parse_args()
    plans = json.loads(PLANS.read_text("utf-8"))
    if args.region == "list" or not args.stage:
        for r in sorted([*plans["regions"], *plans.get("parts", ())], key=lambda r: r.get("wave", 9)):
            book = ROOT/"analysis/regions"/r["id"]/"build.json"
            last = list(json.loads(book.read_text("utf-8")))[-1:] if book.exists() else []
            print(f"round {r.get('wave')}  {r['id']:26} {r['title']:60} {last[0] if last else 'not started'}")
        return 0
    if args.region not in [r["id"] for r in (*plans["regions"], *plans.get("parts", ()))]:  # parts: taken out of a region by split_region.py
        raise SystemExit(f"No region {args.region}; see build_region.py list")
    if args.region in plans.get("later", ()):
        raise SystemExit(f"{args.region} was removed by the owner and waits in later/. To bring it back: later/tools/later.py back {args.region}")
    if args.stage in ("stage", "install") and not plans.get("approved"):
        raise SystemExit('The plan is not approved yet: config/region_plans.json has no "approved": true. Only the owner decides that.')
    from pe_original import whole
    whole(ROOT)
    return run(args.region, args.stage, args.again, args.keep_plan, args.until)


if __name__ == "__main__":
    raise SystemExit(main())
