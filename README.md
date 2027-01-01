# Project Eagle

**Python tools that finish an unfinished open world:** a Grand Theft Auto: San Andreas mod whose map joins Los Santos, Liberty City, Vice City and more on one landmass. The mod's pause map shows a complete world, but much of the land between the cities was never built. These tools build it from the game's own parts.

![Version 1](https://img.shields.io/badge/version-1.0-brightgreen) ![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue) ![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)

**Version 1 is finished and playable** (31 December 2026). This repository holds our tools, settings, tests and notes. It holds no game files.

## What Version 1 contains

Everything here was added to the original mod in December 2026.

| Part | Built up to Version 1 |
|---|---|
| **Ground and water** | The land between the cities: 116 km² of new ground (about 38% of the 302 km² of land on the whole map) with hills, farmland, desert, swamp and snow, and swimmable sea, rivers and lakes |
| **Towns** | About 3,170 plots with buildings, in 11 new or extended places and on bare blocks elsewhere |
| **Roads** | New streets, country roads, highways, crossings and bridges. No paved road outside the original San Andreas ends in nowhere |
| **Large places** | Airfields for Right city, Left city and Half-built city, stadiums, shopping malls, a railway station, parks and car parks |
| **Countryside** | Fuel stops, places to eat, farms, hamlets and beach stops along the long roads |
| **Life** | Traffic and walkers on the new streets, people who fit their neighbourhood, plants, lamps and street objects |
| **Repairs** | More than 350 holes in the ground closed, invisible original models drawn again, a crash while loading and one on long drives cured |
| **Maps and look** | Corrected pause map, rectangular map on the screen, own title, loading and menu pictures |

**New or extended places:** Los Santos extension, Vice City's island town, Southern towns, Right city, Argal town, Left city with Lake town, Jackalope city, Half-built city, Anywhere City, Redland south and Basin town.

How much of the pause map's network stands, original and new together:

| Highways | Country roads | City streets | Off-road tracks | Railways | Runways |
|---|---|---|---|---|---|
| 86% | 76% | 84% | 63% | 38% | 64% |

**Not in Version 1:** nine regions in the north (among them Central city and West city) have their ground but are mostly unbuilt, there are no new railways or trains, and the GPS draws no routes on new roads. Small faults are listed in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

### How it came about

| When | What |
|---|---|
| 2 to 13 December | Reading the game's files, the world index and the map viewer; first trials with ground, a road and a building |
| 25 to 27 December | Ground and water for the whole map |
| 27 and 28 December | Survey of all original roads and cities; first complete region, the Los Santos extension; Vice City |
| 28 to 31 December | The other towns, one after another, each checked in the game |
| 31 December | Bare blocks, dead ends, airfields and holes; a drive to 60 places without a crash; approved as Version 1 |

### What comes next

1. Repair the known faults and those found while playing.
2. Build the nine removed regions.
3. Complete the railways.
4. Open the game to new cities with everything a region needs.

Details: [docs/STATUS.md](docs/STATUS.md).

## The folders

| Folder | What it is | In Git |
|---|---|---|
| `root/` | The game you play and that the tools change: Version 1. It can be swapped for a newer version | Only its README |
| `tools/`, `config/`, `tests/` | The programs, their settings and tests | Yes |
| `docs/` | What we know: status and findings, `guides/`, `rules/`, `state/`, `engine/` | Yes |
| `later/` | Everything for the regions taken out of Version 1 | Yes |
| `analysis/`, `data/` | Working data of the tools, from the work pack | No |
| `archive/` | The packs of each version (game and working data) and old notes, on the owner's PC | No |
| `game/` | The unmodified original, only while a tool needs it. Usually empty | Only its README |
| `artifacts/` | Pictures, such as the final pause map | No |

## Only play

You need Windows, about 16 GB of free space (12 GB once the zip is deleted) and Microsoft's [Visual C++ runtime, the x86 version](https://aka.ms/vs/17/release/vc_redist.x86.exe). Most PCs have it already; without it Windows names `VCRUNTIME140.dll` or `MSVCP140.dll` as missing.

1. Get `project-eagle-v1.zip` from the owner. It isn't on GitHub, because it holds the game.
2. Unpack it into `root/`, or any other folder with a short path that you may write to (not `Program Files`), so that `gta_sa.exe` lies directly in it.
3. Start `gta_sa.exe`. It takes about a minute to load; if a notice covers the picture, close it with Space.

- **Saves and settings** are in `Documents\Project Eagle User Files`, not in the game folder. Copy that folder to take them to another PC.
- **A crash notice when you close the game** (`std.data.dll`) is an old fault of the mod. Nothing is lost.

## Set up a new machine for development

You need what playing needs, and [Python 3.14](https://www.python.org/downloads/) or later (nothing else to install), Git, and about 35 GB of free space.

1. Clone this repository and open PowerShell in its folder:

   ```powershell
   git clone https://github.com/pnk-ltoc-892/GTA-Project-World.git
   cd GTA-Project-World
   python --version      # 3.14 or later
   ```

2. Download the two packs from the owner: `project-eagle-v1.zip` (the game) and `project-eagle-work-pack.zip` (working data). Neither is in Git, and neither can be made again from Git alone.
3. Unpack the game into `root/`:

   ```powershell
   tar -xf C:\path\to\project-eagle-v1.zip -C root
   ```

4. Unpack the working data, check everything and make the world index (about 5 minutes):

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

6. Start the game once: `root/gta_sa.exe`.
7. Start a branch for your work: `git switch -c fix/<name>`. Never work on `main` ([Git workflow](docs/guides/git-workflow.md)).
8. In Claude Code, open this folder. [CLAUDE.md](CLAUDE.md) leads to everything else.

The tests need the work pack; without it a few fail. If `python` isn't on your PATH, use its full path. To use a game that lies elsewhere, set the environment variable `PE_GAME` to its folder, or change `config/game.json`.

## Change the game safely

- **Look first.** The building tools have a dry run or a plan step. Nothing is written into `root/` before `install`.
- **Every install keeps the old state.** Changed original files are saved in `root/pe_originals/`, and older releases in `analysis/history/`.
- **Is something broken?** `pe_v1.py check` names every file that differs from Version 1. Take those files from the Version 1 zip.
- **A new version:** after a change that is to stay, run `pe_v1.py record`, then `pe_v1.py pack archive/<version>`, which makes both zips in a new folder.

## Documents

| Read | For |
|---|---|
| [docs/STATUS.md](docs/STATUS.md) | What is done, what is missing, the next steps |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the game loads the world and how our tools add to it |
| [docs/FILES.md](docs/FILES.md) | Which file or tool is for what |
| [docs/FINDINGS.md](docs/FINDINGS.md) | What we found out up to Version 1, and what the next steps need |
| [docs/rules/direction.md](docs/rules/direction.md), [docs/guides/build-procedure.md](docs/guides/build-procedure.md) | The rules for building, and how to build a region |
| [docs/LEARNINGS.md](docs/LEARNINGS.md) | What worked and what failed, in detail |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | Faults, by place |

## Legal

An unofficial fan project, not affiliated with or endorsed by Rockstar Games or Take-Two Interactive. Grand Theft Auto and related names are trademarks of their owners. You need your own legal copy of the game. No licence has been chosen for this repository yet.
