# Project direction: complete the world map by reusing what exists

Set by the owner. First written on 2026-12-25, last changed on 2026-12-28 (new goal, styles, roads, junctions, no-object zones). These rules replace any earlier plan where they conflict.

## Goal

**Complete the whole map in the best way, with as little change to the feel of the game as possible, by making every new place resemble cities and land that are already finished** (owner, 2026-12-28). Connected end to end. Aim for quick building; avoid long, time-consuming sessions.

## Freedom to change the plan

Set by the owner on 2026-12-28.

- The pause map is a **guide**, not something to follow point by point.
- Alignment, direction, layout and plan of any city, terrain or road network may change if that makes it easier to build well. A city may shrink or grow to fit.
- If a place has no good match, or finding one would take long, change the plan and build it our own way.
- If something feels a little off, use best judgement. Fill other missing parts of the map as seems best, and look for anything else that is incomplete.
- Once the owner has approved the overall plan, decide small details without asking.
- **What stays:** finished cities and original roads, approved coasts and water, a way in and out of every city and town, and Bullworth without a road link.

## What each place resembles

Set by the owner on 2026-12-28. The names are the map viewer's; exact districts and shares are in `config/region_plans.json`.

| Place | Resembles |
|---|---|
| Jackalope city ("the city near the desert"; confirmed 2026-12-28) | Las Venturas, in and around it |
| Desert area | The land around Jackalope city |
| Lake town, South-west town, Tip town, East island towns | San Andreas towns, mainly those in Red County |
| Cottonmouth | Carcer City and Liberty City |
| Left city | San Fierro and Los Santos mixed, more San Fierro |
| Right city and suburb | The same two, mainly the upper part of Los Santos and its side towards the towns |
| Basin town | Much like the Rose City area |
| Central city | Los Santos, Las Venturas, San Fierro and Carcer City mixed |
| North-east port | San Fierro's port |
| Cape town | San Andreas towns |
| Highway town, High town | Desert towns around Las Venturas, set in snow |
| Half-built city, Argal town, West city, Anywhere City (the place that had no name) | Our own choice of the best match |
| Vice City region | Vice City's own parts only (2026-12-28); built |

Our way of mixing: by district, one source to each, never two in one street.

## Roads

Set by the owner on 2026-12-28.

- **Highways:** all of them, complete and connected across the whole map.
- **Other missing roads:** keep the best 70 to 80% and drop the rest, mainly outer roads that only form a mesh. Keep those that are easy to build and matter for connections. Never cut off a city or town. The space of a dropped road becomes the land around it. `tools/city-rules/plan_choice.py` decides; `config/region_plans.json` has the shares.
- **Where road types meet,** width, surface, height and edges change gradually, as in the examples measured from the game (`config/road_transitions.json`).
- **No large star-shaped interchanges.** They don't fit the objects around them. Use the compact forms of `tools/pe_interchange.py`, and rebuild the one in Vice City.

- **No paved road ends in nowhere** (2026-12-31): it joins another road, or loops round; if neither works and it isn't built yet, it leaves the plan. Dirt tracks may end. Original roads are never removed. `tools/city-rules/dead_ends.py` must report 0; ends that are right as they are stand with their reason in `config/dead_ends.json`, and lines left out in `config/dropped_lines.json`. The cities and countryside of the original San Andreas count as complete.
- **Railways** are out of the current scope (2026-12-31).

## Correct only the affected area

Set by the owner on 2026-12-31, after the whole south was rolled back and installed again for one short piece of road.

- Once any part of a region is in the game, an error or conflict is corrected **only in the affected area**: the tiles, objects and traffic that change go in as a small release on top of what is installed.
- **No rollback and no full reinstall** of a region to correct something. If a patch really can't do it, say why and ask the owner first.
- Checks look at the changed area and its surroundings. The check that all installed files are intact always runs.

## Objects stay away from roads

Set by the owner on 2026-12-28, after objects came through the bridges at the Vice City interchange.

- Every highway, ramp, bridge and intersection has a zone without objects, above and below bridges too. Trees, grass and other objects stand well away from highways. The distances are in `config/object_rules.json`.
- Objects are placed only after the roads there are final.
- `tools/pe_object_clear.py` must find nothing of ours touching a road or bridge before a region is done.

## Core rule: reuse, don't create

- Use existing terrain, roads, rail, buildings and objects. Building something ourselves is the last choice, for what nothing existing fits.
- The work is finding good combinations and arrangements of what exists, and applying them to the missing areas in varied ways.

