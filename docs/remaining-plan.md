# Plan for the rest of the map

> **Carried out: this plan led to Version 1.** Kept for its rules, reasons and lists. The state today is in [STATUS.md](STATUS.md).

**Approved by the owner on 2026-12-30, with the order "tools first, then Half-built city".** The owner cut the world down to the regions kept in the map viewer. Only the area is smaller: every rule in [direction.md](direction.md) for roads, joints, bends, cities, activity areas and countryside stops holds as before. What the removed regions still need is in [later/README.md](../later/README.md).

## 0. The draft layout

- **The edge follows water:** along the river south of West city, Green hills and the snowfield, down the great river past Farm belt, round the snow peak and Bay peninsula, through the bay, and along the channel and the river north of Upstate. Only about 1.3 km near North-east port runs over land. No kept town or road loop is cut.
- **43 regions stay, 9 wait.** The owner had removed 12. Runway mountain, Farm belt south of the river and the hills north of Upstate lie on this side of the rivers, so they stay as open land: half-built roads are finished there, nothing new is started. The strip north of the river with West city's airport went out.
- **Roads that lead nowhere are out** (`tools/pe_layout_trim.py`): 3.4 km of country roads, 0.7 km of streets, 4.3 km of highway stubs towards removed cities, 45 km of tracks and 10 km of rails. Lines are cut back to their last junction. A road stays if it ends at a road, a house or a special place.
- **All kept cities hang on one road network**, once the bridge to Vice City stands (see the sea below).
- **Roads that already stand and end in open land** are only listed (`analysis/latest_map/trim.json`): 34 km of country roads, 4 km each of streets and highways, 73 km of tracks. Most belong to the original map. They stay unless the owner wants them out.

| | Kept: still to build | Waits in `later/` |
|---|---|---|
| Highways, drawn as two lines counted twice | 7.5 km | 40 km |
| Streets and country roads | 45 km | 221 km |
| Off-road tracks | 74 km | 58 km |
| Railways | 50 km | 26 km |
| Buildings | 505 | 1,113 |

The first count of 956 buildings was too high: 133 of them were planned where the original town already stands, and hilly blocks take fewer houses than on paper.

### The sea between the kept land and the regions that wait

The owner's decision of 2026-12-30: water separates the 9 removed regions from the rest, and everything that stands there stays.

- **Course** (`tools/pe_sea_border.py`, `analysis/latest_map/sea.json`): 34.4 km from the western to the eastern sea, 300 wide, through the rivers and the bay wherever it can. 3.72 km2 of land become water. No building stands in it.
- **Checked:** no land joins the two sides any more. One standing highway crosses, HW-B5GDG at 7027, 6119; it ends before the shore. 39 paved road sections touch the channel in all; the others run along the shore or end there, and are shortened or moved back. All 23 kept towns hang on one road network without the removed regions.
- **A bridge is new in the plan:** `OR-VCNORTH` from 14337, -5757 to 14397, -5991. No road reaches Vice City today.
- **To build:** lower the ground, beaches or banks on both sides, water, no traffic paths over it, and proper ends for the shortened roads.

**The finished map without any mark:** the viewer's switch "Finished map", or `data/design/finished-map.png` (`tools/pe_finished_map.py picture`).

### The design: every object at its place

Worked out on 2026-12-30 with the builder's own tools, in `analysis/` only; nothing of it is in the game. **See it in the map viewer:** zoom in on a pink town. White is a building, light green its plot, beige the block around it, brown a fence, dots are trees, lamps and other objects; point at one for its name, position, height and turn. Lists of every object with its position: `data/design/<region>.csv`, of every road line: `data/design/lines.csv` (`tools/pe_design.py`).

| Region | Plots with buildings | Services | Parks, squares, car parks | Plants and street objects | Fence pieces | Checks |
|---|---|---|---|---|---|---|
| Half-built city (02) | 137 | 42 | 8 | 1,891 | 684 | all pass but the list of services: two were too many and are dropped since; the next run confirms it |
| Basin town (07a) | 194 | 14 | 5 | 2,532 | 0: the copied Rose City neighbourhoods have none | houses pass; roads: one bend at 1920, 5926 and one bridge at 3684, 5170 that is too low |
| Anywhere City (11) | 34 | 10 | 3 | 248 | 785 | houses pass; six highway ends still to join to the original roads |
| The south (10a) | 13 | 0 | 0 | 447 | 26 | pass; 6 plots wait for tool 11 |

