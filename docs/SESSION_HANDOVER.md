# Session handover

Written 2026-12-27 for a new session with no memory of the earlier ones. Read [direction.md](direction.md) (the owner's rules) first, then this, then [lessons.md](lessons.md) (what works and what doesn't; add to it while building). Details per region are in [context.md](context.md); open small issues are in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).


## Now: building the new regions

On 2026-12-28 the owner gave a new goal: the whole map, built quickly, resembling the finished cities, with the pause map as a guide. [direction.md](direction.md) holds the rules. **The owner approved the whole plan the same day.** Small details are decided without asking.

- **Round 0, the repairs, comes last.** The owner parked it on 2026-12-28 to start on new places. Its finished plans are in `analysis/regions/round-0-ready/`; the state before it is in `analysis/regions/before-round-0/`. Nothing of it is installed.
- **Being built:** Argal town, Southern towns, Right city, Left city, West city and Northern towns: the six regions whose blocks lie on our own ground. How far each is: `tools/build_region.py list`. Next are Jackalope city, Central city and Basin town, also on our own ground. Last come Half-built city, Redland and Anywhere City, whose blocks lie between original streets: they need one more tool.
- **Where the building stands (2026-12-29).** The owner's rule since then: **one city at a time**, each installed, checked in game and corrected before the next starts. Round 0 (repairs of old regions) comes at the very end.
  0. **Now (2026-12-30, 00:15): Argal town, Left city with Lake town, and Jackalope city are installed and seen in game** (79 pictures in `analysis/regions/tour/<region>/`, `_sheet.png`, and `_s0` to `_s2` for Jackalope). The owner made Jackalope the stopping point of that day and **approved all three for now on 2026-12-30**. The game is closed, its limits are installed and the baseline passes.
     **Map viewer (2026-12-30):** the new first view **Missing** in `tools/pe_map_page.py` marks only what is still to build. Its unit tests pass and it was seen in two test pictures; the last change after them (counts beside the switches, finished regions left out of the table) has not been looked at in a browser. The data was refreshed at 00:27. Start it with `world_inspector.py serve`.
     **Next, in this order (the owner, 2026-12-30: go on with the remaining cities; all improvements come at the very end):** (a) before any new city: find and mend the cause of the thin bluish lines at plot edges (NR22, owner's finding) in `pe_yard_ground.py`, with a check in `city` that fails on them; (b) Half-built city (`02`): `roads` passes, then `stage` up to the guard, `city`, `install`; (c) the south of Redland (`10a-redland-south`), the same; (d) one look in game, viewer refreshed and opened again. For (b) and (c) run `track_ends.py <region> --write` and `roads` again first: it now sees dirt roads whose faces point down, and tracks of both regions lie on original roads.
     **For the very end, together with all other improvements (round 0, activity areas in finished regions):** NR22 in the towns already built, and Jackalope city: NR20 (missing textures on original streets), NR23 (incomplete roads and crossings in the sloping part: find the places yourself, the owner does not list them: from the pictures in `analysis/regions/tour/05-jackalope-city/`, such as `e_pit`, `e_ring`, `e_lot`, `town1_above` and `town3_above`, from the scans `pe_ground_holes.py` and `pe_blank_textures.py`, and from a flight in game over every original street and crossing of the slopes before anything is changed), NR21 (gaps in the ground), NR19 (sharp bridge corner).
     Nothing since commit a750e52 is committed: ask the owner.
     New in the tools: services checked before the houses, parks, squares, car parks (`pe_open_blocks.py`), a mall or stadium in a block of its own, even paving on large areas ("banded" in `config/yard_mixes.json`), less memory while a city is staged (`forget` in `pe_region_complete.py`).
     **Memory:** one city at a time, and no map viewer beside `stage`: on 2026-12-29 both were stopped because the PC ran out. An `install` that was stopped goes on with the same command without `--again`.
     **Corrections by hand** go into `analysis/regions/<region>/old-settings/before-curves.json`, are copied over `config/region_settings/<region>.json`, and then `roads --again`. Argal town (04) and Left city (08a) have theirs there.
  1. **Before (2026-12-29, 17:30): Right city is installed (17:12) and looked at in game, and approved by the owner the same day.** Everything up to here was merged into `main` on 2026-12-29 (pull requests 1 and 2); Argal town is on the branch `region/4-argal-town`. 29 pictures in `analysis/regions/tour/08b-right-city/`: joints, passages below the highways (cars drive through), streets and towns are right; nothing had to be corrected after the install. The airport, rails and tunnels of the region are not built.
     **Southern towns** was approved the same day. Two faults found there afterwards are in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md) as NR12 (a country road blocked below the highway at 6803, -5979) and NR13 (two buried trailers).
     **Owner's new rules for every city from now on** ([direction.md](direction.md)): trucks fit below every bridge; complete cities with shops, food, fuel, parks, car parks, malls; small stops and farms along highways and country roads. Done in the tools: the clearance and the essential buildings. Also done: **communities beside the country roads** (`tools/pe_roadside.py`, part of `city`; kinds and distances in `config/roadside_communities.json`) and poles, lamps, signs and billboards along country roads and highways (`beside_roads` in `pe_street_things.py`). **Still to make, before Argal town is built:** parks, squares and car parks on open blocks (their kinds are in the plan's `open_blocks`, nothing builds them yet), and the copier for whole places (`data/city-rules/special.json`: farms, stadium, station, mall). Argal town and Left city need `roads --again` first: Argal for the new clearance below highways, Left city because Right city's install changed the ground they share. The finished regions get theirs in the last pass: [region-plan.md](region-plan.md).
     **New tools:** `pe_look.py` (measures and draws before installing, last step of `roads` and `city`), `pe_passes.py` (highways climb over streets), `unjogged` in `pe_curves.py`, `buried` in `pe_neighbourhood_plan.py`, `into` in `pe_street_things.py`, views below highways in `tools/game-check/places.py`. The saved city plans of all later regions were made before `buried` and `into`: run `city` again for each.
     **Earlier plan: Argal town, then West city.** They were installed once, then taken out to get the same corrections. For each: `roads` (its first step now is `pe_curves.py`), `city`, `stage`, `install`, look in game (`tools/game-check/places.py`), correct, then the next. About 15 to 25 minutes each if nothing fails. In a trial run Argal town keeps its 121 junctions; West city has not been tried with the junction count. Copy the region's settings file aside before the first `roads`: roads marked `"curved"` are not fitted again, so a changed `pe_curves.py` needs the old file.
     **New owner rule for all further cities:** a changing ground round the houses (`pe_yard_mix.py`, `config/yard_mixes.json`, [direction.md](direction.md)); `city` applies it on its own. The Real-map shapes of Argal town and West city wait in `analysis/real_map/waiting/`; their install writes new ones. The ground rule was tried on the saved plans of Southern towns, West city and Argal town (every check passes, nothing saved or installed); it has not been seen in game yet, so look at it closely in Right city. The pause map inside the game still draws Argal town and West city until the next install.
     New tools of that day: `pe_curves.py` (real bends; `"own_bends"` in a road area keeps a steep road as it is), `pe_wetland_clear.py` (our wetland plants off the roads), `swung` in `pe_highway.py` and `turn` in `pe_interchange.py` (round joints and slip lanes), `on_road` in `pe_neighbourhood_plan.py`.
     The game stopped while loading from 2026-12-29 00:26 until the limit of placed objects was raised (`tools/pe_engine_limits.py install`; `restore` undoes it). It loads again. Reading a crash: `analysis/phase6_working_game/ProjectEagle_crashes/`, the older of two logs a minute apart; the second is the usual one at closing.
  2. **Then Left city:** roads, plots and houses pass; `city` goes on with its check, then `stage`, `install`.
  3. **Parked until their turn:** Northern towns (roads pass); Jackalope city (`roads` again after Left city, about 14 shared border ends); Central city (OR-7C4YK now leads to the Northern towns, so `fresh`, `roads`, `city` again after them); Basin town (decisions in `by_hand/07-basin-port-shore.py`; `ground moved` still names OR-RFEM5+, TR-GCNNB+, CR-PJ5JQ, OR-K36NM and TR-WZ9ZB).
  4. `fresh` must not be run on `08b-right-city` or `04-argal-town`: their last corrections are only in the settings files.
  5. **Blocks between original streets** (Half-built city, Jackalope city, Redland, Anywhere City): done by `pe_original_blocks.py`; set `"original_blocks": true` in the city's settings. Run `tools/city-rules/track_ends.py <region> --write` before `roads` where original roads stand already.
