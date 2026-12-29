# Mistakes to avoid

## When building
Limits are measured [M]; the reasons are ours [I].

| Mistake | Do this instead |
|---|---|
| Laying a road over finished ground | Cut the ground to the road's edge and share the edge points |
| Leaving a gap or step at the verge | Keep both under 0.05. Only kerbs and walls step |
| A flat shoulder, then a sudden bank | Start the bank at the edge, in several facets |
| Raising the outside of curves | Keep curves flat; the original has no regular banking |
| Copying the nearest road's surface | Follow the road that really **connects**. Near a town edge the nearest one is often another type |
| Repeating a transition texture along a road | Use it for one piece only |
| Crossing highways on one level | Pass over with 7 to 10 between surfaces, joined by ramps |
| A junction on a slope | Bring all arms to one height, and flatten the last 20 or so units |
| One fixed width per road type | Take a width that surface already has, and widen at junctions |
| Rough, noisy tracks | Make them exciting with climbs, curves and side tilt; the surface itself is fairly smooth |
| A bridge deck ending above or below the land | Build the bank up to deck height first |
| Building a large star because the map draws one | Take the compact form; it fits the land and the objects around it |
| Planting the ground between ramps | Leave it free. Trees there come up through the decks |
| Two roads meeting with an instant change of width, height or edge | Use the lengths in [transitions.md](transitions.md) |
| Building a street twice because the map draws it twice | One street; `Net.unzip` does it when `"transitions": true` |
| Reading the original ground under water as land | Ask `tools/city-rules/water.py` first; over water it is a bridge |
| Drawing track or rail and forgetting its function | Add collision, traffic points, pedestrian points and train path as separate steps |
| Treating missing traffic points as a missing road | Many tracks and most rail outside San Andreas are drawn without paths |

## When measuring
- The traffic point is not always on the middle of the road, and some points have no road below. Always find the surface first.
- Junctions, car parks and forecourts give huge "widths" (60 or more). Leave them out when choosing a width.
- 196 original models can't be opened by our reader, including some snow tracks (`sno_dirtroad12`, `15`, `16`). An empty result there does not prove a gap.
- Redland 03 (20% measured), Unzoned (60%) and Redland 02 (73%) are thin on evidence.
- Learn from the original game only, never from roads or terrain we built.

- Test every rule on San Andreas first: it is complete, so anything "missing" there is the rule's fault.
- Don't judge a runway by its shape. A lone straight highway looks the same. Use the white centre line or the model's name (`rnway`).
- Brown comes in two shades. The darker one draws bridge strips, trails and dirt areas.

## How well this skill predicts
Places were locked before learning. Predictions were saved before measuring.

| Round | Right | Note |
|---|---|---|
| 1: 25 unseen places | 184 of 220 (84%) | 2 tracks could not be measured at first |
| Same places, after corrections | 216 of 233 (93%) | Not a fair test: the corrections came from these places |
| 2: 25 new unseen places | 192 of 223 (86%) | 2 places could not be measured |
| Comparison: another place's prediction, round 2 | 62% | Shows how much is right by default |

The rules differ in how much they prove (round 2, against the comparison):
- **Useful:** road type 84% (32%), surface 71% (3%), width 79% (41%), kerb 88% (43%), pavement 82% (49%).
- **Right, but true almost everywhere:** slope, tilt, junction angle, no hidden ground, one level, traffic lights, clearance. They are safe limits and don't tell places apart.
- **Weak:** flush seams 56% (60%). The road's own edge is flush, but behind city pavements walls and steps are common. Bank slope 87% (83%) is little better than a guess.
- **Few samples:** bridges, rail and tracks, 2 or 3 places each. Check these against a real example before building.

Corrections made after round 1: rail split into main line, tram, subway and elevated; widths given as choices for each surface; kerbs allowed on roads without pavement; scenery tracks without traffic paths measured; bridge deck and clearance ranges widened.
Corrections made after round 2, **not tested again**: seams described separately for the road edge and the back of the pavement; follow the connecting road, not the nearest; example places replaced where they did not show their pattern.
