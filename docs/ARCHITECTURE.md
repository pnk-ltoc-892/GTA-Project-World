# Architecture

How the game loads its world, and how our tools add to it. Details of formats and engine: [engine/](engine/game-architecture.md).

## The game

GTA San Andreas 1.0 with the Project Eagle mod: its own core plugin (PECore), the fastman92 limit adjuster, Mod Loader and CLEO scripts. One game unit is about a metre.

| Part | Where in `root/` |
|---|---|
| Load list: which archives, definitions and placements exist | `data/gta.dat` |
| Models, textures, collision | `S&S/Cdimages/`, `models/*.img` (IMG archives, version 2) |
| Definitions (IDE) and placements (IPL) | `data/maps/`, `S&S/` |
| Water | `data/water.dat` |
| Traffic and walkers | `S&S/Cdimages/default/paths.img`: 64 x 64 squares of 750 units |
| Pause map | `S&S/Cdimages/default/radar.img`: 96 x 96 pictures of 500 units |
| Zones and place names | `S&S/ZON/*.zon` |
| GPS | `data/pecore_gps_graph.pegg` |
| Trains | `data/Paths/tracks*.dat` |
| Settings of the engine | `fastman92limitAdjuster_GTASA.ini`, `PECore.ini` |

The world reaches 24,000 units from the middle in each direction.

**Our own content** lies in folders of its own, named in `data/gta.dat`: `data/pew_341e73ed1ae1` (everything since the first terrain region) and three small early ones, `data/pe_phase6`, `data/pe_anne_argal_trial` and `data/pe_cm03_trial`. Every install writes one complete new `data/pew_<id>` folder and switches the load list over to it.

## From plan to game

```mermaid
flowchart LR
    M[Pause map] --> P[Region plan<br/>config/region_plans.json]
    R[Rules from finished cities<br/>config/city_rules.json] --> P
    P --> S[Region settings<br/>config/region_settings]
    S --> B[roads, then city<br/>planned in analysis/]
    B --> C[Checks]
    C --> T[stage: a package<br/>with checksums]
    T --> I[install into root/]
    I --> G[Look in the game]
    G -->|small correction| X[pe_patch.py]
    X --> T
```

1. **Survey.** `world_inspector.py build` reads the original game into `analysis/project_eagle_world.sqlite`. The city and road surveys measured how the finished cities are built.
2. **Plan.** A region's plan names its blocks, streets and services. Its settings are in `config/region_settings/`.
3. **Build** (`build_region.py`): `roads` cuts streets into the ground, `city` places houses, plots, fences, plants and objects in layers. Everything stays in `analysis/`.
4. **Check.** Every step has checks: slopes, holes, overlaps, room below bridges, objects near roads.
5. **Install.** A package lists its files, their checksums and the release it builds on. The installer refuses when the game isn't in the expected state, and can undo the newest release.
6. **Traffic, pause map, screen map** and other single files are changed by tools of their own, each with `install` and `restore`.

Terrain came before all this, by region: [terrain-toolkit.md](guides/terrain-toolkit.md).

## Where the truth is

| Question | Answer |
|---|---|
| What is installed? | `analysis/active_construction_receipt.json` names the release and its manifest |
| Are our files whole? | `analysis/working_copy_sha256_baseline.json`, checked by `pe_baseline_verify.py` |
| What belongs to Version 1? | `config/v1_files.json` together with `config/original_files.json`, checked by `pe_v1.py` |
| What did the original have? | `config/original_files.json`; changed originals are saved in `root/pe_originals/` |
| What did an older release look like? | `analysis/history/`, read by `pe_history.py` and automatically by the tools |

Because changed originals are saved, the whole original game can be made from `root/`: that is why `game/` may be empty.

## Limits

| What | Used | Limit | What happens beyond |
|---|---|---|---|
| Objects always loaded | 177,305 | 300,000 (we set it; `pe_engine_limits.py`) | Stops while loading |
| Collision files in archives | 1,770 | 2,500 (measured) | Crash while loading. `pe_fewer_collisions.py install` joins them |
| Memory for streamed models | up to 900 MB | 900 set | With 2048 the game crashed on long drives: 4 GB is all a 32-bit program gets |
| Water corners | `pe_water_release.py` counts | 15,200 | Water missing |
| Entries in the water list | the same | 9,999 | Grey spikes in the sky or a black screen |
| Model numbers | mostly used | 65,000, and collision stores 16 bits | Wrong or missing models |
| Archives (IMG) | few | 512 | - |
| Traffic points | 288,609 with the original | 4,096 files of one square each | - |
| Texture names | | 31 letters | Texture not found |

- **Collision must lie inside an IMG archive.** A loose COL file named in `gta.dat` crashed the game.
- **`build_region.py <region> stage`** sets the object limit back to the original. If no install follows at once, run `pe_engine_limits.py install` before starting the game.
- **Model numbers free in December 2026:** 19837 to 19999, 15939 to 15999, 14191 to 14382; untested: 64922 to 65535, 40070 to 40669, 49423 to 49999. The tools find free ones themselves; for something big, count again first.
- **The game's crash on closing** (`std.data.dll+0x16F6DD`) is an old fault of the mod and harmless.

## Changes outside our folder

Everything else that Version 1 changes in the original is listed file by file in `config/v1_files.json`. The main ones:

| What | Tool |
|---|---|
| Traffic (`paths.img`) | `pe_paths.py`, `pe_ghost_traffic.py` |
| Pause map and map on the screen (`radar.img`; from afar `ProperRadarSA.txd`, overview `map` in `models/fronten2.txd`), its zoom and hidden icons (`CLEO/PE_Map.cs`) | `pe_atlas_map.py`, `pe_map_install.py` |
| Rectangular map on the screen | `pe_hud.py` |
| Title, loading and menu pictures | `pe_artwork.py install <zip>` |
| Zones, names, walkers | `pe_zones.py` |
| Engine limits | `pe_engine_limits.py` |
| Flying carpet with checkpoints (key O, then J) | `pe_fly_mod.py` |
| `PatchLogScreen = false` in `PECore.ini` | by hand |
| `CLEO/WreckBalling.cs` switched off by the name `.off` | by hand |
