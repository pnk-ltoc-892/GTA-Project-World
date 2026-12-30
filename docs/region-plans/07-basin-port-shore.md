# 7. Basin town, North-east port and Upstate east shore

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#07-basin-port-shore` in a browser.

## At a glance

- **Roads and rails to build:** 165 km. **Blocks to fill:** 34. **Buildings:** 121, 26 of them essential. **Street objects and plants:** 1,349.
- **Checks:** 72 of 74 rules of the copied places kept; no hard faults (`check_plan.py 07-basin-port-shore`).
- **Tools to make first:** rail layer (9 km); tunnel entrances and insides (49 of 40 or longer); joins on original ground; zone layer (18); site copier (4).

**Effort:** large. **Round 5** (Basin town only; North-east port and Upstate east shore wait, see later/README.md). Can be prepared side by side with the other regions of the same round. Neighbours: 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Basin town | Rose City and its countryside | Rose City 4, Cheyenne/Frostwater 1 | rose-city/RCSH //Sunny Hill, rose-city/RCBTH //Buckthorn, rose-city/RCDTN //Downtown, rose-city/RCWFT //South Rose, rose-city/ROSE01 | your rule |
| North-east port | the San Fierro port: Easter Basin docks and Doherty, with the ships' basin copied as one piece | San Fierro 4, Unzoned 1 | san-fierro/EASB, san-fierro/DOH, unzoned/DBZC1, san-fierro/THEA | your rule |
| Upstate east shore | the built Upstate Liberty towns beside it | Upstate Liberty 1 | any that fit | the finished part of the same place |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Rose City 51%, San Fierro 26%, Unzoned 22% of the ground.

## Changes to the map

- The 421 wide star at Basin town becomes a crossing with four close ramps.
- The port basin of San Fierro is copied as one piece.
- 7 drawn interchanges become compact: 1 diamond, 2 fork, 3 road diamond, 1 end.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-61QRK | 1738, 4881 | 421 | crossing with four close ramps, about 50 by 280 |
| JX-2J143 | 11893, 10274 | 214 | fork on the level with two slip lanes, about 100 across |
| JX-3CG71 | 16686, 9898 | 183 | the road passes below the highway, with four close ramps, about 50 by 280 |
| JX-PFWG6 | 16236, 9348 | 180 | the road passes below the highway, with four close ramps, about 50 by 280 |
| JX-DH4TC | 15776, 12169 | 180 | the highway narrows into the main street |
| JX-Y3JRW | 14453, 11295 | 180 | fork on the level with two slip lanes, about 100 across |
| JX-Y4QCV | 15609, 8847 | 200 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 16.9 | 0.0 | 100% |
| Ramps | 2.4 | 0.0 | 100% |
| Runways | 1.4 | 0.0 | 100% |
| City streets | 29.1 | 4.9 | 86% |
| Country roads | 60.4 | 14.8 | 80% |
| Off-road tracks | 39.0 | 14.4 | 73% |
| Railways | 9.4 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Country roads | 57.1 | 20 | `wb_rd3c`, `zrc_street1l_swap_d` |
| Off-road tracks | 35.0 | 8 | `ni_dirttracks`, `dirttracksgrass256` |
| Highways | 30.9 | 26 | `road_yellowline_white`, `wb_rd1` |
| City streets | 26.8 | 10 | `rcroad2`, `charlestownroadtx1` |
| Railways | 9.3 | 7 | choose from the surface catalogue |
| Ramps | 3.9 | 16 | `road_yellowline256hv`, `road_yellowline_white` |
| Airport runways | 2.2 | 40 | choose from the surface catalogue |

