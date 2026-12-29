# Project context

State of the world map on 2026-12-25, checked against the installed files and databases. What happens next is in the [roadmap](roadmap.md).

Lengths are in game units, and 1 km is 1,000 units. Areas are in millions of square units (M). Paths under `analysis/` and `game/` exist only on the owner's machine and are not in Git.

## Goal

The pause-menu map shows a complete world, but much of it was never built in the playable game. The goal is to build the world to match that map and connect it end to end.

## Engine and data

| Part | Where |
|---|---|
| Engine | GTA San Andreas 1.0 with PECore, fastman92 limit adjuster, Mod Loader and CLEO |
| World frame | 48,000 x 48,000 units, centred on 0, 0 |
| Load list | `data/gta.dat` names the model archives (IMG), object definitions (IDE) and placements (IPL) |
| Zones | `S&S/ZON/*.zon` |
| Water | `data/water.dat` |
| AI navigation | `S&S/Cdimages/default/paths.img` |
| GPS | `data/pecore_gps_graph.pegg` |
| Trains | `data/Paths/tracks*.dat` |
| Reference map | `S&S/Cdimages/default/radar.img`, 9,216 tiles of 500 x 500 units, read by `tools/pe_world_radar.py` |

`game/` is the untouched original. All construction goes into the working copy, `analysis/phase6_working_game`. `analysis/project_eagle_world.sqlite` indexes only the original game, so it does not contain anything built since.

## Status by phase

| Phase | Done | Partial or missing |
|---|---|---|
| Terrain and water | 72.8M of ground installed | 4.2M of screened gaps, 1.7M of road corridor, 103.4M unresolved. One river channel's water extended. The new ground is nearly flat. |
| World objects | 1 building and 1 streetlamp | No original-game objects stand on the new terrain |
| Roads and rails | About 3.0 km of road and 11 junction repairs | No rails, no finished water crossing, no navigation changes installed |
| Full review | Ground contact checked in game at sampled spots | No full drives, streaming, frame rate or save/reload review |

## Status by region

"Unresolved" is land where the map, water data and existing objects disagree. The last column counts 62.5 x 62.5 cells that look like road on the pause map but have no navigation route nearby. It is an estimate from map colours.

| Region | New terrain | Known gaps | Unresolved | Mapped road without navigation |
|---|---:|---:|---:|---:|
| 0 Unzoned land | 5.02M | 0.39M | 12.86M | 787 |
| 1 Los Santos | 0 | 0 | 0.91M | 0 |
| 2 San Fierro | 0 | 0 | 1.38M | 0 |
| 3 Las Venturas | 0 | 0 | 0.57M | 18 |
| 4 Desert | 0 | 0 | 0.51M | 0 |
| 5 Liberty City | under 0.01M | under 0.01M | 4.85M | 79 |
| 6 Vice City | small fills | 0 | 14.77M | 236 |
| 7 Rose City | 0.01M | 0 | 0.73M | 0 |
| 8 Carcer City | 2.06M | 0.18M | 4.86M | 411 |
| 9 Cheyenne / Frostwater | 2.35M | 0.08M | 5.22M | 376 |
| 10 Independence | 0.01M | under 0.01M | 2.21M | 6 |
| 11 Jackalope | 0.16M | 0.05M | 3.92M | 106 |
| 12 Cottonmouth | 1.22M | 0.07M | 4.63M | 190 |
| 13 Upstate Liberty | 2.19M | 0.09M | 6.30M | 473 |
| 15 Rose City countryside | 0.07M | 0.01M | 2.42M | 39 |
| 22 Redland 02 | 18.75M | 0.46M | 8.47M | 2,034 |
| 23 Redland 03 | 24.57M | 3.66M | 7.88M | 2,930 |
| 24 Redland 04 | 0.02M | under 0.01M | 3.77M | 33 |
| 25 Redland 05 | 12.47M | 0.44M | 8.13M | 2,070 |
| 26 Redland 06 | 0.41M | 0.03M | 3.80M | 40 |
| 27 Redland 07 | 2.62M | 0.38M | 4.30M | 359 |
| 28 Redland 08 | 0.94M | 0.04M | 0.95M | 133 |

Region 14 is Bullworth, covered below. Region 16 has the same bounds as region 4. "Known gaps" includes road corridors.

### World survey