- **Not in the design yet:** airports, the station, rails, place names, parked cars, and the lamps and signs along original streets (tools 6 to 9). They have their place on the map, not each part.
- **About 110 more houses** are planned in small gaps of finished southern towns. They need short side streets first and belong to the last pass, with some 40 km of tracks that were left out there because they are steep or need a bridge.
- **The rest in the middle and north (10b)** needs almost no houses: 16 of its 17 blocks turned out to be full in the original.
- **Before a region is installed** its `roads` and `city` run once more, so the design can still move by a few units where a check asks for it.

## 1. Where the map stands

Terrain is finished everywhere, apart from small holes. Kilometres that stand, of all that are planned:

| Kind | Stands | Planned | Done |
|---|---|---|---|
| Highways | 431 km | 505 km | 85% |
| Country roads | 690 km | 912 km | 76% |
| City streets | 594 km | 709 km | 84% |
| Off-road tracks | 374 km | 616 km | 61% |
| Railways | 70 km | 184 km | 38% |
| Runways | 34 km | 54 km | 64% |

Five of twelve regions are finished: Southern towns, Right city, Argal town, Left city with Lake town, Jackalope city. Los Santos extension and Vice City were built before them.

## 2. What went wrong so far, and the check that stops it

What is marked "Corrected" is done. The other checks do not exist yet; they are made with the tools in section 4.

| Mistake | What it did | Why nobody saw it | What stops it |
|---|---|---|---|
| Upright edges of house plots were lost in the tool | Thin bluish lines at plots (NR22). In Argal 0 of 6,866 edge faces were drawn. **All yard fences were lost too**: 3,172 pieces on 193 plots in Right city, Left city and Jackalope city | The check counted what was planned, not what was drawn | `city` counts drawn edges and fences and stops when they are fewer than planned |
| Half-built roads never reached the builder | 654 of 5,203 planned roads are half built. They went on a list that no tool reads, so gaps stayed open. Probably the cause of Jackalope's incomplete roads (NR23) | No tool reported them | The missing pieces are measured (`breaks.json`) and built; `roads` ends with "built, left out with a reason, lost: 0" |
| Original towns were taken as complete | Holes in the ground, blank textures, streets that break off, streets without lamps | Only our own work was checked | Scan and mend the original ground and textures as the first step of a region |
| Planned things without a tool | Airports, stadiums, stations, place names, parked cars, tracks over ravines: planned, never built, not reported | The plan was not compared with the result | `stage` compares plan and package; whatever is missing needs a written reason |
| Dirt and rock ground read as roads | The viewer showed roads and tracks in the northern mountains and swamps that are not there | The picture took any road-like texture for a road | Corrected 2026-12-30 (`pe_map_game.py`): our own ground never counts as road |
| Finished places marked as missing, and the reverse | Services of finished towns were listed as missing; unbuilt tracks as standing | The viewer read the plan, not the installed city | Corrected 2026-12-30 with `gap_survey.py`; it becomes the last step of every install (tool 10) |
| Steep links, doubled roads, loose ends, bridges close to junctions | Most hand corrections of the last five regions | They were found while building | Settled in the layout before the first `roads` run (section 3) |

## 3. The safest layout

Rules used for every road still to build. `tools/city-rules/plan_layout.py` decides 1 to 6 and `fresh` applies them; 7 needs tool 5:

1. All highways stay, and every town keeps at least the ways out that it has in the approved plan.
2. A half-built road gets only its missing piece, never a new road on top.
3. Where a road that is there runs along a planned one, only one of the two is kept.
4. A road that needs a tunnel, climbs too steeply or needs many bridges is left out if another way leads there.
5. An off-road track that needs a bridge or tunnel only to reach open land is left out. The builder never made these.
6. If nothing else goes there, the road is on the "settle first" list: its line is moved before the first `roads` run.
7. Steep blocks become slope parks behind one row of houses along the street. Houses stand only where the ground of the lot differs by 3 or less from its street. This is where Jackalope went wrong.
8. Blocks too small for a house with its yard are joined with their neighbour.
9. Large regions are built in rounds of 100 blocks at most, each checked whole.
10. Runways are built only together with their airport. Railways come last, for the whole map at once.