## Varying reused terrain

- Reuse terrain from a similar region of the map and vary it: elevation, flatness, curves, how a road climbs a hill. It should feel different but stay inherently the same kind of terrain.
- Rotating, mirroring, scaling and smoothing pieces isn't needed.
- Copying recognisable terrain is allowed if elevation, flatness and curves are varied so it looks like a different region.
- Where a road or hill has to meet its neighbour, match it with similar existing terrain. Don't introduce a different kind of terrain.
- Whether the ground generated earlier stays as a base layer is left to the agent's judgement.

## Reference and judgement

- The pause map says roughly what goes where. What a place looks like comes from the table above.
- Where it's unclear or conflicts with the built world, choose a suitable combination based mainly on the neighbouring built regions. Don't default to all flat or all hilly, and avoid obvious copy-paste.

## Expansion method

- First map the boundaries of the regions that are already complete.
- Grow outward from their edges, breadth first, for example from the periphery of a finished city. Don't start regions in isolation.

## Tracking regions

- Keep every region that is worked on marked, so it is easy to track later. When a region is proposed, built, installed or approved, update `config/region_status.json` and run `tools/pe_region_map.py`. It redraws the map and [regions.md](../state/regions.md).

## Method: tools first

- Don't place things one by one through conversation. Write scripts and editor tools for repetitive work, so model usage goes on decisions.
- Flow: mark each region's type > define reusable recipes (terrain, objects, road and rail pieces) > script applies them > verify.
- Keep region types and recipes in editable data files, not in code.
- Scripts must be repeatable (fixed random seed), able to preview before writing, and easy to undo. Never overwrite hand-built areas.
- Scripts should print short summaries, not large data dumps.

## Reuse first, and the Real-map

Set by the owner on 2026-12-27 as the ground plan for all further work. Details are in [FINDINGS.md](../FINDINGS.md).

- Rely heavily on the parts the game already uses: whole city blocks, buildings, bridges, tunnels, interchanges and junctions. Fit them in new combinations instead of building our own.
- The map viewer has one view, the latest state of the world (the owner, 2026-12-30). What stands keeps the map's own colours, what is still to build is pink, and what the game lacks is not drawn as if it stood. The game's pause map shows the same picture.
- The world is divided into 52 regions by how the land looks in the game, each round or oval and about as large as a city, not by city limits (the owner, 2026-12-30). The owner marks each one in the viewer as retained or removed. Only retained regions are built now; removed ones are kept for later development.
- The marks are a rough guide (the owner, 2026-12-30). No region may be cut through the middle: the edge of the kept world follows rivers and coasts, and regions may be taken in or left out for that. Planned roads that would lead nowhere are left out, the others are cut back to their last junction.
- Only the area was trimmed, not what the world needs: every rule for cities, roads, activity areas and countryside stays in force. What removed regions need is written in `later/README.md`, and their plans, settings and tools wait in `later/`, apart from the rest.
- Keep the map of what we really build as the **Real-map** (`tools/pe_real_map.py`). The latest map starts from it.

## Place by neighbourhood

Set by the owner on 2026-12-27 after looking at region 1. It holds for every region from now on.

- **Decide what kind of neighbourhood a place is first,** then find a similar one in a finished city and copy how it is put together. Never place buildings picked at random.
- **Copy groups with their surroundings:** a house with its garage, fence, driveway, garden and ground. What belongs together stays together. A mansion never stands among small houses; where there is room, 2 or 3 stand together with proper boundaries.
- **Every building faces its road** and stands on the kind of ground it had in the original.
- **Understand both places, the original and ours, and match their terrain:** choose a building whose original ground is like the ground here, or shape our ground to the building. No building may look unfinished, hang in the air or stand askew.
- **Place every building on its own merits.** Bring its original neighbours along only where the ground allows it. Its own garage, yard and fences still come with it.
- **Fill gaps from the same neighbourhood,** or with its gardens, parking and trees.
- The layout may change freely. The goal is an extended world that feels like the same one.

## House, ground, fence: separately, and in layers

Set by the owner on 2026-12-28 after walking through region 1. Where it conflicts with "Place by neighbourhood", this one counts: a house no longer brings its original yard and fences.

