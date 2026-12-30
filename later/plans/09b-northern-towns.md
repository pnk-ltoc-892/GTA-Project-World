# 9. Cape town, the two snow towns and Runway mountain

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#09b-northern-towns` in a browser.

## At a glance

- **Roads and rails to build:** 120 km. **Blocks to fill:** 14. **Buildings:** 93, 12 of them essential. **Street objects and plants:** 497.
- **Checks:** 39 of 43 rules of the copied places kept; no hard faults (`check_plan.py 09b-northern-towns`).
- **Tools to make first:** rail layer (4 km); tunnel entrances and insides (14 of 40 or longer); joins on original ground; zone layer (6); site copier (1).

**Effort:** large. **Round 9** (Later: the owner removed it on 2026-12-30, see later/README.md). Can be prepared side by side with the other regions of the same round. Neighbours: 06-central-city, 09a-west-city, 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Cape town | a San Andreas seaside town: Palomino Creek, Blueberry and Angel Pine | SA countryside 1 | sa-countryside/PALO, sa-countryside/BLUEB, sa-countryside/ANGPI | your rule |
| Highway town | the desert towns around Las Venturas (Fort Carson, El Quebrados, Las Barrancas, Las Payasadas) set in snow | SA countryside 2, SA desert 1, on snow | sa-countryside/CARSO, sa-countryside/ELQUE, sa-desert/PAYAS, sa-desert/BARRA | your rule |
| High town | the desert towns around Las Venturas (Fort Carson, El Quebrados, Las Barrancas, Las Payasadas) set in snow | SA countryside 2, SA desert 1, on snow | sa-countryside/CARSO, sa-countryside/ELQUE, sa-desert/PAYAS, sa-desert/BARRA | your rule |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: SA countryside 95%, SA desert 5% of the ground.

## Changes to the map

- Desert town buildings on snow: ground, plants and yards from Frostwater.
- 2 drawn interchanges become compact: 1 fork, 1 road diamond.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-YNEYG | -993, 8892 | 262 | fork on the level with two slip lanes, about 100 across |
| JX-4SJDY | -2428, 7356 | 227 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 14.4 | 0.0 | 100% |
| Ramps | 0.6 | 0.0 | 100% |
| Runways | 0.5 | 0.0 | 100% |
| City streets | 5.5 | 1.8 | 75% |
| Country roads | 58.7 | 15.1 | 80% |
| Off-road tracks | 31.0 | 12.3 | 72% |
| Railways | 5.0 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Country roads | 55.4 | 10 | `rctarroad`, `wb_rd1` |
| Off-road tracks | 30.3 | 8 | `sw_dirttrack`, `dirttracksgrass256` |
| Highways | 23.0 | 25 | `pr_hiwayrd2`, `cos_hiwaymid_256` |
| City streets | 5.4 | 10 | `roadnew4_256`, `upt_road` |
| Railways | 4.4 | 7 | choose from the surface catalogue |
| Airport runways | 1.1 | 40 | choose from the surface catalogue |
| Ramps | 0.7 | 10 | `ys_roadmid1way`, `cos_hiwaymid_256` |

