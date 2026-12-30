# 8. Right city, its suburb and the airport

Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.
Map with every line, building and object: open `data/region-plans/index.html#08b-right-city` in a browser.

## At a glance

- **Roads and rails to build:** 75 km. **Blocks to fill:** 91. **Buildings:** 357, 30 of them essential. **Street objects and plants:** 2,382.
- **Checks:** 96 of 101 rules of the copied places kept; no hard faults (`check_plan.py 08b-right-city`).
- **Tools to make first:** rail layer (5 km); tunnel entrances and insides (5 of 40 or longer); joins on original ground; zone layer (36); site copier (4).

**Effort:** medium. **Round 3**. Can be prepared side by side with the other regions of the same round. Neighbours: 02-half-built-city, 05-jackalope-city, 08a-left-city, 08c-southern-towns, 10-redland-and-leftovers; the heights where they meet are fixed already.

## What it resembles

| Place | Resembles | Copies from | Districts used first | Chosen by |
|---|---|---|---|---|
| Right city and suburb (south) | northern Los Santos (Vinewood, Mulholland, Richman, Temple) and its edge towards Red County, with some San Fierro | Los Santos 2, San Fierro 1 | los-santos/Commerce, san-fierro/FINA, los-santos/Rodeo, los-santos/Market, los-santos/Mulholland, san-fierro/PARA, los-santos/Richman, los-santos/Las Colinas, los-santos/Glen Park, los-santos/Los Flores, san-fierro/OCEAF, los-santos/Temple, san-fierro/HASH, los-santos/Vinewood | your rule |

The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: Los Santos 86%, San Fierro 14% of the ground.

## Changes to the map

- The two stars (493 and 387 wide) become crossings with four close ramps; the freed ground becomes farmland and city edge.
- 9 blocks outside the city stay land.
- 2 drawn interchanges become compact: 2 diamond.
- The two drawn lines of each highway become one highway with a middle strip.

| Interchange | At | Drawn, across | Becomes |
|---|---|---:|---|
| JX-0MWX0 | 8016, -3201 | 493 | crossing with four close ramps, about 50 by 280 |
| JX-JZJZG | 8720, -2851 | 387 | crossing with four close ramps, about 50 by 280 |

## Roads kept and left out

| Type | km built | km left out | Kept |
|---|---:|---:|---:|
| Highways | 6.5 | 0.0 | 100% |
| Ramps | 2.9 | 0.0 | 100% |
| Runways | 0.8 | 0.0 | 100% |
| City streets | 26.7 | 1.4 | 95% |
| Country roads | 16.3 | 2.2 | 88% |
| Off-road tracks | 9.1 | 4.0 | 69% |
| Railways | 4.5 | 0.0 | 100% |

The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.

## Objects

Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.

## Roads and rails

| Type | km left | Usual width | Main surfaces |
|---|---:|---:|---|
| City streets | 26.7 | 10 | `snpedtest1`, `sf_road5` |
| Country roads | 15.9 | 20 | `road_yellowline256hv` |
| Highways | 13.1 | 21 | `road_no_yellowline256hv`, `hiwaymidlle_256` |
| Off-road tracks | 8.2 | 8 | choose from the surface catalogue |
| Ramps | 5.3 | 15 | `road_no_yellowline256hv` |
| Railways | 4.5 | 7 | choose from the surface catalogue |
| Airport runways | 1.5 | 40 | choose from the surface catalogue |

**Bridges and tunnels:** 24 and 5. The longest, each with the original part to try first:

