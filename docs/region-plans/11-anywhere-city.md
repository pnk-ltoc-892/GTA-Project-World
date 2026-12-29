# 11. Anywhere City

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#11-anywhere-city` in a browser.

## At a glance

- **Roads and rails to build:** 4 km. **Blocks to fill:** 8. **Buildings:** 30, 10 of them essential. **Street objects and plants:** 73.
- **Checks:** 23 of 27 rules of the copied places kept; no hard faults (`check_plan.py 11-anywhere-city`).
- **Tools to make first:** tunnel entrances and insides (1 of 40 or longer); joins on original ground; zone layer (6); site copier (1).

**Effort:** small. **Round 1** (First region with the new tools, and the smallest one). Can be prepared side by side with the other regions of the same round. Neighbours: 06-central-city, 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Anywhere City | the unmarked half-built riverside city with its own airfield: its built half goes on, with Independence shops | Redland 05 3, Independence 1 | redland-05/ACBZ, independence/IC11, independence/IC08 | the finished part of the same place |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Redland 05 67%, Independence 33% of the ground.

## Changes to the map

- Named from the game's own text; stays a small riverside city with its airfield.
- 2 drawn interchanges become compact: 2 road diamond.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-8C0EP | 6362, 4470 | 232 | the road passes below the highway, with four close ramps, about 50 by 280 |
| JX-G3RV8 | 6610, 5082 | 239 | the road passes below the highway, with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 0.8 | 0.0 | 100% |
| Ramps | 0.5 | 0.0 | 100% |
| Runways | 1.0 | 0.0 | 100% |
| City streets | 1.3 | 0.7 | 65% |
| Country roads | 0.4 | 1.1 | 27% |
| Off-road tracks | 2.4 | 0.4 | 86% |
| Railways | 0.2 | 0.0 | 100% |

Each line and the reason is in the viewer's New map (click a pink line). Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Off-road tracks | 1.1 | 8 | `sw_dirttrack` |
| City streets | 0.9 | 10 | `ac_yelloline`, `sth_yellowline` |
| Ramps | 0.8 | 17 | `cos_hiwaymid_256` |
| Highways | 0.4 | 23 | `cos_hiwaymid_256` |
| Airport runways | 0.2 | 40 | choose from the surface catalogue |
| Railways | 0.2 | 7 | choose from the surface catalogue |
| Country roads | 0.2 | 19 | `tar_1line256hvblenddrtdot` |

**Bridges and tunnels:** 13 and 1. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 231 | rail RL-DK78Z | 7505, 5554 | TN-JKXN9 | 225 | SA countryside (2625, -295) |
| bridge | 160 | road OR-8E1PD | 7090, 5582 | BR-0NNRJ | 156 | Redland 04 (9257, 1818) |
| bridge | 133 | highway HW-7WXDY | 6155, 4505 | BR-0FRWF | 125 | Redland 04 (6815, 3978) |
| bridge | 87 | highway HW-A0525 | 6119, 4538 | BR-0GSCQ | 84 | Redland 05 (10441, 4872) |
| bridge | 83 | street CR-HH293 | 6221, 5360 | BR-PZ1HQ | 75 | Independence (11186, 6780) |
| bridge | 73 | ramp IC-7RC31 | 6590, 5146 | BR-9Y96P | 75 | Redland 05 (6301, 5212) |
| bridge | 60 | highway HW-7WXDY | 6003, 4546 | BR-8ZPN8 | 60 | Redland 04 (8143, 3547) |
| bridge | 35 | highway HW-7WXDY | 6237, 4483 | BR-V3MF2 | 36 | Redland 05 (6165, 5087) |
| bridge | 35 | highway HW-WT7V6 | 6215, 4544 | BR-V3MF2 | 36 | Redland 05 (6165, 5087) |
| bridge | 31 | highway HW-WT7V6 | 6185, 4529 | BR-V3MF2 | 36 | Redland 05 (6165, 5087) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 6362, 4470 | 10 pieces, 7 curved ramps, about 232 across, 48% built | JX-WY8GF: 17 pieces, 2 curved ramps, about 303 across, 100% built | Independence (9703, 6254) |
| 6610, 5082 | 9 pieces, 4 curved ramps, about 239 across, 83% built | JX-HB9Z3: 8 pieces, 4 curved ramps, about 266 across, 100% built | Los Santos (1618, -1511) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Anywhere City homes 1 | Redland 05: ACBZ | 1 | 1.2 | 3 | `ac_pave` | `redland-05/ACBZ` |
| Anywhere City homes 2 | Redland 05: ACBZ | 1 | 0.5 | 5 | `ac_pave` | `redland-05/ACBZ` |
| Anywhere City homes 3 | Redland 05: ACBZ | 1 | 2.0 | 12 | `ac_pave` | `redland-05/ACBZ` |
| Anywhere City shops 4 | Independence: IC08, IC11 | 2 | 1.2 | 5 | `curb_64h` | `independence/shops` |
| Anywhere City shops 5 | Independence: IC08, IC11 | 2 | 1.1 | 4 | `curb_64h` | `independence/shops` |
| Anywhere City homes 6 | Redland 05: ACBZ | 1 | 1.0 | 1 | `ac_pave` | `redland-05/ACBZ` |

**Essential buildings:** restaurant or fast food 2, police station, fire station, hospital or clinic, church, fuel station, grocery shop, bar or club, hotel or motel.

**Not placed, choose by hand:**

- Anywhere City: no room found for school or college
- Anywhere City: no room found for bank
- Anywhere City: no room found for weapon shop
- Anywhere City: no room found for clothes shop
- Anywhere City: no room found for barber or tattoo
- Anywhere City: no room found for car repair or spray shop

## Street objects, plants and traffic

tree 70, signal 3.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Redland 05 | 0.1 | 0 | yes, set the stop flag |

Signals stand at 1 of 2 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | 7177, 4680 | drawn runway, 851 long | Redland 05 (5138, 8328) | 63.8 | 28 | Los Santos (1790, -2440); San Fierro (-1400, -290) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 59 | 76.0 |

## Who walks and drives here

6 zones to add; 100% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| average homes | the countryside files | 4 | usual for such blocks |
| shopping | Independence | 2 | usual for such blocks |

**Signs, roof parts and night lights:** 1 of the planned buildings carry parts of their own, 3 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

26 ends meet standing roads and 2 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 10-redland-and-leftovers (1), 06-central-city (1).

## Settle before building

**Crossings and empty blocks: 2**

- At 6662, 4220: block B667_423 (0.7 ha) is only 24% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- At 6887, 4453: block B687_444 (0.6 ha) is only 32% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.

**Rules the plan does not keep yet:** distance from the pavement (1), building height (1), lamp (1), skip or dumpster (1). Areas and figures are under `check` in the plan file.
