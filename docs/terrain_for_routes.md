# Roads, rails, bridges and tunnels on our terrain

What building the terrain taught us, and what it means for connecting every city and region. Written 2026-12-27. Read it with the `world-connectivity` skill (`.claude/skills`), which says how the *original* game builds routes, and [road-survey.md](road-survey.md). This file covers *our* ground. To change ground or water, see [terrain_toolkit.md](terrain_toolkit.md).

**[M]** is measured, **[R]** is our recommendation and not tried yet.

## Owner's rules that decide everything else

- Connectivity comes first. Build every road, track and rail line on the pause map, end to end.
- Reuse existing roads, rails, bridges and tunnel pieces. A road that continues an existing one keeps its surface.
- Terrain was shaped with these routes in mind: gentle along highways, roads and rail, level at junctions and in towns.
- Brown tracks are for fun: they climb, crest and cut through hills. Don't flatten them. The tops around the snowfield tracks stay smooth.
- West islands are off-road only. Bullworth stays without a road link.
- Show the owner the plan before building.

## What the ground is like along the mapped routes [M]

Grade of our ground along mapped roads, tracks and rail together, over about 100 units. It shows where the ground can carry a road as it is and where it must be shaped.

| Region | Median | 90% are under | Above 7% | Above 20% | Steepest places (x, y) |
|---|---:|---:|---:|---:|---|
| `argal-river` | 4% | 12% | 30% | 1% | 12038, 2588 |
| `bay-peninsula` | 3% | 10% | 21% | 2% | 7400, 6512; 8350, 6100 |
| `north-east` | 6% | 15% | 39% | 5% | 12175, 9125; 16788, 10212; 16462, 12588 |
| `los-santos-east` | 2% | 5% | 4% | 0% | |
| `vice-gaps` | 2% | 5% | 5% | 0% | 13188, -9038 |
| `south-pilot` | 7% | 10% | 52% | 1% | 7642, -1585 |
| `south-dry-north` | 3% | 8% | 16% | 0% | 6635, -310 |
| `south-east-city` | 1% | 7% | 10% | 1% | 8798, -3970 |
| `south-north-west` | 7% | 9% | 53% | 2% | 5300, -2035; 4850, -772 |
| `south-west-city` | 2% | 9% | 33% | 0% | 5900, -1898 |
| `south-hills` | 8% | 9% | 55% | 1% | 7012, -4760; 8025, -4672 |
| `south-swamp` | 2% | 5% | 6% | 0% | |
| `south-tip` | 8% | 9% | 60% | 0% | 6410, -6435 |
| `north-farm-city` | 1% | 5% | 5% | 0% | 6612, 10162 |
| `north-cape` | 2% | 7% | 13% | 1% | 11362, 12088; 6000, 12538 |
| `north-snow` | 7% | 11% | 53% | 2% | 1150, 11950; 1000, 11012 |
| `north-runway` | 7% | 13% | 52% | 2% | 1050, 9988; 2288, 8425 |
| `north-green` | 3% | 6% | 3% | 0% | |
| `north-west-coast` | 3% | 7% | 18% | 1% | -2275, 10075; -2800, 10188 |
| `east-shore` | 7% | 19% | 53% | 10% | 15862, 9012; 15238, 8888 |

What this means [R]:

- **Roads and tracks fit almost everywhere** with small cuts and banks.
- **Highways (up to about 7%) and rail (aim under 5%) need their own height profile** in the hill regions: south pilot, north-west, hills and tip, the snowfield and runway mountain. Lay out the rail line first, then highways, then roads, and shape the ground to them.
- **Nearly every spot above 20% is at a river bank, an old cliff or a bridge landing.** Treat those as bridge or tunnel sites, not as roads to flatten.

## Heights to connect to

| Place | Ground level | Place | Ground level |
|---|---:|---|---:|
| South: right city | 22 | South: left city | 9 |
| South: airport | 18 | South: lake town | 16 |
| South: suburb | 24 | South-west town | 14 |
| Star monument | 26 | Tip town | 8 |
| East island towns | 5 | Cape town | 35 |
| Snow: highway town | 88 | Snow: high town | 112 |
| Runway mountain | 138 | West city centre | 12 |
| West airport | 8 | Sea level | 0 |

Outlines are under `cities` in `config/regions.json`, approved height maps in `config/heights/`. Streets inside a town stay at its level. The climb belongs outside it.

## Bridges

`tools/pe_route_crossings.py` measured every mapped route over water and wrote `config/route_crossings.json` [M]:

- 201 crossings. **65 already have a deck, 136 are still to build:** 118 road or track and 18 rail.
- 61 of the missing ones are longer than 100, 22 longer than 200, 3 longer than 300.
- The numbers are estimates on a 25-unit grid. Measure each site first. A line drawn with breaks can count as several crossings.

Longest missing crossings:

| Place (x, y) | Length | Water depth | Bank heights | Kind |
|---|---:|---:|---|---|
| 6898, 10075 | 379 | 22 | 11 to 19 | road, central city |
| 14622, 11248 | 351 | 8 | 3 to 6 | road |
| 6008, 8587 | 305 | 22 | 2 to 11 | road, central city |
| 13187, -7515 | 294 | 37 | 3 to 4 | road, Vice City swamp |
| -2151, 10824 | 282 | 9 | 2 to 11 | road, west city |
| 13788, -8999 | 282 | 14 | 5 to 8 | road |
| 9148, 8947 | 276 | 11 | 1 to 4 | road |
| 3956, -4446 | 262 | 10 | 6 to 9 | road, left city harbour |
| 11294, 9428 | 227 | 8 | 10 to 16 | rail |
| 7238, 5988 | 225 | 18 | 45 to 47 | rail |
| 3978, -312 | 202 | 8 | 2 to 5 | rail |
| 9282, -4285 | 185 | 8 | 3 to 6 | rail |

