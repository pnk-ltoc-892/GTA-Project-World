# 4. Argal town and the river gap

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#04-argal-town` in a browser.

## At a glance

- **Roads and rails to build:** 47 km. **Blocks to fill:** 29. **Buildings:** 212, 20 of them essential. **Street objects and plants:** 1,666.
- **Checks:** 72 of 77 rules of the copied places kept; no hard faults (`check_plan.py 04-argal-town`).
- **Tools to make first:** rail layer (3 km); tunnel entrances and insides (5 of 40 or longer); joins on original ground; zone layer (11); site copier (1).

**Effort:** small. **Round 1** (First region with the new tools, and the smallest one). Can be prepared side by side with the other regions of the same round. Neighbours: 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Argal town | Independence next door, a Carcer City main street and Upstate Liberty homes | Independence 2, Carcer City 1, Upstate Liberty 1 | carcer-city/DNT, carcer-city/CNT, carcer-city/LIT, upstate-liberty/LIBERTY2, upstate-liberty/ULAC2 | our best match |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Carcer City 48%, Upstate Liberty 39%, Independence 14% of the ground.

## Changes to the map

- First region with the new tools: it has a highway, a river, bridges and a town in a small space.
- 2 drawn interchanges become compact: 2 road diamond.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-XA2WA | 11848, 3785 | 421 | the road passes below the highway, with four close ramps, about 50 by 280 |
| JX-VDKVJ | 10693, 2697 | 393 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 6.3 | 0.0 | 100% |
| Ramps | 1.6 | 0.0 | 100% |
| City streets | 20.9 | 1.7 | 92% |
| Country roads | 10.5 | 8.8 | 54% |
| Off-road tracks | 1.7 | 4.9 | 26% |
| Railways | 2.6 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| City streets | 20.8 | 10 | `road_yellowline256hv`, `upt_road` |
| Highways | 11.0 | 19 | `cos_hiwaymid_256` |
| Country roads | 8.4 | 20 | `dt_road`, `lnroadblenddark` |
| Ramps | 3.0 | 18 | `cos_hiwaymid_256` |
| Railways | 2.6 | 7 | choose from the surface catalogue |
| Off-road tracks | 1.4 | 8 | `ce_ground01.dirttracksgrass256` |

