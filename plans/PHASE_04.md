# Phase 4 — Stable evidence and protected corridor preview

**Objective.** Make a reproducible bridge-corridor report and overlay from the existing index. Use this preserved assembly to test evidence retrieval and protection. The first ticket ends before surface qualification, gap detection or game export.

## P4.1 · Implement first

**Files and reuse.** Add a small query module under `tools/`, one fixture-focused unittest module under `tests/`, and a `corridor` subcommand in `tools/world_inspector.py`. Reuse `pe_world_index.open_index`, existing model bindings, both RTrees and existing transform data. Keep existing build, validate, view, object and regions commands compatible. This ticket has no persistent overlay dependency.

**Interface.** Implement `corridor_report(db, source_path, source_slot, radius) -> dict`. CLI example (from project root):

```powershell
& 'C:\msys64\ucrt64\bin\python.exe' -B tools/world_inspector.py corridor --source 'game/S&S/maps/lc/comn.ipl' --slot 44 --radius 125
```

Radius is a positive finite number in game units and defines a square around the exterior anchor's XY. For P4.1 the selector accepts loose IPL paths only. Return a clear unsupported-selector error for a member-qualified or ambiguous path. Report all matching intersecting candidates and identify interior/level and proxy quality. This is broad-phase inspection.

1. Resolve path plus original slot through `asset` and `placement`. Preserve authored casing for display, use the normalized key defined in the [schema](../docs/WORLD_DATA_SCHEMA.md), and calculate the snapshot SHA-256 of the open index's associated file. Ensure the file backing the connection and the file hashed represent the same snapshot (detect replacement and retry or fail). Disallow absolute paths, traversal, empty paths and invalid slots.
2. Query `placement_spatial` and `road_spatial` using inclusive box intersection. Join full source records, bindings, issue bits, selected and alternative DFF/TXD/COL and LOD target. Resolve both endpoints of each vehicle segment to their authored node tile/slot and XYZ. Include intersecting water polygons and zone bounds. A segment hit indicates navigation evidence.
3. Emit schema version, snapshot digest, anchor key/transform/LOD, bounds, stable-key-sorted placements, vehicle segments, water, zones, dependency records and findings. Distinguish unresolved from empty. Resolve all returned references or attach a reason. Include known diagnostic limitations and the protection proposal for the anchor/LOD assembly. No implicit approval or generated land. Keep timing, machine paths and transient row IDs out of canonical output.
4. Return JSON on stdout and exit 0 for a successfully inspected area, even when it contains evidence warnings. Invalid input, wrong schema, missing or ambiguous anchor, broken required references and unreadable DB return nonzero with actionable stderr. Do not create, replace or migrate any file.
5. Test using a tiny v1 fixture with duplicate basenames, an object whose bounds cross the selection from outside, a nav-only segment, a missing secondary binding and reordered insertion IDs. Test negative radius, NaN and missing anchor. Add an installed integration case conditional on the existing index. Compare repeated canonical JSON bytes for the same snapshot and check stable feature keys across row reordering.

For P4.1, canonical JSON uses UTF-8, sorted object keys, compact separators, finite numbers and arrays ordered by stable source keys (including segment endpoint keys). Serialize locator tuples as JSON arrays with null for absent fields. Keep full source precision in the report; format numbers for display separately.

**Acceptance.** On the installed snapshot the command identifies bridge model 21556, slot 44, source line 46, LC01, matched DFF/TXD/COL and LOD model 21629, at approximately (14790.226563, 7977.443848, 10.922) within 0.01 game units. It reports navigation independently from surface evidence. Index and game inputs stay unchanged. Run existing tests and new fixtures and record results. Deliver P4.1 as a reviewable commit.

## P4.2–P4.3 · Complete Phase 4

After P4.1, implement a v1 planning sidecar with snapshot/source refs, revisions, protection rows and one accepted-revision pointer. Initialize only at a validated path under analysis. Back up before migration; reject aliases to game/index paths and reject stale parents. Persist the bridge and LOD lock with provenance. Reopen the sidecar after rebuilding a synthetic index and test stale-source quarantine.

Extend WorldWindow region/selection controls with corridor radius, evidence toggles, lock outline and source details using the same query. Preview an attempted placement intersecting the bridge lock and show the specific conflict. The UI smoke fixture must agree with CLI IDs. Measure query time and DB hash cost separately. Cache snapshot fingerprints per verified open snapshot if needed.

**Dependencies and risks.** Phase 2 index schema 1, RTree and available installed fixture. Binary ownership, ambiguous bindings and out-of-range extents remain uncertain. Restrict the initial selector to the specified scope and preserve diagnostics.

**Rollback.** P4.1 has no persisted state. Revert its source commit if required. Later sidecar trials create a new revision or restore a verified sidecar backup; the Inspector must still open the original v1 index.