Result:

| Region | Built as planned | Half-built, gets its missing piece | Settle first | Left out | Not needed: a road is there or beside it | Look in the game first | Bridges before > after | Tunnels before > after |
|---|---|---|---|---|---|---|---|---|
| Half-built city | 19 | 16 | 0 | 3 | 10 | 0 | 2 > 0 | 0 > 0 |
| Central city | 700 | 67 | 5 | 23 | 12 | 0 | 136 > 98 | 24 > 10 |
| Basin town, North-east port, east shore | 654 | 50 | 51 | 34 | 7 | 0 | 202 > 147 | 43 > 28 |
| West city, Green hills | 461 | 1 | 3 | 9 | 0 | 0 | 40 > 32 | 5 > 4 |
| Northern towns | 259 | 10 | 1 | 45 | 0 | 0 | 62 > 41 | 9 > 4 |
| Redland and leftovers | 37 | 70 | 3 | 46 | 14 | 50 | 114 > 40 | 18 > 9 |
| Anywhere City | 21 | 11 | 1 | 0 | 3 | 0 | 13 > 13 | 0 > 0 |
| **All** | **2151** | **225** | **64** | **160** | **46** | **50** | **569 > 371** | **99 > 55** |

What this means for the owner's rule "keep the best 70 to 80% of the other missing roads":

- Paved roads: **75 to 77%** are built (whole roads counted, or only their missing kilometres). That is inside the rule.
- Off-road tracks: **45 to 49%** are built, before it was 62%. With them the share is **63 to 66%, below the 70% of the rule.** What falls away is almost only tracks over ravines that end in open land. If 70% must hold for tracks too, the easiest ones come back, each with a short bridge.

## 4. Tools first, in this order

| | Tool | What changes | Done when |
|---|---|---|---|
| 1 | Plot edges and fences: `tools/pe_yard_ground.py`, `surfaces()` | In its last loop `ground = plot.lot.get("ground")` overwrites the terrain that `terrain()` reads. Name it `paving`. Then edges reach 0.35 down so that no line of sky shows, and `city` counts drawn pieces | A trial of Argal gives about 6,866 edge faces instead of 0, fences drawn equal fences planned, no line in the pictures. Also find out why Argal planned no fence for 364 houses |
| 2 | Half-built roads: `plan_to_build.py`, `roads` | The missing pieces of `data/region-plans/breaks.json` become short links between the two cut ends, with the width and surface of the original road | All pieces of Half-built city and Anywhere City are closed in the pictures |
| 3 | Nothing gets lost: `stage` | Compares every planned road, block, house, service, stop, name and special place with the package | "lost: 0", everything else has a reason |
| 4 | Original ground and textures: first step of `start` | `pe_ground_scan.py` and `pe_missing_textures.py` for the region, with mending | 0 holes and 0 blank textures left in the region |
| 5 | Slope parks: `build_region.py plots` | Reads the 48 steep blocks from `data/region-plans/layout.json`: one row of houses along the street where the ground allows it, behind it trees, paths and a viewpoint | No house in Half-built city stands on ground that differs by more than 3 from its street |
| 6 | Lamps and street objects on original streets: `pe_street_things.py` | It furnishes only our own streets today. Half-built city has 2.6 lamps per km of road, finished cities have 12 to 34 | At least 10 per km |
| 7 | Place names, people and cars: a zone step | Houses of our towns lie in no zone, so countryside people walk there and no name shows. The plans already hold the zones | Name and people are right in the game check |
| 8 | Special places: copy an airport, stadium, station or beach from the 87 measured originals (`data/city-rules/special.json`) | No tool today | The airport, station and stadium of Half-built city stand |
| 9 | Parked cars | None in any new town; Los Santos has 124, Carcer City 460 | One for about every 8 houses, and in every car park |
| 10 | `gap_survey.py` and `state.py` as the last step of `install` | The viewer and this plan stay true without extra work | Runs by itself |
| 11 | **Done 2026-12-31.** House plots on the original's own land, in `pe_yard_ground.py`: a thin plate on top of the old ground with low walls round it. The planner knows this land already (`"by": "land"`); `stage` refuses such houses until the tool exists | Six plots of the design in the south need it, and later the houses in gaps of finished towns | One block in the south, seen from the street |