**Bridges and tunnels:** 21 and 5. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 625 | rail RL-VYK1D | 11403, 2346 | TN-Y2SFM | 475 | Los Santos (2284, -886) |
| bridge | 140 | road OR-XSARR | 12361, 2471 | BR-KCN66 | 132 | Redland 07 (13766, 3082) |
| bridge | 137 | highway HW-W4JCY | 11152, 4000 | BR-ERSXZ | 150 | Redland 05 (11557, 5162) |
| bridge | 96 | rail RL-N6JXV | 10468, 3049 | BR-6BFR8 | 75 | Redland 06 (13393, -3262) |
| tunnel | 73 | highway HW-AZME2 | 11692, 4074 | TN-X62G6 | 100 | Liberty City (14129, 7128) |
| tunnel | 69 | highway HW-0BDJH | 11716, 4087 | TN-X62G6 | 100 | Liberty City (14129, 7128) |
| tunnel | 64 | highway HW-D9PYH | 11749, 4637 | TN-X62G6 | 100 | Liberty City (14129, 7128) |
| bridge | 62 | highway HW-ZKK8S | 10456, 2647 | BR-8ZPN8 | 60 | Redland 04 (8143, 3547) |
| tunnel | 62 | highway HW-1S7CZ | 11766, 4636 | TN-X62G6 | 100 | Liberty City (14129, 7128) |
| bridge | 49 | highway HW-FDF7D | 11555, 3360 | BR-5GJCC | 48 | Redland 07 (11202, 1733) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 11848, 3785 | 16 pieces, 5 curved ramps, about 421 across, 0% built | JX-B8D2K: 47 pieces, 14 curved ramps, about 550 across, 100% built | Unzoned (15890, 11852) |
| 10693, 2697 | 16 pieces, 5 curved ramps, about 393 across, 0% built | JX-MXZ50: 11 pieces, 2 curved ramps, about 260 across, 100% built | Cheyenne/Frostwater (-1315, 4963) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Argal town downtown 1 | Carcer City: CNT | 9 | 11.8 | 44 | `upt_paving` | `carcer-city/downtown` |
| Argal town apartments 2 | Upstate Liberty: ULAC2, ULAC1 | 1 | 3.9 | 17 | `curb_64h` | `upstate-liberty/ULAC2` |
| Argal town industrial 3 | Upstate Liberty: ULAC1 | 1 | 0.6 | 3 | `curb_64h` | `upstate-liberty/industrial` |
| Argal town industrial 4 | Independence: outside named districts | 3 | 1.8 | 6 | `curb_64h` | `independence/industrial` |
| Argal town homes 5 | Upstate Liberty: ULAC2, LIBERTY | 6 | 8.1 | 65 | `curb_64h` | `upstate-liberty/ULAC2` |
| Argal town downtown 6 | Carcer City: DNT, CNT | 5 | 7.7 | 21 | `ind_trainyard_kerb` | `carcer-city/downtown` |
| Argal town shops 7 | Carcer City: DNT | 1 | 1.4 | 9 | `ind_trainyard_kerb` | `carcer-city/shops` |
| Argal town shops 8 | Independence: IC08, outside named districts | 2 | 4.2 | 25 | `curb_64h` | `independence/shops` |
| Argal town homes 9 | Upstate Liberty: ULAC2, LIBERTY | 1 | 4.5 | 22 | `curb_64h` | `upstate-liberty/ULAC2` |

**Essential buildings:** restaurant or fast food 3, grocery shop 2, police station, fire station, hospital or clinic, church, fuel station, school or college, town hall or court, bank, bar or club, weapon shop, clothes shop, barber or tattoo, hotel or motel, car repair or spray shop, car park.

## Street objects, plants and traffic

tree 387, lamp 313, rubbish 268, bush or hedge 163, signal 109, letter box at a house 105, skip or dumpster 87, hydrant 83, wire pole 45, fir or pine 34, bed or planter 28, street bin 12, news stand 8, bus stop 7, road sign 7, post box 7, phone 3.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Carcer City | 6.2 | 43 | yes, set the stop flag |
| Upstate Liberty | 4.6 | 0 | yes, set the stop flag |
| Independence | 2.7 | 0 | yes, set the stop flag |

Signals stand at 40 of 70 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| marina or pier | 11686, 3631 | river town | Los Santos (380, -1920) | 9.2 | 235 | Vice City (14860, -8765); San Fierro (-1690, 1395) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 42 | 61.9 |
| paved yard | 1 | 1.7 |
| marina or pier | 1 | 2.8 |

## Who walks and drives here

11 zones to add; 97% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| business | Carcer City | 2 | usual for such blocks |
| countryside | Upstate Liberty | 2 | usual for such blocks |
| poor homes | Upstate Liberty | 1 | usual for such blocks |
| industry | Upstate Liberty | 1 | usual for such blocks |
| industry | Independence | 1 | usual for such blocks |
| shopping | Carcer City | 1 | usual for such blocks |
| shopping | Independence | 1 | usual for such blocks |

**Signs, roof parts and night lights:** 13 of the planned buildings carry parts of their own, 17 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

18 ends meet standing roads and 2 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 10-redland-and-leftovers (2).

## Settle before building

**Crossings and empty blocks: 1**

- At 11686, 3631: the marina or pier of Los Santos covers 9.2 ha, its block here has 2.8. Copy its middle only, or give it the next block too.

**Rules the plan does not keep yet:** distance from the pavement (2), building height (1), straight row of fronts (1), bench or table (1). Areas and figures are under `check` in the plan file.
