# Engine extensions

> Written in December 2026 from the original game, whose files stood in `game/` then. Now they are in `root/`; the originals of changed files are in `root/pe_originals/`.

## Executables and loader

`game/gta_sa.exe` and `game/gta_pe.exe` are both 14,383,616-byte x86 PE images with byte-identical `.text` and equal DLL import lists. Their SHA-256 values differ and are in the JSON inventory. Static comparison found 722 different bytes across header, `.rdata`, `.data` and `.rsrc`. The changed strings include settings and save identifiers, the window title and user-files directory. Both import `vorbisFile.dll`. That DLL has Silent's ASI loader strings and references `scripts/global.ini`, which sets `LoadPlugins=1`. The historic module list includes `vorbisFile.dll` and the separate `vorbishooked.dll`. These facts support, but do not establish, exact hook and plugin order.

## Expansion components

| Component | Installed evidence |
| --- | --- |
| `game/$fastman92limitAdjuster.asi` | `game/fastman92limitAdjuster.log:1,11` reports 7.7 beta, WIN_X86 and GTA SA 1.0 US HOODLUM. The ASI imports `DllTricks.dll`, `MinHook.x86.dll` and `zlib1.dll`. INI and log show widened streaming IDs, coordinate and track patches, 512 IMG slots, 2,048 MiB streaming memory, 3,000 handles, 200,000 DFF IDs, 65,000 TXD, 65,000 COL, 2,560 IPL and 4,096 path DAT slots. ID widening and saved data layout are significant for compatibility. |
| `game/PECore.asi` and `game/PECore.ini` | Core imports `CLEO.asi` and uses feature flags for zone, radar, weather/timecycle, radio, GPS, gangs, regional population and plates, HUD, animated features, script opcodes, stats and crash reporting. The INI has a disabled distant-traffic simulation that shares the GPS graph. |
| `game/PECore.log:15,35–37,57,101,113–132` | Reports the `arpt/scrl/cloc/crsh/pick` parser, 147,175 GPS nodes and 253,962 directed edges, 4 initial airstrips with zero custom at RadarEx init, and later parser totals of 11 airports, 11 scrollbars, five clocks, two crushers and zero pickups. Reports 1,578 navzones, 1,452 info slots, 512 unmapped and a 2048×2048 weather grid. Timing and post-init integration matter. |
| `game/ProperRadarSA.asi`, `game/ProperRadarSA.txd` | Menu-map radar LOD evidence from the packaged changelog and embedded resource path. |
| `game/SanViveLuaHudSA.asi`, `game/hud.lua` | Installed Lua HUD components. `hud.lua` explicitly supplies a perspective radar transform. `game/lua51.dll` also exists. Use import evidence to attribute a Lua version where required. |
| `game/modloader.asi`, `game/Modloader_Patch.asi` | Loader and local patch. The patch contains strings for `modloader/modloader.img` and frontend resources. `game/modloader/modloader.log` records active modules and override activity. |
| `game/cleo.asi`, `game/cleo4.dll`, `game/cleo5.dll` | Installed CLEO bridge and versions. Historical `game/cleo.log:3,454,469` records CLEO 5.0.3 and loading of `Limits.cs` and `MapTeleporter.cs`. |
| `game/ssmptw.asi`, `game/samp.dll`, `game/ssmp_launcher.exe` | Multiplayer candidates. The ASI imports MinHook and embeds SAMP, FLA and PECore references. `game/SAMP/` contains `SAMP.ide`, `SAMP.ipl`, `SAMP.img`, `SAMPCOL.img`, `CUSTOM.ide` and `custom.img`. Presence does not establish single-player activation. |

The inventory locates all 25 ASI files. Other root modules include `bikearmfix.asi`, `discord-rpc.asi`, `FixMidleWheelsTuning.asi`, `GTASA.WidescreenFix.asi`, `RepairGTA.SA.asi`, `SilentPatchSA.asi`, `skygfx.asi` and `_noDEP.asi`. The eight ASIs under `game/plugins/` are `CustomStartScreenByDarkP1xel.asi`, `MemCleaner.asi`, `menupatch.asi`, `MiTurboFix.asi`, `samp_grass.asi`, `SAMPGraphicRestore.asi`, `ssmp-rpc.asi` and `SunFix_SevenMemz.asi`. Their filenames indicate candidates for further attribution. They do not establish build provenance, activation or patch order.

The scan found 80 CS files, 12 CLEO modules, three loose SCMs, one SC, one Lua file and 20 `.off` files. Exact paths are in the inventory. Active and legacy script entry candidates include `game/data/script/main.scm`, `game/data/main.scm` and `game/data/script/samp.scm`. Script and custom opcode dependencies remain to be mapped before deleting regions or moving spawns.

`game/ProjectEagle_crashes/2026-12-02_00-45-09.log` identifies `gta_sa.exe` and several modules above and records a write access violation in `std.data.dll`. Across 16 historical logs, the reported module is `std.data.dll` in eight, `gta_sa.exe` in four, FLA in two, Mod Loader in one and `gta_pe.exe` in one. Those are crash locations. The cause and current reproducibility remain open.

