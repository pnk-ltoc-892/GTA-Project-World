# Regional terrain ledger

The ledger partitions the entire 48,000 × 48,000 game-unit radar frame. Its 589,824 squares have 62.5-unit sides. The 18,533 polygon runs share 2,070 four-neighbor component IDs. Each square has one reporting owner. A center in overlapping zones takes the smallest authored envelope with the source ID breaking ties. Owner 0 retains unzoned space. All 72 source envelopes, 23 authored groups and the one exterior placement origin outside the frame remain in the inventory. These administrative boundaries have grid precision. [Polygons](../analysis/regional_terrain_ledger.geojson) · [Regional totals and work queue](../analysis/construction_backlog.json)

| Classification | Area in square game units | Evidence or disposition |
| --- | ---: | --- |
| Confirmed existing valid ground | 42,968.75 | Conservative lower bound. The complete square fits within paired transformed faces on one stock terrain placement, with at most 0.15 units of height difference at the corners. Other retained ground lies in occupied or unresolved cells. |
| Existing terrain requiring collision repair | 0 qualified | Missing or undecodable collision is a lead. Proving a repair requires checking all possible collision providers at that level. |
| High-confidence missing terrain | 75,332,031.25 | Consistent dry radar samples and no overlapping exterior placement envelope or indexed water bounds. Construction still checks the source at native resolution. |
| Missing road-corridor terrain | 1,707,031.25 | Same empty-envelope test, crossed by a published XY alignment. This is land cell area. Pavement area is measured from its eventual deck. |
| Procedurally constructible land selected for B1 | 31,250.00 | Eight independently accounted squares, an empty physical survey and 8,192 dry native radar pixels. B1 covers the entire rectangle with road and terrain. |
| Confirmed water exclusions | 1,803,660,156.25 | Water-like radar and full cell containment within an indexed water face. |
| Protected | 146,343,750.00 | Conservative exterior bounds, unresolved LOD halos and the two installed pilot envelopes. |
| Unresolved water or geometry conflicts | 103,445,312.50 | Mixed radar, possible water-face boundary, or incomplete terrain evidence. Split and resolve locally. |
| Other explicit exclusions | 173,437,500.00 | Consistently water-like radar outside a fully evidenced water square. Outside the current dry-land construction target. Reopen on contrary evidence. |

The nine classes sum to **2,304,000,000 units²**. The three missing/design classes total **77,070,312.50 units²** inside the current indexed dry-land screen. B1 covers 31,250 of these units². **77,039,062.50 units²** of screened missing scope remain after staging. The separate conflict and protected areas remain in the world denominator. Neither the coarse grid nor indexed asset absence establishes the final detailed shoreline or the exact amount of existing ground.

## Water reconciliation

| Result at original radar-land sample center | Samples | Local action |
| --- | ---: | --- |
| Matched physical ground above indexed water | 1,206 | Retain elevated ground. Clip water and ground locally by level before extending the shore. |
| Matched physical ground at or below indexed water | 2,300 | Preserve potential submerged floor. Check water level, adjacent banks and render/collision continuity. |
| Mixed radar colors on finer sampling | 3,303 | Trace at the native 1.953125-unit pixel pitch. Separate labels, crossing graphics and actual shoreline. |
| Broad indexed water envelope under radar land | 2,893 | Inspect the recorded polygon IDs and water Z. A bounding envelope of at least 250,000 units² is a review heuristic. |
| Remaining local disagreement | 2,611 | Compare the specific water faces, physical surface and native imagery. Keep uncertain cells deferred. |

The 12,313 observations all retain a cell ID, water record IDs, water elevation range and available ground elevation. The categories above use precedence and are mutually exclusive. The evidence supports several local causes. It gives no basis for globally shifting radar coordinates or filling every water overlap. Use the documented landmark calibration if a particular site shows systematic displacement. [Reproducible ledger builder](../tools/pe_construction_ledger.py) · [Prior atlas and calibration](PHASE_09C_LANDMASS_EXECUTION.md)

The classifier checks the center and 16 finer radar samples per cell and decodes terrain mesh and collision separately. Decoding both layers depends on supported bindings. The wider scan records 310 failed terrain placement decodes, each by placement ID. The 193 exterior LOD placements missing both bounds retain an origin halo of 500 units, rounded up from the largest measured stock LOD offset of 458.50. Local refinement can release protected subpolygons when active geometry and LOD ownership are known. The frozen inventory is independent of mutable stage receipts. Polygon properties record design disposition and the backlog records the actual generated, exported, installed and runtime-tested counts. [Inventory](../analysis/construction_inventory.json) · [Stage receipt](../analysis/phase9c_construction_batch/stage_receipt.json)
