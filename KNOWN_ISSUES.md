# Known issues

Small problems we chose to leave until the whole map is built. They get fixed in one final pass, when the roads, rail, buildings and trees around them are in place and it is clear what should fill each spot. The rules for what goes here are in [docs/rules/direction.md](docs/rules/direction.md#small-issues-and-finishing-regions).

How to use this file:
- Add a row when an issue is found and left. Give the place (x, y), what is wrong, what it touches and when it is best fixed.
- Don't delete a row when it is fixed. Change its status to "Fixed" with the date.
- Heights and distances are in game units, about 1 metre. Exact points for the newest build of a region: `tools/pe_region_check.py <region>`, or `tools/pe_inner_gaps.py check` for the inner gaps. While the inner gaps are installed, ignore that check's "overlap" lines; it compares them with themselves.

Best fixed: **roads** = with the road and rail step, **objects** = with buildings and trees, **final** = the last pass over the map.

## North-east hills

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| NE1 | 16535, 12963 and 16556, 12945 | Two openings about 10 wide; the sea shows through | Original highway junction `ni_roads04`. The model has a surface there that the game doesn't draw | roads | Open |
| NE2 | 16595, 12802 | Small open slot beside a bridge approach | Highway junction `ni_roads08` | roads | Open |
| NE3 | 13300 to 14350, 11350 to 12900 | About 200 short open edges and most of the region's 32 small holes, against walls and between buildings | Bullworth. Most are at 13500 to 14000, 11500 to 12500 | objects | Open |
| NE4 | 13541, 11499 | Step of 17 to 18 where new ground meets a wall | Bullworth's south edge | objects | Open |
| NE5 | 16083, 10175 | Step of 54 to 57 beside the plateau cliff. It looked closed in game | Plateau east cliff | final | Open |
| NE6 | 11406, 10019 to 10235 | Row of open edges at the waterline | River, west bank | final | Open |
| NE7 | 11315, 10772 | Row of open edges at height 10 | Quay wall `lacE_talllkwall2` | final | Open |
| NE8 | 11926, 8095 | Row of open edges at heights 7 to 24 | Existing road at the region's south-west end | roads | Open |
| NE9 | 11020 to 11190, 9000 to 9600 | Small open edges at the cliff foot | West bank cliffs `lacW_cliff006` to `008`, `cc_beach4` | final | Open |
| NE10 | 15500 to 16100, 9400 to 9900 | Thin slots between paved pieces | Plateau city east edge, around the terminal | objects | Open |
| NE11 | 16230 to 16345, 12225 to 12340 | Holes and open edges beside a road that goes underground | `ni_roads14` ramp and inner gap 4 | roads | Open |
| NE12 | 16892, 12488 | Open edges between airfield slabs | Original airfield | objects | Open |
| NE13 | Region-wide | 510 of 9,849 points on mapped routes are steeper than 20% | Future roads and rail | roads | Open |

## North: Central city and Farm belt

Built from `north-farm-city` in `config/regions.json`. The North cape now meets its north side. Its west side is a temporary cut edge until the Snowfield is built.

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| NC1 | 4500 to 4760, 8500 to 9050 | Original farmland and roads (`pr_land55` and neighbours) look black. They are unchanged from the original game | Finished ground west of the farms | final | Open |
| NC2 | 6525 to 6565, 9940 to 10000; 6288, 9938 | 30 low points beside the canal, where the inner-gap bed lies under mapped land | City canal | objects | Open |
| NC3 | 4688, 7800 to 7825 | Three small holes at the waterline | River, south end | final | Open |
| NC4 | 5900 to 6600, 8730 to 10210 | Most of the 93 edge pieces that are not joined, and steps of 3 to 5 beside city walls | Finished half of the city | objects | Open |
| NC5 | 6612, 10162 | Steepest road spot, 60%. 133 of 6,147 points on mapped routes are steeper than 20% | Future roads | roads | Open |
| NC6 | 4232 to 4250, 10560 to 10690 | Short open edges, up to 28 high | Foot of the snow mountain | final | Open |

## North cape and Bridge islands

Built from `north-cape` in `config/regions.json`. Its west side ends in the river beside the Snowfield.

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| CI1 | 8862 to 9181, 11279 to 11434; 11094 to 11224, 11376 to 11520 | 37 edge pieces not joined and short open edges at the foot of the city cliffs | Existing cliffs south of the islands | final | Open |
| CI2 | 5247 to 5303, 11999 to 12077 | Short open edges, up to 12 high | River bank by the Snowfield | final | Open |
| CI3 | 11362, 12088; 6000, 12525; 9962, 11900; 10562, 11575 | Steepest road spots, 28 to 40%, mostly where bridges will land. 59 of 2,465 points on mapped routes are steeper than 20% | Future bridges | roads | Open |
| CI4 | Along the brown tracks | The ground beside the tracks has rows that look a little like ploughed land | Nothing | final | Open |

## Snow, runway mountain, green hills, west coast and east shore

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| NW1 | `north-runway`, region-wide | 169 of 3,408 points on mapped routes are steeper than 20% | Future roads | roads | Open |
| NW2 | `north-runway` | 10 points too high below bridges, 17 steps above 0.6, 18 small pits left dry | Original roads and edges | final | Open |
| NW3 | 14846 to 15816, 8986 to 8995 | Our rock closes openings in the old cliffs; 61 steps where it meets their top edges. It reads as one cliff in game | Plateau cliffs | final | Open |
| NW4 | `east-shore` | 38 points too high below bridges, 76 of 494 route points above 20% | Original bridges | roads | Open |

## Last gap sets and repairs

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| LG1 | Many | Fills meet old edges with small steps or short open edges: 43 fills of `inner-gaps-2`, 6 of `-3`, 37 of `-4` have steps | Existing ground | final | Open |
| LG2 | 9988, 8975 to 9088 | Small holes left along a quay cliff | `wee01` | final | Open |
| LG3 | 12885, -1532 to 12474, -2523 | Fill `wee03` overlaps the river bed beside it, mostly under water | River | final | Open |
| LG4 | Many | 1,150 slivers without ground, 0.39 km² together. `tools/pe_ground_scan.py scan` lists them. Largest: 7412, 9919; 17802, 11581; 7628, 10188; 7405, 9477 | Shorelines and old seams | final | Open |
| LG5 | Airport near 7100, 4700 and its town | 74 textures are lost for good and use stand-ins, so signs and some walls differ from the author's | `missing-textures` | objects | Open |
| LG6 | `carcer` map | 51 subway props (`ccsubwayprop`) never draw, same cause | Original objects | objects | Open |

## Water and its bottoms

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| WA1 | 3800 to 5100, 7700 to 9300 | Original ground stands 4 to 10 above the sea where the map shows part of the river, so the river is narrower than on the map | `pr_land` ground | final | Open |
| WA2 | 7340 to 8300, 700 to 920; 5900 to 6350, 940 to 1220; 8780 to 9200, 9460 to 9850 | Two desert streams and a hillside pond with sloping or open beds above sea level. Flat water can't stand in them, so they are dry | Original canyons | final | Open |
| WA3 | 9450 to 10125, -5150 to -4225 | The west of this lake has an original bed only 0.7 deep, so you wade there, and a flat sand bank shows | `redl_seabed` | final | Open |
| WA4 | 12937, -3737 | A dip in the ground 4.8 below the sea is now a swampy pool with palms, though the map shows land | `vclgrassd25` | final | Open |
| WA5 | 11200, -5450 | City streets stand where the map shows a canal | Island city | roads | Open |
| WA6 | Open sea more than 600 from any coast | Water without a bottom, as in the original San Andreas | Sea | final | Open |
| WA7 | -5440, -620; 14900, -11250 | Two round patches of sea bed around stray dots on the pause map. Nothing shows above water | Open sea | final | Open |

## South pilot

Built from `south-pilot` in `config/regions.json`. The later stages now meet its west and south sides.

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| SP1 | 7642, -1660 to -1540 | The map hides a road here, but original road points run at heights 0 to 4 under new ground at about 26 to 50. It needs an underpass or a new height | Future road | roads | Open |
| SP2 | 10034 to 10112, -1893 to -1832 | Narrow slots, up to about 15 wide, on both sides of a bridge approach | Existing bridge, west end | roads | Open |
| SP3 | 9562, -2085 | Small hole in finished ground, there before our work | Original ground | final | Open |
| SP4 | Region-wide | 14 of 1,687 points on mapped routes are steeper than 20%. Original road points were used as a guide only, so their heights must be fitted to the new ground | Future roads and rail | roads | Open |
| SP5 | 7471 to 7610, -456 to -435; 9236 to 9464, -2652 to -2560; 9616 to 9658, -2664 to -2509 | Short open edges at the waterline | River and lake shores | final | Open |

## South stages 1 to 6 and their borders

Built from the `south-*` regions in `config/regions.json`.

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| SO1 | Region-wide | 364 of 23,823 points on mapped routes are steeper than 20%, most in the left city (142) and the airport and right city (95) | Future roads and rail | roads | Open |
| SO2 | 3810, -3372 | Steepest spot on the borders, 36% | Future road by the river | roads | Open |
| SO3 | 6960 to 8760, -1860 to -830 | An early test road the project generated crosses the desert. It is level with the land but its paving and bright verges don't match | Future roads | roads | Open |
| SO4 | 9784 to 9864, -6424 to -6385 | Steps of 5 to 12 where new ground meets a factory yard's wall | Existing port, west side | objects | Open |
| SO5 | 3635 to 3652, -996 to -985 | Step of 9 to 11 at the border with the Los Santos extension and inner gap 13 | River bank | final | Open |
| SO6 | 8188, -8156; 8944, -6581; 8688, -7387; 9713, -6662; 10088, -6724 and nearby | About 0.03 km² of narrow sand bars and shore specks still under water | Shores | final | Open |
| SO7 | 7611, -4464; 9358 to 9412, -4119 to -3429; 8809 to 8947, -6803 to -6329; 9684 to 9700, -5222 to -5193 | Short open edges, nearly all at the waterline | River, creeks and existing shores | final | Open |
| SO8 | 3425, -3547 | One small hole | River mouth | final | Open |

## Los Santos extension and Vice City gaps

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| LE1 | 2906, -1665; 2916, -1070; 3541 to 3684, -994 to -927 | Short open edges beside existing walls; 6 of 401 edge pieces not joined | Los Santos east edge | objects | Open |
| LE2 | 3762 to 3775, -985 to -922 | A few river bed points have no water surface | River | with the north-west stage | Fixed 2026-12-26 |
| LE3 | 2921, -1510 | Half of the southern highway ramp's mouth crosses the original kerb, 0.17 high | Los Santos coast road | final | Open |
| LE4 | 2891, -1140; 2921, -1345; 2930, -1432; 2925, -1510 | The new ramps cross the original promenade. Its walkers and their paths don't know about them | Los Santos promenade | with region 1's traffic | Open |
| LE5 | 2925, -1510 | Ramp slope 11.3% and bank up to 7.9 high, because the promenade stands about 12 above the beach | Beach | final | Open |
| LE6 | 3558, -1567; 3642, -1661 and 8 other places | Ground beside a bend is up to 0.14 off the road edge, in slivers about 0.02 wide | - | final | Open |
| LE7 | 3000 to 3800, -1900 to -850 | The north road over original land and nine short trails are not built yet | North-west hills and Los Santos | with region 1 | Open |
| LE8 | 2931, -1432 | One drive up the northern highway ramp lost 40 of 1,000 car health at the top. Cause not recorded, probably a walker crossing; no original object stands on the new roads | Los Santos promenade | with region 1's traffic | Open |
| LE9 | Swamp along the new Vice City roads; town shore 11480 to 11590, -7580 to -7610 | The far-away versions of 38 original swamp models still show the plants and the mound that the near copies no longer have | Vice City roads | final | Open |
| LE10 | 13279, -7780 | Leaf tips of an original airport shrub reach over the road's edge, 4.8 up | Airport link | final | Open |
| VG1 | 13249, -9031 to -8291; 13427, -9022; 13823, -8861 | New ground meets the foot of the airport's retaining wall, up to 7 below its top | Airport edge | objects | Open |
| VG2 | 11409 to 12500, -9000 to -6448 | About 90 short open edges on swamp banks at heights 0 to 1.5, and 7 pinpoint holes | Swamp islets | final | Open |
| VG3 | 13188, -9038 | Steep spot on a mapped route beside the airport | Future road | roads | Open |

## Inner gaps and basin

Open edges are short cracks where new ground stops just short of finished ground.

| ID | Gap and centre (x, y) | Issue | Best fixed | Status |
|---|---|---|---|---|
| IG0 | 0 basin town: 2719, 5312 | 15 open edges, mostly at 1600 to 1790, 4750 to 4930. No tracks or town levels yet | roads | Open |
| IG1 | 1 desert town: 7156, 594 | 101 open edges; 226 steps, up to 17 near 6800, 329; 130 steep route points | roads | Open |
| IG2 | 2 north city: 6906, 9375 | 44 open edges; 9 small holes near 7075, 9870 and 6225, 9900 | objects | Open |
| IG4 | 4 north-east isles: 17000, 11188 | 69 open edges; 183 steps, up to 17 near 16040, 12193; 7 holes; 55 steep route points | roads | Open |
| IG5 | 5 city suburbs: 12375, -2000 | 97 open edges; 5% of edges not joined; 7 holes; 232 steep route points | roads | Open |
| IG6 | 6: 10625, -2156 | 7 steep route points | roads | Open |
| IG7 | 7 mountain: 6156, 6281 | 18 open edges at heights 190 to 310; 4 steep route points | final | Open |
| IG8 | 8: 11531, -4375 | 31 open edges near 11580, -4650; 80 steps up to 5; 37 steep route points | roads | Open |
| IG9 | 9: 6406, 4625 | 52 open edges; 7 holes near 6780, 4875; 39 steep route points | roads | Open |
| IG12 | 12: -1969, 156 | 15 open edges; 19 steps up to 5; 6 points too high under a bridge; 23 steep route points | roads | Open |
| IG13 | 13: 3781, -562 | 6 edges not joined near 3660, -920; 5 steep route points | roads | Open |
| IG15 | 15: 11750, -1156 | 37 open edges near 11900, -1050; 10 edges not joined; 9 holes near 12040, -1200 | objects | Open |
| IG16 | 16: 5094, 6844 | One steep route point | roads | Open |
| IG17 | 17: 6344, 5375 | 13 open edges near 6055, 5280; 15 edges not joined; 5 steep route points | roads | Open |
| IG18 | 18: 1719, -1594 | 22 steps up to 7 near 1600, -1650; 18 steep route points | roads | Open |
| IG19 | 19: 13875, -3406 | 15 edges not joined | final | Open |
| IG20 | 20: 12594, 1969 | 19 edges not joined; 3 steps up to 3; 2 points too high under a bridge | roads | Open |
| IG22 | 22: 2375, -1156 | 14 steps up to 16 near 2292, -1080; 6 points too high under a bridge; 21 steep route points | roads | Open |
| IG23 | 23: 8094, 2562 | 3 edges not joined | final | Open |
| IG25 | 25: 12281, -1062 | 15 open edges; 23 edges not joined; 2 steep route points | objects | Open |
| IG26 | 26: -2875, 4594 | 13 open edges; 6 holes | final | Open |
| IG27 | 27: -156, 8062 | 6 edges not joined | final | Open |
| IG31 | 31: 10625, 4781 | 4 edges not joined; 2 steps up to 2 | final | Open |
| IG90 | Many | Left unfilled: 62 gaps (2.7 km²) with original sea bed, 27 islands and coast strips (2.0 km²), 77 mostly covered already (0.8 km²), and one with a model the reader can't open | final | Open |
| IG91 | Cities using `wb_road93` and `wb_road94` | Original paving looks black from above | final | Open |

Gaps 3, 11, 14, 21 and 29 have no open issues.

## Vice City

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| VC1 | 12673, -6112; 12988, -6212 | Two original roads stop short of the canal road; dead ends for traffic | Original north shore | final | Open |
| VC2 | 13661 to 13696, -6560 to -6597 | The small club loop on the pause map is not built | Golf blocks | final | Open |
| VC3 | West shore, y -6480 to -7410 | No opening for cars in the original walls. The downtown link goes round the south instead, to 14399, -6835 | Downtown | - | Changed on purpose |
| VC4 | Swamp | The brown off-road tracks of the pause map are not checked or built | Swamp | after the owner's test | Open |
| VC5 | 11595, -7564 | One original swamp bush stands about 0.6 above the lowered mound beside the street | Town shore | final | Open |
| VC6 | All Vice City highways | The middle strip lies sideways: its white lines show as short dashes across it. Set `"turned": true` for `median` in `config/highways.json` and rebuild the highways | West highway, swamp, main link | next release of Vice City | Open |

## Los Santos extension city

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| LC1 | 2918 to 2945, -1302 to -1160 | Four buildings the pause map draws on Los Santos' own promenade are not built | Original promenade | final | Open |
| LC2 | 3639, -1296 to 3733, -1313 | The country road over the river has no traffic: it ends behind the bridge | Region 2's road | objects | Open |
| LC3 | All crossings | No traffic signals; cars give way by themselves | - | final | Open |
| LC4 | 3589, -1256 | Ground too uneven for the single house on the map; left green | River bank | final | Open |
| LC5 | 3172 to 3452, -1538 to -1652 | The map's large round seaside building is replaced by two beach houses from Santa Maria Beach and a green shore | - | - | Changed on purpose |
| LC6 | Whole city | Seen once, 2026-12-27, with the second city: after a teleport the world and minimap stopped drawing. Not seen again in two later starts, also not in the same order. Cause unknown. `tools/game-check/loader.py <pid>` shows whether loading hangs | - | final | Watch |
| LC7 | Plot 44, about 1,500 square units in the east homes | No house suits its ground; garden and trees only | - | final | Open |

## Objects at roads and bridges

Found on 2026-12-28 by `tools/pe_object_clear.py` in both finished regions, by the owner's rule in [direction.md](docs/rules/direction.md). The orange diamonds in the viewer's New map show them. They are round 0 of the plan.

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| OR1 | 3113, -1368 | `crgostntrmp` reaches into HW-WPVA1, 2.5 above its surface | Placed by us | repairs | Open |
| OR2 | 3394, -1552 | `new_bushtest` reaches into HW-NSSHE, 2.2 above its surface | Placed by us | repairs | Open |
| OR3 | 3500, -1272 | `new_bushtest` reaches into CR-57NDD, 1.5 above its surface | Placed by us | repairs | Open |
| OR4 | 3504, -1122 | `new_bushtest` reaches into TR-3CHJG, 0.6 above its surface | Placed by us | repairs | Open |
| OR5 | 3536, -1226 | `sm_veg_tree4` reaches into TR-KA0GK, 4.6 above its surface | Placed by us | repairs | Open |
| OR6 | 3420, -1135 | `sm_veg_tree4` reaches into TR-3CHJG, 4.6 above its surface | Placed by us | repairs | Open |
| OR7 | 3526, -1104 | `sm_veg_tree4` reaches into TR-3CHJG, 4.6 above its surface | Placed by us | repairs | Open |
| OR8 | 3562, -1094 | `sm_veg_tree4` reaches into TR-KA0GK, 5.0 above its surface | Placed by us | repairs | Open |
| OR9 | 11282, -8416 | `new_bushtest` reaches into harbour-1, 4.6 above its surface | Placed by us | repairs | Open |
| OR10 | 13392, -6913 | `swamptrees29` reaches into loop-se, -0.1 above its surface | Placed by us | repairs | Open |
| OR11 | 11540, -9290 | `veg_palmkb1` reaches into village-4, 3.1 above its surface | Placed by us | repairs | Open |
| OR12 | 11624, -8982 | `veg_palwee01` reaches into village-ne, 3.1 above its surface | Placed by us | repairs | Open |
| OR13 | 11622, -8956 | `veg_palwee01` reaches into village-ne, 4.4 above its surface | Placed by us | repairs | Open |
| OR14 | 11556, -9238 | `veg_palwee01` reaches into village-4, 3.0 above its surface | Placed by us | repairs | Open |
| OR15 | 14266, -6948; 13362, -7796; 11777, -8602; 11996, -8600; 11774, -8394; 13079, -8394; 11799, -8181; 13078, -8187; 13058, -7976; 12429, -7765; 12648, -7766; 12868, -7768; 12207, -7546; 12435, -7552; 12656, -7555; 13079, -7558; 11995, -7334; 12432, -7335; 12644, -7347; 13103, -7446; 12434, -6917; 12864, -6914; 13071, -6915; 12438, -6713; 11992, -8821; 12439, -6511; 12501, -5938; 12517, -6070 | 28 original objects reach into our roads or decks, mostly wide swamp grass whose blades pass through the slab | Original objects | repairs | Open |
| OR16 | Los Santos extension and Vice City | 102 objects of ours stand closer to a road than `config/object_rules.json` allows, without touching it; most are trees beside highways | Placed by us | repairs | Open |
| OR17 | 13326, -6840 | The star-shaped crossing takes 359 by 359 and doesn't fit the land and objects around it. A crossing with four close ramps, 46 by 278, was tried on the real ground and fits | Swamp | repairs | Open |

## Bay peninsula

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| BP1 | 6182 to 9468, 5849 to 8619 | 17 short open edges, mostly at the waterline | Shores and the city edge | final | Open |
| BP2 | 6874, 7158; 6888, 6928; 8467, 5862; 8644, 6243; 9303, 8685; 9518, 6788; 9729, 7472 and nearby | 60 of 1,249 edge pieces not joined | Neighbouring finished ground | final | Open |
| BP3 | y 8625, along the city edge | Older flat ground is much brighter than the new grass | Unfinished city edge | objects | Open |
| BP4 | North of y 9300 | The bay's water has no bed under it | Bay | final | Fixed 2026-12-26 |

## Argal river gap

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| AR1 | Region-wide | 241 of 5,203 points on the reserved routes are steeper than 20% | Future roads and rail | roads | Open |
| AR2 | 12470, 2745 | Hole in the finished ground, there before our work | Original ground | final | Open |

## New regions, built 2026-12-28 and 29

| ID | Place (x, y) | Issue | Best fixed | Status |
|---|---|---|---|---|
| NR1 | Argal town: CR-GMS2N, TR-6BR3C, TR-SEZ9Z, OR-XSARR, TR-W9FTM | Short gaps or dead ends of streets and tracks; TR-W9FTM ends at a viewpoint | final | Open |
| NR2 | Argal town: old-j9fk6 | The join to an original road climbs 17.6% | final | Open |
| NR3 | -1013, 8888 (West city) | An unfinished stub of an original highway stays as it is | final | Open |
| NR4 | Northern towns: `lacE_cliff11` | An original cliff piece reaches onto a road; trim it | final | Open |
| NR5 | Jackalope city: 7815, 442 (TR-BZE99); or-t8rns-b1 | A track ends at a viewpoint; a bridge begins 23 from its junction; one `lamppost2` stands on a road | final | Open |
| NR6 | Central city: CR-XK7HZ, CR-RP24S | Street mouths up to 0.6 above original roads that slope sideways | final | Open |
| NR7 | Central city: OR-24990, OR-7DZ9H, OR-C5XF6 | Mountain roads on the original's own hills are left out | final | Open |
| NR8 | All new cities | **Owner's finding, 2026-12-29:** road joints, intersections and roundabouts don't come out right and look imperfect | Every region still to come | corrected in the tools (`pe_highway.py`), seen in game in Southern towns 2026-12-29: right | Open |
| NR9 | All new cities | **Owner's finding, 2026-12-29:** some roads show stripes across them instead of one long strip along them | Every region still to come | surfaces of raised roads and middle strips corrected in the tools, seen in game in Southern towns 2026-12-29: right | Open |
| NR10 | 9010, -5190 and along the southern swamp | Our own merged wetland plants stood on and beside the highways; the object check saw each patch as one object | Roads over planted wetland | `pe_wetland_clear.py` removes them with the roads and checks after installing | Corrected, seen in game in Southern towns 2026-12-29 |
| NR11 | 5503, -6558 (Southern towns, south-west town) | A small zigzag in one town street, corners of radius about 15, as tight as original street corners | - | final: move the street by hand | Open |
| NR12 | 6803, -5979 (Southern towns, OR-WFZ5H below hw1) | The country road passes under the highway with 1.9 free instead of 4.6: cars get stuck | Roads that cross below a highway | final: run `roads` for the region again, `pe_passes.py` lifts the highway there. New regions have it from the start | Open |
| NR13 | 5564, -6561 and 8973, -7036 (Southern towns) | Two trailers (`trailer_large3_01`) lie below their ground, so their plots look empty | Lots whose original stands below its street | final: run `city` for the region again; the planner no longer takes such houses | Open |
| NR14 | 8818, -3837 (highway at the border of Right city and the Southern towns) | The light city surface changes to the dark country tar in one straight line | Each region has its own highway surface | final: a joint strip or 60 of fading between the two surfaces | Open |
| NR15 | 13326, -6832; 13324, -6840; 13350, -6488; 12514, -7329 (Vice City highways) | Original traffic lines cross below our decks with 1 to 2 free. Not seen in game: a road may no longer run there | Built before the clearance rule | final: look in game, then lift the deck or take the traffic line out | Open |
| NR16 | Los Santos extension, Vice City, Southern towns, Right city | Activity areas, essential buildings, roadside stops and roadside objects are missing **2026-12-31:** Right city and the Southern towns have 40 of their 41 services (`15-fill-right`). | Built before the owner's rule of 2026-12-29 | Last pass, as the owner asked: list in `docs/FINDINGS.md`, "Last pass" | Open |
| NR17 | 8271, -3484; 8296, -3514; 8317, -3550; 8354, -3656 (Right city) | Four buildings stand on the line of the planned railway RL-NMD88 | The planner did not know railways that are not laid yet. It does since 2026-12-29 (`planned_rails`) | Rail round: lead the railway round them, or move the four | Open |
| NR18 | 11686, 3631 (Argal town) | The marina of the plan is not built | The original is an amusement pier 360 long; the place is an island without a road beside the river highway. A beach stop stands at 11548, 4287 instead | Last pass: a small jetty, if the place still looks empty | Open |
| NR19 | 8805, -2479 (Jackalope city, country bridges CR-QDWPZ and OR-M1Q9R) | Two bridge ends meet in a sharp corner with ragged edges; cars turn round there | Should be one bridge in a bend | roads | Open |
| NR20 | Jackalope city, most original streets: 32 street models from 5400, -900 to 8300, 2300, such as 6430, 780; 6930, 726; 7602, 1246 | Missing textures: the road surface is blank and pale (seen by the owner, 2026-12-30) **2026-12-31:** 84 models draw a stand-in texture of the same file (`19-mended-ground`, `config/blank_textures.json`); to be seen in game. | Original fault. `CordilleraS` lacks `phx_hiway` (32 models, 104,000 square units), `asfalt_small` (27 models), `texturescom_concretesidewalk01_512_albedo` (6); `jackalope` lacks about 20 wall and floor textures of `JKL_builds` models; `cordillera` lacks `des_dirtgravel` and `cw2_weeroad1` of three tracks. List: `tools/pe_blank_textures.py 5400 -900 8300 2300 out.json`. One small release with stand-ins could mend them (`config/missing_textures.json` did the same for Anneland) | roads | Open |
| NR21 | Jackalope city: 6464, 738; 6340, 738; 6820, 772; 7126, 642; 7416, 658; 7490, 738; 7190, 644; 6246, 314 to 366 (two pits south of the stadium) | No ground at all: the sky shows through and a car would fall **2026-12-31:** closed by `19-mended-ground`. | Gaps of the original. Found by `tools/pe_ground_holes.py`; Left city and Argal town have none | final | Open |
| NR22 | Argal town, Left city, Lake town, Jackalope city, and probably every town built with plots before them | At the edge of house plots, where two grounds join, a very thin line lets the bluish sky through (seen by the owner, 2026-12-30) | Cause proven 2026-12-30, measured on Argal: a name used twice in `surfaces()` of `pe_yard_ground.py` drops all upright edge faces (0 drawn, 6,866 once mended). Mended at the very end in these towns; from the next city on it must not happen | final | Open |
| NR23 | Jackalope city, the sloping part; one place is south of the arena, 6176 to 6316, 250 to 382 | Roads and intersections are incomplete (seen by the owner, 2026-12-30): roads break off, pits open beside the slopes | The streets round the arena are original and were never finished. Probable cause (2026-12-30): half-built roads went on a list no tool reads; Jackalope city has 50 of them with 6.9 km to do. Go over every street and crossing of the city: surface, edges, banks, joints. Find the places from the game pictures, the scans and a flight over the streets; the owner does not list them. Goes together with NR20 and NR21 | roads | Open |
| NR24 | Right city, Left city, Jackalope city; Argal town | No yard has a fence: 1,924 pieces on 124 plots, 765 on 45 and 483 on 24 were planned and not drawn. Argal town planned none for 364 houses | Same fault as NR22. Found in the survey of 2026-12-30; to be seen in game | final | Open |
| NR25 | Argal town, Right city, Southern towns, most of Left city, Los Santos extension, Vice City's island town | No place name shows, and the people and cars of the countryside are about: the houses lie in no zone (Jackalope city mostly has its zones) | No tool made the planned zones. Needs the zone step of the plan of 2026-12-30 **2026-12-31:** `pe_zones.py install` gave 102 instead of 81 zones their people (Jackalope city 20, Left city 1) and was taken back with the rollback; run it again when the owner wants it | final | Open |
| NR26 | Every new town | No parked cars | No tool made them; Los Santos has 124, Carcer City 460 | final | Open |
| NR27 | Airports 7270, -2780 with 7270, -2472 and 3264, -4018; stations 7467, -3826; 4734, -4617; 6972, 63; stadiums 7857, -2750; 4426, -5082; 7246, 348; beaches 3982, -4879; 8760, -6723; farm 7759, -3860 | Special places of the plans are not built **2026-12-31:** built: airfields of Right city and Left city, the mountain runway and the stadium of Left city (`20-large-places`). Left out: stations (railways are out of scope), Jackalope's stadium (the original arena stands beside it), Right city's stadium (the ground is too uneven), both beaches (natural bays). | No tool copies whole places yet | final | Open |
| NR28 | Jackalope city 32 places, Jackalope 20, Cottonmouth 15, Redland 05 13, Redland 07 11, Carcer City 10, Redland 04 8, Cheyenne, Redland 08 and Independence 5 each, Vice City 3, Argal town 2 (12393, 2889) | Small holes in the original ground, 0.08 km² on the whole map together with the regions still to build **2026-12-31:** 210 holes closed by `19-mended-ground`, locked pieces of the original left out. | Original faults. Exact points: `data/region-plans/gaps.json`, "holes" | final | Open |
| NR29 | Jackalope city, East island towns; Right city | Original streets without lamps (2.5 and 0 per km of road, finished cities 12 to 34); few plants in Right city and Jackalope city | `pe_street_things.py` furnishes only our own streets | objects | Open |
| NR30 | Left city 28 blocks, Jackalope city 17, Right city 8, East island towns 5; about 57 more of our own blocks were left open; Vice City: 15465, -6395; 13699, -6691; 11650, -8736; 11939, -8830; 13771, -6529; 12818, -10906; 12719, -4625; 12730, -5922; 12703, -5867; 12703, -5812 | Empty blocks **2026-12-31:** the bare blocks of all towns are filled (parts 14 to 18, 825 plots). | Counted from the installed cities, 2026-12-30 | objects | Open |
| NR31 | Jackalope city | Clothes shop and car park of the plan have no place | Right city and the Southern towns have no recorded services at all (NR16) | objects | Open |
| NR32 | East island towns; Tip town | No walkers; only 83% of the roads of Tip town carry traffic | Counted 2026-12-30 | final | Open |
| NR33 | 7667, -8402; 8660, -7198; 6323, -3798; 6316, -3557; 12355, 2481 (Argal town, round 2 of the plan); 8808, -2624; 26 short streets of Left city | 7 km of planned paved roads in finished regions are not in the game, and 57 km of tracks | List by place in [FINDINGS.md](docs/FINDINGS.md); every line in the viewer under "Missing" | roads | Open |
| NR34 | Half-built city, airport near 12010, -2535 | The pause map draws a second runway in the north. It was never traced, so the plan lacks it and the viewer doesn't mark it | Add it when the city is built, if the region is retained | roads | Open |
| NR35 | Finished regions, 99 places in Vice City alone | Brown dirt patches the pause map draws have no dirt in the game. They are not marked in finished regions | Last pass, or leave | ground | Open |
| NR36 | Half-built city, block beside a shop street, seen in the design picture | A cluster of tree crowns hangs over the street. Find out whether they are original before building | round 1 | Open |
| NR37 | Design of `10b-rest`: 4660, 4456; 5341, 7066; 9804, 10062 | Raised roads too low for trucks; two bridges at 5344, 6619 meet 51 apart in height and end in nothing | round 6 | Open |
| NR38 | Pause map, zoomed far out | For some seconds squares show an older picture or stay black until they are loaded | Settles by itself. The older picture came from `ProperRadarSA.txd`, which holds the new map since 2027-01-01. Not seen since then, but not looked for either | final | Open |
| NR39 | Half-built city, 12510, -2785, seen in the game 2026-12-30 | The original's own rock `argls_mount23` has its texture stretched into long stripes (one repeat over up to 175 units). Nothing of ours lies there | Last pass: new texture coordinates for this model | ground | Open |
| NR40 | Half-built city, airfield 12010, -2590 | The map still draws the plan's runway in pink further south; ours stands further north and isn't drawn **2026-12-31:** taken off the plan (`config/dropped_lines.json`); gone with the next map run. | With the next map run: take built airfields from `city.json` (`gap_survey.py`, `pe_latest_map.py`) | map | Open |
| NR41 | Anywhere City, 7100, 5610 | The original's bridge `chettest007` climbs to 47 and ends in the air above the river, beside our road | Original; leave, or take out in the last pass | roads | Open |
| NR42 | Anywhere City, 6423, 4985 | The short street meets the western pavement over two kerb-high steps (.14 and .19) | Lower its first 5 to 27.45 | roads | Open |
| NR43 | Anywhere City, 6684, 4766 (x 6639 to 6699, y 4732 to 4849) | No ground under the highway beside the slope park, about 1,400 m2: one looks and falls into nothing next to the pavement. The original has none there; our park stops at the deck and the hole check counts the deck as ground | Ground under the deck, and let the hole check look below decks. The owner approved the city with this left for later (2026-12-30) | terrain | Open, for later |
| NR44 | South, 10340, -338 to 10478, -430 | The original's country road disappears below a hill and comes out nowhere; the map wants it to go on over the chasm to the highway, 160 long | A cutting through the original hill and a bridge, or an end that looks finished | roads | Open |
| NR45 | South, seen by the owner 2026-12-31, place not known; perhaps 13844, -3601; 12463, -3542; 13886, -3461 | Roads with stripes across them. All surfaces we laid were measured in every region and run the right way; those three places are the original's own concrete-slab roads (`vclroad..`) | Needs the place from the owner; an original road gets another surface only if the owner wants it | roads | Open |
| NR46 | Yellow hills 9210, 1819 to 10037, 931; Carcer countryside 11995, 8967; Basin town 2992, 7174; Rose City -3169, 3838; Vice City 13221, -8887 and 13264, -6482; Upstate 12505, 8566 | More of the original's traffic lines over land where it has no road, about 340 points (`tools/pe_ghost_traffic.py` lists them). Those of the south are out of use since 2026-12-31 | Look at each in the game first (some may be tunnels), then add the map region to `SOUTH` in that tool. In the Yellow hills a real one-way road leads into them: it needs a link to ours | traffic | Open |
| NR47 | "The initial location" (the owner's words, 2026-12-31): taken as the place where a new game starts; its coordinates are not recorded yet. If not there: the first place of the test list, the car park 10891, -2426 | **Owner's finding after the traffic patch of the south:** cars still drive at an offset from the road, only at this one place | Read the position in the game, watch the cars with `tools/game-check/traffic.py`, then correct that traffic line alone (`pe_ghost_traffic.py` or the line's points) and run `pe_paths.py install`. A patch, no reinstall | traffic | Open |
| NR48 | South: 7869, 3038 to 8054, 3380 (`hw5`, 0.4 km); 9661, -2592 to 11060, -2995 (the rest of `hw1`, 1.4 km) | Two highway stretches of the plan `10-redland-and-leftovers` that no standing road covers. `hw3`, `hw4` and `hw6` were on this list too: the original's own highways stand there (HW-3YDG0, HW-K5GT9, HW-RGGJ5), nothing to build | Look at both in the game: the old highway east of the bridge may lead there another way. Otherwise build as a patch | roads | Open |
| NR49 | Basin town, about 1840 to 1935, 5662 to 5700 (street CR-SKJY4, west of highway `hw51`) | **Gap in the ground on both sides of the street**, seen in the game 2026-12-31: one sees the sky through it, and may fall in. The original grass piece `cyegrass088` was lowered (0.97, then 1.8 more by the second trim) and came away from our own ground along its border. The owner left it for the last pass the same day | Raise CR-SKJY4 to 20.85 between x 1786 and 1925, so nothing has to be lowered; make `shared` in `pe_original_trim.py` hold corners shared with our own ground too; then a patch of roads, city and the trim (`pe_patch.py` has no layer for the trim yet). About half an hour | roads | Open |
| NR50 | Basin town, 3215, 5116 to 3289, 5124 (OR-GCHBX) | The country road stops on both sides of an original dirt strip, with about 20 of level meadow to it on each side | Join both ends across the strip | roads | Open |
| NR51 | Basin town: east part of TR-DJ7XQ; OR-GEMN1 (mountain road at height about 225); about 20 country roads and streets of plan 07 in map regions 7, 16, 17 and 18 | Not built. The first leads to open land; the last belong to no region's settings | With the regions they lie in | roads | Open |
| NR52 | 12060, -3180 (`vclhighway01` at 18.4, `argls_road6` at 25.8) | The original highway runs into a hillside; the two pieces differ by 7.4 in height. Both carriageways are linked just before it, so cars turn round | Ground and road together | roads | Open |
| NR53 | 8077, -5882 | A road ends 4 below the side barrier of the highway above it | Leave, or a ramp | roads | Open |
| NR54 | 15930, 8671 | A private bridge of the original ends below a cliff | Original; leave | - | Open |
| NR55 | 13862, -9560 and 13836, -9492 | Two street ends on an island shore; the strip is too narrow for a loop | Leave, or widen the shore | final | Open |
| NR56 | -2072, 9135 | A broken-off original bridge | Original; leave | - | Open |
| NR57 | 8678, 10792; 8787, 9625; 12036 to 12059, -3215 to -3221 at height -10 | Tunnels the original began: roads that end in black | Tunnels are a later scope | - | Open |
| NR58 | 6014, 4846 | A street stub | Join or take off | roads | Open |
| NR59 | Redland 03 | Original traffic lines over the sea without a road | With `pe_ghost_traffic.py` | roads | Open |
| NR60 | 9553, 6371; 9677, 6485; 9585, -3964; 9542, -3642; 12540, 963; -906, 6234 | Original groups of trees reach over the new roads `paved-199`, `track-536`, `track-571` and `track-292`; originals are never taken out by a tool | Look at each; trim the group | objects | Open |
| NR61 | 7650, -2150 to 7605, -1929 at height 1 | An original traffic line runs about 12 below our ground, with no road | With `pe_ghost_traffic.py` | roads | Open |
| NR62 | Left city 4280 to 4418, -4061 to -4097; Right city 8139, -2758 | Copied buildings show a bare back or side wall to the street (`wilshire1_law`, `wilshire6_law`; at the second place `LAs2Xref01_LAx` or `vgsEbuild12_lvs`), seen in game 2026-12-31 | The first two are no longer taken (`REFUSE` in `fill_blocks.py`). Plants before the walls, or turn the buildings | objects | Open |
| NR63 | Half-built city, 11523, -2152 | One block has no ground of its own that the tool recognises and stays empty | Look at it in the game | objects | Open |
| NR64 | Every town | The game stops while loading when the archives hold too many collision files. Joined on 2026-12-31 (1,770 of at most 2,500) | `pe_engine_limits.py check` counts them after each install; `pe_fewer_collisions.py install` when it fails | final | Watched |
| NR65 | Vice City mall 15440 to 15570, -6480 to -6220 (about 130 plants on its roof, a small house at 15567, -6313 on its lawn); 11486 to 11502, -5058 to -5031; 12391, -1104 | Palms and trees of `17-fill-rest` and `18-fill-vice` stand on original roofs: the tool took them for open ground | **Left as it is by the owner, 2026-12-31.** If ever: `pe_patch.py 18-fill-vice --remove name,x,y`. The fill tool must not count a roof as ground before it is used again | objects | Left |
| NR66 | 11794, 4264 and 12333, 4255 (`dwtn_builds04`, north side); 7540, -29 (`vgnbuild1new2`, north side); 11257, -7859 (`washotelneon1`, west side) | A few placed buildings show an open side, reported by the owner 2026-12-31. Measured: 7 of 1,019 placed buildings, three of them (7042, 933 to 941, `jkl_builds236`, `237`, `239`) being parts of one building. Buildings with a wall on every side but a plain texture on one were not measured; see NR62 | **Only noted, by the owner's wish.** Turn the building, or take one with four finished sides | objects | Open |
| NR67 | Everywhere | Whether a traffic line lies without a road under it was checked only at the airfields of Right city and Left city (0 of 84). The check of all 24,028 lines was stopped because it took too long | **Only noted.** Check in parts, with progress shown | roads | Open |
| NR68 | Everywhere | On long drives the game's memory grows for the first 20 minutes: with 900 MB for streamed models 2.7 GB after 5 minutes, 3.1 GB after 23 minutes and level from then on to the end, 29 minutes and 60 places, of 4 GB; no crash. With 2048 it stopped after 34 places (2026-12-31) | `Memory available` in `pe_engine_limits.py`; lower it if a long drive stops the game | final | Watched |
| NR69 | Carcer City, 10953 to 10983, 11110 to 11188 | Eight trees of `17-fill-rest` hang in the air on the power lines, height 31 to 41 | **Only noted:** a patch was made and taken back on 2026-12-31, as the owner approved the state before it. `pe_patch.py 17-fill-rest --remove name,x,y` | objects | Open |

## Whole map

| ID | Place (x, y) | Issue | Best fixed | Status |
|---|---|---|---|---|
| WM1 | Ground generated before the pilot | 7,371 of 19,376 cells of that ground cover road-coloured map pixels. Regions replace it as they are built | roads | Open |
| WM2 | Anne-Argal South road | 174 of 178 sampled navigation points are more than 1 off the pavement height | roads | Open |
| WM3 | Bullworth's zone `BLW01` | The zone box is about 5,000 west of the town, which stands at x 13347 to 14173, y 11461 to 12839 | objects | Open |
| WM4 | 8850, 3400; 6900, 5450 and other original ground | Ground vanishes from far away and shows sky. It is solid up close | final | Open |
| WM5 | Far north-east from 16000, 9000; 12500 to 16000, 9000 to 10500; Argal 9500 to 11500, 3500 to 4500; 11500 to 13000, 1500 to 2000; 3000 to 5500, -500 to 1500 | The pause map was drawn 20 to 130 units off the real roads, so the blip sat beside the road. Corrected picture installed with `tools/pe_map_install.py`; blip seen on the road in all six areas | - | Fixed 2026-12-27 |
| WM6 | North-east, about 16000 to 18000, 9000 to 12000 | River banks and beaches we built from the old picture are up to about 125 units off the corrected map | final | Open |
| WM7 | Everywhere | The game reports a crash in `std.data.dll+0x16F6DD` when it closes. An old fault of the mod, there before our work; nothing is lost | - | Not to be fixed |
| WM8 | Ground of `fillrest116` (`17-fill-rest`) | The town builder does not give the same result in every run: on an unchanged game `pe_patch.py 17-fill-rest city` names 3 or 5 parts (`fillrest115`, `fillrest116`, their far models, `fillresttx.txd`). Seen in 7 runs on 2027-01-01. The texture names are the same, only their source seems to change (cause unverified; look at `filler` and `holder` in `pe_yard_ground.py`). A patch of this region would also change the ground of these plots a little | Before the next patch of this region | Open |
| WM9 | New roads everywhere | The GPS draws no route on new roads: its graph `data/pecore_gps_graph.pegg` has not been worked out | a tool of its own | Open |
| WM10 | Pause map | Zoomed in, a strip of the game's own flat blue showed at the left or right edge of the screen, where the menu draws no map images. `CLEO/PE_Map.cs` now gives it the colour of our sea | - | - | Fixed 2027-01-01 |
