# Rail and road plan

> **Carried out: this plan led to Version 1.** Kept for its rules, reasons and lists. The state today is in [STATUS.md](STATUS.md).

Second version, 2026-12-27. **Approved by the owner on 2026-12-27 for stage 0 (tools) and stage 1 (pilot).** The owner approved the pilot the same day. **The stages from 2 on are replaced by the region order in [region-plan.md](region-plan.md);** how a road is built, the rules and the checks here still hold. It follows [direction.md](direction.md), the `world-connectivity` skill and [terrain_for_routes.md](terrain_for_routes.md).

## In short

1. **The road is drawn into the ground we already have.** The script takes the installed ground, cuts out a strip as wide as the road and its banks, and puts the road there. Ground outside the strip isn't touched.
2. **The road follows the ground.** Its height comes from the terrain and is only smoothed. Bridges and tunnels take the few places where that isn't enough.
3. **One script builds a whole area at a time,** from the lines in the map viewer. Nothing is placed by hand except the bridge, tunnel and interchange choices.
4. **We grow outward from existing roads.** The built roads already form one connected network of about 1,400 km, so every area can start from a real road end.

## Why this way

| Way | Speed | Effect on the terrain | Verdict |
|---|---|---|---|
| Lay road pieces on top of the ground | Fastest | None, but road and ground flicker, and ground pokes through on slopes | No. The original game almost never does it (1 to 2% of roads) |
| Plan each region again with roads in it | Slow | Hills come out different, and approved terrain is lost | No |
| Place original road models one by one | Very slow | They rarely fit our slopes: in an earlier trial none of three candidates did | Only for bridges, tunnel entrances and signs |
| **Cut the road into the installed ground** | Fast | Only the strip changes | **Yes** |

