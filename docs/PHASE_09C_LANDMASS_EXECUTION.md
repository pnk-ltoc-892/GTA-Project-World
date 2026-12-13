# Phase 9C · Full landmass execution

**11 December production release.** The 17,706 full dry cells and 3,749 quarter cells now cover 72,825,195.31 square units with render and collision. The quarter cells occupy part of 1,670 additional reporting cells. Each quarter retains the parent triangle's elevation plane and clears the same 15.625-unit buffer for roads, water, native radar and stock geometry. Two gameplay observations on this release cover Liberty City ground contact and an RDREG03 seam crossing. [Coverage map](../analysis/phase9c_terrain_quarters/de5f1587e45d587345a65eab5ec56716feb6434668fa09bcb0c292d00285547b/releases/605/terrain-coverage.svg) · [Results](../TEST_RESULTS.md)

**10 December production release.** Of the 19,730 screened missing-land cells, 17,706 contain complete serialized dry-interior surfaces on the disposable installation. The index, published road graph, native radar pixels, water faces, protected placement bounds, LOD reservations and active road geometry were checked before expanding a cell near a boundary. The 536 batches use 500 shared models and 35,412 placed collision triangles. Whole-landmass execution and validation remain partial. [Release receipt](../analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/installation_receipt.json) · [Coverage map](../analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/terrain-coverage.svg)

**Partial execution · 2026-12-05.** The 455-batch dry-interior release installed 14,044 cells. The game supplied player positions at 13 sampled locations. Cumulative road construction has since extended the western RDREG03 approach. Use the live ledger for remaining land, shoreline conflicts and unqualified road intervals. [Current release and work queue](../plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md) · [Field results](../analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/455/91c32c499218baf5958f8e2d99181f60e16206831c3a8b9ccab7340c370fb78b/runtime/field_coverage.json)

| Stage at the 3 December road checkpoint | Result at that revision |
| --- | --- |
| Architecture and specification | Corrective construction, elevation, corridor, capacity and release policies published. |
| Generator implementation | Regional generation, serialized road/terrain joins and independent scope validation exercised on B1. Multi-batch and arbitrary-boundary promotion remain open. |
| Prototype validation | Existing Anne–Argal/CM03 gameplay evidence preserved. B1 has offline geometry and dependency validation. |
| Full-scope generation | Partial. The cumulative installation contains 35 terrain and 29 pavement models. |
| Export and integration | Six installed paths verified. The western leg passed rollback and reapply on the disposable copy. Whole-landmass export remains open. |
| Actual in-game validation | The eastern connection and western leg each reached world initialization. Site traversal, local behavior, streaming return, and reload remain open. |

## Historical preflight before corrective construction

| Stage | Phase 9C status |
| --- | --- |
| Architecture and specification | Execution requirements, approved inputs and validation gates documented. |
| Generator implementation | Phase 9B regional batch engine is available. Production scope validation and generalized deployment recovery remain open. |
| Prototype validation | Earlier Anne–Argal terrain was confirmed in game. Phase 9B fixture results remain offline evidence. |
| Full-scope generation | Blocked before chunk planning. A map-derived polygon file and full-frame sample census are available. Confirmed missing-surface polygons, exclusions and elevation anchors remain incomplete. |
| Export and integration | Full-landmass patch pending. Resource allocation and staging require a validated coverage ledger. |
| Actual in-game validation | Pending. Existing gameplay evidence covers the earlier approved sites. |

## Coverage report

Areas are horizontal projections in square game units. The map uses all 9,216 installed radar tiles. Turquoise marks 250-unit index cells containing terrain bounds evidence. Cells may include water, holes, overlapping elevations or partial coverage. Uncolored cells can contain terrain classified under another category. Indexed water and radar coastlines remain survey evidence.

| Required measure | Result |
| --- | --- |
| Total intended landmass area | Unknown. Inferred radar land outside indexed water represents 253,476,562.5 units² on the 62.5-unit survey grid. The raster classification needs shoreline and water-conflict reconciliation before it can establish a construction area. |
| Existing valid terrain area | Unknown. There are 2,569 exterior non-LOD terrain-classified placements and 1,887 terrain evidence cells. Of those placements, 2,342 have both indexed hulls and no flagged binding issue. Verified area requires level-specific render and collision coverage. |
| Required missing terrain area | Unknown. Requires approved polygons and a qualified surface search. |
| Successfully generated terrain area | 0 in Phase 9C. The earlier Anne–Argal shoulders occupy 323.397 units². |
| Validated collision-supported terrain area | 0 newly validated in Phase 9C. The whole-world measurement remains unavailable. |
| Remaining ungenerated area | Unknown pending the missing-terrain calculation. |
| Total planned chunks | Unknown pending approved polygons, grading continuity and capacity limits. |
| Successful and failed chunks | 0 successful, 0 failed, 0 started. Scope qualification blocked scheduling. |
| Engine resource usage | 0 new IDs, IMG slots, IPL slots, COL members, triangles and staged bytes. Whole-world peak streaming demand is unmeasured. |

