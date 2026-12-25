# Whole-World Grounded-vs-Hypothetical Gap Assessment

**Audit Date:** 2026-12-13  
**Git Baseline:** `phase/9-urban-generation` @ `9e241fd7ccbb1ae0f477aefa1d8c46d3d9ee0bfd`  
**Machine-Readable Outputs:**
- [whole_world_gap_audit.sqlite](../analysis/whole_world_gap_audit.sqlite) (`region_gaps`, `zone_gaps`, `asset_reusability_summary`, `working_copy_sha256_baseline`)
- [whole_world_regional_gap_summary.json](../analysis/whole_world_regional_gap_summary.json)

---

## 1. Two Independent Geographic Datasets

### A. Grounded Physical World
1. **Original Game Index ([project_eagle_world.sqlite](../analysis/project_eagle_world.sqlite)):**
   - Verified to represent **strictly the original `game/` installation**: `0` `pew_*` rows in `manifest`, `0` placements with `model_id` in `54500–55999`, all `manifest` paths under `game/`.
   - Contains **145,984** placements (`other` 91,306, `vegetation` 35,159, `road` 8,626, `building` 6,319, `terrain` 4,283, `bridge` 286, `placeholder` 5), **63,178** IDE definitions, **56,024** mesh records, **41,557** colliders, **2,025** water polygons, and **1,711** zones (**73** `type=3` authored region/city zones).
   - **Critical rule:** `project_eagle_world.sqlite` does **not** include any Phase 6–9C cumulative construction batches.
2. **Cumulative Working Copy (`analysis/phase6_working_game/`):**
   - Adds **37 `pew_*` directories** and **744 `pew_`/pilot registration lines** in `data/gta.dat` (1,388 total lines) on top of the original game.
   - Adds **17,706** full interior terrain cells + **3,749** quarter-cell pieces (`72,825,195.31` sq units across 605 batches), **9** block-ground models (`39,628.61` sq units in receipt / `39,632.07` in backlog), **11** stock junction repairs (`5,302.46` sq units), **3,023.58** XY units of RDREG03 road (177 graph pairs), the Anne–Argal South Phase 7–8 corridor (`80.71` road units + `323.40` terrain sq units), and the CM03 Phase 9 stock building (`111261`).

### B. Hypothetical Target World
- **Radar Blueprint:** `game/S&S/Cdimages/default/radar.img` — **9,216** DXT1 tiles (`96 × 96` grid, `500.0 × 500.0` units per tile, `48,000 × 48,000` world extent, `256 × 256` px/tile = `1.953125` game units/px). Orientation calibrated `east_x_north_y` (`5,064 / 5,075` land-hit calibration samples in `meta.radar`). Projection implemented in `RadarGrid` ([pe_world_radar.py](../tools/pe_world_radar.py)).
- **Published Logical Road Network:** [road_target_7d5336284688fc1e14f0f03f769dde0f5969858fd7b7566ee8b016206ff43aaa.json](../analysis/road_target_7d5336284688fc1e14f0f03f769dde0f5969858fd7b7566ee8b016206ff43aaa.json) — **147,175** nodes and **300,739** directed edges (**150,370** unique intervals totaling `1,873,879.19` `road_target_xy`), with Bullworth (`BLW01`, region 14) intentionally isolated.
- **Design Reference Rule:** Radar tiles and the logical road graph define the *intended* geography and connectivity; neither is treated as proof of existing physical geometry.

---

## 2. Whole-World Spatial Comparison (24 Region Entries / 73 Authored Zones)

