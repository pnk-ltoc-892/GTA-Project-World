# Findings up to Version 1

What the plans, surveys and trials of December 2026 found out, and what the next work needs from them. It replaces the plans that are carried out; their full text is in Git before the tag `v1.0`. How to do things is in the guides ([build-procedure.md](guides/build-procedure.md), [terrain-toolkit.md](guides/terrain-toolkit.md)), single lessons are in [LEARNINGS.md](LEARNINGS.md), the owner's rules in [direction.md](rules/direction.md).

## The original game

Measured on 136,902 road links, 34,386 models and 114,992 outdoor objects. How to measure again: [surveys.md](guides/surveys.md).

**Roads**
- **The ground is cut to the road's edge and shares it** on 93 to 99% of roads, highways and tracks. Nothing overlaps, nothing gaps. Curves are flat, not banked.
- **Banks start at the road's edge** and rise or fall by 10 to 30%, beside tracks up to 46%.
- **Routes follow land that suits them.** Deep cuts and high fills are 3 to 7% each.
- **T-junctions are four times as common as crossroads.** Arms meet near right angles, at one height.
- **Highways don't cross on one level.** Ramps 130 to 230 long join them to ordinary roads.
- **Most rail outside San Andreas is only drawn:** no train path runs on it.

**Cities**
- Built land of ten finished cities: downtown 29%, homes 23%, mixed 16%, shops 13%, industry 9%, apartments 6%, public 5%.
- Finished streets carry about 45 street objects per km and 12 to 34 lamps. All rules: [city-rules.md](rules/city-rules.md).
- **Fire and fuel stations are under-counted**, because few models have a telling name.

**What the files don't tell**
- 192 to 197 models can't be opened by our reader; they do draw in the game.
- The GPS file is understood only at its head.

## What worked as a method

| Question | Answer found |
|---|---|
| How to build a road on finished ground? | Cut it into the installed ground (`pe_road_cut.py`). Pieces laid on top flicker; planning the region again loses approved hills; original road models rarely fit a slope |
| How much does the ground move? | Half of all streets less than 0.01, 90% less than 0.2. Highways 90% under 1.6, tracks under 2.8, **railways under 5.9, with 10% over 6** |
| When a bridge or tunnel instead? | When the road would move the ground more than 6 units |
| How wide is a bank? | About 4 for each unit of height, ending within 40 |
| How to fill a town? | By neighbourhood: each area follows the rows of one real neighbourhood, with house, plot and fence made separately. Copying whole blocks was refused by the owner |
| What to reuse first? | Bridges, tunnels and junctions as whole original parts; move the route until the part fits |
| How to correct a finished place? | A small release that swaps only what differs (`pe_patch.py`) |

**A region is complete** when it has: every road joined to the network with its bridges; blocks with a type, houses facing the street and their services; lamps, signs, fences and plants in the amounts of finished cities; traffic and walkers; far versions of models; zones with names and people; and a right pause map.

**May change** when a layout doesn't fit: a road's course between its ends, the form of a junction, the place of a bridge, block sizes, which building stands where. **Must stay:** links between regions, finished cities, original roads, coasts, water, and Bullworth without a road.

## Mistakes that cost the most, and what stops them now

| Mistake | What stops it |
|---|---|
| Checks counted what was planned, not what was drawn: all yard fences and plot edges were lost in three towns | `city` counts drawn edges and fences |
| Lists that no tool read: 654 half-built roads were noted and never built | `nothing_lost.py` compares plan and package; whatever is missing needs a written reason |
| Original towns were taken as complete, though they have holes, blank textures and streets without lamps | Scan and mend the original first (`pe_ground_scan.py`, `pe_mend_ground.py`, `pe_missing_textures.py`) |
| Roads read from the picture where only dirt or rock lies | Our own ground never counts as road (`pe_map_game.py`) |
| Steep links, doubled roads, bridges close to junctions, found only while building | Settled in the layout first (`plan_layout.py`): a half-built road gets only its missing piece; where a road runs along a planned one, only one is kept; a steep road or one with many bridges goes if another way leads there |
| Houses on slopes | A house stands only where its ground differs by 3 or less from its street; steep blocks become slope parks behind one row of houses |
| Rolling back a whole region for one short road (an hour) | Patch, never reinstall |

## The ground, by region

The name is the one tools and settings use (`config/regions.json`); faults are in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md). Land in all: 302.0 km², 99% covered; the rest is original beach, swamp and river bed under water.

