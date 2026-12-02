# Phase 6 — Road graph and elevation contract

Produce a constrained alignment for one confirmed gap between two existing endpoints. A failed feasibility check is a review result; only a feasible profile may advance.

**Dependencies and reuse.** Phases 4–5 supply evidence, qualified sockets, occupancy and locks. Reuse node_link for direction, road_spatial for search, and existing water and zone layers.

**Inputs, outputs and interfaces.** reconstruct(anchors,intent,evidence) returns candidate edges with level and direction. solve(edges,anchors,policy) returns station samples, crossfall, seam sockets, grade, cut/fill and diagnostic residuals.

## Implementation order

1. Select two reviewed sockets and reserve a corridor envelope. Load their XYZ, tangents, surface widths, allowed attachment and neighboring protected levels.
2. Fit a bounded centerline. Require compatible heading, level and width before snapping. Mark intersections explicitly as at-grade, bridge or tunnel. Score feasible alternatives with stable tie breaks.
3. Propagate grade and clearance intervals along stations with pinned endpoint elevations. Store the chosen profile and shared junction samples. Expose alternatives, largest grade and clearance residual in the Inspector.

**Hard constraints.** Never move a protected endpoint. Graph crossings need compatible levels and explicit intent. Gaps in survey data block solving the affected interval.

**Tests and acceptance.** Test a straight feasible connector, an impossible grade, water under an overpass, a one-way edge and two parallel roads at different levels. Accept when the chosen solution satisfies every calibrated hard bound, preserves anchors and is identical under reversed input order.

**Risks and rollback.** False joins and overconstrained heights can propagate into both surfaces. Retain rejected candidates and causes. Roll back the proposed graph/profile revision and leave both physical endpoints intact.
