# Regions kept for later

The owner removed these regions on 2026-12-30 to finish a smaller world first. **Only the area was cut, not what the world needs.** All rules hold for them as for every other region, and nothing of them was deleted: the terrain and everything built there stays in the game.

Made by `later/tools/later.py write` from the region plans. The regions and their numbers are those of the map viewer.

## Rules that hold here too

Read them when a region comes back: [direction.md](../docs/rules/direction.md), [city-rules.md](../docs/rules/city-rules.md), [build-procedure.md](../docs/guides/build-procedure.md), [LEARNINGS.md](../docs/LEARNINGS.md). In short:

- Highways connected; joints, bends and compact interchanges copied from real ones; stripes along the road; trucks fit below every bridge.
- No plants or objects on or close to highways, bridges and intersections (`config/object_rules.json`).
- Houses by neighbourhood, facing their road, with mixed ground around them, and no gaps at plot edges.
- Complete cities: parks, malls, parking, fuel, food, activity areas in proportion to their size.
- Countryside: fuel, grocery, food, beach stops and farms every few road segments, first at the borders of finished regions.
- Traffic and walkers everywhere. Bullworth gets no road link; the islands west of West city are off-road only.

## Bring a region back

1. Mark it as Retain in the map viewer.
2. `later/tools/later.py back <plan>` for the plans 06, 09a and 09b. Plan 07 is still in place, because Basin town is kept and belongs to it.
3. The sea lies between it and the rest: plan a bridge, or move the channel (`EDGE` in `tools/pe_map_regions.py`, `tools/pe_sea_border.py`).
4. Take its highways out of `LEFT` in `tools/pe_layout_trim.py`, and the region out of `NORTH` or `QUIET` in `tools/pe_map_regions.py`.
5. Give it a round (`wave`) in `config/region_plans.json`, then run `pe_map_build.py` and go on with [build-procedure.md](../docs/guides/build-procedure.md).

## At a glance

| Region | Highways and ramps, km | Streets and roads, km | Tracks, km | Rails, km | Buildings to build | Stands already |
|---|---|---|---|---|---|---|
| 1. North-east tip | 0 | 19.3 | 8.8 | 0 | 8 | 1.6 km of roads, 0 buildings |
| 2. West city and islands | 6.1 | 39.9 | 3.7 | 0.5 | 285 | 0.3 km of roads, 0 buildings |
| 3. Green hills | 3.3 | 14.8 | 8.0 | 4.5 | 0 | 0.0 km of roads, 0 buildings |
| 4. Northern snowfield | 3.1 | 20.9 | 9.3 | 4.5 | 81 | 0.0 km of roads, 0 buildings |
| 5. Cape town and Central city's north | 8.7 | 39.0 | 9.2 | 1.7 | 288 | 0.6 km of roads, 1 buildings |
| 9. Bullworth and the hills beside it | 4.4 | 10.9 | 5.7 | 0.7 | 3 | 6.9 km of roads, 87 buildings |
| 10. North-east port | 2.2 | 15.8 | 3.6 | 1.6 | 24 | 29.7 km of roads, 30 buildings |
| 14. Central city's south and centre | 6.8 | 43.2 | 4.2 | 7.4 | 420 | 23.6 km of roads, 21 buildings |
| 15. Bay peninsula | 5.8 | 16.6 | 5.4 | 5.1 | 4 | 1.7 km of roads, 0 buildings |

Highways drawn as two lines count twice.

## 1. North-east tip

Forest and grassland, 3.5 km² of land, middle at 17025, 13628. Plans: [07-basin-port-shore](../docs/state/region-plans/07-basin-port-shore.md).

- **North-east port** resembles the San Fierro port: Easter Basin docks and Doherty, with the ships' basin copied as one piece.
- **Blocks:** 6. **Buildings:** 8: apartments 3, shop 3, garage or fuel 2.
- **Services:** car repair or spray shop.
- **Special places:** airport at 17109, 12940.
- **Bridges:** 11, 0.4 km. **Tunnels:** 0, 0.0 km, before the layout rules shorten them.

## 2. West city and islands

Forest and grassland, 6.4 km² of land, middle at -2387, 10983. Plans: [09a-west-city](plans/09a-west-city.md).

