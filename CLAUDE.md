# Project Eagle

Building the game's world with its pause-menu map as the reference, connected end to end.

Read these first:
- [docs/SESSION_HANDOVER.md](docs/SESSION_HANDOVER.md): where the work stands, how to build a region, and lessons learned. Update it when a region is finished.
- [docs/region-plan.md](docs/region-plan.md): which regions are built in which round, what complete means, and the tools
- [docs/remaining-plan.md](docs/remaining-plan.md): the concrete plan for everything still to build: layout, tools first, order, what is missing
- [docs/region-plans/README.md](docs/region-plans/README.md): the plan of every remaining region; the viewer shows what is still to build in pink
- [docs/build-procedure.md](docs/build-procedure.md): the commands and steps that build a region. The skill `build-region` is the short form
- [docs/whole-map-state.md](docs/whole-map-state.md): what is done, partial and missing everywhere (`tools/city-rules/state.py`)
- [docs/lessons.md](docs/lessons.md): what works and what doesn't, from every region so far
- [docs/direction.md](docs/direction.md): the owner's rules for this work. They override the other documents where they conflict.
- [docs/terrain_toolkit.md](docs/terrain_toolkit.md): how to survey, fix or update terrain, and what each tool is for
- [docs/terrain_for_routes.md](docs/terrain_for_routes.md): how roads, rails, bridges and tunnels must fit the finished terrain. Read it before planning any route
- [docs/context.md](docs/context.md): how the world is built, and what is done in each region
- [KNOWN_ISSUES.md](KNOWN_ISSUES.md): small issues left for the final pass, by place
- [docs/regions.md](docs/regions.md): regions worked on and their status; update it whenever one changes
- [docs/roadmap.md](docs/roadmap.md): owner decisions, objectives and their status
- [docs/git-workflow.md](docs/git-workflow.md): one branch for each major task, and how it gets into `main`
- [AGENTS.MD](AGENTS.MD): engineering rules

Current rules:
- Each roadmap objective needs the owner's go-ahead. Until the owner says otherwise, this overrides the standing authorization in `AGENTS.MD`.
- Don't spend effort on small issues where new work meets existing development: record them in `KNOWN_ISSUES.md` and move on. Terrain we build ourselves must be essentially complete. Details are in `docs/direction.md`.
- Never change `game/`. Construction goes only into `analysis/phase6_working_game`, through the installer.
- The goal is the whole map, built quickly, resembling the finished cities. The pause map is a guide: change routes, layouts and city sizes when that makes a place easier to build well.
- One city at a time: build, install, check in game and correct it before starting the next.
- Patch, never reinstall (owner, 2026-12-31): once any part of a region is in the game, correct an error or conflict only in the affected area, as a small release on top. No rollback and no full reinstall of a region; if a patch really can't do it, ask the owner first.
- Reuse first: fit existing blocks, buildings, bridges, tunnels and junctions.
- Keep objects away from highways, bridges and intersections (`config/object_rules.json`), place them only after the roads are final, and check with `tools/pe_object_clear.py`.
- The viewer has one view, the latest map: what stands keeps the map's colours, what is still to build is pink. The game's pause map shows the same picture (`tools/pe_latest_map.py`, then `tools/pe_map_install.py install`).
- The owner marks each region of `config/map_regions.json` in the viewer as retained or removed (`config/region_choice.json`). Work only on retained regions; removed ones wait in [later/](later/README.md) with their requirements, plans, settings and tools, and nothing of them is deleted. All other rules hold unchanged for the kept regions.
- Keep the Real-map (`tools/pe_real_map.py`) equal to what is really built, in every region.
- Keep `docs/lessons.md` up to date: read it before a region or new tool, add what worked or failed as soon as it is known, and fill in the region's row at the end.
- Never work on `main` directly. Use the branch of the current task, such as `region/1-los-santos-extension`.
- Never commit game files or anything from `game/` or `analysis/`.

Python is not on PATH. From the project root:

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B -m unittest discover -s tests   # tests
& $python -B tools/pe_baseline_verify.py     # installed files match the baseline
& $python -B tools/world_inspector.py view   # map viewer
```
