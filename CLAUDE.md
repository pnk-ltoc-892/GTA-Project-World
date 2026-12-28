# Project Eagle

Building the game's world with its pause-menu map as the reference, connected end to end.

Read these first:
- [docs/SESSION_HANDOVER.md](docs/SESSION_HANDOVER.md): where the work stands, how to build a region, and lessons learned. Update it when a region is finished.
- [docs/region-plan.md](docs/region-plan.md): the approved plan: which region is built next, what complete means, and the tools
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
- Reuse first: fit existing blocks, buildings, bridges, tunnels, interchanges and junctions. The pause map is a reference; change the layout when that lets an existing part fit.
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