| Region | Name | Zones | Orig Objects | Gen Terrain (sq u) | Remaining Missing (sq u) | Corridor (sq u) | Conflict (sq u) | Primary Pairs / Stock Contacts | Classification |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | Unzoned frame | 0 | 0 | 5,017,578.1 | 392,578.1 | 0.0 | 12,859,375.0 | 0 / 0 | Major Unbuilt Terrain & Corridor Deficit |
| 1 | Los Santos | 2 | 13,393 | 0.0 | 0.0 | 0.0 | 914,062.5 | 0 / 1 | Developed/Preserved with Local Infill Gaps |
| 2 | San Fierro | 3 | 6,282 | 0.0 | 0.0 | 0.0 | 1,378,906.2 | 438 / 393 | Primary Route & Transition Deficit |
| 3 | Las Venturas | 1 | 9,553 | 0.0 | 0.0 | 0.0 | 570,312.5 | 199 / 122 | Primary Route & Transition Deficit |
| 4 | Desert | 1 | 1,419 | 0.0 | 0.0 | 0.0 | 507,812.5 | 416 / 219 | Primary Route & Transition Deficit |
| 5 | Liberty City | 5 | 8,172 | 2,929.7 | 976.6 | 0.0 | 4,851,562.5 | 2,292 / 1,710 | Primary Route & Transition Deficit |
| 6 | Vice City | 4 | 12,734 | 0.0 | 0.0 | 0.0 | 14,765,625.0 | 1,547 / 1,291 | Primary Route & Transition Deficit |
| 7 | Rose City | 1 | 3,496 | 11,718.8 | 0.0 | 0.0 | 726,562.5 | 884 / 499 | Primary Route & Transition Deficit |
| 8 | Carcer City | 5 | 9,990 | 2,055,664.1 | 174,804.7 | 3,906.2 | 4,863,281.2 | 1,330 / 1,152 | Major Unbuilt Terrain & Corridor Deficit |
| 9 | Cheyenne / Frostwater | 13 | 2,894 | 2,353,515.6 | 80,078.1 | 0.0 | 5,222,656.2 | 730 / 578 | Primary Route & Transition Deficit |
| 10 | Independence | 8 | 2,737 | 6,835.9 | 976.6 | 0.0 | 2,214,843.8 | 1,339 / 1,162 | Primary Route & Transition Deficit |
| 11 | Jackalope | 7 | 2,024 | 155,273.4 | 47,851.6 | 0.0 | 3,917,968.8 | 383 / 287 | Primary Route & Transition Deficit |
| 12 | Cottonmouth | 5 | 6,133 | 1,223,632.8 | 69,335.9 | 0.0 | 4,628,906.2 | 1,531 / 1,219 | Primary Route & Transition Deficit |
| 13 | Upstate Liberty | 5 | 9,861 | 2,187,500.0 | 74,218.8 | 15,625.0 | 6,304,687.5 | 1,840 / 1,527 | Primary Route & Transition Deficit |
| 14 | Bullworth | 1 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 / 0 | Intentionally Isolated (Bullworth - Preserved) |
| 15 | Region 15 | 4 | 1,778 | 74,218.8 | 11,718.8 | 0.0 | 2,421,875.0 | 793 / 408 | Primary Route & Transition Deficit |
| 16 | Region 16 | 1 | 1,419 | 0.0 | 0.0 | 0.0 | 0.0 | 416 / 219 | Primary Route & Transition Deficit |
| 22 | Region 22 | 1 | 7,047 | 18,745,117.2 | 458,007.8 | 0.0 | 8,472,656.2 | 636 / 332 | Major Unbuilt Terrain & Corridor Deficit |
| 23 | Region 23 | 1 | 542 | 24,568,761.1 | 2,111,888.1 | 1,546,875.0 | 7,875,000.0 | 1,398 / 1,098 | Major Unbuilt Terrain & Corridor Deficit |
| 24 | Region 24 | 1 | 4,108 | 17,578.1 | 1,953.1 | 0.0 | 3,773,437.5 | 383 / 287 | Primary Route & Transition Deficit |
| 25 | Region 25 | 1 | 14,436 | 12,471,679.7 | 438,476.6 | 0.0 | 8,128,906.2 | 643 / 467 | Major Unbuilt Terrain & Corridor Deficit |
| 26 | Region 26 | 1 | 23,401 | 408,203.1 | 25,390.6 | 0.0 | 3,800,781.2 | 1,547 / 1,291 | Primary Route & Transition Deficit |
| 27 | Region 27 | 1 | 3,896 | 2,623,046.9 | 244,140.6 | 140,625.0 | 4,300,781.2 | 561 / 425 | Major Unbuilt Terrain & Corridor Deficit |
| 28 | Region 28 | 1 | 18,972 | 943,359.4 | 44,921.9 | 0.0 | 945,312.5 | 1,029 / 756 | Primary Route & Transition Deficit |