**State:** tools 1 to 4 are made (`pe_yard_ground.py`, `half_built.py`, `nothing_lost.py`, `pe_mend_ground.py`), and `pe_draped_tracks.py` lays tracks onto original land. Tools 5 to 9 are written: `slopes` in `pe_open_blocks.py`, `original_things` in `pe_street_things.py`, `pe_zones.py`, `airfield` in `pe_open_blocks.py` with the station among the large buildings, and `pe_parked.py`. None of it has been seen in the game yet.

Tools 1 to 5 come before Half-built city. 6 to 10 are made while building it, because it needs all of them.

## 5. Order of building, and hours

Each round is built, checked in pictures, installed and looked at in the game before the next one starts. Every round includes its activity areas, services, countryside stops, traffic and walkers.

| Round | Place | Roads | Tracks | Buildings | Hours |
|---|---|---|---|---|---|
| 0 | Tools 1 to 5 | | | | 2 to 3 |
| 1 | Half-built city, with airport and station (and tools 6 to 10) | 2 km | 2 km | 144 | 3 to 4 |
| 2 | Rest of Argal town | 0.2 km | 0.2 km | 8 | 0.5 |
| 3 | Anywhere City and the fields east of it, with the airport | 4 km | 6 km | 38 | 1 to 1.5 |
| 4 | The south below Anywhere City, with its communities and stops (and tool 11) | 14 km | 43 km | about 110 | 3 to 5 |
| 5 | Basin town | 20 km | 3 km | 206 | 1.5 to 2.5 |
| 6 | Small rest in the middle and the north, with the highway west of Carcer City | 21 km | 20 km | a few | 2 to 3 |
| 6b | The sea round the removed regions, and the bridge to Vice City | 0.2 km | | | 2 to 4 |
| 7 | Railways, 50 km | | | | 2 to 4 |
| 8 | Last pass: improvements in all finished places (section 6) | | | | 3 to 5 |
| | **Together** | **61 km** | **73 km** | **505** | **20 to 33** |

Hours are Claude's working time, with the runs of the tools and its own game checks. They don't hold the owner's looks at the game or waiting for a usage limit. They come from what earlier cities took by the session records: Right city, Argal town and Left city about 1 to 2.5 hours each with their trials, Jackalope city about 3, the Southern towns about 5 because the tools for joints, bends and trees were made there. The railways are the least certain: no tool has laid a rail yet.

### Half-built city (02)

1. Mend the original first: 142 holes, 3.5 hectares in all. The largest: 12471, -2814 (1,694 square units); 10897, -1627; 12209, -3381; 11533, -1365; 10803, -1271; 11416, -1607. Blank textures on 34 road models (`freeways2_sfse_dt_road2grasstype4`), on forest floor (20), `silconland` (15) and beach and grass pieces.
2. Roads: 19 as planned, 16 half-built ones to finish at 24 places (1.8 km), 10 not needed because a road is there, 3 left out (one climbed 63%, one 33%). The longest missing pieces: 257 at 10874, -3335; 222 at 11268, -1695; 185 at 12953, -3076; 177 at 11147, -1916; 167 at 11310, -2090. One road diamond at 12658, -2090.
3. 96 blocks: 50 for houses, 8 joined, 38 steep ones as slope parks. 131 of the 385 planned houses lie on the steep ones: only the row along the street stays.
4. 42 services, all with a place in the design. Three clothes shops, a church, a bar and a car park too many were dropped, and the last clothes shop too: none fits, the shopping mall takes its place.
5. Airport at 12253, -2807, station at 12322, -2225. No stadium: the original arena stands beside the planned place, which became its car park.
6. Lamps, signs and plants along the original streets.

### Rest of Argal town (04)

A small addition; the approved town is not rebuilt.

**Looked at on 2026-12-30: nothing here needs a release of its own.**

1. The road OR-XSARR (12355, 2481) is left out: it ends in open land. The short streets at 10563, 3352 and 11766, 2882 stand: the builder led them another way, and only the plan's old line looks like a gap.
2. The hole at 12470, 2745 is closed. The crack at 12405, 2869 (150 long) is closed with the release of Anywhere City (`"also"` in its `mend`).
3. A small jetty where the marina was planned (11686, 3631).
4. Plot edges and fences wait for the last pass, as the owner decided for finished places.

