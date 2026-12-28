# Region plan: build the world one complete region at a time

**Approved by the owner on 2026-12-27.** Region 1 may start; each later region waits for the owner's yes to the one before. The state of the work and the in-game lessons are in [SESSION_HANDOVER.md](SESSION_HANDOVER.md).

## Ground plan: reuse first

Set by the owner on 2026-12-27, after the plan below was approved. **Where the two differ, this section counts.**

1. **Use what the game already has, in new combinations.** Building something ourselves is the last choice.
2. **The pause map is a reference, not an order.** If a place would take too long to build as drawn, change the layout so that something existing fits with a small change.
3. **What we really build is kept in the Real-map,** beside the pause map, and shown in the map viewer.

### What to reuse, largest first

| Level | Reuse | When |
|---|---|---|
| 1 | Whole finished city blocks: buildings, yards, fences, lamps and trees together, turned to fit | The main way to fill cities |
| 2 | Single buildings with their own signs, roof parts and lights (`sets.json`) | Where no block fits, and for large or special shapes such as stadiums |
| 3 | Bridges, tunnels, interchanges and junctions as complete original parts | Always first. Move the route, or shape our own ground, until the part fits |
| 4 | Road strips made by script (`pe_road_cut.py`), continuing the surface they grow from | Only to connect the parts |
| 5 | Spacing of lamps, trees and signals, and traffic and walking patterns | From similar finished streets |

- **Blocks:** a finished block's buildings fit in 779 of the 937 blocks to fill (83%), measured on 2026-12-27. The source is known to be flat for 324 of them; check the height of the others. Its paving may be part of the streets around it.
- **Parts:** in an early trial none of three original road models fitted the slopes. Then the ground and the map were fixed; now both may give way to the part.
- **Variety:** neighbouring blocks never use the same source, a source is used only a few times in a city, some buildings and objects are swapped for others of the same size, and famous landmarks are never copied.

**Since 2026-12-27 buildings are placed by neighbourhood** ([direction.md](direction.md)): each area copies the rows of one real neighbourhood. That overrides the table and the points above where they differ.

### When the layout may change

- **May change:** the course of a road between its ends, the form of a junction or interchange, the place of a bridge, block sizes, and which buildings stand where.
- **Must stay:** links between regions, finished cities and original roads, approved coasts and water, and Bullworth without a road link.
- **How to decide:** try the drawn layout with existing parts once. If it needs new models or long work by hand, take the nearest layout that existing parts can make, and note the change in the region's row in [lessons.md](lessons.md).

### The Real-map

- It starts as a copy of the corrected pause map. Each region saves the shapes it built differently in `analysis/real_map/shapes/<number>-<region>.json`; `tools/pe_real_map.py` draws them. The pause map picture stays unchanged beside it, in `analysis/map_correction`, and routes are still read from it.
- Drawing it is part of building a region: a region isn't finished until its Real-map is right.
- The viewer shows it under Background as "Real-map" ([map-viewer.md](map-viewer.md)).
- **The game's own pause menu shows the Real-map** (owner, 2026-12-27), so the player's marker sits on the road. After building a region, run `tools/pe_real_map.py`, then `tools/pe_map_install.py install` with the game closed.

### Tools this adds

| Tool | What it does | First needed |
|---|---|---|
| `pe_real_map.py` | Draws the Real-map | Made on 2026-12-27 |
| `pe_neighbourhoods.py`, `pe_neighbourhood_plan.py`, `pe_yard_ground.py`, `pe_plan_page.py` | Read real neighbourhoods lot by lot, choose houses that fit our streets and terrain, draw their ground, and show the plan beside the real places. Since 2026-12-28 with `pe_house_study.py`, `pe_house_plots.py` and `pe_layers.py`: house, plot and fence are made separately, in layers. They replaced block copying after the owner's look on 2026-12-27 | Region 1 |
| Parts list | Every original bridge, tunnel, interchange and junction with its size, ends, heights and slopes, so scripts can pick one that fits | Region 1 for junctions, then the first region with each kind |