- **Order of a region:** `fresh`, `roads`, `city` (these three beside other regions), then `stage` and `install`, one region at a time. `install` refuses to start until everything before it has passed.
- **Hand decisions** are in `tools/city-rules/by_hand/<region>.py`; `fresh` applies them. Right city is the exception: some of its corrections are only in `config/region_settings/08b-right-city.json`, so don't run `fresh` on it. Argal's settings are final as well.
- **The plan:** 12 regions in 5 rounds, [region-plan.md](region-plan.md); one page each in [region-plans/](region-plans/README.md); in the viewer under "New map".
- **How to build:** skill `build-region`, or [build-procedure.md](build-procedure.md). One command per stage: `tools/build_region.py`.
- **Not made yet:** rail layer, tunnels, zones and people, whole sites, traffic stops.
- **Git:** `main` holds everything up to Right city. Commit, push and merge only when the owner asks. `main` is the default branch on GitHub since 2026-12-29.

## Vice City

**Current region: Vice City** (branch `region/3-vice-city`). Built and installed 2026-12-28; waiting for the owner's one test in game. Not committed. What comes next is above.

- **Built:** streets of the island town, harbour island, southern village and golf blocks (`vice-island`, 10 km); highways, cloverleaf, long bridges and links (`config/highways.json`, 14 km, on pillars or banks, nothing cut); 238 Vice City buildings with plots, plants and lamps (`vice-island-city` in `config/region_builds.json`); traffic and walkers; Real-map in the pause menu.
- **Installed in this order:** `vice-island`, `vice-island-city`, traffic, map, `vice-island-city-trim`, `vice-highways-grass`. Undo in reverse order.
- **To rebuild from the start:**
  1. `pe_highway.py vice-highways`, `pe_highway_check.py vice-highways`, `pe_road_cut.py vice-island`, `pe_original_trim.py vice-highways`, `pe_road_cut.py vice-island --stage`, then `pe_region_install.py install vice-island`.
  2. `pe_neighbourhood_plan.py vice-island-city`, `pe_region_complete.py vice-island-city check` and `stage`, install.
  3. `pe_original_trim.py vice-highways after vice-island-city`, install `vice-island-city-trim`.
  4. `pe_road_grass.py vice-highways --stage`, install `vice-highways-grass`.
  5. `pe_paths.py install`; `pe_region_complete.py vice-island-city map`, `pe_real_map.py`, `pe_map_install.py install`.
