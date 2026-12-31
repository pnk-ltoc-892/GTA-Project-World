# Finish the whole map: terrain, connected roads, objects

## Context

Basin town is built, on the map and pushed (`1f979dd`). The map looks more finished than it is: 205 town blocks are still bare, 85 large ones hold only one or two buildings, and paved roads end in nowhere in many places. The owner wants this closed with quick patches. The next stop is the finished, updated map.

**Decided by the owner (2026-12-31):**
- **Railways are out of scope.** Focus: complete terrain, road connections and objects on the whole map.
- **No paved (black) road may end in nowhere:** it joins another road or loops round. **Dirt tracks may end.**
- **Quick patches, no long installs.** What was approved stays; the way of building is right.
- The sea round the removed regions is **not** part of these rounds (owner, later the same day); it waits. Commit after each finished round, no push. Merge only after the owner's look.

## What is left (kept regions)

| Part | Amount |
|---|---|
| Paved roads ending in nowhere | About 256 places more than 60 from the next road (196 country roads, 52 streets, 8 highways and ramps). About 850 more ends lie within 60 of another road; most are probably only gaps in the map's lines. A quick count from the map data; round 1 checks each |
| Paved roads still pink | About 37 km; part of it are old plan lines nobody needs |
| Dirt tracks still pink | About 73 km; only those worth having are built, the rest leaves the map |
| Services | 29 in Right city (its railway station waits), 12 in the Southern towns |
| Bare / thin blocks | Left city 36 / 27, Jackalope city 28 / 15, Half-built city 23 / 21, Right city 24 / 9, Redland 03 25 / 0, Vice City 10 / 0, others 59 / 13 |
| Large places | Airports, stadiums, beaches and a farm (NR27) |
| Terrain | NR49, holes in the ground (NR21, NR28, NR43), the sea |

## How it's built, and what makes it fast

**I decide, scripts calculate.** Deciding is the fast part. The runs take the time, so the plan cuts runs.

| Step | Who | Why |
|---|---|---|
| Which road joins which, where a loop goes, what is dropped | I, from the map and pictures, as one list per area | No long search by a planner, no new plan of a town |
| Which service, houses, park or car park goes on which block | I, as a list with places; the planner only where many similar houses are needed | The full `city` run takes 6 minutes for each try |
| Heights, cutting the ground, joints, fitting to the street | Scripts | Thousands of exact points; guessed ones give gaps like NR49 |
| Writing game files, checking all files | Scripts | One wrong byte and the game doesn't start |

| Run, as measured in Basin town | Before | Now |
|---|---|---|
| Installs per place | 5 of 90 seconds, 7.5 minutes | 1 of about 90 seconds |
| Long map run | 24 minutes after each place | twice in all; 1.5 minutes otherwise |
| Look in the game | 11 minutes per place | once per round, only at what is new |
| `roads` / `city` / `stage` | 1 / 6 / 3 minutes | the same, but fewer tries, as a trial area is checked first |

- **One install per round.** The layers are worked out one after the other in memory and go in as one small release. `tools/pe_patch.py` already does this for corrections (`made`, `state`, `onto`); it learns to do it for new layers.
- **While a run is going** I prepare the lists of the next round. Two heavy runs at once don't fit into the memory (`city` leaves only 1.5 GB free).
- **Nothing that stands is planned again.** No `fresh`, no rollback without asking.
- **Checks stay.** They take minutes; a fault found only in the game costs a whole new round.

## Rounds

Roads come first everywhere, as houses and objects may only follow when the roads are final.

