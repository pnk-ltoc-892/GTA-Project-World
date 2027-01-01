# Terrain toolkit

How to survey, build, repair and undo terrain, and what each tool is for. Written 2026-12-26, when terrain for the whole map was finished. Where things stand is in [STATUS.md](../STATUS.md); the owner's rules are in [direction.md](../rules/direction.md).

Run everything from the project root with `$python = 'C:\msys64\ucrt64\bin\python.exe'` and `& $python -B <tool>`. The game must be closed to install or undo.

## Latest survey (2026-12-26)

| Measure | Result |
|---|---|
| Mapped land | 301.96 km² |
| Finished | 299.25 km² (99%) |
| Called missing by the survey | 2.71 km², nearly all original beach, swamp or river bed under water |
| Really bare, by the fine scan | 0.39 km² in 1,150 slivers; 193 have three points or more, the largest is about 0.006 km² |
| Water near land without a bottom | None |
| Mapped water without a surface | 0.04 km² of specks |
| Water list | 8,613 of 9,999 entries; 12,742 of 15,200 corners |
| Installed files | 20,103, all verified |

## Which tool for which problem

| You see or want | Use |
|---|---|
| How much of the map is finished | `pe_world_survey.py` (40 seconds; writes `world.png` and `world.json` to `analysis/region_boundaries`) |
| Real holes, anywhere or in one area | `pe_ground_scan.py scan [--box x0 y0 x1 y1]` (whole map: 75 seconds) |
| What is at a point, and which model | `pe_ground_scan.py at x,y` |
| Holes or broken rivers in one planned region | `pe_region_holes.py <region> x,y,size` |
| A new region, or a region built again | `pe_region_stage.py plan`, then `build` |
| Take a region out again | `pe_region_stage.py undo <region>` (newest release first) |
| Many small holes | `pe_ground_scan.py scan --write inner-gaps-5`, then `pe_inner_gaps.py` (steps below) |
| Water you can't swim in, missing sea, or no bottom under it | `pe_sea_floor.py survey`, then `report` (steps below) |
| Grey spikes in the sky, or a black screen | Water list overflow: `pe_water_release.py water-tidy` |
| Sky where solid ground should be, but the player stands on it | Texture file missing: `pe_missing_textures.py` |
| Ground flickers | Two surfaces at one height: `pe_ground_scan.py at x,y`, then replan the fill |
| See it in game | `pe_game_tour.py` and `pe_region_views.py` |
| Files changed by accident | `pe_baseline_verify.py` |
| Everything still works | `pe_run_tests.py` (20 seconds) |

## Recipes

### Build or rebuild a region

1. Add it to `config/regions.json` and `config/region_status.json`, and choose or write a recipe in `config/recipes/`. The settings are listed in the handover.
2. If it is installed, undo it first. Newer releases have to come off before it, in reverse order.
3. `pe_region_stage.py plan <region>`, then look at `analysis/regions/<region>/preview.png` and the printed report.
4. `pe_region_stage.py build <region>`.
5. Put back whatever was taken off, in the order given in the handover. Regions: `build`. Other releases: package again with their own tool, then `pe_region_install.py install <name>`. `water-tidy` always goes last.
6. Look at it in game, then finish as the handover describes.

### Fill small holes

1. Roll back `water-tidy` only if the fills add water; otherwise add them on top.
2. `pe_ground_scan.py scan --write inner-gaps-5` writes `config/inner_gaps_5.json`.
3. Add `inner-gaps-5` to `config/regions.json` with a title and the recipe `inner-gap`.
4. `$env:PE_GAPS = 'inner-gaps-5'`, then `pe_inner_gaps.py plan`, `review`, `stage`, `check`. Use `plan --only name name` to replan a few.
5. `pe_region_install.py install inner-gaps-5`. Staging takes about 9 minutes for 120 fills.

