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

`tools/pe_world_survey.py` (about 30 seconds, read only) compares the pause map with the original game's ground and the regions built so far. It writes `world.json` and `world.png` to `analysis/region_boundaries`. After the inner gaps, on 2026-12-25: 302.0M of mapped land, 204.3M finished, 97.7M missing, of which 36.7M is within 1,000 units of a finished edge. Three large gaps hold most of the rest: north-west (39.8M), south (35.3M) and north-east (14.5M). Its totals replace the earlier 119M missing estimate.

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
- Left to fix: 241 of 5,203 points on the reserved routes are steeper than 20%, and the finished ground has a hole near (12470, 2745) that was there before this work.

### Bay peninsula

Terrain and water, installed in the working copy and approved by the owner on 2026-12-25 from the automatic checks and screenshots, without a manual visit. It covers about 5.35 km² south and east of the northern city centre: mostly level farmland at 10 to 15 units, low rough ridges along the map's brown tracks, a south hill block behind a small river, and an east strip. It has no roads, rail, buildings or trees yet.

- Settings: `bay-peninsula` in `config/regions.json` and `config/recipes/farm-lowland.json`
- Build: `tools/pe_water_plan.py`, `tools/pe_region_terrain.py`, `tools/pe_region_release.py`, `tools/pe_region_check.py`, `tools/pe_water_release.py`, each followed by `bay-peninsula`. To undo, roll back the water first, then the terrain.
- `landings` lets the ground rise to a bridge end. `not_an_edge` lists placements that count as ground but are not joined. `keep_existing` keeps older flat ground, here along the unfinished city edge.
- Water fills the bay north to y 11800 and the inlet east to x 11800. Beyond y 9300 it has no bed.
- The checker still fails two rules: 17 short open edges (limit 12) and 95% of edge pieces joined (limit 97%). Most are at the waterline.
- The older flat ground at the city edge (y 8625) is much brighter than the new grass.
- The `HIGHL_` headland in the bay (x 8040 to 8800, y 7950 to 11300) is original and is not on the pause map. It was left alone.

### Basin town and inner gaps

Terrain for the basin (1.6 km²) and 27 groups of smaller gaps inside finished land (7.1 km²), installed together on 2026-12-25 and waiting for the owner's review. Heights, ground texture and light come from the edges around each gap. There are no new roads, buildings or trees. The basin has no dirt tracks or town levels yet; those belong with its road plan.

- List of gaps: `config/inner_gaps.json`, written by `tools/pe_inner_gaps.py select` from the world survey. Don't run `select` again while the gaps are installed. Rules: `config/recipes/inner-gap.json`.
- Build: `tools/pe_inner_gaps.py plan`, `stage`, `check`, then `tools/pe_water_plan.py` and `tools/pe_water_release.py` with `inner-gaps`. Roll back the water, then the terrain, before planning again.
- Ground runs under real bridges and joins every other edge. Trees, signs and small buildings are not treated as edges.
- Textures cut short at small sizes turn black in the distance, so the tool skips them. The original city paving `wb_road93` and `wb_road94` does look black from above.
- 88 water pieces cover missing sea and ponds at four of the gaps.
- The checker passes shape, collision, doubling and site rules everywhere. Some gaps fail the others, mostly in cities: 13 of 28 have more than 12 short open edges, 10 join under 97% of edges, 8 have steps, 6 have more than 5 small holes, 14 have steep strips on mapped routes, 3 have a few points too high under bridges, and the basin has 13 overlapping points.
- Left alone: 62 gaps (2.7 km²) that already have original sea bed, 27 islands and loose coast strips (2.0 km²), 77 mostly covered already (0.8 km²), and one with a model the reader can't open.

## Known problems

1. **Fixed: release packages were locked.** The owner restored access. All 57 packages are readable and match their checksums.
2. **Fixed: the installer's baseline went stale.** `tools/pe_construction_trial.py` now updates it after each install or rollback of the working copy.
3. **New terrain covers mapped roads.** 7,371 of 19,376 new terrain cells show road-coloured pixels on the pause map. Earlier work avoided only roads that have navigation data.
4. **Navigation does not match the new road.** 174 of 178 sampled path nodes were more than 1 unit off the pavement height.
5. **Bullworth's zone is misplaced.** Its 1,156 objects stand at X 13,347 to 14,173, Y 11,461 to 12,839. The `BLW01` zone box is about 5,000 units west, holds no objects, and was used for the earlier isolation check.
6. **Two audit measures mislead.** The primary-pair counts in [WHOLE_WORLD_GAP_ASSESSMENT.md](WHOLE_WORLD_GAP_ASSESSMENT.md) are route lengths from Los Santos, not roads inside each region. The road-contact survey checked only models classed as roads, so it probably overstates missing pavement. It finds contact at both ends for only 4% of road length in the original Desert.

## How sure we are

**Verified on 2026-12-25**
- All 2,131 tracked files in the working copy match the SHA-256 baseline.
- All 114 tests pass.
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
