# How to build a region without doing it twice

**Before the first step:** `tools/pe_original.py fill`, because building compares with the original game (11 GB). When done: `tools/pe_original.py empty`.

Written on 2026-12-28 from the survey of the original cities ([city-rules.md](../rules/city-rules.md)), the plans of all remaining regions ([region-plans/](../state/region-plans/README.md)) and what went wrong in regions 1 and 3 ([LEARNINGS.md](../LEARNINGS.md)). The owner's rules in [direction.md](../rules/direction.md) come first where they differ.

## What makes it fast

1. **Decide on paper, for the whole map at once.** A plan of all 12 regions takes about a minute to make and to check. A built region takes an install and a game start to look at. Every mistake found on paper is a rebuild saved.
2. **Fix heights before anything stands on them.** The road decides the floor, the floor decides the yard, the yard decides the fence. Changing a road late moves everything after it.
3. **Copy one real neighbourhood for each area,** never single buildings and never averages.
4. **One layer at a time, with a gate after each.** A layer that hasn't passed isn't built on. A later layer gives way to an earlier one, never the other way round.
5. **Make missing tools once, before the region that needs them,** and try them on one piece.
6. **Two kinds of check.** One asks "can this stand?" (overlaps, slopes, floating), the other "does this look like the original?" Region 1's refused city passed the first and would have failed the second.

## The commands for one region

`tools/build_region.py` runs the steps below in order. A step that makes something stops the stage when it fails; steps that only look all run and list everything wrong at once, and the next stage waits until they pass.

```powershell
& $python -B tools/build_region.py list                   # rounds, and how far each region is
& $python -B tools/build_region.py 04-argal-town start    # plan, check, drafts, own settings file: 20 s
& $python -B tools/build_region.py 04-argal-town fresh    # new settings with the decisions made by hand, small blocks joined, room at bridge ends, roads near the ground, loose ends led on
& $python -B tools/build_region.py 04-argal-town roads    # interchanges, highways, bridges, roads cut in memory: 1 to 2 minutes
& $python -B tools/build_region.py 04-argal-town city     # plots, houses, checks
& $python -B tools/build_region.py 04-argal-town stage    # releases
& $python -B tools/build_region.py 04-argal-town check    # objects against roads
& $python -B tools/build_region.py 04-argal-town install  # one region at a time, game closed
& $python -B tools/build_region.py 04-argal-town city --again --keep-plan  # after a small change of the roads away from all houses: only the checks, 6 minutes instead of 10
```

- **Patch, never reinstall** (owner, 2026-12-31): after the first step of `install` has gone in, correct only the affected area with a small release on top; no rollback, no `stage --again` with a full install. If a patch can't do it, ask the owner first. How: correct the settings, run `build_region.py <region> roads` (or `city --again`), then `pe_patch.py <region> roads` (or `roads city`, `grass`) shows what differs from the game, `--install` puts only that into the game (`--remove name,x,y` takes away a single object); then `pe_paths.py install` for the traffic, and the maps. Without a change of settings it must say "nothing differs".
- **One city at a time** (owner, 2026-12-29): no stage of the next region runs before this one is installed, checked in game and corrected.
- **Settings** of a region are in `config/region_settings/<region>.json`, read through `tools/pe_settings.py`. `start` never overwrites them. `fresh` writes them anew and keeps the old ones in `analysis/regions/<region>/old-settings`.
- **Look before installing** (owner, 2026-12-29: accurate the first time): `pe_look.py` is the last step of `roads` and of `city`. It measures bends, double surfaces, sudden slopes, the room under every raised road and whether houses change their ground, and draws every joint and the busiest streets with their real textures into `analysis/regions/<region>/look/`. Look at every picture before `stage`.
- **Best order** (learnt in Jackalope city): `roads`, `stage` up to the guard, then `city`, then `install`. The guard finds cracks before the long city step.
- **New steps since 2026-12-30:** `roads` begins with "mended ground" (`pe_mend_ground.py`: holes and blank textures of the original, inside the box `"mend"` of the highway settings), "half-built roads" (`half_built.py`) and "tracks on original land" (`pe_draped_tracks.py`). `city` ends with "nothing lost" (`nothing_lost.py`): what the plan holds is built or has a written reason (`"without"`). `install` compares the package with the plan once more before it goes in.
- **Settings of a city that `plots` adds:** `"lot_rise": 3` (no house more than 3 above or below its street; steep blocks become slope parks) and `"original_things"` (lamps and signs along the original streets).
- **Small tools for special cases:**

