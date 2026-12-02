# Project Eagle — Permanent Engineering Instructions

## Project objective

Reconstruct the intended Project Eagle world using procedural generation, existing GTA San Andreas assets, and the geographical layout already available in the game. Preserve developed cities and valid infrastructure while completing missing terrain, roads, cities, environmental details, navigation, and population systems.

A near-term milestone is a smaller, continuous, playable version of Project Eagle. Retain completed cities, connect the retained regions using existing game assets, and exclude unfinished regions from the playable build while preserving their assets.

The long-term objective is a reusable world-generation engine capable of generating additional real-world geographical regions.

## Existing project state

- Phase 1 — Game architecture and asset audit — completed.
- Phase 2 — World Inspector and spatial visualization — completed.
- Phase 3 defines the reconstruction architecture and the Phase 4–14 delivery sequence in [MASTER_PLAN.md](MASTER_PLAN.md).
- Phase 4 provides the reusable [asset library](docs/ASSET_LIBRARY.md).
- Phase 5 provides the [published logical road target and editor](docs/LOGICAL_ROAD_NETWORK.md). Use site-level qualification before physical construction.
- Phase 6 validated the integrated prototype at Anne–Argal South on the disposable copy. Use the tested IMG collision registration path and preserve the recorded limits on the trial's scope. [Trial results](docs/ANNE_ARGAL_TRIAL.md)
- Phase 7 staged the Anne–Argal South terrain pilot over the tested Phase 6 envelope. Working-copy qualification and broader shoreline review remain open. [Terrain guide](docs/TERRAIN_GENERATION.md)
- Phase 8 staged the Anne–Argal road construction pilot on the verified Phase 6 baseline. The new package awaits its own gameplay validation. [Road construction guide](docs/ROAD_CONSTRUCTION.md)
- Phase 9 validated an offline Cottonmouth calibration block with stock buildings. The surveyed CM02 lead awaits an approved developable footprint and frontage. [City generation guide](docs/URBAN_GENERATION.md)

Inspect the existing implementation, databases, documentation, and utilities before introducing new components. Reuse functional components where they meet the requirements.

## Engineering principles

- Preserve completed cities, valid roads, terrain, and infrastructure. Obtain explicit approval before relocating a completed city.
- Keep Bullworth (BLW01, region 14) intentionally isolated from the primary road network. Obtain explicit approval before proposing a connection to it for the target plan.
- Discover and document Project Eagle's engine modifications and file formats. Verify world boundaries, file layouts, and engine limits for Project Eagle before relying on them.
- Distinguish actual geometry, intended map imagery, navigation data, collision, and radar representation. Clearly identify verified source information, inferences and assumptions, and procedurally generated design decisions.
- Prefer existing models, textures, materials, roads, terrain, collision assets, and architectural patterns. Generate new geometry only when existing assets cannot meet spatial or technical constraints. Generate new textures only when explicitly required and approved.
- Use deterministic, seeded, and reproducible procedural generation. Support independent generation and regeneration of regions or chunks. Preserve manually approved changes when regenerating neighboring regions.
- Preserve stable object IDs and LOD relationships, and resolve asset dependencies correctly.
- Prevent overlapping geometry, floating buildings, missing collision, and invalid road connections. Respect Project Eagle's streaming, memory, model, collision, texture, and navigation limits.
- Prefer reusable algorithms over hardcoded coordinates or manually authored object lists. Avoid unnecessary dependencies and architectural complexity.

## Modification rules

- Treat the original game installation as immutable. Prohibit destructive operations and permanent deletion of game assets.
- Use deterministic, repeatable Python scripts for modifications. Every modification script must support dry-run mode and rollback.
- Generate previews and dry-run reports before applying changes. Export modifications to staging directories or reversible patch packages.
- Modify the working game only after explicit approval of the modification plan and the relevant patch. Obtain explicit approval before undertaking large-scale changes.
- Maintain checksums, a change manifest identifying all affected files, and rollback procedures.
- Verify binary structures and executable formats before considering any patch.
- Keep the project, game assets, and development files private. Use local Git for scripts, documentation, and configuration manifests. Keep the commercial game installation outside version control.

## World Inspector integration

Extend the existing World Inspector into a unified World Builder Studio. Expose relevant visualization, inspection, configuration, preview, validation, and export functionality for each major generation component. Extend the existing application whenever it can accommodate the work cleanly.

## Development workflow

- Architect sessions produce implementation-ready specifications.
- Developer sessions implement approved specifications.
- Review sessions verify architecture, implementation quality, runtime behavior, and acceptance criteria.

Use the [canonical schema](docs/WORLD_DATA_SCHEMA.md) and [classification rules](docs/REGION_CLASSIFICATION.md) when extending the Inspector. Keep the rebuilt observation index separate from persistent approvals. Require qualified surface evidence before classifying a physical road gap.

Every implementation task must define its inputs, outputs, interfaces, and testable acceptance criteria. Include automated tests where practical, error handling, validation procedures, documentation, and a rollback or regeneration strategy.

Validate changes before proceeding to the next milestone. Mark phases complete only after successful validation and actual game testing wherever applicable. Claim that a region is fully playable only when sufficient evidence supports the claim.

## Project documentation

Maintain these documents and directories or their existing equivalents.

- `MASTER_PLAN.md`
- `AGENTS.md`
- `PROGRESS.md`
- `ARCHITECTURE.md`
- `DECISIONS.md`
- `KNOWN_ISSUES.md`
- `CHANGELOG.md`
- `TEST_RESULTS.md`
- `plans/`
- `docs/`

Update progress and relevant documentation at the end of every substantial task. Record findings and unresolved issues in `docs/`. Store extracted data in `analysis/` and scripts in `tools/`.