- **West city** resembles San Fierro on the hills, Liberty City's Portland along the flat harbour.
- **Blocks:** 58. **Buildings:** 285: house 72, shop 63, apartments 53, high-rise 31, garage or fuel 21, office 14, mid-height building 13, public 7, hotel 5, industrial 4, large low building, low building.
- **Services:** restaurant or fast food 7, grocery shop 3, bar or club 3, clothes shop 3, church 2, fuel station 2, barber or tattoo 2, hotel or motel 2, car park 2, police station, fire station, hospital or clinic, school or college, town hall or court, bank, weapon shop, gym, car repair or spray shop, power substation, museum, theatre or gallery, cinema, railway station, stadium or arena.
- **Special places:** airport at -1701, 9478; harbour at -2562, 11904; station at -2811, 11137; park at -2869, 12605; green land with trees at -2695, 12572; green land with trees at -2783, 12484; park at -3193, 12420; green land with trees at -2637, 12369; park at -2215, 12363; park at -2984, 12350; park at -2422, 12338; park at -2043, 12176; park at -2613, 12113; park at -2311, 12033; green land with trees at -3203, 11832; green land with trees at -2785, 11818; green land with trees at -2506, 11504; green land with trees at -2619, 10094.
- **Interchanges, to be made compact:** -2835, 10567: 4 pieces, 2 curved ramps, about 180 across, 0% built.
- **Bridges:** 30, 1.6 km. **Tunnels:** 1, 0.4 km, before the layout rules shorten them.
- **Solve first:** 16 places, for example -3062, 11671: highway passes over road (deck at least 7.5 above; no junction here); -3060, 11769: highway passes over street (deck at least 7.5 above; no junction here); -3063, 11868: highway passes over street (deck at least 7.5 above; no junction here); -3036, 11868: highway passes over street (deck at least 7.5 above; no junction here). All are in the plan.

## 3. Green hills

Forest and grassland, 7.4 km² of land, middle at -119, 11445. Plans: [09a-west-city](plans/09a-west-city.md), [09b-northern-towns](plans/09b-northern-towns.md).

- **Special places:** farm at 45, 11112.
- **Bridges:** 13, 1.6 km. **Tunnels:** 5, 0.6 km, before the layout rules shorten them.

## 4. Northern snowfield

Snow, 9.1 km² of land, middle at 3214, 11431. Plans: [09b-northern-towns](plans/09b-northern-towns.md).

- **Highway town** resembles the desert towns around Las Venturas (Fort Carson, El Quebrados, Las Barrancas, Las Payasadas) set in snow.
- **High town** resembles the desert towns around Las Venturas (Fort Carson, El Quebrados, Las Barrancas, Las Payasadas) set in snow.
- **Blocks:** 10. **Buildings:** 81: house 56, shop 11, garage or fuel 8, small building 2, office, low building, mid-height building, hotel.
- **Services:** church 2, fuel station 2, grocery shop 2, restaurant or fast food 2.
- **Bridges:** 21, 1.5 km. **Tunnels:** 3, 0.3 km, before the layout rules shorten them.
- **Solve first:** 2 places, for example 2269, 12042: highway passes over street (deck at least 7.5 above; no junction here); 2267, 12026: highway passes over street (deck at least 7.5 above; no junction here). All are in the plan.

## 5. Cape town and Central city's north

Forest and grassland, 7.9 km² of land, middle at 7220, 11764. Plans: [06-central-city](plans/06-central-city.md), [09b-northern-towns](plans/09b-northern-towns.md).

- **Central city** resembles an even mix of Los Santos, Las Venturas, San Fierro and Carcer City, one city to a district.
- **Cape town** resembles a San Andreas seaside town: Palomino Creek, Blueberry and Angel Pine.
- **Blocks:** 66. **Buildings:** 290: shop 79, office 56, house 49, high-rise 29, industrial 27, apartments 19, mid-height building 14, low building 5, public 4, garage or fuel 4, hotel 2, small building, large low building.
- **Services:** restaurant or fast food 9, grocery shop 6, clothes shop 4, fuel station 3, bar or club 3, hotel or motel 3, hospital or clinic 2, car park 2, police station, fire station, bank, weapon shop, barber or tattoo, power substation, museum, theatre or gallery, railway station, church.
- **Special places:** station at 6797, 10263; stadium at 6119, 10807; green land with trees at 6770, 11277; park at 6838, 11189; park at 6246, 11129; park at 6652, 11043; car park at 5832, 10510; car park at 7525, 10486; car park at 6076, 10412; green land with trees at 7248, 10350.
- **Bridges:** 29, 2.3 km. **Tunnels:** 2, 0.3 km, before the layout rules shorten them.
- **Solve first:** 8 places, for example 5176, 10792: RL-PRAVV: rail climbs 6.6% between two fixed ends (lengthen it with a bend, or move its join, before cutting the road); 5452, 10747: highway passes over road (deck at least 7.5 above; no junction here); 6646, 11173: highway passes over street (deck at least 7.5 above; no junction here); 5569, 10589: block B554_1061 (1.4 ha) is only 0% built; originals of its kind and size have 7% to 72% (add a second row, a car park or a square, or make it a park). All are in the plan.

