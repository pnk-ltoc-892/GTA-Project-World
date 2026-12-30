# 9. West city and Green hills

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#09a-west-city` in a browser.

## At a glance

- **Roads and rails to build:** 101 km. **Blocks to fill:** 58. **Buildings:** 285, 40 of them essential. **Street objects and plants:** 2,382.
- **Checks:** 88 of 93 rules of the copied places kept; no hard faults (`check_plan.py 09a-west-city`).
- **Tools to make first:** rail layer (5 km); tunnel entrances and insides (6 of 40 or longer); joins on original ground; zone layer (18); site copier (4).

**Effort:** medium. **Round 9** (Later: the owner removed it on 2026-12-30, see later/README.md). Can be prepared side by side with the other regions of the same round. Neighbours: 06-central-city, 09b-northern-towns; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| West city | San Fierro on the hills, Liberty City's Portland along the flat harbour | San Fierro 3, Liberty City 1 | san-fierro/SFDWT, san-fierro/FINA, san-fierro/GARC, san-fierro/CALT, san-fierro/OCEAF, san-fierro/HASH, liberty-city/LITTLEI, liberty-city/PORT_I | our best match |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: San Fierro 70%, Liberty City 30% of the ground.

## Changes to the map

- 10 blocks outside the city stay land.
- 1 drawn interchange become compact: 1 end.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-KA7K9 | -2835, 10567 | 180 | the highway narrows into the main street |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 11.1 | 0.0 | 100% |
| Ramps | 0.3 | 0.0 | 100% |
| Runways | 2.1 | 0.0 | 100% |
| City streets | 24.6 | 1.2 | 95% |
| Country roads | 33.1 | 13.1 | 72% |
| Off-road tracks | 15.0 | 3.7 | 80% |
| Railways | 5.0 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Country roads | 33.0 | 10 | `ys_roadmid`, `rctarroad` |
| City streets | 24.6 | 10 | `sf_road5`, `road_yellowline256hv` |
| Highways | 19.1 | 23 | `ys_roadmid1way`, `ys_roadmid1waynot` |
| Off-road tracks | 15.0 | 8 | choose from the surface catalogue |
| Railways | 5.0 | 7 | choose from the surface catalogue |
| Airport runways | 4.2 | 40 | choose from the surface catalogue |
| Ramps | 0.3 | 10 | `ys_roadmid1way` |

**Bridges and tunnels:** 44 and 6. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 449 | road OR-A5HJ2 | -1673, 10569 | TN-ETGBV | 456 | Liberty City (13779, 8764) |
| bridge | 288 | highway HW-A02X7 | 896, 11948 | BR-HMWQ2 | 250 | Rose City (-2255, 7108) |
| tunnel | 278 | road OR-KX3H9 | -242, 11306 | TN-XJFVM | 275 | SA countryside (-1115, -885) |
| bridge | 261 | highway HW-0ECZG | 890, 11930 | BR-HMWQ2 | 250 | Rose City (-2255, 7108) |
| bridge | 230 | road OR-9N0XZ | 954, 10137 | BR-VX1BK | 216 | San Fierro (-1314, 910) |
| bridge | 218 | highway HW-ASV0B | -1974, 11308 | BR-69PYS | 225 | Rose City (-1984, 6392) |
| bridge | 214 | road OR-05254 | 416, 10088 | BR-VX1BK | 216 | San Fierro (-1314, 910) |
| bridge | 206 | rail RL-8JG6N | 965, 10947 | BR-8FDYM | 192 | SA countryside (-1041, 921) |
| bridge | 136 | rail RL-QHEFF | -1455, 11598 | BR-8TA66 | 144 | San Fierro (-1444, 638) |
| bridge | 131 | road OR-HRTYF | -2052, 9119 | BR-WC2YQ | 125 | Cheyenne/Frostwater (1668, 6549) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| -2835, 10567 | 4 pieces, 2 curved ramps, about 180 across, 0% built | JX-Y6CCS: 8 pieces, 4 curved ramps, about 180 across, 100% built | Liberty City (13416, 8411) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| West city shops 1 | San Fierro: GARC | 6 | 11.0 | 38 | `sf_pave6` | `san-fierro/shops` |
| West city homes 2 | San Fierro: OCEAF | 1 | 4.0 | 44 | `sf_pave6` | `san-fierro/OCEAF` |
| West city shops 3 | San Fierro: GARC | 5 | 5.8 | 33 | `sf_pave6` | `san-fierro/shops` |
| West city shops 4 | San Fierro: GARC | 10 | 10.7 | 28 | `sf_pave6` | `san-fierro/shops` |
| West city downtown 5 | San Fierro: SFDWT, FINA, CALT | 12 | 12.6 | 25 | `sf_pave6` | `san-fierro/downtown` |
| West city downtown 6 | Liberty City: PARK, SHOPING | 8 | 13.0 | 36 | `curb_64h` | `liberty-city/downtown` |
| West city industrial 7 | Liberty City: PORT_I | 1 | 0.6 | 3 | `curb_64h` | `liberty-city/industrial` |
| West city apartments 8 | Liberty City: LITTLEI | 2 | 4.6 | 21 | `curb_64h` | `liberty-city/apartments` |
| West city downtown 9 | San Fierro: FINA, SFDWT, CALT | 8 | 10.4 | 18 | `sf_pave6` | `san-fierro/downtown` |
| West city apartments 10 | Liberty City: LITTLEI | 1 | 1.9 | 3 | `curb_64h` | `liberty-city/apartments` |
| West city industrial 11 | Liberty City: PORT_I | 1 | 0.2 | 1 | `curb_64h` | `liberty-city/industrial` |
| West city downtown 12 | San Fierro: SFDWT, FINA | 1 | 3.5 | 5 | `sf_pave6` | `san-fierro/downtown` |
| West city homes 13 | San Fierro: OCEAF | 1 | 2.2 | 26 | `sf_pave6` | `san-fierro/OCEAF` |
| West city apartments 14 | Liberty City: LITTLEI | 1 | 6.0 | 4 | `curb_64h` | `liberty-city/apartments` |

