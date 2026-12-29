# Reading the pause map

**The pause map is a guide, not a requirement** (owner, 2026-12-28). It says what a line is and which places it connects. Its course, its shape and, for about a quarter of the smaller roads, whether it is built at all are decided by the plan: `config/region_plans.json` and "New map" in the viewer.

Rules from the owner (2026-12-27) unless marked [M] measured or [I] inferred. They decide what a line **is** before anything is built. The scripts that apply them are `trace_map.py`, `missing.py`, `patches.py` and `trails.py` in `tools/road-survey/`, and `tools/pe_map_classify.py`.

## What each mark means
| On the map | What it is |
|---|---|
| Thick or double black line | Highway |
| Thin black line | Ordinary road |
| **Dark red line** | Railway, and nothing else is |
| Brown line of any shade, or grey in the snowfield | Off-road track. The shade shifts with the ground: reddish on rock, olive on grass, nearly black-brown in places [M] |
| Wide brown band that keeps its width | Also an off-road track, only wider |
| Brown patch, light or dark | Off-road area: open dirt ground to drive on. It is built too |
| Dark brown, black or pale strip between two banks | Bridge |
| Grey line that carries on a road or railway | Tunnel |
| Straight black band with a pure white centre line | Airport runway [M]. A pale sandy gap between two black lines is a divided highway |
| Star or clover of curved lines where highways meet | Highway interchange; the drawn shape is not copied, see [transitions.md](transitions.md) |

## Rules
1. **Railways are dark red.** They run in long stretches with few turns and often lie beside a road. A line that bends sharply or keeps meeting junctions is a road. Where two railway ends face each other, a tunnel joins them, even if the map draws none.
2. **Lines carry on.** Before calling an end a dead end, look across the water, strip or gap. If the network goes on there and something is drawn between, that is a bridge, and both sides are one road.
3. **Highways carry on.** A short piece belongs to a highway near it, or it is the kind of road around it. A highway never starts and stops in the middle of a town.
   Both halves of a divided highway have the same type.
4. **Interchanges are a special case of highway.** Plan each one as a whole: its ramps, levels and joins together, never as loose roads.
5. **Runways are their own type.** Never join them to a highway.
6. **Bridges and tunnels are works of their own.** Build each together with the road it carries, so that the road is complete.
   - The map leaves some tunnels out. Where the game's traffic runs underground between two road ends, they are joined, for example the undersea road between the islands at (13650, 665) and (14150, 1200).
7. **San Andreas is complete**, off-road network and Mount Chiliad included. San Andreas means the whole state at the bottom left (x and y from -3000 to 3000): three cities and the country between them. If a rule finds something missing there, suspect the rule. Use it as the test for every new rule.
8. **A built road can still be unfinished**: see [mistakes.md](mistakes.md) and the viewer's orange marks.

## Tracing brown lines [M]
Treat all browns as one layer. Testing each shade alone breaks a trail wherever its shade changes. Faint trails are found by contrast: the line is clearly nearer to trail brown than the ground on both sides, and those two sides look alike.

## Finding tracks in the game
- About a quarter of San Andreas's track length lies on plain dirt or grass textures that also cover the hills around [M]. So finding a trail texture proves a track, but not finding one proves nothing.
- The textures that mark a trail are listed in `trails.py` (`TRAIL`). On terrain we built, where there are no trails yet, they give no false finds in 13,000 samples [M].