| | Round | What happens | Hours |
|---|---|---|---|
| 0 | **Sort and prepare** | New branch `region/finish-map` from the current one. Railways leave the pink and are noted as later scope. Every other pink line, circle and house is built or dropped with a reason. Bare and thin blocks get a colour of their own. The combined install is tried with one small addition | 1–1.5 |
| 1 | **Roads on the whole map** | Every paved end, the missing streets, and `10b-rest` (188 roads and tracks, `docs/plan-services-and-north.md`), in three parts: south, middle, north. One install each, then the long map run | 2–3 |
| 2 | **Right city, Southern towns** | Trial with one service, then all 41, then free blocks, parks, and stops along the roads | 1–1.5 |
| 3 | **Left city with Lake town, Jackalope city, Half-built city** | Fill bare and thin blocks | 1.5–2 |
| 4 | **Smaller gaps** | Redland 03, 06, 07, Los Santos extension, Argal town, Anywhere City, East island towns, Vice City (own parts only), 11 houses in Carcer City | 1–1.5 |
| 5 | **Airports, stadiums, beaches, farm** | `airfield` in `tools/pe_open_blocks.py`; large buildings copied from the measured originals (`data/city-rules/special.json`). Their sites are kept free from round 0 on | 1–1.5 |
| 6 | **Terrain and small faults** | NR49, holes, blank road textures (NR20), low passage (NR12), fences and thin lines at plots (NR22, NR24), place names, parked cars, lamps (NR25, NR26, NR29) | 1–2 |
| 7 | **Sea** | **Left out of these rounds (owner, 2026-12-31).** The course is worked out (`tools/pe_sea_border.py`); it waits as later work | - |
| 8 | **Finish** | Long map run, pause map, viewer, all checks, tour through the game, records | 1 |

**Together about 11 to 17 hours of my working time.** Roads and towns (rounds 0 to 4) are done after 6.5 to 9.5 of them. An estimate from the measured run times below, with one round of corrections per place; waiting for a usage limit comes on top. The sea is the least certain, as no tool has cut one yet.

## How a paved dead end is closed

1. **Join it** to the nearest road, if the ground allows (streets up to 15%, country roads up to 13%), with a proper junction and traffic.
2. **Otherwise loop it round:** back to its own road or a neighbouring one, or a turning loop where there is something to reach, such as a farm, beach or viewpoint.
3. **Otherwise take it out of the plan**, if it isn't built yet.

- Original roads are never removed; they get a connection or a loop. A road of ours that stands is taken out only after asking.
- Ends that only look open, such as gaps in the map's lines, are corrected on the map.
- The rule goes into `docs/direction.md` and becomes a check, so no later road can break it.

## Tools to change

- **New check of paved ends** (`tools/city-rules/loose_ends.py`, with the lines from `survey` in `tools/pe_latest_map.py`): lists every paved end without a road, and proposes the joining line. Tracks are not checked.
- **`tools/pe_patch.py`, `tools/build_region.py`:** several new layers in one release; a part without blocks skips its houses.
- **`tools/pe_neighbourhood_plan.py`:** setting `"on_top_of"` closes the houses and objects that stand already.
- **Additions as parts** in `config/region_plans.json` and `config/region_settings/`: each has its own road area on the ground the finished town left behind (`worn_by` in `tools/pe_road_cut.py`), as the south was built. The trial in round 0 confirms this before anything larger.
- **`tools/city-rules/split_region.py`:** gives roads without a region to `10b-rest`.
- **`tools/pe_latest_map.py`, `tools/city-rules/gap_survey.py`:** the new colour, and railways off the pink.
- **Sea:** course from `tools/pe_sea_border.py`; reuse `tools/pe_sea_floor.py` and `tools/pe_water_release.py`; the cut through the land is new.

Each change gets a test.

## Safety

- `game/` is never touched. Building goes only through the installer into the working copy.
- The game must be closed while I install. **Please tell me before you open it during the run**, as I also start it for my own checks. The viewer is closed during heavy steps.
- **I stop and ask only if** something approved would have to go, a rollback is needed, or the sea would take more than planned.
- What can't be built well is written into `KNOWN_ISSUES.md` with its reason, never quietly left out.

## Verification

- **Each round:** `roads`, `city` and `stage` pass; nothing lost: 0; no standing house moved (`city.json` compared before and after); no object on a road; traffic tried with `pe_paths.py dry-run`; `tools/pe_baseline_verify.py`; engine limits (162,236 of 300,000 objects today); `tools/pe_run_tests.py`; my own look in the game without a crash.
- **The map is complete when:**
  - no paved road in the kept regions ends in nowhere: 0 in the new check,
  - no pink is left (railways are listed as later scope and not drawn pink),
  - every town block is built, a park or car park, or has a written reason,
  - no hole in the ground is left that a player can fall through,
  - all kept towns that are meant to have a road link hang on one network, and no land joins the removed regions,
  - viewer and pause map show the same picture and match what is built.
- **Then** the owner gets the viewer address, places to look at in the game, and the list of what was dropped and why.
