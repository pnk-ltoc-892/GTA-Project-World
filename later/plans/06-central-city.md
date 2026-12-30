# 6. Central city, Farm belt and Bay peninsula

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#06-central-city` in a browser.

## At a glance

- **Roads and rails to build:** 171 km. **Blocks to fill:** 150. **Buildings:** 712, 79 of them essential. **Street objects and plants:** 4,513.
- **Checks:** 228 of 245 rules of the copied places kept; no hard faults (`check_plan.py 06-central-city`).
- **Tools to make first:** rail layer (21 km); tunnel entrances and insides (31 of 40 or longer); joins on original ground; zone layer (74); site copier (5).

**Effort:** large. **Round 9** (Later: the owner removed it on 2026-12-30, see later/README.md). Can be prepared side by side with the other regions of the same round. Neighbours: 09a-west-city, 09b-northern-towns, 10-redland-and-leftovers, 11-anywhere-city; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Central city | an even mix of Los Santos, Las Venturas, San Fierro and Carcer City, one city to a district | Los Santos 1, Las Venturas 1, San Fierro 1, Carcer City 1 | los-santos/Downtown, los-santos/Commerce, san-fierro/SFDWT, carcer-city/DWN, carcer-city/CNT, las-venturas/ROCE, los-santos/Market, las-venturas/LOT, las-venturas/STAR, carcer-city/DNT, san-fierro/OCEAF, los-santos/Jefferson, las-venturas/REDW, las-venturas/PILL, las-venturas/OVS, los-santos/Temple, carcer-city/CAP, las-venturas/VAIR | your rule |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Los Santos 36%, Carcer City 24%, Las Venturas 24%, San Fierro 16% of the ground.

## Changes to the map

- One city to a district, so the four styles never mix in one street.
- 4 blocks outside the city stay land.
- 1 drawn interchange become compact: 1 fork.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-XXPTX | 5172, 10069 | 184 | fork on the level with two slip lanes, about 100 across |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 22.9 | 0.0 | 100% |
| Ramps | 0.2 | 0.0 | 100% |
| Runways | 1.9 | 0.0 | 100% |
| City streets | 44.8 | 6.3 | 88% |
| Country roads | 50.0 | 12.0 | 81% |
| Off-road tracks | 24.4 | 13.5 | 64% |
| Railways | 22.9 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| Country roads | 45.3 | 22 | `wb_rd1`, `road_yellowline256hv` |
| City streets | 41.1 | 10 | `snpedtest1`, `upt_road` |
| Highways | 40.0 | 21 | `pr_hiwayrd2`, `cos_hiwaymid_256` |
| Railways | 20.8 | 7 | choose from the surface catalogue |
| Off-road tracks | 20.5 | 8 | `dirttracksgrass256`, `sw_dirttrack` |
| Airport runways | 3.1 | 40 | choose from the surface catalogue |
| Ramps | 0.3 | 13 | `pr_hiwayrd2`, `pr_hiwayrd2a` |

**Bridges and tunnels:** 157 and 31. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 1471 | rail RL-0ZBXP | 6466, 8994 | TN-6G523 | 1350 | SA countryside (-1894, -1230) |
| bridge | 565 | road OR-24990 | 6269, 7204 | BR-DW53P | 408 | Redland 04 (6310, 3761) |
| bridge | 480 | track TR-QPF1D | 6430, 6333 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 450 | rail RL-HVM0C | 9015, 9053 | BR-9RFRJ | 348 | Carcer City (9505, 9093) |
| bridge | 434 | track TR-VJYK2 | 6606, 6257 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 382 | track TR-WMTG9 | 5840, 6804 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 356 | rail RL-HVM0C | 8622, 8225 | BR-9RFRJ | 348 | Carcer City (9505, 9093) |
| bridge | 309 | rail RL-PRAVV | 4352, 11067 | BR-9RFRJ | 348 | Carcer City (9505, 9093) |
| bridge | 300 | track TR-P1APQ | 5502, 7462 | BR-ZAE2B | 372 | Redland 07 (13010, 3353) |
| bridge | 291 | highway HW-B5EEY | 5994, 8603 | BR-Q4Y9D | 325 | Redland 05 (6679, 4154) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 5172, 10069 | 7 pieces, 2 curved ramps, about 184 across, 0% built | JX-ZREFX: 7 pieces, 3 curved ramps, about 185 across, 96% built | Redland 06 (12007, -1863) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Place | Kind | Blocks | ha | Buildings | Mostly copies |
|---|---|---:|---:|---:|---|
| Central city | industrial | 29 | 43.8 | 101 | Carcer City: CAP, CPO, OLD |
| Central city | shops | 28 | 37.8 | 133 | Los Santos: Market |
| Central city | downtown | 50 | 69.9 | 160 | Los Santos: Commerce, Downtown |
| Central city | homes | 25 | 42.3 | 219 | San Fierro: OCEAF, DOH |
| Central city | apartments | 18 | 33.4 | 99 | Las Venturas: PILL, OVS, PRP |

**Essential buildings:** restaurant or fast food 16, grocery shop 8, clothes shop 7, bar or club 6, hotel or motel 5, barber or tattoo 4, car repair or spray shop 4, car park 4, police station 3, hospital or clinic 3, church 3, weapon shop 3, fuel station 2, bank 2, gym 2, fire station, school or college, town hall or court, power substation, museum, theatre or gallery, cinema, railway station.

## Street objects, plants and traffic

