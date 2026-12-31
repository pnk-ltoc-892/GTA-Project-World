# Central city: what the trial of 2026-12-29 showed

It ran in memory only, with the tools of that morning. Every hard check passed, but it did not resemble a big city yet:

| Finding | Do |
|---|---|
| 526 of 728 planned buildings stood | Fill more blocks; `pe_open_blocks.py` did not exist then |
| Downtown buildings 25 high at the middle, 46 in the originals | Prefer tall lots for downtown, on blocks large enough for them |
| Lamps 11 for 31 in the originals, junctions with signals 34% for 75%, benches, bus stops and wire poles also short | Mend in `pe_street_things.py`: it helps every later city |
| CR-9R063 climbs 42%, CR-P661C 14% | Move or leave out before `roads` |
| 18 original objects on new roads, mostly pier parts | Trim them |
| OR-7C4YK leads to the Northern towns, 17 ends are shared with them | Keep the heights fixed in the plan; the Northern towns fit to them later |

- Start with `fresh` (its hand decisions are in `by_hand/06-central-city.py`), then scan the old half with `pe_ground_holes.py` and `pe_blank_textures.py`, and look first at its own bridges, quays and elevated highways ([LEARNINGS.md](../../docs/LEARNINGS.md)).
- Look closely at one district of each of the four styles before all is staged.
- Not made yet: copying whole places (airport, harbour, stadium), zones and people, tunnels (here mostly for the railway), rail layer.
