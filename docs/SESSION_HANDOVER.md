# Session handover

Written 2026-12-27 for a new session with no memory of the earlier ones. Read [direction.md](direction.md) (the owner's rules) first, then this, then [lessons.md](lessons.md) (what works and what doesn't; add to it while building). Details per region are in [context.md](context.md); open small issues are in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).


## Now: the smaller world, ready to build

**Start here: "Now: the game is approved, nothing is running" just below.** The rest of this section was written on 2026-12-30 and brought up to date on 2026-12-31. Older things are in the Git history.

### Now: the game is approved, nothing is running (end of 2026-12-31)

World building stands still, approved as it was at the 60-place drive. **Start nothing new in the world until the owner asks.** After that the owner asked only for changes to the look of the game; they are in the working copy, and the owner tested and approved them:

| What | State | Tool |
|---|---|---|
| Map on the screen | A rectangle with a thin dark edge, 1.5 times as wide as the round one, everything on it half as large. Clock, money, bars and weapon stay in their original places | `tools/pe_hud.py install`, `restore`. `install full` is a whole GTA 5 layout; the owner saw it and went back to the original for all but the map |
| Artwork and name | The owner's second set of pictures: logo in the first window, title, 8 pictures on 14 loading screens, 3 behind the menu; the name is "GTA Project" where it can be. The folder "Project Eagle User Files" keeps its name, as saved games lie in it | `tools/pe_artwork.py install [zip]`, `restore`. The zip is in `public/`, outside Git |
| Start videos | Both play, as in the original. The first wish to skip them was taken back | none needed |
| Changelog window at the start | Off: `PatchLogScreen = false` in `PECore.ini` | by hand; the file before it is in `analysis/settings-before/` |
| Script on the key B | Off: `CLEO/WreckBalling.cs` is renamed to `WreckBalling.cs.off` | by hand; rename it to bring it back |

- **These changes aren't in Git:** they are game files. After a new working copy, run both tools and repeat the two changes made by hand.
- **Not looked at in pictures:** the new map while driving, and the route line to a destination on it. The owner played with it and found it good.

**What the owner may ask for next:** the map run (viewer and pause map, about 11 minutes); the small faults of round 6, with those only noted (NR65 to NR69); fences, plot edges and parked cars of the older towns; the sea. Details are in the next section.

### Before: finishing the whole map in one run (2026-12-31)

The owner approved [finish-plan.md](finish-plan.md): rounds 0 to 8 without a stop, one commit after each round on `region/finish-map`, no push, one report at the end. It was committed later that day and merged into `main`. Railways are out of scope; no paved road may end in nowhere; correct by small releases only.

- **Round 1, roads, is in the game:** `12-connections` (95 joining roads and loops, `config/connections.json`, `tools/city-rules/connect_ends.py`) and `13-missing-roads` (41 roads and tracks of the plan, `missing_roads.py`). `dead_ends.py` reports 0 outside the original San Andreas. Looked at from 25 places in `analysis/regions/tour/12-roads*`.
- **Never run `connect_ends.py` again for these two regions with single names:** it would overwrite their settings with only those. New roads get a new part in `PARTS`.
- **Rounds 2 to 5 are in the game:** filled blocks (`14-fill-left` to `18-fill-vice`), airfields and stadiums (`20-large-places`), the last four roads (`21-last-roads`) and closed holes (`19-mended-ground`). Made with `tools/city-rules/fill_blocks.py <part> prepare | plan | install` (`config/fill_parts.json`), `connect_ends.py` and `mend_all.py`. Looked at from 60 places in `analysis/regions/tour/rounds-2-5` and `rounds-2-5b`.
- **The sea (round 7) is left out** by the owner until the owner brings it up again. Also only noted, not to be corrected without a new word of the owner: plants on the mall roof (NR65), a few buildings with an open side (NR66), a check of all traffic for lines without a road (NR67).
- **No traffic on the ways onto the airfields:** a road in `config/connections.json` with `"traffic": false` can be driven, but gets no cars.
- **Two limits of the game stop it, see `tools/pe_engine_limits.py`:** too many collision files (crash while loading; `pe_fewer_collisions.py install` joins them) and too large a cache for streamed models (crash after a long drive; `Memory available`). To change a value: `restore` with the old tool, edit `ROOM`, then `install`.
- **Approved by the owner on 2026-12-31: the game as it was at the 60-place drive** (commit `f1386b2`; the last release in it is `fewer-collisions-1`, with the traffic of that evening). Two small changes after it (`17-fill-rest-fix1`, 102 zones) were rolled back at the owner's word, and all work was stopped. Start nothing new without the owner.
- **A trial for later:** fences, plot edges and parked cars of the older towns need `pe_patch.py <town> city grass`, both layers together; `city` alone meets a conflict. The trial with both was stopped before its end, so nothing is known about it.
- **Still to do, when the owner says so:** round 6 (small faults), round 8 (map run, pause map, viewer, checks, last look, report).
- **Map run:** `pe_real_map.py`, `pe_map_build.py` (9 minutes), `plan_proposal.py`, `gap_survey.py`, `pe_latest_map.py`, in this order. Amber blocks in the viewer are bare or thin.

