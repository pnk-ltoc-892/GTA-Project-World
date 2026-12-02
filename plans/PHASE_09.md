# Phase 9 — Districts, blocks and accessible parcels

Subdivide one reviewed undeveloped district into buildable polygons with street access and intentional open space.

**Dependencies and reuse.** Phases 4–7 establish target boundaries, water holes, protected land and the accepted street graph. Phase 8 supplies the first proven physical road before promoting the district.

**Inputs, outputs and interfaces.** districts(city,barriers,profile) and subdivide(district,streets,locks) return district/block/parcel features with ownership, frontage edge IDs and residual open land.

## Implementation order

1. Clip approved city extent against water, reserves and locked regions. Split by physical streets and recorded barriers.
2. Walk ordered street half-edges to extract closed faces; flag open or non-planar rings. Subtract rights-of-way and setbacks.
3. Split buildable faces along frontage-oriented cuts. Check area, street access and union coverage, and show residuals and rejection reasons in the Inspector.

**Hard constraints.** Keep overpasses grade-separated and honor intentional empty areas. An enclosed face requires compatible street levels. No spreading into unsurveyed neighboring districts.

**Tests and acceptance.** Test islands, holes, T junctions, cul-de-sacs and thin slivers. Accept zero positive-area overlap, valid rings, conserved area within a declared tolerance and valid frontage for every buildable parcel.

**Risks and rollback.** Topological noise can create landlocked remnants. Retain these as residuals for review. Revert the region revision and invalidate layouts referencing changed parcel keys.
