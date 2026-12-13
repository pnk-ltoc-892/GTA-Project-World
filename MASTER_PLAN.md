# Project Eagle reconstruction master plan

## Full-world delivery goal

The existing hypothetical world map is the geographical and visual blueprint for construction. Review installed and new terrain, roads, bridges, rail and cities against its intended landforms and the materials, elevations and construction patterns of neighboring developed areas. Regional visual consistency and in-game transitions are part of release acceptance. [Construction policy](docs/PROCEDURAL_CONSTRUCTION_POLICY.md)

Deliver the complete intended map as one cumulative playable build on the designated disposable game. Keep all required terrain, roads and world logic in scope, including vehicle routing, pedestrian access, traffic, population and streaming across regional boundaries. Resume the production queue under the owner's standing authorization. Preserve developed cities and Bullworth's intentional isolation. [Permanent instructions](AGENTS.MD) · [Construction sequence](plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md)

## Phase 9C · Cumulative construction in progress

RDREG03 has an installed eastern stock connection, western approach segment and four-arm junction. The dry-interior terrain export also covers qualified cells in other regions. Follow the active installation receipt and progress log to distinguish installed construction, staged batches and outstanding world-logic checks. [Full-world sequence](plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md) · [Current checkpoint](PROGRESS.md)

## Phase 9B · Regional generation and batch staging partially complete

The regional engine now accepts reviewed terrain, road and district inputs through a checkpointed World Inspector command. It can compile the published graph, generate several regions in one run and stage a checksummed static overlay. Full-scope execution depends on an approved coverage ledger, release validation against that scope and measured runtime limits. Integrated gameplay and rollback remain pending. [World build workflow](docs/WORLD_BUILD.md) · [Completion review and remediation](docs/PHASE_09A_09B_COMPLETION_REVIEW.md)

## Phase 9A · Full-world construction status

The world inventory and logical graph span the map. Terrain, road and urban generation have reusable algorithms and site-specific production entry points. Prototype delivery includes one integrated 80.71-unit corridor at Anne–Argal South and one stock building at CM03. The owner confirmed gameplay at both locations. Full-world construction, deployment and gameplay validation remain outstanding. The next objective is a complete world inventory and deficit ledger, followed by regional generation contracts and an integrated bulk build. [Readiness audit](docs/FULL_WORLD_READINESS_AUDIT.md) · [Coverage baseline](docs/WORLD_COVERAGE_BASELINE.md) · [Full-map execution specification](plans/FULL_MAP_EXECUTION_SPECIFICATION.md)

Phase 3 established the reconstruction architecture. Phase 4 added searchable asset intelligence. Phases 6–9 qualified the initial physical repairs. Use those sites as regression controls and advance cumulative construction across the full world.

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
4. **Phase 13** repeats regional acceptance across the entire intended map. Test cross-region connections with adjacent regions active, and reconcile every outstanding terrain, road and world-logic job against the installed build. **Phase 14** exercises the reusable engine with georeferenced inputs as a separate objective.

Use the [phase backlog](plans/IMPLEMENTATION_BACKLOG.md) for dependencies, [architecture](docs/WORLD_GENERATION_ARCHITECTURE.md) for interfaces, [schema](docs/WORLD_DATA_SCHEMA.md) for ownership and [decisions](docs/DECISIONS.md) for deferred choices.

## Critical path and first handoff

The greatest risks are mistaking bounds for supporting surfaces, resolving duplicate assets or streamed LODs incorrectly, and assuming FLA4/PECore routing or streaming budgets from configuration. These respectively block gap classification, export, and live traffic or scale-up. [Engine experiments](docs/ENGINE_CONSTRAINTS.md)

The smallest end-to-end **analysis** prototype follows the Liberty City bridge from its authored IPL slot through asset binding, protection, selection and a deterministic preview in the existing Inspector. The smallest **playable** prototype connects two surveyed endpoints with one qualified existing road assembly, measures contact across both seams and tests the route after reload and rollback. The bridge is a preservation control. Select a repair site separately after surveying candidates.

Phase 4 delivers the [asset library](docs/ASSET_LIBRARY.md). Phase 5 delivers the [published logical road target and editor](docs/LOGICAL_ROAD_NETWORK.md), including Bullworth's intentional isolation. Phase 6 validated the reversible Anne–Argal South prototype in gameplay on the approved disposable copy. Broader route, save/reload and performance checks remain part of later validation. [Working-copy trial](docs/ANNE_ARGAL_TRIAL.md)

Phase 7 has a two-chunk terrain pilot at Anne–Argal South. The owner confirmed the site worked in game with the Phase 8 deck installed. Broader shoreline validation remains open. [Terrain specification](plans/PHASE_07.md) · [Gameplay evidence](TEST_RESULTS.md#phase-79-gameplay-confirmation--2026-12-02)

Phase 8 has a physical deck at Anne–Argal South and preview fixtures for other road infrastructure. The owner confirmed the combined road and terrain site worked in game. Detailed runtime checks and installed-package rollback remain open. [Road construction specification](plans/PHASE_08.md)

Phase 9 has an offline urban calibration block and a one-building field trial in Cottonmouth CM03 with a positive gameplay report. Multi-block generation and district-wide acceptance remain open. [City generation specification](plans/PHASE_09.md) · [CM03 field trial](docs/URBAN_GENERATION.md#cm03-field-trial)
