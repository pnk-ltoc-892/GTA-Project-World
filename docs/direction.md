# Project direction: complete the world map by reusing what exists

Set by the owner on 2026-12-25 and updated the same day with the owner's answers. These rules replace any earlier plan where they conflict.

## Goal

Fill the incomplete parts of the game's world so they match the complete map shown in the pause menu, connected end to end.

## Core rule: reuse, don't create

- Use only existing terrain, roads, rail, buildings and objects.
- Don't sculpt terrain from scratch or create new models.
- The work is finding good combinations and arrangements of what exists, and applying them to the missing areas in varied ways.

## Varying reused terrain

- Reuse terrain from a similar region of the map and vary it: elevation, flatness, curves, how a road climbs a hill. It should feel different but stay inherently the same kind of terrain.
- Rotating, mirroring, scaling and smoothing pieces isn't needed.
- Copying recognisable terrain is allowed if elevation, flatness and curves are varied so it looks like a different region.
- Where a road or hill has to meet its neighbour, match it with similar existing terrain. Don't introduce a different kind of terrain.
- Whether the ground generated earlier stays as a base layer is left to the agent's judgement.

## Reference and judgement

- The pause menu map is the layout reference. Infer generously from it what each region's terrain and character should be.
- Where it's unclear or conflicts with the built world, choose a suitable combination based mainly on the neighbouring built regions. Don't default to all flat or all hilly, and avoid obvious copy-paste.

## Expansion method

- First map the boundaries of the regions that are already complete.
- Grow outward from their edges, breadth first, for example from the periphery of a finished city. Don't start regions in isolation.

## Tracking regions

- Keep every region that is worked on marked, so it is easy to track later. When a region is proposed, built, installed or approved, update `config/region_status.json` and run `tools/pe_region_map.py`. It redraws the map and [regions.md](regions.md).

## Method: tools first

- Don't place things one by one through conversation. Write scripts and editor tools for repetitive work, so model usage goes on decisions.
- Flow: mark each region's type > define reusable recipes (terrain, objects, road and rail pieces) > script applies them > verify.
- Keep region types and recipes in editable data files, not in code.
- Scripts must be repeatable (fixed random seed), able to preview before writing, and easy to undo. Never overwrite hand-built areas.
- Scripts should print short summaries, not large data dumps.

## Reuse first, and the pause map as a reference

Set by the owner on 2026-12-27 as the ground plan for all further work. It overrides older rules here that ask to match the pause map exactly. Details are in [region-plan.md](region-plan.md).

- Rely heavily on the parts the game already uses: whole city blocks, buildings, bridges, tunnels, interchanges and junctions. Fit them in new combinations instead of building our own.
- The pause map is a reference. If something would take too much time as drawn, change the layout so that something that exists in the game fits with a small change.
- Keep the map of what we really build as the **Real-map**, beside the pause map, with the same copy in the map viewer under "Real-map". The game's own pause menu shows it too.

## Place by neighbourhood

Set by the owner on 2026-12-27 after looking at region 1. It holds for every region from now on.

- **Decide what kind of neighbourhood a place is first,** then find a similar one in a finished city and copy how it is put together. Never place buildings picked at random.
- **Copy groups with their surroundings:** a house with its garage, fence, driveway, garden and ground. What belongs together stays together. A mansion never stands among small houses; where there is room, 2 or 3 stand together with proper boundaries.
- **Every building faces its road** and stands on the kind of ground it had in the original.
- **Understand both places, the original and ours, and match their terrain:** choose a building whose original ground is like the ground here, or shape our ground to the building. No building may look unfinished, hang in the air or stand askew.
- **Place every building on its own merits.** Bring its original neighbours along only where the ground allows it. Its own garage, yard and fences still come with it.
- **Fill gaps from the same neighbourhood,** or with its gardens, parking and trees.
- The layout may change freely. The goal is an extended world that feels like the same one.
- **Show the owner a plan page before building:** each area beside the real place it copies.
- Region 1's buildings are redone this way first, then region 2 starts.

## House, ground, fence: separately, and in layers

Set by the owner on 2026-12-28 after walking through region 1. Where it conflicts with "Place by neighbourhood", this one counts: a house no longer brings its original yard and fences.

- **Place the house alone** (with its own garage). Then plan its ground for the place where it stands: lawn, footpath, drive, edge around the house, sloping into our terrain. Never copy ground from around the original house.
- **Draw the fence last, and only if there is room.** It follows the plot's own bounds, in a kind that fits the neighbourhood.
- **A house is a candidate only if** it has room for its own plot, and its ground can be shaped to meet the street and the land around it.
- **Study the original game first** for how houses, yards and fences are laid out. Correct placement comes before following the map; change our map where needed and keep the Real-map equal.
- **Build a region in layers, each finished and checked before the next:** roads, houses, plots, fences, plants, street objects, traffic. The region is still delivered whole. A later layer always gives way to an earlier one, never the other way round.

## Whole regions, end to end

Set by the owner on 2026-12-27. It replaces the order below for everything after terrain. The plan is [region-plan.md](region-plan.md).

- Choose one region and build it complete: roads, rails, city plan, buildings, objects, traffic and pedestrians. Then go on to the next.
- Start with regions that are already complete or partly complete, and expand from there.
- Roads come first. Railways are laid as the map shows, but no trains run yet; that is later scope.
- Traffic and pedestrians are added in every region, not at the end.
- The owner checks each finished region once in game, quickly. Don't ask for in-game checks of parts.
- Note down what works and what doesn't while building, in [lessons.md](lessons.md), and use it for the next region.