- **Different from the pause map on purpose:** the downtown link goes round the south, over a walled yard, to 14399, -6835, because a tower stands on the drawn line; the airport link curves to 13302, -7792. The Real-map shows both.
- **Seen in game:** views of every part; east highway through the cloverleaf, the main link and the turn over the town bridge driven; the west highway, swamp, canal, airport and downtown links not driven; cars keep to their lanes.
- **Not built:** off-road tracks in the swamp, the small club loop. Open points are VC1 to VC5 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

## Where things stand

- **Goal:** the whole map, connected end to end and resembling the finished cities, by reusing what the game already has. The pause map is a guide.
- **Step 1 of 3 (terrain and water) is finished for the whole map and approved by the owner.** Since 2026-12-27 everything else is built region by region: roads, rails, buildings, objects and traffic together.
- **Map:** 302.0 km² of mapped land, 299.3 finished (99%). A fine scan finds 0.39 km² with no surface at all, in 1,150 slivers; the largest is about 0.006 km².
- **Approved by the owner:** tracker numbers 1 to 29, terrain and water, number 30, the road pilot, and number 31, region 1's city. The tracker is `config/region_status.json`.
- **Left to build:** no terrain. Twelve regions of roads and city, in the rounds of [region-plan.md](region-plan.md).
- **Installed in the working copy, oldest first:** Argal terrain, Argal water, bay terrain, bay water, inner-gaps terrain, inner-gaps water, north-east terrain, north-east water, Los Santos extension terrain, Vice City gaps terrain, south pilot terrain, south pilot water, then terrain and water for south stages 1, 2, 3, 4, 5a, 5b and 6, then the south borders terrain and water, then Central city and Farm belt terrain and water, then `north-cape`, `north-snow`, `north-runway`, `north-green`, `north-west-coast` and `east-shore`, `missing-textures`, `inner-gaps-2`, `inner-gaps-3`, `inner-gaps-4`, `sea-floor`, `water-tidy`, the road pilot `los-santos-coast`, the city `los-santos-city`, then the Vice City releases listed above. Only the newest can be undone, so undo in reverse order. The baseline has 20,536 files, with the Real-map and the traffic points; all were verified on 2026-12-27.
- **Branch:** `region/3-vice-city`, started from `main` once region 1 was merged and tagged `region-1`. Rules: [git-workflow.md](git-workflow.md).

