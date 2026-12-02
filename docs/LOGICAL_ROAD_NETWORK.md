# Logical road reconstruction

Phase 5 builds a read-only source model and a local planning database. Open **Road reconstruction** in World Inspector to compare layers, focus candidate links, adjust map intent, review connections and inspect connectivity. The existing game and schema 1 index provide observations. The derived road model and review history live in `analysis/world_builder.sqlite`.

## What the installation establishes

| Source | Coverage and reliability |
| --- | --- |
| DFF and IPL | The manifest-selected exterior, non-LOD road/bridge inventory supplies 5,906 classified render hulls. Hulls are bounding proxies. Of the placed corridors with measured sockets and suitable bindings, 180 pass the center and two wheel-trace checks against actual render triangles. Neither hulls nor socket samples establish all drivable surfaces. |
| COL | 57 of those corridors also pass contact sampling against their matched COL2/COL3 triangle records. The read-only decoder checks record and face extents, index ranges and record name. It uses the non-shadow mesh and 1/128-unit compressed coordinates. These are geometric contact checks, with runtime collision behavior still pending. [COL stream implementation reference](https://github.com/Parik27/DragonFF/blob/master/gtaLib/col.py) |
| FLA4 vehicles | 147,175 authored nodes and 302,940 raw same-mode adjacency records. The logical graph contains 300,739 unique directed non-self links, including 5,952 cross-tile links. It records 2,118 duplicate rows and 83 self links in the source. Node IDs preserve tile and slot even where coordinates place a node in another cell. Directions are authored adjacency and need separate lane and turn semantics before gameplay work. |
| Pedestrians | The separate FLA4 mode has 141,434 nodes and 294,194 raw same-mode links. The installed index has zero mixed-mode links. Use the pedestrian graph when surveying crossings and sidewalks. Vehicle reachability uses vehicle-mode addresses. |
| PECore GPS | The recognized PEGG header at the configured path reports 147,175 nodes and 253,962 edges, matching the recorded GPS startup log. Record layout, geographic coverage and equivalence to vehicle routing remain unverified. GPS stays a separate evidence source. |
| Radar | Existing calibration uses a 96×96 grid, 500 game units per tile and 256 pixels per native tile. Positive X goes right, positive Y goes up. Compute pixel centers with a half-pixel offset. Global orientation and landmarks come from the existing validated Inspector grid. The Liberty City trial at 14700,7850–15200,8350 extracted 14 lines at 1.953125 game units per pixel. Thirteen have nearby indexed evidence and one is a review lead with only imagery in this local screen. |
| Other path and map records | Five manifest-registered `paths*.ipl` resources appear in the index. Their legacy `path` sections include out-of-frame coordinates and need format and active-loader confirmation. ProperRadar’s menu layer and radar-derived junctions have separate runtime semantics. Keep these leads distinct from the calibrated archive and FLA4 topology. |

The render sampler checks at most two game units between stations and uses a 0.45-unit height tolerance. A qualified sample measures a particular placed model at defined stations. It cannot exclude holes between samples or changes introduced by runtime precedence. [Existing World Inspector evidence](WORLD_INSPECTOR.md) · [Road asset metadata](ASSET_LIBRARY.md) · [Map loading](MAP_LOADING_PIPELINE.md)

## Layers, proposals and approvals

- **Physical** contains sampled DFF centerlines with model and IPL provenance. **Collision** records the matching COL contact sample, and **Render footprints** lets reviewers see the wider proxy coverage. Physical model lines keep distinct anchors unless a connecting relationship is explicitly evidenced.
- **Navigation** uses directed authored FLA4 links. **Intended** stores bounded raster traces and explicitly reviewed map lines with unknown Z supported. **Proposed** stores candidate links between authored navigation anchors. **Target** combines the retained vehicle links with explicitly accepted repairs. Export assigns stable node keys, directed edges, XYZ centerlines and available width, class and evidence.
- The missing-roads report lists 43,788 vehicle segments whose midpoints lack a close classified road hull, 123 sampled render corridors with contact unverified, and 19 without a close same-level vehicle segment at the center. Treat them as coverage findings. The endpoint report includes 1,123 degree-one anchors, including legitimate endings. Components have separate IDs and unclassified components stay visible.
- Candidate search uses 180-unit spatial bins, an 8–180 unit endpoint distance screen, outward tangent mismatch up to 35 degrees and a provisional 12% grade screen. Deterministic cubic proposals preserve the two authored anchor coordinates. Ranking considers distance, angle, grade difference, component change, water, crossing complexity and saved intended alignment. Near sampled collision-supported lines supply width observations. Existing render footprint hits flag possible development impacts. A survey is still needed for footprint clearance and any bridge or approach design.
- Raster extraction clips a native window, compares on-center and 20-unit offset colors, and requests an explicit RGB choice if discrimination is weak. It uses thresholding, one-pixel break closure, Zhang–Suen thinning, connectivity-preserving chain tracing and collinear simplification. It retains pixel branch points and null Z. Spline fitting belongs to candidate adjustment because smoothing across image junctions can change topology. Save uncertain traces for overlay and use **Edit intent** to record a correction while retaining its source.

Reviews store a note and append a revision. Acceptance requires an explicit direction, hierarchy class and width. Topology validation checks intersections and overlaps against the retained graph and other accepted repairs. A nearby or crossing route does not silently become a junction. The three-unit crossing test uses preview elevations, so later surface and terrain design must recheck level and clearance. [Provisional hierarchy](../config/road_hierarchy.json)

## Use

Run from the workspace with the same Python used for World Inspector.

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/world_inspector.py roads-build
& $python -B tools/world_inspector.py view
& $python -B tools/world_inspector.py roads-candidates --limit 20
& $python -B tools/world_inspector.py roads-report --layer missing --bounds 14700 7850 15200 8350
& $python -B tools/world_inspector.py roads-raster --bounds 14700 7850 15200 8350 --save
& $python -B tools/world_inspector.py roads-validate
```

At the editor, toggle layers, choose hierarchy or confidence colors, or enter a component ID from the connectivity report. Pick a candidate to map its trace. The editor can add a line between authored FLA4 IDs, adjust intermediate XYZ vertices, review the direction and class, and accept or reject. A pending review can restore a proposal for reconsideration. References to the same anchor retain the exact XYZ and FLA4 address.

The published target reaches selected anchors in both directions in 22 of 23 authored map-region groups. Bullworth, region 14, is intentionally isolated by the project owner's decision. The source survey found no vehicle anchor inside BLW01 or within its 500-unit expanded XY bounds. The target records 110 weak components and exposes their IDs and selected-region membership. The editor and `roads-publish` require explicit intentional-isolation reasons for any unresolved selected region. A published export uses an immutable publication digest and preserves its accepted decisions across later reviews.

Each accepted repair exports anchor elevations, an XY width envelope, provisional grade and radius constraints, water intersections and tie-in requirements. Intermediate Z is a preview. The terrain and road solver must decide the final profile together. Source and policy fingerprints scope the observations. Rebuilds are transactional and newer source snapshots archive authored features and decisions for re-review. `roads-build --dry-run` builds the report in memory. Restore a verified local database backup to roll back the planning workspace.

## Installed outputs

Generated files live under `analysis/` and remain local.

- `world_builder.sqlite` holds the evidence catalogue, candidate connections and review journal.
- `road_target_draft.json` is the canonical machine-readable draft with directed centerlines.
- [Published logical target](../analysis/road_target_7d5336284688fc1e14f0f03f769dde0f5969858fd7b7566ee8b016206ff43aaa.json) records Bullworth's isolation and includes zero accepted repairs. Publication `7d5336284688fc1e14f0f03f769dde0f5969858fd7b7566ee8b016206ff43aaa`, export SHA-256 `60a1dfa5ca608b5172f6c3d2179e2751e5daf70fde490c767aed9fb6628f103e`.
- `road_connectivity_draft.json`, `road_gap_report.json` and `road_missing_physical_report.json` provide connectivity, ranked candidates and coverage findings.
- `road_evidence_report.json` and `road_radar_sample.json` capture source coverage and the installed imagery trial.