| Name | Where | Recipe | Worth knowing |
|---|---|---|---|
| `argal-river` | Argal, 5.2 km² | `river-lowland` | The first region. Level sites for town, stadium and airfield |
| `bay-peninsula` | South and east of Central city, 5.4 km² | `farm-lowland` | Farmland at 10 to 15. The bay has no bed beyond y 9300. The headland `HIGHL_` (8040 to 8800, 7950 to 11300) is original but not on the pause map |
| `inner-gaps`, `-2`, `-3`, `-4` | Basin town and some 300 gaps | `inner-gap` | Heights and light from the edges round each gap. Never run `select` while they are installed |
| `north-east` | Round Bullworth and the far tip, 14.6 km² | `river-hills` | One unbroken main river. Bullworth's walls go on underground and are cut off above the water |
| `los-santos-east`, `vice-gaps` | Beside Los Santos; Vice City | `flat-coast` | Level at 9; wetland and islets below 20 |
| `south-pilot` and `south-dry-north`, `-east-city`, `-north-west`, `-west-city`, `-hills`, `-swamp`, `-tip`, `-seams` | The whole south | `hill-country`, `wetland-coast` | Desert ridge up to 124. Tracks have a middle grade of 12%, up to 30% |
| `north-farm-city` | Central city and Farm belt, 6.3 km² | `farm-plain` | Between 5 and 16. Fields only where the map is olive |
| `north-cape` | North cape and Bridge islands, 4.3 km² | `green-cape` | Climbs from 10 to 45. Includes the sea of the north coast |
| `north-snow` | Snowfield and peaks, 11.4 km² | `snow-mountain` | Towns level at 88 and 112, peaks up to 276 |
| `north-runway` | Runway mountain, 8.2 km² | `granite-mountain` | Runway ground level at 138 |
| `north-green` | Green hills, 5.1 km² | `tor-farmland` | Flat farmland with rock tors |
| `north-west-coast` | West city, 5.4 km² | `city-coast` | Airport ground at 8, city at 12, off-road islands |
| `east-shore` | Below the plateau's cliffs, 0.5 km² | `cliff-shore` | The cliffs' own rock texture |
| `missing-textures` | Mostly the airport near 7100, 4700 | - | 112 original objects that never drew |
| `sea-floor`, `water-tidy` | All coasts | - | A solid bottom out to 600 from the shore. Hill ponds at 13, 24 and 50 high. Keep `water-tidy` the newest water release |

The approved heights of the north are in `config/heights/`. `pe_region_check.py` run on an installed region always fails "overlap", because it compares the region with itself.

## What the next work needs

### For repairs (objective 1)

Places that were on the list of missing things and were only partly checked again after the last building rounds. Look first, then correct:

| Place | Open or unverified |
|---|---|
| Right city | Road at 8030, -4708 and 8184, -3416; station |
| Southern towns | Roads at 8065, -8414 and 7310, -6349; beach at 8760, -6723 |
| Left city | Short streets at 3599, -4277; 3199, -4192; 5004, -2668; 5921, -5351; station, beach |
| Jackalope city | Roads at 5573, -1123; 5585, -1085; 6841, 926; station; textures and slopes (NR19 to NR23) |
| Vice City and Los Santos extension | Activity places were never counted against finished cities |
| Argal town | Marina (NR18); no yard has a fence, and it was never found out why |
| Older new towns | Fences, plot edges, parked cars: finished places have about one parked car for every 8 houses |
| Original towns | Counted holes before the mending of 2026-12-31: Redland 06 56, Jackalope 22, Cottonmouth 18, Redland 05 15, Redland 07 13, Carcer City 11. 210 were closed that day |

The highway west of Carcer City down to Redland (9380, 6965 to 9128, 9566) closes the network there; whether all of it stands is unverified.

### For the removed regions (objective 2)

Layouts already decided, with every road left out and why: [region-plans/layout.md](state/region-plans/layout.md). Everything else: [later/](../later/README.md).

| Plan | Build as drawn | Finish half-built | Settle first | Left out | Bridges | Tunnels |
|---|---|---|---|---|---|---|
| Central city (06) | 700 | 67 | 5 | 23 | 98 | 10 |
| North-east port and east shore, with Basin town, which is built (07) | 654 | 50 | 51 | 34 | 147 | 28 |
| West city, Green hills (09a) | 461 | 1 | 3 | 9 | 32 | 4 |
| Northern towns (09b) | 259 | 10 | 1 | 45 | 41 | 4 |

Counted in road pieces. Build in rounds of 100 blocks at most.

**Time it took** (Claude's working time with its own checks): Right city, Argal town and Left city 1 to 2.5 hours each, Jackalope city 3, Southern towns 5 because tools were made there.

### For the railways (objective 3)

- **Lay them for the whole map at once,** after roads: railways fix their heights first where they cross, so check every crossing for 5.5 of clear height below bridges, more where trucks pass.
- **They are the hardest kind to fit:** 10% of the length would move the ground more than 6 units and needs a bridge, a tunnel or a gentler line.
- **Two facing rail ends are joined by a tunnel** (owner). Tunnels stay above height 0, or they flood.
- **Tools to make:** a layer for track, banks and crossings, most likely an extension of `pe_road_cut.py`; then a writer for `data/Paths/tracks*.dat` if trains are to run.
- Estimated once at 2 to 4 hours for 50 km of track without trains; the least certain of all estimates.

### For new cities (objective 4)

1. Choose the place on ground we built. Blocks between original streets need thin plates on the old ground (`"by": "land"`, `pe_yard_ground.py`).
2. Name the finished city it resembles; its neighbourhoods, services per area and street objects are in `config/city_rules.json` and `config/neighbourhoods.json`.
3. Make the layout by the rules above. Finished towns' blocks and essential services by size are in `data/city-survey/plan.json`.
4. Connect it: highway or country road to the network, traffic with it, a stop every 2 km, first at the borders of finished places.
5. Go on as for any region with [build-procedure.md](guides/build-procedure.md).
