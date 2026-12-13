# Phase 9 developer remediation specification

**Status — Required before Phase 9 approval.** Keep the existing calibration and its recorded artifact available as a regression baseline. Correct the bounded defects in the existing modules. Select a surveyed world-space site under standing authorization and record its evidence for the field trial. [Independent findings and reproduction](../docs/PHASE_09_REVIEW.md)

## 1. Add one source-qualified world-space input path

Addresses H1. The build currently takes all construction geometry from a synthetic fixture. Introduce an explicit world-space input adapter alongside that fixture in `pe_urban.py`. Keep the existing solver, layout classes and Inspector as consumers.

- Take a versioned site record with stable owner and level, a reviewed world-space polygon and holes, protected/unknown masks with evidence, surveyed ground faces, qualified local frontage, and an explicit physical connection to a reviewed primary-road endpoint. Bind each input to its source revision. Use the existing Phase 5 graph for logical authority and Phase 7/8 surface and right-of-way evidence for physical qualification.
- Select one small surveyed block. Keep the current CM02 extent as a survey lead unless a different, source-qualified footprint and access are approved. A dry-run findings report must distinguish absent ground, uncertain binding, water, blocked access and unreviewed intent. Provide the same status through the CLI and Inspector.
- Extend the layout entry point to take a selected block key and verified neighbor inputs. Record a regeneration result for the selected owner. Keep IDs, lock transforms, reserved geometry and file bytes for unrelated owners stable. Scope candidate repetition to the accepted block/district contract. Carry revision, owner, source references, parameters and output digest. Use the existing planning overlay or a bounded versioned adapter that preserves its approval and expected-parent rules. Keep the observation index read-only.
- Use explicit style overrides only when selected by a reviewer. Feed measured context into automatic selection. A world-space result must cite its access, exclusions, grounds and source evidence. Unknown or stale inputs block promotion.

**Tests and acceptance.** Provide two adjacent blocks with a shared street and stable locks. Regenerate A alone, B alone, A then B, and B then A from the same accepted parent. Unselected features and locks remain byte-identical, and competing expected-parent writes fail without replacing the accepted revision. A missing endpoint, unapproved land polygon, overlapping water or unqualified protected obstacle returns a named finding and produces no promotion candidate. Pass one reviewed real block through this same path. This creates the minimal Phase 10 handoff for usable parcels and traceable access. The offline parts can proceed alongside items 2–4. Promotion depends on their completion and qualification of the actual site.

## 2. Enforce block topology and exact available-land coverage

Addresses H2. Half-edge cycles currently stand alone, road corridor segments can leave gaps at turns, and parcel validation compares area totals without verifying the spatial union.

- In `CityBlockExtractor`, group bounded walks by site and level. Classify nested loops, attach the applicable holes and verify pairwise disjoint same-level faces. Handle a disconnected inner component as separate adopted face plus the surrounding ring with a hole, or reject it with a diagnostic pending review. Ground-level building allocation must require an explicit eligible level and must not consume an overpass as developable elevation.
- Share or derive the road reservation from the same joined Phase 8 section geometry, including bend and junction coverage and sidewalk setbacks. Keep a localized union or exclusion representation with the owning edge and level. Fail closed on a join the current representation cannot qualify. Verify frontage touches the qualified reservation or access strip along its continuous usable length.
- In `CityValidator`, check valid rings, unique parcel keys, frontage and buildable containment, per-block and cross-block positive-area conflicts at the selected level, and both directions of set coverage between available land and the parcel/residual union. Area sums are supplementary diagnostics. Reuse existing polygon splitting and clipping if it satisfies these checks.

**Tests and acceptance.** Add the nested square reproduction, same XY faces on distinct levels, the 90-degree bend with sample `(10.5, -0.5)`, a noded T junction, a cul-de-sac, an island/water exclusion, a thin unusable remnant and a translated same-area parcel. The false positives in the review must fail or produce corrected disjoint geometry. Keep an explicit tolerance and report the failing block, edge or parcel ID. This protects land ownership and prevents Phase 10 from using unbuildable polygons. No approvals or new geometry dependencies are required for these cases.

## 3. Replace sampled render/COL agreement with an exact local overlay

Addresses H3. The current support method tests subdivision vertices separately. It misses height residual maxima created by crossing render and collision triangle edges.

