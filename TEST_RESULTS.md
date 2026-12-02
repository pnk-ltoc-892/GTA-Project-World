# Project Eagle test results

## Phase 4 asset intelligence · 2026-12-02

| Check | Result |
| --- | --- |
| `python -B -m unittest discover -s tests -v` | 18 passed, including existing installed-world landmarks and new material, render-section, duplicate binding, missing collision, correction, parcel screening and cache tests. |
| `world_inspector.py view --smoke` and `view --asset-smoke` | Passed. The asset browser found bridge model 21556, drew its local hull and focused placement 99713 on the existing map. The normal map smoke also passed. |
| Installed catalogue | 67,256 profiles and 1,463 sampled city or district profiles. The cold build decoded 67,197 mesh entries. A profile rules refresh reused all 67,197. A repeat build reused the catalogue with zero mesh decodes. SQLite integrity and foreign keys passed. |
| Liberty City bridge control | `arc_bridge.dff` resolves inside its IMG. Observed LOD model 21629 and indexed collision bounds are present. DFF metadata records 1,596 vertices, 774 triangles and four base texture names. Automatic sockets remain unknown. |
| Representative queries | Deterministic lists for rectangular residential parcel fit with Liberty City usage, flat terrain extent/relief, and model-local road width/heading. `gtw_road1B10` yields two 10-unit render sections and adjacent candidates. |
| Source integrity | The original world-index SHA-256 remains `326996cfd37f7260df0b37f57ae22749c1fc17d9961ae192c78e20416af3014e`. The catalogue writes under `analysis/`, using read-only source handles. |

The bridge check compares the indexed installation and Inspector hull/placement. In-engine appearance, active texture and collision precedence, and traversability require a working-copy trial. Taxonomy and fit remain screening tools. True setbacks, block areas, geometric street spacing, architectural styles, frontage and verified contact surfaces are still open. [Asset library guide](docs/ASSET_LIBRARY.md) · [Phase 5](plans/PHASE_05.md)

## Phase 5 logical roads · 2026-12-02

| Check | Result |
| --- | --- |
| Unit and installed-index tests | 24 passed. New fixtures covered bounded COL3 faces, incomplete contact, raster thinning and junctions, opposing endpoints, water crossing, invalid at-grade joins, separated levels, explicit isolation, accepted revision stability and retained navigation. |
| Inspector smoke checks | Map, asset browser and logical road editor passed. The road editor selected a proposal, drew its overlay and displayed the connectivity check. |
| Installed surface coverage | 5,906 road footprint proxies, 180 sampled DFF corridors and 57 sampled COL-supported corridors. The coverage report contains 43,930 findings classified by evidence limits. |
| Installed topology and candidates | 147,175 vehicle nodes and 300,739 unique non-self directed links. 2,118 duplicate links and 83 self links were recorded in the source audit. The target retained all unique directed links. Ranked 71 pending links, including 25 between distinct weak components. |
| Region access | Two-way directed reachability for selected anchors in 22 of 23 authored region groups. Bullworth has no vehicle anchor. 110 weak components are enumerated separately. |
| Radar | Native 500-unit Liberty City window with 288 center samples and 557 offset samples produced 14 low-confidence lines, one with no nearby mapped evidence in the screen. |
| Publication | Published with the project owner's intentional-isolation exception for Bullworth (region 14). The export matches all 147,175 draft nodes and 300,739 draft edges, has zero topology issues, and contains zero accepted repairs. The planning database passed SQLite's quick check. |

The published target validates logical topology over installed data. Physical traversability, GPS semantics, final elevations and any true absence of road geometry require further survey. [Road reconstruction guide](docs/LOGICAL_ROAD_NETWORK.md)

## Phase 6 Anne–Argal South · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 31 passed. New tests exercise static DFF, COL3 and IMG round trips, collision winding, additive registration, the installed survey and deterministic regeneration. Patch tests cover explicit manifest approval, the protected original path, dependency and dirty-file rejection, interrupted apply and rollback. |
| Inspector | Map, asset browser, road editor and prototype preview smoke checks passed. The existing map displays the approved footprint, observed samples and staged terrain, road and prop overlays. |
| Geometry | 66 stations and an 80.710-unit centerline. The maximum sampled grade is 4.56%. At 120 seam probes the maximum XY residual was 0.10 and maximum Z residual 0.001 game units. Generated crest triangle centroids found no retained crest-height intersection. |
| Export | Reparsed two DFFs, two COL3 records, two IDE definitions and three IPL placements. Render-to-contact residuals stayed below 0.0034 game units at sampled crest triangle centroids. Both texture names resolve in the reused TXD. |
| Disposable copy | Dry-run, apply, rollback to five known before-states, deterministic regeneration and reapply passed. All 2,084 restored file paths and sizes match the input tree after rollback. [Working-copy receipt](analysis/phase6_working_copy_checks.json) |
| Live testing | Two patched launches failed at 13:20:46 and 13:21:40. Both primary crashes report a read access violation at `0x42240000` in the loading-screen/level-loader stack and name `data\pe_phase6\corridor.col` as the last file loaded. The later `std.data.dll` write violation is in process shutdown and matches an older baseline crash offset. [Crash notes and comparison test](docs/ANNE_ARGAL_TRIAL.md#loading-crash) |
| Post-crash copy state | The installed patch matched its approved manifest before rollback. Rollback and a read-only dry-run verified the five targets of the initial trial in their original states. |
| Baseline launch comparison | The project owner confirmed gameplay after rollback. PECore recorded world initialization and radio-region entry. The 13:31:08 crash signature in `std.data.dll` matches the prior shutdown fault. |
| Revised registration trial | All 31 tests passed after placing collision in the IMG. Both DFFs and the COL, IDE and IPL bytes match the first trial. The working copy passed apply, rollback, reapply and hash checks for the four paths in approved manifest `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1`. |
| Revised live trial | The project owner confirmed the added stretch worked in-game. Mod Loader recorded the IDE and IPL. FLA recorded the loaded road (30998), fill (30999), streamed COL (265732) and retained approach models. The older `std.data.dll` shutdown error recurred at 13:40:40. [Runtime receipt](analysis/phase6_runtime_receipt.json) |

This evidence covers the approved Anne–Argal South site. A timed performance comparison, a dedicated save/reload test and a wider return-route trial remain unmeasured.