| Tool | When |
|---|---|
| `city-rules/track_ends.py <region> --write` | Before `roads`, where original roads stand already: takes out tracks that lie on them |
| `pe_original_blocks.py` | Blocks between original streets; `"original_blocks": true` in the city's settings |
| `pe_ground_holes.py`, `pe_blank_textures.py` | Before building into a half-finished original city: places without ground, streets without their texture |
| `pe_original_tears.py <region>` | After trimming original models: edges torn open |
| `pe_make_way.py <region>` | Part of `install`: takes objects of our older regions off the new roads |
| `city-rules/split_region.py` | A region too large for one go |

- **Highways over streets:** `pe_passes.py`, a step of `roads`, lifts a highway over every street that goes on below it.
- **After changing a road tool,** start `roads` from `config/before_curves/<region>.json`, a copy of the settings made before the first run: roads that were already curved are not curved again.
- **Last steps of `roads`:** `ground_moved.py` lists places where the ground would move over 6 or a step stays beside a road; `loose_ends.py` lists raised roads that end in nothing or above their street. Both take seconds and name the road.
- **Memory** allows about two regions filling their city at once, and nothing heavy beside them, so put lasting changes into `tools/city-rules/by_hand/<region>.py`. The two finished regions stay in `config/*.json`.
- **Model numbers:** 121400 to 150199 are kept for the regions, 2,400 each, given by `plan_to_build.py`. The original uses numbers up to 180577, so these work the same way, but ours above 65535 haven't been seen in game yet: look at the first region early.
- **`stage` and `install` refuse** until `config/region_plans.json` says `"approved": true`. `stage` also waits for `roads`, and `install` for `roads`, `city` and `stage`: all must have passed since the last change. The city's own release is written during `install`, because it builds on its installed roads.
- **Tried on 2026-12-28, in memory only:** the ordinary roads of all 12 regions cut without an overlap or a gap, and all 12 highway networks solve. The `city` stage was first run on Argal town the same day.
- **Left for the `roads` stage of each region,** which stops and names the places:

| Region | Raised roads too close where they pass or part | Loose ends | Folded faces | Too steep between two fixed ends |
|---|---:|---:|---:|---|
| Argal town | 0 | 1 | 0 | |
| Anywhere City | 0 | 0 | 0 | |
| Half-built city | 0 | 0 | 0 | CR-0G46E |
| Jackalope city | 4 | 0 | 0 | |
| Southern towns | 2 | 0 | 10 | |
| Left city | 0 | 0 | 8 | OR-7NK9N, OR-YEHJK (11%) |
| Right city | 1 | 1 | 10 | |
| Basin town, North-east port | 20 | 1 | 7 | |
| Central city | 9 | 0 | 1 | CR-9R063, CR-RP24S |
| West city | 2 | 0 | 2 | |
| Northern towns | 0 | 1 | 2 | OR-YKCCH, OR-WJ5F1 (a step of about 8), CR-KP4FW (11%) |
| Redland and leftovers | 5 | 0 | 1 | CR-W7P7D, CR-QFZM8 |

  Most of the close pairs are two bridges that leave the same bank at almost one height: join them with `"from"`/`"to"`, or let them share one deck to the first pillar.

## The steps for one region