- **Place the house alone** (with its own garage). Then plan its ground for the place where it stands: lawn, footpath, drive, edge around the house, sloping into our terrain. Never copy ground from around the original house.
- **Draw the fence last, and only if there is room.** It follows the plot's own bounds, in a kind that fits the neighbourhood.
- **A house is a candidate only if** it has room for its own plot, and its ground can be shaped to meet the street and the land around it.
- **Study the original game first** for how houses, yards and fences are laid out. Correct placement comes before following the map; change our map where needed and keep the Real-map equal.
- **Build a region in layers, each finished and checked before the next:** roads, houses, plots, fences, plants, street objects, traffic. The region is still delivered whole. A later layer always gives way to an earlier one, never the other way round.

**The ground round the houses** (owner, 2026-12-29). It applies to every city built from then on; everything built until then is approved and stays as it is.

- **Never one brown layer round every house.** In towns and farmland it changes from house to house: sometimes concrete, sometimes a pathway, sometimes the terrain itself, and combinations of them (concrete in front and terrain behind, gravel, a lawn with a path).
- **Cities are mostly concrete, in different textures,** also between the plots of a built-up block. Thinly built blocks and parks stay green.
- **A house and everything round it reads as one finished piece,** though each part is placed on its own: ground, path, drive, low wall, fence, plants and objects match each other and lie properly on the ground. Paths lead from the pavement to the house, the wall is made of the yard's concrete, and nothing grows out of concrete or a path.

The table is `config/yard_mixes.json`, the tool `tools/pe_yard_mix.py`. An area can choose with `"ground": "country"`, `"city"` or `"style"` (one surface as before). Vice City keeps its own yards.

## Whole regions, end to end

Set by the owner on 2026-12-27. It replaces the order below for everything after terrain. The plan is [FINDINGS.md](../FINDINGS.md).

