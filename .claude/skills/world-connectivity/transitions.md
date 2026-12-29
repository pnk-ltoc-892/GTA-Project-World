# Where roads meet, and what stays away from them

Measured at 1,800 places of the original game (`tools/city-rules/transitions.py`; real places in `data/city-rules/transitions.json`) **[M]**, with the owner's rules of 2026-12-28 **[O]**. Scripts read `config/road_transitions.json` and `config/object_rules.json`; change the numbers there, not here.

## One road goes on as another
| From, to | Width changes over | Surface changes | Edge |
|---|---:|---|---|
| Highway, road | 45 | At the next junction after the change of width | Middle strip runs out; side walls end where the road is under 2.6 above the ground |
| Highway, street | 20 | At the first junction of the city | Pavement begins over 20 |
| Road, street | 20 | At the first junction of the town, never in the middle of a straight | Pavement and kerb grow out of the ground over 12 to 16 |
| Road, track | 12 | Hard change on the line of the road's edge | None |
| Street, track | 12 | Hard change at the back of the pavement, kerb lowered | Pavement ends 6 before the track |

Half of the length lies on each side of the meeting point. There is never a step in height.

## A side road joins
| Side, through road | Usual angle | Wider at the mouth | Form |
|---|---:|---:|---|
| Highway, highway | 24 to 58 | 15 | On the level with slip lanes, or one over the other with four close ramps |
| Road, highway | 28 to 89 | 30 | Square with a slip lane, or an underpass. No traffic light |
| Road, road | 29 to 89 | 20 | Square, or a fork that leaves gently |
| Street, road | 89 to 90 | 4 | Square; the through road keeps its surface |
| Street, street | 84 to 90 | 6 | Square, rounded corners, crossings |
| Track, road | 81 to 90 | 2 | Square, dirt up to the road's edge |
| Track, track | 47 to 88 | 8 | Any angle |

**Landing:** the last 20 before any junction are nearly level, at most 4.5%.

## Interchanges [O]
- No stars and no cloverleafs. `tools/pe_interchange.py` makes a **diamond** where two highways cross (about 50 by 280) and a **fork** where one ends on another.
- A star drawn inside a city goes: the highway narrows into the main street, and the freed ground becomes blocks.

## No objects near roads [O]
- Objects are placed only after the roads of that place are final.
- No tree within 20 of a highway or ramp, 15 of a bridge, 5 of a country road. The other kinds are in `config/object_rules.json`.
- The whole ground of an interchange and 25 around it stays free, except for its own lamps and signs.
- Nothing from 3 below a deck to 6 above it, and nothing in the 5 above any lane.
- Ask `Zones` in `tools/pe_clear_zones.py` before placing; check with `tools/pe_object_clear.py <area>` afterwards.