| Kind | Length | On | At | Original part | Its length | Where it stands |
|---|---:|---|---|---|---:|---|
| tunnel | 254 | rail RL-WG20M | 7837, -2738 | TN-KXCF9 | 252 | SA countryside (-855, -1418) |
| bridge | 170 | rail RL-P26FE | 9278, -4286 | BR-8FDYM | 192 | SA countryside (-1041, 921) |
| bridge | 168 | road OR-S2G99 | 9317, -3144 | BR-XA0ZR | 175 | Vice City (13864, -6318) |
| bridge | 143 | rail RL-69XKY | 8650, -4160 | BR-8TA66 | 144 | San Fierro (-1444, 638) |
| bridge | 121 | road OR-Z8XDY | 9340, -3977 | BR-NDRXE | 125 | Redland 06 (12756, -3723) |
| bridge | 111 | track TR-DNEW3 | 9304, -2934 | BR-2SWTJ | 108 | Redland 07 (9901, 1300) |
| tunnel | 102 | track TR-6E5W1 | 6461, -4302 | TN-6AP71 | 96 | Redland 05 (5932, 7009) |
| tunnel | 97 | rail RL-QQFMK | 6327, -2806 | TN-00K32 | 100 | Liberty City (14551, 8035) |
| bridge | 86 | street CR-KVG6S | 8167, -3386 | BR-FX6BX | 84 | Cottonmouth (11354, -5371) |
| tunnel | 64 | rail RL-YFDD6 | 8415, -3748 | TN-00K32 | 100 | Liberty City (14551, 8035) |

**Interchanges:**

| At | Drawn as | Nearest original in size | Where it stands |
|---|---|---|---|
| 8016, -3201 | 37 pieces, 11 curved ramps, about 493 across, 0% built | JX-AS172: 42 pieces, 14 curved ramps, about 574 across, 100% built | Rose City (-1979, 6741) |
| 8720, -2851 | 26 pieces, 2 curved ramps, about 387 across, 0% built | JX-8N2N8: 23 pieces, 6 curved ramps, about 298 across, 100% built | Carcer City (9527, 9566) |

## Neighbourhoods

Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.

| Area | Copies | Blocks | ha | Buildings | Pavement | Yard style |
|---|---|---:|---:|---:|---|---|
| Right city and suburb (south) industrial 1 | Los Santos: Ocean Docks, Vinewood, Willowfield | 6 | 5.2 | 28 | `sjmhoodlawn41` | `los-santos/industrial` |
| Right city and suburb (south) homes 2 | San Fierro: OCEAF, DOH | 8 | 7.6 | 108 | `sf_pave6` | `san-fierro/OCEAF` |
| Right city and suburb (south) shops 3 | Los Santos: Market | 9 | 4.2 | 19 | `dockpave_256` | `Market` |
| Right city and suburb (south) apartments 4 | Los Santos: Temple, Playa del Seville, East Beach | 5 | 2.4 | 14 | `sidewalk4_lae` | `los-santos/apartments` |
| Right city and suburb (south) downtown 5 | Los Santos: Commerce | 19 | 12.7 | 43 | `sidelatino1_lae` | `los-santos/downtown` |
| Right city and suburb (south) industrial 6 | Los Santos: Vinewood, Ocean Docks | 3 | 1.2 | 3 | `sidelatino1_lae` | `los-santos/industrial` |
| Right city and suburb (south) homes 7 | Los Santos: Las Colinas | 3 | 2.9 | 33 | `sjmhoodlawn41` | `los-santos/Las Colinas` |
| Right city and suburb (south) shops 8 | Los Santos: Rodeo, Market | 11 | 4.7 | 17 | `dockpave_256` | `Market` |
| Right city and suburb (south) downtown 9 | Los Santos: Commerce | 10 | 4.9 | 14 | `sidelatino1_lae` | `los-santos/downtown` |
| Right city and suburb (south) industrial 10 | Los Santos: Ocean Docks, Vinewood, Willowfield | 4 | 3.5 | 5 | `sjmhoodlawn41` | `los-santos/industrial` |
| Right city and suburb (south) homes 11 | San Fierro: OCEAF | 2 | 0.9 | 8 | `sf_pave6` | `san-fierro/OCEAF` |
| Right city and suburb (south) apartments 12 | Los Santos: Temple, Playa del Seville, East Beach | 10 | 8.3 | 57 | `dockpave_256` | `los-santos/Marina` |
| Right city and suburb (south) homes 13 | Los Santos: Las Colinas | 1 | 0.6 | 8 | `sjmhoodlawn41` | `los-santos/Las Colinas` |

