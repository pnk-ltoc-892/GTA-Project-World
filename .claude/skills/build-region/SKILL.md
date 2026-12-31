---
name: build-region
description: Build or prepare a whole region of Project Eagle from its plan - roads, highways, bridges, compact interchanges, city blocks, objects, traffic - with a few commands, and repair objects or junctions in finished regions. Use when starting, continuing, checking or installing a region, when changing a region's plan or style, or when placing objects near roads.
---

# Build a region

The plan for every remaining region exists. Building is running commands, settling what they name, and looking at the result. Don't plan by hand what a script has planned.

## Before
1. `config/region_plans.json` must say `"approved": true`. Only the owner decides that. Without it only `start`, `roads` and `city` run, and nothing reaches the game.
2. Read the region's page in `docs/state/region-plans/`, and in `docs/LEARNINGS.md` the table "Planning and building whole regions".
3. One branch per region ([docs/guides/git-workflow.md](../../../docs/guides/git-workflow.md)). Commit only when the owner asks.

## Commands
`$python -B tools/build_region.py <region> <stage>`; `list` shows rounds and progress.

**One city at a time** (owner's rule): finish a city, its check in game and its corrections before running any stage of the next. The last column only says what the tools could bear.

| Stage | Does | Side by side with other regions |
|---|---|---|
| start | plans again, checks, writes `config/region_settings/<region>.json` | yes |
| fresh | new settings from the draft, with `tools/city-rules/by_hand/<region>.py`, small blocks joined, room made before junctions at bridges, roads brought near the ground, loose ends led on. Before the first `roads` | yes, but not while the same region runs `city` |
| roads | real bends from the original's roads (`pe_curves.py`, may move a line to fit), joins to original road ends, links, interchanges, highways, bridges, height over every street below a highway, cuts all roads in memory, measures and draws every joint | yes |
| city | plots, communities beside the country roads (`pe_roadside.py`: fuel, food, grocery, farms, hamlets, beach stops; first at the borders with developed regions), services checked before the houses, parks, squares, car parks, and in large cities a mall or stadium in its own block (`pe_open_blocks.py`), houses, everything along streets, country roads and highways, checks against the copied cities | yes |
| stage | writes the releases | no |
| check | objects against roads and bridges | no |
| install | only when roads, city and stage have passed since the last change: installs roads, writes and installs the city, then traffic, maps, state | no, game closed |

A step that makes something stops the stage when it fails. Checks all run and report together; put everything they name right, then run the stage once more. **Look at the pictures in `analysis/regions/<region>/look/` after `roads` and after `city`, before staging.** Before the first `roads`, copy the settings file to `config/before_curves/<region>.json` and start from it when a tool has changed. Logs: `analysis/regions/<region>/build-*.log`.

## When it stops
| Message | Do |
|---|---|
| Roads still lie on each other near x, y | Put the least needed line of those named under `"leave"` in the region's `road_areas` entry, or move its points. Never the only way into a town |
| FAIL a over b: under 5.5 free | Raise the upper line with `"over": [[[x, y], height]]`, or join them with `"from"`/`"to": "<line>"` if they meet |
| LEFT an end that meets nothing | Look at it from above. Join it by hand with a `link-` line in the highway settings, drop the road, or accept it as a viewpoint |
| "not started: these steps have not passed" | Run the stages it names again. Never go around it |
| Few buildings in a block | Uneven ground, a small block, or too few lots to copy. See "second" and "merge_blocks" in `docs/LEARNINGS.md` |
| the ground moves N at (x, y) ... beside ROAD | Find the road's height against the ground there. Hills: `"slopes"` in the area (street .15, road .13) or `"grade"` on that road; a cliff: leave the track out, or move the road's points in the by-hand file |
| a step of N between road and ground | Usually a thin ground piece; `turned` in `pe_road_cut.py` removes them. If one stays, move the road a little |
| LOOSE a raised road's end | It meets nothing, or a street 0.35 higher or lower. Give it a street to the junction, lead it to the original road named, or list it under `"open"` in the highway settings with the reason, only where a later region goes on |
| TIGHT a bridge end | No room for 26 of street before the junction. Move the junction back, or let the bridge leave at another one |
| LATER open end | Give the end a `"from"`/`"to"`: a line it joins, or the height of the street there |
| TOUCH an object | Ours: take it out or move it. An original: trim it through `trim` in the network's settings. Never lower the rule |
| Interchange "finish it once that road's place is measured" | Add it to `interchanges` with form `diamond` (two highways cross) or `fork` (one ends on the other) |

## Rules that are easy to break
- **Objects come last.** Nothing is placed before the region's roads pass. Distances: `config/object_rules.json`; ask `Zones(...).why(x, y, z, kind, wide, tall)` in `tools/pe_clear_zones.py` before placing anything.
- **No stars or cloverleafs.** `tools/pe_interchange.py` makes the compact forms.
- **Transitions:** `"transitions": true` in the road area gives width changes, level landings and one street where the map draws two.
- **Never judge by "no overlap, not steep" alone.** Compare the heights with the plan: `typical_move` should be under 1.
- **After changing a shared tool,** rebuild the finished areas in memory and compare them face by face with `analysis/regions/<area>/roads.pickle`.
- **`game/` is never changed.** It is normally empty; `tools/pe_original.py fill` puts the original there before building, `empty` takes it away.

## Changing a plan
Edit `config/region_plans.json` (styles as shares, `prefer`, `setting`, `roads.always`, `roads.never`), then follow "Plan again" in `docs/guides/build-procedure.md`. It takes about three minutes for the whole map. Run `tools/pe_latest_map.py` and look at the pink in the viewer. Build only regions the owner retained (`python tools/pe_map_regions.py list`).

## Still missing
Tools that the plans need and nobody has made: rail layer, tunnels, zones, copying whole sites such as airports. Order and reasons: `docs/guides/build-procedure.md`, "Tools to make first".

## Ground round the houses
`city` gives every house its own mix of concrete, pathway, gravel, lawn and terrain (`tools/pe_yard_mix.py`, `config/yard_mixes.json`); cities are mostly concrete. Its check has three lines for it: the grounds change, nothing grows out of concrete, only chosen surfaces. To change the look, edit the table, not single houses; an area can say `"ground": "country"`, `"city"` or `"style"`. Before installing, look from above with `tools/pe_plan_page.py <region>-city`.

## Look at it in game, before anything else is built
1. `tools/pe_game_tour.py launch --wait 95`, then `keys <pid> space`. If it doesn't reach the world, read the newest file in `ProjectEagle_crashes` first.
2. `tools/game-check/places.py <region>` chooses the viewpoints, `tools/pe_region_views.py <pid> <region> analysis/regions/tour/<region>/places.json` takes the pictures, `close <pid>` ends the game.
3. Look at every picture: joints of highways and ramps close up (round corners, no holes, no blunt ramp ends), stripes across lanes, brown yards in meadows, the same ground round many houses, paths that end nowhere, trees in concrete, houses that float, trees in the lanes, ends in the air. Correct the tool, not the place, then install again.

## After
Real-map, `tools/city-rules/state.py`, `docs/state/regions.md`, `docs/LEARNINGS.md`, `KNOWN_ISSUES.md`, `docs/STATUS.md`. Then one test in game by the owner.
