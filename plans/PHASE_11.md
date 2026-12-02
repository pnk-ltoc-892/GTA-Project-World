# Phase 11 — Vehicle and pedestrian navigation

Connect a small physical road and walkway to retained navigation and qualify modes independently.

**Dependencies and reuse.** Phases 6–8 establish traversable surfaces and runtime trial; Phase 10 supplies obstacle clearances for developed blocks. Reuse FLA4 parser, original tile/slot addresses, directed links and separate PECore GPS evidence.

**Inputs, outputs and interfaces.** route(surfaces,anchors,mode) returns directed node/edge proposals linked to supporting surface IDs, clearance and ownership. A writer capability is optional until qualified.

## Implementation order

1. Survey existing mode, link, turn and cross-tile behavior for one junction. Keep opaque fields and alternative routing systems separate.
2. Derive lanes, walks and crossings on validated physical supports; reject links through obstructions, across incompatible levels or against direction.
3. Test graph reachability against boundary anchors; compare existing unmodified tile bytes on round-trip. Stage a single changed tile set only after lane semantics, references and writer qualify. Observe live AI and GPS independently.

**Hard constraints.** Retain stored FLA4 addresses at coordinate exceptions; preserve untouched bytes and inbound/outbound references. Undocumented PEGG writes stay blocked.

**Tests and acceptance.** Test one-way detour, dangling edge, mismatched sector, bridge above a walkway and pedestrian crossing. Accept zero dangling or unsupported edges; activation for each mode also needs successful repeated live traversal for that mode.

**Risks and rollback.** Address relocation or unknown flag semantics may affect distant sectors. Use planning-only outputs while blocked. Revert all touched tile files as a single package and verify baseline traffic.
