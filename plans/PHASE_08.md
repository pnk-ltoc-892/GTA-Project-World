# Phase 8 — Physical roads, infrastructure and working-copy trial

Expand runtime acceptance and recovery coverage after the [Phase 6 Anne–Argal gameplay trial](PHASE_06.md). Use the initial patch lifecycle and the Phase 7 two-chunk seams to test repeated load, streamed transitions and recovery in a surveyed region.

**Dependencies and reuse.** Use the Phase 5 target, the Phase 4 road catalogue, the tested Phase 6 package and the Phase 7 terrain seam coordinates. The Phase 8 pilot uses Phase 6 for its runtime baseline and Phase 7 for offline compatibility. Reuse existing material dictionaries and qualified COL bindings. Apply only an approved plan and manifest.

## Construction interfaces

| Component | Input | Output and guard |
| --- | --- | --- |
| RoadSegmentPlacer | Ordered survey stations, road class, lanes, catalogue sockets and model surfaces | Rigid transforms that match end width, heading, elevation and coverage. Require exact collision, qualified dependencies and compatible grade. |
| RoadMeshGenerator | Station rails or sampled centerline, width, elevation pins and profile | Indexed strip with stock texture coordinates and crown. Taper the crown to surveyed approach ends and fix shoulder edges. Optional roadside strips own their own faces. |
| JunctionGenerator | Surveyed cyclic socket perimeter, or paired outer and island rings | Triangulated surface with valid grade and no conflicting levels. Ring keeps the central island open. |
| BridgeGenerator | Bounded span, fixed approach geometry and a surveyed lower envelope | Single-span deck design with minimum vertical clearance and explicit depth budget. Bearings, piers and other structures require site designs. |
| RoadTerrainIntegrator and RoadCollisionValidator | Deck, terrain seam rails, protected geometry, path and collision faces | Edge equality, extent, width, slope, turn, coverage and clearance findings. Logical network membership remains a separate check. |
| RoadExporter | Validated corridor, existing material binding, manifest and copy provenance | Content-addressed package, streamed COL3 in a new IMG for a generated road, or text IPL for a qualified stock assembly. Restore the verified Phase 6 registration on rollback. |

## Implementation order

1. Verify one registration path on a disposable copy and survey live baseline. Define target copy identity, allowlisted relative paths, dependency graph and expected hashes. Resolve or block uncertain load order.
2. Emit minimal placement records in stable slot order and a diff. Reparse transforms, LOD and registration. Verify each package hash, lock and root. Dry-run the full transaction and recovery sequence.
3. After the verified dry-run, journal each change to the designated working copy. Traverse both seams in both directions, stream away and return, save/reload and inspect LOD/collision. Restore and repeat the baseline route.

## Corridor order and pilot

Prioritize links between developed cities, major highways, primary connectors to undeveloped cities, secondary intercity roads, urban arterials, residential and industrial streets, and service roads, in that order. Screen each site for actual geometry, alignment approval and clearance before applying the order.

Anne–Argal South reuses the surveyed 80.7-unit stretch. The published target records the local alignment as a candidate outside its accepted repairs. Installed FLA4 links do not supply physical lanes, widths or roadway class, so the pilot documents its two-lane, two-way design explicitly. No navigation files change. Bullworth retains its intentional isolation.

The pilot has no indexed water crossing or junction. Junction and bridge generation are exercised with synthetic fixtures. Author a separate corridor specification for complex tunnels, multi-level interchanges or a bridge with supports and water interaction. [Construction guide](../docs/ROAD_CONSTRUCTION.md)

**Hard constraints.** Original installation is immutable. An unqualified binary writer, missing registry information or unavailable runtime blocks a playable claim. A new mesh requiring a writer unsupported here remains preview-only.

**Tests and acceptance.** Test corrupt baseline, existing modified output, interrupted apply, repeated rollback and symlink escape. Accept only a verified staging report plus actual successful runtime route and byte-identical restored base for game-tested status.

**Risks and rollback.** Loader conflicts or silent slot reinterpretation can misplace objects. Keep backups and receipts outside the copy, refuse rollback over unexpected bytes and restore the last accepted package.

Independent review returned **REQUIRES CORRECTIONS**. [Combined review](../docs/PHASE_06_08_REVIEW.md) · [Developer remediation](PHASE_06_08_REMEDIATION.md)