Published work points the same way: roads are made by [excavating the terrain along the path](https://www.cs.purdue.edu/homes/bbenes/papers/Galin11CGF.pdf), and road and ground join cleanly when they [share the same edges](https://discourse.mcneel.com/t/road-on-terrain-meshing-workflows/141641). The original game does this too: road and ground meet without a step in 94% of the places we measured.

## What was tested

**How well the routes fit our ground** (`tools/road-survey/ground_fit.py`, 863 km of missing routes on terrain we built). The road is kept inside its slope limit, and we measure how far its middle must leave today's ground:

| Kind | Half of it moves less than | 90% moves less than | Within 1 unit | More than 6 units |
|---|---:|---:|---:|---:|
| City street | 0.01 | 0.2 | 99% | 0% |
| Outer road | 0.03 | 0.4 | 95% | 0.5% |
| Highway | 0.1 | 1.6 | 86% | 3% |
| Off-road track | 0.2 | 2.8 | 80% | 5% |
| Railway | 0.5 | 5.9 | 60% | 10% |

- Roads would cover about 12 km² and their banks 5 km², under 6% of the 302 km² of mapped land.
- They cross 2,027 of the 2,765 ground tiles we built, so this has to be done by script.
- Railways need the most care, then tracks on steep hills.

**Whether the cut works** (dry run in memory with the project's own cutting code, nothing installed). 24 roads in a flat, a hilly and a snow area:

- 21 were cut cleanly, 12 km in all, in under 2 seconds per area. There were no gaps and no doubled faces, and all ground outside the cut stayed identical.
- 3 failed, most likely where a road turns back close to itself. The cutter has to handle that.
- The test used a fixed bank 3 wide. On steep ground that made a bank up to 4.4 high, so the real bank must widen with the height.

**Whether single tiles can be replaced.** Each release already contains a full copy of all our files, so a new release can swap a tile and keep its number, and be undone like any other. This comes from reading the installer and hasn't been tried. It was the biggest risk in the first version of this plan.

## What is missing

| Kind | Already there | To build |
|---|---:|---:|
| Highway | 183 km | 115 km |
| Highway interchanges | 36 places, 21 km | 17 places and 9 part-built, 12 km |
| Outer road | 540 km | 434 km |
| City street | 453 km | 251 km |
| Railway | 62 km | 92 km |
| Off-road track | 378 km | 329 km, part of it on finished original land where it may exist already |
| Airport runway | 19 km | 9 km |
| **All lines** | **1,655 km** | **1,241 km** |
| Bridges | 699 | 704, and 75 to finish |
| Tunnels | 78 | 37, and 7 to finish |

Counted again on 2026-12-27 with all the owner's corrections. Bridge and tunnel lengths are part of the lines.

## Rules that protect the terrain

1. Ground outside the road strip and its banks must be **identical** before and after. A check compares every triangle, and a release that fails isn't installed.
2. The outer edge of the bank uses the ground's own height, so there is never a step.
3. Banks are as wide as their height needs (about 4 wide for each unit of height) and end within 40 units.
4. If a road would have to move the ground more than 6 units, the script stops there and lists the place. It becomes a bridge, a tunnel or a gentler line.
5. Tracks keep the hills: they climb and crest with the ground and are only smoothed enough to drive.
6. Shores, rivers, town levels and approved hilltops keep their shape. Bridge landings are raised behind the shore.

## How an area is built

| Step | What happens | Who decides |
|---|---|---|
| 1 | Take the area's lines, types and joins from the map viewer | Script |
| 2 | Fix heights in this order: railways, highways, roads, streets, tracks. The later one gives way where they cross | Script |
| 3 | Choose bridges, tunnels and interchanges from original pieces, and list every place over the 6-unit limit | Agent, then shown to the owner in the viewer |
| 4 | Choose surfaces: continue the road it grows from | Script, by the skill's tables |
| 5 | Cut roads, kerbs, banks and junctions into the tiles, for drawing, collision and the distant copies | Script |
| 6 | Check, install as one release, drive the main routes in game | Script, then agent |
| 7 | Finish the orange "unfinished" places that lie in the area | Script, agent for the odd ones |

Bridges and tunnels are built in the same release as their road.

## Order (replaced)

Kept for its lengths. Work now follows [region-plan.md](region-plan.md): region by region, with traffic in each region and no trains.

| Stage | Area | Rail | Highway | Road | Street | Track | Bridges over water |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | Tools, proven on one short road with one junction | | | | | | |
| 1 | **Pilot:** Los Santos extension | | 1.5 | 1.5 | 6 | 1 | 1 |
| 2 | South, north half | 16 | 17 | 53 | 14 | 35 | 18 |
| 3 | South, both cities and the airport | 7 | 20 | 29 | 54 | 20 | 7 |
| 4 | South, hills, swamp and tip | 9 | 8 | 41 | 6 | 26 | 2 |
| 5 | Argal river and bay peninsula | 9 | 19 | 45 | 32 | 12 | 23 |
| 6 | Central city, farm belt, cape and bridge islands | 9 | 18 | 57 | 30 | 26 | 17 |
| 7 | Snowfield, runway mountain, green hills, basin town | 13 | 15 | 73 | 22 | 38 | 15 |
| 8 | West city | | 6 | 16 | 24 | 6 | 6 |
| 9 | North-east and east shore | 7 | 17 | 77 | 21 | 36 | 22 |
| 10 | Vice City gaps and gaps in finished land | 16 | 14 | 34 | 17 | 15 | 25 |
| 11 | Traffic, pedestrians, train paths and GPS | | | | | | |

Lengths in km, from `stages.py`. It counts differently from the viewer, so totals differ a little.

- **Heights at borders:** before each region, the height and direction of every road and rail leaving it are fixed and saved in its settings. This replaces the height plan for the whole map.
- **Stages 2 to 10** could go in another order, because each touches existing roads.
- Large stages are split into releases of about 5 to 15 km².

## Stage 0: tools

| Tool | What it does | Proven when |
|---|---|---|
| Map tracer (done) | Every mapped line with its type, joins, bridges and tunnels | Done |
| Tile replacer | Swaps single tiles in a new release | One tile swapped and undone, every file verified |
| Height planner | Road heights from the ground, with clearances at crossings | No route over its limit without being listed |
| Road cutter | Extends the existing cutting code to sharp turns, junctions, kerbs and wide banks | One road and one junction pass all checks |
| Terrain guard | Compares the ground before and after | It catches a fault put in on purpose |

## Stage 1: the pilot

The patch beside Los Santos (x 2,800 to 3,800, y -1,950 to -850): streets, the coast highway, the road leaving east and the first river bridge at (3662, -1300). It is small, nearly flat and joins finished streets, so faults are easy to see. It doesn't test railways or steep hills; the first release of stage 2 does.

The owner approved the pilot on 2026-12-27.

### Result, 2026-12-27

Built and installed in `root/`. Driven in game the same day: the northern highway lane with its bridge, one street route with the river bridge, and all four joins with Los Santos. No jolts; about 80 to 110 frames per second. The owner approved it as the base of region 1.

- 9.4 km: streets 7.0, highway 1.5 with links, ramps and joins 0.4, track 0.5. 66 junctions, 3 bridges from the original `cs_roadbridge04`, 4 joins with Los Santos.
- 14 of 19 ground tiles replaced, 16 road models added. No original model changed.
- 6,278 of 9,820 ground triangles are identical. The others were cut or moved beside a road, none beyond 40 units. Nine in ten sampled places moved less than 0.08. The most is 7.9, on the bank of the southern ramp.
- All nine guard checks pass. The guard also catches faults put in on purpose (`tests/test_roads.py`).
- The step limit in the guard is 0.15, a kerb's height, not the planned 0.05. Ten places in bends reach 0.10 to 0.14, or 0.06, in slivers about 0.02 wide.
- Over the limits: the southern ramp at 11.3% and the northern join at 12.2%. Both climb over the promenade wall.
- No traffic drives there yet. They come with region 1.

To build an area again: `tools/pe_road_cut.py <area> --stage`, `tools/pe_terrain_guard.py <area>`, then `tools/pe_region_install.py install <area>`. Settings are in `config/road_areas.json` and `config/road_types.json`.

## Checks for every release

- The terrain guard passes.
- No gap or step above 0.05 between road and ground, except kerbs and walls.
- One surface under each road point, and collision equal to what is drawn.
- Slopes, curves and clearances inside the skill's limits. Exceptions are listed.
- No water on a road, and no route left hanging that the map connects.
- One drive in game along the main routes. Small issues go to [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

## Choices already made

Say so if you want any of these changed.

- **Routes across finished original land** (about 94 km) are built too. That changes copies of original ground models in `root/`; `game/` stays untouched. The fit above wasn't measured there.
- **112 km of brown lines on finished original land wait for the final pass.** Many may exist already.
- **Bullworth** gets no road link. **West islands** stay off-road.
- **Runways** are built with their airports.
- **Traffic and pedestrians** come with each region (changed by the owner on 2026-12-27). Trains and GPS are later scope.

## Risks

| Risk | What we do |
|---|---|
| Swapping a tile in a new release is untested | First job of stage 0. If it fails, I stop and come back with another way |
| Original ground models are harder to cut than ours | Tried first where the pilot joins Los Santos |
| More detail per tile could slow the game | In the dry run, each ground triangle the road touched became about 4 to 5. Compare the frame rate before and after the pilot |
| Tunnels below height 0 can flood | Keep them above 0, or use a bridge |
| The GPS file is only partly understood | Decode it when GPS is taken up. If that fails, roads work without GPS routes |
| "Connected" is judged on the map, not by driving | The drive in game after each release |

## Measuring again

Scripts in `tools/road-survey/`: `ground_fit.py` (fit to the ground), `backbone.py` (how far the network is connected), `stages.py` (stage lengths). They only read the game. Results are in `data/road-network/`.
