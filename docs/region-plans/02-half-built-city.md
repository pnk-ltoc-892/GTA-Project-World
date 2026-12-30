# 2. Half-built city (south-east)

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#02-half-built-city` in a browser.

## At a glance

- **Roads and rails to build:** 16 km. **Blocks to fill:** 96. **Buildings:** 385, 48 of them essential. **Street objects and plants:** 444.
- **Checks:** 114 of 129 rules of the copied places kept; no hard faults (`check_plan.py 02-half-built-city`).
- **Tools to make first:** rail layer (6 km); tunnel entrances and insides (1 of 40 or longer); joins on original ground; zone layer (53); site copier (3).

**Effort:** medium. **Round 1** (The first of the draft of 2026-12-30). Can be prepared side by side with the other regions of the same round. Neighbours: 08b-right-city, 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Half-built city (south-east) | its own built half (Peachtree), with San Fierro homes and Carcer City industry where that half has none | Redland 06 3, San Fierro 1, Carcer City 1 | redland-06/PTCS1, san-fierro/OCEAF, carcer-city/CAP, redland-06/PTCSS, redland-06/RDVLS | the finished part of the same place |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Redland 06 46%, San Fierro 31%, Carcer City 23% of the ground.

## Changes to the map

- 7 blocks outside the city stay land.
- 1 drawn interchange become compact: 1 road diamond.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-V2PAN | 12658, -2090 | 180 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 0.5 | 0.0 | 100% |
| Ramps | 0.1 | 0.0 | 100% |
| Runways | 0.5 | 0.0 | 100% |
| City streets | 1.5 | 1.9 | 44% |
| Country roads | 1.9 | 0.8 | 70% |
| Off-road tracks | 8.3 | 5.1 | 62% |
| Railways | 9.0 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Railways | 6.3 | 7 | choose from the surface catalogue |
| Off-road tracks | 6.1 | 8 | choose from the surface catalogue |
| Airport runways | 1.0 | 40 | choose from the surface catalogue |
| Country roads | 0.9 | 20 | `mountainsfs_dt_road`, `roads_lahills_roadnew4_256` |
| City streets | 0.9 | 9 | `pchroaddark1`, `dt_road` |
| Highways | 0.2 | 25 | `cos_hiwaymid_256`, `ws_freeway3` |
| Ramps | 0.1 | 20 | `ws_freeway3` |

