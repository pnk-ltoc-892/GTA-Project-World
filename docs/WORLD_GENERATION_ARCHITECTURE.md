# World reconstruction architecture

## Phase 9B integration

World Inspector's `world-generate` command accepts an approved plan, immutable road publication and independently fingerprinted regional surveys. The dependency graph orders road surfaces before dependent grading and places buildings only after their terrain and frontages qualify. The checkpoint database stores plan revisions, per-job evidence hashes and persistent model reservations. Export validates the combined geometry and writes a content-addressed overlay with dependency hashes, registrations and a baseline backup. Plans, evidence, state and stages stay local under `analysis/`. [Inputs and commands](WORLD_BUILD.md)

Use the Inspector as the front end and its SQLite index as the observation layer. Keep the new modules in the existing Python tool family. The following interfaces are proposed in-process functions. A component denotes an independently testable responsibility and can share a module with its caller.

```mermaid
flowchart LR
  Game[Installed files] --> Index[Existing v1 index]
  Index --> Evidence[Spatial queries and asset qualification]
  GIS[Future georeferenced input] --> Intent[Reviewed target features]
  Evidence --> Studio[World Inspector and Builder controls]
  Studio --> Intent
  Intent --> Overlay[Revisioned planning database]
  Evidence --> Plan[Region generation]
  Overlay --> Plan
  Plan --> Preview[Geometry and dependency preview]
  Preview --> Studio
  Preview --> Validate[Validation report]
  Validate --> Stage[Staged package]
  Stage --> Trial[Verify parent and install cumulative batch on disposable copy]
  Trial --> Review[Runtime evidence and rollback check]
  Review --> Overlay
```

## Component interfaces

Each producer receives an immutable context (snapshot, parent revision, region, halo, seed, policy and asset/profile versions). It returns a typed result with feature IDs, dependency digests, findings and proposed changes. Errors carry a stable code, source locator and affected extent. A blocking finding permits inspection of the failed preview and prevents publication or export.

| Component and interface | Dependencies and transformation | Failure handling and acceptance fixture |
| --- | --- | --- |
| WorldDataModel · select(bounds, layers, revision) | Existing RTree/SQLite plus overlay → observations, intent, locks, seams and stable keys | Reject stale snapshot/schema. Rectangular selection finds the bridge even when its origin is outside the selection. |
| AssetRegistry / AssetClassifier · qualify(binding, role) | v1 alternatives, material/TXD parents, mesh, LOD and COL → role-specific profile and local sockets | Quarantine ambiguous bindings or unknown contact faces. Duplicate-name fixture retains both candidates. |
| RoadNetworkReconstructor · reconstruct(anchors, evidence, intent) | Directed nav hints, physical road surfaces, protected endpoints and approved target → junctions, edges, level and unresolved breaks | Unconfirmed crossings remain separate. Test overpass versus at-grade T junction. |
| ElevationSolver · solve(graph, fixed_samples, constraints) | Surveyed ground, seam contacts, water, max grade/clearance and deck roles → station heights, crossfall, cut/fill envelope | Infeasible constraints identify the two anchors and residual. Fixed bridge endpoints remain fixed. |
| TerrainGenerator · terrain(domain, profiles, constraints) | Land/water polygons, exclusion holes, elevation solution → indexed terrain surface and seam samples | Reject inverted/degenerate triangles, water incursions and conflicting constraints. Neighbor builds share exact boundary vertices. |
| RoadGeometryGenerator · road_surface(edges, profiles, assets) | Solved stations and qualified assemblies → deck placements or proposed mesh, collision references, sockets and LOD | Reject gaps or invalid fit. Test curve, crown and junction contacts at both wheel tracks. |
| RoadTerrainIntegrator · join(terrain, decks, envelope) | Common elevation solution, structure mode and both surfaces → shoulders, approach seams and clearance findings | Preserve space under bridges and over tunnels. Reject exposed cracks, double surfaces and buried decks. |
| DistrictGenerator · districts(target_city, barriers, profiles) | Approved boundaries, water, primary roads, protected features → districts with land-use constraints | Flag disconnected or ownerless pieces for review. District union must cover the approved developable polygon within tolerance. |
| ParcelGenerator · subdivide(district, streets, exclusions) | Road faces, setbacks and access constraints → closed blocks, parcels and frontage links | Retain slivers as unbuildable. Every buildable parcel reaches an accessible street edge. |
| BuildingPlacementEngine · place(parcels, catalog, ground) | Street-facing sockets, exact support, envelope and local palette → building transforms and dependencies | Reject overhangs into exclusions, floating corners and unresolved LODs. Fixture includes a sloped corner parcel. |
| EnvironmentGenerator · decorate(free_area, palette, seed) | Remaining ground, water, utilities, clearance volumes → plants, lights and furniture with exclusion extents | Stop at density budget and report omitted instances. Chunk-order reversal preserves seam spacing. |
| NavigationGenerator · route(surfaces, anchors, mode) | Integrated physical surfaces, buildings, crossings and retained directed graph → support-linked vehicle/ped graph and tile deltas | Block unsupported links or ambiguous mode flags. Test two levels, one-way traffic and cross-sector return addresses. |
| PopulationGenerator · population(zones, routes, profiles) | Validated route reachability, existing regional ped/car groups and schedules → zone-to-profile assignments and spawn demand | Missing group, inaccessible spawn or pool overflow blocks activation. Test disabled mode and reload with original populations. |
| GTAExportPipeline · stage(revision, capabilities) | Validated features, qualified format adapters, ID reservations and base hashes → deterministic package and inventory | Unsupported writer emits a finding. Reparse staged files with independent known fixtures and compare intended relationships. |
| ValidationEngine · validate(result, baseline, policy) | Results from each producer plus constraints → measured findings, pass/block per scope | Unknown mandatory check blocks export. Test a deliberate visual seam with absent collision and a stale baseline. |
| PatchManager · apply_or_restore(package, working_copy, approval) | Approved manifest, expected hashes, saved originals and journal → applied/restored file set and receipt | Reject wrong root or unexpected bytes. Simulate process failure after first file and recover without overwriting external edits. |
| WorldBuilderStudio · preview(selection, parameters) | Extend WorldWindow selection, redraw, details and existing CLI queries → side-by-side layer toggles, configuration, findings and export controls | Cancel stale requests by revision/request ID. CLI and UI return identical IDs. Disable export when any required check blocks. |

