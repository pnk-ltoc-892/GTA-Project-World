# Independent review of Phases 6, 7 and 8

The review covers release commits `e81629a`, `ceeb9e5` and `ce33f41`, and the shared implementations at `d441977`. It uses the original phase briefs, the specifications in Git, architecture decisions D09–D12, actual staged bytes, the working-copy journal and loader logs. The review made no changes to either game installation. [Phase 6 plan](../plans/PHASE_06.md) · [Phase 7 plan](../plans/PHASE_07.md) · [Phase 8 plan](../plans/PHASE_08.md) · [Decisions](DECISIONS.md)

**Follow-up · 2026-12-02.** After this review, the owner confirmed gameplay at the installed combined Anne–Argal South site. The loader recorded the Phase 7 shoulders, Phase 8 deck and both streamed collision members. Detailed streaming, reload, runtime headroom and installed-package rollback remain open. [Gameplay evidence](../TEST_RESULTS.md#phase-79-gameplay-confirmation--2026-12-02)

| Phase | Decision | Evidence boundary |
| --- | --- | --- |
| 6 · Integrated prototype | **APPROVED WITH MINOR ISSUES** for the completed Anne–Argal South trial | The exact streamed-collision package reached gameplay, the user confirmed the added stretch, and the runtime receipt records rollback and reapply. The existing shutdown failure, broad streaming, save/reload and performance remain open. The shared installer finding below applies to future transactions. |
| 7 · Terrain | **REQUIRES CORRECTIONS** | The staged two-chunk package passed offline seam and export checks. The general land mask and rigid terrain fit admit invalid inputs. The Phase 7 package has no gameplay or actual rollback evidence. |
| 8 · Physical roads | **REQUIRES CORRECTIONS** | The staged procedural deck passed offline checks. Modular assembly can accept discontinuous wheel tracks. No Phase 8 package has completed the actual route, streaming, save/reload and rollback trial. |

No finding prevents continued offline development. The high-severity findings gate future apply operations, in-world qualification and regional expansion as specified in the developer plan.

## Independent evidence

| Check | Result |
| --- | --- |
| Phase 6 manifest and copy | Rebuilt 11 files byte for byte under `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1`. The four working-copy patch paths match the applied hashes. The journal records this digest. Mod Loader recorded the Phase 6 IDE and IPL, FLA recorded both DFFs and streamed COL ID 265732, and PECore confirms world initialization. The loose-COL attempts crashed during loading. Corroborated the revised trial and the later `std.data.dll` shutdown signature in the actual logs. [Trial history and receipt](ANNE_ARGAL_TRIAL.md) |
| Phase 7 manifest and copy | Rebuilt 10 files byte for byte under `b583b99518943ba9b3905870b9d07323cd3db4f980b374958aaa7e4e3bd75278`. Read-only verification matched the Phase 6 before-state and dependencies. Independently decoded the two IMG meshes and their streamed COL records. All 12 distinct shared seam points had identical serialized DFF coordinates, corresponding quantized COL coordinates, and matching normal and UV sets. The artifact covers 520 shoulder cells. Runtime journal and loader evidence are absent for this package. [Terrain guide](TERRAIN_GENERATION.md) |
| Phase 8 manifest and copy | Rebuilt 11 files byte for byte under `fba6efbba63d0d9f0b7d1ba1a6760682ee71aef4eb91c61c1103b9f624ac70f3`. Read-only verification matched the intended Phase 6 before-state and dependencies. Reparsed the 30 KiB IMG and streamed COL. The procedural deck has 520 faces. Independently repeated all 585 probes against decoded COL, with a maximum residual of 0.003703 game units. Phase 7 seam compatibility is an offline comparison. The Phase 5 graph records zero published repairs and keeps Bullworth isolated. [Road guide](ROAD_CONSTRUCTION.md) |
| Shared regression and timing | All 47 tests passed. Prototype, terrain and construction Inspector smoke tests passed. Timed rebuilds for Phases 6, 7 and 8 were 4.948, 3.058 and 3.946 seconds on this workspace. Direct COL decoding found no zero-area faces in the three staged packages. These measurements cover one 80.7-unit corridor. Regional throughput and engine headroom remain open. [Engine constraints](ENGINE_CONSTRAINTS.md) |

## Findings

| ID | Severity and status | Evidence and effect |
| --- | --- | --- |
| S1 | **High · confirmed shared transaction defect** | The package reader checks payload hashes and then `execute` rereads the staged files for installation or restoration. A scratch fault-injection test changed the staged IMG after validation. Apply wrote the changed IMG and activated `gta.dat` before detecting it. Restoring the correct stage bytes still left rollback blocked by the unexpected bytes in the copy. The per-target lock protects cooperating copy operations. It does not freeze the read set of the staging directory. The installed Phase 6 payload currently matches all approved hashes. [Package read](../tools/pe_prototype_patch.py#L47) · [Apply and rollback](../tools/pe_prototype_patch.py#L182) |
| S2 | **Medium · confirmed codec boundary defect** | The COL writer checks that compressed vertices are distinct, but it accepts three distinct vertices that become collinear after quantization. Three staged archives had zero such faces. The issue applies to future output, particularly narrow or near-vertical faces outside the upward-deck checks. [COL writer](../tools/pe_prototype_formats.py#L79) · [Buffer validation](../tools/pe_prototype_formats.py#L136) |
| P6.1 | **Low · known limits within the accepted trial** | Crest centroids and sampled approach seams support the local proof. The geometry derives sidewall toes from model envelopes and checks upward surfaces at selected points. It does not establish exact retained-volume clearance at depth. The same shutdown fault had already appeared in the baseline. These limits stay attached to the approved historical package. [Prototype shaping](../tools/pe_prototype.py#L79) · [Runtime limits](ANNE_ARGAL_TRIAL.md) |
| P7.1 | **High · confirmed land protection and reuse defects** | A water, protected, or unknown band extending from `x=0` to `x=1` across part of a one-unit cell returns `missing` because the polygon boundary crosses through grid-edge endpoints and bypasses the relation tests. The rigid-reuse check also accepts overlapping duplicate half-faces that compensate for an uncovered half-face in its area totals. A ray through the uncovered portion returned no support. The Anne–Argal build uses a separate fixed pilot mask and procedural fill. These probes affect the general classification/reuse paths and block expansion. [Landmass classification](../tools/pe_terrain_engine.py#L95) · [Rigid qualification](../tools/pe_terrain_engine.py#L271) |
| P7.2 | **High · open engine qualification** | The Phase 7 package adds normals and multiple materials to DFFs and switches active IPL registration. The inspected serialized boundary is sound. The Phase 6 trial used a different mesh payload. Two-chunk render, collision, lamp contact, sidewall clearance, streaming and rollback for Phase 7 are unverified in-game. Radar also depicts water near the pilot while indexed water excludes the footprint. The bounded pilot cannot establish a wider coastline. [Terrain validation](../tools/pe_terrain.py#L163) · [Runtime plan](../plans/PHASE_07.md) |
| P8.1 | **High · confirmed road qualification defects** | The modular solver checks each fitted span against the ideal deck independently. A chain of two valid stock-like modules passed despite a 0.048-unit lateral COL step at their shared seam. The profile also accepts a deck with 100% crossfall and zero longitudinal grade; it reports no lateral limit. The staged default is a separately validated procedural strip, so the modular probe does not establish a defect in that artifact. [Rigid assembly](../tools/pe_road_construction.py#L174) · [Road profile](../tools/pe_road_construction.py#L307) |
| P8.2 | **High · open route and integration qualification** | The package keeps the Phase 6 fill and compares against the Phase 7 terrain offline. Phases 7 and 8 are alternative `gta.dat` registrations with the same Phase 6 before-hash and distinct after-hashes. A combined road and terrain trial requires another package. The pilot uses an unpublished Phase 5 repair candidate and a documented design lane count. Published primary-road repair acceptance, the Phase 8 route, save/reload and rollback remain open. [Build and baseline](../tools/pe_road_build.py#L268) · [Dependencies](../tools/pe_prototype_patch.py#L105) |
| P8.3 | **Medium · bounded infrastructure and scalability risk** | The bridge routine checks clearance where supplied lower triangles overlap the deck. A reviewed survey must establish coverage over the required span before that numerical result can qualify a crossing. Junction and bridge examples remain synthetic. Rigid assembly enumerates station spans and uses pairwise face checks. The pilot's three catalogue leads produced no qualified chain and therefore do not exercise large-scale assembly or live stock-module streaming. [Bridge and clearance](../tools/pe_road_construction.py#L269) · [Road catalogue](../tools/pe_road_build.py#L86) |

## Architecture and subsequent phases

The shared read-only site survey, existing asset catalogue, narrow static writers, exact source checks and Inspector workflow are appropriate for the corridor. Phase 7 verifies a useful shared seam between its two chunks. Phase 8 consumes surveyed rails and reports source authority separately from geometric fit. The staged artifacts retain the original model files, published graph and developed infrastructure. Those are evidence for local and offline preservation. Other sites still need complete protected-volume, water, frontage and engine checks.

The most valuable follow-up is to strengthen the existing shared geometry and transaction boundaries. Keep the Phase 6 package as the runtime control. Phase 9/10 can use the offline geometry as provisional evidence, while production access corridors and supported terrain require the corrected interfaces and real-world qualification. Phase 11 should use the published graph's approval state independently of manual driveability. [Phase 9 review](PHASE_09_REVIEW.md) · [Developer remediation](../plans/PHASE_06_08_REMEDIATION.md)

## Reproductions

Run with the project Python and `PYTHONPATH=tools`. Each probe is offline. The installer probe uses a temporary directory with fixture bytes only.

```python
from pe_terrain_engine import Landmass, ElevationSolver, TerrainGenerator, TerrainProfile
from pe_road_geometry import point_heights
from pe_prototype_formats import col3

rows = [[(0, 0, 0), (0, 1, 0)], [(1, 0, 0), (1, 1, 0)]]
land = {"role": "intended-land", "polygon": [(0,0), (1,0), (1,1), (0,1)]}
band = {"role": "water", "polygon": [(0,.1), (1,.1), (1,.2), (0,.2)]}
print(Landmass.from_polygons(rows, [land, band]).states)  # (('missing',),)

rails = [[(x,0,0), (x,1,0)] for x in range(4)]
solver = ElevationSolver(rails, [1], 1, TerrainProfile(0, 1, 1, None))
generator = TerrainGenerator(solver, Landmass((("missing",),) * 3, ()))
mesh = generator.chunk(0, 3)
faces = [tuple(mesh.vertices[i] for i in f) for f in mesh.faces]
a, b, c = faces[2]
half = (a, tuple((x+y)/2 for x,y in zip(a,b)), c)
broken = faces[:2] + [half, half] + faces[3:]
print(generator.qualify_reuse(mesh, broken, broken))  # True
print(list(point_heights(1.85, .05, broken)))           # []
print(len(col3(((0,0,0), (.02,.001,0), (.04,0,0)), ((0,1,2),), "thin", 1, 0)))
# 146 bytes despite the quantized triangle having zero area.
```

For S1, use a normal schema-2 fixture with `data/gta.dat`, a fixture IMG and matching checksums. Patch `check_dependencies` in the test to alter the staged IMG after `package()` has verified it. Run apply. The reviewed tool writes the altered IMG and publishes `gta.dat` before the final hash check fails. Restore the staged IMG, then request rollback. The wrong IMG in the target causes rollback to fail at its initial state check. The same read-twice path is used by schemas 3–5. [Existing fixture pattern](../tests/test_prototype.py)

For P8.1, use a straight five-unit module, four units wide, with center Z zero at both sockets. Set every other rail to Z −0.024 at its start and +0.024 at its end. Use its mesh for both render and COL and run `RoadSegmentPlacer.assemble` on a straight route with stations X 0, 5 and 10. It returns two placements despite their 0.048-unit discontinuity. For the crossfall probe, set Z equal to Y on all route rails. `profile(max_grade=.08, max_turn=18)` still returns zero longitudinal grade.