`pe_city_layout.py`, `pe_city_ground.py` and `pe_city_objects.py` below then only fill what block copying leaves.

## Context

Until now the work went in layers: all terrain, then all roads, then all buildings. The owner now wants whole regions finished end to end, so each needs only one quick check in game. Terrain is done everywhere, the road pilot beside Los Santos is installed and driven, and the city survey suggests a building for 2,630 of 2,693 drawn shapes. This plan replaces the stage order in `docs/road-plan.md`.

## Owner decisions

| Topic | Decision |
|---|---|
| Order | Start from complete and partly complete regions, and expand outward |
| Priority | Roads first, then the city |
| Railways | Laid as the map shows, with no working trains. Trains are later scope |
| Traffic and pedestrians | Added in every region |
| Testing | Build the whole region, then the owner checks it once in game |

Approving this plan also accepts the road pilot as the base of region 1. Each later region starts after the owner's yes to the one before.

## What "complete" means for a region

1. **Roads:** a road for every mapped highway, street, road and track, with its bridges, tunnels and interchanges, joined to existing roads. Unfinished existing roads inside the region are finished too.
2. **Rails:** track, banks, bridges and crossings in place. No train paths.
3. **City plan:** each block has a district type, buildings facing the street, and the essential buildings the survey asks for.
4. **Objects:** lamps, signals, signs, fences, bins, trees and plants, in the amounts finished cities use.
5. **Life:** traffic and pedestrians on the new streets, linked to the old network.
6. **Distance:** far versions of buildings and roads, so the city shows from afar.

Not included: trains, new interiors, working shops, missions and GPS changes.

## Order of regions

Road figures are km from the map viewer, with a 300-unit margin round each place. Buildings are from the city survey.

| # | Region | Buildings to place | Roads missing or partial | Why here |
|---:|---|---:|---:|---|
| 1 | Los Santos extension | 101 | 9 | Pilot roads stand; proves the whole method while small |
| 2 | Half-built city (south-east) | 733 | 24 | 100 km of roads exist; mostly buildings |
| 3 | Vice City north-west gap, then the rest of Vice City | 145 | 23 in the gap | Closes a finished city |
| 4 | Argal town | 73 | 53 | Partly built; many bridges |
| 5 | Jackalope city | 51, and 63 blocks with nothing drawn | 82 | Partly built; first large railway |
| 6 | Central city | 656 | 156 | Half finished; the largest |
| 7 | Basin town, North-east port, Upstate east shore | 32, and 26 blocks with nothing drawn | 110 | Partly built, smaller |
| 8 | Left city, Right city, Lake town and the other southern towns | about 425 | about 250 | New cities, reached from regions 1 and 5 |
| 9 | West city, Cape town, Highway town, High town | about 180 | about 117 | New places, reached from region 6 |
| 10 | Redland, countryside and small leftovers | the rest | the rest | Fills between finished regions |

The roads between two regions are built with the later one. Before each region I fix the height and direction of every road and rail leaving it and save them in its settings, so the neighbour meets them. This replaces the height plan for the whole map.

## Tools

**Reuse:**
- **Roads:** `tools/pe_road_net.py`, `pe_road_mesh.py`, `pe_road_cut.py`, `pe_terrain_guard.py`
- **Release:** `tools/pe_tile_release.py`, `pe_region_install.py`, `pe_preview.py`
- **City survey:** `plan.json`, `blocks.json`, `sets.json`, `recipes.json`, `models.json` and `tools/city-survey/`
- **In-game check:** `tools/pe_game_tour.py`, `pe_region_views.py` and `tools/game-check/`
- **Paths:** `fla4` and `fla4_node_heights` in `pe_world_formats.py`; `pe_map_install.py` as the pattern for changing one archive with undo
- **Plants and far versions:** `tools/pe_wetland.py`

**New, each made when the first region needs it:**

