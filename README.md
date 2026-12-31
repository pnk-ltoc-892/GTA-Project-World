# Project Eagle

**Python tools that finish an unfinished open world:** a Grand Theft Auto: San Andreas mod whose map joins Los Santos, Liberty City, Vice City and more on one landmass. The mod's pause map shows a complete world, but much of the land between the cities was never built. These tools build it from the game's own parts.

**Version 1 is finished and playable** (31 December 2026). What it holds and what comes next is in [docs/STATUS.md](docs/STATUS.md).

This repository holds our tools, settings, tests and notes. It holds no game files.

## The folders

| Folder | What it is | In Git |
|---|---|---|
| `root/` | The game you play and that the tools change: Version 1. It can be swapped for a newer version | Only its README |
| `tools/`, `config/`, `tests/`, `docs/`, `later/` | Our work | Yes |
| `analysis/`, `data/` | Working data of the tools, from the work pack | No |
| `game/` | The unmodified original, only while a tool needs it. Usually empty | Only its README |
| `artifacts/` | Pictures, such as the final pause map | No |

## Only play

1. Download Version 1: **link not added yet; ask the owner.**
2. Unpack it into `root/`, so that `root/gta_sa.exe` exists.
3. Start `root/gta_sa.exe`.

About 12 GB of disk space are needed.

## Set up a new machine for development

You need Windows, [Python 3.14](https://www.python.org/downloads/) or later (nothing else to install), Git, and about 35 GB of free space.

1. Clone this repository and open PowerShell in its folder.
2. Download the two packs from the owner: `project-eagle-v1.zip` (the game) and `project-eagle-work-pack.zip` (working data). Neither is in Git, and neither can be made again from Git alone.
3. Unpack the game into `root/`:

   ```powershell
   tar -xf C:\path\to\project-eagle-v1.zip -C root
   ```

4. Unpack the working data, check everything and make the world index (about 10 minutes):

   ```powershell
   python -B tools/pe_setup.py C:\path\to\project-eagle-work-pack.zip --index
   ```

   It ends with `Ready`, or names what is missing. It never changes the game in `root/`.
5. Check:

   ```powershell
   python -B tools/pe_v1.py check           # does root/ equal Version 1?
   python -B tools/pe_baseline_verify.py    # are our installed files whole?
   python -B tools/pe_run_tests.py          # all tests, about 20 seconds
   python -B tools/world_inspector.py serve # the map viewer in the browser
   ```

6. In Claude Code, open this folder. [CLAUDE.md](CLAUDE.md) leads to everything else.

If `python` isn't on your PATH, use its full path. To use a game that lies elsewhere, set the environment variable `PE_GAME` to its folder, or change `config/game.json`.

## Change the game safely

- **Look first.** The building tools have a dry run or a plan step. Nothing is written into `root/` before `install`.
- **Every install keeps the old state.** Changed original files are saved in `root/pe_originals/`, and older releases in `analysis/history/`.
- **Is something broken?** `pe_v1.py check` names every file that differs from Version 1. Take those files from the Version 1 zip.
- **A new version:** after a change that is to stay, run `pe_v1.py record`, then `pe_v1.py pack <folder>`, which makes both zips anew.

## Documents

| Read | For |
|---|---|
| [docs/STATUS.md](docs/STATUS.md) | What is done, what is missing, the next steps |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the game loads the world and how our tools add to it |
| [docs/FILES.md](docs/FILES.md) | Which file or tool is for what |
| [docs/LEARNINGS.md](docs/LEARNINGS.md) | What worked and what failed |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | Faults, by place |

## Legal

An unofficial fan project, not affiliated with or endorsed by Rockstar Games or Take-Two Interactive. Grand Theft Auto and related names are trademarks of their owners. You need your own legal copy of the game. No licence has been chosen for this repository yet.
