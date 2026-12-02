# Project Eagle reconstruction master plan

Phase 3 established the reconstruction architecture. Phase 4 adds searchable asset intelligence. Widen the scope to a single physical repair in a disposable working copy only after its supporting surfaces, asset bindings and packaging path have been demonstrated. Expand coverage region by region after that trial.

## What the baseline can answer

| Input or implementation | Verified capability | Consequence for design |
| --- | --- | --- |
| Phase 1 JSON and CSV, produced by `audit_game_inventory.py` | Snapshot lists 2,084 loose files and 70 IMG directories. CSV separates 1,639 relevant loose files from 94,175 member occurrences. | Keep container, slot, and manifest order. Backups and alternative manifests are present in the inventory. |
| Schema v1 SQLite index, built by `pe_world_index.py` | Metadata records 92,000 eligible asset occurrences, 63,178 IDE rows, 145,984 placements, 56,024 mesh records, 41,557 colliders, 1,711 zones and 2,025 water polygons. | Query the existing index for spatial candidates. The builder replaces its output on rebuild. Keep authored plans in a separate database. |
| `pe_world_formats.py` and `pe_world_radar.py` | Bounded VER2, text/binary INST, IDE, ZON, selected RenderWare geometry, COL record bounds, FLA4 addresses/links and DXT1 radar sampling. | Reuse transforms and diagnostics. Add face/material readers only for qualified fixtures. Specialized radar decoding does not establish general TXD writer support. |
| `node_link`, `road`, `coverage`, `region_summary` | 597,134 directed links, 150,370 deduplicated vehicle segments, exterior density and review heuristics. | Query directed links for routing. Screen hulls, bounds and density for candidates. Sample exact surfaces before inferring absence. |
| `pe_world_view.WorldWindow` and `world_inspector.py` | Tk map, picking, layer redraw, landmark fixtures, validation and CLI. | Share one corridor query between the CLI and viewer. Extend layer controls, selection and details in place. |
| Export and runtime | The Inspector outputs an analysis index and JSON query results. Bundled IMG authoring utilities exist. No project-tested round trip for generated DFF/COL/FLA4, gameplay registration or working-copy patch lifecycle was found. | Start with existing model IDs and a minimal staged text placement. Qualify each additional output format separately. |

Direct queries on the baseline found 4,761 placements flagged for ambiguous binding and two unresolved LOD scopes. Of 566 diagnostics, 401 report a RenderWare chunk exceeding its parent and 155 report an unknown or truncated COL record. These observations limit any claim that an apparently empty area lacks geometry. The reported missing roads and land are investigation targets. Each candidate needs a source-backed classification. [Inspector](docs/WORLD_INSPECTOR.md) · [Formats](docs/FILE_FORMATS.md) · [Load pipeline](docs/MAP_LOADING_PIPELINE.md)

## Delivery sequence

1. **Phases 4–5** build the asset catalogue and the logical road overlay, compare candidate routes with sampled surfaces, and review a target revision.
2. **Phases 6–8** prove a small integrated road, terrain and placement patch on a working copy, then harden chunk seams and runtime qualification.
3. **Phases 9–12** add district, parcel, building, environment, navigation and population planning with separate evidence and runtime gates.
4. **Phases 13–14** validate a connected region and exercise the same pipeline with georeferenced inputs. Region approval requires evidence from the actual route, including streaming transitions.

Use the [phase backlog](plans/IMPLEMENTATION_BACKLOG.md) for dependencies, [architecture](docs/WORLD_GENERATION_ARCHITECTURE.md) for interfaces, [schema](docs/WORLD_DATA_SCHEMA.md) for ownership and [decisions](docs/DECISIONS.md) for deferred choices.

## Critical path and first handoff

The greatest risks are mistaking bounds for supporting surfaces, resolving duplicate assets or streamed LODs incorrectly, and assuming FLA4/PECore routing or streaming budgets from configuration. These respectively block gap classification, export, and live traffic or scale-up. [Engine experiments](docs/ENGINE_CONSTRAINTS.md)

The smallest end-to-end **analysis** prototype follows the Liberty City bridge from its authored IPL slot through asset binding, protection, selection and a deterministic preview in the existing Inspector. The smallest **playable** prototype connects two surveyed endpoints with one qualified existing road assembly, measures contact across both seams and tests the route after reload and rollback. The bridge is a preservation control. Select a repair site separately after surveying candidates.

Phase 4 delivers the [asset library](docs/ASSET_LIBRARY.md). Phase 5 delivers the [published logical road target and editor](docs/LOGICAL_ROAD_NETWORK.md), including Bullworth's intentional isolation. Phase 6 validated the reversible Anne–Argal South prototype in gameplay on the approved disposable copy. Broader route, save/reload and performance checks remain part of later validation. [Working-copy trial](docs/ANNE_ARGAL_TRIAL.md)

Phase 7 has a staged two-chunk terrain pilot at Anne–Argal South. A separate working-copy trial covers the new terrain package. [Terrain specification](plans/PHASE_07.md)

Phase 8 has a staged physical deck at Anne–Argal South and preview fixtures for other road infrastructure. Working-copy validation covers the regenerated road and its interfaces. [Road construction specification](plans/PHASE_08.md)

Phase 9 has an offline urban calibration block with accessible parcels, stock building placement and a read-only Cottonmouth survey. Select and approve an in-world frontage before staging game registration. [City generation specification](plans/PHASE_09.md)