tree 1,119, lamp 1,040, palm 854, signal 318, wire pole 285, bush or hedge 264, skip or dumpster 228, rubbish 156, hydrant 102, bed or planter 38, bench or table 31, news stand 29, bus stop 28, road sign 14, billboard 7.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Los Santos | 13.7 | 32 | no, as in that city |
| Carcer City | 9.3 | 64 | yes, set the stop flag |
| San Fierro | 7.5 | 38 | no, as in that city |
| Las Venturas | 9.5 | 53 | no, as in that city |

Signals stand at 112 of 176 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | 4989, 8765 | drawn runway, 2,061 long | Los Santos (1790, -2440) | 48.2 | 537 | Las Venturas (1470, 1480); San Fierro (-1400, -290) |
| harbour | 7342, 8869 | longest water front, drawn paved | Los Santos (2480, -2400) | 51.5 | 686 | San Fierro (-1700, 0); Carcer City (10146, 9417) |
| station | 6797, 10263 | a city with a railway | Los Santos (1750, -1910) | 4.7 | 125 | Las Venturas (1435, 2640); Las Venturas (2855, 1290) |
| stadium | 6119, 10807 | cities of this size have one | Los Santos (2700, -1760) | 13.7 | 272 | Las Venturas (1097, 1600); Las Venturas (1354, 2160) |
| farm | 4834, 10290 | your notes: Farm belt is farmland | Upstate Liberty (14559, 9693) | 35.7 | 1075 | SA countryside (-81, 60); SA countryside (-1435, -1526) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 53 | 126.8 |
| car park | 6 | 3.3 |
| park | 5 | 5.0 |
| green land with trees | 3 | 3.9 |
| square | 3 | 1.2 |
| paved yard | 2 | 1.8 |
| stadium | 1 | 5.6 |
| harbour | 1 | 4.3 |

## Who walks and drives here

74 zones to add; 99% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| busy entertainment | Las Venturas | 6 | LOT, OVS, STAR1 |
| rich homes | Las Venturas | 5 | PRP1, PRP2, PRP3 |
| business | Los Santos | 4 | LDT1B, LDT1C, LDT3 |
| industry | Carcer City | 3 | usual for such blocks |
| posh shopping | Los Santos | 3 | MKT1, MKT2, MKT3 |
| average homes | San Fierro | 3 | OCEAF2, DOH1, DOH2 |
| industry | Los Santos | 3 | LDOC1A, LDOC1B, LDOC2 |
| business | Carcer City | 3 | usual for such blocks |
| business | Las Venturas | 2 | REDE1, REDE2 |
| average homes | Las Venturas | 2 | REDW1, REDW2 |
| average homes | Los Santos | 2 | EBE1, EBE2A, EBE2B |
| entertainment | Los Santos | 2 | SUN1, SUN3A, SUN3B |
| business | San Fierro | 1 | FINA, SFDWT1, SFDWT2 |

**Signs, roof parts and night lights:** 90 of the planned buildings carry parts of their own, 199 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

53 ends meet standing roads and 25 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 09b-northern-towns (17), 10-redland-and-leftovers (7), 11-anywhere-city (1), 09a-west-city (1).

## Settle before building

**Lines too steep between two fixed ends: 10**

- At 5176, 10792: RL-PRAVV: rail climbs 6.6% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5970, 9202: CR-P661C: street climbs 22.7% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6260, 7026: OR-24990: road climbs 19.1% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5923, 6576: TR-K0776: track climbs 26.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5859, 6769: TR-WMTG9: track climbs 22.8% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5984, 6610: TR-Q6G52: track climbs 23.3% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6007, 6553: TR-GE7GG: track climbs 22.7% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6154, 6696: TR-WKP21: track climbs 23.1% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 6430, 6333: TR-QPF1D: track climbs 29.9% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.
- At 5742, 6910: OR-NZP79: road climbs 12.2% between two fixed ends. Lengthen it with a bend, or move its join, before cutting the road.

**Crossings and empty blocks: 33**

- At 5452, 10747: highway passes over road. Deck at least 7.5 above; no junction here.
- At 6296, 9845: highway passes over street. Deck at least 7.5 above; no junction here.
- At 6380, 8552: highway passes over street. Deck at least 7.5 above; no junction here.
- At 6315, 9845: highway passes over street. Deck at least 7.5 above; no junction here.
- At 6604, 9991: highway passes over street. Deck at least 7.5 above; no junction here.
- At 6866, 8603: highway passes over street. Deck at least 7.5 above; no junction here.
- At 6646, 11173: highway passes over street. Deck at least 7.5 above; no junction here.
- At 6812, 10089: street passes over highway. Deck at least 7.5 above; no junction here.
- At 6812, 10069: street passes over highway. Deck at least 7.5 above; no junction here.
- At 6987, 10069: street passes over highway. Deck at least 7.5 above; no junction here.
- At 6987, 10091: street passes over highway. Deck at least 7.5 above; no junction here.
- At 7130, 8745: street passes over highway. Deck at least 7.5 above; no junction here.
- At 5569, 10589: block B554_1061 (1.4 ha) is only 0% built; originals of its kind and size have 7% to 72%. Add a second row, a car park or a square, or make it a park.
- At 5746, 9889: block B574_989 (0.6 ha) is only 35% built; originals of its kind and size have 36% to 94%. Add a second row, a car park or a square, or make it a park.
- and 19 more in the plan file

**Rules the plan does not keep yet:** straight row of fronts (7), building height (5), building width (3), gap between neighbours (1), same building within 100 (1). Areas and figures are under `check` in the plan file.
