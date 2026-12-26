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

## Bay peninsula

| ID | Place (x, y) | Issue | Touches | Best fixed | Status |
|---|---|---|---|---|---|
| BP1 | 6182 to 9468, 5849 to 8619 | 17 short open edges, mostly at the waterline | Shores and the city edge | final | Open |
| BP2 | 6874, 7158; 6888, 6928; 8467, 5862; 8644, 6243; 9303, 8685; 9518, 6788; 9729, 7472 and nearby | 60 of 1,249 edge pieces not joined | Neighbouring finished ground | final | Open |
| BP3 | y 8625, along the city edge | Older flat ground is much brighter than the new grass | Unfinished city edge | objects | Open |
| BP4 | North of y 9300 | The bay's water has no bed under it | Bay | final | Open |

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
