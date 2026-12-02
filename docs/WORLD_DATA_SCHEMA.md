# Canonical world model

## Storage boundary

Keep `analysis/project_eagle_world.sqlite` at schema v1 for the first milestone. Use its existing tables through `open_index`. Store persistent plans and review decisions in `analysis/world_builder.sqlite`. The first implementation can open two connections and join explicit keys in Python. Only the overlay connection accepts writes. Never pass the overlay path as the Inspector build destination. Back up the overlay before a schema migration. Apply migrations in version order in one transaction and reject newer unknown versions.

## Coordinates, shapes and keys

Use local XYZ in game units, +X east, +Y north, +Z up in the Inspector frame. Preserve signed coordinates outside the nominal grid, original interior/flags and authored quaternion. Use the existing instance rotation and transform functions exactly once. Keep world-space and asset-local geometries tagged. Latitude/longitude, radar pixels, tile indices and game units each need an explicit transform. For future GIS imports store source CRS WKT2, axis order, vertical datum, units, projected-to-game transform, control points, residuals and license. Unknown scale or vertical reference blocks export. [PROJ coordinate reference guidance](https://proj.org/en/stable/faq.html)

Represent XY points, ordered XYZ polylines, oriented polygon rings with holes, and indexed XYZ triangle surfaces explicitly. For polygons close rings, use counterclockwise exteriors and clockwise holes, and reject self-intersections. Keep stacked surfaces and interiors distinct. Index XY bounds with SQLite RTree and integer surrogate keys. Refine broad-phase hits with exact rings/triangles, vertical bounds and interior. Keep exact coordinates in ordinary tables. [SQLite RTree](https://www.sqlite.org/rtree.html)

For the prototype, anchor 250-unit authoring chunks at (0,0). Assign ownership with floor(x/250), floor(y/250) and half-open intervals. Negative coordinates use mathematical floor. This reuses the finest coverage spacing. It is independent of the engine path, radar and streaming grids. Cross-chunk lines and polygons retain one ID and multiple spatial memberships. Assign a generated feature to its stable seed anchor's chunk. For shared seams use the ordered pair of adjacent chunk keys plus layer, level and sample parameter.

A source key is a serialized tuple of normalized workspace-relative path (casefolded, forward slashes), member directory index and original member name if archived, record kind and authored slot or byte offset. Keep authored spelling and line separately for display. The loose bridge key uses `game/s&s/maps/lc/comn.ipl`, no member, `inst`, slot 44. Model ID 21556 identifies the model, while placement row 99713 is local to this index. FLA4 nodes keep authored (tile, slot). Never derive tile ownership from XY. Hash canonical tuple bytes with SHA-256, retain the tuple and reject collisions.

## Proposed logical tables

Introduce rows when a phase first needs them. All entity references below resolve within a project and revision. Enable foreign keys on the overlay connection. Use indexed lookups on source key, owner, parent and dependency.

| Relation and key | Payload and relationships |
| --- | --- |
| snapshot(snapshot_id), source_ref(snapshot_id,key) | Snapshot digest of index bytes, size and schema, plus observed input manifest/asset digests when verified. Source locator, source record digest, original spelling and snapshot-local row ID. UNIQUE(snapshot_id,locator). A different digest requires re-resolution before reuse. |
| revision(rev), run(run_id) | Parent revision, snapshot, generator/version, region, integer seed, canonical parameter and input digests, status, output digest. Publish one validated revision atomically with expected-parent check. |
| feature(rev,id), shape(rev,id,part), feature_extent | Layer (observed, intended, proposed), kind, owner, level/interior, evidence and approval status. Shape stores versioned JSON for small rings/lines, or a digest and bounded local mesh reference for large triangle arrays. One spatial row per part, with FK to feature. |
| evidence(eid), feature_evidence(rev,id,eid) | Source or survey key, method, tested footprint, coverage, measured values, units, reason, confidence and reviewer. Generated features cite inputs, run and rule version. Keep contradictory observations. |
| boundary(feature_id,role,parent), surface(feature_id,role) | Landmass, coast, inland water, city, district and protected polygons; terrain, road deck, water and collision surfaces carry separate representations, Z range, LOD and source/mesh identity. Material and collision surface types stay independent. |
| junction(id), road_edge(id,from_id,to_id), profile_sample(edge_id,station) | XYZ anchors, level, road class, inferred width/direction with origin, controlled endpoint sockets, grade/crossfall and structure class. Edge shape is the centerline. Store uncertain connectivity as a candidate relation. |
| block(id,district), parcel(id,block), frontage(parcel,edge) | Polygons and holes, access frontage, permitted uses, setbacks, buildable area. Feature IDs bind geometries, exclusions and provenance. |
| asset_profile(asset_key), socket(asset_key,ordinal), asset_dep(asset_key,role,target) | Link v1 model bindings to qualified roles, mesh, material/TXD parents, COL faces, LOD, fit envelopes, local anchors, orientation and alternatives. |
| instance(id,asset_key), dependency(id,role,target) | Existing instances reference their source placement. Generated instances have transform, interior, owner, asset, LOD group and dependency keys. Export IDs and IPL slots are allocated separately. |
| nav_node(id,mode), nav_edge(id,from_id,to_id), nav_support(edge,surface) | Separate vehicle/pedestrian directed graphs, level and clearance, with optional source address. Preserve link flags as opaque bits until qualified. GPS has its own namespace. |
| profile(id,kind), area_profile(area,id) | Population group/time band and environmental palette, density, water/grade tolerances. Retain original zone and table references, inheritance and selection decisions. |
| protection(id,feature_or_shape), override(id,feature_or_shape), seam(key,rev) | Lock scope in XYZ/interior, reason, reviewer, base digest, dependent assets, approved replacements and explicit limits. Seams carry anchors, samples, owner and consumed revision. |
| finding(id,run), package(id), package_file(package,path) | Code, severity, subject and evidence for each finding. Package binds validation and approval to a digest, expected base hashes, staged paths, after hashes and rollback material. |

For compactness the table lists omit repeated revision keys. Version all authored features, child rows, shapes, dependencies, overrides and locks with their owning revision. Enforce one active revision pointer per region. Resolve an existing observation through its source key at the revision's snapshot. Approval of intent creates a decision record and never rewrites an observed feature.

Snapshot change handling is conservative. A lookup by locator with matching record and dependency digests may carry approval forward after revalidation. Changed, missing or multiply matched records create review conflicts. Retain the old revision and locks until resolved. A byte-different rebuilt SQLite file is a new snapshot even when equivalent stable keys resolve successfully.
