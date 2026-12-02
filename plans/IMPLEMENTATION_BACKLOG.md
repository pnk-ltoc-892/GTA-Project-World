# Phase 4–14 implementation backlog

Work proceeds in bounded regions. Dependencies below identify the evidence each phase consumes. Later phase designs describe required outputs and acceptance gates; thresholds, runtime capability and format choices remain open until the named trials pass.

| Phase and spec | Depends on | Delivery gate |
| --- | --- | --- |
| [4 · Asset intelligence](PHASE_04.md) | Existing v1 index and Phase 3 | Cached registry, catalogue queries, reviewed corrections and Inspector browser. |
| [5 · Logical road reconstruction](PHASE_05.md) | 4 | Layered evidence, topology checks, reviewed isolation and approved logical target revision. |
| [6 · Integrated proof of concept](PHASE_06.md) | 4–5 | One approved, seam-checked site. Deterministic export and reversible working copy validated. Live usability and surrounding-route checks remain open. |
| [7 · Physical surfaces](PHASE_07.md) | 5–6 | Supported, protected, seam-continuous terrain/road preview over two chunk owners. |
| [8 · First staged repair](PHASE_08.md) | 5–7 plus registration experiment | Approved single-site working-copy trial, successful crossing, reload and measured restoration. |
| [9 · Districts and parcels](PHASE_09.md) | 4–7 for planning, 8 for promotion | Valid buildable footprints with street frontage and explicit open land. |
| [10 · Buildings and environment](PHASE_10.md) | 5, 7, 9 | Supported asset placements, protected clearance and deterministic boundary behavior. |
| [11 · Navigation](PHASE_11.md) | 6–8, 10 for developed blocks | Surface-linked directed routes by mode. Each binary writer and live mode has its own qualification gate. |
| [12 · Population](PHASE_12.md) | 8, 10–11 | Verified group bindings, reachable spawns, measured zone transitions and pool headroom. |
| [13 · Region acceptance](PHASE_13.md) | 8–12 | Connected tested itinerary with region budgets, regression evidence and successful rollback. |
| [14 · GIS import](PHASE_14.md) | 13 | Licensed test region, calibrated transform, held-out control accuracy and repeatable regional preview. |

## First developer assignment

Use the [Anne–Argal working-copy trial](../docs/ANNE_ARGAL_TRIAL.md) to close the Phase 6 gameplay checks. The Phase 7 two-chunk seam exercise follows the single-site trial. Phase 8 expands runtime acceptance and recovery coverage.

## Decisions gated by experiments

Select a surface decoder variant after inspecting the candidate assembly. Select terrain and road tolerances after measuring the controls. Select the patch registration path after the loader experiment. Treat FLA4, GPS, water, radar and population export as independently qualified capabilities. Bind production density and streaming caps to the region trial. Select an external CRS and vertical transform only when Phase 14 has actual source data and controls.
