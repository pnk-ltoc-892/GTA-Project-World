# Procedural world construction

Use the intended map and corresponding stock game evidence to select regional landforms, surface materials and infrastructure. Record which features the map shows, which elevations or classifications are inferred, and which details are designed. Check local terrain, pavement, bridges, rail, urban patterns and transitions against retained examples. Use existing material dictionaries and their collision surface properties. A broad radar color can identify candidate areas; assigning a biome or road class requires additional local evidence. Apply these checks to previously installed construction as well as new batches.

Use the installed calibrated radar for the intended geography. Use placed DFF faces, collision, infrastructure and installed overlays to constrain what can be built. The owner authorizes procedural design where original elevations and geometry are unavailable. Record the evidence and authorship of each choice. Missing design history alone never blocks an independently qualified region.

| Decision | Basis | Action |
| --- | --- | --- |
| Land target and shoreline | Native radar, indexed water faces, transformed ground levels, neighboring tiles | Trace intended land. Keep a disputed shore or inland-water cell in its own queue. Preserve water records. |
| Retained ground or road | Paired render and collision at the relevant level | Clip generated surfaces to the retained footprint. Freeze contacts and parent LOD relationships. |
| Unbuilt land | Consistent dry radar, cleared asset envelope, water and protection screen, reviewed design boundary | Use a regional profile and shared elevation constraints. Recheck native imagery and the local physical survey before export. |
| Surface discrepancy | Decoded render without matching collision at the same level | Preserve the render asset. Prove the discrepancy over a bounded polygon and check other collision providers before scheduling a collision-only repair. |
| Primary routes | Published logical XY, city anchors and sampled physical approaches | Build a corridor together with its shoulders, stock material dependencies and collision. The rest of the landmass can proceed independently. |
| Developed or sensitive areas | Placed assets, unknown bindings, active pilot receipts, intentional water and authored exclusions | Preserve and record the affected polygon. Bullworth retains its local geography and intentional primary-network isolation. |

Every release has a frozen inventory digest, scope ID, model and placement counts, geographical coverage, unresolved work and separate deployment and gameplay receipts. Offline staging is permitted before full-world capacity is measured. Verify the exact manifest and designated disposable target under standing authorization. Install passing production batches and continue the full-world queue. [Terrain ledger](REGIONAL_TERRAIN_LEDGER.md) · [Release sequence](../plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md)
