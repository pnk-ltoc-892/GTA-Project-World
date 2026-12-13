# Elevation design and provenance

| Level | Site condition | Construction rule |
| --- | --- | --- |
| 1 · Interpolate | Verified matching render/COL contacts constrain the transition | Store XYZ, source placement, layer and residual. Sample the center and both wheel tracks across each retained socket. Fit a bounded longitudinal profile. Preserve every fixed boundary height. |
| 2 · Extend | Part of a boundary or a nearby retained approach is measured | Extend the measured tangent into a bounded grading band, then blend into a common regional datum. Freeze the shared rail for the next batch. Mark the extended surface as designed or interpolated. |
| 3 · Design | A cleared dry footprint has no local stock ground | Set the common road and ground datum from a seeded regional profile. Design the centerline height and shoulders together. Check drainage, grade and local water clearance. Original elevation evidence is optional. |

Store measured anchors with their render/COL elevations. Store interpolation endpoints, method and distance separately from designed parameters such as datum, slope, seed, amplitude, wavelength and design approval. Logical path XYZ can identify levels for investigation. Only published XY is carried into B1 road design. B1 derives a reference from measured contacts on its parent route and chooses a level crest at **Z 24.4921875**. This is a designed elevation throughout B1. Endpoint center contacts on the parent route still need full-width socket qualification.

| Regional profile | Initial relief amplitude / wavelength in game units | Initial maximum terrain grade |
| --- | --- | ---: |
| Urban plain | 0 / 64 | 4% |
| Industrial | 0 / 64 | 4% |
| Rural countryside | 0.25 / 80 | 8% |
| Rolling hills | 1.5 / 120 | 12% |
| Mountain | 3 / 120 | 18% |
| Coastal | 0.15 / 80 | 4% |

These are proposed conservative starting values for the existing plane and seeded relief interface. Select materials from the existing profile catalogue. Set amplitude to zero at a frozen boundary and preserve verified water and road contacts. A coastal job records local water Z and the intended beach transition. Reject intersections with retained ground and excessive measured slopes after quantization. Use the existing road hierarchy for separate pavement grade limits. [Terrain profiles](../config/terrain_anne_argal.json) · [Road hierarchy](../config/road_hierarchy.json)

Publish shared samples on the 1/128-unit collision grid. A neighboring job imports the accepted XYZ boundary chain before triangulation. B1 fits its terrain directly to the serialized deck perimeter. Validation requires exactly one opposite half-edge on every interior edge, a single exterior boundary on the approved rectangle, full projected area and zero overlapping faces. For a bend with no visible interior point from which the whole rail can be reached, split the clearing at a surveyed station. Cross-batch frozen-edge import and the L1/L2 constrained profile solver remain Developer work. [Implementation handoff](../plans/PHASE_09C_CORRECTIVE_IMPLEMENTATION.md)