### Gap Taxonomy Summary
- **Existing & Complete / Preserved:** Core developed cities (Los Santos, San Fierro, Las Venturas, Liberty City, Vice City, Bullworth) and 17,706 full + 3,749 quarter installed terrain cells (`72.83M` sq units).
- **Missing Terrain (`remaining_missing_xy = 4,177,317.82` sq u):** Concentrated in Region 23 (`2.11M`), Region 22 (`458k`), Region 25 (`438k`), Unzoned frame (`393k`), Region 27 (`244k`), and Carcer City (`175k`).
- **Missing Roads & Junctions:** Out of 150,370 published intervals, `48,324` have 0 stock road-end contacts and `1,999` have 1-end contact; on primary anchor routes, `8,478` unique pairs (`119,115.68` XY units) have `170` installed pairs and `71` active survey leads (plus 83 bounded / 1,711 unresolved junction leads).
- **Missing / Unverified Railway Infrastructure:** `591` exterior placements (`144,294` triangles; `125` misclassified as `road`), `1` unresolved (`placement 97962`), and `0` verified active train routes.
- **Missing Bridges & Water Crossings:** `286` stock bridge placements exist; key unbuilt crossings include RDREG03 western approach over water record `631` and unbounded primary-route ends in Regions 3, 4, 5, 13, 16, and 22.
- **Incomplete Terrain & Shoreline Transitions:** `462` deferred region components and `12,313` water/radar conflict cells (`103,445,312.5` sq units `conflict`). **Radar/water disagreements are retained as uncertain/conflicting evidence—never classified as physical terrain deficits without independent surface & water verification.**
- **Missing Urban Development & World Logic:** `9` block-ground fills and `1` CM03 stock building installed; multi-block urban infill, `fla4`/`PECore` path alignment, and regional `cargrp`/`pedgrp`/`popcycle` files (currently falling back to defaults) remain open.

---

### 3. World Viewer Integration Proposal (`tools/pe_world_view.py`)
Extend `WorldWindow` ([pe_world_view.py](../tools/pe_world_view.py)) additively without modifying or replacing existing layers (`Radar tiles`, `Water polygons`, `Vehicle path network`, `draw_coverage`, `draw_objects`, `draw_zones`):

1. **Add Three Independent Layer Toggles** in `WorldWindow.layers` (checked via `self.active(name)` inside `redraw()`):
   - **`Grounded: Cumulative Installed`** — Reads `analysis/whole_world_gap_audit.sqlite` (`working_copy_sha256_baseline` / `installation_receipt.json` footprints) and renders installed `pew_*` terrain cells, block-ground fills, junction repairs, and RDREG03 road pairs in a distinct overlay color (`#4fd1c5`, dashed/hatched), separate from the original `game/` objects in `project_eagle_world.sqlite`.
   - **`Hypothetical: Target Blueprint`** — Renders the published `road_target` primary/secondary alignments (`road_target_7d5336...json`) and `zone` (`type=3`) target boundaries alongside `Radar tiles`, clearly labeled as design intent.
   - **`Gaps: Deficit & Conflict Map`** — Renders `region_gaps` / `zone_gaps` and cell-level `remaining_missing_xy` (amber), `corridor_xy` (orange), `conflict_xy` (magenta, explicitly marked *unverified water/radar disagreement*), and `rail-inventory.json` rail-only exclusions (cyan) from [whole_world_gap_audit.sqlite](../analysis/whole_world_gap_audit.sqlite).
2. **Inspector Details Pane Integration:** When clicking a zone or cell in `pick_at()`, append grounded vs. hypothetical vs. gap counts from `whole_world_gap_audit.sqlite` below the existing `region_summary` readout, keeping `project_eagle_world.sqlite` untouched.