## 9. Bullworth and the hills beside it

Forest and grassland, 5.4 km² of land, middle at 13405, 11763. Plans: [07-basin-port-shore](../docs/state/region-plans/07-basin-port-shore.md), [06-central-city](plans/06-central-city.md).

- **Interchanges, to be made compact:** 14453, 11295: 11 pieces, 2 curved ramps, about 180 across, 0% built.
- **Bridges:** 15, 1.5 km. **Tunnels:** 1, 0.1 km, before the layout rules shorten them.
- **Solve first:** 1 places, for example 11720, 10741: HW-T4VM1: highway climbs 10.6% between two fixed ends (lengthen it with a bend, or move its join, before cutting the road). All are in the plan.

## 10. North-east port

Forest and grassland, 5.1 km² of land, middle at 16325, 11697. Plans: [07-basin-port-shore](../docs/state/region-plans/07-basin-port-shore.md).

- **North-east port** resembles the San Fierro port: Easter Basin docks and Doherty, with the ships' basin copied as one piece.
- **Blocks:** 13. **Buildings:** 32: shop 9, garage or fuel 5, mid-height building 4, apartments 4, public 3, high-rise 3, house 3, low building.
- **Services:** restaurant or fast food 2, police station, fire station, fuel station, school or college, bank, bar or club, weapon shop, clothes shop, barber or tattoo.
- **Special places:** harbour at 17943, 11752; green land with trees at 16301, 12857; green land with trees at 16391, 12783; green land with trees at 16414, 12652; green land with trees at 16469, 12504; park at 15967, 12316; park at 15830, 12303; park at 15793, 12266; park at 15701, 12197; park at 15857, 12174; park at 15729, 12051; park at 15723, 11971; park at 15732, 11912; park at 15742, 11863; park at 15908, 11838; green land with trees at 15953, 11766; green land with trees at 17170, 11600; green land with trees at 17066, 11584; green land with trees at 16955, 11549; green land with trees at 17201, 11486.
- **Interchanges, to be made compact:** 15776, 12169: 8 pieces, 4 curved ramps, about 180 across, 71% built.
- **Bridges:** 51, 3.2 km. **Tunnels:** 4, 0.7 km, before the layout rules shorten them.
- **Solve first:** 5 places, for example 16654, 10806: HW-Y6TMN: highway climbs 25.7% between two fixed ends (lengthen it with a bend, or move its join, before cutting the road); 15915, 12051: block B1589_1207 (2.0 ha) is only 15% built; originals of its kind and size have 23% to 88% (add a second row, a car park or a square, or make it a park); 15941, 11891: block B1593_1188 (0.7 ha) is only 19% built; originals of its kind and size have 30% to 95% (add a second row, a car park or a square, or make it a park); 16360, 12561: block B1636_1256 (0.9 ha) is only 28% built; originals of its kind and size have 36% to 94% (add a second row, a car park or a square, or make it a park). All are in the plan.

## 14. Central city's south and centre

Forest and grassland, 7.5 km² of land, middle at 5318, 9410. Plans: [06-central-city](plans/06-central-city.md).

- **Central city** resembles an even mix of Los Santos, Las Venturas, San Fierro and Carcer City, one city to a district.
- **Blocks:** 87. **Buildings:** 432: house 219, shop 68, industrial 43, apartments 28, office 18, high-rise 10, mid-height building 9, low building 9, garage or fuel 8, public 7, hotel 5, large low building 5, small building 3.
- **Services:** restaurant or fast food 8, car repair or spray shop 4, church 3, grocery shop 3, bar or club 3, clothes shop 3, barber or tattoo 3, police station 2, weapon shop 2, gym 2, car park 2, hospital or clinic, school or college, town hall or court, bank, hotel or motel, cinema.
- **Special places:** airport at 4989, 8765; harbour at 7342, 8869; farm at 4834, 10290; square at 5744, 10117; car park at 7094, 9902; square at 6869, 9604; green land with trees at 7016, 9604; car park at 6836, 9439; square at 6836, 9297; car park at 6361, 9293; park at 5682, 9174; park at 6869, 9059.
- **Interchanges, to be made compact:** 5172, 10069: 7 pieces, 2 curved ramps, about 184 across, 0% built.
- **Bridges:** 55, 3.9 km. **Tunnels:** 4, 1.6 km, before the layout rules shorten them.
- **Solve first:** 26 places, for example 5970, 9202: CR-P661C: street climbs 22.7% between two fixed ends (lengthen it with a bend, or move its join, before cutting the road); 6296, 9845: highway passes over street (deck at least 7.5 above; no junction here); 6380, 8552: highway passes over street (deck at least 7.5 above; no junction here); 6315, 9845: highway passes over street (deck at least 7.5 above; no junction here). All are in the plan.