How to land them on our ground [R]:

- **Look at both bank heights before choosing a deck.** Original road bridges stand 6 to 43 high, most often about 14. Many of our banks are only 2 to 12 high, so the approach has to climb to the deck on a bank. Allow about 15 to 20 units of approach for each unit of climb.
- **Shape the landing, not the shore.** Raise the ground to the deck behind the shoreline and leave the beach or river edge as it is.
- **Piers can stand on a real bottom now.** Near land, all water has a solid bed. Read its depth with `tools/pe_ground_scan.py at x,y`.
- **Unequal banks** (7801, 6160: 4 and 40; 8538, 8175: 2 and 55) want a sloping deck, a longer line, or a tunnel on the high side.
- **Rail bridges first.** Rail has the smallest slope allowance, so its deck height decides what passes under or over it.
- `channels` in `config/regions.json` marks where a river runs hidden under a road on the map. Each one is a bridge site.

## Tunnels and underpasses

- **Anything below height 0 can be under water.** Water lies as flat sheets at sea level, and since the last repack they also run unseen under solid land [M]. A tunnel or underpass dug below 0 would be flooded. After installing one: `pe_sea_floor.py survey`, then roll back, repack and install `water-tidy` again. The repack keeps water out from under places with ground below 0.3, except where the map itself shows water [M].
- **A tunnel under a river or the sea** can't be cleared that way. The original game gives water over tunnels a limited depth (the last number on a line in `water.dat` is 3 instead of 1). Our water tools only write 1 [M]. Try this on one place first, or use a bridge.
- **Cut the ground open at the portal.** Our terrain is one closed surface, drawn and solid. A portal placed on it stays blocked until the ground inside the opening is removed from both.
- **Our terrain is a thin shell.** From inside a tunnel the hill's underside is invisible, so use tunnel pieces with their own walls and ceiling.
- **Likely tunnel sites:** grey lines on the map outside the snowfield, the steepest spots in the table above, and 7642, -1600, where original road points run at 0 to 4 under ground at 26 to 50 (issue SP1).

## Meeting the terrain without the faults we already had

| Fault we had | Rule for routes |
|---|---|
| Two surfaces at one height flicker | Cut the ground to the road's edge. Never lay a road on top of it |
| Slits where new ground met old | Use the neighbour's exact edge points. Don't round or resample them |
| Plans joined to things not installed yet | Plan each piece against what is installed at that moment |
| Fills cut through building floors | Keep ground 0.3 below floors and pavements that already exist |
| Models with no texture file were invisible but solid | Check that a borrowed road or bridge texture file exists before using it. 53 dictionaries of the airport town don't |
| Pale rock beside dark cliffs looked broken | Take the bank's material from the ground next to it |
| A model without collision, or collision off by a little | Compare the packaged collision with the drawn faces (`pe_region_check.py`) |
| Ground looked like a hole from below | Check with `pe_ground_scan.py at x,y` before fixing a "hole" |
| Numbers looked fine but the game showed faults | Look at each stage in game, by day |

## Limits to plan with [M]

| Limit | Used now | Maximum |
|---|---:|---:|
| Archives | 142 | 512 |
| Water list entries | 8,613 | 9,999 |
| Water corners | 12,742 | 15,200 |
| Model size | | 250 from its centre in every direction, because of the collision format |
| Draw distance of a solid model | | 299. Use a separate distant copy beyond that |

- Free model numbers are listed in the [architecture](ARCHITECTURE.md#limits). Reusing an original road or bridge model needs no new number, only a placement. That is the cheapest way to build.
- 7,371 of the 19,376 flat ground cells made before the south pilot cover road-coloured pixels (issue WM1).

## One tool is missing

Terrain releases are stacked, and only the newest can be rolled back. There is **no tool yet that cuts a road's strip out of a terrain tile in the middle of the stack** [M]. Rolling back twenty releases for each road is not practical. The first engineering job of the road step should be a release that replaces single terrain tiles (same number and name, new shape and collision) on top of what is installed. Prove it on one short road before planning whole regions.

## Order of work [R]

1. Survey the missing roads and rails (step 3 in [road-survey.md](road-survey.md); needs the owner's go-ahead). Start from `config/route_crossings.json` for bridges.
2. Build the tile-replacing release and prove it on one short road with one junction.
3. Pilot one complete piece in game: two towns, a road, a bridge and the ground cut to its edge.
4. Main network: rail lines, then highways, then the bridges and tunnels between regions. This fixes the heights everything else joins.
5. Region by region: country roads, then city streets at town level, then tracks.
6. After each region: `pe_region_check.py`, a drive or ride in game, `pe_run_tests.py`, and an update of the notes.
7. Traffic, train paths and GPS last, when surfaces no longer move. Rail outside San Andreas has no train path today.

A route is finished when it can be driven or ridden from end to end without a gap, a step above 0.05, flicker or water on the road, and both ends join an existing or finished route.
