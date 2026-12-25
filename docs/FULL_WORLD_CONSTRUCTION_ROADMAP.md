# Full-World Construction Roadmap (Revised Technical Review)

> **Superseded on 2026-12-25 by [roadmap.md](roadmap.md).** Kept for its technical detail.

**Prepared:** 2026-12-13  
**Status:** Revised for Owner Review (No world construction or working-copy edits authorized yet)  
**Definitive Objective:** Complete the entire Project Eagle world on `analysis/phase6_working_game/`, using the Hypothetical Map as the target reference and the actual installed game files as the source of existing geography and assets. Reuse existing buildings, terrain, roads, railway pieces, bridges, props, and other assets. Do not create new assets from scratch. Preserve already-developed cities, existing geography, and Bullworth's (`BLW01`, region 14) intentional isolation.

---

## Dependency Graph (System Ordering)

```mermaid
flowchart TD
  S0[Stage 0: Baseline Integrity, ACL & Viewer Layers] --> S1[Stage 1: Whole-World Conflict, Rail & Asset Qualification]
  S1 --> S2R[Stage 2A: Primary Roads & Bridges - Regional Batches]
  S1 --> S2T[Stage 2B: Railway Infrastructure - Dedicated Stage]
  S2R --> S3[Stage 3: Dry Terrain, Transitions & Retaining Structures]
  S2T --> S3
  S3 --> S4[Stage 4: Urban District Infill & Stock Building Assembly]
  S2R --> S5[Stage 5: Navigation, Traffic, Population, Streaming & Release]
  S2T --> S5
  S3 --> S5
  S4 --> S5
```

*Ordering rationale:* Primary roads, bridges, and railway alignments lock corridor and track-bed elevations in coordinated batches; terrain grades to locked road/bridge/track-bed edges; urban parcels and stock buildings place only on collision-verified terrain with street frontage; navigation, traffic, train operation, and population compile last against finalized physical surfaces.

---

## Stage-by-Stage Execution Plan

