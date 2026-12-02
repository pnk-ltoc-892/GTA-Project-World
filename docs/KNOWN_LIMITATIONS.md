# Known limitations and next milestone

This audit used installed files, archive metadata, bounded binary inspection and historical logs. No game or bundled executable was launched. The snapshot inventory verifies game file paths, sizes and modification times before and after scanning. It hashes the two main executables. A full content hash of every asset was outside the inventory pass.

| Open question | Evidence and consequence |
| --- | --- |
| Current effective load order | Historic FLA and Mod Loader evidence points to an earlier installation path. `game/Namaste America.lnk` also references an old path. The current directory contains both executables. Reproduce launch only in a separate approved runtime validation step. |
| Asset precedence and LOD ownership | Multiple archives and loose files can share names. Manifest selection and IMG directory metadata do not establish winning content. `game/CLEO/skin.img` repeats `luigi.dff`. Validate ID resolution, duplicate rules and streamed LOD relationships before any edits. |
| Malformed or custom text | `game/S&S/maps/pt/peachprops.ipl:1179–1185` contains INST rows with a missing interior field. `game/S&S/Cdimages/perra/int_perra.ide:39–42` places IDs 36425 and 36447 under `tobjy`, used by `game/S&S/maps/SPL/INT_SPL.IPL`. `game/S&S/maps/CM/props/A07_REDL.ipl:17–28` has ID/name discrepancies against `game/S&S/Cdimages/cotton/props/cm_lvlprops.ide`. Preserve and validate these as authored. They are not confirmed load failures. |
| Effective bounds and radar orientation | Grid math and installed assets establish nominal extents. A Cheyenne IPL contains placements around X −50,081, and `game/S&S/paths.ipl:8–10` lists positions below X −33,000. Runtime clipping, visibility and occupancy outside the nominal extent remain open. Radar tile-to-world axis mapping and frontend hook order remain open. |
| FLA4 navigation | Header/extent and graph address checks establish the archived structure. Surface driveability, path modes, flags, links to water/rail transport, GPS graph equivalence and gameplay connectivity require validation. |
| PECore graph and custom sections | PEGG and PEWG have partial header coverage. `PECore.log` reports both 11 parsed airports and zero custom airstrips at RadarEx initialization. It warns of pickup rows skipped by the custom parser. Full linking, later registration and effects need verification. |
| Collision, water and transport dependencies | COL element membership, interior transitions, traffic lanes, track placement and water/tunnel behavior were identified as independent layers. Full graph joins and output validation are pending. |
| City or region completion | The menu map, changelog, geometry counts and nav graph can guide investigation. They cannot establish that a city is complete or suitable to retain. A gameplay and connectivity baseline is needed. |
| Terrain pilot scope | The Anne–Argal preview inherits the tested fill envelope. Radar and indexed water evidence differ there. Coastline, island and inland-water mapping beyond the sampled corridor, raised deck and tunnel clearance, and runtime performance of the new package still need validation. [Terrain guide](TERRAIN_GENERATION.md) |

## Recommended next implementation milestone

Build a **read-only asset dependency and connectivity index for one Liberty City bridge corridor**. Trace `comN.ipl` through IDE IDs, main and LOD models, TXD, COL, adjacent FLA4 tiles, water/tunnel volumes, zones and radar. Compare IMG, IDE and IPL decoding across two implementations, preserve unknown byte ranges and custom sections, and report unresolved references with their exact source locations. Produce a view that shows the assembly and its adjacent links at their existing coordinates. Consider a region inclusion or removal plan after this fixture passes and the required dependencies are mapped.

