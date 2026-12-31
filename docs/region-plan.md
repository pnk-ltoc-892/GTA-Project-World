# Region plan: build the world one complete region at a time

> **Carried out: this plan led to Version 1.** Kept for its rules, reasons and lists. The state today is in [STATUS.md](STATUS.md).

**First approved by the owner on 2026-12-27.** The goal, order and styles were changed on 2026-12-28; [direction.md](direction.md) comes first where they differ. The state of the work and the in-game lessons are in [STATUS.md](STATUS.md).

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
- **How to decide:** try the drawn layout with existing parts once. If it needs new models or long work by hand, take the nearest layout that existing parts can make, and note the change in the region's row in [LEARNINGS.md](LEARNINGS.md).

### The Real-map

- It starts as a copy of the corrected pause map. Each region saves the shapes it built differently in `analysis/real_map/shapes/<number>-<region>.json`; `tools/pe_real_map.py` draws them. The pause map picture stays unchanged beside it, in `analysis/map_correction`, and routes are still read from it.
- Drawing it is part of building a region: a region isn't finished until its Real-map is right.
- The latest map (`tools/pe_latest_map.py`) starts from it, takes off what the game lacks and marks what is still to build in pink. It is the only view of the viewer ([map-viewer.md](map-viewer.md)).
- **The game's own pause menu shows the latest map** (owner, 2026-12-27 and 2026-12-30), so the player's marker sits on the road. After building a region, run `tools/pe_real_map.py`, `tools/pe_map_build.py`, `tools/city-rules/gap_survey.py`, `tools/pe_latest_map.py`, then `tools/pe_map_install.py install` with the game closed. The stage `install` of `build_region.py` does it.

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
| Testing | Build the whole region, then one check in game at the end |


## What "complete" means for a region

1. **Roads:** a road for every mapped highway, street, road and track, with its bridges, tunnels and interchanges, joined to existing roads. Unfinished existing roads inside the region are finished too.
2. **Rails:** track, banks, bridges and crossings in place. No train paths.
3. **City plan:** each block has a district type, buildings facing the street, and the essential buildings the survey asks for.
4. **Objects:** lamps, signals, signs, fences, bins, trees and plants, in the amounts finished cities use.
5. **Life:** traffic and pedestrians on the new streets, linked to the old network.
6. **Distance:** far versions of buildings and roads, so the city shows from afar.

Not included: trains, new interiors, working shops, missions and GPS changes.

## Order of regions

Changed on 2026-12-28 with the owner's new goal ([direction.md](direction.md)); **approved by the owner the same day**. What each region resembles, copies, keeps and leaves out is on its page in [region-plans/](region-plans/README.md). The same plan is in the map viewer under "New map".

| Round | Regions | Effort | Why now |
|---:|---|---|---|
| done | Los Santos extension, Vice City | | |
| 0 | Repairs: the Vice City crossing, objects touching roads | small | Tries the compact interchange and the no-object zones on a finished place |
| 1 | Argal town; Anywhere City | small | First regions with the new tools, and the smallest |
| 2 | Jackalope city; Half-built city; the southern towns | large, medium, medium | Much of their roads stands |
| 3 | Left city with Lake town; Right city; Basin town with the North-east port | large, medium, large | Need the southern towns' and Jackalope's ends |
| 4 | Central city; West city; the northern towns | large, medium, large | The largest city, with what was learned |
| 5 | Redland and small leftovers, then the railways of the whole map | large | Fills between finished regions |

**Changed while building, 2026-12-28:** round 0 comes last, as the owner asked. The regions whose blocks lie on our own ground come first and together: Argal town, Southern towns, Right city, Left city, West city, Northern towns. Then Jackalope city, Central city and Basin town, also on our own ground. Half-built city, Redland and Anywhere City come last, because they need a tool for blocks between original streets.

**Decided by the owner on 2026-12-30:** the smaller places first: Half-built city, what Argal town still lacks, Anywhere City, then everything south of Anywhere City with its roads and activity places. Central city and the other northern regions follow.

**One city at a time (owner, 2026-12-29):** a city is built, installed, checked in game and corrected before the next one starts. Regions are no longer prepared side by side. Each has its own settings file, model numbers and fixed heights at its borders; every release builds on the one before. **Changed the same day:** Argal town, then the south up to Jackalope city (08a, 05, 02 and the part of 10 south of y 2600), with one combined check in game at the end instead of one for each city; then West city and the north.

## Last pass: activity areas in the finished regions

Asked for by the owner on 2026-12-29. These regions were built and approved before the rule of complete cities and lively roads ([direction.md](direction.md)). They are filled up after the last new region, with the tools made for Argal town and after it. Nothing that stands is taken away: only open blocks and roadsides are used.

| Region | What is missing |
|---|---|
| Right city | 30 essential buildings of its plan (2 fuel stations, police, fire station, clinic, school, 4 places to eat, shops and others); on open blocks 4 car parks, 3 parks, 2 squares, 2 green areas; stadium, station and a farm; the airport; stops and roadside objects along 6.7 km of highway and 13.5 km of country road |
| Southern towns | 12 essential buildings (3 each of church, fuel station, grocery shop, place to eat); beach at 8760, -6723; stops, small farms and roadside objects along 9.5 km of highway and 30.3 km of country road |
| Vice City | To be counted first: activity places of the island town, harbour island and southern village against the measured shares; stops along the highways. Vice City parts only |
| Los Santos extension | To be counted first, the same way |

Measured on 2026-12-29: our city streets carry about 45 street objects per km, but both newest regions together have 3 along 16 km of highway and 38 along 44 km of country road.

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

1. **Plan.** Read [LEARNINGS.md](LEARNINGS.md). Rerun the survey from `blocks.py`, because roads have changed. Make the layout and look at a picture of every suggested building; replace wrong ones. About 1 in 8 were wrong in a sample outside Los Santos.
2. **Show.** The Real-map, roads, rails, blocks and buildings appear in the map viewer as a layer. The owner may comment, but I don't wait.
3. **Build** in order: roads, rails, block ground, buildings, objects, paths.
4. **Check** by script (below), then preview pictures.
5. **Install** in `root/` as releases that can be undone.
6. **Quick look by me** in game: one start, a few set places, one drive and the frame rate. Then I close the game.
7. **Owner checks** with a short list of places to visit. Fixes go in together, once.
8. **Record** what worked and what didn't in `docs/LEARNINGS.md` (also during every step above), and the state in `docs/regions.md`, `docs/STATUS.md` and `KNOWN_ISSUES.md`.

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
- **Original ground:** regions 2 to 7 touch it far more than the pilot. Changed copies go only in `root/`; `game/` is never touched.

## First steps

1. Done on 2026-12-27: the rules and region order are recorded in `docs/direction.md`, `docs/road-plan.md`.
2. Test traffic paths on one pilot street.
3. Build the layout, ground and object tools, then region 1 complete.
4. Report with pictures and a list of places to visit, and wait for the owner's check before region 2.

This plan includes starting the game myself for the path test and the quick look in each region. Nothing is committed unless the owner asks.
