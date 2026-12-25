# Project Eagle — Permanent Engineering Instructions

> **Current hold, 2026-12-25.** Each objective in [docs/roadmap.md](docs/roadmap.md) needs the owner's go-ahead before work starts. Until the owner lifts this hold, it overrides the standing authorization described below.

## Project objective

Reconstruct the intended Project Eagle world using procedural generation, existing GTA San Andreas assets, and the geographical layout already available in the game. Preserve developed cities and valid infrastructure while completing missing terrain, roads, cities, environmental details, navigation, and population systems.

The active delivery goal is one cumulative, playable build of the entire intended map on `analysis/phase6_working_game`. Account for all 23 region groups, all 72 authored zones, unzoned land and indexed outliers. Fill missing intended land with collision-supported terrain, build all missing intended roads and connections, and integrate cities, vehicle and pedestrian navigation, traffic, population and streaming. Keep unfinished regions in the construction ledger until resolved.

Use the [full-world construction sequence](plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md) for current work. Earlier single-site briefs define regression cases. A passing site closes only the checks observed there. Carry its assets into the cumulative build and continue with the next qualified terrain, road or world-logic job.

Apply these instructions whenever an older phase brief, checklist or checkpoint assigns routine production approval to the owner. The executing agent owns the next production action after each survey, test or installation. Record the evidence, select the next ready job and start it in the same work session. After an interruption, resume from the installed revision and saved queue. A review, test map or progress report records a checkpoint while the delivery goal stays active.

The long-term objective is a reusable world-generation engine capable of generating additional real-world geographical regions.

## Existing project state

