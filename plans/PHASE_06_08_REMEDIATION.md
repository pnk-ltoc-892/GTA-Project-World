# Developer remediation for Phases 6–8

Keep the tested Phase 6 Anne–Argal South package as the runtime control. Carry out the shared fixes and offline regression checks before any new apply. Use a separately approved manifest and copy for every game trial. [Independent review](../docs/PHASE_06_08_REVIEW.md)

## 1. Freeze the patch transaction read set

Addresses S1 for all existing patch schemas. `package()` currently validates bytes which are later read again by `execute`. Preserve the existing installer and journal. Pass verified, immutable payload, backup and evidence bytes through that invocation, or verify and freeze each exact buffer used for a write before publishing registration. Bind the baseline checks to the verified evidence buffer. Under the target lock, recheck the journal, affected paths, expected before state and staged resource hashes before the `gta.dat` switch. Publication must leave the target either in an exact before-state, recoverable known partial state or exact after-state. Keep rollback's protections against unforeseen third-party changes. Bind the approval record to both the target copy identity and exact manifest for future trials.

**Required tests and acceptance.** Inject mutations to payload, evidence and rollback backup after initial validation for schema 2 and at least one later schema. The transaction must abort with a specific finding or write only the originally verified bytes. It must never activate an unverified file. Test interrupted file writes, repeat apply and rollback, working-copy root/aliases, copy mismatch, and recovery without replacing an externally modified file. Existing approved Phase 6 content remains byte-identical. This work needs only scratch fixtures and is required before retrying a real apply.

## 2. Reject degenerate decoded meshes

Addresses S2. The COL3 compressor distinguishes vertex indices but does not measure post-quantization triangle area. Add a 3D area check on the exact signed integer coordinates and a corresponding validation check on decoded render and COL triangles. Keep valid vertical faces. Use the existing local coordinate range and winding policy. Report model and face index on failure.

**Required tests and acceptance.** Cover the collinear compressed triangle in the review, a narrow valid face, a vertical cliff face, and the three actual archives. Their accepted face counts and bytes stay stable. Subsequent builds reject zero-area collision before staging. This depends on existing binary writers/readers and can run alongside item 1.

## 3. Make terrain exclusions and asset fit fail closed

Addresses P7.1. Replace the sample-only heuristics in `Landmass.from_polygons` with validated polygon overlap and containment at cell scale. A positive-area intersection with water, protected or unknown land blocks generation unless the cell is explicitly classified for that surface. Boundary only contact can remain valid when land identity is otherwise established. Keep uncertain, mixed and ambiguous shoreline cases visible. Reuse tested polygon clipping or apply a bounded implementation with explicit supported polygon forms.

Strengthen `TerrainGenerator.qualify_reuse` to reject positive-area self-overlap, verify exact union coverage and compare height planes over each overlap. Keep the cap seam socket checks. Validate generated terrain against required cell ownership and protected volumes, including sidewalls where a later site changes the Phase 6 skirt limits. Keep the existing two-chunk procedural pilot as a regression fixture.

**Required tests and acceptance.** Add grid-edge band fixtures for water, protected land and unknown areas, a tangent-only touch, a concave land or exclusion shape, and conflicting source masks. Add duplicate half-faces with a compensating hole, a clean reusable mesh and a collision-only gap. Check that independent chunk builds preserve serialized seam positions, collision, normals and UVs across seed changes. This makes terrain approval meaningful beyond one hardcoded mask. Finish before Phase 7 regional expansion.

## 4. Validate the assembled road rather than isolated spans alone

Addresses P8.1 and the bounded P8.3 risk. After stock fit, compare adjacent exported module seams over their full width and at both wheel tracks using actual render and COL faces. Require continuous support and lateral and vertical tolerances against the neighboring module. Include both orientations. Backtrack to another feasible chain or return a diagnostic when the seam fails. Measure crossfall on station sections, keep it distinct from longitudinal grade, and require the reviewed class/profile limits before export. Report permitted crown and grade transitions separately. For any later actual bridge trial, make required survey coverage explicit before interpreting clearance extrema.

**Required tests and acceptance.** Reject the 0.048-unit lateral step with a seam allowance narrower than the reproduced step, a render-only join, and the 100% crossfall fixture. Accept an actually matching stock chain and the current procedural Anne–Argal deck. Add a bridge clearance fixture with incomplete lower coverage and confirm that it remains an unqualified design. Retain the graph's source and approval state separately. No licensed game asset data needs to enter Git. This work depends on the current survey and geometry interfaces and can proceed before approval of a trial.

Before widening the corridor, benchmark one qualified stock chain and a representative corridor with measured candidate, station and face counts. Record runtime and peak memory. Use the existing spatial candidate index where the profile justifies it and compare its results with an exhaustive small fixture.

## 5. Close the two in-game gates separately

Addresses P7.2, P8.2 and the remaining Phase 6 runtime limits. After items 1–4 are complete, regenerate and check exact manifest bytes and before-state hashes. Use the tested Phase 6 copy as the independent control for the existing alternative packages. Record the exact patch and its baseline for each later phase. A combined road-and-terrain trial requires its own validated plan and package.

- **Phase 7.** Confirm its IDE/IPL, material and normal behavior, DFFs and streamed COL registrations. Drive both approach joins, walk both shoulders across the shared terrain seam, check the lamp and sidewall clearance, stream out and return, and save/reload. Record the local water observation alongside the unresolved radar cue. Roll back and verify the Phase 6 hashes.
- **Phase 8.** Confirm the procedural road's actual streamed DFF and COL, drive the two ends and the crown in both directions, walk the lateral joins, and repeat after streaming and save/reload. Restore the Phase 6 route and verify its before-state hashes. Any stock-module, bridge or publication-target acceptance uses its own qualifying fixture and authority.
- Record executable and plugin versions, recognized resource IDs, tested route and save/profile fixtures, loading/collision results, comparable baseline timings and measured streaming headroom. Preserve the known Phase 6 shutdown signature separately from any new failure.

**Acceptance and dependencies.** Actual route and contact evidence plus exact rollback hashes are required for each package. Verify the target and manifest under the standing authorization in AGENTS.MD before applying. Resume Phase 9/10 production integration only once the specific terrain and access artifacts it consumes are qualified. Bulk terrain, network edits, combined exports and the later navigation writer are outside these corrections. [Engine constraints](../docs/ENGINE_CONSTRAINTS.md)
