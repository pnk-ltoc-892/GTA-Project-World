# What joins what

Counts are from 4,907 original junctions with three or four arms.

## Junctions
- Three arms are four times as common as four: 3,901 against 1,006 [M]. Make T-junctions the default.
- The arms sit close to right angles: the smallest angle is 83 to 90 degrees in the middle half; 5% are under 33, mostly slip roads [M].
- All arms meet at one height. The steepest arm is level in half of junctions, under 6.7% in nine of ten, and under 10% in 95% [M]. Flatten the last 20 or so units of every arm [I].
- The road widens near junctions: country roads from about 16 to 20 [M].
- The mouth of each city arm has a crossing texture (`crossing_law`, `crossing_law2`, `crosswalk`), laid between the road texture and the junction [M].
- Traffic lights stand at 62% of four-arm and 38% of three-arm city junctions, and at 14 to 34% elsewhere [M]. Never at track or highway joins.

| Join | How | Real places |
|---|---|---|
| Street and street | Flat T or cross, kerbs curve round the corner | (2001, -1752), (1849, -1460) |
| Side street off a bigger road | T at 90 degrees; the bigger road runs through | (2207, 4745), (1727, 1273) |
| Road and road | T or cross, flush grass corners, no pavement | (-1533, 1842), (8132, 4220) |
| Highway and highway | Split or merge at 27 to 43 degrees, never a crossing on one level | (11522, -694), (10621, 5302) |
| Highway and road or street | Ramp (below). Direct joins on one level are rare | (4139, 212), (1728, 4708) |
| Road and track, at the side | T at 77 to 90 degrees; the track is about 13 wide at the mouth and narrows to 8 to 10 within 20 | (-2020, -2509), (-1225, 2683), (-174, 2485) |
| Road becoming a track | On the same line, over one piece, using a road-end texture (`des_roadedge1`, `desertgravelgrassroad`, `tar_1line256hvtodirt`). 79 of 104 joins are of this kind | (3223, 1851), (3980, 6691), (1462, 3292) |
| Track and track | T or Y at 47 to 76 degrees, may slope up to about 35% | (458, -284), (771, 213) |
| Railway and road, one level | 83 to 90 degrees, both level, road surface flush with the rails, `traincross` barriers on both sides | (1961, -1954), (2199, -1732), (2865, 1473) |
| Railway and road, two levels | Road at least 5.4 above the rails | (1017, -1572) |

The first 20 or so units of a side track are gentle: under 6% in three of four joins [M].

## Passing over and under [M]
Height between the two surfaces, lowest 5% / middle:

| Upper over lower | Height |
|---|---|
| Road over highway | 5.5 / 8.5 |
| Highway over road | 6.1 / 9.6 |
| Street over street | 6.2 / 12.3 |
| Highway over highway | 5.9 / 9.5 |

Use 7 to 10. Never go under 5.5.

## Ramps [M]
205 measured. One lane, one way; 10 to 17 wide; 130 to 230 long; climbing 2.5 to 9; steepest part usually 6 to 13%; tightest curve usually 29 to 92 radius. Most connect a highway to an ordinary road, not to a street.
Real places: (4139, 212), (1728, 4708), (12524, -2377), (14284, 1899).

## Interchanges
Star or clover junctions of highways. 62 are on the map: 36 built, 9 part-built, 17 missing. The viewer lists each with its pieces. **New ones are built in the compact forms of [transitions.md](transitions.md)** (owner, 2026-12-28); the rest of this part describes the original ones.
- They are 180 to 700 across [M]. Real, complete ones to learn from: (-1979, 6741), (9527, 9566), (13486, -3528), (1618, -1511).
- Design one as a whole before building any highway that enters it [owner]. Order: levels first, then through roads, then ramps [I].
- Use the ramp and clearance figures above.

## Where routes end [M]
- Streets end in car parks and yards, or at the edge of a block. Highway ends in the original are mostly unfinished stubs. Don't copy them.
- Only 28 track ends exist. They lead to something: a farm, a beach, a viewpoint, a camp [I].
- Every new road must connect at both ends or end at a place worth reaching [I].

## Change along a route [I, from measured pieces]
City street (10, kerb and pavement) > main road (20, kerb, then grass) > country road (10 or 20, no kerb) > farm lane or track (6 to 10). Change one thing at a time: the pavement ends first, then the kerb, then the width, then the surface. Most changes between street and road (1,076 places) happen where the pavement stops, on the same surface.
Real places: street to road (1617, 4690), highway to road (-2188, 7016), road to track (1462, 3292).