### Anywhere City (11)

1. Mend 4 holes and the blank textures (helipad, runway edge, mountain pieces such as `chettest014`).
2. Roads, looked at on 2026-12-30: most half-built ones stand. Built are one short street (CR-6KX5Y; CR-AWWH4 is left out, its western street climbs 16%) and the road over the river (OR-8E1PD), laid anew south of the original's broken test bridge. The highway from the west already meets the shore road level, so its planned pieces and ramps are left out; so is the piece beside the original highway at 6510, 5190.
3. Turn on `original_blocks`: 8 blocks, 30 houses, 10 services. There is no room for the school, bank and clothes shop, so two of the empty original blocks are given to them first.
4. Airport at 7177, 4680: complete in the original. The map missed its runways because their ground counts as a building.

### The south, below Anywhere City (10, up to y 4200)

1. Move the border of round 10a from y 2600 to y 4200. That adds 3 blocks and the roads between; its railways wait for round 15.
2. Roads: 26 as planned, 36 half-built ones to finish at 54 places (9.6 km, nearly all tracks), 10 not needed, 32 tracks left out. 32 short pieces lie inside finished cities (Los Santos, San Fierro, Las Venturas and others) and wait for a look in the game.
3. 64 blocks: 35 small ones joined, 28 for houses, 1 slope park. 211 houses.
4. Activity: no services are planned there yet. Every group of 10 houses or more gets fuel, a grocery, food and a church; along the roads a stop every 2 km (`pe_roadside.py`), first at the borders of Jackalope city, Right city and Half-built city; beaches at the shore, farms on level land.
5. Known from the trial: the highway end at 8948, -2735 is open; the tracks TR-PHZG6 (4401, 2110) and TR-HTPBH (11336, 1805) did not fit.

### Basin town (07)

Resembles Rose City. 15 blocks, none steep. The interchange at 1738, 4881 is 83% built and only finished. The rest of plan 07 (North-east port, Upstate east shore) waits.

### Rest in the middle and the north (10)

The highway from Carcer City's west side down the coast to Redland (9380, 6965 to 9128, 9566) closes the network there. San Fierro, Las Venturas, Carcer City and other finished places get only their missing pieces, after a look in the game.

## 6. Missing in finished places

All of this waits for the last pass, as the owner decided.

| Place | Paved roads missing | Tracks not built | Also missing |
|---|---|---|---|
| Southern towns | 1.5 km: 7667, -8402 (356); 8660, -7198 (349); 8065, -8414; 7310, -6349 | 12.1 km | Shops and services (12), beach, stops |
| Right city | 1.2 km: 6323, -3798 (306); 6316, -3557 (257); 8030, -4708; 8184, -3416 | 7.7 km | 30 services, airport (shared with Jackalope city), station, stadium, 8 empty blocks, all fences |
| Argal town | 0.9 km, done in round 2 | 0.9 km | Marina, fences |
| Left city, Lake town | 2.1 km in 26 short streets: 3599, -4277; 3199, -4192; 5004, -2668; 5921, -5351 | 19.3 km | Airport, stadium, station, beach, 28 empty blocks, all fences |
| Jackalope city | 1.1 km: 8808, -2624 (233); 5573, -1123; 5585, -1085; 6841, 926 | 16.6 km | Clothes shop, car park, stadium, station, 17 empty blocks, 34 holes, blank textures, lamps, all fences |
| Vice City and the Los Santos extension | 2.8 km | 20.3 km, mostly in the swamp | Services, parks, stops |
| Original towns | | | Small holes: Redland 06 56, Jackalope 22, Cottonmouth 18, Redland 05 15, Redland 07 13, Carcer City 11 |
| All new towns | | | Parked cars; place names and city people (Jackalope city mostly has them) |

Tracks that were left out while building stay out, except where one leads to a place worth visiting.

Found by the owner or in the game: NR19, NR20, NR21 and NR23 in Jackalope city; NR22, the thin lines, in Argal town, Left city and Jackalope city. All rows: [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

## 7. Look at these in the game at the next start

- 12677, -3400, 12833, -3088 and 13133, -1940: is the road beside the planned one good enough?
- Northern mountains around 61, 9406 and 1509, 9044: does the dirt ground read as a track?
- Argal town: does any yard have a fence?
- Any new town: which place name appears, and who walks there?