**Bridges and tunnels:** 12 and 1. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| bridge | 158 | rail RL-5EP27 | 11588, -1746 | BR-8TA66 | 144 | San Fierro (-1444, 638) |
| bridge | 106 | rail RL-9HZDA | 12458, -2536 | BR-6BFR8 | 75 | Redland 06 (13393, -3262) |
| tunnel | 67 | rail RL-5E5PM | 10878, -640 | TN-00K32 | 100 | Liberty City (14551, 8035) |
| bridge | 59 | rail RL-5EP27 | 11350, -1265 | BR-YJW8Z | 60 | Cottonmouth (10459, -5982) |
| bridge | 55 | street CR-KJ4QM | 12373, -2655 | BR-9CMRS | 48 | Redland 06 (12115, -1579) |
| bridge | 46 | rail RL-FGG1Y | 11641, -1847 | BR-7M8W7 | 48 | Redland 07 (9628, -167) |
| bridge | 37 | rail RL-6T4TZ | 12063, -2139 | BR-PNDT5 | 36 | Jackalope (6189, 3340) |
| bridge | 37 | rail RL-9HZDA | 12310, -2223 | BR-PNDT5 | 36 | Jackalope (6189, 3340) |
| bridge | 36 | rail RL-FGG1Y | 10480, -2963 | BR-PNDT5 | 36 | Jackalope (6189, 3340) |
| bridge | 36 | rail RL-FGG1Y | 10516, -2915 | BR-PNDT5 | 36 | Jackalope (6189, 3340) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 12658, -2090 | 6 pieces, 2 curved ramps, about 180 across, 82% built | JX-8V813: 2 pieces, 4 curved ramps, about 180 across, 98% built | Vice City (13467, -5045) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Half-built city (south-east) homes 1 | San Fierro: OCEAF | 2 | 2.0 | 38 | `sf_pave6` | `san-fierro/OCEAF` |
| Half-built city (south-east) shops 2 | Redland 06: RDVLS | 3 | 2.8 | 11 | `paveb256` | `redland-06/shops` |
| Half-built city (south-east) downtown 3 | Redland 06: PTCS1 | 17 | 12.8 | 42 | `image` | `redland-06/downtown` |
| Half-built city (south-east) industrial 4 | Carcer City: CAP, CPO | 2 | 1.3 | 5 | `curb_64h` | `carcer-city/industrial` |
| Half-built city (south-east) homes 5 | San Fierro: OCEAF | 1 | 3.1 | 38 | `sf_pave6` | `san-fierro/OCEAF` |
| Half-built city (south-east) downtown 6 | Redland 06: PTCS1 | 1 | 5.9 | 4 | `image` | `redland-06/downtown` |
| Half-built city (south-east) homes 7 | San Fierro: OCEAF | 4 | 3.9 | 42 | `sf_pave6` | `san-fierro/OCEAF` |
| Half-built city (south-east) apartments 8 | San Fierro: GARC | 2 | 1.9 | 2 | `sf_pave6` | `san-fierro/apartments` |
| Half-built city (south-east) downtown 9 | Redland 06: PTCS1 | 11 | 12.2 | 14 | `image` | `redland-06/downtown` |
| Half-built city (south-east) homes 10 | San Fierro: OCEAF | 5 | 4.0 | 60 | `sf_pave6` | `san-fierro/OCEAF` |
| Half-built city (south-east) downtown 11 | Carcer City: PRJ, MTW | 17 | 12.8 | 41 | `ind_trainyard_kerb` | `carcer-city/downtown` |
| Half-built city (south-east) apartments 12 | San Fierro: GARC | 3 | 3.1 | 4 | `sf_pave6` | `san-fierro/apartments` |
| Half-built city (south-east) shops 13 | Redland 06: RDVLS | 1 | 0.5 | 2 | `paveb256` | `redland-06/shops` |
| Half-built city (south-east) apartments 14 | Redland 06: PTCS1 | 1 | 0.8 | 0 | `image` | `redland-06/PTCS1` |
| Half-built city (south-east) downtown 15 | Carcer City: MTW, LGK | 2 | 1.2 | 19 | `bow_sidewalk` | `carcer-city/downtown` |
| Half-built city (south-east) shops 16 | Redland 06: RDVLS, PTCS1 | 9 | 5.1 | 9 | `image` | `redland-06/shops` |
| Half-built city (south-east) industrial 17 | Carcer City: CAP, CPO | 2 | 0.5 | 2 | `curb_64h` | `carcer-city/industrial` |
| Half-built city (south-east) downtown 18 | Carcer City: LGK | 1 | 0.7 | 9 | `bow_sidewalk` | `carcer-city/downtown` |
| Half-built city (south-east) homes 19 | San Fierro: OCEAF, DOH | 9 | 8.9 | 26 | `sf_pave6` | `san-fierro/OCEAF` |
| Half-built city (south-east) downtown 20 | Carcer City: JFF | 2 | 1.3 | 3 | `cc_dtfloor` | `carcer-city/downtown` |
| Half-built city (south-east) downtown 21 | Carcer City: CMK | 1 | 2.3 | 14 | `der_paveroad_s` | `carcer-city/downtown` |

**Essential buildings:** restaurant or fast food 10, grocery shop 5, bar or club 4, clothes shop 4, hotel or motel 3, hospital or clinic 2, church 2, fuel station 2, weapon shop 2, barber or tattoo 2, car repair or spray shop 2, police station, fire station, school or college, town hall or court, bank, gym, car park, power substation, museum, theatre or gallery, cinema.

**Not placed, choose by hand:**

- Half-built city (south-east): no room found for police station

