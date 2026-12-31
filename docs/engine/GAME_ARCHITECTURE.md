# Project Eagle game architecture

> Written in December 2026 from the original game, whose files stood in `game/` then. Now they are in `root/`; the originals of changed files are in `root/pe_originals/`.

The inspected installation is `game/` in the workspace. The recursive scan found **2,084 files and 11,100,245,716 bytes**. It read all 70 IMG directories and catalogued 94,175 members. Paths in the audit are workspace-relative and retain their installed spelling.

| Installed path | Role and evidence |
| --- | --- |
| `game/gta_sa.exe`, `game/gta_pe.exe` | Separate x86 PE entry points. The packaged shortcut names `gta_sa.exe`, and crash logs name both. The engine extension report records the executable comparison. |
| `game/data/` | Load manifests, IDE definitions, stock-layout map files, processed water, population and region tables, tracks, script resources, and PECore graph files. 753 loose files. |
| `game/S&S/` | Main expanded world and regional packaging. 503 loose files across `Cdimages/`, `maps/`, `ZON/`, `Interior/`, `Garages/`, `Cull/` and `Occl/`. |
| `game/models/`, `game/anim/`, `game/text/`, `game/audio/` | UI and generic models, collisions, animations, localized GXT and audio. `models/gta3.img` and `models/gta_int.img` have empty VER2 directories. |
| `game/custom/` | Manifest-listed `custom_mods.ide`, `custom_mods.ipl` and `custom_mods.img`. |
| `game/CLEO/`, `game/scripts/`, `game/plugins/`, root ASIs | Script hosts, optional modules, ASI loader settings, engine and rendering extensions. |
| `game/modloader/` | Profiles, modules, historical load log, sound overrides and empty `modloader.img`. |
| `game/SAMP/`, `game/ssmptw.asi`, `game/ssmp_launcher.exe` | Multiplayer-associated assets and binaries. See the separate evidence in the engine extension report. |
| `game/Backups/`, `game/CarBackups/`, `game/PROGRAMS PACK/`, `game/TM/` | Backup and utility material. Preserve path provenance when comparing it with manifest-selected assets. |
| `game/src/`, `game/ProjectEagle_crashes/` | SAAT audio utility source and historical crash logs. No PECore source was identified here. |

## World representation

The manifest and region tables overlap in purpose. An IMG packages resources, an IDE links IDs and names to asset references, IPLs place instances and define scene features, and ZON entries classify geographic volumes for gameplay. Shared assets and hardcoded region names cross directory boundaries. An archive basename provides a useful starting point for grouping assets and needs further checks against placement and zone membership.

| Layer | Installed examples and dependencies |
| --- | --- |
| San Andreas | `game/S&S/Cdimages/andreas/GAME_LA.img`, `GAME_LV.img`, `GAME_SF.img`, `GAME_SA.img` in the same directory. Definitions include `game/data/maps/LA/LAn.ide` and placements include `game/S&S/maps/sa/LA/LAn.ipl`. |
| Liberty City | `game/S&S/Cdimages/liberty/GAME_LC.IMG` and `fortstaunton.img` in the same directory. `game/S&S/maps/lc/comn.ipl` places a bridge and LOD. `game/S&S/Cdimages/liberty/comNtop.ide` identifies their texture dictionaries. |
| Vice City | `game/S&S/maps/VC/airport.ipl` and `game/S&S/Cdimages/vice/GAME_VC.img` plus `GAME_BINVC.img` in the same directory. The latter holds 21 binary IPL members. |
| Other regions | The manifest sections cover areas including Cheyenne, Cottonmouth, Argal, Rose, Frostwater, Upstate, Redland and Prairie. `game/S&S/Cdimages/cotton/game_cm.img` and `game/S&S/maps/cm/props/A07_REDL.ipl` show why a region name alone is insufficient for asset ownership. |
| Roads, terrain and bridges | Visual surfaces are DFF geometry placed by IPL, often with separate LOD placements and TXD and COL dependencies. Verify collisions, traffic and neighboring tile links independently. |
| Water and underwater terrain | `game/data/water.dat` contains processed geometry with per-vertex values. `game/S&S/maps/sa/leveldes/seabed.ipl` places separate seabed geometry. Tunnel scene volumes can affect presentation and traversal. |
| Navigation and transport | `game/S&S/Cdimages/default/paths.img` contains FLA4 vehicle and pedestrian nodes. `game/data/Paths/gtasa_tracks_config.dat` lists ten track filenames, including Liberty City subway tracks. `game/data/pecore_gps_graph.pegg` supplies a separate runtime GPS graph. |
| Gameplay geography | `game/S&S/ZON/map.zon`, `info.zon`, `weather.zon` and `radio.zon` in that directory classify map, navigation, weather and radio. Interior and garage placements, scripts and population files add further dependencies. |

## A bridge traced to installed assets

`game/S&S/maps/lc/comn.ipl:46–47` places ID 21556 `arc_bridge` with LOD index 45 and ID 21629 `lod_bridge`. `game/S&S/Cdimages/liberty/comNtop.ide:8,81` associates these with `comjetty` and `comlod1`. `game/S&S/Cdimages/liberty/GAME_LC.IMG` contains `arc_bridge.dff` at byte 2,838,528, `LOD_bridge.dff` at 114,249,728, `comjetty.txd` at 29,741,056, and `comlod1.txd` at 39,225,344. Collider membership, traffic links and traversability remain open. This is a suitable fixture for the next implementation milestone.

The changelog documents content and changes to particular cities, but world coverage, asset counts and radar imagery do not establish completion. A future city classification needs separate evidence for geometry, collision, connectivity and gameplay. See [map loading](MAP_LOADING_PIPELINE.md) and [known limitations](../ARCHITECTURE.md#limits).

