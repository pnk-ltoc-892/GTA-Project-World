# Primary road construction plan

## Western shore and Cordillera stock contact · 2026-12-10

The installed western road reaches `fla4:2024:128`. Of the 241 surveyed stations between it and retained pavement, the last 34 have mapped water on both sides within 39.06 units. The stock edge is 20 units wide at Y −316.39 and collision Z 14.428. Its five deck vertices can be paired across the render and collision assets. The mapped approach along the bank and the short water crossing require distinct support designs. [Measured cross sections](../analysis/phase9c_western_approach/outgoing_to_2024_128/cumulative/crossing_survey.json)

A local archive survey checked 19 unregistered Cordillera road meshes for a rigid match to those five edge vertices. One candidate, `cors_road07`, matched within 0.001 units. Its south-facing fit covered all five approach traces at only 13 sampled stations and the index contains no matching collision record. Keep it as a material and shape reference. Qualify a deck across the entire measured channel, both bearings and its approach grades before installing the connection. [Donor survey](../analysis/phase9c_western_approach/outgoing_to_2024_128/cumulative/unplaced_road_rail_survey.json) · [Measured fit](../analysis/phase9c_western_approach/outgoing_to_2024_128/cumulative/donor_cors_road07_fit.json)

The first construction release is **RDREG03, batch land-274691**, on a published route from Los Santos toward Cottonmouth. It contains 217.21 units of road across eight surveyed land cells. The two-lane section occupies 2,172.33 units² and its surrounding terrain 29,077.67 units². Together they cover the entire 250 × 125 rectangle. It is a permanent segment in a proposed 3,392.57-unit reconstruction sequence. The future approaches remain outside this package. [Exact vertices and parent chain](../analysis/construction_inventory.json) · [Staged result](../analysis/phase9c_construction_batch/stage_receipt.json)

| Location | Game coordinates | Evidence |
| --- | --- | --- |
| Western parent road contact | X 6403.500, Y −314.375, collision Z 14.428075 | Stock placement 85490, `cors_road22`. DFF Z 14.427058. |
| Batch terrain | X 8187.5–8437.5, Y −1687.5–−1562.5 | Eight clear cells in region 23. The local survey found zero protected, unknown, water, terrain or road cuts. |
| Batch road start | X 8206.375, Y −1573.125, design Z 24.4921875 | Published anchor `fla4:1898:174`. |
| Batch road end | X 8394.750, Y −1681.250, design Z 24.4921875 | Published anchor `fla4:1899:261`. |
| Eastern parent road contact | X 8794.625, Y −1855.375, collision Z 26.432185 | Stock placement 123306, `redl_road77`. DFF Z 26.428614. |

The western approach has 2,735.35 units of logical alignment and the eastern approach 440.00. Both measured contacts are center points. Qualify the complete stock cross-sections before constructing either tie-in. Build the shorter eastern approach next so the new strip first becomes accessible from a retained road. Its full 440 units still require footprint, water, rail and junction review. [Elevation policy](ELEVATION_GENERATION_POLICY.md)

## Ranking and coverage

The ledger ingests all **150,370** reciprocal-deduplicated anchor pairs, covering **1,873,879.19** game units of alignment. No published edge carries a road class. A length-weighted shortest-path tree on the undirected physical alignments proposes access between the Los Santos anchor and the other 21 reachable regional anchors. Their union has 8,478 distinct pairs and 119,115.68 units. Overlapping routes share construction ownership. Undirected paths supply construction alignments. Vehicle travel directions remain in the original published graph.

| Rank | Work queue | Construction condition |
| --- | --- | --- |
| 1 | Intercity access connecting developed areas, starting with the RDREG03 segment on the Cottonmouth route | Confirm missing ground and road within the batch. Preserve developed approaches. The machine backlog lists target anchors, ordered nodes, length and qualification status. |
| 2 | Broken primary highways | An explicit highway assignment or qualified asset/imagery evidence promotes a segment. The publication currently supplies zero explicit highway classes. |
| 3 | Missing sections with physical contacts | Of 71 unpublished proposals, 31 have paired DFF/COL point hits at both ends, two at one end and 38 at neither end. Record crossing needs and intent, then qualify the interval between the contacts. |
| 4 | Extensions toward undeveloped areas and regional anchors | Reserve horizontal alignments and level decisions while neighboring land is generated. Review town development against physical assets before promoting a link. |
| 5 | Remaining secondary/urban roads | Keep every remaining published pair in the graph inventory and cross-reference the existing physical review queue. Preserve valid roads and legitimate termini. |

Bullworth has no primary route in this plan. Bridge, tunnel and ambiguous water crossings receive separate local work orders. The tested road strip writer can stage a dry at-grade section. A bounded bridge clearance preview still needs structural, collision and in-game qualification. [Ranked routes, proposals and full graph denominator](../analysis/construction_backlog.json) · [Phase 5 evidence](LOGICAL_ROAD_NETWORK.md)

## In-game test route

Enter from the retained Cottonmouth road near **(8795, −1855, 27)**. Drive northwest through the eastern attachment to **(8395, −1681, 25)**, then through the original B1 clearing near **(8206, −1573, 25)**. Continue west to the new four-arm junction at **(7662, −1498, 23)**. Turn around on the junction and drive back to stock pavement. The outgoing branches terminate at recorded construction edges. Cross from pavement to shoulder on both sides near **(8292, −1623)**.

Record ground contact, visible seams, tire drop, texture loading and any flicker at walking and driving speeds. Leave drawing range, return from both directions, cold-load and reload at the site. Compare the same approach and camera settings with the disposable baseline and verify the existing Anne–Argal and CM03 controls. [Deployment and rollback](ENGINE_CAPACITY_AND_DEPLOYMENT.md)