**Bridges and tunnels:** 216 and 49. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| bridge | 1319 | road OR-1MB38 | 14398, 8888 | BR-49P4T | 660 | Cottonmouth (10706, -4627) |
| bridge | 726 | road OR-2Q862 | 15812, 10478 | BR-49P4T | 660 | Cottonmouth (10706, -4627) |
| bridge | 719 | rail RL-VW411 | 15515, 8637 | BR-MF9XD | 744 | Cheyenne/Frostwater (1331, 5862) |
| bridge | 668 | rail RL-RZ301 | 11385, 9575 | BR-MF9XD | 744 | Cheyenne/Frostwater (1331, 5862) |
| bridge | 662 | highway HW-XETP4 | 15414, 8710 | BR-5ET8C | 850 | Vice City (13600, -4358) |
| bridge | 504 | rail RL-RZ301 | 12849, 10306 | BR-9RFRJ | 348 | Carcer City (9505, 9093) |
| tunnel | 495 | street CR-V322K | 16342, 12361 | TN-AYMQB | 275 | Liberty City (13775, 8198) |
| bridge | 475 | highway HW-YDSKG | 12050, 9099 | BR-THPVT | 375 | Redland 05 (11143, 4002) |
| bridge | 455 | track TR-8DB1J | 16357, 10064 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 440 | highway HW-ZMMZ9 | 12765, 10657 | BR-THPVT | 375 | Redland 05 (11143, 4002) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 1738, 4881 | 26 pieces, 10 curved ramps, about 421 across, 83% built | JX-AS172: 42 pieces, 14 curved ramps, about 574 across, 100% built | Rose City (-1979, 6741) |
| 11893, 10274 | 7 pieces, 4 curved ramps, about 214 across, 0% built | JX-FAH70: 8 pieces, 5 curved ramps, about 227 across, 100% built | Redland 05 (6397, 5218) |
| 16686, 9898 | 6 pieces, 4 curved ramps, about 183 across, 0% built | JX-N9F1F: 10 pieces, 4 curved ramps, about 241 across, 100% built | Liberty City (14193, 7613) |
| 16236, 9348 | 7 pieces, 3 curved ramps, about 180 across, 0% built | JX-B4W99: 5 pieces, 2 curved ramps, about 221 across, 100% built | Independence (12303, 7098) |
| 15776, 12169 | 8 pieces, 4 curved ramps, about 180 across, 71% built | JX-R36G1: 8 pieces, 4 curved ramps, about 245 across, 100% built | Los Santos (1529, -1020) |
| 14453, 11295 | 11 pieces, 2 curved ramps, about 180 across, 0% built | JX-A1PDC: 7 pieces, 5 curved ramps, about 186 across, 100% built | Rose City (-1958, 6379) |
| 15609, 8847 | 6 pieces, 2 curved ramps, about 200 across, 0% built | JX-A1PDC: 7 pieces, 5 curved ramps, about 186 across, 100% built | Rose City (-1958, 6379) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Basin town downtown 1 | Rose City: ROSE01 | 5 | 4.1 | 27 | `rcsidewalk1` | `rose-city/ROSE01` |
| Basin town shops 2 | Rose City: RCDTN //Downtown | 2 | 1.4 | 9 | `rcsidewalk1` | `rose-city/shops` |
| Basin town homes 3 | Rose City: RCSH //Sunny Hill | 3 | 1.1 | 14 | `rcbrokersidewalk2` | `rose-city/homes` |
| Basin town industrial 4 | Rose City: ROSE01 | 1 | 0.6 | 0 | `rcsidewalk1` | `rose-city/ROSE01` |
| Basin town industrial 5 | Rose City: ROSE01 | 1 | 0.4 | 1 | `rcsidewalk1` | `rose-city/ROSE01` |
| Basin town shops 6 | Rose City: RCDTN //Downtown | 1 | 1.5 | 5 | `rcsidewalk1` | `rose-city/shops` |
| Basin town shops 7 | Rose City: RCDTN //Downtown | 1 | 1.6 | 6 | `rcsidewalk1` | `rose-city/shops` |
| Basin town homes 8 | Rose City: RCSH //Sunny Hill | 1 | 1.7 | 19 | `rcbrokersidewalk2` | `rose-city/homes` |
| North-east port downtown 1 | Unzoned: DBZC1 | 1 | 0.4 | 2 | `boston_pave1` | `unzoned/downtown` |
| North-east port apartments 2 | San Fierro: DOH | 1 | 2.0 | 5 | `sf_pave6` | `san-fierro/DOH` |
| North-east port downtown 3 | Unzoned: DBZC1 | 6 | 5.0 | 12 | `boston_pave1` | `unzoned/downtown` |
| North-east port shops 4 | San Fierro: DOH | 1 | 0.3 | 0 | `sf_pave6` | `san-fierro/shops` |
| North-east port shops 5 | San Fierro: GARC | 3 | 0.7 | 3 | `sf_pave6` | `san-fierro/shops` |
| North-east port shops 6 | San Fierro: DOH | 2 | 1.6 | 8 | `sf_pave6` | `san-fierro/shops` |
| North-east port shops 7 | San Fierro: GARC | 1 | 0.3 | 3 | `sf_pave6` | `san-fierro/shops` |
| North-east port industrial 8 | San Fierro: PARA | 1 | 0.4 | 2 | `sf_pave6` | `san-fierro/industrial` |
| North-east port shops 9 | San Fierro: THEA, DOH | 3 | 1.0 | 5 | `sf_pave6` | `san-fierro/shops` |

