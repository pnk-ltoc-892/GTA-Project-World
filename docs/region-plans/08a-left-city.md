# 8. Left city and Lake town

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#08a-left-city` in a browser.

## At a glance

- **Roads and rails to build:** 126 km. **Blocks to fill:** 179. **Buildings:** 405, 40 of them essential. **Street objects and plants:** 4,267.
- **Checks:** 139 of 155 rules of the copied places kept; no hard faults (`check_plan.py 08a-left-city`).
- **Tools to make first:** rail layer (11 km); tunnel entrances and insides (10 of 40 or longer); joins on original ground; zone layer (59); site copier (4).

**Effort:** large. **Round 3**. Can be prepared side by side with the other regions of the same round. Neighbours: 05-jackalope-city, 08b-right-city, 08c-southern-towns; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Left city (south) | San Fierro first, with Los Santos blocks towards the beach and the port | San Fierro 2, Los Santos 1 | san-fierro/SFDWT, san-fierro/FINA, san-fierro/CALT, san-fierro/GARC, san-fierro/WESTP, los-santos/Market, san-fierro/OCEAF, san-fierro/DOH, los-santos/Las Colinas, san-fierro/HASH, los-santos/East Beach, los-santos/Ocean Docks | your rule |
| Lake town | a Red County town: Blueberry, Montgomery, Dillimore, Palomino Creek | SA countryside 1 | sa-countryside/BLUEB, sa-countryside/MONT, sa-countryside/DILLI, sa-countryside/PALO | your rule |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: San Fierro 56%, Los Santos 33%, SA countryside 11% of the ground.

## Changes to the map

- The 687 wide star in the middle of the city goes; the highway ends in the main street and the freed ground becomes city blocks and a park.
- 2 drawn interchanges become compact: 1 end, 1 road diamond.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-1JS1E | 4094, -4141 | 687 | the highway narrows into the main street |
| JX-Q13W3 | 3888, -3075 | 180 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 7.5 | 0.0 | 100% |
| Ramps | 2.1 | 0.0 | 100% |
| Runways | 0.6 | 0.0 | 100% |
| City streets | 39.7 | 1.9 | 95% |
| Country roads | 35.2 | 9.0 | 80% |
| Off-road tracks | 22.3 | 11.3 | 66% |
| Railways | 11.4 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| City streets | 39.7 | 10 | `sf_road5`, `snpedtest1` |
| Country roads | 34.2 | 20 | `tar_1line256hv`, `dt_road` |
| Off-road tracks | 21.7 | 8 | `des_dirttrack1`, `dirttracksgrass256` |
| Highways | 14.8 | 25 | `cos_hiwaymid_256` |
| Railways | 11.0 | 7 | choose from the surface catalogue |
| Ramps | 3.5 | 12.5 | choose from the surface catalogue |
| Airport runways | 1.1 | 40 | choose from the surface catalogue |