## Finished: region 1, the Los Santos extension

**The owner approved [region-plan.md](region-plan.md) on 2026-12-27.** Regions are now built complete, one at a time. Region 1 stands on the road pilot `los-santos-coast`, which the owner approved with the plan. The city, traffic and Real-map are installed (tracker number 31); **the owner approved them on 2026-12-28.** **Read its first section, "Ground plan: reuse first": existing parts come before our own work, the pause map is only a reference, and the Real-map records what is really built.**

**The owner refused the first city on 2026-12-27** because buildings looked randomly placed; roads, traffic and the rest were fine. The owner agreed to place by neighbourhood ([direction.md](direction.md)) and to redo region 1's buildings before region 2. The owner then found floating objects, unfinished-looking and askew buildings in the second city, and asked to match the terrain of both places and to place each building on its own. They liked most of the third city but saw misplaced fences and mixed or broken ground, so since 2026-12-28 houses, ground and fences are made separately and in layers ([direction.md](direction.md), "House, ground, fence"). The fourth city is installed: 160 houses, each on a plot planned for its place. Shopping streets take shops from four similar districts. Its plan page is `analysis/regions/los-santos-city/plan/index.html`. Traffic is unchanged. What is left out is in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md) under LC1 to LC5.

To build a city on finished roads, in this order, with the game closed for installs:

1. Read the source city: `tools/pe_neighbourhoods.py <city>`. A new city needs its roadway and pavement textures in `config/neighbourhoods.json`. Then add the region's `areas` to `config/region_builds.json`: which real neighbourhood each plot copies, and the buildings it must have.
2. Once for each source city: `tools/pe_house_study.py <city>` measures its paths, drives and fences; put the results as `plots` and `fences` in `config/neighbourhoods.json`, only with solid textures. `tools/pe_neighbourhood_plan.py <region>` then plans in layers: houses, plots (`pe_house_plots.py`), fences, plants, lamps (`pe_layers.py` checks each pair). It plans the city and `tools/pe_plan_page.py <region>` shows it beside the real places. The owner no longer has to approve that page first. Then `tools/pe_region_complete.py <region> check` and `stage`.
3. `tools/pe_region_install.py install <region>`.
4. `tools/pe_region_complete.py <region> map`, `tools/pe_real_map.py`, then `tools/pe_map_install.py install`.
5. Add the area to `config/paths.json`, then `tools/pe_paths.py dry-run` and `install`. `restore` puts the original traffic back.
6. In game: `tools/game-check/visit.py`, `traffic.py` and `drive.py`.

To change an installed city, roll it back first: a release can't be staged twice.

Next steps:

1. The owner looks at region 1. Fix what they find.
2. Region 2 only after their yes.

The plan allows starting the game for the traffic test and the quick look in each region. For anything else, ask first.

About the roads:

- The rules are the `world-connectivity` skill, [direction.md](direction.md) and [terrain_for_routes.md](terrain_for_routes.md). Missing roads and rails are in the map viewer: [map-viewer.md](map-viewer.md). Show all map results there. It was running at http://127.0.0.1:8765/ from the last session; check whether it still answers before starting one.
- To build roads: add an area to `config/road_areas.json`, then run `tools/pe_road_cut.py <area> --stage`, `tools/pe_terrain_guard.py <area>` and `tools/pe_region_install.py install <area>`. Look at the result through `tools/pe_preview.py`.
- Rows marked "roads" in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md) are done with their region.
- Still missing: joins on original ground, long and curved bridges, rails, tunnels, interchanges and trails over original land.