**Essential buildings:** restaurant or fast food 7, grocery shop 3, bar or club 3, clothes shop 3, church 2, fuel station 2, barber or tattoo 2, hotel or motel 2, car park 2, police station, fire station, hospital or clinic, school or college, town hall or court, bank, weapon shop, gym, car repair or spray shop, power substation, museum, theatre or gallery, cinema, railway station, stadium or arena.

## Street objects, plants and traffic

tree 1,131, lamp 600, bush or hedge 208, wire pole 137, signal 114, skip or dumpster 79, rubbish 50, fir or pine 47, hydrant 8, news stand 4, road sign 3, phone 1.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| San Fierro | 15.0 | 77 | no, as in that city |
| Liberty City | 4.4 | 0 | yes, set the stop flag |

Signals stand at 56 of 89 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | -1701, 9478 | drawn runway, 2,105 long | San Fierro (-1400, -290) | 62.2 | 201 | Liberty City (13066, 7604); Vice City (13840, -8450) |
| harbour | -2562, 11904 | industrial water front | San Fierro (-1700, 0) | 31.2 | 262 | Liberty City (15765, 7468); Los Santos (2480, -2400) |
| station | -2811, 11137 | a city with a railway | San Fierro (-1965, 138) | 3.6 | 102 | Liberty City (15007, 7622); Los Santos (1750, -1910) |
| farm | 45, 11112 | your notes: Green hills are farmland | Upstate Liberty (14559, 9693) | 35.7 | 1075 | SA countryside (-81, 60); SA countryside (-1435, -1526) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 81 | 100.9 |
| park | 8 | 10.3 |
| green land with trees | 7 | 8.1 |
| paved yard | 2 | 0.7 |
| harbour | 1 | 4.0 |

## Who walks and drives here

18 zones to add; 100% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| shopping | San Fierro | 3 | usual for such blocks |
| business | San Fierro | 3 | FINA, SFDWT1, SFDWT2 |
| average homes | Liberty City | 3 | BIKE1, BIKE2, BIKE3 |
| average homes | San Fierro | 2 | OCEAF2 |
| industry | Liberty City | 2 | BIKE4, BIKE6, BIKE7 |
| busy shopping | Liberty City | 1 | FOR1, FOR2, FOR4 |

**Signs, roof parts and night lights:** 24 of the planned buildings carry parts of their own, 88 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

3 ends meet standing roads and 13 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 09b-northern-towns (13), 06-central-city (1).

## Settle before building

**Crossings and empty blocks: 16**

- At -3062, 11671: highway passes over road. Deck at least 7.5 above; no junction here.
- At -3060, 11769: highway passes over street. Deck at least 7.5 above; no junction here.
- At -3063, 11868: highway passes over street. Deck at least 7.5 above; no junction here.
- At -3036, 11868: highway passes over street. Deck at least 7.5 above; no junction here.
- At -2671, 11306: highway passes over street. Deck at least 7.5 above; no junction here.
- At -2560, 11306: highway passes over street. Deck at least 7.5 above; no junction here.
- At -2852, 12331: block B-287_1233 (0.6 ha) is only 36% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At -2778, 12273: block B-278_1227 (0.7 ha) is only 17% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At -2831, 12410: block B-283_1242 (1.1 ha) is only 14% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At -2573, 12318: block B-258_1232 (0.7 ha) is only 19% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At -2263, 12126: block B-227_1211 (0.9 ha) is only 24% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At -2839, 10962: block B-284_1095 (0.8 ha) is only 22% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At -2596, 10911: block B-260_1088 (0.8 ha) is only 28% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At -2455, 12100: block B-245_1207 (1.9 ha) is only 23% built; originals of its kind and size have 23% to 88%. Add a second row, a car park or a square, or make it a park.
- and 2 more in the plan file

**Rules the plan does not keep yet:** straight row of fronts (1), share of the block under buildings (1), building height (1), street front that is built (1), signal (1). Areas and figures are under `check` in the plan file.