`tools/pe_world_survey.py` (about 30 seconds, read only) compares the pause map with the original game's ground and the regions built so far. It writes `world.json` and `world.png` to `analysis/region_boundaries`. With every region built, on 2026-12-26: 302.0M of mapped land, 299.3M finished (99%), 2.7M called missing, nearly all of it original beaches, swamp and river beds under water.

- The flat ground generated before the pilot counts as missing, because regions replace it.
- 192 ground models that the reader can't open are counted by their footprint.

### Argal river gap (pilot region)

Terrain only, installed in the working copy and approved by the owner on 2026-12-25. It covers about 5.2 km² between x 9800 to 12900 and y 2050 to 5450: both river banks, the island, level sites for the stadium, airfield and town, and reserved road and rail routes. It has no roads, rail, buildings or trees yet.

- Settings: `config/regions.json` and `config/recipes/river-lowland.json`
- Build, package and check: `tools/pe_region_terrain.py`, `tools/pe_region_release.py` and `tools/pe_region_check.py`, each followed by `argal-river`
- Install or undo: `tools/pe_construction_trial.py`. Roll back before packaging a changed version.
- In-game screenshots: `tools/pe_game_tour.py`
- Flying around to inspect: press O in the working copy. `tools/pe_fly_mod.py install` or `restore` swaps the carpet script `CLEO/ff.cs`. The J checkpoints are in `config/fly_checkpoints.json`; run `install` again after changing them.
- Water: `tools/pe_water_release.py argal-river` added seven rectangles from `config/regions.json` to `data/water.dat`, so the south-east channel now reaches its east shore. It is a separate release on top of the terrain; roll it back first to undo the terrain.
- Open issues: AR1 and AR2 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

### Bay peninsula

Terrain and water, installed in the working copy and approved by the owner on 2026-12-25 from the automatic checks and screenshots, without a manual visit. It covers about 5.35 km² south and east of the northern city centre: mostly level farmland at 10 to 15 units, low rough ridges along the map's brown tracks, a south hill block behind a small river, and an east strip. It has no roads, rail, buildings or trees yet.

- Settings: `bay-peninsula` in `config/regions.json` and `config/recipes/farm-lowland.json`
- Build: `tools/pe_water_plan.py`, `tools/pe_region_terrain.py`, `tools/pe_region_release.py`, `tools/pe_region_check.py`, `tools/pe_water_release.py`, each followed by `bay-peninsula`. To undo, roll back the water first, then the terrain.
- `landings` lets the ground rise to a bridge end. `not_an_edge` lists placements that count as ground but are not joined. `keep_existing` keeps older flat ground, here along the unfinished city edge.
- Water fills the bay north to y 11800 and the inlet east to x 11800. Beyond y 9300 it has no bed.
- Open issues: BP1 to BP4 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md). The checker still fails two rules, open edges and joined edges.
- The `HIGHL_` headland in the bay (x 8040 to 8800, y 7950 to 11300) is original and is not on the pause map. It was left alone.

### Basin town and inner gaps

Terrain for the basin (1.6 km²) and 27 groups of smaller gaps inside finished land (7.1 km²), installed together on 2026-12-25 and approved by the owner on 2026-12-26. Heights, ground texture and light come from the edges around each gap. There are no new roads, buildings or trees. The basin has no dirt tracks or town levels yet; those belong with its road plan.

- List of gaps: `config/inner_gaps.json`, written by `tools/pe_inner_gaps.py select` from the world survey. Don't run `select` again while the gaps are installed. Rules: `config/recipes/inner-gap.json`.
- Build: `tools/pe_inner_gaps.py plan`, `stage`, `check`, then `tools/pe_water_plan.py` and `tools/pe_water_release.py` with `inner-gaps`. Roll back the water, then the terrain, before planning again.
- Ground runs under real bridges and joins every other edge. Trees, signs and small buildings are not treated as edges.
- Textures cut short at small sizes turn black in the distance, so the tool skips them.
- 88 water pieces cover missing sea and ponds at four of the gaps.
- The checker passes shape, collision, doubling and site rules everywhere. What fails in each gap, and the places left unfilled, is listed as IG0 to IG91 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

### North-east hills

Terrain and water, installed in the working copy and approved by the owner on 2026-12-26. It covers 14.6 km²: the land around the raised city plateau and Bullworth, and the far north tip with the airfield. The pause map's colours set the shape: light green is a rounded hill, grey a rocky ridge, brown a dirt trail and yellow a beach. The airfield, the town beside it and the port are level ground. There are no new roads, bridges, buildings or trees. Bullworth stays unconnected.

