# Phase 14 — Georeferenced regional import

Prove reuse of the generation engine with one small licensed external geography and an explicitly calibrated mapping into game space.

**Dependencies and reuse.** Phase 13 validated pipeline and measured scale limits. Reuse canonical feature kinds, input adapters, chunking, evidence/intent separation and validation.

**Inputs, outputs and interfaces.** import_region(dataset,crs,control_points,policy) returns target land/water, roads and optional heights with transform manifest, license, coverage and residuals.

## Implementation order

1. Choose a bounded licensed dataset and record provenance, coverage, source CRS, vertical datum, axis order and date. Define the acceptable error from target scale and street width.
2. Project into a local metric frame and fit a documented transform to game coordinates using surveyed controls. Evaluate independent withheld controls and vertical residuals.
3. Import target features into a new revision; map source road classes and holes. Run the existing two-chunk pipeline and compare boundaries, ownership, locks and dependency budgets.

**Hard constraints.** Never move completed cities to accommodate GIS input. Missing datum, incompatible scale, license or failed control checks block export. Preserve original source geometry.

**Tests and acceptance.** Test axis reversal, missing elevation, an island with a hole and independent regeneration. Accept a reproducible transform with held-out errors below predeclared tolerances and matching seam digests; playable status additionally needs the Phase 13 runtime itinerary.

**Risks and rollback.** Projection distortion and overscale density may exceed budgets. Reject the transform or reduce the selected extent through review. Remove the imported revision from the active set and restore the prior approved transform.
