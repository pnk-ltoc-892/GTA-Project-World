# How the game's cities are put together

Measured on 2026-12-28 in every finished city, town and countryside of the original game: 4,495 building plots, 1,176 blocks, 125,802 road cross-sections, all street objects and all traffic points. The figures for scripts are in `config/city_rules.json`; this page is for reading. Distances are in game units, and "usual" is the middle value, with the range that holds 9 in 10 cases of a typical city in brackets.

How to use the rules when building: [build-procedure.md](../guides/build-procedure.md). Roads, rails, bridges and junctions have their own rules in the `world-connectivity` skill.

## The one rule that matters most

**There is no average city. Copy one real neighbourhood, with its own numbers.**

Each of the 142 measured ranges was tested by leaving one city out and asking whether the others predict it. Only 35 hold everywhere; 107 belong to their city. A house in San Fierro touches its neighbour, one in Los Santos stands 5.7 away, and one in an Upstate suburb 14. A place built from the average of these looks like none of them.

So the choice of neighbourhood is the real decision. Its setback, gaps, repeats, pavement, lamps and plants then follow from it.

## What holds everywhere

| Rule | Figure |
|---|---|
| Buildings stand square to their street | 0° off; homes up to 15° |
| Neighbouring fronts form a straight row | 0 difference; at most 4 for homes, 5.5 for shops |
| Shops and public buildings stand right at the pavement | 0.5 behind it (0.5 to 9, public to 14) |
| Industrial buildings stand a little back | 3 (0.5 to 15) |
| Yards and ground floors lie just above the street | 0.15 |
| Shops and downtown fill most of the street front | 73% to 79% |
| Downtown blocks are long | 139 (86 to 333) |
| Palms stand in rows | 16 apart (6 to 39) |
| The first lamp keeps away from the junction | 33 from its middle (14 to 79) |

## The order in which a city is put together

1. **Ground.** Cities stand on nearly level land: 2,959 of the 4,495 plots have a street of under 1%.
2. **Streets.** 9 to 17 km for each km² of city. In most cities 65% to 86% of the streets follow one grid direction; Vice City (34%) and Bullworth (38%) bend. Most streets are 10 wide.
3. **Pavement.** 5 wide in front of homes, 4 in front of shops and downtown, 0.15 above the street.
4. **Kinds of blocks.** The tallest buildings stand within 200 to 400 of the centre. Beyond 700 most are 5 to 10 high.
5. **Buildings,** each facing its street.
6. **Yards, then fences,** along the plot's own edge.
7. **Plants and street objects.**
8. **Traffic, walkers and parked cars.**

## Plots by kind

| | Homes | Apartments | Shops | Downtown | Industrial | Public |
|---|---:|---:|---:|---:|---:|---:|
| Front width | 18.5 (9 to 55) | 41 (18 to 75) | 46 (17 to 99) | 62 (24 to 137) | 37 (16 to 104) | 59 (30 to 128) |
| Depth | 20.5 (11 to 44) | 30 (13 to 73) | 33 (15 to 85) | 51 (18 to 115) | 32 (11 to 104) | 47 (19 to 120) |
| Height | 8 (3 to 14) | 15 (6 to 31) | 11 (5 to 27) | 41 (9 to 104) | 11 (6 to 23) | 15 (7 to 25) |
| Behind the pavement | 4.5 (0.5 to 22) | 2 (0.5 to 11) | 0.5 (0.5 to 9) | 0.5 (0.5 to 12) | 3 (0.5 to 15) | 0.5 (0.5 to 14) |
| Gap to the next | 3.9 (0 to 14) | | 3.8 (0 to 20) | 4.9 (0 to 22) | | |

**What stands next door:**
- A home stands next to another home in 91% of cases. Industrial plots keep together too (58%).
- Downtown and shops mix: 51% and 48% have their own kind next door.
- Shops (64%), downtown (69%) and public buildings (74%) stand on corners more often than not; homes less (39%).

**Repeats:**
- The same house stands next door in 11% of cases (22% in Los Santos, none in San Fierro), and again within 100 for about half of the homes.
- Shops are almost never repeated, public buildings never.

**Homes by city:**

