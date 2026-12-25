# GTA Project World

**Tools for finishing an unfinished open world: a Grand Theft Auto: San Andreas mod map that joins Los Santos, Liberty City, Vice City and more on one landmass.**

![Status: in progress](https://img.shields.io/badge/status-in%20progress-orange)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)

Project Eagle is a large San Andreas mod. Its pause-menu map shows a complete world, with terrain, coastlines, highways and railways between the cities. In the playable game, much of the land between those cities was never built.

This repository holds the Python tools, tests and engineering notes we use to build that missing world. The pause-menu map is the target, and the aim is a world you can cross from end to end.

> [!NOTE]
> This is work in progress, not a playable release. No game files are included.

## Where things stand

*As of 25 December 2026.*

| Area | Built so far | Still to do |
|---|---|---|
| **Terrain** | 72.8 million square units of solid ground across 17 regions and unzoned land | Add hills and valleys, close the gaps, settle the coastlines |
| **Roads** | About 3,000 units of new road and 11 junction repairs | Every other missing road on the map, plus bridges |
| **Railways** | Survey of the existing track | Missing track, crossings and working trains |
| **World objects** | One test building | Buildings, trees, footpaths and props |
| **Traffic and navigation** | Survey of the existing paths | AI traffic, pedestrians and GPS on new roads |

The full world frame is 48,000 × 48,000 game units. The [context document](docs/context.md) breaks progress down by region and separates what is verified from what is estimated.

## How it works

The tools read the game's own data, compare it with the map, and generate only what is missing. Each change is packaged so it can be checked and undone.

```mermaid
flowchart LR
    A[Original game<br/>read-only] --> B[World index]
    M[Pause-menu map] --> C[Find what is missing]
    B --> C
    C --> D[Generate terrain<br/>and roads]
    D --> E[Validate geometry<br/>and collision]
    E --> F[Install to a<br/>working copy]
    F --> G[Check in game]
    G -.->|fix and repeat| C
```

- **Existing assets first.** New areas reuse the game's own textures, materials and models wherever they fit.
- **The original stays untouched.** Everything is installed to a separate working copy.
- **Repeatable results.** The same inputs produce the same output, and packages are identified by their checksums.
- **Existing cities are preserved.** Bullworth stays off the road network on purpose.

## What's in the toolkit

| Tool | What it does |
|---|---|
| **World Inspector** | Desktop map viewer for terrain, objects, roads, water and zones |
| **World index** | Reads the game's archives, models, collision, placements and paths into SQLite |
| **Map decoder** | Turns the 9,216 pause-map tiles into world coordinates |
| **Asset library** | Searchable catalogue of 67,256 asset profiles for reuse |
| **Terrain and road generators** | Build ground, roads and junction repairs with matching collision |
| **Installer** | Applies packages to the working copy, with dry-run and rollback |

## Getting started

You need:
- Python 3.12 or later, with Tk 8.6 and SQLite R*Tree support. There are no packages to install.
- Your own copy of the game with Project Eagle installed, placed in `game/`.

The tools are developed on Windows. In PowerShell, from the repository root:

```powershell
# Build the world index from your game files (about 334 MB)
python -B tools/world_inspector.py build

# Open the map viewer
python -B tools/world_inspector.py view

# List every command
python -B tools/world_inspector.py --help

# Run the tests
python -B -m unittest discover -s tests
```

Some tests need locally generated data, so a fresh clone won't run all of them. On the development machine, 99 of 101 pass. The other two are blocked by a file-permission problem that is first on the roadmap.

## Repository layout

```text
tools/     Python tools and generators
tests/     Automated tests
config/    Settings for the generators
docs/      Findings, guides and design decisions
plans/     Plans for each phase
game/      Your game installation (not in Git)
analysis/  Generated data and the working copy (not in Git)
```

## Roadmap

- [ ] Make the build safe to change and roll back
- [ ] Build one reference map of land, water, roads, rails and cities
- [ ] Settle the coastlines and unclear areas
- [ ] Design routes and heights for roads, rails and bridges
- [ ] Finish the terrain, with relief that varies by region
- [ ] Build the roads, bridges and rails
- [ ] Add buildings, trees and footpaths
- [ ] Add traffic, pedestrians, GPS and trains
- [ ] Review the whole map, coast to coast

The [full roadmap](docs/roadmap.md) explains how each step is verified.

## Documentation

- [Project context](docs/context.md): current state, region by region
- [World Inspector guide](docs/WORLD_INSPECTOR.md): using the map viewer
- [Game architecture](docs/GAME_ARCHITECTURE.md) and [map loading](docs/MAP_LOADING_PIPELINE.md): how the game builds its world
- [Terrain](docs/TERRAIN_GENERATION.md) and [road](docs/ROAD_CONSTRUCTION.md) generation
- [Design decisions](docs/DECISIONS.md) and [test results](TEST_RESULTS.md)

Some documents link to files in `analysis/`. Those links work only on a machine with the generated data.

## Legal

This is an unofficial fan project. It is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive. Grand Theft Auto and related names are trademarks of their owners. You need your own legal copy of the game.

No license has been chosen for this repository yet.