**Bridges and tunnels:** 66 and 10. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| bridge | 293 | rail RL-VYDG4 | 4895, -4337 | BR-RQRCH | 276 | SA countryside (2764, 462) |
| bridge | 269 | street CR-J3BX7 | 3937, -4470 | BR-PTH2H | 275 | Los Santos (2535, -2049) |
| tunnel | 231 | rail RL-FDQR5 | 4823, -926 | TN-JKXN9 | 225 | SA countryside (2625, -295) |
| bridge | 227 | road OR-VBPSD | 3998, -187 | BR-VX1BK | 216 | San Fierro (-1314, 910) |
| tunnel | 214 | rail RL-B1M66 | 5306, -4776 | TN-JKXN9 | 225 | SA countryside (2625, -295) |
| bridge | 210 | highway HW-NJJ7M | 3383, -3581 | BR-X0M4N | 175 | SA countryside (23, -1339) |
| bridge | 193 | highway HW-M5XFC | 3344, -3566 | BR-X0M4N | 175 | SA countryside (23, -1339) |
| bridge | 188 | rail RL-YB1EC | 3975, -314 | BR-8FDYM | 192 | SA countryside (-1041, 921) |
| tunnel | 186 | highway HW-NJJ7M | 3526, -3026 | TN-P6M3J | 168 | Los Santos (1031, -2148) |
| bridge | 170 | track TR-CTE63 | 4880, -4276 | BR-2SWTJ | 108 | Redland 07 (9901, 1300) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 4094, -4141 | 38 pieces, 9 curved ramps, about 687 across, 0% built | JX-AS172: 42 pieces, 14 curved ramps, about 574 across, 100% built | Rose City (-1979, 6741) |
| 3888, -3075 | 2 pieces, 3 curved ramps, about 180 across, 0% built | JX-W45J6: 2 pieces, 3 curved ramps, about 180 across, 100% built | Los Santos (156, -1543) |
| 3790, -1723 | 2 pieces, 3 curved ramps, about 180 across, 63% built | JX-W45J6: 2 pieces, 3 curved ramps, about 180 across, 100% built | Los Santos (156, -1543) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Left city (south) shops 1 | San Fierro: GARC | 24 | 7.9 | 37 | `sf_pave6` | `san-fierro/shops` |
| Left city (south) homes 2 | Los Santos: Las Colinas | 3 | 0.7 | 13 | `sjmhoodlawn41` | `los-santos/Las Colinas` |
| Left city (south) downtown 3 | San Fierro: SFDWT | 2 | 1.1 | 2 | `sf_pave6` | `san-fierro/downtown` |
| Left city (south) shops 4 | Los Santos: Market | 9 | 8.4 | 17 | `dockpave_256` | `Market` |
| Left city (south) downtown 5 | San Fierro: FINA, SFDWT, CALT | 20 | 12.9 | 22 | `sf_pave6` | `san-fierro/downtown` |
| Left city (south) shops 6 | Los Santos: Market | 19 | 12.8 | 46 | `dockpave_256` | `Market` |
| Left city (south) homes 7 | San Fierro: OCEAF | 2 | 0.9 | 21 | `sf_pave6` | `san-fierro/OCEAF` |
| Left city (south) downtown 8 | San Fierro: SFDWT, FINA, CALT | 17 | 12.8 | 15 | `sf_pave6` | `san-fierro/downtown` |
| Left city (south) shops 9 | San Fierro: GARC | 4 | 1.9 | 7 | `sf_pave6` | `san-fierro/shops` |
| Left city (south) industrial 10 | Los Santos: Ocean Docks, Willowfield | 6 | 1.7 | 14 | `sjmhoodlawn41` | `los-santos/industrial` |
| Left city (south) downtown 11 | San Fierro: FINA, SFDWT, CALT | 22 | 12.9 | 15 | `sf_pave6` | `san-fierro/downtown` |
| Left city (south) shops 12 | Los Santos: Market | 25 | 9.5 | 39 | `dockpave_256` | `Market` |
| Left city (south) downtown 13 | San Fierro: SFDWT, FINA, CALT | 4 | 4.3 | 5 | `sf_pave6` | `san-fierro/downtown` |
| Left city (south) apartments 14 | Los Santos: East Beach, Playa del Seville, Temple | 3 | 2.6 | 11 | `sidewalk4_lae` | `los-santos/apartments` |
| Left city (south) homes 15 | San Fierro: OCEAF | 4 | 1.6 | 37 | `sf_pave6` | `san-fierro/OCEAF` |
| Left city (south) industrial 16 | Los Santos: Ocean Docks | 1 | 0.4 | 2 | `sjmhoodlawn41` | `los-santos/industrial` |
| Left city (south) shops 17 | San Fierro: GARC | 1 | 4.3 | 8 | `sf_pave6` | `san-fierro/shops` |
| Lake town homes 1 | SA countryside: MONT, BLUEB | 1 | 3.7 | 19 | `pavebsand256` | `sa-countryside/MONT` |
| Lake town shops 2 | SA countryside: DILLI, PALO | 10 | 4.6 | 44 | `pavebsand256` | `sa-countryside/shops` |
| Lake town homes 3 | SA countryside: BLUEB, MONT | 2 | 3.1 | 31 | `pavebsand256` | `sa-countryside/BLUEB` |

**Essential buildings:** restaurant or fast food 7, grocery shop 4, church 3, fuel station 3, clothes shop 3, bar or club 2, barber or tattoo 2, hotel or motel 2, police station, fire station, hospital or clinic, school or college, town hall or court, bank, weapon shop, gym, car repair or spray shop, car park, power substation, museum, theatre or gallery, cinema, railway station.

## Street objects, plants and traffic