| City | Behind the pavement | Gap | Character |
|---|---:|---:|---|
| Los Santos | 5.5 | 5.7 | small front yards, repeated houses |
| San Fierro | 6 | 0 | terraces, 91% touch; fronts 10 wide |
| Las Venturas | 0.5 | 0 | wide fronts of 27, 80% touch |
| Vice City | 6.5 | 5 | detached |
| Rose City, Cottonmouth | 0.5 | 5 | at the pavement |
| Upstate suburbs | 13.5 | 14 | large lots |
| Jackalope | 4 | 6.8 | detached, a third touch |
| SA countryside | 7.5 | 8.7 | loose rows |

## How full a block is depends on its size

Share of the block under buildings, usual and range of 8 in 10:

| Block size | Homes | Shops | Downtown | Industrial |
|---|---:|---:|---:|---:|
| 0.3 to 0.6 ha | 29% (16 to 64) | 75% (24 to 94) | 68% (36 to 91) | 50% (18 to 68) |
| 0.6 to 1.2 ha | 43% (13 to 74) | 72% (36 to 94) | 72% (30 to 95) | 69% (5 to 98) |
| 1.2 to 2.5 ha | 26% (5 to 82) | 63% (11 to 91) | 64% (21 to 92) | 43% (7 to 72) |
| 2.5 to 5 ha | 20% (5 to 70) | 35% (16 to 68) | 51% (8 to 76) | 33% (7 to 64) |
| Over 5 ha | 8% (1 to 54) | | 36% (3 to 87) | |

A very large block isn't a fault to be filled with houses. It holds a car park, a yard, a square or a park.

## Slopes

A house stays level and the row steps down between plots. The yard stays near the street's height, and the foundation goes deeper on the low side.

| Street slope | Step to the neighbour's floor | Step the street alone would give |
|---|---:|---:|
| under 1% | 0 | 0 |
| 1 to 4% | 0.7 | 0.6 |
| 4 to 8% | 0.4 | 1.7 |
| 8 to 15% | 1.8 | 3.2 |
| 15 to 40% | 7.0 | 8.1 |

On the steepest streets foundations reach 4.6 below the street. **The floor's height comes from the street in front, not from the ground under the house.**

## Street objects

| Object | From the kerb | How it stands |
|---|---:|---|
| Lamp | 0.3 to 0.8 | both sides, staggered; 25 to 78 apart on one side, by city |
| Signal | 0.3 to 0.9 | one for each arm, **on the right of arriving cars** (88%), 12 to 14 from the junction's middle |
| Wire pole | 4.8 (Los Santos, San Fierro, Las Venturas, Vice City), 0.6 (Carcer, Rose City) | one line along one side; at 4.8 it stands at the back of the pavement |
| Hydrant | 0.5 to 0.7 | single |
| News stand | 0.7 | in groups, 1 apart |
| Tree | 1.2 (San Fierro) or about 6 | in the pavement, or just behind it |
| Palm | about 6 | in rows, 16 apart |
| Loose fence | 5.0 | exactly at the back of the pavement |
| Skips, rubbish, crates | | beside and behind buildings, not in the street |