- In `GroundSurface`, retain complete projected coverage checks and clip the footprint against candidate render/COL triangle pairs. Evaluate each positive-area intersection's vertices, including intersection-generated vertices, against both height planes. Check coverage and overlapping or ambiguous selected levels. Use the established vertical agreement tolerance and report maximum residual, affected geometry and coordinates.
- Derive foundation extrema for the allowed rigid transform from the overlay and use the identical check for fresh and locked placements. For the field trial, qualify the chosen stock asset's actual supported foundation plane, citing the relevant COL faces and visible base evidence. Keep unresolved bases outside the exportable set.

**Tests and acceptance.** Reject the opposite-diagonal review fixture even when outside-edge samples agree. Include matched surfaces with differing triangulations, a support hole, separated levels, a sloped foundation just below and above the allowed relief, and a noncentral model pivot. Keep the existing flat calibration and selected stock models as regression inputs where they pass the corrected checks. This closes the false promise of support across the full footprint. Depends on the existing bounded face readers.

## 4. Verify revision authority and lock invariants

Addresses H4 and M2. The current importer trusts scene fields and the final validator lacks some of the selector's hard constraints.

- Import a typed staged prior revision with verified manifest/file digest and generator/schema, matching observation snapshot and source/owner keys. For approved locks, look up the review/approval record and accepted parent. Preserve an in-session preview lock as provisional. Carry parent manifest or revision identity and lock provenance into a staged result. Reject malformed, absent, stale and tampered scenes with a named diagnostic and leave the prior stage valid.
- Revalidate every placement using the same hard rules, including qualified render/COL height range, finite position, normalized quaternion, allowed rotation and flags, current dependency identity, parcel envelope, exact contact, protected masks and repetition cap. Keep the exact original placement when valid or return an explicit conflict. Do not silently move a lock to satisfy a tighter policy.
- Bind the world snapshot for survey and allocation and verify it before publishing. Reuse the source/index signature checks used for prior phases. Validate changed inputs instead of recovering by suppressing arbitrary exceptions.

**Tests and acceptance.** Reject the modified quaternion, the 8.403-unit cap on the 8.4044776-unit locked model, a wrong source file, wrong owner/parent, a changed dependency, and an index replacement between read and publish. Keep the previous viable stage and its lock after each failure. CLI and Inspector show actionable messages without a traceback for invalid user input. Retain a valid lock exactly across seed/density changes. This makes independent regeneration safe for manual review. The checks can be developed with the current fixture. Production inputs must satisfy the site contract in item 1.

## 5. Qualify export and rollback on a disposable copy

Addresses H5. Keep the existing synthetic manifest rejected by the installer. After items 1–4 and site qualification pass, emit a separate world-space text IPL and smallest required registration delta. Reuse the existing patch transaction for baseline/dependency hashes, allowlisted paths, journal, atomic activation, refusal of unknown bytes and byte-identical restore. Retain active IDE, TXD and COL inputs and preserve verified LOD relationships. Record stock binding and footprint provenance.

**Tests and acceptance.** Test dry-run, wrong base, interrupted apply, apply/reapply, external-change refusal and rollback on fixtures. Record the qualified site plan and verify the manifest and designated target under standing authorization. Record baseline and patched executable/plugin hashes and loader evidence for the selected stock instance. Walk the approach, frontage and entrance and verify foundation and collision around the building. Stream away and return, save/reload, then compare the restored route and verify every changed path hash. Measure the applicable streaming and object headroom on that route. Record failures and hold affected deployments until the issue is reproduced and resolved. Continue independent qualified batches. This is the gate for Phase 9 runtime acceptance and any real district scale-up. [Engine constraints](../docs/ENGINE_CONSTRAINTS.md)

## Follow-up bounded by measured workload

- **M1.** Time the corrected one- and two-block fixtures and one representative district. Report sizes, wall time, peak memory and UI responsiveness separately from engine streaming. Use indexed bounding candidates for segment, polygon and ground intersections only where the profile justifies them. Regression tests must show identical results to a small exhaustive baseline. This bounds the work before increasing site size and depends on the corrected geometry in items 2–3.
- **L1.** Mark each pattern role as reserved geometry or design intent. Show omitted roles and their reasons in the Inspector. Test suburban parking and the low-rise fence line. This gives Phase 10 a reliable reservation contract without generating detail objects during Phase 9.