| # | Step | With | Gate: go on only when |
|---:|---|---|---|
| 0 | Read the region's page in [region-plans/](../state/region-plans/README.md) and its topics in [LEARNINGS.md](../LEARNINGS.md). | | the plan is approved |
| 1 | Settle the page's list "Settle before building": lines too steep, empty blocks, buildings not placed. Every building model has been looked at already; `config/not_buildings.json` lists those that are none | `plan_region.py <region>`, `data/city-survey/<city>` pictures | the list is empty or each point is accepted |
| 2 | Plan again and check | `check_plan.py <region>` | no hard faults; rules kept near 96% |
| 3 | Write the drafts and the region's own settings file | `build_region.py <region> start` | |
| 3b | Find what stands already: roads the survey calls partly built that lie beside their planned line, and streets the map draws twice | `standing_roads.py`, `single_streets.py`; `plan_to_build.py` leaves both out of the draft | each road left out really stands |
| 3c | Put each highway end on the original end it continues, and close every gap between a street, a raised road and a standing road | `pe_original_ends.py`, `pe_raised_links.py`, both part of `roads` | the list `LEFT` names only ends that are accepted |
| 3d | Look at every raised line from above: leave out what the original has already, and measure the ground along a line before making it a bridge or a cutting. A road below a standing bridge gets `"below": [[x, y, radius]]`; a low bridge `"gentle": "bridge"` | `by_hand/<region>.py`, then `build_region.py <region> fresh` | no line doubles an original one |
| 4 | Cut the streets, roads and tracks into the ground; highways over swamp or water on pillars | `pe_road_cut.py`, `pe_highway.py` | every end meets something, heights at the fixed ends are the planned ones |
| 5 | Bridges and interchanges with the highways; tunnels and rails: fit the original part named in the plan, moving the line rather than the part | `pe_interchange.py`, `pe_highway.py`; rail layer (to make) | clear space above every road; slopes within limits |
| 6 | Trim what is in the way, plain surface under low roads | `pe_original_trim.py`, `pe_road_grass.py` | nothing stands in a lane |
| 6b | **No objects before this point.** The roads are final now; everything placed later keeps the distances of `config/object_rules.json` | `pe_clear_zones.py` | |
| 7 | Number the plots and give each to its area. Open blocks between built ones are filled until about 30% stay open, as in the finished cities; an area with too few buildings to copy takes the most similar districts of the same city as well | `plan_to_build.py plots <region> <roads>` | no outline without an area, except parks |
| 7b | Communities beside the country roads (`pe_roadside.py`, part of the step "plots", nothing to do by hand): fuel stops, food and grocery, hamlets, farms, beach stops, first at the borders with developed land. Look at the list it prints: a region with long roads and few places has steep land or roads that must run again. Poles, lamps, signs and billboards along country roads and highways come with the step "houses" |
| 7c | Communities beside the original's own country roads (`pe_old_roadside.py`, also part of the step "plots"): only where the city's settings have `"old_roads": {"regions": [numbers of the viewer's regions], "below": y, "every": 1400, "empty": 350, "most": 30}`. The ground there stays as it is, the plots are thin plates on top of it. Without `--write` the tool only shows what it finds, in half a minute |
| 7c | Services, then parks, squares and car parks (`serve_well` in `pe_neighbourhood_plan.py`, `pe_open_blocks.py`, `config/open_blocks.json`; part of `city`, nothing to do by hand). Every service building is checked on its finished plot while the blocks are empty. A city of 55 blocks or more gets a shopping mall, one with a stadium in its plan the stadium, each in a block of its own with a car park | look at `places-<n>.png` | all services stand; the town has a park, a square and a car park |
| 8 | Special places first, each copied as a whole. Then houses, plots, fences, plants, objects, in that order. Each area has its yard style (`plot_style`) and wall in the draft. Within it every house gets a ground of its own (`pe_yard_mix.py`, `config/yard_mixes.json`): mixed in towns and farmland, mostly concrete in cities. Open blocks become what the plan says | site copier (to make), `pe_neighbourhood_plan.py`, `pe_region_complete.py check` | its own checks pass, and `check_region.py <city> <roads>` keeps about as many rules as the plan |
| 9 | Lamps, signals, wire poles, hydrants and the rest along the streets, by the rates of the copied neighbourhood | `pe_street_things.py`, part of `city` where the settings say `"street_things": true` | the "streets" rows of `check_region.py` pass |
| 10 | Traffic, walkers, stop flags, parked cars | `pe_paths.py` | every link works in the direction meant |
| 11 | Signs, roof parts and night lights of each building, from `building_parts` in the draft; far versions | object layer (to extend) | none hangs beside its building |
| 12 | Zones: names, city and kind, from `people` in the draft | zone layer (to make) | `people.py`'s rules: every block in a zone with a kind |
| 13 | Install, then the maps. First name the region under `"built_regions"` in `config/region_plans.json` and run `plan_proposal.py`. The stage `install` then draws the Real-map, brings the viewer's data up to date, and draws the pause map from the game and installs it | `pe_region_install.py`, `pe_real_map.py`, `pe_map_build.py`, `gap_survey.py`, `pe_latest_map.py`, `pe_atlas_map.py`, `pe_map_install.py` | `pe_baseline_verify.py` passes |
| 14 | My own drive over every new main road, then the owner's one test | `tools/game-check/` | |
| 15 | Lessons, known issues, status | | documents are up to date |

