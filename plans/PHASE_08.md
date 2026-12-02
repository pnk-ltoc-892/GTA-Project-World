# Phase 8 — Staged export and one working-copy road trial

Expand runtime acceptance and recovery coverage after the [Phase 6 Anne–Argal gameplay trial](PHASE_06.md). Use the initial patch lifecycle and the Phase 7 two-chunk seams to test repeated load, streamed transitions and recovery in a surveyed region.

**Dependencies and reuse.** Phases 5–7, known package registration, approved plan and patch for runtime application. Reuse existing IDs, material dictionaries and qualified LOD/COL assembly. Consult ordered manifest and streamed-LOD evidence.

**Inputs, outputs and interfaces.** stage(revision,capabilities) returns package manifest, staged text IPL and registration delta if required. apply_or_restore(package,copy,approval) returns journal and before/after hashes.

## Implementation order

1. Verify one registration path on a disposable copy and survey live baseline. Define target copy identity, allowlisted relative paths, dependency graph and expected hashes. Resolve or block uncertain load order.
2. Emit minimal placement records in stable slot order and a diff. Reparse transforms, LOD and registration. Verify each package hash, lock and root. Dry-run the full transaction and recovery sequence.
3. On approval, journal each working-copy change. Traverse both seams in both directions, stream away and return, save/reload and inspect LOD/collision. Restore and repeat the baseline route.

**Hard constraints.** Original installation is immutable. An unqualified binary writer, missing registry information or unavailable runtime blocks a playable claim. A new mesh requiring a writer unsupported here remains preview-only.

**Tests and acceptance.** Test corrupt baseline, existing modified output, interrupted apply, repeated rollback and symlink escape. Accept only a verified staging report plus actual successful runtime route and byte-identical restored base for game-tested status.

**Risks and rollback.** Loader conflicts or silent slot reinterpretation can misplace objects. Keep backups and receipts outside the copy, refuse rollback over unexpected bytes and restore the last accepted package.
