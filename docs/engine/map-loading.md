# Project Eagle map loading pipeline

> Written in December 2026 from the original game, whose files stood in `game/` then. Now they are in `root/`; the originals of changed files are in `root/pe_originals/`.

## Manifests and selection

The installed `game/modloader/modloader.log:104–107` records `DATA/DEFAULT.DAT` followed by `DATA/GTA.DAT`. It is historical evidence, corroborated by the paths in the current snapshot. The inventory preserves case-insensitive Windows resolution, authored spelling, comments, directive order and repeated references.

| Manifest | Active directives | Observed selection |
| --- | --- | --- |
| `game/data/default.dat` | 2 IMG, 5 IDE, 1 COLFILE. Registers `custom/custom_mods.img` and `modloader/modloader.img`, core IDEs and `models/coll/weapons.col`. All targets resolve. | Historical preload and load. |
| `game/data/gta.dat` | 60 IMG, 183 IDE, 268 IPL. The IPL count includes four ZON paths. All targets resolve. | Historical preload and load. |
| `game/data/gta_quick.dat` | 1 IMG, 13 IDE, 11 IPL, 3 SPLASH. File-bearing targets resolve. | Alternative on disk. |
| `game/data/gta4.dat` | 17 IMG, 90 IDE, 81 IPL, 3 SPLASH. Ten active file-bearing directives have no local target. | Alternative on disk. |

The two historically selected manifests reference **61 unique IMGs** with 91,483 member occurrences. The custom IMG is listed twice across the manifests. `gta.dat:148–149` repeats `GAME_KEY.IDE`, and `gta.dat:181,227` repeats `GAME_LEO.IDE`. All 244 streamed IPLs are in manifest-referenced containers. Archive registration provides eligibility. Actual member precedence and loaded state also depend on the engine, plugins and streaming demand. FLA enables `IMGLIST` handling, and the two observed manifests have no active `IMGLIST` directive.

The game log shows Mod Loader 0.3.7 with `gta3/std.stream.dll` disabled by priority zero. `std.data.dll`, `std.tracks.dll` and the active profile remain relevant. The logged mods were sound overrides. See `game/modloader/modloader.log:33–41,104–107`, `game/modloader/modloader.ini` and `game/modloader/.data/plugins/plugins.ini`. `game/SAMP/` assets and `game/ssmptw.asi` embed a separate candidate registration path that needs multiplayer-specific validation.

## From definitions to placement

1. IMG declarations register streamable members such as DFF, TXD, COL, binary IPL, nodes and animation. Many streamed resources use shared names across containers. Retain device casing, directory index, and manifest position.
2. IDE declarations register object IDs and model/texture mappings. Main and LOD instances then appear in loose and binary IPLs. Check LOD scope and indices before spatially filtering either source.
3. `game/data/gta.dat:295–298` loads `game/S&S/ZON/{map,info,weather,radio}.zon` before geometry IPLs. `game/modloader/modloader.log:300–303` confirms that order. The `map.zon` header says zone names are hardcoded in PECore. Records such as `RDREG02` through `RDREG08` use IDs 22–28, so FLA's 17-level setting does not bound every zone identifier namespace.
4. Loose IPL scene volumes supply occlusion, tunnel/cull, interiors, audio, garages and PECore extensions. Examples are `game/S&S/tunnels.ipl`, `game/S&S/Audiozon.ipl`, `game/S&S/AirportBlips.ipl` and `game/S&S/CarCrushers.ipl`. `game/modloader/modloader.log:569` separately records `game/data/water.dat`. `game/data/Paths/gtasa_tracks_config.dat` selects track files under the FLA patch.
5. PECore adds `game/data/pecore_gps_graph.pegg` via `PECore.ini` and weather-grid binding evidenced by `PECore.log`. Track these and the zone tables as first-class dependencies alongside models, textures, collisions and geometry.

## Coordinates, streaming and radar

`game/fastman92limitAdjuster_GTASA.ini:163–209` and `game/fastman92limitAdjuster.log:68–113` give separate 48,000-unit spans for the world, RenderWare, radar, water and paths. Normal world sectors are 960×960 at 50 units, LOD sectors 240×240 at 200 units, and the repeat grid is 16×16. Radar and water use 96×96 cells, implying 500-unit nominal cells. Paths use 64×64 cells, implying 750 units. The upstream world-size code uses ±size/2, and the installed weather header contains four floats at bytes 20–35 of −24,000, +24,000, −24,000, +24,000. Use ±24,000 as the nominal grid frame. Actual clipping, wrapping and exceptions remain unverified. In particular, `game/S&S/maps/cy/cy.ipl:790–791` has two interior-0 placements around X −50,081. [Fastman92 MapLimits source](https://github.com/fastman92/fastman92_limit_adjuster/blob/master/fastman92%20limit%20adjuster/fastman92%20limit%20adjuster/Source%20files/Modules/MapLimits.cpp#L169-L176)

`game/S&S/Cdimages/default/paths.img` holds the full FLA4 grid. An additional read-only structural probe verified 288,609 node addresses and 597,134 adjacency destination pairs, with 9,862 cross-sector links and 508 nonempty sectors. Extended signed XYZ at node offset 28, divided by eight, yielded X −3,342 to 17,697.5, Y −11,036.625 to 13,248.5, Z −45 to 2,023. Computed cell membership agreed with 288,587 stored tile IDs. Twenty-one exceptions sit on exact cell edges and one is 0.125 units across one. Preserve stored addresses. The GPS log reports 147,175 nodes, numerically equal to the vehicle-node total, but that alone does not establish identical topology. [Fastman92 path loader source](https://github.com/fastman92/fastman92_limit_adjuster/blob/master/fastman92%20limit%20adjuster/fastman92%20limit%20adjuster/Source%20files/Modules/MapLimits.cpp#L6045-L6199)

`game/S&S/Cdimages/default/radar.img` contains unique numeric suffixes 0–9215 for `radarN.txd`. The compressed mips have 1,688 distinct hashes. Two repeated mips account for 6,356 and 934 tiles. Use texture content as a visual clue only. `game/ProperRadarSA.asi` and `game/ProperRadarSA.txd` are associated with menu radar LODs by `game/data/Changelog.txt:95–98` and the ASI's embedded TXD path. `game/SanViveLuaHudSA.asi` and `game/hud.lua:371,443–457,719` handle perspective HUD drawing and the screen transform. `game/PECore.ini` enables RadarEx and GPS, while `game/data/gtasa_radarBlipSpriteFilenames.dat` supplies the FLA filename table. Exact tile orientation in the frontend, texture priority and hook order need runtime characterization.