- Phase 1 — Game architecture and asset audit — completed.
- Phase 2 — World Inspector and spatial visualization — completed.
- Phase 3 defines the reconstruction architecture and the Phase 4–14 delivery sequence in [MASTER_PLAN.md](MASTER_PLAN.md).
- Phase 4 provides the reusable [asset library](docs/ASSET_LIBRARY.md).
- Phase 5 provides the [published logical road target and editor](docs/LOGICAL_ROAD_NETWORK.md). Use site-level qualification before physical construction.
- Phase 6 validated the integrated prototype at Anne–Argal South on the disposable copy. Use the tested IMG collision registration path and preserve the recorded limits on the trial's scope. [Trial results](docs/ANNE_ARGAL_TRIAL.md)
- Phase 7 generated the Anne–Argal South terrain shoulders. The owner confirmed the combined Phase 7–8 site worked in game. Wider shoreline review remains open. [Terrain guide](docs/TERRAIN_GENERATION.md)
- Phase 8 generated the deck at Anne–Argal South. The combined pilot has a positive gameplay result. Detailed streaming, reload and installed-package rollback checks remain open. [Trial results](docs/ANNE_ARGAL_TRIAL.md#combined-anneargal-gameplay-trial)
- Phase 9 validated an offline Cottonmouth calibration block and installed one stock building in CM03. The owner confirmed the CM03 placement worked in game. District-scale qualification remains open. [City generation guide](docs/URBAN_GENERATION.md)
- Phase 9A completed the readiness audit. Phase 9B delivered regional generation and offline batch staging. Phase 9C is executing the full-world queue. Use the current construction ledger and installation receipt for coverage and outstanding gameplay checks. [Completion review](docs/PHASE_09A_09B_COMPLETION_REVIEW.md)
- Phase 9C has installed the RDREG03 eastern road connection, portions of the western approach and multi-region dry-interior terrain on the disposable copy. Resolve the active installation receipt for the latest extent. Track remaining land, roads and world logic in the ledger. [Execution plan](plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md)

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
- The owner grants standing authorization for full-world reconstruction. Select sites, make documented procedural design decisions, implement, survey, generate, validate, stage, install, test, retry and roll back reversible production batches on the designated disposable copy. Proceed across phases and geographical regions without waiting for routine owner sign-off on specifications, sites, batch size, manifests or gameplay test runs.
- Apply this authorization only to the resolved workspace copy at `analysis/phase6_working_game` and project-owned staging or scratch directories. Verify the exact manifest, parent installation and target before each apply. Supply manifest and target arguments from the verified release record. Keep prior working regions active and record successful installation separately from in-game evidence. This rule supersedes per-site and per-manifest consent language in earlier phase documents.
- In plans, survey records and installer commands, an approval reference for routine work records the decision made under this standing authorization. The executing agent selects and records the qualified scope, evidence, decision and revision. Use the verified manifest digest and resolved target for `--approval` and `--approved-target`. A failed integrity check requires repair or rollback before retrying the affected batch.
- Ask the owner only for a decision outside the granted scope, such as a change to Bullworth's isolation, relocation of a developed city or creation of a new texture. Record the affected work and continue other ready jobs while the decision is pending.
- Carry forward standing authorization at phase boundaries and after successful gameplay checks. If an older checklist calls for an owner response on routine work, record the agent's decision, the evidence and the affected geography in the production ledger. If a specific observation requires a human player, record the location, installed revision and observable pass condition and continue independent jobs.
- For each failed check, record the affected geography, the evidence and the next repair or measurement. Retry repaired work against the verified parent or advance an independent job. Keep technical failures in the work queue until resolved.
- Maintain checksums, a change manifest identifying all affected files, and rollback procedures.
- Verify binary structures and executable formats before considering any patch.
- Keep the project, game assets, and development files private. Use local Git for scripts, documentation, and configuration manifests. Keep the commercial game installation outside version control.

## World Inspector integration

Extend the existing World Inspector into a unified World Builder Studio. Expose relevant visualization, inspection, configuration, preview, validation, and export functionality for each major generation component. Extend the existing application whenever it can accommodate the work cleanly.

## Development workflow

- Architect sessions produce implementation-ready specifications.
- Developer sessions implement the full-world plan under standing authorization and record design decisions and acceptance results as they go.
- Review sessions verify architecture, implementation quality, runtime behavior, and acceptance criteria.

Use the [canonical schema](docs/WORLD_DATA_SCHEMA.md) and [classification rules](docs/REGION_CLASSIFICATION.md) when extending the Inspector. Keep the rebuilt observation index separate from persistent approvals. Require qualified surface evidence before classifying a physical road gap.

Every implementation task must define its inputs, outputs, interfaces, and testable acceptance criteria. Include automated tests where practical, error handling, validation procedures, documentation, and a rollback or regeneration strategy.

Validate changes before proceeding to the next milestone. Mark phases complete only after successful validation and actual game testing wherever applicable. Claim that a region is fully playable only when sufficient evidence supports the claim.

## Phase Completion and Full-World Execution Rules

Maintain separate completion statuses for:

1. Architecture and specification.
2. Generator implementation.
3. Prototype validation.
4. Full-scope generation.
5. Export and integration.
6. Actual in-game validation.

Mark a world construction phase complete only after every required stage passes.

For terrain, roads, buildings, environmental objects and navigation, execute across the entire intended scope. Use existing prototypes as regression tests. Exercise new capabilities on the next real construction batch where practical. After a passing batch, carry it into the cumulative build and advance the next dependency-ready job in the same workflow. A local failure or a pending manual gameplay observation stays attached to its region while independent work continues.

At each checkpoint, read the construction ledger and the latest installation receipt. Resume the first dependency-ready production job. If the queue has no ready job, work on the survey, generator, engine-format qualification or runtime measurement that unlocks the next one. Record a project-wide blocker only when every remaining path depends on evidence or a decision the team cannot obtain within its authority.

Read `analysis/construction_backlog.json` and resolve `analysis/active_construction_receipt.json` to its installation receipt before selecting work. Record the installed manifest, outstanding geography and behavior, the next job and its acceptance check in the progress log. If local gameplay evidence is missing, run the available in-game checks and keep any remaining observation open for that location. Continue independent work under the same authorization.

Track world logic alongside physical construction for each applicable region and cross-region route. Record vehicle and pedestrian connectivity, observed traffic and population, and streaming and reload results against the installed revision. A gap in any required behavior remains an open production job even when the road and terrain pass their collision checks.

Release the completed map when every intended area and road interval is accounted for, all required construction is installed, and in-game evidence covers ground contact, route continuity, vehicle and pedestrian movement, traffic and population behavior, streaming transitions and save/reload across the delivered regions. Report remaining required work as partial. Preserve explicit design exclusions including Bullworth's isolation.

At release review, reconcile each region, unzoned area, outlier and shared route to the installed manifest. For each applicable terrain, road and world-logic requirement, link the disposition to its construction or preservation evidence and its gameplay result. Count shared areas and route intervals once. Keep an untested requirement open against its location and release.

Report measurable coverage, remaining work, failed regions and deployment status for every full-world generation task. Keep the approved full-map scope explicit, including any exclusions or deferrals and their approvals.

Use incremental batch processing, resumable checkpoints, deterministic generation and reversible patches to achieve full-world coverage.

Use radar as the geographical design reference and placed render/collision geometry as the physical constraint. Permit designed elevations on surveyed unbuilt land and preserve verified contacts. Record verified, interpolated and designed heights separately. Qualify one region at a time, keep disputed water or geometry in the ledger, and let unrelated clear regions proceed. Prioritize physical connections between developed regions and generate each road together with its supporting terrain. [Construction policy](docs/PROCEDURAL_CONSTRUCTION_POLICY.md)

When a technical limitation prevents full-world generation, mark the phase as blocked or partially completed and document the blocker and its remediation plan.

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