## Order

1. All terrain, together with water boundaries
2. Rail, road and other connectivity
3. Buildings, trees, traffic lights and other objects

Reserve road and rail routes during the terrain stage so later placement doesn't block them.

## Testing

- The agent can check in game itself: launch the game, teleport to a location and inspect. Codex did this here, so look for its scripts or notes first, including `AGENTS.MD`.
- Don't spend time or tokens verifying every small change. Build a major region, then test it in one pass and fix the issues together.
- The first major region is the pilot. Show the owner the result before repeating the method elsewhere.

## Small issues and finishing regions

Set by the owner on 2026-12-26.

- **Where new work meets existing development:** don't spend effort on small issues. Record them in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md) with their place and what they touch, and move on. They are fixed together once the whole map is built, when everything around them is in place.
- **Where we build the terrain ourselves:** finish essentially everything before calling the region done. That means no missing land or water, no cut edges left inside the region, rivers and coasts connected, and no large holes, pools or cliffs that the map doesn't show.
- **Small** means a short crack, a narrow slot, or a hole or step at a wall, building, road or cliff that already existed. Something is not small if it blocks a main route, breaks a river or coast, can be fallen through in open ground, stops the game from running, or is plainly visible from far away. Fix those straight away.
- Try a small issue once at most, as part of a rebuild that is happening anyway. Never rebuild or reinstall a region only for small issues.
- When proposing or reporting a region, say briefly what was added to the issues file.

## The south and the Vice City gaps

Set by the owner on 2026-12-26, with the terrain concept in `analysis/proposals/south` (built by `concept.py`; open `review.html`).

- **Connectivity comes first.** The road and rail network on the pause map must stay easy to build. Terrain is shaped around it: gentle grades along highways, roads and rail, level ground at junctions, and room for bridges.
- Order: the smaller gaps first (Los Santos extension, then Vice City and the south-east), then a pilot section, then inward stage by stage.
- Light green with brown tracks is off-road hill country: very hilly and sloping. Every brown track climbs, crests and cuts through hills, so it is fun to drive.
- Brown is desert, sloping rather than flat. Small dark green patches are lush grass.
- The left city is on the coast in the style of Los Santos and the right city sits among farmland. Both stand on fairly flat land.
- The patch beside Los Santos (x 2940 to 3750, y -1800 to -950) is read as the extension of that city.
- Beaches: the land comes down to them in slopes.
- **Water is real water** (owner, 2026-12-26): something to swim in, with a solid bottom that limits the depth. Take depths from how San Andreas' own cities are built and from the land around. Built by `tools/pe_sea_floor.py`.
- **Darker green is wetland** (owner, 2026-12-26): the whole of such a place should feel like Vice City's swamp, with the same dark green ground, water bodies and many of the same trees. Built by `tools/pe_wetland.py`.
- On 2026-12-26 the owner approved the gaps, the pilot and building the rest of the south.

## The Vice City region

- **Vice City parts only** (owner, 2026-12-28): the whole region, the north-west island town included, must resemble Vice City. Use only Vice City's own buildings and objects, none from another city.
- It is built before the three southern cities.

## The north-west

The owner's notes from 2026-12-26. The aim is a diverse place, very different from the rest of the game. The concept is in `analysis/proposals/north-west` (`concept.py`, `draw.py`, heights in `design.json`); region outlines are in `regions.py`. The owner approved the final plan (`FINAL_north_terrain_map.png`) on 2026-12-26 and gave the go-ahead to build the Central city and Farm belt first, then the North cape and Bridge islands, then the Snowfield and Northern peaks. Later that day the owner gave the go-ahead for all the remaining terrain: build and check every stage without stopping, use best judgment, and present everything for one approval when the whole map terrain is complete. The owner numbers regions differently from the pictures, so go by name.

- **Central city:** continue the terrain of the finished half.
- **Farm belt:** farmland only, flattish. Brown tracks connect the fields.
- **North cape:** simple and plain. Starts low at the bridge islands and rises a little towards the snowfield.
- **Bridge islands:** different from the rest, sloping and hilly.
- **Snowfield:** one huge mountain area. Roads climb gently to two small towns, both on high points. Grey lines are off-road routes through, around and over the mountain, as at Mount Chiliad. Both towns stand on broad flat ground on the mountain, and the tops around them and along the brown tracks are smooth, not slopy.
- **Northern peaks:** three big peaks of increasing slope, each with a way to the top by car or on foot.
- **Green hills:** mostly flat farmland, with rises and curves along the rivers and brown tracks.
- **West city:** part flat, part raised, inspired by San Fierro but not a copy. The owner wants the central hill (75 in the first concept) flattened.
- **West islands:** entirely off-road.
- **Runway mountain:** mountains like the south-west of San Andreas, with a big mountain and a raised greyish top. The land around comes down to meet its neighbours.

## Reading the map for routes

The owner's rules from 2026-12-27. The full list is in `.claude/skills/world-connectivity/map-reading.md`.

- Railways are only the dark red lines. Where two railway ends face each other, a tunnel joins them.
- Roads and highways carry on. If the network continues across water and something is drawn between, it is a bridge.
- Brown lines are off-road tracks and brown patches are off-road areas. Both are to be built.
- Star-shaped junctions are a special case of highway. Runways are their own type. Bridges and tunnels are built with their road.
- San Andreas (the whole state, bottom left) is complete, off-road network and Mount Chiliad included.
- The unreadable places north of San Andreas and in the snowy mountains are finished off-road land.

## Approval

Wait for the owner's approval of the first region and the tool plan before writing tools or changing the map.