| Stage | Scope & Dependencies | Key Deliverables | Verification Requirements | Est. Complexity |
|---|---|---|---|---|
| **Stage 0 · Integrity, ACL & Viewer** *(Implemented — awaiting review)* | Independent baseline (`working_copy_sha256_baseline.json`, `pe_baseline_verify.py`, `pe_world_view.py`). | 1. Diagnose `prototype_anne_argal` ACL blocker.<br>2. Enforce `working_copy_sha256_baseline.json` in `pe_prototype_patch.py` without altering historical receipts.<br>3. Add 3 independent layers (`Grounded: Original Physical`, `Grounded: Cumulative Installed`, `Hypothetical: Target Blueprint`) + `Compare` mode to `WorldWindow`. | • Unit tests pass (`pe_baseline_verify` + existing suite; 2 ACL-blocked tests flagged for elevated owner ACL reset).<br>• `730/730` working-copy files hash-verified.<br>• Viewer benchmarked and renders all 3 layers without altering `project_eagle_world.sqlite`. | **Low** |
| **Stage 1 · Conflict, Rail & Asset Qualification** | Depends on Stage 0. Queries `project_eagle_world.sqlite`, `asset_registry.sqlite`, `construction_backlog.json`. | 1. Classify `12,313` water/radar conflict cells (`103.45M` sq u) and `462` deferred components.<br>2. Separate `591` rail placements (`125` `road`-tagged) + resolve `97962`.<br>3. Populate `asset_registry.sqlite` `correction` table for `26,282` issue-flagged placements and qualify `42,099` `review` profiles. | • Zero rail faces in vehicle road queue.<br>• Every reusable candidate verified for DFF+COL bounds, LODs, and 16-bit COL3 ID headroom.<br>• Budget report for IMG (`512`), binary IPL (`2,560`), and ID pools (`54500–54999`). | **Medium** |
| **Stage 2A · Primary Roads & Bridges (Regional/Corridor Batches)** | Depends on Stage 1. Divided into **independently verifiable regional/corridor batches** using stock road/bridge/ramp assemblies (`5,729` road profiles, `435` bridges). | 1. Complete RDREG03 western approach (B3) over water record `631` to `cors_road22`.<br>2. Resolve the **`8,478` unique primary-route pairs** (`119,115.68` XY u; `170` installed) as the priority subset of the **`150,370`-pair** (`1,873,879.19` XY u) full logical road graph, plus `71` survey leads and `83` bounded junction leads (incl. Region 6 `fla4:1651:142`).<br>3. Preserve Bullworth (`BLW01`) isolation. | • Paired DFF+COL seam traces (<0.008u gap, zero overlap).<br>• **Provisional** 10-unit vertical water-clearance margin (for flat infill) and **provisional** 8% max grade — must be qualified per site against actual stock bridge/road assets and in-game tests.<br>• Dry-run + scratch rollback + baseline update + in-game traversal. | **High** |
| **Stage 2B · Dedicated Railway Infrastructure Stage** | Depends on Stage 1; coordinated in elevation with Stage 2A & Stage 3. **Railways must never be processed as vehicle roads.** | 1. Complete existing railway inventory (`591` placements, `144,294` tris) and grounded-vs-hypothetical railway comparison.<br>2. Identify missing track sections and prepare track-bed terrain.<br>3. Build/repair railway bridges, crossings, and grade-separated clearances (e.g., Jackalope `85374`/`85376`/`85400`/`85402`). | • Separate rail-clearance & track-continuity verification (zero vehicle-road overlap).<br>• Paired DFF+COL support under all track sections.<br>• In-game train operation & crossing testing. | **High** |
| **Stage 3 · Dry Terrain, Transitions & Retaining (B5)** | Depends on Stages 2A & 2B (grades to locked road, bridge, and track-bed elevations). | 1. Close `4,177,317.82` sq u of `remaining_missing_xy` and `1,707,031.25` sq u of `corridor_xy` (led by Regions 23, 22, 25, 0, 27, 8).<br>2. Complete Jackalope `arena-north.json` retaining treatments (slopes >50%).<br>3. Resolve shoreline/material boundaries. | • Shared boundary vertices across adjacent 250u cells.<br>• **Provisional** 8% grade budget (or qualified stock retaining walls where steeper), validated against actual assets and in-game ground contact.<br>• Zero water-polygon incursion; dry-run + rollback + baseline update. | **High** |
| **Stage 4 · Urban District Infill (Phases 9–10)** | Depends on Stages 2A & 3. Uses `1,077` `candidate` + qualified `review` stock buildings & `1,463` `style` profiles. | 1. Multi-block infill in Vice City (`G`), Cottonmouth (`CM02`/`CM03`), Jackalope, Carcer City, etc.<br>2. Preserve all developed cities; zero new models/textures without explicit owner approval. | • Verified ground collision under every footprint.<br>• Accessible street frontage & zero exclusion overhang.<br>• Resolved `lod_dependency` (`19,862` rows) + in-game streaming check. | **High** |
| **Stage 5 · World Logic, Population & Release (Phases 11–13)** | Depends on Stages 2A, 2B, 3 & 4. Integrates `fla4`/`PECore` paths & regional population files. | 1. Align vehicle, pedestrian, and train nav nodes with all built surfaces.<br>2. Supply regional `cargrp`, `pedgrp`, `popcycle` files (eliminating default fallbacks).<br>3. Full-world release reconciliation across all 23 region groups, 73 `type=3` zones, and unzoned land. | • Active vehicle/pedestrian/train routing & traffic spawning.<br>• Cross-region streaming, save/reload, and full-stack rollback verification.<br>• Actual missing land = `0`, while explicitly preserving intentional water (`water`) and intentional open space (`other`/`protected`). | **Very High** |

---

## Clarifications Recorded per Owner Review
1. **Primary-Route Subset vs. Full Logical Graph:** The `8,478` unique primary-route pairs (`119,115.68` XY u; `170` installed) represent the inter-regional/anchor highway backbone extracted from the `150,370`-pair (`1,873,879.19` XY u) full logical road graph (`road_target_7d5336...json`). Both are tracked; primary routes are built first in Stage 2A, followed by secondary/local connectors.
2. **Provisional Engineering Thresholds:** The `8%` terrain grade limit and `10-unit` vertical clearance over water (`DECISIONS.md` D17) are **provisional** design thresholds and must be qualified against actual stock assets and in-game tests at each site.
3. **Completion Criteria Distinction:** Completion requires `0` unverified `remaining_missing_xy` and `0` unresolved `corridor_xy`, while explicitly preserving intentional water (`1,803.66M` sq u) and intentional open/protected space (`other` / `protected`).
