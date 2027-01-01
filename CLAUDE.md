# Project Eagle

A GTA San Andreas mod world, completed with our own Python tools. Version 1 (V1) is finished: the playable game in `root/`.

## Read first

- [docs/STATUS.md](docs/STATUS.md): where the work stands and what comes next. Update it after every task
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the game and our tools work, and the engine's limits
- [docs/FILES.md](docs/FILES.md): which file or tool is for what

Read these when the task needs them:

- [docs/rules/direction.md](docs/rules/direction.md): the owner's rules for building. They win over every other document but this one
- [docs/guides/build-procedure.md](docs/guides/build-procedure.md): build a region, step by step, and look at it in the game (short form: skill `build-region`)
- [docs/FINDINGS.md](docs/FINDINGS.md): what the surveys and plans up to V1 found, and what each of the next objectives needs
- [docs/LEARNINGS.md](docs/LEARNINGS.md): what works and what doesn't. Read the topic before a region or a new tool
- [docs/guides/terrain-toolkit.md](docs/guides/terrain-toolkit.md) for ground and water; [docs/guides/terrain-for-routes.md](docs/guides/terrain-for-routes.md) and the skill `world-connectivity` for roads, rails and bridges
- [KNOWN_ISSUES.md](KNOWN_ISSUES.md): faults by place. [later/](later/README.md): the regions taken out of V1
- [docs/guides/git-workflow.md](docs/guides/git-workflow.md): branches and commits

## Folders

- `root/`: the game. The only game folder tools write to, and only through their `install`. Its place is set in `config/game.json` (or `PE_GAME`); tools get it from `tools/pe_where.py`
- `game/`: the unmodified original, normally **empty**. Tools that read it stop with a message: `pe_original.py fill` puts it there (11 GB, made from `root/`), `pe_original.py empty` takes it away afterwards
- `analysis/`, `data/`: working data, from the work pack. `analysis/history/` holds older releases; tools fetch what they need from it
- `archive/`: the packs of each version (newest: `v1.1/`) and old notes. Nothing reads them; delete an older pack only when the owner asks
- `config/`: all settings. `config/original_files.json` lists the original's files and `config/v1_files.json` what V1 changes, both with checksums

## Rules

**Safety**
- Never commit game files, repacked archives, other people's mods, or anything from `root/`, `game/`, `analysis/`, `data/`, `artifacts/`, `archive/`. The repository is public.
- Never change a file in `root/` by hand. Before a tool changes an original file for the first time it saves it: `pe_original.py keep <file>` (into `root/pe_originals/`).
- Never delete the only copy of anything. The owner's modded copy of the game outside this folder is never touched.
- No absolute paths in tools or settings.
- Close the game before an install. Stop only programs you started.

**Owner's decisions**
- Start nothing new in the world until the owner asks. V1 as it stands is approved.
- **Patch, never reinstall:** correct only the affected area, as a small release on top (`tools/pe_patch.py`). If a patch can't do it, ask before any rollback.
- One city at a time: build, install, look in the game, correct, then the next. Get it right the first time: measure and draw before installing (`tools/pe_look.py`).
- Reuse first: existing blocks, buildings, bridges and junctions. The pause map is a guide, not a law.
- Vice City uses only Vice City's own buildings and objects. Bullworth gets no road link.
- Keep objects and plants off highways, bridges and junctions (`config/object_rules.json`, checked by `tools/pe_object_clear.py`).
- Houses, their ground and their fences are placed separately, in layers, by the pattern of a similar neighbourhood.
- Small faults next to existing places go to `KNOWN_ISSUES.md`. Ground we build ourselves must be complete.

**Git**
- Never work on `main`. One branch for each major task. Commit, push and merge only when the owner asks.
- The owner is the only author: no co-author or AI lines in commits and pull requests.

**While working**
- Write a lesson into `docs/LEARNINGS.md` as soon as it is known, not at the end.
- Say plainly what was not checked. Mark guesses as "unverified".
- One heavy step at a time; no map viewer beside `stage`.

## Commands

Python 3.14 is not on PATH on the owner's PC. From the project folder:

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/pe_setup.py                  # is everything here?
& $python -B tools/pe_v1.py check               # what differs from V1 in root/
& $python -B tools/pe_baseline_verify.py        # our installed files are whole
& $python -B tools/pe_engine_limits.py check    # room left in the engine
& $python -B tools/pe_run_tests.py              # all tests, about 20 seconds
& $python -B tools/world_inspector.py serve     # map viewer, http://127.0.0.1:8765/
& $python -B tools/build_region.py list         # regions and how far they are
& $python -B tools/pe_patch.py <region> <layers>            # a correction, only shown
& $python -B tools/pe_patch.py <region> <layers> --install  # and into the game
& $python -B tools/pe_pause_map_image.py        # the pause map as a picture
```

## After a change of the game

1. `pe_engine_limits.py check` and `pe_baseline_verify.py`, then look at the place in the game ([how](docs/guides/build-procedure.md#looking-in-game)).
2. Update the maps when roads or towns changed: `pe_map_build.py`, `pe_latest_map.py`, `pe_atlas_map.py build` (needs `game/` filled), then `pe_map_install.py install`.
3. Update `docs/STATUS.md`, `KNOWN_ISSUES.md` and `docs/LEARNINGS.md`.
4. When the owner approves it as the new version: `pe_v1.py record` and `pe_v1.py pack archive/<version>`, a new folder; the tool never writes over older packs.