- Build each region complete: roads, city plan, buildings, objects, traffic and pedestrians.
- **One city at a time** (owner, 2026-12-29), so that a mistake is found and corrected before it reaches the next city. A city is built, installed, looked at in game by the agent and corrected before any work on the next one starts, its roads included. What was learned goes into the tools and `docs/LEARNINGS.md` first. This replaces preparing the regions of a round side by side.
- **The south first, with one combined look in game** (owner, 2026-12-29). After Argal town comes the whole south up to Jackalope city: Left city and Lake town, Jackalope city, Half-built city, and Redland and leftovers south of y 2600. They are still built one at a time, each with every check and picture before it is installed, but the look in game comes once, for all of them together. West city and the north follow after that.
- **Trucks fit below every bridge** (owner, 2026-12-29). Every raised road leaves at least 5.5 free, and highways are built with 6, over new streets, existing roads and original roads alike. The numbers are in `config/object_rules.json` (`below_bridges`); `pe_passes.py` builds with them and `pe_look.py` checks them.
- **A complete city, not only houses** (owner, 2026-12-29; for everything built from Argal town on, nothing approved is undone). In proportion to its size every city gets shops, places to eat, fuel stations, parks, car parks, a shopping mall where it is large enough, and its public buildings. The plan's list of essential buildings must really stand (`service_lots.py`, `serve_well` in `pe_neighbourhood_plan.py`; the city check compares them). Parks, squares and car parks are reserved before the houses and drawn into the ground by `pe_open_blocks.py`, in the proportions of `config/open_blocks.json`.
- **Life along long roads** (owner, 2026-12-29). Along highways and country roads stand small stops as in the San Andreas countryside: fuel station, small shop or diner, small farms. The original has a fuel station about every 900 units, in the countryside as well.
- **Many countryside communities** (owner, 2026-12-29). From Argal town on, every few stretches of new country road get a small community: a fuel station with a shop or diner, places to eat with a grocery, a hamlet, a small farm, or a stop at the beach where the sea is near. They stand about 450 units apart, fuel stations at least 900. **Those at the border of a region that is already developed come first**, so that its empty edge fills up as well. They are a main part of every further region, not an extra. `build_region.py <region> city` places them on its own (`tools/pe_roadside.py`, kinds and distances in `config/roadside_communities.json`), and its check fails when a community is empty or more than a quarter of the country roads lies far from any place.
- **A road is laid together with its surroundings** (owner, 2026-12-29). From Argal town on, no highway or country road is finished as a bare surface: with it come lamps, wire poles, road signs, billboards and fences in the amounts measured beside the original's roads (`data/city-rules/roadside.json`), stops and small farms as above, rest places with a view where the land offers one, and traffic. All of it keeps the distances of `config/object_rules.json`, and it is placed only after the roads are final.
- **Activity areas in the finished regions come in the last pass** (owner, 2026-12-29). The list is in [FINDINGS.md](../FINDINGS.md#for-repairs-objective-1). Until then the approved regions stay as they are.
- **Neighbours belong together** (owner, 2026-12-29, confirmed): houses of one kind stand together, copied from one real neighbourhood, so that it reads as a community. Never at random.
- **Accurate the first time** (owner, 2026-12-29): learn from the faults of the last regions, build to the rules, and find faults before installing, not by building again. `tools/pe_look.py` is the gate.
- **Bends and curves come from finished original roads** (owner, 2026-12-29); the layout may change so that they fit. `tools/pe_curves.py` does this at the start of every region's roads.
- **Highways stay clear of trees and plants, with some distance** (owner, 2026-12-29), above all at intersections. This includes plants we set earlier: `tools/pe_wetland_clear.py`.
- **No thin lines at plot edges** (owner, 2026-12-30): where the ground of a house joins the ground beside it, nothing may show through, not even a hairline of sky. Holds from the next city on (Half-built city); the towns built before are mended at the very end (NR22 in [KNOWN_ISSUES.md](../../KNOWN_ISSUES.md)).
- Roads come first. Railways are laid as the map shows, but no trains run yet; that is later scope. They are laid in one last round for the whole map (owner, 2026-12-28).
- Traffic and pedestrians are added in every region, not at the end.
- The owner checks each finished region once in game, quickly. Don't ask for in-game checks of parts.
- Note down what works and what doesn't while building, in [LEARNINGS.md](../LEARNINGS.md), and use it for the next region.

## Testing

**Plan and build together, test once** (owner, 2026-12-28): a region is planned and built in one go and tested in game once, at the end. No waiting for a yes to the plan page and no early game tests; every layer is checked by script instead. This overrides older text that asks for them. Since 2026-12-29 the test comes at the end of each city, not of a round.

- The agent can check in game itself: launch the game, teleport to a location and inspect. Codex did this here, so look for its scripts or notes first, including `AGENTS.md`.
- Don't spend time or tokens verifying every small change. Build a major region, then test it in one pass and fix the issues together.

## Small issues and finishing regions

Set by the owner on 2026-12-26.

- **Where new work meets existing development:** don't spend effort on small issues. Record them in [KNOWN_ISSUES.md](../../KNOWN_ISSUES.md) with their place and what they touch, and move on. They are fixed together once the whole map is built, when everything around them is in place.
- **Where we build the terrain ourselves:** finish essentially everything before calling the region done. That means no missing land or water, no cut edges left inside the region, rivers and coasts connected, and no large holes, pools or cliffs that the map doesn't show.
- **Small** means a short crack, a narrow slot, or a hole or step at a wall, building, road or cliff that already existed. Something is not small if it blocks a main route, breaks a river or coast, can be fallen through in open ground, stops the game from running, or is plainly visible from far away. Fix those straight away.
- Try a small issue once at most, as part of a rebuild that is happening anyway. Never rebuild or reinstall a region only for small issues.
- When proposing or reporting a region, say briefly what was added to the issues file.

## The south and the Vice City gaps

Set by the owner on 2026-12-26, with the terrain concept in `analysis/proposals/south` (built by `concept.py`; open `review.html`).

- **Connectivity comes first.** The road and rail network on the pause map must stay easy to build. Terrain is shaped around it: gentle grades along highways, roads and rail, level ground at junctions, and room for bridges.
- Light green with brown tracks is off-road hill country: very hilly and sloping. Every brown track climbs, crests and cuts through hills, so it is fun to drive.
- Brown is desert, sloping rather than flat. Small dark green patches are lush grass.
- The left city is on the coast and the right city sits among farmland. Both stand on fairly flat land.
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
- Brown lines are off-road tracks and brown patches are off-road areas.
- Star-shaped junctions are interchanges; they are built in a compact form. Runways are their own type. Bridges and tunnels are built with their road.
- San Andreas (the whole state, bottom left) is complete, off-road network and Mount Chiliad included.
- The unreadable places north of San Andreas and in the snowy mountains are finished off-road land.

## Approval

The owner approved the plan for the whole remaining map (`docs/state/region-plans/`, and "New map" in the viewer) on 2026-12-28, beginning with the round 0 repairs. `config/region_plans.json` says `"approved": true`. Regions are built in its rounds without a separate yes for each; small details are decided without asking. Basin town and Anywhere City keep these names.

## Removed regions lie behind the sea (2026-12-30)

**Not now (owner, 2026-12-31):** the sea is left out of the rounds that finish the map. The rule below stays for later.

Water separates the removed regions from the rest of the map. Whatever was built there stays; no road, rail or land leads over. The kept towns must stay on one road network without them.
