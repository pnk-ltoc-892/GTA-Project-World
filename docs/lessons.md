# Lessons: what works and what doesn't

The owner asked on 2026-12-27 to keep this while building region by region, so each region profits from the ones before.

## How to use it

- **Before a region or a new tool:** read the topics it touches. Don't try again what is listed as not working, unless the reason no longer holds.
- **While building:** add an entry as soon as something is proven or fails. Don't wait for the end; a session can stop at any time.
- **After a region:** fill in its row under "Region by region", merge entries that say the same, and correct entries that proved wrong.
- **An entry** says what was done, what happened and why, and where it was seen. Mark it "seen in game", "measured" or "guess". Failures count as much as successes.
- **If a lesson is a fixed rule,** also put it where it is applied: the tool's check, its settings, or the `world-connectivity` skill.
- **Not here:** faults at one place go to [KNOWN_ISSUES.md](../KNOWN_ISSUES.md), the state of the work to [SESSION_HANDOVER.md](SESSION_HANDOVER.md), and the owner's rules to [direction.md](direction.md).

Terrain and water lessons from before this file are in [SESSION_HANDOVER.md](SESSION_HANDOVER.md) and [terrain_toolkit.md](terrain_toolkit.md).

## Region by region

| Region | Worked well | Didn't work | Do differently next time |
|---|---|---|---|
| Road pilot beside Los Santos, 2026-12-27 | Cutting roads into the installed ground; checking by script before the game | Driving late: only then did walkers on the ramps show up | Plan crossings with the old promenade and its walkers from the start |
| 1. Los Santos extension, 2026-12-27 | The traffic test first; the second city, copied as rows of real neighbours with their ground; checks that find floating, sunk or overlapping buildings before the game | Single buildings picked by size looked random and the owner refused them; one yard surface for a plot; land outside the street-ringed plots was missed at first | Compare the Real-map with the pause map before the first install, and look at every surface texture before using it |

## Roads

| Works | Doesn't work | Proof |
|---|---|---|
| Cut the road into the ground plan and replace only the touched tiles | Laying road pieces on top of the ground: they flicker, and ground pokes through | Pilot, measured and seen in game |
| Join mapped points closer than 7 units into one junction | Keeping them apart: surfaces overlap and the cut fails | Pilot, measured |
| Banks that widen with their height | A fixed bank 3 wide: up to 4.4 high on steep ground | Dry run, measured |
| Trace from the corrected map picture | The old picture: 20 to 130 units off in some areas | Seen in game |
| Keep the map lines an area was built from (`lines.json`) | Reading them again from the viewer: names change once a road is built | Pilot |
| The original bridge `cs_roadbridge04` for spans of about 80 | | Two of three driven in game |

Not proven yet: steep hills, cuts into original ground, long or curved bridges, tunnels, interchanges, rails.

## City, buildings and objects

**The first city of region 1 was refused by the owner on 2026-12-27:** 133 of 182 buildings were picked one by one from a shuffled list. Buildings are now copied as rows of real neighbours. Rows below that mention whole blocks, approved lists or single buildings describe the old method.

| Works | Doesn't work | Proof |
|---|---|---|
| Read Vice City's models through their draw list (`true_materials` in `pe_wetland.py`), and count road pieces the survey files as "detail layer" or "interior" (`also` in `config/neighbourhoods.json`) | Reading the triangle list: it names one material for the whole model, so streets looked like pavement and only 121 lots were found instead of 346. Check a new city's street textures first | Measured 2026-12-28; Los Santos reads the same as before |
| Copying **lots in their original order** along one street: house, garage, fences, plants and ground together (`pe_neighbourhoods.py`, `pe_neighbourhood_plan.py`) | Choosing buildings by size and type: a mansion's garage stood alone seven times, and one plot mixed 11 districts | Owner's look, then measured |
| One real neighbourhood for each area, set in `config/region_builds.json` | One list of "homes" for the whole city | Owner's look, 2026-12-27 |
| Finding the front of **each placed copy** by its way to the original roadway | One front side for each model: for 89 of 182 buildings, copies disagreed | Measured |
| Cutting the original ground out with its light and laying it on our terrain (`pe_yard_ground.py`) | One surface for a whole plot | Seen from above beside the original |
| Checks that ask whether something belongs there | Checks for floating and overlapping only: all passed on the refused city | Region 1 |
| A plan page beside the real places (`pe_plan_page.py`) before building | Judging by numbers | Region 1 |
| Letting hand-drawn plot outlines overlap the pavement | Outlines that stop short of it: no lot fits | Seaside, region 1 |
| Look at a picture of each suggested building before using it | Trusting the type alone: about 15 of 120 were bridges, signs or tanks | Survey sample |
| Whole finished blocks fit most empty ones: 779 of 937 by size | Choosing 2,630 buildings one by one from 950 models takes far longer | Measured, not built yet |
| Looking once at every possible building of a city on picture sheets (347 for Los Santos) and keeping an approved list in `config/region_builds.json` | Leaving out bad ones as they turn up: hillside houses on stilts, trailers and story houses kept coming | Region 1, 2026-12-27 |
| Taking plots from the edges of the built streets, plus outlines by hand for land that streets don't close in | Only the closed plots: the seaside and the south-west block were missed until the Real-map was compared with the pause map | Region 1, 2026-12-27 |
| Copying houses only from places where their floor is near their street's height | Copies from hillsides: buried 8 to 10 deep or floating | Found by the check, 2026-12-27 |
| Yard surfaces on exactly the ground triangles inside a plot, taken out of the ground tile | | Measured: area matches, tiles otherwise byte for byte |
| Single buildings along the street after block copying | Relying on whole blocks: our plots are irregular, so usually only 1 to 5 buildings of a block fit | Region 1, measured |
| Looking at a texture before using it for a yard | Trusting its name: `sjmhoodlawn41` is cracked concrete | Seen in game 2026-12-27 |
| Grass beside a dirt track | Bare dirt beside it: the track can't be seen | Seen in game 2026-12-27 |
| Run the survey steps one at a time | Overlapping runs: they overwrite `blocks.json` | Happened 2026-12-27 |