- Plan: `tools/pe_hill_region.py north-east` (about 5 minutes; `--same-survey` takes about 3 and reuses the reading step if the land outline is unchanged). Rules: `config/recipes/river-hills.json`. Places: `north-east` in `config/regions.json`.
- Then `tools/pe_region_release.py`, `tools/pe_region_check.py`, `tools/pe_water_plan.py` and `tools/pe_water_release.py`, each with `north-east`. Roll back with `tools/pe_region_install.py rollback north-east` before planning again.
- The plan reads the missing land from the world survey, and the survey counts any saved plan as finished. Before a full replan, move `analysis/regions/north-east/plan.pickle` away and run `tools/pe_world_survey.py`.
- The main river has one unbroken water surface from the west sea to the east. The side river and the tip's two rivers are joined to it or the sea. Roads hide some stretches on the pause map; `channels` in the settings opens them.
- `also` lists places the survey counts as finished but that have empty pockets: Bullworth, the west river bank, the plateau's east edge and the highway junction. Only places without ground are filled.
- Original sea bed under mapped land is covered. Original cliffs and Bullworth's walls continue underground, so planning cuts them off just above water level; the models are unchanged.
- The checker passes 10 of 14 rules. It fails open edges, joined edges (96.4%, 97% wanted), steps and small holes, mostly against walls and in Bullworth. The places are NE1 to NE13 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

### South: gaps and pilot

Terrain installed in the working copy on 2026-12-26 and since approved by the owner. The concept for the whole south is in `analysis/proposals/south` (`concept.py`, `view3d.py`, `review.html`).

