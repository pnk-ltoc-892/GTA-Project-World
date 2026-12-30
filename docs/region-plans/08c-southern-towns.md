# 8. South-west town, Tip town, East island towns and the southern hills

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#08c-southern-towns` in a browser.

## At a glance

- **Roads and rails to build:** 83 km. **Blocks to fill:** 19. **Buildings:** 83, 12 of them essential. **Street objects and plants:** 407.
- **Checks:** 55 of 60 rules of the copied places kept; no hard faults (`check_plan.py 08c-southern-towns`).
- **Tools to make first:** rail layer (10 km); tunnel entrances and insides (15 of 40 or longer); joins on original ground; zone layer (8); site copier (1).

**Effort:** medium. **Round 2**. Can be prepared side by side with the other regions of the same round. Neighbours: 08a-left-city, 08b-right-city; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| South-west town | a Red County town: Montgomery and Dillimore | SA countryside 1 | sa-countryside/BLUEB, sa-countryside/MONT, sa-countryside/DILLI, sa-countryside/PALO | your rule |
| Tip town | a Red County town: Palomino Creek by the water | SA countryside 1 | sa-countryside/BLUEB, sa-countryside/MONT, sa-countryside/DILLI, sa-countryside/PALO | your rule |
| East island towns | a Red County town: Blueberry and Palomino Creek, with palms | SA countryside 1 | sa-countryside/BLUEB, sa-countryside/MONT, sa-countryside/DILLI, sa-countryside/PALO | your rule |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: SA countryside 100% of the ground.

## Changes to the map

- 2 drawn interchanges become compact: 2 fork.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-AB6N4 | 5484, -6086 | 225 | fork on the level with two slip lanes, about 100 across |
| JX-9SAYD | 10476, -5244 | 180 | fork on the level with two slip lanes, about 100 across |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 10.8 | 0.0 | 100% |
| Ramps | 0.6 | 0.0 | 100% |
| City streets | 4.3 | 0.9 | 83% |
| Country roads | 33.3 | 9.0 | 79% |
| Off-road tracks | 14.6 | 5.3 | 73% |
| Railways | 10.8 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Country roads | 33.1 | 20 | `road_yellowline256hv`, `ws_carpark2` |
| Highways | 20.5 | 25 | `road_no_yellowline256hv` |
| Off-road tracks | 13.5 | 8 | choose from the surface catalogue |
| Railways | 10.5 | 7 | choose from the surface catalogue |
| City streets | 4.3 | 10 | `roadnew4_256`, `concrete_road01` |
| Ramps | 1.0 | 12.5 | `alo_hiway` |

**Bridges and tunnels:** 71 and 15. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| bridge | 268 | track TR-QTMCE | 7031, -6819 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| tunnel | 221 | track TR-QTMCE | 7095, -7000 | TN-HJ7JF | 200 | SA countryside (-2612, -2074) |
| bridge | 213 | highway HW-DSSRH | 8808, -4152 | BR-6J2G7 | 228 | Cottonmouth (11771, -5500) |
| bridge | 205 | rail RL-2P5SK | 7593, -6846 | BR-8FDYM | 192 | SA countryside (-1041, 921) |
| bridge | 200 | highway HW-1R7D5 | 6148, -5300 | BR-5R87Y | 200 | Vice City (13006, -7943) |
| bridge | 195 | highway HW-W4ARP | 8829, -4164 | BR-5R87Y | 200 | Vice City (13006, -7943) |
| bridge | 170 | highway HW-XV2NM | 8631, -5536 | BR-1ZJP3 | 175 | Vice City (12497, -6144) |
| bridge | 168 | highway HW-DR499 | 8624, -5566 | BR-1ZJP3 | 175 | Vice City (12497, -6144) |
| tunnel | 158 | track TR-QAFV9 | 7192, -5047 | TN-4Q6T7 | 132 | Cheyenne/Frostwater (4242, 7226) |
| bridge | 155 | road OR-BXZMC | 9007, -7324 | BR-PXD69 | 168 | Vice City (11762, -10528) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 5484, -6086 | 7 pieces, 3 curved ramps, about 225 across, 0% built | JX-P9GG0: 7 pieces, 6 curved ramps, about 180 across, 100% built | Redland 07 (12788, -386) |
| 10476, -5244 | 6 pieces, 3 curved ramps, about 180 across, 76% built | JX-6A62V: 5 pieces, 4 curved ramps, about 180 across, 100% built | Independence (10245, 7121) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| South-west town homes 1 | SA countryside: MONT, BLUEB | 4 | 2.0 | 24 | `pavebsand256` | `sa-countryside/MONT` |
| South-west town shops 2 | SA countryside: DILLI | 3 | 1.1 | 9 | `pavebsand256` | `sa-countryside/shops` |
| Tip town homes 1 | SA countryside: BLUEB | 1 | 0.2 | 5 | `pavebsand256` | `sa-countryside/BLUEB` |
| Tip town shops 2 | SA countryside: PALO | 1 | 0.6 | 7 | `pavebsand256` | `sa-countryside/shops` |
| East island towns homes 1 | SA countryside: MONT, HBARNS | 3 | 1.3 | 11 | `pavebsand256` | `sa-countryside/MONT` |
| East island towns shops 2 | SA countryside: DILLI | 2 | 0.8 | 4 | `pavebsand256` | `sa-countryside/shops` |
| East island towns shops 3 | SA countryside: PALO | 3 | 1.3 | 14 | `pavebsand256` | `sa-countryside/shops` |
| East island towns homes 4 | SA countryside: HBARNS, LSINL, BLUEB | 2 | 1.3 | 9 | `pavebsand256` | `sa-countryside/HBARNS` |

**Essential buildings:** church 3, fuel station 3, grocery shop 3, restaurant or fast food 3.

## Street objects, plants and traffic

tree 140, lamp 92, wire pole 49, rubbish 43, letter box at a house 22, signal 16, road sign 13, skip or dumpster 13, fir or pine 10, bush or hedge 9.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| SA countryside | 4.1 | 40 | yes, set the stop flag |

Signals stand at 10 of 18 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| beach | 8760, -6723 | longest water front of an island town | Los Santos (640, -1900) | 19.8 | 580 | Vice City (15330, -8730); Los Santos (2850, -1850) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 9 | 14.0 |
| paved yard | 1 | 0.2 |
| beach | 1 | 1.6 |

## Who walks and drives here

8 zones to add; 100% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| countryside | the countryside files | 8 | BLUEB, BLUEB1, MONT |

**Signs, roof parts and night lights:** 16 of the planned buildings carry parts of their own, 50 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

7 ends meet standing roads and 15 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 08b-right-city (9), 08a-left-city (6).

## Settle before building

**Lines too steep between two fixed ends: 4**

- At 8217, -6742: RL-2P5SK: rail climbs 5.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6707, -5750: HW-1R7D5: highway climbs 6.9% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6726, -5841: HW-285A5: highway climbs 7.2% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 10444, -5207: IC-BMWKP: ramp climbs 17.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.

**Crossings and empty blocks: 1**

- At 8760, -6723: the beach of Los Santos covers 19.8 ha, its block here has 1.6. Copy its middle only, or give it the next block too.

**Rules the plan does not keep yet:** building width (2), building height (2), bench or table (1). Areas and figures are under `check` in the plan file.
