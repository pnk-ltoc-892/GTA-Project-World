# Phase 6 — Integrated world-building proof of concept

Build and test one small integrated road, terrain and placement patch on a disposable game copy. The approved site is Anne–Argal South, RDREG07, within X 10,090–10,225 and Y 2,570–2,650. Its physical seams are (10110.093, 2633.460, 40.796) and (10180.142, 2595.744, 41.243). [Ranking, artifacts, and live test guide](../docs/ANNE_ARGAL_TRIAL.md)

**Dependencies and reuse.** Read the FLA4 lead, asset catalogue, source placements and DFF/COL triangles in Phase 5's published scope. Preserve the road publication and Bullworth isolation. Use existing models when their assembly can fit. Qualify new geometry only across the surveyed gap and use existing textures.

**Inputs, outputs and interfaces.** `pe_prototype.build(workspace, index)` reads the approved config, observation index, road revision and source assets. It returns validation findings, the manifest and reproducible bundle bytes. `stage` publishes a content-addressed local package. `pe_prototype_patch.execute` checks, applies or restores its manifest files on an explicitly identified working copy.

## Implementation order

1. Capture archive/placement dependencies, protected approach and LOD records, survey rays and navigation segments.
2. Measure per-lane seams from matched render and COL faces. Solve one local profile through the gap and create the connected embankment crest, shoulders and road. Fit and ground one reused infrastructure placement outside the driving strip.
3. Preview before and after in World Inspector. Reparse the VER2 IMG and generated DFF/COL3, IDE and IPL outputs. Stage additive registration and bind approval to the exact manifest hash.
4. Verify dry-run, apply to the approved disposable copy, restore by hash, regenerate and compare. Launch and record the live itinerary on the copy.

**Hard constraints.** Keep original geometry and placement files immutable. Record the site and verify the frozen manifest and target before applying. Keep navigation unchanged during the manual driving trial. Scope the new writers to the static subset and treat active loader behavior as a runtime gate.

**Validation status.** The user confirmed the stretch worked in-game with the revised package. Runtime logs show the streamed collision and both prototype models loading alongside the retained approach assets. Static geometry checks, deterministic regeneration, and rollback and reapply of the approved manifest passed. [Test results](../TEST_RESULTS.md)

**Limits and rollback.** The local sidewall toe uses model envelopes. Save/reload, wider streaming and performance comparisons remain follow-on checks. The historical shutdown fault persists. Rollback validates known states and restores the original manifest before removing the new archive and definitions.

Independent review approved the completed trial with minor issues and recorded a shared installer correction before further apply operations. [Combined review](../docs/PHASE_06_08_REVIEW.md)
