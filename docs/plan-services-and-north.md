# Plan: services for finished towns (step 5) and the northern rest (step 6)

Made on 2026-12-31, on paper only: nothing here is built or installed. Asked for by the owner, so that both can start later without new planning. The owner gave the go-ahead the same day (last section). Order and hours of everything else: [remaining-plan.md](remaining-plan.md).

## How the two fit together

| | Step 5: services | Step 6: `10b-rest` |
|---|---|---|
| What | Buildings on free land in finished towns | Roads, bridges and tracks; no houses |
| Touches the other? | No: Right city and the Southern towns lie south of y -2400, the rest lies north of y 4200 | No |
| Can be prepared at the same time | Yes: plan, by-hand file, pictures | Yes: settings, by-hand file, pictures |
| Must wait for the other | `city`, `stage`, `install`: one heavy step at a time (a `city` run left only 1.5 GB of memory free on 2026-12-31) | the same |

- **Best use of the time:** while one waits for the owner's look, prepare the other. Install one at a time: 5a, 5b, then 6.
- **One long map run for all three** (`pe_map_build.py`, 24 minutes), after the last. `build_region.py <region> install --until "Real-map"` pauses each install before it.
- **NR49 in Basin town is not part of this:** the owner left it for the last pass (2026-12-31).

## Step 5: services

**5a Right city:** the 30 services below, then car parks, parks and squares on its open blocks, then stops along its highways and country roads.
**5b Southern towns:** the 12 services below, then stops and small farms along the country roads.

**None of the 42 services stands today.** Only 2 of their planned spots are still free, because houses were built there. For every other one there is a place of its size nearby.

### How to build it

1. **A layer of its own on top, not a new plan of the town.** Planning these towns again with today's tools would move many houses the owner has approved. The south was built this way: its own region (`10a-redland-south`) with buildings between finished ones. New parts: `08d-right-services` and `08e-southern-services`.
2. **Make the planner see our own houses** (read in the code on 2026-12-31): `Planner` in `pe_neighbourhood_plan.py` closes land under the original's things (`busy` from `pe_original_blocks.py`), but knows nothing of a town of ours that stands already. Needed: a setting such as `"on_top_of": "08b-right-city-city"` that closes the plots (`lots`) and objects of that `city.json` in all masks, with a test. The new part uses the finished town's roads (`"area": "08b-right-city"`) and brings none of its own. Then try it with one service and look at the picture before planning the rest.
3. **Hand over the list below** as `essential`, with the new places. Nothing that stands is taken away. A service that finds no place is left out and named.
4. **Every service needs** a front to a street, level ground, and its entrance reachable by car. Then its own yard (`pe_yard_mix.py`) and a parked car or two.
5. `city`, pictures, `stage`, `install --until "Real-map"`, a look in the game, records.

**Leave out for now:** the railway station (it comes with the railways), stadium, airport, farm and beach (NR27: no tool copies whole sites yet).

### Right city

