# Project Eagle World Inspector

The inspector builds a local SQLite index directly from the installed `game/` tree. It uses the audited single-player `default.dat` and `gta.dat` manifests. Geometry, collision, zones and vehicle paths can all be viewed independently of the radar.

## Run locally

Use Python 3.12 or later with SQLite RTree and Tk 8.6. The build, validation and test commands use the standard library. The viewer uses Tkinter. Run the following from the workspace in PowerShell. On this machine, use the explicit interpreter below. On a machine where Python is already on PATH, use `python` in its place.

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/world_inspector.py view
```

The completed database is [project_eagle_world.sqlite](../analysis/project_eagle_world.sqlite). To regenerate it after changing the input snapshot, close the viewer first, then run:

```powershell
& $python -B tools/world_inspector.py build
& $python -B tools/world_inspector.py validate
& $python -B -m unittest discover -s tests -v
& $python -B tools/world_inspector.py view --smoke
```

The standard database is about 334 MB. A rebuild needs enough additional space for a second copy. The builder checks input paths, sizes and modification times before and after indexing. It publishes the new database only after the SQLite integrity check succeeds. It opens game data for reading. The viewer opens SQLite read-only. `--workspace PATH` selects a checkout containing `game/`, and `--database PATH` lets the build choose another `.sqlite` filename directly under that workspace's `analysis/` directory.

## Explore and query

The **Asset library** button opens model search, category filters, local footprint previews, existing placement highlighting, dependency details, review corrections, and authored-zone statistics. Build its local catalogue with `world_inspector.py assets-build`. [Asset library guide](ASSET_LIBRARY.md)

**Road reconstruction** opens the road evidence layers and connection editor. Build the local road database with `world_inspector.py roads-build`. [Logical road guide](LOGICAL_ROAD_NETWORK.md)

**Phase 6 prototype** focuses the approved Anne–Argal South site. Toggle observed and staged layers, read static validation, or stage the reproducible package from the preview. [Prototype guide](ANNE_ARGAL_TRIAL.md)

**Terrain** opens the Anne–Argal terrain pilot. Select a chunk, profile and seed, compare elevation and slope, inspect a cross section, and stage the validated package. [Terrain guide](TERRAIN_GENERATION.md)

**Road construction** opens the physical road pilot with modular asset screening, a procedural deck preview, elevation and collision results, junction and bridge examples, and staged export. [Road construction guide](ROAD_CONSTRUCTION.md)

**City generation** opens the authored city survey and the urban calibration. Compare block, parcel and building previews, choose district settings, inspect asset fit, lock parcels and stage a GTA placement preview. [City generation guide](URBAN_GENERATION.md)

Drag to pan and scroll to zoom around the pointer. Choose a city or region from the selector. Click a placement or its footprint, or search for a model name or ID. **Liberty bridge** opens a validated example with its model, LOD and collision. The map switches from density grids to individual objects as you zoom in. The road layer draws FLA4 vehicle links and thins them at wide zooms. Turn on **Terrain coverage**, **Collision coverage**, **Neighborhood bounds**, or **Unmatched collision** when investigating a local area. **Regions for review** highlights a rule-based lead, and clicking the zone shows the trigger.

```powershell
& $python -B tools/world_inspector.py object 99713
& $python -B tools/world_inspector.py regions
```

The standard placement ID for the current bridge fixture is `99713`. Use `validate` to find the bridge placement ID in later snapshots. SQLite clients can query the database directly.

| Tables | Contents |
| --- | --- |
| `manifest`, `asset`, `diagnostic` | Ordered references, exact loose paths or archive member/byte extents, and parse findings |
| `ide`, `txd_parent`, `model_binding` | Definitions, texture parents, selected matches and alternative asset IDs |
| `placement`, `placement_spatial` | Source slots, authored names, XYZ, raw IPL quaternions, interior and flags, LOD references, classification, world bounds and footprints |
| `mesh`, `collider` | DFF model-space geometry bounds and hulls, COL record names and bounds, and embedded collision provenance |
| `zone`, `region_summary`, `water` | Authored volumes with original records, exterior coverage metrics, review reasons, processed water polygons |
| `node`, `node_link`, `road`, `road_spatial` | FLA4 addresses, directed links, and deduplicated vehicle segments |
| `coverage` | 250-, 1,000- and 4,000-unit grids. Density counts exterior non-LOD origins. Terrain and collider counts count intersected 250-unit bounding cells and are summed at coarser scales |
| `radar_tile`, `radar_raster`, `meta` | Numeric tile index and source, deduplicated DXT1 payloads, grid calibration and build totals |

```sql
SELECT p.id, i.name, p.x, p.y, p.z, p.mesh_bounds, p.col_bounds, p.issues
FROM placement p JOIN model_binding b ON p.binding_id=b.id
LEFT JOIN ide i ON i.id=b.ide_id
WHERE p.interior=0 AND p.is_lod=0 AND (p.issues & 7) != 0;
```

Issue bits are `1` missing IDE, `2` missing DFF, `4` missing direct TXD, `8` no matched COL, `16` authored name disagreement, and `32` multiple asset/definition candidates. Only the first three mark **Missing core assets**. A missing collision association can be expected for visual-only or LOD objects. DFF and TXD matches use basename, source-directory affinity and manifest order. External COLs match individual record names. The database keeps alternative candidate IDs. This binding policy describes lookup evidence for inspection. Runtime precedence and per-material texture binding require separate confirmation.

## Radar calibration and landmark checks

The installed FLA INI gives a 48,000-unit radar span, and the installed archive contains all 9,216 numbered tiles. With `W=48000`, `D=500`, and `N=96`, calculate `c=(X+W/2)/D` and `r=(W/2−Y)/D`. The tile number is `floor(r)×N+floor(c)`. The fractional parts of `c` and `r` are the tile U and V from its upper-left corner. The inverse uses the same origin and scale. Absolute X grows east and Y grows north in the viewer. The archived raster backs this layer. [Radar coordinate reference](https://github.com/gta-reversed/gta-reversed/blob/master/source/game_sa/Radar.cpp)

The build samples 5,075 installed vehicle path nodes and compares eight axis permutations and reflections against the archived raster. The selected mapping places 5,064 samples on non-ocean colors, ahead of 4,881 for the nearest reflected alternative. Tile 0 supplies the ocean color reference. This is a map-scale alignment check. Individual pixels can differ from physical geometry where the radar artwork generalizes or omits features.

- **Liberty City bridge** · `game/S&S/maps/lc/comn.ipl:46` · `arc_bridge` · (14790.226563, 7977.443848, 10.922). The index checks `LC01`, LOD ID 21629, DFF, TXD, collision and bounds. Its radar tile is 3149.
- **Vice City airport control tower** · `game/S&S/Cdimages/vice/GAME_BINVC.img::airport_stream0.ipl` slot 1 · `ap_tower` · (13404.8213, −8403.3643, 7.4871). The index checks its binary source, `VC01` and decoded geometry. Its radar tile is 6218.
- **FLA4 paths** · 288,609 nodes and 597,134 directed links match the audit. The validator checks for dangling source or destination addresses. These are authored game-data checks. No live gameplay check was run.

## Parser choice and limits

SATK GTA was evaluated for its bounded low-level formats, and INU Core GTA for its independent IPL, IMG, IDE and RenderWare readers. Their documented general readers overlap with this installation. Their higher-level profiles do not establish Project Eagle's manifest, custom IPL/IDE, or FLA4 behavior. The inspector reuses the audited manifest resolution and IMG record structure and keeps its own bounded placement, collision, geometry and FLA4 readers for the needed subset. DragonFF's source provides an independent reference for RenderWare and COL layouts. No external parser is installed or required. [SATK format coverage](https://github.com/qxlies/satk-gta/blob/main/docs/en/formats.md) [INU Core GTA](https://github.com/INU-ez/INU_Core_GTA) [DragonFF RenderWare](https://github.com/Parik27/DragonFF/blob/master/gtaLib/dff.py) [DragonFF COL](https://github.com/Parik27/DragonFF/blob/master/gtaLib/col.py) [Fastman92 navigation loader](https://github.com/fastman92/fastman92_limit_adjuster/blob/master/fastman92%20limit%20adjuster/fastman92%20limit%20adjuster/Source%20files/Modules/MapLimits.cpp#L6045-L6199)

- The IPL readers index `INST` records. Parking generators, custom scripting sections and procedurally spawned objects are outside the placement schema. Binary LOD ownership is inferred only when a unique matching text parent exists. Unresolved links retain the original slot.
- Yaw-only geometry uses transformed convex outlines from DFF vertices. Pitched placements use the projection of the transformed model bounding box. Collision coverage uses the transformed COL bounding boxes. These footprints can overstate exact triangle coverage, especially around concave structures or elevated roads. Unsupported DFF and COL records are logged. IPL rotation decoding follows the engine's clockwise yaw convention. [Object loader source](https://github.com/gta-reversed/gta-reversed/blob/master/source/game_sa/FileLoader.cpp)
- Object categories are name-based rules. Region boundaries come from installed ZON volumes and can overlap. The inspector preserves authored codes, normalizes valid reversed corners and records malformed rows. The malformed `CC04` row remains in diagnostics.
- Review signals include at least three placeholder-named objects in a region with five or more placements, core-reference gaps in at least a quarter of a region's eight or more objects, or a large region with one to eight exterior placements. Sparse regions can be intentionally empty. Review leads do not classify city completion or establish driveability.
- A few placement coordinates lie well outside the radar grid. They remain in SQLite and can be inspected by search. Multiplayer overlays, PECore runtime spawns, menu-specific ProperRadar textures and save-state effects are outside this static view.

