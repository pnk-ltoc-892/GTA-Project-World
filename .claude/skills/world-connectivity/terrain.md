# Meeting the terrain

The most important file here. Based on about 116,000 cross-sections of original roads.

## The one rule that matters
**The ground is cut to the road's edge and shares it.** [M]
- Where a road's own model ends at its edge, the join has no step and no gap in 94% of cases on roads, 93% on highways and 99% on tracks.
- Ordinary roads and streets almost never have ground hidden beneath them (2% and 1%); tracks have none. Don't lay a road on top of finished terrain: remove the ground under it and stitch the rest to its edge.
- Exception: 9% of highway length at ground level has ground 1 to 2 below the deck. That is mostly raised highway over wet or low land: Cottonmouth (9568, -4994), Redland 06 (13338, -3349), Vice City.

Why [I]: two surfaces at nearly the same height flicker, and a gap shows sky or drops the player through the world.

## How the ground lies beside a road [M]
Share of ground-level length, comparing the ground 20 out with the road edge (level means within 1.5):

| | Level | One side up | One side down | Hillside | Cut | Fill |
|---|---|---|---|---|---|---|
| Highway | 20% | 17% | 11% | 4% | 7% | 4% |
| Road | 29% | 18% | 10% | 7% | 5% | 3% |
| Track | 20% | 21% | 10% | 20% | 7% | 3% |
| Street | 38% | 5% | 4% | 1% | 1% | 1% |

The rest could not be measured 20 out on both sides (a wall, building or water is closer). Deep cuts and high fills are rare: routes mostly follow land that already suits them.

## Banks [M]
| | Middle half of banks | Steep 5% |
|---|---|---|
| Highway | 11 to 28% | above 64% |
| Road | 11 to 32% | above 96% |
| Track | 13 to 46% | above 126% |
| Street, beyond the pavement | 12 to 29% | above 77% |

- The bank starts **at the edge**, with no flat shoulder in most places: 1 out from a highway in a cut the ground is already rising at about 17%.
- It keeps about the same slope to 20 out, then eases: in highway cuts 17% near the road, 11% between 20 and 40 out.
- Several facets, not one flat plane. Example of a cut: (616, -695). Fill: (11947, 5479).

## Recipes
**Level or rolling.** Lay the road on the land, and move the ground's edge points to the road's height. Verge within 0.3 of the road over the first 3 units.

**Hillside.** The road is a level shelf. Uphill bank 9 to 26%, downhill 8 to 19% close to a highway; steeper on roads. Real places: highway (11921, 566), road (-866, 1066), track (-2742, -1360).

**Cut.** Both banks rise from the edge at 10 to 27%. Real places: highway (12663, -3484), road (616, -695), track (3489, 1332).

**Fill.** Both banks fall from the edge at 9 to 28%. Real place: highway (11947, 5479).

**Hill road with a lip.** On steep drops San Andreas adds a verge about 5 wide and 0.28 higher than the road, then the slope: (-1871, -2580). It hides the drop and holds the car on. Good for mountain roads.

**Street on a hillside.** Kerb and 5-wide pavement stay level with the street on both sides, and the slope or a wall starts behind the pavement: (-2156, -492).

**Track.** Same as a road, but the shelf is narrower, may tilt sideways (up to 11% in one track in ten), and the banks may be nearly cliffs: (-2711, -1268).

**Railway.** The ballast strip is level with the rail top and the ground meets it within 0.3 for 5 out in the middle half of cases. Banks are gentler than on roads: 20 out, half of the ground is within about 1 of the track.

## Slope along the route [M]
- Change of slope over 50 units: highway up to 4% in nine cases of ten, road 8%, street 6%, track 14%.
- Mesh pieces along the road are 5 to 17 long; use short pieces on crests, dips and curves.
- Unevenness over 20 units: highway 0.03, road 0.07, track 0.14 (90% of places). Tracks are about twice as rough as roads, not wildly bumpy: hills make them fun, not noise.
- **Curves are not banked** on any type. The middle value is flat, and the outer edge is lowered nearly as often as raised.

## Choosing cut, fill, bridge or tunnel [I]
1. Follow the contour if the map line allows it.
2. Shape the ground up to about 6 high or deep, with banks under 30%.
3. Deeper than that, or over water: bridge. Original road bridges stand 6 to 43 high, with a middle value of 14.
4. A ridge higher than about 12 above the route, or a grey line on the map: tunnel.
5. Reshape only as far as the bank needs, then return to our terrain within about 40.

## Checks for every built section
- No step above 0.05 and no gap above 0.05 between road and ground, except a kerb or a wall.
- One surface only under each point of the road, apart from bridges.
- Collision equals the drawn surface. In 330 sampled places the difference was 0 in the middle, 0.12 at worst 5% [M].
- Banks inside the table above, unless the map shows a cliff.
