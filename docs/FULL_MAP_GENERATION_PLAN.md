# Full-map reconstruction backlog

The first construction input is a complete world survey keyed to the published graph and a reviewed land-use atlas. Every footprint receives a preservation, generation, intentional-empty, water, or unresolved disposition by level. Construction quantities become measurable as each footprint is qualified. [Machine-readable backlog](../analysis/world_generation_backlog.json) · [Execution contracts](../plans/FULL_MAP_EXECUTION_SPECIFICATION.md)

## Inventory and order

| Work queue | Coverage and immediate action |
| --- | --- |
| P0 · World and outliers | Assign ownership to the entire 48,000-unit frame, including empty cells and separately indexed outliers. Index existing protected geometry first. Resolve coast and inland-water intent before terrain generation. |
| P0 · Regions 1–4 | Los Santos (LA01–02), San Fierro (SF01–03), Las Venturas (Vegas), Desert (DES01). Preserve developed areas and survey their external connections. Review SF01's three placeholder-named observations individually. |
| P0 · Regions 5–8 | Liberty City (LC01–05), Vice City (VC01–04), Rose City (RC01), Carcer City (CC01–03, CC05–06). Use the protected Liberty City bridge as a control. CC02 has only two observed exterior objects and needs an intent and terrain review. |
| P0 · Regions 9–12 | Cheyenne / Frostwater (FW01–13), Independence (IC01–07), Jackalope (JP01–07), Cottonmouth (CM01–05). Trace FW08's sparse frontage and terrain. CM02 and the sampled CM04/CM05 leads have unresolved buildability/access. Protect CM03's installed lot and existing street. |
| P0 · Regions 13–16 | Upstate Liberty (UPS01–05), Bullworth (BLW01), region 15 (RC_CS01–04), region 16 (DE). Inspect UPS03's sparse objects against its vehicle links. Survey local Bullworth needs independently and exclude primary-network connection proposals there. |
| P0 · Regions 22–28 | RDREG02–08. Inventory each intercity route, approach, land plane and water crossing. RDREG07 contains the tested Anne–Argal strip. Carry its approved connections and lamp as locked fixtures in future revisions. |
| P1 · Local context | Overlay all 1,711 source zone records with source file, line, bounds and code. The 72 map zones own survey tickets. Other records supply context. Cross-reference overlapping records to a single build owner. |
| P1 · Road evidence | Qualify 71 proposals, 1,123 degree-one endpoint leads and 43,930 physical review leads. Every record has a stable source ID, XY bounds, observed/polyline length, task and overlapping map boxes. Unzoned records stay in the world queue. Retain legitimate dead ends and allow qualified deficits outside the shortlist. |
| P2 · Construction | Build only approved deficit polygons, required intervals and urban parcels. Prioritize critical links between retained cities, then adjacent supported districts and secondary routes. Order by route dependency, clearance confidence and budget. The full-world ledger includes deferred or unresolved regions with reasons. |

The JSON stores shared work, reusable tools, missing functionality, dependencies, estimates and risks in `policies`; each row selects a policy with `task`. A row priority overrides its policy default. Use the source reports keyed by ID to recover exact vertices and provenance. A box intersection is a search hint. Proposal scores rank geometric plausibility. Neither authorizes construction. Newly surveyed deficits receive new IDs with parent evidence links. [Road evidence](LOGICAL_ROAD_NETWORK.md) · [Regional classifications](REGION_CLASSIFICATION.md)

## Estimating assets and geometry

| Unit of work | Estimation rule after survey | Principal risks |
| --- | --- | --- |
| Terrain chunk | For interior area A and chosen spacing h, estimate about 2A/h² top triangles on a regular grid. Add clipped edges, skirts where justified, collision, LOD, UV/material splits and boundary vertices separately. Test stock fit first. | Narrow shores, caverns, conflicting heights and unresolved coast can invalidate a single elevation surface. |
| Road interval | For length L, section spacing h and k lateral strips, budget roughly 2k × ceil(L/h) deck triangles before joins and structures. Tighten sampling at curves, grades and seams. Count stock module instances independently. | Unknown lane geometry, protection clearance, bridges and interchanges dominate cost. |
| Urban block | Intersect usable polygons with setbacks and access, then count accepted stock placements, unique DFF/TXD/COL families and LOD pairs. Add density by style only after frontage and support checks. | Area alone cannot predict buildings. Duplicate assets share storage but add resident instances. |
| Streaming region | Sum unique dependency bytes across its halo, active instances, sectors, draw distance, collision and LOD transitions. Record typical and peak demand with neighbouring regions active. | Overlapping visibility can exceed pools even when each chunk passes alone. |

The pilot gives a sizing reference of 1,300 terrain triangles across two models and 520 road triangles in one model. The 81,920-byte terrain IMG and the single reused CM03 building are measured examples. Asset counts for unsurveyed regions remain undetermined. Store estimates per qualified task before scheduling it.