## 15. Bay peninsula

Forest and grassland, 5.3 km² of land, middle at 7617, 7607. Plans: [06-central-city](plans/06-central-city.md), [07-basin-port-shore](../docs/state/region-plans/07-basin-port-shore.md).

- **Central city** resembles an even mix of Los Santos, Las Venturas, San Fierro and Carcer City, one city to a district.
- **Blocks:** 1. **Buildings:** 2: apartments, house.
- **Services:** hotel or motel.
- **Bridges:** 24, 2.2 km. **Tunnels:** 6, 0.6 km, before the layout rules shorten them.
- **Solve first:** 1 places, for example 6866, 8603: highway passes over street (deck at least 7.5 above; no junction here). All are in the plan.

## Open land on the kept side

The edge follows the rivers, so these regions stay in the kept world as open land. Half-built roads are finished there; the new lines and buildings of the plan wait here.

| Region | Planned lines, km | Blocks | Buildings | Special places |
|---|---|---|---|---|
| 8. Hills north of Upstate | road 13.3, highway 10.8, track 10.5, rail 4.1, ramp 2.2, street 0.6, runway 0.3 | 0 | 0 | airstrip at 15541, 9996 |
| 12. Runway mountain | road 10.9, track 8.0, highway 4.8, runway 1.1 | 0 | 0 | airstrip at 1740, 9354 |
| 13. Farm belt south of the river | road 8.3, rail 3.3, track 2.4, street 0.9 | 0 | 0 | none |

## Where the roads go on

Planned lines of the kept world that were cut back or left out because they lead into a removed region or to open land. Paved ones and rails; tracks are in `analysis/latest_map/trim.json`.

