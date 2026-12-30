# 5. Jackalope city

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#05-jackalope-city` in a browser.

## At a glance

- **Roads and rails to build:** 93 km. **Blocks to fill:** 68. **Buildings:** 218, 39 of them essential. **Street objects and plants:** 712.
- **Checks:** 75 of 86 rules of the copied places kept; no hard faults (`check_plan.py 05-jackalope-city`).
- **Tools to make first:** rail layer (10 km); tunnel entrances and insides (15 of 40 or longer); joins on original ground; zone layer (21); site copier (3).

**Effort:** large. **Round 2**. Can be prepared side by side with the other regions of the same round. Neighbours: 08a-left-city, 08b-right-city, 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Jackalope city | Las Venturas and the desert towns around it, growing out of the built Jackalope part | Las Venturas 3, Jackalope 2, SA desert 1 | las-venturas/RSW, las-venturas/PRP, jackalope/JKPC2, las-venturas/LOT, las-venturas/REDE, las-venturas/STAR, las-venturas/ROCE, las-venturas/BONE, las-venturas/VAIR, las-venturas/PILL, las-venturas/OVS | your rule |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Las Venturas 71%, Jackalope 29% of the ground.

## Changes to the map

- 10 blocks outside the city stay land.
- 2 drawn interchanges become compact: 2 road diamond.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-D19KY | 6762, -1335 | 180 | the road passes below the highway, with four close ramps, about 50 by 280 |
| JX-VJFE1 | 6653, -1238 | 180 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 9.8 | 0.0 | 100% |
| Ramps | 0.7 | 0.0 | 100% |
| Runways | 0.8 | 0.0 | 100% |
| City streets | 11.0 | 5.7 | 66% |
| Country roads | 25.7 | 7.7 | 77% |
| Off-road tracks | 35.6 | 24.4 | 59% |
| Railways | 11.7 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Off-road tracks | 27.8 | 8 | `des_dirttrack1`, `sw_dirttrack` |
| Country roads | 23.1 | 20 | `road_yellowline256hv`, `cs_roads_tar_1line256hv` |
| Highways | 18.4 | 23 | `phx_hiwaymid2`, `hiwaymidlle_256` |
| City streets | 10.5 | 10 | `phx_ctyroad1`, `roadnew4_256` |
| Railways | 10.0 | 7 | choose from the surface catalogue |
| Airport runways | 1.5 | 40 | choose from the surface catalogue |
| Ramps | 1.3 | 23 | `phx_hiwaymid2` |

**Bridges and tunnels:** 115 and 15. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 1162 | rail RL-J0ZZQ | 6879, 340 | TN-6G523 | 1350 | SA countryside (-1894, -1230) |
| tunnel | 269 | track TR-BZE99 | 7684, 410 | TN-HJ7JF | 200 | SA countryside (-2612, -2074) |
| bridge | 231 | track TR-2JV0J | 5901, 2457 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| tunnel | 204 | rail RL-T2RRE | 7630, -1739 | TN-JKXN9 | 225 | SA countryside (2625, -295) |
| bridge | 191 | rail RL-T2RRE | 7683, -2220 | BR-8FDYM | 192 | SA countryside (-1041, 921) |
| bridge | 188 | highway HW-8FYD4 | 8506, -1329 | BR-1ZJP3 | 175 | Vice City (12497, -6144) |
| bridge | 164 | rail RL-T2RRE | 7624, -1532 | BR-8TA66 | 144 | San Fierro (-1444, 638) |
| bridge | 150 | track TR-SBG0V | 5870, -282 | BR-2SWTJ | 108 | Redland 07 (9901, 1300) |
| bridge | 150 | track TR-SBG0V | 6222, -281 | BR-2SWTJ | 108 | Redland 07 (9901, 1300) |
| bridge | 133 | rail RL-3HNFM | 4802, 997 | BR-8TA66 | 144 | San Fierro (-1444, 638) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 6762, -1335 | 7 pieces, 4 curved ramps, about 180 across, 0% built | JX-FAH70: 8 pieces, 5 curved ramps, about 227 across, 100% built | Redland 05 (6397, 5218) |
| 6653, -1238 | 6 pieces, 4 curved ramps, about 180 across, 0% built | JX-A1PDC: 7 pieces, 5 curved ramps, about 186 across, 100% built | Rose City (-1958, 6379) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Jackalope city homes 1 | Las Venturas: PRP | 1 | 2.0 | 6 | `vegaspavement2_256` | `las-venturas/PRP` |
| Jackalope city downtown 2 | Las Venturas: ROCE, ROY, OVS | 13 | 12.6 | 32 | `vegaspavement2_256` | `las-venturas/downtown` |
| Jackalope city shops 3 | Las Venturas: LOT | 4 | 2.1 | 8 | `vegaspavement2_256` | `las-venturas/shops` |
| Jackalope city homes 4 | Jackalope: JKPC2 | 3 | 2.0 | 1 | `phx_pave` | `jackalope/JKPC2` |
| Jackalope city downtown 5 | Jackalope: JKPC1 | 13 | 12.8 | 32 | `phx_pave` | `jackalope/downtown` |
| Jackalope city shops 6 | Las Venturas: LOT | 6 | 3.2 | 16 | `vegaspavement2_256` | `las-venturas/shops` |
| Jackalope city homes 7 | Las Venturas: RSW, PRP | 14 | 12.1 | 53 | `vegaspavement2_256` | `las-venturas/RSW` |
| Jackalope city shops 8 | Las Venturas: LOT | 1 | 1.2 | 5 | `vegaspavement2_256` | `las-venturas/shops` |
| Jackalope city shops 9 | Las Venturas: STAR, LOT | 6 | 8.0 | 30 | `vegaspavement2_256` | `las-venturas/shops` |
| Jackalope city homes 10 | Jackalope: JKPC2 | 3 | 3.4 | 20 | `phx_pave` | `jackalope/JKPC2` |
| Jackalope city apartments 11 | Las Venturas: PILL, OVS, PRP | 1 | 3.3 | 10 | `vegaspavement2_256` | `las-venturas/PRP` |
| Jackalope city homes 12 | Jackalope: JKPC2 | 1 | 0.8 | 1 | `phx_pave` | `jackalope/JKPC2` |
| Jackalope city industrial 13 | Las Venturas: VAIR, REDE | 2 | 2.4 | 4 | `vegaspavement2_256` | `las-venturas/industrial` |