### Before: Basin town is in the game and waits for the owner's look (2026-12-31)

Basin town (`07a-basin-town`, 251 buildings, 15 km of new roads) is the last new town. Branch `region/7-basin-town`, committed and pushed on 2026-12-31 with the owner's approval, not merged: that waits for the owner's look in the game. The next step, Right city, starts only when the owner says so.

**In the game:** roads, city, trims, grass, traffic, all files verified; looked at from 32 places in `analysis/regions/tour/07a-basin-town/`. Decisions by hand: `tools/city-rules/by_hand/07a-basin-town.py`.

**Known fault, left for later by the owner:** NR49, a gap in the ground on both sides of the street CR-SKJY4 near 1840 to 1935, 5662 to 5700. Its row in KNOWN_ISSUES says how to correct it, about half an hour. `pe_patch.py` has not been proven for `city` yet: the trial on the unchanged city was started and stopped, so begin with `pe_patch.py 07a-basin-town roads city`, which must find nothing. The owner put it off to the last pass on 2026-12-31.

**Maps:** the full map run, the pause map and all last checks passed on 2026-12-31. The viewer and the pause map show its houses as built. Still pink there: 16 short streets of the old plan (1 km), one zigzag road, a short track and four park or square marks; the check "nothing lost" has a reason for every planned line that was not used.

**Next:** services for Right city and the Southern towns, then `10b-rest`. Both are planned in [plan-services-and-north.md](plan-services-and-north.md); the owner gave the go-ahead on 2026-12-31, but wants to see the updated map first: ask before starting.

**Answered by the owner on 2026-12-31:** the services of Right city and the Southern towns are built now, not in the last pass.