| Line | Type | Region | From | To |
|---|---|---|---|---|
| 06-central-city/hw25 | highway | 24 | 8595, 7875 | 9072, 8318 |
| 06-central-city/hw26 | highway | 24 | 9072, 8318 | 9080, 8249 |
| 07-basin-port-shore/hw12 | highway | 17 | 15458, 8760 | 16182, 9223 |
| 07-basin-port-shore/hw18 | highway | 7 | 11179, 11148 | 11742, 10592 |
| 07-basin-port-shore/hw4 | highway | 16 | 12033, 9316 | 11902, 8762 |
| 09a-west-city/hw1 | highway | 11 | -2934, 8685 | -2346, 9052 |
| 09a-west-city/hw2 | highway | 11 | -851, 8891 | -915, 9229 |
| 09b-northern-towns/hw1 | highway | 11 | -852, 8756 | -546, 8643 |
| 09b-northern-towns/hw33 | highway | 11 | -953, 8893 | -685, 8690 |
| 09b-northern-towns/hw36 | highway | 11 | -796, 8827 | -853, 8804 |
| RW-3GHC6 | runway | 21 | 2204, 5210 | 2206, 5241 |
| RW-4X5E0 | runway | 21 | 2206, 5241 | 2354, 5241 |
| RW-G0ZA6 | runway | 23 | 7032, 4917 | 7108, 4841 |
| RW-H9GBG | runway | 21 | 2354, 5241 | 2354, 5210 |
| RW-K8DXF | runway | 21 | 2204, 5210 | 2271, 5208 |
| RW-R8VFV | runway | 21 | 2354, 5241 | 2356, 5286 |
| RW-VCJWD | runway | 21 | 2271, 5208 | 2354, 5210 |
| RW-ZWCES | runway | 30 | 7327, 4622 | 7390, 4562 |
| CR-4SZAH | street | 44 | 12587, -2710 | 12587, -2812 |
| CR-4WKC7 | street | 32 | 14236, 4305 | 14221, 4436 |
| CR-8WQPN | street | 32 | 13059, 2860 | 13066, 2918 |
| CR-C2RE8 | street | 32 | 14248, 4244 | 14236, 4305 |
| CR-EJCZN | street | 24 | 8946, 8173 | 9054, 8161 |
| CR-HH293 | street | 23 | 6198, 5384 | 6265, 5317 |
| CR-J3DQ0 | street | 44 | 12085, -2370 | 12126, -2429 |
| CR-N0WC5 | street | 21 | 1997, 5110 | 2028, 5144 |
| CR-PMSNN | street | 21 | 2354, 5032 | 2446, 5032 |
| CR-TSN9B | street | 45 | 3517, -4276 | 3663, -4313 |
| OR-18A7G | road | 17 | 15849, 8724 | 15927, 8674 |
| OR-2PVMC | road | 24 | 8943, 6462 | 8979, 6396 |
| OR-64PS7 | road | 12 | 452, 8205 | 729, 8640 |
| OR-7K1KP | road | 17 | 15704, 8681 | 15849, 8724 |
| OR-EN2J2 | road | 11 | -577, 8112 | -620, 8183 |
| OR-S4ZHT | road | 51 | 12034, -10585 | 12371, -10487 |
| OR-SQSY0 | road | 16 | 11979, 8849 | 11983, 8868 |
| OR-TZ59X | road | 50 | 7511, -8325 | 7806, -8405 |
| OR-WDPSX | road | 11 | -790, 9265 | -405, 9108 |
| OR-XSARR | road | 31 | 12097, 2497 | 12328, 2250 |
| OR-Y7SVF | road | 17 | 15616, 8798 | 15704, 8681 |
| OR-YKCCH | road | 7 | 10550, 11450 | 10540, 11147 |
| OR-Z8VVH | road | 30 | 7792, 5976 | 7788, 6075 |
| RL-0FGME | rail | 11 | -1007, 9112 | -938, 8554 |
| RL-124VG | rail | 30 | 8026, 3272 | 8078, 3276 |
| RL-2GPA6 | rail | 45, 41 | 5521, -3452 | 6329, -2899 |
| RL-2P5SK | rail | 50 | 7288, -6833 | 8360, -6237 |
| RL-3NR0D | rail | 50 | 7169, -6825 | 7288, -6833 |
| RL-71H5F | rail | 7 | 10511, 8644 | 10624, 8759 |
| RL-A1553 | rail | 11 | -938, 8554 | -1142, 8212 |
| RL-B0T8R | rail | 22 | 7243, 6050 | 7250, 5850 |
| RL-E8C50 | rail | 35 | 5913, 304 | 6190, 347 |
| RL-HFSXP | rail | 46 | 5464, -6796 | 6099, -6550 |
| RL-HVM0C | rail | 24, 6 | 8363, 8102 | 9224, 9532 |
| RL-PRAVV | rail | 22 | 5170, 7691 | 6449, 7099 |
| RL-QCJT1 | rail | 7 | 10624, 9028 | 10624, 8759 |
| RL-RZ301 | rail | 7 | 11081, 9284 | 11315, 9471 |
| RL-WBRHT | rail | 27, 28 | 2841, 1866 | 4067, 1250 |
| RL-YTPPN | rail | 46 | 4696, -5163 | 4754, -5163 |
| RL-Z5D53 | rail | 28, 29, 23, 30 | 3882, 1340 | 7472, 3361 |

## Tools only these regions need

None of them is needed for the kept world, so they are not made now. They belong into `later/tools/`.

| Tool | For | State |
|---|---|---|
| Hand decisions `by_hand/06`, `09a`, `09b` and `north-hw1.json` | Central city, West city, the northern towns | Made, in `later/tools/by_hand/` |
| Settings of their trial runs | The same three | Made, in `later/settings/`. West city's trial was solved up to installing |
| Path finder for highways: the gentlest line between two fixed ends | Upstate east shore and Bay peninsula. 22 of the shore's 45 highway pieces climb too steeply on the drawn line | To make |
| Tunnel entrances and insides of 40 and longer | Central city's plan, Bay peninsula | To make |
| Copier for a harbour with its ships' basin | North-east port, West city | To make |
| Snow setting around desert towns | High town and Highway town | To make |
| Halves of a large city: cut at y 9700 | Central city, 150 blocks | `tools/city-rules/split_region.py` does it |

## Notes from the earlier plan

- **High town, Highway town, Cape town:** a trial of roads and city has run through. 8 of 14 blocks are small and get joined.
- **North-east port:** two interchanges: 15776, 12169 is 71% built and only finished; 14453, 11295 is new and gets the compact form.
- **Central city:** the trial showed a downtown that is too low and too few lamps; see [its trial](plans/06-central-city-trial.md).
- **Upstate east shore:** the hardest place of the map. Tunnels stay only where the path finder finds no gentle line.
- **Airports:** one for Central city and one for West city (-1701, 9478), each copied whole from an original.
