# Project Eagle

Building the game's world to match its pause-menu map, connected end to end.

Read these first:
- [docs/direction.md](docs/direction.md): the owner's rules for this work. They override the other documents where they conflict.
- [docs/context.md](docs/context.md): how the world is built, what is done in each region, and known problems
- [docs/regions.md](docs/regions.md): regions worked on and their status; update it whenever one changes
- [docs/roadmap.md](docs/roadmap.md): owner decisions, objectives and their status
- [AGENTS.MD](AGENTS.MD): engineering rules

Current rules:
- Each roadmap objective needs the owner's go-ahead. Until the owner says otherwise, this overrides the standing authorization in `AGENTS.MD`.
- Never change `game/`. Construction goes only into `analysis/phase6_working_game`, through the installer.
- Never commit game files or anything from `game/` or `analysis/`.

Python is not on PATH. From the project root:

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B -m unittest discover -s tests   # tests
& $python -B tools/pe_baseline_verify.py     # installed files match the baseline
& $python -B tools/world_inspector.py view   # map viewer
```