**Essential buildings:** restaurant or fast food 4, fuel station 2, school or college 2, bank 2, bar or club 2, weapon shop 2, clothes shop 2, barber or tattoo 2, hospital or clinic, church, town hall or court, grocery shop, hotel or motel, police station, fire station, car repair or spray shop.

## Street objects, plants and traffic

tree 775, lamp 368, signal 76, fir or pine 71, bush or hedge 38, wire pole 11, bus stop 9, skip or dumpster 1.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Rose City | 6.1 | 2 | yes, set the stop flag |
| San Fierro | 4.9 | 25 | no, as in that city |

Signals stand at 39 of 63 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airstrip | 2204, 5233 | drawn runway, 148 long | Cheyenne/Frostwater (1174, 4374) | 16.0 | 15 | SA desert (240, 2500) |
| airstrip | 15541, 9996 | drawn runway, 285 long | Cheyenne/Frostwater (1174, 4374) | 16.0 | 15 | SA desert (240, 2500) |
| airport | 17109, 12940 | drawn runway, 1,481 long | Rose City (-1340, 7290) | 20.2 | 77 | San Fierro (-1400, -290); Upstate Liberty (15844, 9986) |
| harbour | 17943, 11752 | the place is a port | San Fierro (-1700, 0) | 31.2 | 262 | Los Santos (2480, -2400); Vice City (14240, -8830) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 144 | 189.7 |
| park | 12 | 6.8 |
| green land with trees | 11 | 7.0 |
| paved yard | 7 | 3.9 |
| square | 3 | 1.3 |
| car park | 1 | 0.6 |
| harbour | 1 | 2.8 |

## Who walks and drives here

18 zones to add; 100% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| average homes | San Fierro | 4 | DOH1, DOH2 |
| shopping | Rose City | 3 | usual for such blocks |
| average homes | Rose City | 2 | usual for such blocks |
| industry | Rose City | 2 | usual for such blocks |
| business | the countryside files | 2 | usual for such blocks |
| shopping | San Fierro | 2 | usual for such blocks |
| business | Rose City | 1 | usual for such blocks |
| rich homes | San Fierro | 1 | PARA |

**Signs, roof parts and night lights:** 3 of the planned buildings carry parts of their own, 6 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

61 ends meet standing roads and 10 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: lines outside the plans, such as Bullworth's (8), 10-redland-and-leftovers (2).

## Settle before building

**Lines too steep between two fixed ends: 49**

- At 12137, 10240: RL-RZ301: rail climbs 9.7% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 15515, 8577: RL-VW411: rail climbs 6.4% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 3499, 5809: OR-BY3X6: road climbs 18.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11716, 10633: HW-GJJE0: highway climbs 8.0% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11720, 10741: HW-T4VM1: highway climbs 10.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11758, 10541: HW-E84SS: highway climbs 8.7% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11787, 10379: HW-GRCBR: highway climbs 17.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11839, 10226: IC-GAZA6: ramp climbs 15.0% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11871, 10230: IC-ZAJQE: ramp climbs 14.5% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11912, 8794: HW-11TZE: highway climbs 11.2% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 11849, 10210: IC-7JT43: ramp climbs 11.5% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 12032, 10063: HW-S5SA1: highway climbs 14.4% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- and 37 more in the plan file

**Crossings and empty blocks: 5**

- At 2161, 5171: block B215_517 (1.1 ha) is only 29% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 15915, 12051: block B1589_1207 (2.0 ha) is only 15% built; originals of its kind and size have 23% to 88%. Add a second row, a car park or a square, or make it a park.
- At 15941, 11891: block B1593_1188 (0.7 ha) is only 19% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 16360, 12561: block B1636_1256 (0.9 ha) is only 28% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 17943, 11752: the harbour of San Fierro covers 31.2 ha, its block here has 2.8. Copy its middle only, or give it the next block too.

**Rules the plan does not keep yet:** building width (1), signal (1). Areas and figures are under `check` in the plan file.
