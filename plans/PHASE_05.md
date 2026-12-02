# Phase 5 — Logical road network reconstruction

**Scope.** Build and validate the layered logical road model over the Phase 2 index and the Phase 4 library. Keep observations, intended lines, proposed links and reviewed target decisions traceable. Publish logical JSON only after review. [Implemented interfaces and evidence](../docs/LOGICAL_ROAD_NETWORK.md)

**Installed draft.** The reviewed tooling produces 147,175 nodes and 300,739 unique directed vehicle edges, 71 pending candidates, 180 sampled physical corridors and 57 contact-checked corridors. It retains all unique non-self vehicle connections. Twenty-two of 23 authored region groups have selected anchors reachable in both directions. Bullworth has no selected anchor. The target graph remains a draft while region scope and connections await explicit review.

**Approval plan.** Decide whether Bullworth belongs in the primary target or has an intentional isolation exception. Review the highest-ranking cross-component links and their source, level, width and water constraints. Accept only evidenced logical links with a direction, class and width. Check the resulting graph and publish a revision with recorded exceptions. Feed its accepted corridor constraints into Phase 6. [Validation record](../TEST_RESULTS.md)

## Surface qualification before physical construction

Use the Phase 4 asset catalogue, current road samples and the [protection preflight](PHASE_04.md#follow-on-corridor-and-protection-specification) for the specific construction site. A logical approval leaves exact surface fit, protected clearances and working-copy tests to the subsequent milestones.

**Inputs and outputs.** Input includes a protected reference assembly, one candidate road assembly, a hole/stacked-surface synthetic fixture, source asset bytes, transforms, policies and material/LOD dependencies. Output is a versioned qualification record, authored-local triangle data for supported variants, world-space samples, per-role dependency closure and rule-based classifications. Store extracted geometry under analysis with digests.

**Interfaces.** `qualify(binding_key, role, snapshot) -> AssetProfile | Findings`; `sample_support(xyz, level, candidates, policy) -> Hit | Miss | Unknown`; `classify(selection, intent, survey) -> Findings`. A Hit carries render and contact heights separately, face/source keys, material and residual. A Miss requires complete decode for the search volume.

1. Inspect fixture signatures and select the smallest DFF and COL variant that covers the reference and candidate. Define checked lengths/indices and independent hand-measured local triangle examples. Preserve offsets, winding, local frame and opaque sections. If the bridge uses unsupported variants, report blocked coverage and qualify another reviewed control without unlocking the bridge.
2. Extend bounded readers for exact triangles and required surface/material metadata only for those variants. Resolve parent TXDs, LOD owner, local sockets and permitted transforms. Retain diagnostics and alternative bindings.
3. Use RTree filtering, transform rays into asset-local space and intersect triangles within a level-specific elevation interval. Keep every plausible stacked hit. Distinguish visual road, collision-only, supported, absent and unknown. Calibrate contact tolerance, sampling and grade against observed known surfaces.
4. Implement the [classification rules](../docs/REGION_CLASSIFICATION.md) for a selected corridor. Persist evidence and expose the supporting face, failures, confidence and lock conflicts in the existing viewer. Choose a two-endpoint gap only when intent and complete survey agree. A documented “no eligible site” is a valid survey result and blocks the repair trial.
5. Test truncated faces, index overflow, rotated instances, a concave hole, stacked decks, unknown materials and ambiguous winners. Verify immutable input hashes and stable reports across query order.

**Acceptance.** Hand-constructed triangle fixtures match expected contact/absence on both levels. Bounds-only evidence cannot yield a confirmed miss. The control asset retains its LOD and collision dependencies. Any accepted road module has verified contact faces, endpoint sockets, texture/material closure and provenance. Record unresolved capabilities separately. Promotion requires a reviewed tolerance profile and qualified inputs for the next phase.

**Risk and rollback.** Unsupported plugins, COL version variants and inferred load precedence can invalidate a candidate. Quarantine the relevant asset and retain its predecessor profile. Revert the new overlay revision and invalidate derived surveys by dependency digest.
