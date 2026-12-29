# Roadmap

Agreed on 2026-12-25. This is the current roadmap and replaces [FULL_WORLD_CONSTRUCTION_ROADMAP.md](FULL_WORLD_CONSTRUCTION_ROADMAP.md). The findings behind it are in [context.md](context.md).

**Since 2026-12-27 the work goes region by region: each region is built complete, in the order of [region-plan.md](region-plan.md).** The owner approved region 1, the Los Santos extension, and on 2026-12-28 the whole plan for the remaining regions, so they are built one after another with one test in game at the end of each round. The objectives below say what has to be true in the end.

## Owner decisions

- **Roads:** build every road shown on the pause map, not only those with navigation data.
- **Terrain:** vary it by region with hills, valleys and suitable ground textures, using existing assets. The flat terrain already installed will be reworked.
- **Bullworth:** keep it isolated from the road network, and repeat the isolation check at its real location.
- **Locked packages:** the agent prepares a command limited to those folders. The owner reviews it and runs it as administrator.

## Objectives

| # | Objective | Verified by | Status |
|---|---|---|---|
| 0 | Make the build safe to change: restore package access and refresh the baseline after every install and rollback | All 41 packages readable; every test passes; a scratch install and rollback is byte-identical | Not started |
| 1 | Create one reference from the pause map: land, water, roads, rails and urban areas | Owner approves an overlay for each region | Not started |
| 2 | Resolve coastlines and the 103.4M of unresolved area | No unresolved cells in the region; spot checks in game | Not started |
| 3 | Design routes and heights for roads, rails and bridges, together with regional relief | Every route has a start, an end, a height profile and crossing types | Not started |
| 4 | Finish terrain and shorelines to those heights, reworking flat cells and cells that cover mapped roads | No holes between new and existing ground; walk and drive checks | Not started |
| 5 | Build the roads, bridges and rails | Every route driven end to end; every rail line ridden | Pilot beside Los Santos approved 2026-12-27. Goes on region by region. How roads are cut: [road-plan.md](road-plan.md) |
| 6 | Place buildings, trees, footpaths and props from existing assets | Nothing floating or overlapping; frame rate and pop-in checks | Surveyed 2026-12-27 ([city-survey.md](city-survey.md)); placing starts with region 1 |
| 7 | Add navigation, traffic, pedestrians, GPS and trains | Traffic follows the new roads; GPS routes from city to city | Traffic and pedestrians come with each region; GPS and trains later |
| 8 | Review the whole map | Every region checked; coast-to-coast drives; save and reload | Not started |

Objectives 2 to 7 run region by region, with an in-game check at the end of each region.

## Why this order

- Road and rail heights come before finished terrain. Otherwise the ground has to be rebuilt to fit them.
- Buildings come after roads, because they need streets to face.
- Inside a region, traffic paths come last, because they have to match finished surfaces.

## Open questions

- Are new models allowed where no existing bridge or retaining wall fits?
- Who does the in-game checks?
- Does the go-ahead rule above permanently replace the standing authorization in [AGENTS.MD](../AGENTS.MD)?