Amounts for each km of street (usual, over all cities; use the copied neighbourhood's own, in `data/city-rules/district_things.json`):

| | Homes | Shops | Downtown | Industrial |
|---|---:|---:|---:|---:|
| Lamps | 28 | 27 | 25 | 13 |
| Signals | 11 | 13 | 11 | 6 |
| Wire poles | 9 | 5 | 2 | 4 |
| Hydrants | 5 | 2 | 2 | 4 |
| Trees | 4 | 5 | 8 | 2 |

**Signals:** at 51% to 60% of city junctions with three arms and 78% to 86% with four. Jackalope and Bullworth have almost none.

## The countryside

- Houses stand alone or in small groups. The middle of a group is 14 to 30 from the road's edge.
- The ground decides the plants. For each hectare: dry grass (`grass_128hv`) 6, forest floor 12, desert under 0.5, fields 0.2.

## Yards, paths and surfaces

- **Every finished city has its own set.** 177 yard styles are ready in `config/neighbourhood_styles.json`: 21 places, by district and by kind of block. Each names its lawn, path, drive, wall and fences, and how often a side is fenced. The builder reads them behind the hand-made ones in `config/neighbourhoods.json`.
- **Fences are a city's habit, not a rule.** Homes in San Fierro have one in front in 57% of cases and at the side in 73%. In Los Santos it is 20% and 50%, in Las Venturas and Vice City almost none.
- **Drives:** about 75% of the homes in San Fierro and Liberty City and 44% in the Upstate suburbs have one, 17% in Los Santos.
- **Green around homes:** 74% of the open ground in the Upstate suburbs, 60% in Los Santos, 25% to 36% in San Fierro, Las Venturas and Vice City, under 15% in Carcer City and Rose City.
- **Shops, downtown and industry have paved ground,** one main surface for each city.
- **One ground per house, not per neighbourhood** (owner, 2026-12-29). `config/yard_mixes.json` holds seamless concrete, paving, gravel, grass and earth for 17 cities and how they are combined; the measured style still gives fences and shares of drives.
- **A texture's name can mislead.** `sjmhoodlawn41` is pavement. Every chosen surface was judged by its picture.
- **Road, crossing and pavement** textures with their size, direction and light are in `data/city-rules/surfaces.json`.

## Blocks without buildings

A big finished city leaves 19% to 40% of its blocks open, small ones and the countryside more. Of 578 open blocks:

| Kind | Share | Usual size | Ground | On each hectare |
|---|---:|---:|---|---|
| Paved yard | 43% | 0.5 ha | paved | almost nothing |
| Open grass or soil | 36% | 1.0 ha | grass, soil | no trees on most |
| Square | 7% | 0.4 ha | 62% paved | 26 trees, 6 lamps, some benches |
| Park | 5% | 0.4 ha | 58% grass, 22% paths | 20 trees, 2 lamps |
| Green land with trees | 4% | 0.3 ha | 75% grass | 13 trees |
| Car park | 2% | 0.7 ha | 59% marked bays | 9 lamps, 4 parked cars |
| Beach | 2% | 3.4 ha | 84% sand | nothing |

- Squares and car parks are nearly flat (1.6 and 0.6 from end to end). Parks may rise 4.
- Most car parks stand inside a block, behind or beside a building: on 56% of the industrial blocks and about 1 in 10 of the others in Los Santos.
- **Narrow back alleys hardly exist as streets:** 0 to 6% of the streets in most cities, 8% in Jackalope and 12% in Cottonmouth. Only Bullworth is built of narrow lanes (45%). What looks like an alley is the paved gap behind the buildings. Don't plan streets for them.

## Special places

87 whole places of 22 types were measured, with pictures in `data/city-rules/special.html`. **Copy one as a whole;** they hold too many matching pieces to be put together by rule.

| Place | Size, ha | Pieces | Car roads in | Under buildings |
|---|---:|---:|---:|---:|
| Airport | 48 (9 to 137) | 201 | 8 | 26% |
| Harbour | 31 | 262 | 6 | 39% |
| Beach | 17 | 467 | 8 | 9% |
| Golf course | 14 | 162 | 5 | 5% |
| Stadium | 12 | 225 | 8 | 38% |
| Farm | 12 | 88 | 12 | 8% |
| Pier or marina | 6.5 | 177 | 6 | 8% |
| Railway station | 3.6 | 91 | 7 | 11% |
| Trailer park | 1.8 | 71 | 2 | 3% |
| Hospital | 1.5 | 39 | 4 | 51% |
| Fuel station | 0.4 | 13 | 2 | 24% |

## Who walks and drives

- **The zone decides,** not the traffic point. A named zone has one of 20 kinds, and the kind sets how many people and cars appear at each hour, and which.
- **The kind is set by the main script,** not by a map file. Of 967 zones with buildings or settings only 505 have one, nearly all in San Andreas, Liberty City and Vice City. Carcer City, Rose City, Independence and most of our new places have none. What the game does there isn't known.
- **The city decides the faces.** `map.zon` says which city a place belongs to. Liberty, Carcer, Vice City, Cottonmouth and Bullworth have people of their own; all but Bullworth have cars of their own.
- **The kind can't be guessed from the buildings:** a test got 38 of 166 zones right. So a new area takes the kind of the neighbourhood it copies.

| Kind of zone | People, noon and night | Cars, noon and night |
|---|---:|---:|
| Business | 60, 6 | 60, 10 |
| Shopping | 60, 20 | 40, 20 |
| Average or rich homes | 50, 10 | 50, 10 |
| Poor homes | 40, 12 | 30, 10 |
| Industry | 30, 8 | 30, 10 |
| Beach | 60, 4 | 50, 4 |
| Busy entertainment | 40, 60 | 40, 60 |
| Countryside | 10, 4 | 20, 12 |
| Desert | 12, 4 | 12, 12 |

Traffic points nearly always let cars (95% to 100%) and walkers (85% to 100%) appear, so there is nothing to tune.

## Look and light

- **Ground has its light painted in,** a day and a night value. Roads are 77 to 164 by day (of 255) and usually 24 to 41 by night. New ground needs the values of the city it copies; the drafts carry them.
- **Three exceptions:** Upstate Liberty is as bright by night as by day, Bullworth is dark by day and bright by night, and Vice City has nearly one value for all ground.
- **Light under lamps is painted only in San Fierro** (63 under a lamp, 45 between). Elsewhere the lamp's own glow does it: orange for `lamppost1` to `3` and `mlamppost`, white for `streetlamp1` and `2`. Nearly every lamp model has a light; there is nothing to add.
- **Colours next to each other follow no rule of their own.** In most cities neighbours differ as much as any two buildings of the district. Only in Independence, Cottonmouth, Redland 05 and Jackalope are they closer. Copying the neighbourhood is enough.
- **Signs, roof parts and night lights belong to their building.** 39% of the buildings in Vice City carry some, 26% in Los Santos and Las Venturas, 21% or less elsewhere. `data/city-rules/building_parts.json` lists them for 1,102 models with their exact places.
- **Night objects** show from 20 to 6 in most cases.

## Small layers

- **Sound:** nearly all sound zones are inside buildings; only 34 are outdoors. The city's sound comes from its zone, its traffic and the surface under it.
- **Surface under the ground:** it sets grip, sound, dust and the plants the game grows by itself. Usual numbers: grass 9 or 10, soil 26, dry sand 74 to 76, beach 33. Cottonmouth and three of the four Redland places leave it at 0 nearly everywhere, so nothing grows there. `data/city-rules/under.json` gives the number for 4,007 textures.
- **Zones that hide what can't be seen** (1,705 boxes outdoors) stand in seven places only: 386 in Los Santos, 344 in Vice City, none in Carcer City, Rose City or Jackalope. So they aren't needed for a city to work. Add them only where a dense centre runs slowly.
- **Doors and garages:** the 611 doors and 109 garages outdoors belong to interiors and missions, which are outside these plans.

## Layers that are easy to forget

- **Traffic stops.** Whether cars wait at a signal is set in the traffic points, not by the signal. In Liberty, Carcer, Rose City, Independence and Cottonmouth nearly every signal has it; in Los Santos, San Fierro, Las Venturas and Vice City more than half don't. `pe_paths.py` can't write it yet.
- **Parked cars:** 1.8 for each km of street in Los Santos, 5 to 7 in San Fierro, Las Venturas and Carcer City, 10 in the SA countryside. None in the other cities.
- **Far versions:** 80% of terrain pieces, 68% of roads and 53% of buildings have one.
- **Night windows:** about 40 models for each 100 buildings in Vice City and Cottonmouth, 4 to 17 in Los Santos, San Fierro, Las Venturas, Liberty and Carcer City, almost none elsewhere.
- **Place names on screen:** West city, Right city, Cape town, South-west town, Tip town, the East island towns and Argal town have no named zones yet.

## How sure this is

- **Measured:** everything above, from the original files.
- **Tested:** the checker built from these rules was run on 16 original districts it should accept. They keep 235 of 244 rules, 96%. So about 1 in 25 warnings is a false alarm.
- **Our two finished regions under the same check:** Los Santos extension 65 of 72, Vice City island 69 of 91. Both lack signals and wire poles. Vice City also lacks hydrants, road signs, benches, skips and rubbish, and repeats the same buildings too often in six areas. The Los Santos extension repeats too much in three.
- **Looked at by eye:** every building model the planner may use (2,128). 338 turned out to be signs, tanks, bridge legs, half buildings and the like. They are listed in `config/not_buildings.json` and never planned.
- **Unknown:** what the game does in a zone without a kind.
- **Incomplete:** a few special places lack some ground in the survey: Liberty's park, Vice City's park and golf course, Rose City's golf course, Independence's trailer park and the quarry. Check the piece list before copying one.
- **Not measured:** interiors and missions. They aren't part of the approved plan.
- **Weak:** gaps and block sizes where a kind has too few examples are left blank rather than guessed.

## Measuring again

Only needed if a tool in `tools/city-rules` changes; the original game doesn't. `textures`, `lots`, `streets`, `feet`, `objects`, `lot_rules`, `blocks_rules`, `junctions`, `form`, `sources`, `country`, `hidden`, `district_things`, `yards`, `special`, `open_blocks`, `people`, `looks` and `under` each write one file to `data/city-rules`. `yards`, `looks` and `under` take several minutes each. `rulebook.py` then joins them into `config/city_rules.json`.
