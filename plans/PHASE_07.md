# Phase 7 — Terrain, physical road and seam preview

Produce one inspectable physical design with continuous deck, support collision and terrain shoulders. Exercise a two-chunk boundary.

**Dependencies and reuse.** Phase 6 profile and Phase 5 qualified assets. Reuse surface sampling, protected envelopes, transforms and existing viewer footprint layers.

**Inputs, outputs and interfaces.** terrain(domain,profile), road_surface(edge,profile,assets) and join(terrain,decks,envelope) produce surface meshes or reused placements, collision/LOD dependencies and a seam report.

## Implementation order

1. Freeze shared boundary vertices, protected dry land, water holes, structure clearance and corridor elevation.
2. Fit rigid reusable modules and place endpoint sockets. Fill only authorized missing ground with a clipped triangulated grid tied to shared breaklines. Keep render and collision meshes addressable separately.
3. Integrate shoulders on at-grade sections; preserve bridge/tunnel voids. Compare wheel-track and pedestrian samples across seams. Preview footprints, elevation profile and collision hits.

**Hard constraints.** Generate new geometry only if the fit report rejects qualified existing assets. No new textures. Keep protected content, water boundaries and neighboring approved seams pinned.

**Tests and acceptance.** Run A/B and B/A chunk generation, a shoreline hole, a raised deck and an incompatible module. Accept identical seam data, zero protected intersections and all sampled contacts within the Phase 5 tolerance. A reused-asset version must exist for the initial text-only trial, or that trial stays blocked.

**Risks and rollback.** Hulls can hide gaps and clipping can create slivers. Fail closed on degenerate or unsupported surfaces. Revert generated owner revisions and restore the last shared seam version.
