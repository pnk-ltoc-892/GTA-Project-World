# Phase 9 — Procedural urban generation

Subdivide one reviewed undeveloped district into buildable polygons with street access and intentional open space.

**Dependencies and reuse.** Use the Phase 4 catalogue and measured city profiles, Phase 5 target and protection rules, Phase 7 terrain sampling, and Phase 8 street cross sections. Promote an in-world district only after its boundary, access and surface checks have passed.

## Construction interfaces

| Component | Inputs | Outputs and validation |
| --- | --- | --- |
| City survey | Authored zones and an optional local footprint | Observed placements, vehicle paths, water, qualified ground contacts and protected geometry. A quiet area remains a review lead until land use is approved. |
| CityStyleManager and DistrictGenerator | Measured city style, setting scores and zoning override | A zone allocation with separate provenance for measured statistics and procedural defaults. |
| LocalStreetPlanner and CityBlockExtractor | Noded streets, their levels, ROW dimensions and boundary | Reserved road and sidewalk geometry and closed block rings. Reject un-noded at-grade crossings. Existing Phase 8 interfaces own physical roads. |
| ParcelGenerator | Block rings, road edges, exclusion polygons, plot dimensions and setbacks | Fronted parcels and explicit residual land with stable IDs. Subtract reserves, water and protected footprints before allocation. |
| BuildingSelector and BuildingPlacementEngine | Qualified stock geometry, parcel envelope, foundation samples and ranking weights | Deterministic rigid stock fit, dependency provenance, height, setbacks and model pivot. A rejected candidate yields to the next eligible model. |
| UrbanPatternLibrary, CityValidator and CityExporter | Stock placement, reserved access, previous locks and validated plan | Per-parcel reservations, contact and layout findings, and a content-addressed stock IPL preview. Previous approved placements retain their exact transforms or block regeneration if inputs conflict. |

## Implementation order

1. Clip approved city extent against water, reserves and locked regions. Split by physical streets and recorded barriers.
2. Walk ordered street half-edges to extract closed faces; flag open or non-planar rings. Subtract rights-of-way and setbacks.
3. Split buildable faces along frontage-oriented cuts. Check area, street access and union coverage, and show residuals and rejection reasons in the Inspector.
4. Qualify existing stock dependencies and foundations. Check the entire footprint against render and collision coverage, sample relief and rank the remaining assets with configured weights.
5. Use the calibration block for regression. Survey each production candidate, record its qualified boundary and access, then validate the installed result and continue the district queue.

**Hard constraints.** Keep overpasses grade-separated and honor intentional empty areas. An enclosed face requires compatible street levels. No spreading into unsurveyed neighboring districts.

**Tests and acceptance.** Test islands, holes, T junctions, cul-de-sacs and thin slivers. Accept zero positive-area overlap, valid rings, conserved area within a declared tolerance and valid frontage for every buildable parcel.

**Risks and rollback.** Topological noise can create landlocked remnants. Retain these as residuals for review. Revert the region revision and invalidate layouts referencing changed parcel keys.

## First delivery

The calibration uses one local residential block and measured Cottonmouth CM03 style data. The real-world CM02 survey remains independent. Its protected roads, planted assets and relief prevented automatic promotion to a developable block. Use the Inspector to review the installed context and the calibration separately. [City generation guide](../docs/URBAN_GENERATION.md)

Independent review returned **REQUIRES CORRECTIONS** for Phase 9 acceptance. [Review findings](../docs/PHASE_09_REVIEW.md) · [Developer remediation](PHASE_09_REMEDIATION.md)
