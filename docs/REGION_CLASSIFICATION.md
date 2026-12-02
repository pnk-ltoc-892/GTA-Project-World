# Region classification and protection

Evaluate exterior chunk cells and reviewed polygons at a specified level. Classify land use, development and individual deficits on separate axes. A coastal district can have a missing footpath. Record the sampled footprint, spacing, denominator, unsupported samples and confidence for each axis.

## Proposed survey protocol

Clip a regular 5-unit XY lattice to approved land and exclusions. Along a corridor sample each endpoint and every 2 units plus every seam, at center and both wheel paths derived from the qualified width. Record the visible surface and upward supporting COL triangle at expected elevation, height difference, slope, layer and collider identity. One layer can bridge another. Store unknown separately from a confirmed miss. A scan counts as complete only when every intersecting candidate is decoded or cleared by a recorded survey. Phase 5 calibrates provisional sampling against the protected bridge, a concave fixture, an overpass and known empty ground. Narrow features need additional edge samples.

| Classification | Measurable decision at the selected scope |
| --- | --- |
| Completed | All reviewed required corridors and destinations connected in their required modes, all mandatory surface/seam checks pass, zero blocking findings and a recorded successful runtime itinerary. Approval identifies exactly which polygon, route and snapshot were tested. |
| Partial | At least one confirmed developed feature and at least one confirmed unmet required feature in the same boundary. Report both IDs and measured extent. |
| Planned, undeveloped | Explicit approved intent defines a development polygon. Complete survey finds zero qualifying buildings/infrastructure in its developable portion. Unknown survey coverage leaves the result pending. |
| Missing terrain | Approved dry-land samples need ground. Complete surface search finds no supporting terrain within the level-specific Z band. Group adjacent failed samples, retain individual results and flag visual-only ground separately. |
| Missing physical road | Required centerline spans an interval with at least two consecutive unsupported stations or a failed endpoint contact. Separate missing render mesh, missing collision and height mismatch. Nav geometry alone opens a candidate. |
| Missing navigation | A physically supported required route has no traversable directed path between its reviewed endpoint anchors in the requested mode and level, after cross-tile expansion. Unknown link semantics or a clipped query return unknown. |
| Intentional empty | Approved park, open land, reserve or other open-use boundary with explicit intent to keep the space clear. Protect its footprint regardless of low placement density. |
| Water or coast | Processed water polygon intersects the sample. Coast requires a validated land/water boundary or an approved shoreline trace. Track bridge decks, tunnels and submerged terrain at their own elevations. |
| Unknown or ambiguous | Unqualified asset/face, conflicting layer, insufficient survey, missing expected elevation, or disagreement between imagery and observed geometry remains open with a reason. |

**Confidence** uses ordinal evidence grades. Low means a single indirect cue (name, density, radar or nav proximity). Medium means at least two independent consistent evidence families with incomplete direct coverage. High requires a direct qualified measurement, complete survey for the asserted absence, and no unresolved contradiction. Runtime-tested is a separate dated field. Two fields derived from the same mesh count as one family. Generated choices carry their design provenance even after approval.

**Protection** defaults to preserving existing placements, LOD groups, collision, supporting terrain and connected endpoints. Copy the true occupied envelope plus configured clearance into an exclusion volume. For unknown shapes conservatively lock their bounds or quarantine the selected area when extent is unknown. Add explicit completed-city, intentional-empty and user-drawn locks. Index expanded lock extents across chunk boundaries. At preview and export intersect the full swept work volume, seams, earthworks, foundations and dependency set against locks. Deny overlaps by default. A reviewed attachment may touch only its specified socket within its tolerances. A lock change needs an explicit, versioned decision. Recheck lock and parent revision digests at publish time. Preserve the prior result on conflict.