[Full-map before and after status](../analysis/phase9c_landmass/Full-Landmass-Before-After.png) · [Coverage and remediation queue](../analysis/phase9c_landmass/coverage.json) · [Baseline definitions](WORLD_COVERAGE_BASELINE.md)

The read-only pass checked terrain index candidates for all 72 authored map zones across 23 region groups. The JSON records source zone IDs, bounds, candidate counts and blockers. Zone boxes are overlapping search envelopes. Unzoned areas and indexed coordinate outliers also need a disposition. All current entries await scope qualification.

## Map-derived landmass and physical survey

The GeoJSON contains disjoint survey rectangles in local Project Eagle XY. It uses all 9,216 radar tiles and their calibrated frame. A five-level RGB tolerance around the observed perimeter water color marks water-like samples. The survey compares the remaining samples with the indexed water polygons. Samples with conflicting water are retained in the evidence atlas and excluded from the candidate land file. The original source installation supplies the DFF and COL data. Existing pilot assets are recorded separately. [Landmass polygon file](../analysis/phase9c_landmass/inferred_landmass.geojson) · [Atlas image](../analysis/phase9c_landmass/Landmass-Survey-Atlas.png) · [Machine-readable survey](../analysis/phase9c_landmass/atlas_report.json)

| Survey measure | Result |
| --- | ---: |
| Terrain candidates intersecting sample locations | 1,763 |
| Candidates with both mesh layers decoded | 1,540 |
| Candidates with unresolved binding or decode | 223 |
| Sample centers with matching render and collision heights within 0.15 units | 5,920 |
| Occupied or unresolved sample centers | 35,828 |
| Sample centers without a terrain hit or occupied bounds | 23,142 |
| Radar land signals overlapping indexed water | 12,313 |
| Exterior placements originating outside the radar frame | 1 |

The four leads with three immediately adjacent matched samples received finer surveys. At each, 169 interior probes and 34 probes per edge compared the heights of actual render and collision triangles. No tested cell had support along its full boundary. One lead had zero terrain hits at all interior and perimeter probes. Nearby matches had suggested terrain there at the coarser spacing. These four records remain site-level survey leads. The mapped cells and their area describe sample classifications. Connected missing areas, their intended elevations and valid joins still need terrain and road evidence. [Four-site evidence](../analysis/phase9c_landmass/strongest_gap_leads.json)

Reproduce the atlas with `C:\msys64\ucrt64\bin\python.exe -B tools/pe_landmass_atlas.py --samples-per-tile 8` from the workspace. Positive geometry evidence uses paired source records for a single transformed placement. Unknown bindings and other occupied exterior assets remain protected from inferred fill.

## Remediation and execution order

| Blocker | Required input or acceptance result |
| --- | --- |
| L1 · Landmass scope | Use the inferred file to drive review. Resolve radar/water conflicts, shoreline details and outliers. Record reserved land and exclusions, then check the union of owned regions against the final land target. |
| L2 · Physical terrain census | Survey each approved region and halo for level-specific DFF and COL coverage, protected volumes and unresolved bindings. Keep uncertain cells visible. Compute the union of supported ground and the complete missing area inside the approved scope. |
| L3 · Constraints and capacity | Freeze shared elevations and road-attachment rails from reviewed physical profiles. The 150,370 logical anchor pairs supply alignments for review. Establish retained ground contacts, compatible seams and measured headroom for model IDs, IMG, IPL, collision, LOD and streaming. Subdivide, simplify or reuse assets as required. |
| L4 · Release and recovery | Match the full-landmass export against the approved region and chunk inventory. Verify dry-run, apply and rollback of a generalized overlay on a scratch fixture using exact registration and payload hashes before accepting disposable-game deployment. |

Use `world-generate queue`, `world-generate generate --scope terrain` and `world-generate resume` with the same approved plan and checkpoint store. Persist shared elevation constraints with the chunk jobs. Run independent jobs and revisit failures using their coordinates and evidence. Reconcile successful, failed, pending and approved excluded work against the approved terrain ledger. Validate both sides of each seam and compare quantized render and COL support before staging. Render the final after-map from staged geometry and report area and resource deltas. [CLI and plan contract](WORLD_BUILD.md)

## Disposable-game deployment

Deployment needs the full-landmass manifest, an approved disposable-copy baseline, measured resource limits and a verified generalized installer. Dry-run against that copy and confirm the before-hashes, path conflicts and expected pilot registrations. Apply the approved manifest through the journaled installer. Verify every installed path, then record collision, streaming and save/reload results across the affected regions and seams. Verify rollback by restoring the exact pre-patch registration and removing only hash-matched overlay payloads. Check all restored baseline hashes. [Modification rules](../AGENTS.MD#modification-rules) · [Engine constraints](ENGINE_CONSTRAINTS.md)
