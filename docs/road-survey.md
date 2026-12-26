# Road and rail survey

Status on 2026-12-26: **step 1 (learn) and step 2 (skill and test) are done.** Step 3, the survey of what is missing, waits for the owner's approval. No road has been built and no game file changed.

## What the original game taught us
Measured on 136,902 road links; 125,803 of them (92%) have a road surface we can read.

1. **The ground is cut to the road's edge and shares it.** Nothing overlaps and nothing gaps, on 93 to 99% of roads, highways and tracks.
2. **Banks start at the road's edge** and rise or fall at about 10 to 30%, or up to 46% beside tracks.
3. **Routes follow land that suits them.** Deep cuts and high fills are rare: 3 to 7% each.
4. **Curves are flat**, not banked.
5. **T-junctions are four times as common as crossroads.** Arms meet near right angles, at one height.
6. **Highways don't cross on one level.** Ramps 130 to 230 long join them to ordinary roads.
7. **Tracks get their fun from climbs and curves**, not from rough ground.
8. **Most rail outside San Andreas is only drawn.** No train path runs on it. Many tracks have no traffic path either.

## The skill
In `.claude/skills/world-connectivity/`. Start with `SKILL.md`. Every rule is marked as measured or inferred. Your rule comes first: continue the surface of the road a new one grows from, and use only existing surfaces for standalone networks. `surfaces.md` lists the surfaces, their widths, and which ones really meet.

## Test results

| Round | Right | Note |
|---|---|---|
| 1: 25 unseen places | 184 of 220 (84%) | |
| 2: 25 new unseen places, after corrections | 192 of 223 (86%) | 2 places could not be measured |
| Comparison: using another place's prediction | 62% | Many rules hold almost everywhere |

- **Good at:** road type, surface, width and kerbs, all far better than the comparison.
- **Weak at:** the back edge of city pavements, and the exact slope of a bank.
- **Thin evidence:** bridges, rail and tracks had only 2 or 3 test places each per round.

Corrections after round 2 have not been tested on new places. Full list: `mistakes.md` in the skill.

## Pictures of original examples
| | |
|---|---|
| Roads and streets | [roads.png](road-progress/examples/roads.png) |
| Junctions and road changes | [links.png](road-progress/examples/links.png) |
| Rail and interchanges | [rail_and_interchanges.png](road-progress/examples/rail_and_interchanges.png) |
| Slices through roads and ground. Rows: highway, road, track, street. Columns: cut, fill, hillside | [cross_sections.png](road-progress/examples/cross_sections.png) |

## What the files can't tell us
- How it feels and behaves in the game. Nothing was launched.
- 196 original models our reader can't open, including some snow tracks.
- The GPS route file: only its header is understood. New roads won't show GPS routes until it is decoded.
- Why the makers chose something. Those reasons are our own reading.
- Redland 03, Redland 02 and the unzoned areas: few readable roads.

## Running it again
```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/road-survey/check.py    # checks the data and the skill, about 30 seconds
```
Results are in `data/road-network/`. Git ignores `data/`, `.claude/` and the pictures at present.
