# Phase 10 — Buildings, vegetation and street furniture

Populate one district with grounded buildings and environmental assets selected from the qualified catalog.

**Dependencies and reuse.** Phase 9 parcels, Phase 5 catalog and Phase 7 support/clearance. Reuse placement transforms, spatial queries, material/LOD dependencies and Studio layers.

**Inputs, outputs and interfaces.** place(parcels,catalog,ground) returns stable instances and access paths. decorate(remaining_area,palette,seed) returns bounded vegetation/prop placements and omissions.

## Implementation order

1. Qualify a small district palette against footprint, frontage, entry, ground contacts and texture/LOD needs. Reserve sidewalk and road sight/clearance envelopes.
2. Evaluate deterministic street-facing transforms and sample all required support points. Rank valid fits by style and incremental cost.
3. Place vegetation and furniture with deterministic spacing across halos. Compare overlap, access and streaming budgets. Preview unresolved parcels.

**Hard constraints.** Preserve manually approved placements, protected neighbors, clear routes and existing texture sets. Reject unsupported foundations or unsafe scaling.

**Tests and acceptance.** Test a corner lot, hillside, empty lot, lamp beside a walkway, seed change and two-chunk reversal. Accept zero lock/clearance violations, supported required contacts and identical unaffected/pinned placements after regeneration.

**Risks and rollback.** Poor asset classification or pivots can cause floating or blocked doors. Reject unsuitable candidates and roll back the layout revision with its dependent navigation invalidated.