The roads, the city survey and this plan were committed on 2026-12-27 as three commits. Leave `public/` and the owner's screenshots alone.

The pause map was corrected on 2026-12-27, and the new picture is installed in the working copy:
- 333 of 9,216 images in `radar.img` changed, 6 of them for region 1's Real-map. `tools/pe_map_install.py restore` puts the original back. It is separate from the releases, so it can be undone at any time.
- The viewer and `tools/road-survey` read the corrected picture while it is installed.
- **The terrain tools (`pe_region_terrain.py`, `pe_world_survey.py`, `pe_pause_map_image.py`) still read the old picture,** because finished regions were built from it. New terrain in the corrected areas needs the new one.
- Seen in game on 2026-12-27: the blip is on the road at one place in each of the six corrected areas. Pictures are in `analysis/regions/tour/mapcheck`, `pilot` and `drive`.

What the pilot taught:
- **Ground plans rebuild byte for byte,** so the cut is made in the plan and only touched tiles are replaced.
- **Two mapped points closer than 7 units are one junction.** Kept apart, their surfaces overlap and the cut fails.
- **Los Santos ends in a wall about 2 high** behind its promenade. Roads cross it on a ramp laid over the original models.
- **Textures differ in direction.** `tar_1line256hv` runs sideways and `dirttracksgrass256` shows the full width. See `TURNED` and `FULL` in `pe_road_mesh.py`.
- **The pilot's map lines are kept** in `analysis/regions/<area>/lines.json`, because the viewer renames lines once they are built.
- **Upright kerb faces are in the collision** and must be left out when comparing it with the drawn surface.

Commit only when the owner asks.

What the water taught:
- **The pause map shows blue where the game has no water.** Before this, the sea along the whole east coast and several rivers had no surface at all. `tools/pe_sea_floor.py report` measures it.
- **The engine stores each water corner once and holds 15,200.** Water can lie unseen under solid land, so pieces may be large there; `water-tidy` uses this.
- **On low beaches the water must run on until the ground rises out of it.** Stopping at the map's shoreline leaves square steps.
- **Some original objects sit 1,000 units below ground.** Ignore anything under -110 when looking for a bottom.

What the north taught:
- **The engine's water list holds 9,999 entries.** A rectangle costs one entry for every 500-unit block it shares, plus an end mark. Above the limit the game draws grey spikes in the sky or a black screen. The check rule "water list has room" warns; `tools/pe_water_release.py water-tidy` repacks all added water. Keep `water-tidy` the newest release: after adding water, roll it back, install, and run it again.
- **Models without a texture file never draw but still collide.** 53 dictionaries of the Anneland maps have names too long for an archive. `tools/pe_missing_textures.py` draws copies; stand-ins are in `config/missing_textures.json`. Install it before the gap sets, or fills flicker through the airport paving.
- **The survey counts floors classed as buildings as missing,** and saved plans as finished even when they are not installed.
- **192 original models cannot be opened by our reader but do draw in game** (`game_grap`, `game_cye`). Seen in game: the ground there is solid.
- **A scan for bare ground must count steep and downward faces,** or cliffs look like holes. `tools/pe_ground_scan.py scan` does it.
- **Use the neighbour's own texture file beside old cliffs** (`config/recipes/cliff-shore.json`). Pale rock beside dark cliffs looks like broken shards.
- **A camera below the ground sees through it.** Check the height with `tools/pe_ground_scan.py at x,y` before calling something a hole.
- **Never start an install or packaging step until the previous one has ended.** Wait on the process, not on text in a log.
- **`firm` cities** keep a fixed height that roads must join; use it for runways.