## Dependency graph

```mermaid
flowchart TD
  E[World model and qualified assets] --> G[Reviewed road graph]
  G --> Z[Elevation and seam constraints]
  Z --> T[Terrain]
  Z --> R[Physical roads]
  T --> J[Road and terrain integration]
  R --> J
  J --> D[Districts and parcels]
  D --> B[Buildings]
  B --> F[Environment]
  J --> N[Navigation]
  F --> N
  N --> P[Population]
  P --> V[Validate selected outputs]
  J --> V
  V --> X[Export and patch management]
```

## Generation and regeneration

1. Select the polygon/chunks, required outputs and read halo. Expand the halo by the largest influence radius among selected algorithms, including clearance, frontage and earthworks. Record read-set features and seam versions. An insufficient halo is a blocking input error.
2. Resolve approved land and road intent, locks, user overrides, candidate assets and endpoints. Pins take precedence over generated proposals. Freeze the graph, structures, crest heights and edge samples before either surface generator runs.
3. Differentiate seeds with SHA-256 over canonical UTF-8 fields (world seed, algorithm version, stable feature key and stage). Use stable sort/tie breaks, named algorithm versions and deterministic quantization in output. Keep each feature's seed independent of batch order.
4. Build terrain and roads against the same frozen profile. Integration may shape only the agreed envelope. If infeasible, report the conflicting constraints and request a new upstream revision. Downstream generators never silently move anchors. Place buildings and decorations before computing final clear navigation.
5. Compare dependency digests and regenerate only affected owners. A shared seam change invalidates both consumers. Publish their coordinated revisions together or retain the old seam. Carry manually approved overrides by stable key and flag conflicts. A failed or concurrent run leaves the accepted revision active.
6. Show observed, intended and proposed layers, seam residuals, conflicting locks, costs and package diff in the Inspector. Validate required relationships and budgets for the selected feature set. A road-only trial can omit city/population generation if its scope and baseline dependencies are recorded.
7. Stage qualified formats and verify the package digest, installed parent and resolved disposable target. Under the owner's standing authorization, apply the reversible batch, run the recorded tests and verify restoration by hash in the rollback rehearsal. Store the decision and receipts, then advance the next ready job. [Permanent modification rules](../AGENTS.MD#modification-rules)

## Phase 6 implementation evidence

The Anne–Argal trial measures separate physical seam coordinates from DFF and COL triangles. Its navigation proposal supplies a corridor direction and initial sampling path. The two source decks supply the final lateral seam geometry. One shared station grid drives both the terrain shoulders and the road, and the placement step uses the generated shoulder for contact. The static exporter writes additive registration, a new IMG containing the models and collision, and loose definitions. A content-addressed manifest binds the baseline, expected checksums and recovery inputs. The approved copy verified file activation, gameplay at the prototype stretch and restoration. Wider streaming, save/reload and performance remain follow-on validation. [Working-copy trial](ANNE_ARGAL_TRIAL.md)

The Phase 7 pilot splits the fill into two independent chunk builds over a four-state land mask. The surveyed deck remains an input to both chunk builds, and the pinned cross section and shared normal samples eliminate boundary divergence. The staged payload adds an IMG and swaps the active scene registration to preserve the existing deck and lamp while activating the new fill. [Terrain guide](TERRAIN_GENERATION.md)

The Phase 8 pilot builds a replacement deck with the same surveyed approaches and shoulder rails. Rigid stock candidates must match render and collision over their full assigned span. The procedural fallback preserves both lateral rails and tapers its crown at the approaches. Export on the exact Phase 6 baseline uses the existing package transaction and streamed IMG collision. The staged Phase 7 terrain provides an additional seam check. [Road construction guide](ROAD_CONSTRUCTION.md)

The Phase 9 calibration imports street edges through the existing Phase 8 cross-section generator. It extracts closed at-grade faces, clips out reservations and divides the remaining polygons into fronted parcels. Stock building placements use the measured asset palette, DFF and COL foundation evidence, and a source-bound lock. Keep the calibration export separate from surveyed city geometry until an in-world footprint and access are approved. [City generation guide](URBAN_GENERATION.md)
