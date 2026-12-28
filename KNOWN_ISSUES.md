# Known issues

Small problems we chose to leave until the whole map is built. They get fixed in one final pass, when the roads, rail, buildings and trees around them are in place and it is clear what should fill each spot. The rules for what goes here are in [docs/direction.md](docs/direction.md#small-issues-and-finishing-regions).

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

## Whole map

| ID | Place (x, y) | Issue | Best fixed | Status |
|---|---|---|---|---|
| WM1 | Ground generated before the pilot | 7,371 of 19,376 cells of that ground cover road-coloured map pixels. Regions replace it as they are built | roads | Open |
| WM2 | Anne-Argal South road | 174 of 178 sampled navigation points are more than 1 off the pavement height | roads | Open |
| WM3 | Bullworth's zone `BLW01` | The zone box is about 5,000 west of the town, which stands at x 13347 to 14173, y 11461 to 12839 | objects | Open |
| WM4 | 8850, 3400; 6900, 5450 and other original ground | Ground vanishes from far away and shows sky. It is solid up close | final | Open |
| WM5 | Far north-east from 16000, 9000; 12500 to 16000, 9000 to 10500; Argal 9500 to 11500, 3500 to 4500; 11500 to 13000, 1500 to 2000; 3000 to 5500, -500 to 1500 | The pause map was drawn 20 to 130 units off the real roads, so the blip sat beside the road. Corrected picture installed with `tools/pe_map_install.py`; blip seen on the road in all six areas | - | Fixed 2026-12-27 |
| WM6 | North-east, about 16000 to 18000, 9000 to 12000 | River banks and beaches we built from the old picture are up to about 125 units off the corrected map | final | Open |