Free model numbers for this: 14191 to 14382, enough for about 95 tiles. Raise the range in `pe_inner_gaps.py` if a set needs more.

### Add or repair water

`pe_region_stage.py build` plans a region's water by itself. The check rule "water list has room" fails above 9,999 entries. Then run `pe_water_release.py water-tidy` and `pe_region_install.py install water-tidy`. Water boxes use multiples of 4.

### Give water a surface and a bottom

1. Roll back `water-tidy`, then `sea-floor` if it is installed. Both must be out, or the survey sees the old bottom as finished ground.
2. `pe_sea_floor.py survey`, then `plan`. Look at `analysis/regions/sea-floor/depth.png`: pale is shallow, dark is deep, grey-blue was there before.
3. `pe_region_release.py sea-floor`, `pe_region_install.py install sea-floor`, then `pe_water_release.py water-tidy` and `pe_region_install.py install water-tidy`.
4. `pe_sea_floor.py survey` and `report` again show what is still missing.

The bottom reaches 600 units from every coast and fills bays completely. Depths come from the original cities: hilly shores like San Fierro bay (18 at the shore, 45 at 100 units), flat shores like Vice City (6 at the shore, 15 at 300). Ponds above sea level are listed under `ponds` in `config/regions.json` with a box and a level. The box may run into the banks, but nothing lower than the level may lie inside it.

### Bring back invisible objects

`config/missing_textures.json` names the map area and a stand-in for each lost texture. Models with this fault have no `txd_id` in the table `model_binding` of `analysis/project_eagle_world.sqlite`. The `carcer` area still has 51 such subway props.

### Look in game

1. `pe_game_tour.py launch --wait 25`, note the process id, then `begin <id>` to get past the menu.
2. Write places as `[["Name", x, y, yaw, pitch, climb]]`. Yaw 0 is north and positive turns west. Climb is in **seconds**, about 1. A seventh value gives the ground height, for releases without a terrain plan.
3. `pe_region_views.py <id> <region> places.json` makes `analysis/regions/tour/<region>/_sheet.png`, about 20 seconds a place.
4. `pe_game_tour.py close <id>`. Then check that `CLEO/MapTeleporter.ini` still is the original again (the tool compares it and says so).

## All terrain tools

| Tool | What it does |
|---|---|
| `pe_world_survey.py` | Compares the pause map with all ground, in 62.5-unit cells |
| `pe_ground_scan.py` | Fine scan for bare land; surfaces at a point; writes fill lists |
| `pe_pause_map_image.py`, `pe_region_map.py` | Pictures of the pause map; the numbered map and `regions.md` |
| `pe_region_stage.py` | Runs the steps below in order for one region |
| `pe_hill_region.py` | Plans land: shores, hills, cities, fields, tracks, cover |
| `pe_region_terrain.py` | Shared planning code: map colours, rims, smoothing, triangles |
| `pe_region_surfaces.py` | Reads original ground: faces, edges, water, height lookup (`Bins`) |
| `pe_water_plan.py`, `pe_water_release.py` | Plan water; package it, repack it, count the water list |
| `pe_sea_floor.py` | Missing water surfaces and solid bottoms for sea, lakes, rivers and ponds |
| `pe_wetland.py` | Swamp plants and trees |
| `pe_inner_gaps.py` | Plans, reviews, packages and checks many small fills |
| `pe_region_release.py`, `pe_region_check.py` | Package a region; check the package itself |
| `pe_road_cut.py`, `pe_road_net.py`, `pe_road_mesh.py` | Build the roads of one area: lines and heights, road surface, cut into the ground, package with `--stage` |
| `pe_terrain_guard.py` | Compares the packaged ground before and after a road release |
| `pe_tile_release.py` | Swaps single ground tiles in a new release |
| `pe_map_correct.py`, `pe_map_install.py` | Correct the pause map picture where it is drawn off its place; install it (`--working`) or restore the original |
| `pe_preview.py` | Draws textured views without starting the game |
| `pe_region_install.py` | Install or roll back, with every file verified |
| `pe_missing_textures.py` | Draws original models whose texture file is lost |
| `pe_route_crossings.py` | Lists mapped roads and rails over water, with length, depth, bank heights and whether a deck exists |
| `pe_region_holes.py` | Pictures of holes; list of separate waters |
| `pe_game_tour.py`, `pe_region_views.py`, `pe_fly_mod.py` | Start the game; aimed screenshots; the flying carpet and its checkpoints |
| `pe_run_tests.py`, `pe_baseline_verify.py` | All tests; file check |

