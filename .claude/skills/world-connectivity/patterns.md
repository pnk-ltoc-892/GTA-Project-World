# Pattern library

Locations are x, y in the original game. All figures are measured [M] unless marked [I]. Pictures: `data/road-network/pictures/examples/`.

## City streets
| Pattern | Measurements | Real places |
|---|---|---|
| Standard street | 10 wide, two lanes of 5, kerb 0.15, pavement 5 each side | (1720, -1594), (-2400, 900), (10619, -10714) |
| Main street | 15 to 20 wide, same kerb and pavement | (2146, 2074), (-2247, 6435) |
| Hill street | Straight, up to 25% (San Fierro 36%), pavement follows the slope, walls or steps behind it | (-2156, -492), (1740, -896) |
| Raised street | On piers or walls, 6 to 45 high | (1722, -1082), (13710, 7574) |
| Loop or forecourt | One-way loop, 10 wide, at airports and hotels | (1451, -2368) |

- Blocks: 50 to 128 between junctions (middle 80). Las Venturas 40 to 121, Liberty City 75 to 175.
- Two thirds of streets are level. Hills are taken straight up, with level junctions.
- Pedestrian paths run along 90% of streets, about 2.5 from the kerb. Lamps: 17 per km, 22 apart, at the kerb line.
- The back of the pavement meets the building plot flush in 83% of cases; elsewhere a wall or step of 0.1 to 1.5 stands there.

## Country roads
| Pattern | Measurements | Real places |
|---|---|---|
| Two-lane road | 10 to 12 wide, flush verge | (-2872, -888), (-2282, 2676) |
| Wide road | 20 wide, two lanes with broad edges | (616, -695), (3029, 2565) |
| Mountain road with lip | 12 wide, verge 5 wide and 0.28 high, then the drop | (-1871, -2580) |
| Hairpins | Turns of 150 degrees or more within 110 units, at the usual width of 10 to 12; radius rarely under 18 | (-724, -1288), (606, -528), (70, 7460) |

- No kerb on 90% of country roads. In cities 20% of roads without a pavement still have a kerb.
- Slope: half under 2%, one in ten above 11%.
- Pedestrian paths along 21%. Lamps 3 per km, near junctions and houses.

## Highways
| Pattern | Measurements | Real places |
|---|---|---|
| Single carriageway | 10 to 15 wide | (-2750, 2733), (-781, 4728) |
| Divided, on one surface | 25 to 35 wide, with a painted or raised middle | (12663, -3484), (11947, 5479) |
| Two separate carriageways | Centres 15 to 21 apart, level with each other within 0.5 | (-2388, 7624), (-1586, 4920) |
| Raised through a city | On piers 10 to 20 high | (-1988, 6617), (10010, 9620) |
| Causeway over wet land | Deck 1 to 2 above the ground | (9568, -4994) |

- 20% of highway length in cities is raised, 10% outside. Raise it where it crosses the street grid; keep it on the ground elsewhere.
- Highways go round or over a city, and meet its streets by ramps. They don't run through the grid on one level.
- Traffic keeps right. Lamps 2 per km. Almost no pavements.

## Off-road tracks
| Pattern | Measurements | Real places |
|---|---|---|
| Mountain trail | 6 to 8 wide, climbs above 26% in places, near-cliff banks, winds up to twice the straight distance | (-2520, -1980), (-2742, -1360); the trail starting at (-2521, -1718) is 3 km long and rises 263 |
| Trail hairpin | 5 to 6 wide, turning back within 65 to 110 units | (-2460, -1735), (-973, 1419) |
| Hill track | 8 to 13 wide, 5 to 15% | (-1544, 2364), (-992, 4404) |
| Flat desert or farm track | 6 to 10 wide, nearly level | (-66, 1820), (-635, 4193) |
| Causeway track in wetland | 6.1 wide, mostly level, ground falls away gently on both sides | (12917, -3852), (13007, -5598) |
| Boardwalk over water | `woodboards1`, 6.1 wide, up to 5 above the ground | (12788, -4460) |
| Snow and high mountain | `sw_dirttrack`, 11 to 14 wide, at heights around 230 | (3734, 6165) |