| Service | Building | Size | Planned at | Today | Nearest place that looks free |
|---|---|---|---|---|---|
| police station | `lace_copstat` | 42x70 | 8110, -3072 | taken or too close to the street | 8050, -3142 (92 away) |
| fire station | `dwtn_builds23` | 41x52 | 7233, -3764 | taken or too close to the street | 7103, -3764 (130 away) |
| hospital or clinic | `nd_hospital` | 96x69 | 8262, -2796 | taken or too close to the street | 8272, -2646 (150 away) |
| church | `cmcathedral` | 53x35 | 7502, -3937 | taken or too close to the street | 7502, -4017 (80 away) |
| church | `cuntw_weechurch_` | 20x21 | 8573, -3201 | taken or too close to the street | 8573, -3251 (50 away) |
| fuel station | `rcgasstation` | 29x44 | 7570, -3969 | taken or too close to the street | 7570, -4019 (50 away) |
| fuel station | `laepetrol1a` | 45x28 | 8592, -3076 | taken or too close to the street | 8602, -2986 (91 away) |
| school or college | `rcunibuild1` | 96x63 | 8704, -3280 | taken or too close to the street | 8744, -3450 (175 away) |
| town hall or court | `ros_townhall` | 30x22 | 8555, -3542 | taken or too close to the street | 8655, -3572 (104 away) |
| bank | `bw_bus_29` | 29x22 | 7225, -3785 | taken or too close to the street | 7115, -3785 (110 away) |
| grocery shop | `liquorstore01_lae2` | 21x17 | 8235, -2563 | free | same |
| grocery shop | `liquorstore01_lae2` | 21x17 | 8228, -2986 | taken or too close to the street | 8218, -3026 (41 away) |
| restaurant or fast food | `cms_cluckin` | 23x26 | 8309, -3199 | taken or too close to the street | 8299, -3199 (10 away) |
| restaurant or fast food | `vgnboigashot23` | 51x54 | 8271, -2887 | taken or too close to the street | 8411, -2947 (152 away) |
| restaurant or fast food | `cluckinbell1_lae` | 39x24 | 8418, -2413 | free | same |
| restaurant or fast food | `vgndwntwnshop1` | 47x65 | 8548, -3124 | taken or too close to the street | 8408, -3114 (140 away) |
| bar or club | `des_studbldg` | 34x43 | 7511, -3846 | taken or too close to the street | 7451, -3706 (152 away) |
| bar or club | `haightshop_sfs02` | 22x23 | 8409, -3324 | taken or too close to the street | 8479, -3354 (76 away) |
| weapon shop | `rcammu` | 66x56 | 7668, -3902 | taken or too close to the street | 7778, -3952 (121 away) |
| clothes shop | `barberblock1_lae` | 45x25 | 7326, -3760 | taken or too close to the street | 7346, -3670 (92 away) |
| clothes shop | `barberblock1_lae` | 45x25 | 8540, -3339 | taken or too close to the street | 8690, -3449 (186 away) |
| barber or tattoo | `offvensp02_law` | 65x56 | 7345, -3969 | taken or too close to the street | 7345, -4029 (60 away) |
| gym | `tempobj_sfs02` | 33x47 | 8601, -3092 | taken or too close to the street | 8661, -3012 (100 away) |
| hotel or motel | `hotel_tenemant1` | 52x73 | 8338, -2749 | taken or too close to the street | 8388, -2719 (58 away) |
| car repair or spray shop | `laesprayshop` | 31x18 | 8729, -3332 | taken or too close to the street | 8719, -3362 (32 away) |
| car park | `venetiancpark03` | 51x51 | 7643, -3888 | taken or too close to the street | 7763, -3958 (139 away) |
| power substation | `lac_substation` | 29x22 | 7247, -3908 | taken or too close to the street | 7227, -4008 (102 away) |
| museum, theatre or gallery | `museum` | 80x88 | 7580, -3691 | taken or too close to the street | 7540, -3631 (72 away) |
| cinema | `manns01_lawn` | 61x31 | 7343, -3846 | taken or too close to the street | 7423, -3696 (170 away) |
| railway station | `vgseprtlstation1` | 41x80 | 7467, -3826 | taken or too close to the street | 7457, -3686 (140 away) |

### Southern towns

| Service | Building | Size | Planned at | Today | Nearest place that looks free |
|---|---|---|---|---|---|
| church | `cms_church` | 15x17 | 5537, -6551 | taken or too close to the street | 5487, -6551 (50 away) |
| fuel station | `rcgasstation` | 29x44 | 5511, -6444 | taken or too close to the street | 5541, -6394 (58 away) |
| grocery shop | `desn2_cn2blok1` | 22x81 | 5499, -6470 | taken or too close to the street | 5429, -6530 (92 away) |
| restaurant or fast food | `cms_cluckin` | 23x26 | 5584, -6518 | taken or too close to the street | 5594, -6508 (14 away) |
| church | `cms_church` | 15x17 | 7858, -8394 | taken or too close to the street | 7838, -8444 (54 away) |
| fuel station | `rcgasstation` | 29x44 | 7926, -8358 | taken or too close to the street | 7916, -8298 (61 away) |
| grocery shop | `cos_liquorshop` | 15x13 | 7845, -8415 | taken or too close to the street | 7825, -8435 (28 away) |
| restaurant or fast food | `cms_cluckin` | 23x26 | 7957, -8375 | taken or too close to the street | 7957, -8395 (20 away) |
| church | `cuntw_weechurch_` | 20x21 | 9382, -7333 | taken or too close to the street | 9392, -7343 (14 away) |
| fuel station | `nt_gasstation` | 27x25 | 8992, -6992 | taken or too close to the street | 9032, -6992 (40 away) |
| grocery shop | `cuntw_liquor01` | 28x28 | 9018, -7132 | taken or too close to the street | 9038, -7132 (20 away) |
| restaurant or fast food | `des_bluecafe01` | 33x19 | 9280, -7435 | taken or too close to the street | 9300, -7445 (22 away) |

*Measured with boxes round all buildings, ours and the original's, and the distance to our streets (`analysis/regions/10b-rest/measure/spots.py`). Yards, plants, slopes and the streets of the original are not counted, and two services may name the same free land. The planner has the last word.*

## Step 6: `10b-rest`

### What was found