What the south taught:
- **Border finder:** blended ground is stored several times over. Count each triangle once, or borders with it are missed and slits appear.
- **Finish with a border pass.** Collect the blocks that still have gaps and build them as one last small region (`south-seams`).
- **Counting gaps:** include the older flat ground the project generated before the pilot, or it shows up as false gaps.
- **Small islands need `bold`,** or the shore rule flattens their hills. Measure positions from the map colours, not from a scaled picture.
- **Compare planned heights with the approved concept before installing.**
- **Roads set the heights.** Measure how high the mapped roads can climb before choosing town and peak heights.

**Model numbers in use:** 35394 to 35822 (nearly full; the road pilot has 35714 to 35745), 46396 to 48011, 18631 to 19836, 11682 to 12395 (runway mountain to east shore), 12396 to 12619 (missing textures), 42983 to 49452 where free (`sea-floor`), 12620 to 14190 where free (`inner-gaps-4`), 15065 to 15938 (`inner-gaps-2` and `-3`). Free: 19837 to 19999, 15939 to 15999, 14191 to 14382; untested: 64922 to 65535, 40070 to 40669, 49423 to 49999. The collision writer stores only 16 bits.

## How a region is built

To repair or update something, start with [terrain_toolkit.md](terrain_toolkit.md): which tool fits which problem, recipes, and traps. `tools/pe_region_stage.py` runs most of the steps below in order.

Run from the project root. Set `$python = 'C:\msys64\ucrt64\bin\python.exe'` and use `-B`. The north-east is the best example. Plan in stages of about 5 to 15 km².

1. **Look:** `tools/pe_pause_map_image.py` for map pictures, `tools/pe_world_survey.py` for what is missing (about 35 seconds).
2. **Settings:** add the region to `config/regions.json` and a recipe in `config/recipes/`. Add it to `config/region_status.json` as "proposed" and run `tools/pe_region_map.py`.
3. **Plan land:** `tools/pe_hill_region.py <region>` (5 minutes for 14.6 km²; `--same-survey` about 3). Look at `analysis/regions/<region>/preview.png` beside the map.
4. **Plan water:** `tools/pe_water_plan.py <region>`. It can run at the same time as step 3. It writes the pieces into `config/regions.json`.
5. **Package and check:** `tools/pe_region_release.py <region>`, then `tools/pe_region_check.py <region>`.
6. **Find holes:** `tools/pe_region_holes.py <region> x,y,size ...` draws them in red and lists separate waters, which shows broken rivers.
7. **Install:** close the game, then `tools/pe_region_install.py install <region>` (terrain, then water, each verified). Undo with `rollback`.
8. **See it in game once:** see below. Fix what matters in one go; put small things in the issues file.
9. **Finish:** update the tracker, `config/fly_checkpoints.json` (then `tools/pe_fly_mod.py install`), `context.md`, `KNOWN_ISSUES.md` and this file. Rerun the survey and the tests.

Settings in `config/regions.json` for a hill region:

| Key | Meaning |
|---|---|
| `box`, `cells_of` | Area, and a point inside the missing land to fill. `null` fills everything inside `within`, for separate islands |
| `leave` | Boxes to leave out, for a later stage. Leaves a cut edge until that stage is built |
| `also` | Boxes the survey counts as finished but that have empty pockets to fill |
| `level`, `pads` | Boxes where grey means paving, not rock; and boxes to flatten, with a height |
| `channels` | Water hidden under roads on the map: x0, y0, x1, y1, half width |
| `within`, `without` | Stage borders as outlines of points |
| `cities` | Name, height and outline of each level city or airport site. With `null` as height it keeps its neighbours' level |
| `field_angle` | Turns the crop plots of a recipe with `fields`, in degrees |
| `climbs` | Long even rises: x0, y0, height, x1, y1, height, and an outline |
| `bold` | Outlines where hills may rise close to the shore, for small islands |
| `sea` | Extra boxes of open sea for the water plan |
| `ignore` | Original placements to disregard, such as a sea wall hidden under a road |
| `wetland` | Swamp plants and trees per km² and where: the darkest green everywhere, `boxes` for whole areas, `greens` for places where lighter green is swamp too |
| `donors` | Finished ground whose small shapes are borrowed |
| `water_area` | Boxes and seed points for the water plan |

## Looking in game