Steps 1 to 3 need no installed files and no game. Even so, they wait until the city before is finished.

## What went wrong before, and what catches it now

| What happened | Where | Caught by |
|---|---|---|
| Buildings picked one by one, 11 districts mixed on one plot | Region 1, refused by the owner | One source for each area; `check_region.py` compares every area with its source |
| Houses floating or sunk | Region 1 | Floors come from the street in front; places where the ground is too far off are refused |
| Same buildings over and over | Vice City | "same building next door" and "within 100", against the source's own habit |
| No signals, wire poles or hydrants | Regions 1 and 3 | "streets" rows, against the copied neighbourhood |
| Fences and yards brought along from elsewhere | Region 1 | Plots planned for their place, in layers |
| Road ends short of the next road, ramps that miss | Vice City | The whole network is planned at once; every shared end has one height |
| Swamp plants and mounds in the lanes | Vice City | Step 6 before the city, and the clear-space test |
| Land outside the closed plots forgotten | Region 1 | All blocks come from the survey, also those without a drawing |
| Mountains lifting roads far away, roofs read as ground, overpasses lifting the street below | while planning | Heights are bent only locally; roofs and overpasses are recognised |
| Tracks under the middle of large buildings | while planning | `check_plan.py`, which uses its own geometry |

## Tools to make first

The plans show what is missing, for all regions together. In this order, each unblocks the most:

1. **Planned heights in the road builder:** made on 2026-12-28. A line with `heights` follows them.
2. **Joins on original ground:** made on 2026-12-28, `pe_original_ends.py` and `pe_raised_links.py`. A raised road never cuts the ground, so it can finish a half-built original road anywhere.
3. **Street objects:** made on 2026-12-28, `pe_street_things.py`. Still missing: the stop flag at signals in `pe_paths.py`.
4. **Bridges:** made on 2026-12-28 as raised roads by `pe_highway.py`, from the plan. Use an original bridge where one fits (`by_hand` in the draft names it).
5. **Rail layer:** track, banks and crossings, without trains.
6. **Interchanges:** made on 2026-12-28, `pe_interchange.py`, compact forms instead of whole original ones.
7. **Zone layer.** Rows for `info.zon` and `map.zon`, names for the screen, and a small script that sets each zone's kind. Without it a new city may stay empty or show the wrong people. Try it on one zone in Vice City first: it also answers what the game does without a kind.
8. **Site copier:** a whole airport, harbour, station, stadium or farm with its ground, buildings, objects, parked cars and paths. `data/city-rules/special.json` names 87 places to take.
9. **Tunnels.** Many short tunnels in the plans can be avoided by moving the line; do that first.

## Two small corrections to the builder

- `pe_yard_ground.py` gives earth surface number 6, which is gravel. The original uses 26. `data/city-rules/under.json` has the right number for each texture.
- New ground needs the day and night light of the copied city. The drafts carry it (`light` in the road area, `looks_by_place` where a region copies more than one city).

## Repairs for regions 1 and 3

They were built before these rules. With tool 3 above, one release for each adds signals with stop flags, wire poles and hydrants; Vice City also needs road signs, benches, skips and rubbish. Other models are needed where buildings repeat: six areas of Vice City and three of the Los Santos extension. Check the zones of both too: 57 zones of Vice City have no kind. This isn't urgent and needs the owner's yes.

## Plan again

After a change to `config/region_plans.json`, a rule or a tool, from the project root (`$python` as in [CLAUDE.md](../../CLAUDE.md)):

