# Phase 9A and 9B completion review

**Corrective checkpoint, 2026-12-03.** Phase 9A remains complete as an audit and Phase 9B remains partially complete. RDREG03 now exercises regional generation, independently scoped validation, staged export, disposable dry-run and byte-exact scratch rollback on the real map. Full-world and live runtime criteria remain open. The table below records the earlier audit checkpoint. [Current coverage](REGIONAL_TERRAIN_LEDGER.md) · [Remaining implementation](../plans/PHASE_09C_CORRECTIVE_IMPLEMENTATION.md)

**Phase 9A is complete as a readiness audit.** The audit inventoried the source map, quantified the installed pilots and documented the remaining work. Its completion applies to the audit deliverables. **Phase 9B is partially complete.** The regional engine and staged exporter have offline verification. Full-scope execution is blocked by missing approved coverage inputs, incomplete production qualification and unmeasured streaming capacity. [Phase completion rules](../AGENTS.MD#phase-completion-and-full-world-execution-rules)

| Required stage | Phase 9A · Audit | Phase 9B · Engine |
| --- | --- | --- |
| 1. Architecture and specification | Complete. Readiness audit, capability matrix, baseline, backlog and execution specification delivered. | Complete for the regional batch interface. The plan and survey contracts, dependencies and CLI are documented. |
| 2. Generator implementation | Outside the audit scope. The audit inspected the existing generators. | Partial. Terrain, road and district jobs, stable IDs, source checks and resumable checkpoints exist. Scope validation, production geometry and deployment recovery still need work. |
| 3. Prototype validation | Evidence reviewed for the existing Anne–Argal and Cottonmouth pilots. | Passed offline. The record shows 69 tests, including the legacy prototype regressions, separate geography fixtures and interruption/resume. |
| 4. Full-scope generation | Blocked at audit. Required physical coverage and buildable land were undetermined. | Blocked. The published graph compiled to 150,370 anchor pairs. The ingestion run assigned zero build-qualified dispositions. No approved whole-world generation run or failed-region record exists. |
| 5. Export and integration | Existing pilot deployment verified against seven installed-path hashes. Whole-world export was outside scope. | Partial. The offline two-region batch staged 1,301 models and placements in 45 files. The manifest and payload hashes verify. Integrated deployment and byte-verified rollback remain open. |
| 6. Actual in-game validation | Earlier gameplay at Anne–Argal South and CM03 reviewed. | Pending. The generalized overlay is staged offline. Gameplay evidence covers the earlier pilots. |

[Audit baseline](WORLD_COVERAGE_BASELINE.md) · [Recorded test results](../TEST_RESULTS.md) · [World build workflow](WORLD_BUILD.md)

## Coverage and deployment

| Coverage ledger | Measured result | Remaining work |
| --- | --- | --- |
| Phase 9A inventory | 23 region groups, 72 authored map zones, 71 proposed corridors, 1,123 endpoint leads and 43,930 physical-road review leads. | Confirm the required geography and resolve the leads against surveyed render, collision, water and protection. The total missing terrain, missing road length and developable urban area remain unknown. |
| In-game pilots | Two shoulders cover 323.397 square game units. The Anne–Argal road is 80.710 game units long. CM03 has one stock building. | Installed on the disposable copy with owner-confirmed local gameplay. Whole-world runtime coverage remains open. |
| Phase 9B offline batch | Two fixture regions completed. Zero failed fixture regions in the recorded checkpoint. The source graph was ingested in a separate run. | Full-world failed and unresolved region counts await a qualified plan and run. The fixture package records staging and pending runtime validation. |

The prior progress records correctly limited the gameplay claim to the earlier sites. They did not consistently record all six statuses or distinguish clearly between a package validated within its submitted fixture scope and a validated complete world.

## Review findings and remediation

1. **High · Export checks coverage against the submitted plan.** Graph compilation checks the supplied file digest and Bullworth flag. Export then checks the jobs, regions and edge dispositions present in that submission. The two-region fixture therefore passed with an empty graph and its own manifest. The plan path needs a release check against the approved regional inventory, publication and required features, with explicit reviewed exclusions. A truncated plan or a required deferred corridor should fail full-world release validation. A separately scoped preview should still stage. [Plan compiler](../tools/pe_world_build.py) · [Export validator](../tools/pe_world_build_export.py)
2. **High · The approved full-world inputs and run are outstanding.** Under W1–W2, publish the reviewed region and layer boundaries, protected geometry, and terrain, road and district dispositions. Under W3–W5 and W7, execute every approved unit and retain per-region receipts. Report intended, retained, generated, unresolved and failed coverage by area, length and placement count. Derive the totals from approved source IDs and include the status of each deployment. [Execution specification](../plans/FULL_MAP_EXECUTION_SPECIFICATION.md)
3. **High · Production integration and rollback have no execution evidence.** A baseline backup and restoration instructions are present. W6 still needs a journaled apply and rollback path for generalized packages, capacity checks based on measured free slots and streaming demand, and evidence from fault injection and byte-verified recovery. Complete bridge structures and grade-separated clearance where the approved scope requires them. After approval, load the integrated build on a disposable copy and record route traversal, streaming, save/reload and rollback results under W7. [Engine constraints](ENGINE_CONSTRAINTS.md) · [Execution specification](../plans/FULL_MAP_EXECUTION_SPECIFICATION.md)
