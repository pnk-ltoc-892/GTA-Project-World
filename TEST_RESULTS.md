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

## Phase 7 Anne–Argal terrain pilot · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 35 passed, including four terrain engine and patch tests. |
| Coverage and seam | 520 missing shoulder cells generated, 260 retained road cells excluded. The shared station 33 matched across eight top edges and two cliff toes. Independent regeneration, water/protected masks and rigid-asset qualification passed focused tests. |
| Protected geometry | Checked against 5,155 existing render and COL faces. The 31 intended approach contacts were within 0.00421 game units of their surveyed seam. No other crest-height overlaps were found. Lamp ground changed by at most 0.000080 game units at its tested footprint points. |
| Export | The two DFFs and two streamed COL3 models in an 80 KiB IMG passed round-trip verification. The maximum sampled difference between collision and rendered terrain was 0.00347 game units. Text placement round trips preserved the Phase 6 road and lamp. |
| Reproducibility and performance | The rural build regenerated identical staged files. All nine profiles passed the offline build and export checks in 2.87–3.37 seconds each on this workspace. [Offline results](analysis/phase7_terrain_performance.json) |
| Inspector | Terrain preview, all five layers, chunk selection and cross-section movement passed the Tk smoke test. |
| Working copy | The approved Phase 6 baseline matches all before-state hashes and required dependencies in the read-only check for manifest `b583b99518943ba9b3905870b9d07323cd3db4f980b374958aaa7e4e3bd75278`. Phase 7 activation and rollback passed on a synthetic fixture. Game launch, gameplay and runtime performance for the actual package remain pending. |

[Terrain instructions and scope](docs/TERRAIN_GENERATION.md)

## Phase 8 Anne–Argal physical road pilot · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 40 passed, including five new construction and patch tests. |
| Route and profile | Regenerated 80.710 game units across 66 stations. Candidate alignment XY residual was below 0.001; perpendicular width was 7.687–8.545 units; maximum longitudinal grade at the sampled deck columns was 1.21%; maximum successive centerline heading change was 9.62°. |
| Existing interfaces | Both shoulder rails matched the tested Phase 6 fill and staged Phase 7 terrain exactly. Eighty approach checks stayed within 0.10 XY and 0.000025 Z game units. Tested 6,455 retained or terrain faces with no unapproved crest-height intersections. |
| Asset selection | Three catalogue records passed the nominal width screen. No qualified rigid chain fit the approved footprint. The procedural deck reused the tested road raster. |
| Export | One DFF with 520 top faces and one streamed COL3 record with 520 faces round-tripped in a 30 KiB IMG. All 585 wheel-track and centerline collision probes hit within 0.00371 game units of render elevation. |
| Determinism and UI | Repeated staging produced identical files and manifest `fba6efbba63d0d9f0b7d1ba1a6760682ee71aef4eb91c61c1103b9f624ac70f3`. Tk rendered all construction layers and disabled staging for the unqualified modular preview. |
| Infrastructure fixtures | Tests cover two rigid placements on a rotated route, variable-width road with a pinned grade and crown, shoulder attachment, T and four-way junctions, a roundabout island, and single-span clearance. |
| Patch and runtime | Synthetic modular apply, reapply and rollback verified the known baseline and rejected a changed dependency. The actual staged road package passed read-only validation against the disposable Phase 6 copy. Gameplay, streaming, save/reload and runtime rollback remain pending approval and trial. |

[Road construction and runtime checks](docs/ROAD_CONSTRUCTION.md)

### Independent review of Phases 6–8 · 2026-12-02

All three packages rebuilt byte for byte, all 47 tests passed, and the three Inspector smoke tests passed. Read-only checks matched the installed Phase 6 hashes and the Phase 7/8 before-states. Independent inspection of Phase 7 confirmed identical serialized positions, COL positions, normals and UVs at all 12 shared points. Scratch probes reproduced the transaction read-set issue, zero-area quantized collision acceptance, invalid green-lighting of terrain exclusions and rigid coverage, and unchecked modular seam and crossfall defects. Phase 6 retains its bounded gameplay evidence. Actual Phase 7/8 runtime and rollback remain unverified. [Evidence and reproduction](docs/PHASE_06_08_REVIEW.md) · [Developer remediation](plans/PHASE_06_08_REMEDIATION.md)

### Preflight corrections for Phases 7–8 · 2026-12-02

| Check | Result |
| --- | --- |
| Automated validation | 55 tests passed. Scratch transactions exercised changed stage payloads and evidence, changed backups, mismatched approved copy and a changed target resource before activation. Terrain, road and COL regression cases reject the inputs reproduced by the review. |
| Phase 6 control | Regenerated the complete applied package byte for byte. All four installed paths matched manifest `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1`. |
| Phase 7 terrain | Rebuilt manifest `b583b99518943ba9b3905870b9d07323cd3db4f980b374958aaa7e4e3bd75278` unchanged. Seeds 7093 and 7094 matched all 14 serialized seam attribute tuples, representing 12 positions with separate top and wall attributes where required. |
| Phase 8 road | Rebuilt manifest `77c863e9199f3c5d2caa9bd7260da10ab6d97ace5ad0fd6d614f7c36123de7c5`. Its game payload is byte-identical to the reviewed road package. The added crossfall check recorded 1.31% against the pilot's configured 8% cap. All 585 contact probes still pass. |
| Inspector and working copy | Terrain and road smoke tests passed. Both packages passed read-only checks against the exact Phase 6 baseline and sources. Gameplay, streaming, save and reload, and actual rollback remain pending. [Current preflight receipt](analysis/phase6_08_preflight.json) |