```powershell
& $python -B tools/city-rules/plan_routes.py      # all lines with heights, 20 s; only if lines or limits changed
& $python -B tools/city-rules/plan_choice.py      # which roads are kept, 7 s
& $python -B tools/city-rules/plan_raised.py      # highways, bridges and interchanges, 2 s
0..5 | % { & $python -B tools/city-rules/plan_heights.py $_ 6 }   # block ground; only if terrain changed
& $python -B tools/city-rules/plan_region.py      # all regions, about a minute; or name one
& $python -B tools/city-rules/check_plan.py       # hard faults, and anything a plan forgot to say
& $python -B tools/city-rules/plan_proposal.py    # the plan as lines for the viewer, and each region's effort
& $python -B tools/city-rules/gap_survey.py       # what the game lacks, whole map, 15 s; corrects the viewer's marks
& $python -B tools/city-rules/plan_layout.py      # the safest layout for what is still to build, 8 s: docs/state/region-plans/layout.md
& $python -B tools/city-rules/gap_survey.py lines # the viewer shows the layout
& $python -B tools/city-rules/state.py            # docs/state/whole-map-state.md
& $python -B tools/pe_design.py                   # the design in the viewer and as lists, after each `city`
& $python -B tools/pe_latest_map.py               # the map of the viewer, up to 90 s
& $python -B tools/pe_atlas_map.py build        # the map of the pause menu, drawn from the game
& $python -B tools/city-rules/plan_docs.py        # the pages in docs/state/region-plans
& $python -B tools/city-rules/plan_page.py        # the map page
& $python -B tools/city-rules/plan_to_build.py    # drafts for the build tools
```

If roads were built or changed since, rerun the road and city surveys first, or the plan will still show them as missing.

## What the plans can't promise

- **They are paper.** Nothing has been built from them, so the first region will still teach something. Expect corrections to the tools, not to the method.
- **Heights of the ground** are read every 8 to 20 units. Small bumps and walls show up only when building.
- **Fences and yards** are given as a measured style, not drawn. They depend on the finished ground.
- **Special places** are chosen by style and size. Whether one fits its shore or slope shows only when it is tried there.
- **Walkers and cars:** the plan gives each area a kind of zone. How the game treats zones without one isn't known, so test the zone layer early.
- **The builder chooses again.** `pe_neighbourhood_plan.py` places houses by its own search from the same neighbourhood. The plan fixes the area, the source and the essential buildings; single houses may differ.

## Looking in game

- `tools/pe_game_tour.py launch --wait 45` prints the process id. Usually it goes straight into the world after 40 to 70 seconds; close the notice with `keys <pid> space`. If it says "still loading", the intro is playing: run `begin <pid>` to start a new game.
- `tools/pe_region_views.py <pid> <region> places.json` takes aimed screenshots and makes one sheet in `analysis/regions/tour/<region>/_sheet.png`. It sends real key presses, so the game must stay in front.
- `tools/game-check/places.py <region> [districts]` chooses the viewpoints of a built region (largest groups of houses from the street and from above, highways, narrow bridges) and writes `analysis/regions/tour/<region>/places.json` for `pe_region_views.py`.
- `tools/pe_game_tour.py close <pid>`. Close only a game you started. Then check that `CLEO/MapTeleporter.ini` in `root/` is the original again (the tool compares it and says so).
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

## Rebuilding Vice City

Vice City was built before `build_region.py`, so it has its own order.

- **Installed in this order:** `vice-island`, `vice-island-city`, traffic, map, `vice-island-city-trim`, `vice-highways-grass`. Undo in reverse order.
- **To rebuild from the start:**
  1. `pe_highway.py vice-highways`, `pe_highway_check.py vice-highways`, `pe_road_cut.py vice-island`, `pe_original_trim.py vice-highways`, `pe_road_cut.py vice-island --stage`, then `pe_region_install.py install vice-island`.
  2. `pe_neighbourhood_plan.py vice-island-city`, `pe_region_complete.py vice-island-city check` and `stage`, install.
  3. `pe_original_trim.py vice-highways after vice-island-city`, install `vice-island-city-trim`.
  4. `pe_road_grass.py vice-highways --stage`, install `vice-highways-grass`.
  5. `pe_paths.py install`; `pe_region_complete.py vice-island-city map`, `pe_real_map.py`, `pe_latest_map.py`, `pe_atlas_map.py build`, `pe_map_install.py install`.
