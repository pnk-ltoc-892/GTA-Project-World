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
| 1. Los Santos extension | | | |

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

| Works | Doesn't work | Proof |
|---|---|---|
| Look at a picture of each suggested building before using it | Trusting the type alone: about 15 of 120 were bridges, signs or tanks | Survey sample |
| Whole finished blocks fit most empty ones: 779 of 937 by size | Choosing 2,630 buildings one by one from 950 models takes far longer | Measured, not built yet |
| Run the survey steps one at a time | Overlapping runs: they overwrite `blocks.json` | Happened 2026-12-27 |

## Traffic and pedestrians

Nothing proven yet. The first test is one pilot street.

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
| Waiting for an install to end before the next step | Watching for text in its log | North, 2026-12-26 |
| Undoing a release, comparing every file, then installing again | Assuming that undo works | Map picture and pilot |