**Bridges and tunnels:** 75 and 14. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 404 | rail RL-A1553 | -1004, 8388 | TN-R65BB | 450 | Las Venturas (2718, 2128) |
| bridge | 283 | rail RL-TMVXS | 2075, 9967 | BR-RQRCH | 276 | SA countryside (2764, 462) |
| bridge | 280 | rail RL-TMVXS | 1217, 10138 | BR-RQRCH | 276 | SA countryside (2764, 462) |
| bridge | 250 | road OR-SS248 | 3189, 9540 | BR-1KGJ5 | 252 | SA countryside (501, 492) |
| bridge | 239 | road OR-YKCCH | 10545, 11428 | BR-6T3RM | 240 | Redland 07 (13749, 3297) |
| tunnel | 230 | road OR-JWKGW | 2958, 8269 | TN-2XWFB | 200 | SA countryside (1754, -344) |
| bridge | 215 | road OR-WJ5F1 | 10565, 11410 | BR-DTZCP | 175 | Independence (10888, 6948) |
| tunnel | 214 | road OR-ZG8C3 | 2856, 8731 | TN-2XWFB | 200 | SA countryside (1754, -344) |
| bridge | 205 | track TR-ZW510 | 3190, 11327 | BR-7KZJ6 | 108 | Carcer City (9755, 7941) |
| tunnel | 204 | rail RL-TMVXS | 1675, 10035 | TN-JKXN9 | 225 | SA countryside (2625, -295) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| -993, 8892 | 10 pieces, 6 curved ramps, about 262 across, 45% built | JX-WY8GF: 17 pieces, 2 curved ramps, about 303 across, 100% built | Independence (9703, 6254) |
| -2428, 7356 | 14 pieces, 2 curved ramps, about 227 across, 89% built | JX-P9GG0: 7 pieces, 6 curved ramps, about 180 across, 100% built | Redland 07 (12788, -386) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Cape town homes 1 | SA countryside: ANGPI | 3 | 0.7 | 9 | `pavebsand256` | `sa-countryside/ANGPI` |
| Cape town shops 2 | SA countryside: PALO | 1 | 0.3 | 3 | `pavebsand256` | `sa-countryside/shops` |
| Highway town homes 1 | SA countryside: ELQUE, HBARNS, LSINL | 3 | 2.8 | 23 | `fwindussidewalk4` | `cheyenne-frostwater/FWST3` |
| Highway town shops 2 | SA desert: PAYAS | 2 | 0.7 | 5 | `fwindussidewalk4` | `cheyenne-frostwater/shops` |
| High town homes 1 | SA countryside: ELQUE, HBARNS, LSINL | 1 | 7.0 | 35 | `fwindussidewalk4` | `cheyenne-frostwater/FWST3` |
| High town shops 2 | SA countryside: CARSO | 4 | 1.5 | 18 | `fwindussidewalk4` | `cheyenne-frostwater/shops` |

**Essential buildings:** church 3, fuel station 3, grocery shop 3, restaurant or fast food 3.

## Street objects, plants and traffic

tree 185, lamp 114, wire pole 51, street bin 48, rubbish 31, signal 27, bush or hedge 18, skip or dumpster 11, fir or pine 8, road sign 3, letter box at a house 1.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| SA countryside | 5.5 | 54 | yes, set the stop flag |
| SA desert | 0.2 | 1 | yes, set the stop flag |

Signals stand at 10 of 16 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airstrip | 1740, 9354 | drawn runway, 1,090 long | SA desert (240, 2500) | 11.4 | 79 | Cheyenne/Frostwater (1174, 4374) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 2 | 6.2 |
| paved yard | 2 | 0.4 |

## Who walks and drives here

6 zones to add; 100% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| desert | the countryside files | 3 | ELQUE, CARSO |
| countryside | the countryside files | 2 | ANGPI, PALO |
| desert | SA desert | 1 | PAYAS |

**Signs, roof parts and night lights:** 9 of the planned buildings carry parts of their own, 25 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

20 ends meet standing roads and 30 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 06-central-city (17), 09a-west-city (13), 10-redland-and-leftovers (1).

## Settle before building

**Lines too steep between two fixed ends: 2**

- At 2141, 9606: OR-KG693: road climbs 12.0% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 3112, 7317: OR-QDPQ0: road climbs 15.9% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.

**Crossings and empty blocks: 2**

- At 2269, 12042: highway passes over street. Deck at least 7.5 above; no junction here.
- At 2267, 12026: highway passes over street. Deck at least 7.5 above; no junction here.

**Rules the plan does not keep yet:** distance from the pavement (1), building width (1), wire pole (1), street bin (1). Areas and figures are under `check` in the plan file.