- `tools/pe_game_tour.py launch --wait 45` prints the process id. Usually it goes straight into the world after 40 to 70 seconds; close the notice with `keys <pid> space`. If it says "still loading", the intro is playing: run `begin <pid>` to start a new game.
- `tools/pe_region_views.py <pid> <region> places.json` takes aimed screenshots and makes one sheet in `analysis/regions/tour/<region>/_sheet.png`. It sends real key presses, so the game must stay in front.
- `tools/game-check/places.py <region> [districts]` chooses the viewpoints of a built region (largest groups of houses from the street and from above, highways, narrow bridges) and writes `analysis/regions/tour/<region>/places.json` for `pe_region_views.py`.
- `tools/pe_game_tour.py close <pid>`. Close only a game you started. Then check that `CLEO/MapTeleporter.ini` in the working copy equals the one in `game/`.
- Driving a road (`tools/game-check/`, routes and logs in `analysis/game-check`):
  1. `route.py <area> <name> x,y x,y` plans the drive. Highway, streets, south and north of the pilot are saved.
  2. `car.py <pid> x y z angle` takes the player there and into a car. Without a place it only gets into the nearest car.
  3. `drive.py <pid> <name>[:back] 15 [metres for pictures]` drives and prints jolts, health and frame rate.
  4. `sheet.py` puts the pictures on one sheet. `visit.py` is `pe_region_views.py` with the frame rate.
- A typed phrase calls up a car. Avoid phrases with a B: that key freezes the player in a pose, and B again releases them.
- Teleports sometimes land in the wrong place. If it keeps happening, restart the game.
- The pilot, for comparison: usually 80 to 110 frames per second, with three single-frame dips to 23 to 31. The highway east with its bridge, the streets with the river bridge and all four joins were driven. The second highway bridge, the dirt track and most side streets were not.
- By hand: O starts the flying carpet and J goes through the checkpoints.
- A crash report in `std.data.dll` when the game closes is normal and was there before this work.
- The camera has a warm haze in the morning, so colours in screenshots look browner than they are.

## Lessons that cost time

- **Roll back before replanning.** The region's own installed ground counts as finished otherwise. The planner refuses, but packaging tools don't.
- **The survey counts saved plans as finished.** Before a full replan of a region, move its `plan.pickle` away and rerun `pe_world_survey.py`.
- **Install each stage before planning the next.** A plan joins only to ground that is installed. Plans made ahead overlap each other instead of meeting.
- **Original sea bed (`seabed_...`) lies 30 to 80 below mapped land.** It must be ignored under land, or it leaves pools and holes.
- **Original cliffs and walls continue underground.** Joining their feet drags land below the sea, so planning cuts them at 1.5 above the water.
- **Roads drawn over rivers hide the water** and can split a river or remove a narrow one. Check the list of separate waters, then add `channels`.
- **Textures:** names with blend, trans, mix or edge make stripes when repeated. Textures with few smaller versions turn black in the distance. The dictionary `argalcode` holds the ground textures in use.
- **Wait for the world before the screenshot tour.** The log says "world init" while the screen is still black or in the menu. Take one `look` first.
- **Yellow-green river water in morning shots is the sun's reflection,** not a missing surface. Check `data/water.dat` before adding water.
- **Bridge decks are not ground edges.** The tools detect raised pieces; land runs under them.
- **Planned water in `config/regions.json` counts as existing** even before it is installed. Delete the region's `water` list before planning its water again.
- **Python scripts in Git Bash** need relative or `C:/` paths, not `/c/...`.
- **`analysis/project_eagle_world.sqlite`** indexes only the original game, never what was built since.

## Working with the owner

- Get a clear yes for each region or stage before building. Propose with a marked map picture and plain words.
- When asking for approval, put one plain question at the end.
- Commit and push only when asked. The owner is the sole author: no co-author line and no AI attribution in commits or pull requests. Force-push only with approval.
- Never change `game/`. Never commit anything from `game/` or `analysis/`. Bullworth stays unconnected by road.
- Don't rebuild for small issues beside existing development. Terrain we build ourselves must be essentially complete.
- Keep commands short: run independent slow steps at the same time.
- Keep the project and the owner's details out of requests to outside services.

## Not decided yet

- Which licence the README should name.
- Whether the public GitHub repository should be private.