**Essential buildings:** restaurant or fast food 7, grocery shop 3, bar or club 3, clothes shop 3, church 2, fuel station 2, barber or tattoo 2, hotel or motel 2, car repair or spray shop 2, car park 2, police station, fire station, hospital or clinic, school or college, town hall or court, bank, weapon shop, gym, museum, theatre or gallery, cinema, railway station.

**Not placed, choose by hand:**

- Jackalope city: no room found for power substation

## Street objects, plants and traffic

palm 243, tree 178, lamp 131, bush or hedge 73, wire pole 43, signal 29, skip or dumpster 9, rubbish 5, bench or table 1.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Las Venturas | 3.4 | 19 | no, as in that city |
| Jackalope | 2.3 | 0 | no, as in that city |

Signals stand at 11 of 29 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | 7271, -2472 | drawn runway, 1,534 long | Las Venturas (1470, 1480) | 36.5 | 363 | Vice City (13840, -8450); Liberty City (13066, 7604) |
| station | 6972, 63 | a city with a railway | Las Venturas (1435, 2640) | 3.6 | 80 | Las Venturas (2855, 1290); Los Santos (1750, -1910) |
| stadium | 7246, 348 | cities of this size have one | Las Venturas (1097, 1600) | 9.6 | 118 | Las Venturas (1354, 2160); Los Santos (2700, -1760) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 32 | 35.0 |
| paved yard | 22 | 18.4 |
| square | 2 | 0.9 |
| park | 2 | 2.5 |
| stadium | 1 | 4.0 |

## Who walks and drives here

21 zones to add; 99% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| busy entertainment | Las Venturas | 5 | LOT, OVS, ROY |
| rich homes | Las Venturas | 3 | PRP1, PRP2, PRP3 |
| average homes | Jackalope | 3 | usual for such blocks |
| business | Jackalope | 1 | usual for such blocks |
| business | Las Venturas | 1 | REDE1, REDE2 |

**Signs, roof parts and night lights:** 29 of the planned buildings carry parts of their own, 55 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

42 ends meet standing roads and 33 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 08b-right-city (18), 08a-left-city (10), 10-redland-and-leftovers (5).

## Settle before building

**Lines too steep between two fixed ends: 1**

- At 7800, 1195: CR-RZ13P: street climbs 20.1% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.

**Crossings and empty blocks: 11**

- At 6337, 810: block B632_79 (1.2 ha) is only 5% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 6578, 1050: block B657_105 (2.7 ha) is only 7% built; originals of its kind and size have 8% to 76%. Add a second row, a car park or a square, or make it a park.
- At 6523, 334: block B649_32 (1.2 ha) is only 0% built; originals of its kind and size have 5% to 82%. Add a second row, a car park or a square, or make it a park.
- At 6667, 978: block B666_97 (0.6 ha) is only 21% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 6814, 1060: block B682_106 (2.1 ha) is only 7% built; originals of its kind and size have 21% to 92%. Add a second row, a car park or a square, or make it a park.
- At 6776, 812: block B675_81 (1.7 ha) is only 11% built; originals of its kind and size have 21% to 92%. Add a second row, a car park or a square, or make it a park.
- At 7066, 1049: block B705_104 (2.3 ha) is only 12% built; originals of its kind and size have 21% to 92%. Add a second row, a car park or a square, or make it a park.
- At 6849, 321: block B686_30 (0.6 ha) is only 0% built; originals of its kind and size have 13% to 74%. Add a second row, a car park or a square, or make it a park.
- At 6934, 341: block B694_33 (1.2 ha) is only 0% built; originals of its kind and size have 5% to 82%. Add a second row, a car park or a square, or make it a park.
- At 7386, 1085: block B737_108 (0.8 ha) is only 11% built; originals of its kind and size have 13% to 74%. Add a second row, a car park or a square, or make it a park.
- At 7246, 348: the stadium of Las Venturas covers 9.6 ha, its block here has 4.0. Copy its middle only, or give it the next block too.

**Rules the plan does not keep yet:** building width (2), building height (2), gap between neighbours (2), straight row of fronts (1), street bin (1), bus stop (1), bench or table (1), skip or dumpster (1). Areas and figures are under `check` in the plan file.