tree 1,359, lamp 1,319, wire pole 363, signal 350, palm 254, bush or hedge 201, rubbish 145, skip or dumpster 118, bed or planter 50, fir or pine 36, news stand 26, letter box at a house 19, road sign 17, billboard 10.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| San Fierro | 20.6 | 105 | no, as in that city |
| Los Santos | 15.7 | 28 | no, as in that city |
| SA countryside | 3.9 | 38 | yes, set the stop flag |

Signals stand at 165 of 264 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | 3264, -4018 | drawn runway, 1,147 long | San Fierro (-1400, -290) | 62.2 | 201 | Los Santos (1790, -2440); Vice City (13840, -8450) |
| beach | 3982, -4879 | your notes: coastal, the land comes down to the beach | Los Santos (640, -1900) | 19.8 | 580 | Los Santos (2850, -1850); Vice City (15330, -8730) |
| station | 4734, -4617 | a city with a railway | San Fierro (-1965, 138) | 3.6 | 102 | Los Santos (1750, -1910); Liberty City (15007, 7622) |
| stadium | 4426, -5082 | cities of this size have one | San Fierro (-2120, -440) | 12.2 | 139 | Los Santos (2700, -1760); Carcer City (10268, 10373) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| paved yard | 9 | 4.3 |
| open grass or soil | 8 | 15.3 |
| green land with trees | 4 | 2.9 |
| park | 4 | 2.3 |
| stadium | 1 | 6.6 |

## Who walks and drives here

59 zones to add; 99% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| business | San Fierro | 5 | SFDWT1, SFDWT2, SFDWT3 |
| shopping | San Fierro | 3 | usual for such blocks |
| posh shopping | Los Santos | 3 | MKT1, MKT2, MKT3 |
| countryside | the countryside files | 3 | BLUEB, BLUEB1, MONT |
| average homes | San Fierro | 2 | OCEAF2 |
| industry | Los Santos | 2 | LDOC1A, LDOC1B, LDOC2 |
| poor homes | Los Santos | 1 | CHC1A, CHC1B, CHC2A |
| entertainment | Los Santos | 1 | SUN1, SUN3A, SUN3B |

**Signs, roof parts and night lights:** 64 of the planned buildings carry parts of their own, 164 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

4 ends meet standing roads and 31 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 05-jackalope-city (10), 08b-right-city (8), lines outside the plans, such as Bullworth's (7), 08c-southern-towns (6).

## Settle before building

**Lines too steep between two fixed ends: 7**

- At 4862, -5110: RL-RCNJR: rail climbs 5.4% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 4852, -592: RL-J51CY: rail climbs 5.4% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 4942, -5112: RL-5W92K: rail climbs 5.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5054, -5006: RL-H8TKG: rail climbs 5.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5307, -4800: RL-B1M66: rail climbs 5.0% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5959, -5349: HW-P75GS: highway climbs 7.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6016, -5293: HW-3T4SD: highway climbs 8.0% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.

**Crossings and empty blocks: 15**

- At 3564, -4438: block B356_-440 (6.5 ha) is only 9% built; originals of its kind and size have 10% to 68%. Add a second row, a car park or a square, or make it a park.
- At 3918, -3523: block B389_-351 (0.7 ha) is only 18% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4073, -5006: block B406_-501 (0.6 ha) is only 33% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 4174, -4781: block B418_-478 (0.7 ha) is only 33% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 4308, -4243: block B432_-425 (0.6 ha) is only 0% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4413, -4649: block B441_-466 (0.8 ha) is only 0% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4450, -4331: block B444_-434 (0.6 ha) is only 6% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4617, -4414: block B461_-442 (0.8 ha) is only 7% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4610, -4224: block B461_-423 (0.7 ha) is only 17% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4518, -4136: block B452_-414 (0.7 ha) is only 6% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4544, -4028: block B455_-405 (1.2 ha) is only 22% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 4628, -4118: block B462_-413 (0.6 ha) is only 17% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 4429, -3889: block B442_-389 (1.6 ha) is only 15% built; originals of its kind and size have 21% to 92%. Add a second row, a car park or a square, or make it a park.
- At 5203, -2806: block B513_-282 (3.6 ha) is only 4% built; originals of its kind and size have 5% to 70%. Add a second row, a car park or a square, or make it a park.
- and 1 more in the plan file

**Rules the plan does not keep yet:** building height (4), straight row of fronts (3), share of the block under buildings (3), street front that is built (3), building width (2), same building within 100 (1). Areas and figures are under `check` in the plan file.