## Phase 9 Cottonmouth urban calibration · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 47 passed, including seven urban geometry, survey and placement tests. |
| City survey | The CM02 rectangle at X 9330–9375 and Y −4470 to −4425 returned 45 ground contacts, 49 protected road hits and six protected placement hits on a 100-point lattice. All local survey DFF/COL bindings decoded. The 20-unit window screen found zero candidates within the 0.16-unit design relief limit. [Bounded survey](analysis/phase9_cm02_survey.json) |
| Layout | The calibration preserved streets, sidewalk clearance and the planned open-space reserve. Three parcels retain road frontage and leave separate front access and back garden reservations. Area residual was zero and there were no unapproved overlaps. |
| Model and ground | Ten stock assets passed binding and foundation qualification for the low-rise style. Three distinct stock placements fit. The greatest sampled under-footprint relief was 0.064 game units. No new models or textures were required. |
| Styles and reproducibility | All nine style configurations generated and validated. Seven produced stock placements on the calibration block. Downtown and rural-town left their plots unresolved under the configured fit criteria. Repeated low-rise generation matched manifest `71d314b03e781846e9cefc6672f96cf8e7889102874ed68929745faad3473ae4` and all staged bytes. [Style timings and results](analysis/phase9_style_validation.json) |
| Inspector and locks | The Tk smoke test exercised the survey, parcel, before/after and validation layers and retained a locked stock placement when the seed changed. The integration test retained the locked placement with density set to zero and rejected a stale lock source. |
| Export and runtime | The three stock IPL records round-tripped in calibration space. The package has no registration payload and has no in-game trial. Actual site and manifest approval remain required. |

[Calibration and gameplay scope](docs/URBAN_GENERATION.md)

### Independent Phase 9 review · 2026-12-02

| Check | Result |
| --- | --- |
| Repeated offline tests | All 47 tests and the Inspector smoke test passed on the reviewed implementation. Two independent default builds matched the staged artifact byte for byte in 1.386 and 1.226 seconds. |
| Independent dependency read | All 17 loose or archived dependency records matched member name, bytes and SHA-256. |
| Adversarial geometry fixtures | Nested street loops overlapped. A Phase 8 bend surface extended past the urban right-of-way mask. A translated parcel passed area validation. Separate render and collision triangulations concealed a 0.10-unit foundation discrepancy. |
| Revision probes | A modified nonunit quaternion survived a lock and an over-cap stock model was retained. A malformed prior scene caused a `KeyError`. |
| Engine evidence | The patch reader refused the calibration manifest. The only working-copy journal and gameplay receipt were from Phase 6. Phase 9 compatibility, streaming, save/reload and rollback still require an approved trial. |

Review outcome is **REQUIRES CORRECTIONS**. [Findings and reproduction](docs/PHASE_09_REVIEW.md) · [Developer remediation](plans/PHASE_09_REMEDIATION.md)

### Combined trial and Phase 9 correction checks · 2026-12-02

| Check | Result |
| --- | --- |
| Combined Phases 6–8 | The exact approved manifest `b6ec7882e88c783ad132ea346f3516376a1e51cd8fa62a64c5492472f5780c87` applied to the disposable copy. Read-only inspection verified all six affected files. The combined IPL holds road 30995, shoulder models 30996 and 30997, and the retained lamp 1294. Serialized render and collision matched for all 134 common rail checks. Gameplay and actual rollback are pending. [Apply receipt](analysis/anne_argal_integrated_apply_receipt.json) |
| Regression and recovery | All 62 automated tests passed. The new combined transaction fixture verified apply and rollback to the exact Phase 6 registration. Independent rebuilds of the combined stage matched. |
| Phase 9 calibration | The corrected preview still places three stock assets on three parcels. Regressions cover nested and grade-separated blocks, the Phase 8 turn reservation, translated equal-area parcels, crossing render/COL triangles, over-cap locked height, bad quaternions and altered stage content. The Inspector smoke test passed. The preview has no game registration. |
| Phase 9 site qualification | CM02 and the sampled CM04 lead did not yield a qualifying ground window. CM05 yielded six flat windows with no demonstrated street-level access. No Phase 9 game package was created or applied. [Land and access evidence](docs/URBAN_GENERATION.md#pilot-scope) |

### CM03 Phase 9 field preflight · 2026-12-02

| Check | Result |
| --- | --- |
| Site | Reviewed plot at X 10910–10930, Y −5915 to −5895. Exact lot support relief was 0.01782 units. The lot and approach are clear of indexed water and measured protection. |
| Sidewalk and vehicle link | Five section traces between the frontage and the existing sidewalk had zero projected support gap. Maximum render/COL height separation was 0.00255 units. Linked the measured road to observed FLA4 addresses 1582:676 and 1582:677 in the unchanged published graph. |
| Stock instance and package | Model 111261 passed fit, binding and text IPL round trip. The field stage regenerated byte for byte. The patch adds one IPL registration to the verified combined copy and passed a read-only check. [Field preflight](analysis/phase9_cm03_field_preflight.json) |
| Regression and recovery | 65 automated tests and the city Inspector smoke test passed. The scratch phase 9 apply and rollback preserved all Phase 6–8 resources and refused a changed prerequisite. Gameplay and actual rollback are pending. |

[Trial procedure and locator](docs/URBAN_GENERATION.md#cm03-field-trial)

The owner approved manifest `db1d8c0e8cb104cd463c3a1c48bcfda3a47c7e9b000628f0f9aba715620cdb2a` for the disposable copy. Apply and read-only post-apply verification passed for both affected paths. Direct inspection verified that the combined Anne–Argal and CM03 IPL lines appear once each and that the installed CM03 IPL references stock model 111261. The original game registration still matches its recorded baseline. [Apply receipt](analysis/phase9_cm03_field_apply_receipt.json)