- **Many tracks have no traffic path:** `vcldirtroad`, `cyedirtroad` and `argaldiroad` pieces are laid as scenery. Look for the surface, not for traffic points.
- Lay tracks as one strip through the terrain, 7 to 18 per mesh piece, with side tilt under 11%.
- Climb across the slope rather than straight up it. Hill tracks often have few reversals: they climb steadily [M], with crests every 100 to 200 on rough ones.
- For the snowfield, only a few snow tracks can be read. Combine `sw_dirttrack` and `dirttracksgrass256tosnow` (3194, 6103) with the mountain trail's shape [I].

## Railways
| Pattern | Measurements | Real places |
|---|---|---|
| Main line, one track | Texture strip 7 wide with ballast verge | (-245, 4165), (252, 4358) |
| Main line, two tracks | About 14 wide; the paths run 7 apart | (-892, 3842) |
| Yard | Tracks split from the main line on gentle curves into sheds | (803, 4931) |
| Rail bridge | `railbridge..._sfse` steel bridge, `conrailbridge` | (-1368, 682), (6746, 3356) |
| Rail tunnel | Portal piece in the hillside; ceiling 5.4 above the rails | (700, 4758) |
| Tram in the street | Rails set flush in the road, radius down to 19 | (-2265, 765), (10833, -5291) |
| Subway | Ceiling 5.1 to 5.4, platform about 1.2 high | (10997, 8840), (15146, 7756) |
| Elevated | On a steel deck, radius 30 or more | (15281, 8049), (10344, 10106) |

- Main line slope: half under 2%, 90% under 10%, with a few short steep parts of 17%. For new lines aim under 5% [I].
- Main line curves: 83 or more, usually 155 to 270.
- **Rail outside San Andreas has track but no train path.** Cheyenne/Frostwater, Redland 05, Jackalope, Cottonmouth, Rose City and others have `ws_traintrax1` track that no train uses.
- Train paths are text files of points in `data/Paths/tracks*.dat`: first line the count, then x, y, z and a station mark (1 = stop). Points sit on the rail surface (within 0.01 as a rule), 11 to 19 apart. San Andreas's loop is 18.1 km with 6 stations.
- Stations: platforms 2 to 7 from the track centre and 0.5 to 1.5 high; the track is straight and level there.

## Bridges
| Pattern | Measurements | Real places |
|---|---|---|
| Long sea bridge | 10 to 24 wide, 14 to 19 above the water, climbing 5 to 9% to the middle | (14689, -8414), (14857, -6397), (15318, -6512) |
| Lift bridge | Two decks 6.3 wide, 19 high | (14625, -7450) |
| Valley or river bridge | 40 to 100 long, 9 to 21 high | (2160, 323), (1876, -64), (3734, 565) |
| Overpass | 28 to 70 long, 7 to 12 high | (12663, -3484) |
| Viaduct | Hundreds of units on piers | (-1889, -570), (10010, 9620) |

- Deck 1 to 3 thick. Piers about every 25 to 60. About half of raised sections have no pier: short spans, or walls instead.
- Parapet, rail or pavement on both sides.
- **Both ends meet land that is already level with the deck:** 8 out from the first ground link, the land is between 1.4 below and level on highways. Build the bank up to the deck, then continue the road.
- Decks are mostly level or gently arched: three quarters stay under 4.5% on highways and 11% on roads.

## Tunnels
| Pattern | Measurements | Real places |
|---|---|---|
| City road tunnel | 18 wide, ceiling 5 to 5.4 | (14473, 8284), (14875, 8371) |
| Highway underpass | 25 wide, ceiling 6 | (7688, 441) |
| Hill tunnel | 20 wide, ceiling 6.5, 336 long | (-2229, 6316) |
| Large highway tunnel | 32 wide, ceiling 10.8 | (16142, 11986) |

- Length 50 to 426, middle 101. Slope under 10% in three of four.
- The ceiling is 5 to 11 above the road, usually 6 to 9. Use at least 6.
- The hill's ground stops at the portal. The portal piece covers the cut, and the road surface runs through unbroken.

## Signs, lamps and paths
- Lamps stand at the edge: 0.1 to 1.8 outside it as a rule.
- Traffic points lie on the road's centre line, 8 to 14 apart on streets and roads, 10 to 16 on highways, at the height of the surface. Lanes are 5 wide.
- Road type flags: ordinary `0x1000`, highway `0x2000`; tracks mostly carry `0xf1120` (few cars).
- GPS data is a separate file (`pecore_gps_graph.pegg`). Its header gives 147,175 points and 253,962 links; the rest is not decoded.