## Street objects, plants and traffic

tree 285, palm 83, lamp 20, signal 14, skip or dumpster 11, wire pole 9, rubbish 8, hydrant 6, bed or planter 4, bench or table 2, bush or hedge 2.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| San Fierro | 0.2 | 1 | no, as in that city |
| Redland 06 | 0.4 | 3 | yes, set the stop flag |
| Carcer City | 0.5 | 4 | yes, set the stop flag |

Signals stand at 7 of 13 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | 12253, -2807 | drawn runway, 1,036 long | San Fierro (-1400, -290) | 62.2 | 201 | Liberty City (13066, 7604); Los Santos (1790, -2440) |
| station | 12322, -2225 | a city with a railway | San Fierro (-1965, 138) | 3.6 | 102 | Los Santos (1750, -1910); Liberty City (15007, 7622) |
| stadium | 11951, -1566 | cities of this size have one | San Fierro (-2120, -440) | 12.2 | 139 | Carcer City (10268, 10373); Los Santos (2700, -1760) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 17 | 22.0 |
| paved yard | 1 | 0.1 |
| car park | 1 | 0.5 |
| stadium | 1 | 1.2 |

## Who walks and drives here

53 zones to add; 94% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| average homes | San Fierro | 5 | OCEAF2, DOH1, DOH2 |
| business | Carcer City | 5 | usual for such blocks |
| shopping | the countryside files | 3 | usual for such blocks |
| business | the countryside files | 3 | usual for such blocks |
| industry | Carcer City | 2 | usual for such blocks |
| poor homes | San Fierro | 2 | usual for such blocks |
| poor homes | the countryside files | 1 | usual for such blocks |

**Signs, roof parts and night lights:** 17 of the planned buildings carry parts of their own, 33 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

31 ends meet standing roads and 4 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 10-redland-and-leftovers (3), 08b-right-city (1).

## Settle before building

**Lines too steep between two fixed ends: 6**

- At 10708, -2658: RL-FGG1Y: rail climbs 5.2% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 12384, -2654: CR-KJ4QM: street climbs 63.4% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 12351, -2253: CR-YJBPF: street climbs 15.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 12790, -2617: CR-BGJSF: street climbs 32.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 13045, -1666: CR-XV6QZ: street climbs 35.7% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 13133, -1940: OR-5KER5: road climbs 18.4% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.

**Crossings and empty blocks: 25**

- At 11444, -2488: block B1146_-249 (0.7 ha) is only 27% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 11734, -2382: block B1172_-238 (0.8 ha) is only 6% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 11464, -2413: block B1147_-242 (0.6 ha) is only 29% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 11772, -2120: block B1176_-212 (0.7 ha) is only 10% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 11868, -2196: block B1186_-220 (0.7 ha) is only 20% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 11961, -2201: block B1198_-221 (0.7 ha) is only 26% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 12022, -2090: block B1201_-209 (1.2 ha) is only 4% built; originals of its kind and size have 23% to 86%. Add a second row, a car park or a square, or make it a park.
- At 12026, -2035: block B1202_-204 (0.7 ha) is only 5% built; originals of its kind and size have 23% to 86%. Add a second row, a car park or a square, or make it a park.
- At 12237, -2236: block B1221_-225 (2.4 ha) is only 2% built; originals of its kind and size have 21% to 92%. Add a second row, a car park or a square, or make it a park.
- At 12328, -2101: block B1231_-213 (0.8 ha) is only 4% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 12461, -2207: block B1246_-221 (0.8 ha) is only 0% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 12486, -2114: block B1248_-212 (0.7 ha) is only 0% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 12640, -2399: block B1265_-239 (0.7 ha) is only 24% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 12936, -2053: block B1291_-206 (0.6 ha) is only 11% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- and 11 more in the plan file

**Rules the plan does not keep yet:** building height (4), building width (3), share of the block under buildings (3), straight row of fronts (2), street front that is built (2), gap between neighbours (1). Areas and figures are under `check` in the plan file.
