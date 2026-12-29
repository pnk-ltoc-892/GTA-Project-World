# 10. Redland, countryside and small leftovers

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#10-redland-and-leftovers` in a browser.

## At a glance

- **Roads and rails to build:** 47 km. **Blocks to fill:** 88. **Buildings:** 245, 0 of them essential. **Street objects and plants:** 1,512.
- **Checks:** 148 of 153 rules of the copied places kept; no hard faults (`check_plan.py 10-redland-and-leftovers`).
- **Tools to make first:** rail layer (8 km); tunnel entrances and insides (27 of 40 or longer); joins on original ground; zone layer (62); site copier (1).

**Effort:** large. **Round 5** (Everything small that is left, then the railways of the whole map). Can be prepared side by side with the other regions of the same round. Neighbours: 02-half-built-city, 04-argal-town, 05-jackalope-city, 06-central-city, 07-basin-port-shore, 08b-right-city, 09b-northern-towns, 11-anywhere-city; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Redland 02 | the nearest finished town | Rose City 3, Redland 07 1 | any that fit | our best match |
| Redland 03 | small Red County hamlets | SA countryside 3, Redland 04 1 | sa-countryside/BLUEB, sa-countryside/MONT, sa-countryside/DILLI, sa-countryside/PALO | our best match |
| Redland 04 | its own built part | Redland 04 3 | any that fit | the finished part of the same place |
| Redland 05 | its own built part | Redland 05 3, Carcer City 1 | any that fit | the finished part of the same place |
| Redland 06 | its own built part | Redland 06 3, Cottonmouth 1 | any that fit | the finished part of the same place |
| Redland 07 | its own built part | Redland 07 3, Independence 1 | any that fit | the finished part of the same place |
| Cheyenne/Frostwater | its own built part | Cheyenne/Frostwater 3, Rose City 1 | any that fit | the finished part of the same place |
| Carcer City | its own built part | Carcer City 3 | any that fit | the finished part of the same place |
| Rose City | its own built part | Rose City 3 | any that fit | the finished part of the same place |
| Rose City countryside | its own built part | Rose City 3 | any that fit | the finished part of the same place |
| Upstate Liberty | its own built part | Upstate Liberty 3 | any that fit | the finished part of the same place |
| Liberty City | its own built part | Liberty City 3 | any that fit | the finished part of the same place |
| Independence | its own built part | Independence 3 | any that fit | the finished part of the same place |
| Cottonmouth | Carcer City and Liberty City beside what stands | Cottonmouth 1, Carcer City 2, Liberty City 2 | carcer-city/DNT, carcer-city/CNT, liberty-city/COM_EAS, liberty-city/SUB_IND | your rule |
| SA countryside | its own built part | SA countryside 3 | any that fit | the finished part of the same place |
| Las Venturas | its own built part | Las Venturas 3 | any that fit | the finished part of the same place |
| San Fierro | its own built part | San Fierro 3 | any that fit | the finished part of the same place |
| Los Santos | its own built part | Los Santos 3 | any that fit | the finished part of the same place |
| Other land | the nearest finished town | SA countryside 3 | any that fit | our best match |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Independence 18%, SA countryside 17%, Cottonmouth 14%, Redland 06 9%, Rose City 9% of the ground.

## Changes to the map

- Five groups of blocks in open country become named hamlets in Red County style.
- 1 drawn interchange become compact: 1 fork.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-7MRKC | 10528, 1821 | 207 | fork on the level with two slip lanes, about 100 across |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 5.2 | 0.0 | 100% |
| Ramps | 0.3 | 0.0 | 100% |
| Runways | 0.6 | 0.0 | 100% |
| City streets | 3.9 | 1.3 | 75% |
| Country roads | 13.3 | 9.6 | 58% |
| Off-road tracks | 45.6 | 36.5 | 56% |
| Railways | 22.4 | 0.0 | 100% |

Each line and the reason is in the viewer's New map (click a pink line). Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Off-road tracks | 26.4 | 8 | `des_dirttrack1`, `sw_dirttrack` |
| Railways | 7.8 | 7 | choose from the surface catalogue |
| Country roads | 5.2 | 20 | `dt_road`, `pr_hiwayrd1a` |
| Highways | 3.3 | 23 | `leodx2t_road`, `road_yellowline256hv` |
| City streets | 2.6 | 10 | `cv_highway`, `bow_road_cntr3` |
| Airport runways | 1.1 | 40 | choose from the surface catalogue |
| Ramps | 0.3 | 22 | `der_road2`, `cos_hiwaymid_testbv_peachhre` |