**Told to the owner on 2026-12-31:** the pink in those two towns is right: services, railways, tracks and short streets, no houses or ground. The viewer (`tools/world_inspector.py serve`, http://127.0.0.1:8765/) ran in the old session and may have to be started again.

### Where it stands

- **The owner trimmed the map.** 43 of the 52 regions in the viewer stay, 9 in the north wait in [later/](../later/README.md). Only the area is smaller: every rule in [direction.md](direction.md) holds.
- **Built and approved:** Southern towns (08c), Right city (08b), Argal town (04), Left city with Lake town (08a), Jackalope city (05), Half-built city (02), Anywhere City (11), the south (10a), and the original cities. Nothing of them is undone but what KNOWN_ISSUES lists.
- **Planned and designed, nothing installed:** [remaining-plan.md](remaining-plan.md) holds the layout, the design, the tools, the rounds and hours. Section 0 is the layout, 4 the tools, 5 the rounds.
- **Clean picture of the goal:** `data/design/finished-map.png`, or the viewer at `/?finished`.
- **The owner is testing the game** with the regions marked on the pause map (`tools/pe_test_marks.py`: 27 TEST, 13 PARTLY, 3 TO BUILD, 9 REMOVED). Findings go into [KNOWN_ISSUES.md](../KNOWN_ISSUES.md) with the region's number.
- **The game** passed its file check after the last install on 2026-12-31 (28,672 files).

### Approved

On 2026-12-30 the owner approved the map and chose the shorter order: tools first, then Half-built city. Small details are decided alone. The state of the tools is in section 4 of [remaining-plan.md](remaining-plan.md).

Assumed until the owner says otherwise: standing roads that end in open land stay (42 km paved, mostly original).

### What remains, in order (20 to 33 hours of work)

| Step | Work | Hours |
|---|---|---|
| 1 | Tools 1 to 5: plot edges and fences (NR22), half-built roads, nothing gets lost, holes and blank textures, slope parks | 2 to 3 |
| 2 | Half-built city (`02-half-built-city`): 144 buildings, 42 services, airport, station; with it tools 6 to 10 | 3 to 4 |
| 3 | The rest of Argal | 0.5 |
| 4 | Anywhere City (`11-anywhere-city`) and the fields east of it | 1 to 1.5 |
| 5 | The south (`10a-redland-south` and small gaps in finished towns): about 110 buildings, with tool 11 | 3 to 5 |
| 6 | Basin town (`07a-basin-town`): **installed 2026-12-31**, waits for the owner's look | |
| 7 | Small rest in the middle and north (`10b-rest`): roads only | 2 to 3 |
| 8 | The sea round the removed regions, and the bridge to Vice City | 2 to 4 |
| 9 | Railways, 50 km | 2 to 4 |
| 10 | All improvements in finished places together: Jackalope NR19, NR20, NR21, NR23, plot edges of older towns, activity areas, round 0 | 3 to 5 |

**Done on 2026-12-30:** steps 1 and 2. Tools 1 to 9 are made. Half-built city is installed (128 plots, 43 services, station, airfield with 3 hangars) and was approved by the owner the same day. Eight of its planned blocks lie on original land and wait for tool 11. Before an install, add the region to `built_regions` in `config/region_plans.json`, or its buildings stay pink on the map.

The rest of Argal turned out to be one crack, which is closed together with Anywhere City. The jetty stays for the last pass (NR18).

Anywhere City (`11-anywhere-city`) is installed since 2026-12-30 (39 plots, 10 services, river road), looked at in the game and approved by the owner for now the same day. The hole under the highway at 6684, 4766 (NR43) is left for later, by the owner's decision.

**The south (`10a-redland-south`): installed 2026-12-31, merged by the owner the same day (pull request #5).**

- In the game with a correction on top (`10a-redland-south-fix1`), all files verified, looked at in about 45 places.
- **Rule since 2026-12-31: patch, never reinstall.** `tools/pe_patch.py` puts only the differences into the game. Proven for roads and grass; for `city` not yet tried: without `--install` it must find nothing on an unchanged city.
- The original's traffic lines without a road are off in the south (`tools/pe_ghost_traffic.py`, `config/ghost_traffic.json`); the rest is NR46. NR45: the owner saw a striped road, place not known. NR47: cars still beside the road at the initial location, for later. NR48: two highway stretches of the plan to be looked at.
- The full map data (`pe_map_build.py`, 25 minutes) has not run since the bridge's end was widened; the pause map and the list of what is missing are up to date.
- NR48: of four highway stretches that seemed missing, three stand as the original's own highways; two places are left to look at.

`stage` sets the game's object limit back to the original, and the game then stops while loading. If the install does not follow at once, run `tools/pe_engine_limits.py install` (done on 2026-12-31).
Left for the last pass: 25 empty blocks beside the edge streets of finished towns, and NR44 (a country road that ends below a hill). Then comes Basin town.

### Known before building

- **Basin town:** no fences there is right: Rose City has none.
- **10b-rest:** highway check, loose ends and road look fail; places in KNOWN_ISSUES. Its `city` step stops with an error because it has no blocks: build roads only.
- **The sea** (`tools/pe_sea_border.py`): 34.4 km, 300 wide, 3.72 km2 to dig, no building in it, 39 paved road sections touched, one highway across (HW-B5GDG). There is no tool yet that digs it. The pause menu and the normal view of the viewer don't show it.
- **Vice City has no road link today.** `OR-VCNORTH` (`ADDED` in `tools/pe_layout_trim.py`) is the planned bridge. It belongs to no region's settings yet, and neither do about 19 km of country roads, 8 km of streets and 67 km of tracks inside finished regions (`data/design/lines.csv`).

### Git

- Everything up to the south is merged into `main` (pull request 5, 2026-12-31). Work goes on in `region/7-basin-town`.
- `data/` and `analysis/` stay out of Git. The designs can be made again with `roads`, `city` and `pe_design.py`.
- `later/owner-marks-2026-12-30.json` holds the owner's own marks before the borders were moved to the water.

### How to work

- **One city at a time:** build, look, install, look in game, correct, write lessons, then the next. Skill `build-region`, or [build-procedure.md](build-procedure.md).
- **Best order:** `roads`, `stage` up to the guard, `city`, `install`. A stopped `install` goes on with the same command without `--again`; `--until "Real-map"` pauses it for a look in the game before the long map run.
- **Never run `fresh`** on 08b, 04, 08a, 05 or 08c: their last corrections are only in the settings.
- **Corrections by hand** go into `analysis/regions/<region>/old-settings/before-curves.json`, are copied over `config/region_settings/<region>.json`, then `roads --again`. Lasting decisions go into `tools/city-rules/by_hand/<region>.py`.
- **Memory:** one heavy step at a time, no map viewer beside `stage`.
- **Map viewer:** `world_inspector.py serve --no-browser`, then http://127.0.0.1:8765/. Pink is still to build, zoom in for the design, "Finished map" shows the goal without marks. `#x/y/scale` opens a place. Restart it after a change of `pe_map_server.py`.
- **After any change of the plan:** `pe_design.py`, `pe_map_build.py`, `pe_map_install.py install` (game closed), `pe_baseline_verify.py`. `pe_map_build.py` also redraws the sea and the finished map.
- **Tests:** `tools/pe_run_tests.py` runs all in about 20 seconds.
- **Houses refused?** `tools/city-rules/why_refused.py <region>-city <blocks>` counts the reasons.
- **A crash while loading:** `analysis/phase6_working_game/ProjectEagle_crashes/`, the older of two logs a minute apart; the second is the usual one at closing.
- **Git:** `main` holds everything up to Half-built city. Each next city gets a branch of its own from `main`. Commit, push and merge only when the owner asks.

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
