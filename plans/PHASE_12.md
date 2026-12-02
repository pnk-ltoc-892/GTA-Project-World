# Phase 12 — Regional population and environment profiles

Use existing vehicle and pedestrian systems to populate the validated district with region-appropriate groups and schedules.

**Dependencies and reuse.** Phase 11 qualified routes, Phase 10 district environment, Phase 8 patch controls. Reuse authored zones, PECore configuration, pedgrp/cargrp regional variants and popcycle observations.

**Inputs, outputs and interfaces.** population(zones,routes,profiles) returns zone/group/time-band assignments, reachable spawn regions, projected counts and unresolved runtime binding findings.

## Implementation order

1. Inspect active group selection and zone precedence in an unchanged working copy at fixed times. Map verified codes to available groups and model IDs.
2. Bind existing profiles to reachable, supported areas. Estimate peak demand with active multipliers and configured pools. Preview density by mode and time.
3. Stage the smallest qualified assignment and compare actual group samples, movement, streaming and reload across a boundary. Record sample sizes and variation.

**Hard constraints.** Honor hardcoded zone names, unknown mappings and runtime multipliers. Preserve original tables plus unrelated zone behavior. No synthetic claim of active traffic from static density.

**Tests and acceptance.** Test overlap, unmapped group, isolated surface and time-band transitions. Accept valid IDs and reachable spawn areas, measured counts within a predeclared envelope and no regression in adjacent control zones.

**Risks and rollback.** PECore may select groups differently from static inference. Keep overlay assignments disabled until measured. Restore group files and prior package, retest control zones.