**Bridges and tunnels:** 136 and 27. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| bridge | 670 | road OR-8JZMM | 4198, 6482 | BR-49P4T | 660 | Cottonmouth (10706, -4627) |
| bridge | 455 | track TR-H5Z1G | 5655, 5749 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 441 | road OR-M241M | 8907, 10602 | BR-DW53P | 408 | Redland 04 (6310, 3761) |
| tunnel | 367 | road OR-M241M | 8722, 10232 | TN-DMKMG | 372 | Liberty City (13385, 8856) |
| bridge | 366 | road OR-M241M | 8840, 9347 | BR-DW53P | 408 | Redland 04 (6310, 3761) |
| tunnel | 358 | road OR-M241M | 8752, 9616 | TN-DMKMG | 372 | Liberty City (13385, 8856) |
| tunnel | 341 | road OR-8JZMM | 3911, 6582 | TN-DMKMG | 372 | Liberty City (13385, 8856) |
| bridge | 310 | road OR-8MW82 | 5354, 6483 | BR-YB9Y6 | 276 | Redland 07 (13157, 3489) |
| bridge | 291 | track TR-HH3RD | 3743, 703 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 290 | rail RL-Z5D53 | 6685, 3380 | BR-RQRCH | 276 | SA countryside (2764, 462) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 10528, 1821 | 8 pieces, 2 curved ramps, about 207 across, 87% built | JX-GFH6D: 7 pieces, 3 curved ramps, about 225 across, 100% built | Independence (9522, 5739) |
| 10476, -5244 | 6 pieces, 3 curved ramps, about 180 across, 76% built | JX-6A62V: 5 pieces, 4 curved ramps, about 180 across, 100% built | Independence (10245, 7121) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Place | Kind | Blocks | ha | Buildings | Mostly copies |
|---|---|---:|---:|---:|---|
| Redland 02 | homes | 3 | 1.7 | 0 | Rose City: RCSH //Sunny Hill |
| Redland 02 | shops | 2 | 1.3 | 0 | Rose City: ROSE01 |
| Redland 03 | apartments | 2 | 0.2 | 2 | SA countryside: BLUEB |
| Redland 03 | downtown | 9 | 2.8 | 14 | SA countryside: MONT |
| Redland 03 | shops | 7 | 2.1 | 19 | SA countryside: DILLI |
| Redland 03 | industrial | 4 | 5.8 | 7 | SA countryside: BLUEB, BLUAC |
| Redland 03 | homes | 3 | 1.2 | 14 | SA countryside: HBARNS, LSINL |
| Redland 05 | homes | 1 | 0.5 | 0 | Carcer City: WAP |
| Redland 05 | shops | 2 | 0.4 | 2 | Redland 05: ACBZ |
| Redland 06 | homes | 3 | 0.5 | 10 | Cottonmouth: outside named districts |
| Redland 06 | shops | 9 | 6.1 | 23 | Cottonmouth: CM04 |
| Redland 06 | apartments | 3 | 5.1 | 1 | Redland 06: PTCS1 |
| Redland 06 | industrial | 1 | 1.6 | 10 | Cottonmouth: COTTONM |
| Redland 06 | downtown | 1 | 4.8 | 2 | Cottonmouth: CM05, CM03 |
| Redland 07 | homes | 5 | 12.8 | 21 | Redland 07: outside named districts |
| Redland 07 | shops | 8 | 7.2 | 38 | Independence: outside named districts |
| Cheyenne/Frostwater | shops | 4 | 1.3 | 7 | Rose City: ROSE01 |
| Cheyenne/Frostwater | homes | 3 | 6.3 | 7 | Cheyenne/Frostwater: FWST3, FWST2 |
| Carcer City | homes | 2 | 1.1 | 0 | Carcer City: WAP |
| Carcer City | shops | 1 | 2.7 | 12 | Carcer City: DNT |
| Rose City | homes | 1 | 0.8 | 0 | Rose City: RCBTH //Buckthorn, RCSH //Sunny Hill |
| Rose City | shops | 1 | 1.3 | 0 | Rose City: ROSE01 |
| Rose City countryside | homes | 1 | 0.2 | 3 | Rose City: RCSH //Sunny Hill |
| Upstate Liberty | homes | 1 | 1.7 | 8 | Upstate Liberty: LIBERTY |
| Independence | homes | 1 | 0.4 | 0 | Independence: IC09, IC11 |
| Cottonmouth | homes | 1 | 0.8 | 3 | Liberty City: PORT_S, SUB_ZON |
| SA countryside | homes | 1 | 0.3 | 3 | SA countryside: HBARNS, LSINL |
| SA countryside | shops | 1 | 0.2 | 3 | SA countryside: CARSO |
| Las Venturas | homes | 1 | 1.6 | 11 | Las Venturas: PRP |
| San Fierro | homes | 2 | 1.7 | 15 | San Fierro: OCEAF |
| San Fierro | shops | 2 | 1.9 | 6 | San Fierro: GARC |
| Los Santos | homes | 1 | 0.4 | 1 | Los Santos: Las Colinas |
| Other land | homes | 1 | 0.2 | 3 | SA countryside: LSINL, RED |

## Street objects, plants and traffic

