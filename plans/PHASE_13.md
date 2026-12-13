# Phase 13 — Connected region validation and budget calibration

Apply the following procedure to each region on the cumulative disposable build. A passing itinerary supplies acceptance evidence for its tested extent. Keep the world release open until every required region and cross-region route has been reconciled against the installed revision. [World release criteria](FULL_WORLD_CONSTRUCTION_EXECUTION.md)

**Dependencies and reuse.** Phases 8–12, recorded base timings and an approved route. Reuse all component reports and the existing landmark checks.

**Inputs, outputs and interfaces.** validate(region_revision,baseline,policy) returns per-route outcomes, dependency closure, streaming high-water marks, preserved-city checks and release manifest.

## Implementation order

1. Freeze region boundary, required routes/modes, open-land exclusions, gameplay scenarios and tolerances. Select an unchanged city as a control.
2. Generate with varied chunk order, validate seam/lock closure, then stage exactly the accepted region manifest. Measure cold and warm traversals across boundaries under representative population.
3. Traverse the required itinerary, save/reload, test reverse travel, verify control inputs and restore the complete package. Record limitations and approve only the tested extent.

**Hard constraints.** Stay within measured resource headroom. Unknown mandatory gameplay or save/script behavior blocks promotion. Preserve all original asset identities and prior accepted revisions.

**Tests and acceptance.** Test incremental versus whole-region output, a stale neighbor, interruption and a boundary under load. Accept zero required route failures, passing protection checks, performance within recorded thresholds and byte-verified rollback.

**Risks and rollback.** Local success can conceal streaming bottlenecks or script dependencies. Bisect by revision/chunk set in the copy, quarantine the failing region and restore the prior validated release.
