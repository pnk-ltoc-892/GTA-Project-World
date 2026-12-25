# Asset Reusability Audit

**Audit Date:** 2026-12-13  
**Source Database:** [asset_registry.sqlite](../analysis/asset_registry.sqlite) (read-only)  
**Machine-Readable Summary:** `asset_reusability_summary` in [whole_world_gap_audit.sqlite](../analysis/whole_world_gap_audit.sqlite)  
**Policy Constraint:** Existing game assets are the default construction method. **No new models, meshes, or textures may be created without explicit owner approval.**

---

## 1. Asset Registry Inventory (67,256 Profiles)

| Category | Total Profiles | Candidate | Review | Excluded | Usage Rows | Notes & Primary Reuse Role |
|---|---:|---:|---:|---:|---:|---|
| **environment** | 28,802 | 0 | 28,800 | 2 | — | Vegetation (`9,601`), miscellaneous (`17,529`), water (`1,001`), decorative (`506`), street furniture (`163`). |
| **support** | 19,847 | 0 | 0 | 19,847 | 19,862 LOD deps | LOD support meshes (`lod_dependency`); excluded from direct placement, required for LOD pairing. |
| **building** | 6,042 | 1,077 | 3,918 | 1,047 | — | Commercial (`1,557`), unspecified (`1,287`), parking (`969`), residential (`687`), industrial (`519`), high-rise (`441`), public (`313`), landmark (`23`). |
| **road** | 5,729 | 26 | 5,703 | 0 | — | Unspecified (`4,080`), sidewalk (`997`), bridge (`435`), junction (`127`), ramp (`52`), shoulder (`14`), curve (`10`), straight (`4`). |
| **terrain** | 3,678 | 0 | 3,678 | 0 | — | Unspecified (`1,417`), coastal (`1,150`), cliff (`650`), hill (`344`), flat (`116`), slope (`1`). |
| **population** | 3,158 | 0 | 0 | 3,158 | — | Pedestrian (`1,687`) and vehicle (`1,471`) assets; excluded from static world placement. |
| **Total** | **67,256** | **1,103** | **42,099** | **24,054** | **145,984** | **1,463** regional/zone `style` profiles; **0** rows in `correction` table. |

---

## 2. Reusable Asset Mapping by Missing Element

### A. Roads, Highways & Junctions (`5,729` road profiles)
- **Available Stock Assets:** `road/junction` (127), `road/bridge` (435), `road/ramp` (52), `road/sidewalk` (997), `road/shoulder` (14), `road/curve` (10), `road/straight` (4), plus regional road dictionaries (`argalcode`, `njroad2clean`, `phx_middle`/`phx_pave`, `wb_rd1`/`wb_pave1`, `vclroad81`/`vclroad113`, `redl_road77`, `cors_road22`, `wk_road14`/`15`).
- **Constraints & Qualification Rules:**
  - Rigid stock road modules must match both **render (DFF)** and **collision (COL)** across the full span (Anne–Argal Phase 8 rejected 3 shortlisted modules due to seam mismatch).
  - Mixed models containing `ws_traintrax1` or rail textures (**125** placements in `rail-inventory.json`) must be excluded from vehicle road junctions.
  - Vertex day/night lighting must be interpolated from local donor meshes (verified in `a43b3043...` crossing lighting revision).
- **Previous In-Game Verification:** Confirmed on RDREG03 (`redl_road77` eastern join), 11 stock junction repairs (Regions 6, 11, 12, 25, 26, 27), and Anne–Argal South deck.

### B. Terrain, Embankments & Block Ground (`3,678` terrain profiles)
- **Available Stock Assets:** `terrain/coastal` (1,150), `terrain/cliff` (650), `terrain/hill` (344), `terrain/flat` (116), `terrain/unspecified` (1,417), and regional stock ground textures/surfaces (`grasslong256`, `vclgrassu25` surface 10, `CordilleraS` `lm_sand` surface 74, `phx_pave`, Region 23 `sanewland105`/`112` grass, Region 25 prairie dry grass).
- **Constraints & Qualification Rules:**
  - Reuse existing TXDs and collision surface IDs; split terrain into 250-unit cells / quarter-cells with shared boundary vertices (8% max grade budget for standard transitions; retaining structures required where slopes exceed 50%).
  - Preserve **16-bit COL3 model ID** compatibility; reserve IDs in `54500–54999` (supplemental) and `55000–55999` (primary, exhausted).
- **Previous In-Game Verification:** Confirmed across 17,706 full cells + 3,749 quarter pieces (including Rose City, Independence, RDREG03, RDREG04, Liberty City, Region 23, Region 25) and 9 block-ground fills (Vice City G, Jackalope K/north plaza/underpass/rail bank).

### C. Bridges & Grade-Separated Crossings (`435` bridge profiles)
- **Available Stock Assets:** `road/bridge` (435) and `road/ramp` (52), including verified Liberty City (`kyarchbrdge`, `lc_comnbtmrd3d`) and Las Venturas (`vegasWedge01`) spans.
- **Constraints & Qualification Rules:**
  - Preserve indexed water polygons (`water` table: 2,025 polygons) and maintain >=10 units vertical clearance over water for flat infill (`DECISIONS.md` D17) or full bridge-pier support for crossings like RDREG03 western water record `631`.

### D. Urban Buildings & Street Furniture (`6,042` building + `28,802` environment profiles)
- **Available Stock Assets:** `1,077` pre-screened `candidate` buildings (443 commercial, 194 high-rise, 153 parking, 145 residential, 75 public, 59 industrial, 8 landmark) plus `3,918` `review` buildings and `1,463` measured zone `style` profiles (recording building density, height distributions, repeated building keys, and 50-unit neighbor co-occurrence).
- **Constraints & Qualification Rules:**
  - Every placement requires verified ground collision, accessible street frontage, zero overhang into exclusions, and resolved `lod_dependency` (`19,862` rows).
- **Previous In-Game Verification:** Confirmed on CM03 stock building `111261` (400 sq unit parcel).

---

## 3. Reusability Bottlenecks to Resolve
1. **`correction` table has 0 rows:** Ambiguous bindings (4,761 placements in `project_eagle_world.sqlite`) and diagnostic warnings (566 rows) have not yet been systematically resolved in `asset_registry.sqlite`.
2. **Capacity & ID Headroom:** Primary pool `55000–55999` is exhausted (1,000 IDs); supplemental `54500–54999` has active allocations. Streaming limits (`2,048 MiB`, `3,000` handles, `15,000` visible LOD pointers, `512` IMG slots, `2,560` binary IPL slots) require per-region budget tracking before bulk urban/road expansion.