tree 834, lamp 203, palm 136, wire pole 111, rubbish 57, signal 54, skip or dumpster 25, road sign 24, bush or hedge 21, letter box at a house 20, fir or pine 18, bench or table 9.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Rose City | 0.4 | 0 | yes, set the stop flag |
| SA countryside | 7.0 | 69 | yes, set the stop flag |
| Carcer City | 0.3 | 2 | yes, set the stop flag |
| Independence | 0.8 | 0 | yes, set the stop flag |
| San Fierro | 0.1 | 0 | no, as in that city |

Signals stand at 27 of 45 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airstrip | 14780, -3993 | drawn runway, 1,105 long | Cheyenne/Frostwater (1174, 4374) | 16.0 | 15 | SA desert (240, 2500) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 756 | 1071.0 |
| paved yard | 8 | 3.2 |
| square | 5 | 2.4 |
| green land with trees | 1 | 0.4 |

## Who walks and drives here

62 zones to add; 100% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| countryside | the countryside files | 13 | MONT, MONT1, HBARNS |
| average homes | Rose City | 6 | usual for such blocks |
| shopping | Rose City | 6 | usual for such blocks |
| shopping | the countryside files | 6 | usual for such blocks |
| shopping | Independence | 4 | usual for such blocks |
| average homes | Carcer City | 3 | usual for such blocks |
| average homes | Cottonmouth | 3 | usual for such blocks |
| poor homes | the countryside files | 3 | usual for such blocks |
| average homes | the countryside files | 3 | usual for such blocks |
| average homes | Independence | 2 | usual for such blocks |
| average homes | San Fierro | 2 | OCEAF2 |
| industry | Cottonmouth | 1 | usual for such blocks |
| business | Cottonmouth | 1 | usual for such blocks |
| shopping | Cottonmouth | 1 | usual for such blocks |
| countryside | Cheyenne/Frostwater | 1 | usual for such blocks |
| shopping | Carcer City | 1 | usual for such blocks |
| countryside | Upstate Liberty | 1 | usual for such blocks |
| industry | Liberty City | 1 | PORT_S |
| desert | the countryside files | 1 | CARSO |
| rich homes | Las Venturas | 1 | PRP1, PRP2, PRP3 |
| shopping | San Fierro | 1 | usual for such blocks |
| poor homes | Los Santos | 1 | CHC1A, CHC1B, CHC2A |

**Signs, roof parts and night lights:** 24 of the planned buildings carry parts of their own, 57 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

95 ends meet standing roads and 25 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 06-central-city (7), 05-jackalope-city (5), 08b-right-city (3), 02-half-built-city (3), 04-argal-town (2), 07-basin-port-shore (2), lines outside the plans, such as Bullworth's (1), 09b-northern-towns (1), 11-anywhere-city (1).

## Settle before building

**Lines too steep between two fixed ends: 14**

- At -2061, 953: HW-94A85: highway climbs 19.1% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 637, 4740: OR-0B00V: road climbs 29.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 1638, -914: HW-TRSC2: highway climbs 30.5% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 2089, -1572: HW-1PHSM: highway climbs 19.2% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 4092, 6546: OR-8JZMM: road climbs 30.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5326, 5943: OR-8MW82: road climbs 22.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5527, 6726: OR-TJKKM: road climbs 31.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 8726, 10280: OR-M241M: road climbs 14.1% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 10512, -5195: IC-036BC: ramp climbs 14.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 13616, -4946: CR-RJRCZ: street climbs 10.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 13695, -5005: CR-R43CM: street climbs 13.2% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5588, 5736: TR-H5Z1G: track climbs 31.1% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- and 2 more in the plan file

**Crossings and empty blocks: 9**

- At 3711, 12288: block B367_1231 (1.0 ha) is only 0% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 4175, 12179: block B416_1216 (1.1 ha) is only 0% built; originals of its kind and size have 13% to 74%. Add a second row, a car park or a square, or make it a park.
- At 5872, -1201: block B585_-126 (4.8 ha) is only 6% built; originals of its kind and size have 7% to 64%. Add a second row, a car park or a square, or make it a park.
- At 14380, -1052: block B1433_-106 (4.9 ha) is only 9% built; originals of its kind and size have 13% to 90%. Add a second row, a car park or a square, or make it a park.
- At 9911, 1584: block B990_158 (0.6 ha) is only 28% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 10347, 9358: block B1033_935 (0.9 ha) is only 0% built; originals of its kind and size have 13% to 74%. Add a second row, a car park or a square, or make it a park.
- At -2550, 7839: block B-255_784 (0.8 ha) is only 0% built; originals of its kind and size have 13% to 74%. Add a second row, a car park or a square, or make it a park.
- At -2456, 7880: block B-245_785 (1.3 ha) is only 0% built; originals of its kind and size have 11% to 91%. Add a second row, a car park or a square, or make it a park.
- At -2661, -133: block B-265_-14 (1.1 ha) is only 35% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.

**Rules the plan does not keep yet:** building height (2), distance from the pavement (1), building width (1), hydrant (1). Areas and figures are under `check` in the plan file.