- **Los Santos extension** (`los-santos-east`, 0.6 km²): level ground at about 9 beside the city. **Vice City gaps** (`vice-gaps`, 2.0 km²): wetland, islets, airport edges and the southern island, all below 20. Both use `config/recipes/flat-coast.json`. The sea was already there, so they have no water package.
- **Los Santos extension city** (`los-santos-city`, installed 2026-12-27, approved 2026-12-28): 160 houses from similar Los Santos neighbourhoods, each on its own planned plot with path and fence, with their ground, plants and fences, and lamps, traffic and walkers on the road pilot's streets. Settings are in `config/region_builds.json` and `config/paths.json`.
- **Vice City** (`vice-island`, `vice-highways`, `vice-island-city`, installed 2026-12-28, waiting for the owner's test): streets, raised highways with a cloverleaf and long bridges, 238 buildings from Vice City's own neighbourhoods, plants, lamps, traffic and walkers. Settings are in `config/road_areas.json`, `config/highways.json`, `config/region_builds.json` and `config/paths.json`.
- **South pilot** (`south-pilot`, 2.2 km²): a desert ridge up to 124, ponds, hills and river bank. It uses `config/recipes/hill-country.json`, whose shapes are borrowed from the snow mountain's lower slopes and the dry canyon.
- `hills` in the settings places named hills. `settle` levels flat country to one height. `guides_below` drops road points that float in the sky. `soft_guides` uses original road heights as a hint instead of pinning the ground.
- `climb` in the recipe makes brown tracks rise and fall in waves and cut through hills. `route_limit` caps the grade between neighbouring points of mapped roads and rail.
- Measured on the pilot: tracks have a middle grade of 12%, 30% at the steep end, and 56% of their length is steeper than 10%. Road corridors: middle grade 7.8%, and 14 of 1,687 points above 20% in the project's check.

### South: stages 1 to 6

Terrain and water installed in the working copy on 2026-12-26 and since approved by the owner. The regions are `south-dry-north`, `south-east-city`, `south-north-west`, `south-west-city`, `south-hills`, `south-swamp`, `south-tip` and `south-seams` (the borders between stages, one island and the lake bed).

- With every neighbour installed, `pe_region_check.py` finds one hole in the seven stages, and 10,668 of 10,717 edge pieces join. Run on an installed region it always fails "overlap", and can fail "engine limits", because it compares the region with itself.
- The airport and both cities are level sites (`cities`). The swamp uses `config/recipes/wetland-coast.json`, with plants copied from the original swamp by `tools/pe_wetland.py`.
- Every stage was looked at in game. What is left is SO1 to SO8 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

### North: Central city and Farm belt

Terrain and water (`north-farm-city`, 6.3 km²) installed in the working copy on 2026-12-26 and since approved by the owner. It uses `config/recipes/farm-plain.json`.

- The farms and the city lie mostly between 5 and 16. The city ground takes its level from the finished half and the old road points (`cities` with no height).
- `fields` in the recipe plants ploughed land, hay and dry grass in plots, only where the map draws olive fields and clear of tracks and roads.
- `channels` marks three quays where the canal bed runs under a mapped road.
- What is left is NC1 to NC6 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

### North: North cape and Bridge islands

Terrain and water (`north-cape`, 4.3 km²) installed in the working copy on 2026-12-26 and since approved by the owner. It uses `config/recipes/green-cape.json`.

- The cape climbs from about 10 at the bridge end to about 45 beside the snow (`climbs`). The main bridge island is mostly 9 to 42 high with tops above 50.
- The stage also fills the sea that was missing along the north coast, up to y 15000 and west to x -3100 (`sea`).
- What is left is CI1 to CI4 in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

### North: snow, runway, green hills and west coast

All installed on 2026-12-26 and since approved by the owner. Approved heights are in `config/heights/`.

| Region | Area | Recipe | What it is |
|---|---:|---|---|
| `north-snow` | 11.4 km² | `snow-mountain` | Built-up snow mountain, towns on level ground at 88 and 112, peaks up to 276, off-road tracks |
| `north-runway` | 8.2 km² | `granite-mountain` | Grey rock tops without snow, runway ground level at 138 |
| `north-green` | 5.1 km² | `tor-farmland` | Mostly flat farmland with crop fields and tors |
| `north-west-coast` | 5.4 km² | `city-coast` | Airport ground at 8, city ground at 12, off-road islands |

### East shore, last gaps and repairs

- `east-shore` (0.5 km², `cliff-shore`): the strip below the plateau cliffs, with the cliffs' own rock texture.
- `inner-gaps-2`, `-3` and `-4`: 281 small fills, 3.3 km² together. They stay 0.3 below building floors.
- `missing-textures`: 112 original objects (224 with distant versions) that never drew, most of them at the airport near 7100, 4700.
- `water-tidy`: the project's added water in 1,790 pieces instead of 2,930, so the game's water list stays inside its limit.

### Water and its bottoms

`sea-floor` (installed on 2026-12-26, approved on 2026-12-27) gives all mapped water near land a surface to swim in and a solid bottom.

- Water: about 100 km² added, nearly all of it sea off the east coast, plus the bay between the two eastern peninsulas, rivers, creeks and lakes. Three hill ponds have their own levels: 13 at 11020, -1390; 24 at 6500, 2100; 50 at 6090, 1710.
- Bottom: 79.4 km² in 962 models, out to 600 from every coast and across every bay. Median depth 22; the outer edge ends near 58.
- Depths follow the original cities, steep below hills and gentle at flat shores. Textures are San Andreas' own (`seabed`).
- Checked in game: the player floats at nine of ten test places and, diving hard, is stopped 1 above the bottom at three. The tenth place was a river bank.
- Limits used: 8,613 of 9,999 water list entries and 12,742 of 15,200 water corners.


## Known problems

Open issues, by region and place, are in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md). They wait for the final pass over the finished map.

**Two audit measures mislead.** The primary-pair counts in [WHOLE_WORLD_GAP_ASSESSMENT.md](WHOLE_WORLD_GAP_ASSESSMENT.md) are route lengths from Los Santos, not roads inside each region. The road-contact survey checked only models classed as roads, so it probably overstates missing pavement. It finds contact at both ends for only 4% of road length in the original Desert.

## How sure we are

**Verified on 2026-12-25**
- All 2,131 tracked files in the working copy match the SHA-256 baseline.
- All 119 tests pass.
- Terrain areas, object counts and Bullworth's position.

**From earlier project records**
- The owner confirmed the Anne-Argal South road and the Cottonmouth building in game.
- Ground contact and navigation measurements. See [TEST_RESULTS.md](../TEST_RESULTS.md).

**Inferred**
- Which map pixels are roads. The colour rule matched 63% of known road points, and other dark features can match too.
- What the unresolved areas really are.
- That `radar.img` matches what the pause menu draws. `ProperRadarSA` adds its own menu tiles.

**Not checked, and how to check it**

| Question | Check |
|---|---|
| Are there holes where new ground meets old? | Walk the edges of Redland 02, 03 and 05 |
| Does the pause menu match `radar.img`? | Compare pause-map screenshots of three landmarks |
| Do streaming, frame rate and save/reload hold up? | Drive the new road near (8795, -1855), then save and reload there |
| Do the trains work? | Ride each line and note where it stops |
