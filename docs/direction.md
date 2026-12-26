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

## Approval

Wait for the owner's approval of the first region and the tool plan before writing tools or changing the map.