## Traffic and pedestrians

Tool: `tools/pe_paths.py`; streets are listed in `config/paths.json`. `tools/game-check/traffic.py` counts who moves.

| Works | Doesn't work | Proof |
|---|---|---|
| Writing new points into `paths.img`, rebuilt from the original each time; undo is byte for byte | | 95 points on one street, seen in game 2026-12-27: 17 people on foot and about 9 cars, both ways, keeping right |
| Starting in tile 1956 (x 3000 to 3750, y -1500 to -750), which was empty | | Measured; no original point was touched |
| Points every 16 for cars and 12 for walkers, on the built surface; walks 7.5 from the middle | | Seen in game |
| Leaving out people who sit in cars when counting walkers | Counting every person: drivers looked like walkers | First count, 2026-12-27 |

| Joining our points to the old network at the four road joins | | Seen at one join (2890, -1137): a car drove from our street into Los Santos. The other three are checked by script only |
| One-way highway sides set in `config/paths.json` | | Both directions measured in game, 2026-12-27 |

Not proven yet: more than one lane each way, and signals. In tiles that already have points, new vehicle points move the numbers of the old walking points; the tool renumbers their links, tested by script only.

## Placing buildings

| Works | Doesn't work | Proof |
|---|---|---|
| Choosing each lot by comparing the shape of its original ground with ours, then fitting the rest with a terrace that has the original slope | Choosing by width and order, and looking at the ground afterwards: 25 of 183 buildings had walls ending in the air | Region 1, 2026-12-27 |
| A terrace level with the street in front, cut into the hill behind | A flat terrace raised to the highest point: steps too high, most houses refused | Region 1, 2026-12-27 |
| Looking level at each building from four sides (`pe_building_sound.py`). Walls are not drawn from behind, so buildings that leaned on a neighbour are open there | Trusting the outline: 12 of 183 had an open side | Region 1, 2026-12-27 |
| Planning each plot's ground for the place, from a short list of solid textures | Cutting it from around the original house: 73 textures in one city, with pieces of road and hedge among them | Region 1, 2026-12-28 |
| Drawing fences along the plot's own edges, as the original game does in its ground models | Copying fence objects with the house: they stand at odd places | Region 1, 2026-12-28 |
| Measuring heights on the finished ground, after the roads are cut in | The terrain before the roads: up to 0.35 off beside pavements | Region 1, 2026-12-28 |
| One decision for each border: the whole fence line, or none | Leaving out single pieces beside a neighbour's fence: 17 loose stubs | Region 1, 2026-12-28 |
| Building in layers and testing each pair (`pe_layers.py`) | Placing trees and lamps without looking at fences and drives: 16 clashes | Region 1, 2026-12-28 |
| Refusing places on a bend | One straight house across a bend: it stands askew | Region 1, 2026-12-27 |
| Testing every building again when all neighbours stand, and replacing the ones that fail | Testing only at the moment of placing: a later terrace changed the ground beside 4 buildings | Region 1, 2026-12-27 |
| Leaving out overhead wires, traffic lights and anything that hung on something not copied | Copying every object of a lot: wires and a bridge barrier floated | Region 1, 2026-12-27 |

## Checking in game

| Works | Doesn't work | Proof |
|---|---|---|
| `begin <pid>` when the intro or menu is showing | Sending keys at once after "still loading" | 2026-12-27 |
| Calling up a car with a phrase without a B | Old cheat codes; phrases with a B freeze the player | 2026-12-27 |
| Restarting the game when teleports land in the wrong place | Trying again and again in the same game | 2026-12-27 |
| Ending the automatic drive before a road's end | Turning round at the end: it drove into the river | 2026-12-27 |
| Logging position and car health all the way | Pausing the log for a picture: the cause of a knock was lost | 2026-12-27 |

## Working method

| Works | Doesn't work | Proof |
|---|---|---|
| Independent checks side by side in one command | Long single commands | Whole project |
| Looking in game | Drawing textured city views with `pe_preview.py` in several processes: no picture after five minutes, and it slowed everything else | Region 1, 2026-12-27 |
| Waiting for an install to end before the next step | Watching for text in its log | North, 2026-12-26 |
| Undoing a release, comparing every file, then installing again | Assuming that undo works | Map picture and pilot |