**Essential buildings:** restaurant or fast food 4, church 2, fuel station 2, grocery shop 2, bar or club 2, clothes shop 2, police station, fire station, hospital or clinic, school or college, town hall or court, bank, weapon shop, barber or tattoo, gym, hotel or motel, car repair or spray shop, car park, power substation, museum, theatre or gallery, cinema, railway station.

## Street objects, plants and traffic

tree 831, lamp 622, wire pole 207, palm 189, signal 186, skip or dumpster 95, bush or hedge 88, news stand 59, rubbish 29, bed or planter 26, bench or table 13, billboard 12, road sign 10, phone 5, hydrant 4, fir or pine 3, post box 3.

| Copied city | New streets, km | Parked cars | Cars wait at signals |
|---|---:|---:|---|
| Los Santos | 19.5 | 44 | no, as in that city |
| San Fierro | 3.1 | 16 | no, as in that city |

Signals stand at 90 of 140 new junctions.

## Special places

Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.

| Place | At | Why | Copy | Size, ha | Pieces | Or |
|---|---|---|---|---:|---:|---|
| airport | 7269, -2781 | drawn runway, 1,535 long | Los Santos (1790, -2440) | 48.2 | 537 | San Fierro (-1400, -290); Vice City (13840, -8450) |
| station | 7467, -3826 | a city with a railway | Los Santos (1750, -1910) | 4.7 | 125 | San Fierro (-1965, 138); Liberty City (15007, 7622) |
| stadium | 7857, -2750 | cities of this size have one | Los Santos (2700, -1760) | 13.7 | 272 | San Fierro (-2120, -440); Carcer City (10268, 10373) |
| farm | 7759, -3860 | your notes: the city sits among farmland | Upstate Liberty (14559, 9693) | 35.7 | 1075 | SA countryside (-81, 60); SA countryside (-1435, -1526) |

## Blocks without buildings

| Kind | Blocks | ha |
|---|---:|---:|
| open grass or soil | 36 | 63.9 |
| car park | 4 | 2.3 |
| park | 3 | 3.9 |
| green land with trees | 2 | 3.7 |
| square | 2 | 2.1 |
| stadium | 1 | 5.1 |

## Who walks and drives here

36 zones to add; 99% of the blocks then lie in a zone of their own kind.

| Kind of zone | People and cars of | Areas | Kind taken from |
|---|---|---:|---|
| industry | Los Santos | 3 | LDOC1A, LDOC1B, LDOC2 |
| average homes | San Fierro | 2 | OCEAF2, DOH1, DOH2 |
| posh shopping | Los Santos | 2 | MKT1, MKT2, MKT3 |
| shopping | Los Santos | 2 | COM1A, COM1B, COM2 |
| poor homes | Los Santos | 2 | CHC1A, CHC1B, CHC2A |
| entertainment | Los Santos | 1 | SUN1, SUN3A, SUN3B |
| average homes | Los Santos | 1 | EBE1, EBE2A, EBE2B |

**Signs, roof parts and night lights:** 31 of the planned buildings carry parts of their own, 59 in all. They are listed under `building_parts` in the draft.

## Joins with other regions

2 ends meet standing roads and 39 meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet.
Shared with: 05-jackalope-city (18), 08c-southern-towns (9), 08a-left-city (8), 10-redland-and-leftovers (3), 02-half-built-city (1).

## Settle before building

**Crossings and empty blocks: 4**

- At 8690, -3769: highway passes over street. Deck at least 7.5 above; no junction here.
- At 8259, -3030: block B825_-303 (0.9 ha) is only 24% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 8387, -3120: block B836_-314 (0.6 ha) is only 16% built; originals of its kind and size have 30% to 95%. Add a second row, a car park or a square, or make it a park.
- At 7857, -2750: the stadium of Los Santos covers 13.7 ha, its block here has 5.1. Copy its middle only, or give it the next block too.

**Rules the plan does not keep yet:** building height (2), straight row of fronts (1), gap between neighbours (1), building width (1). Areas and figures are under `check` in the plan file.