| Tool | What it does | First needed |
|---|---|---|
| `pe_city_layout.py` | Exact position, direction and ground height for each building with its signs and roof parts; keeps clear of roads and neighbours; fills blocks with nothing drawn | 1 |
| `pe_city_ground.py` | Block paving, yards and level building ground, from existing surfaces | 1 |
| `pe_city_objects.py` | Lamps, signals, signs, fences and trees along streets and in blocks | 1 |
| `pe_paths.py` | Writes traffic and pedestrian points and links into `paths.img`; undoes exactly | 1 |
| `pe_region_complete.py` | One command: plan, build, check, preview, stage and install a region | 1 |
| Joins on original ground | Finishes existing roads and cuts into copies of original ground | 2 |
| Bridge kit | Long, curved and high bridges from original pieces | 3 |
| Rail layer | Track, banks and crossings with gentle slopes; no train paths | first region with missing rail (2) |
| Tunnels and interchanges | Entrances, insides, ramps and crossings over roads | when a region has them |

Settings go in `config/region_builds.json`; hand corrections to buildings go there too, so a rebuild keeps them.

## How each region is built

1. **Plan.** Read [lessons.md](lessons.md). Rerun the survey from `blocks.py`, because roads have changed. Make the layout and look at a picture of every suggested building; replace wrong ones. About 1 in 8 were wrong in a sample outside Los Santos.
2. **Show.** The Real-map, roads, rails, blocks and buildings appear in the map viewer as a layer. The owner may comment, but I don't wait.
3. **Build** in order: roads, rails, block ground, buildings, objects, paths.
4. **Check** by script (below), then preview pictures.
5. **Install** in the working copy as releases that can be undone.
6. **Quick look by me** in game: one start, a few set places, one drive and the frame rate. Then I close the game.
7. **Owner checks** with a short list of places to visit. Fixes go in together, once.
8. **Record** what worked and what didn't in `docs/lessons.md` (also during every step above), and the state in `docs/regions.md`, `docs/SESSION_HANDOVER.md` and `KNOWN_ISSUES.md`.

## Region 1: Los Santos extension

- 34 empty blocks with drawn buildings, 5 with nothing drawn. The survey has picks for 97 of 101 buildings, including a grocery shop, restaurant, bar, clothes shop and hotel. I choose the last 4 by hand.
- Style follows Los Santos. Suggestions include models from other cities; I prefer Los Santos ones where the size fits.
- **Paths first, on one street.** I add a few points, start the game and see a car and a walker use them before writing the rest. If the game rejects the changed file, I undo it, finish the region without traffic and tell the owner.
- Also in this region: the pilot's second highway bridge gets driven, and the dirt track is made clearer.

## Checks

Scripts, on every region:
- The terrain guard passes; ground outside the work is unchanged.
- No building overlaps a road, rail, water or another building; none floats or sinks beyond its base.
- Every front faces a street or yard. Every model has its textures and collision.
- Paths: every link works both ways as intended, points lie on the road surface, old points keep their numbers, and undo restores the archive exactly.
- Object counts stay inside the limits in the game's settings, and density stays near that of finished cities.
- `tools/pe_baseline_verify.py` verifies every installed file, and all tests pass. New tools get tests, including faults put in on purpose.

In game: no crash, frame rate compared with the pilot's 80 to 110 and with finished Los Santos, and one drive on the main routes.

## Risks

- **Traffic paths** are the largest unknown: nobody here has added points before. That's why one street comes first.
- **Frame rate** in dense blocks. If it falls well below finished Los Santos, I thin small objects first.
- **Wrong buildings:** types come from names and shape, so each is looked at before use.
- **Original ground:** regions 2 to 7 touch it far more than the pilot. Changed copies go only in the working copy; `game/` is never touched.

## First steps

1. Done on 2026-12-27: the rules and region order are recorded in `docs/direction.md`, `docs/roadmap.md` and `docs/road-plan.md`.
2. Test traffic paths on one pilot street.
3. Build the layout, ground and object tools, then region 1 complete.
4. Report with pictures and a list of places to visit, and wait for the owner's check before region 2.

This plan includes starting the game myself for the path test and the quick look in each region. Nothing is committed unless the owner asks.
