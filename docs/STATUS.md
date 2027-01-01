# Status

State of 1 January 2027. Update this page after every task; it is the first thing a new session reads.

## Version 1

**Finished, approved by the owner on 2026-12-31, and playable.** It lies in `root/`, with checksums in `config/v1_files.json`. The newest release in it is `fewer-collisions-1`. The Git tag is `v1.0`.

What was built on top of the original mod:

- **Ground and water** for the whole map: 302 km² of land without holes that matter.
- **Towns:** Los Santos extension, Vice City's island town, Southern towns, Right city, Argal town, Left city with Lake town, Jackalope city, Half-built city, Anywhere City, Basin town, and buildings on bare blocks elsewhere. With services, parks, stops, traffic and walkers.
- **Roads:** no paved road outside the original San Andreas ends in nowhere. All kept towns hang on one network, Vice City included.
- **Airfields and stadiums**, a pause map of our own (below), a rectangular map on the screen, own title and loading pictures.

| Kind | Stands | On the pause map | Done |
|---|---|---|---|
| Highways | 433 km | 505 km | 86% |
| Country roads | 695 km | 914 km | 76% |
| City streets | 598 km | 710 km | 84% |
| Off-road tracks | 386 km | 617 km | 63% |
| Railways | 70 km | 184 km | 38% |
| Runways | 34 km | 54 km | 64% |

These numbers were counted before the map run of 2027-01-01, so the roads added on 2026-12-31 may be missing in them. By place: [whole-map-state.md](state/whole-map-state.md). Nearly all missing highways, roads and streets lie in the nine removed regions or were left out for a reason (`config/dropped_lines.json`).

### How sure we are

- **Checked in the game:** 60 places driven or visited in one go on 2026-12-31 without a crash (29 minutes); the owner played it. After the cleanup the game was started again from `root/` and three towns were visited. A fresh clone was set up by the README, passed all tests and computed a correction without installing it.
- **Checked by tools:** all 2,447 files against their checksums, 1,770 of 2,500 collision files, 177,305 of 300,000 objects.
- **Unverified:** save and reload in the new towns, every road driven end to end, all missions of the original story, play for longer than 29 minutes at a stretch.

## What comes next

What earlier work found out for each of these: [FINDINGS.md](FINDINGS.md#what-the-next-work-needs).

Set by the owner on 2027-01-01, in this order. Each one starts only when the owner says so, on its own branch.

### 1. Repair what is known, and what play brings up

- The list is [KNOWN_ISSUES.md](../KNOWN_ISSUES.md). The owner adds places while playing: a screenshot with the pause map open, or the region's number on it, is enough to find a place.
- **Tool:** `tools/pe_patch.py`, small releases only.
- **Good first ones:** NR65 (plants on original roofs), NR69 (eight trees in the air), NR49 (a gap beside a street in Basin town), NR66 (open building sides), NR67 (traffic lines without a road).
- **Still untried:** fences, plot edges and parked cars for the older towns need `pe_patch.py <town> city grass`, both layers together. A trial was stopped before its end, so its result is unknown.
- Activity places missing in the oldest towns, and other unverified places: [FINDINGS.md](FINDINGS.md#for-repairs-objective-1).

### 2. Bring back the removed regions

Nine regions in the north were taken out on 2026-12-30: about 1,113 buildings and 220 km of streets and roads. Their ground is in the game. Plans, settings, tools and the steps to bring one back are in [later/](../later/README.md). The biggest are Central city and West city.

The sea that was to separate them was planned and then left out, so V1 has the old ground there. The steps about the sea in `later/README.md` fall away; check this on the map first.

### 3. Railways

- **State:** 70 of 184 km stand, nearly all original. About 50 km are missing in the kept regions and 26 km in the removed ones; the rest of the difference was cut from the plan.
- **What exists:** the map's lines (`data/design/lines.csv`, names starting with `RL-`), measured rules for rails in the skill `world-connectivity`, a rail survey (`tools/pe_rail_inventory.py`, `tools/road-survey/rail.py`), and the rule that two facing rail ends are joined by a tunnel.
- **What is missing:** a tool that lays track. The game's train paths are `data/Paths/tracks*.dat`; nobody has written one here yet, so running trains are unverified. At 5176, 10792 one line climbs 6.6% between two fixed ends.

### 4. Open the game to new cities

New cities that aren't on the pause map, with their roads into the network and everything a region needs.

- **What exists:** the rules measured from the finished cities ([city-rules.md](rules/city-rules.md)), the planner that lays out blocks and streets (`tools/city-rules/plan_layout.py`, `plan_region.py`), and the whole chain from plan to installed town (`tools/build_region.py`).
- **What is missing:** a way to start from an empty place instead of from the pause map's lines. Then the pause map must be redrawn from the plan (`pe_latest_map.py` already draws what is built).
- **Room in the engine:** about 100,000 more objects, 730 more collision files. Model numbers are the scarcest: see [ARCHITECTURE.md](ARCHITECTURE.md#limits).

## The pause map

Approved by the owner on 2027-01-01, in the `v_atlas` look with soft hill shading. `pe_atlas_map.py` draws it from the game itself: nothing planned is on it. The nine removed regions show what stands there under a grey veil. `pe_map_install.py` puts in three files, `S&S/Cdimages/default/radar.img`, `ProperRadarSA.txd` and the picture `map` in `models/fronten2.txd`, and a script of our own, `CLEO/PE_Map.cs`.

- **The script** changes the running game: each notch of the wheel zooms by a quarter (16 from the nearest to the farthest), the map blends between its sizes, and in the farthest notches, below zoom 800, icons and gang areas are hidden. The player's own marker stays.
- **Measured:** 1.1% of road surface with a line is not drawn as a road, none is drawn that the game lacks.
- **Known limit:** borders between forest, rock, sand and snow follow the corrected drawn map, not each texture of the game.
- **Recorded** in `config/v1_files.json`. The two packs in `archive/` still hold the old map. New ones were not made: `pe_v1.py pack` refuses a folder inside the project, though `CLAUDE.md`, `README.md` and the Git guide name `archive/<version>`. One of them has to change first.
- **Ways back:** `pe_map_install.py back` brings in the map of 2026-12-31 and keeps the script; `restore` brings in the original's map and removes the script.

## Gaps to know about

- **GPS** shows no routes on new roads. Its file `data/pecore_gps_graph.pegg` is only understood at its head.
- **The survey of the original cities** (`analysis/neighbourhoods`, 1 GB) can't be made again exactly: a trial gave 1 of 65 plots and about 3% of ground pieces different, because its inputs were improved later. That is why it is in the work pack. A new survey works, but gives slightly other towns.
- **Rebuilding everything from Git alone** has never been tried and most likely fails: plans and packages in `analysis/` are inputs of later steps. Keep the work pack.
- **The two packs** (game and working data) exist only where the owner keeps them. Keep two copies.
- **192 original models** can't be opened by our reader. They draw in the game.

## Recommended next task

Play Version 1 and collect faults with their positions. Then one repair round on `fix/v1-play-findings`, starting with NR65, NR69 and NR49, and the map run at its end (`CLAUDE.md`, "After a change of the game").