Settings live in `config/`: `regions.json` (regions), `recipes/` (ground types and shapes), `heights/` (approved heights), `inner_gaps*.json` (fill lists), `missing_textures.json`, `region_status.json` (tracker), `fly_checkpoints.json`.

## Reading the checks

A failed rule is not always a fault. These were accepted after looking in game:

- **Steps and unjoined edges** where new land meets old walls, quays and cliff tops.
- **Too high below bridges** at original ramps.
- **Steep routes**, to be solved when roads are built.
- **Overlaps in `pe_inner_gaps.py check` after the set is installed:** it meets itself. Check before installing.

These must always pass: collision matches what is drawn, no doubled triangles, model numbers are free, engine limits, water list has room. Holes must be none or explained.

## Traps

- **Order matters.** Plans join only to what is installed. Never start a step before the previous install has ended.
- **The survey counts a saved plan as finished land,** installed or not. `pe_region_stage.py plan` removes the region's old plan first.
- **The survey calls floors that count as buildings missing.** The fine scan does not.
- **192 original models can't be opened by our reader, but the game draws them.** Don't fill there.
- **A camera under a hill sees sky.** Check the ground height with `at` before calling it a hole.
- **Beside old cliffs, use their own texture file** (see `config/recipes/cliff-shore.json`).
- **Never edit `game/` or `root/` by hand.** Every change is a release that can be rolled back.

## Working notes on the owner's PC

`analysis/proposals/` holds the concepts and one-off scripts of each stage. It is not in Git. Everything worth reusing has been moved into `tools/`.

## How a terrain region is built

`tools/pe_region_stage.py` runs most of the steps below in order.

Run from the project root. Set `$python = 'C:\msys64\ucrt64\bin\python.exe'` and use `-B`. The north-east is the best example. Plan in stages of about 5 to 15 km².

1. **Look:** `tools/pe_pause_map_image.py` for map pictures, `tools/pe_world_survey.py` for what is missing (about 35 seconds).
2. **Settings:** add the region to `config/regions.json` and a recipe in `config/recipes/`. Add it to `config/region_status.json` as "proposed" and run `tools/pe_region_map.py`.
3. **Plan land:** `tools/pe_hill_region.py <region>` (5 minutes for 14.6 km²; `--same-survey` about 3). Look at `analysis/regions/<region>/preview.png` beside the map.
4. **Plan water:** `tools/pe_water_plan.py <region>`. It can run at the same time as step 3. It writes the pieces into `config/regions.json`.
5. **Package and check:** `tools/pe_region_release.py <region>`, then `tools/pe_region_check.py <region>`.
6. **Find holes:** `tools/pe_region_holes.py <region> x,y,size ...` draws them in red and lists separate waters, which shows broken rivers.
7. **Install:** close the game, then `tools/pe_region_install.py install <region>` (terrain, then water, each verified). Undo with `rollback`.
8. **See it in game once:** see below. Fix what matters in one go; put small things in the issues file.
9. **Finish:** update the tracker, `config/fly_checkpoints.json` (then `tools/pe_fly_mod.py install`), `KNOWN_ISSUES.md`, [STATUS.md](../STATUS.md) and [LEARNINGS.md](../LEARNINGS.md). Rerun the survey and the tests.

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