- **The settings hold the bridges without their roads.** Example: OR-M241M has both bridges in the settings, but its 1.6 km of road belongs to no region. In the design, 188 roads and tracks north of y 4200, 34.7 km, belong to no region's settings (railways not counted).
- **Of the 82 ends of its 41 lines, 34 meet nothing**, 13 meet the original with a step of 0.4 to 3, 23 meet it well, 12 meet a line of ours. Measured on the original's surface, up to 8 beyond each end (`measure/north.py`).
- **Checks that fail today:** 2 pairs of raised roads too close above each other, 4 loose ends, 3 sharp bends, 2 sudden slopes, 4 places too low for trucks (NR37). Most come from the missing roads.
- **`city` stops with an error** (no blocks to build): run the roads only.

### Where the unassigned roads lie

| Map region | Streets, m | Country roads, m | Tracks, m |
|---|---:|---:|---:|
| Basin town and Frostwater mountains (21) | 792 | 2,883 | 2,483 |
| Redland forest, west (24) | 233 | 3,295 | 2,487 |
| Upstate and its east shore (17) | 620 | 3,352 | 692 |
| Fields east of Anywhere City (30) | | | 2,484 |
| Snow peak at the river (22) | | 340 | 2,001 |
| Farm belt south of the river (13) | | 1,125 | 1,222 |
| Carcer countryside (16) | 188 | 1,961 | |
| Cliffs west of Carcer City (6) | | 1,640 | |
| Anywhere City (23) | 686 | 133 | 732 |
| Rose City (19), Carcer City (7), Liberty City (18), Independence (25), small rest | 632 | 584 | 2,381 |

Another 1.8 km are runways (regions 23 and 30): not part of this step.

### Groups, in the order to build

| Group | Lines | What to do |
|---|---|---|
| A. Nearly right | TR-H615M; CR-QFZM8, CR-QPNFD, CR-XJKGF; TR-GX21A with its two joins; `or-e5e32-b1`, `hw14`, `hw17`, `hw11` | Hold the ends at the original's height. `hw11`: its south end meets nothing yet. `hw14` climbs 17%: flatten |
| B. Roads that have their other half in the design | OR-M241M, OR-8JZMM, OR-E5E32, OR-TJKKM, CR-8J3MV, CR-8JWA9, TR-H0T6Q | Bring the road in, then solve road and bridge together. `cr-8j3mv-b1` and `cr-8jwa9-b1` climb over 400%: most likely ground roads, not bridges |
| C. Two bridges at 5344, 6619, 51 apart in height | `or-8mw82-b1` and `or-tjkkm-b1` | Look at the place first. If no road between them climbs under 13%, leave the lower one out |
| D. Track bridges without a track in the design | TR-H5Z1G, TR-9RJN2, TR-823D0, TR-B6XBB, TR-GXZPA, TR-7WPKW, TR-MGED8, TR-6RHTZ, TR-QHTFJ, TR-WR2KP, TR-HV9RB | Rule 5 of the layout: a track that needs a bridge only to reach open land is left out. Keep one only if the original's tracks lie at both its ends. Likely most fall away |
| E. The other unassigned roads | the table above | Those that join two standing roads; the rest left out with a reason |

### How to build it

1. **Bring in the missing roads:** a step in `split_region.py`, or beside it, that gives every unassigned line of the design in a kept region to `10b-rest`, with a test. Leave out what stands already (`standing_streets.py`).
2. **Make `measure/north.py` a real check** with a test: it compares each new end with the original's surface. It would have found the two steps in Basin town.
3. **Decide groups C and D**, written into a new `tools/city-rules/by_hand/10b-rest.py`.
4. `roads`, pictures of every joint, correct, `roads --again` until all checks pass.
5. **Let a region without blocks skip its houses** in `build_region.py`, as `install` asks for a passed `city`.
6. `stage`, `pe_paths.py dry-run 10b-rest`, `install`, a look in the game, records.

## Hours

Estimates from the runs of Basin town (roads 1 minute, city 6, stage 3, install 15, look in the game 12), with time for corrections:

| Part | Hours |
|---|---|
| 5a Right city | 1.5 to 2.5 |
| 5b Southern towns | 1 |
| 6 `10b-rest` | 3 to 4; [remaining-plan.md](remaining-plan.md) said 2 to 3, before the 34.7 km were counted |
| Map run and last checks | 0.5 |

## Decided by the owner on 2026-12-31

1. **Tracks in the mountains (group D):** those that need a bridge only to reach open land are left out.
2. **Right city's free land:** services first, parks only on what stays empty.
3. **Go-ahead given** for both steps, to start once Basin town's map run is done and Basin town is committed.
4. **No patching first:** NR49 waits for the last pass; Right city starts directly.
