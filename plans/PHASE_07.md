# Phase 7 — Procedural landmass and terrain

The first delivery is a two-chunk terrain replacement at Anne–Argal South, RDREG07. It fits inside the previously surveyed rectangle X 10090–10225 and Y 2570–2650. The Phase 6 trial provides the retained road deck and lamp, qualified approach contacts, and an offline comparison surface. The approved Phase 5 road publication remains the network reference. Bullworth's intentional isolation remains part of that publication.

## Input and output contract

| Component | Inputs | Output and acceptance |
| --- | --- | --- |
| Landmass | Sourced land, protected and water polygons, ambiguous boundaries, and a station grid | Explicit missing, protected, water and unknown cells. Mixed boundary cells wait for a surveyed boundary rail. |
| Elevation | Ordered cross-section rails, explicit height pins, profile and seed | Identical pinned samples and deterministic interpolation. Reject inconsistent anchors, inverted cells and slopes above the configured limit. |
| Generation | Cell mask, chunk station ranges, elevation rows, and optional outer cliff toes | Fully covered missing cells, stable chunk keys, matching edges and preserved exclusions. Rigid reuse requires matching render, collision and seam geometry. |
| Export | Mesh or qualified placement, verified source textures and surface, model reservations | Measured UVs, normals, collision, IDE/IPL definitions and an IMG package registered through the Phase 6 loader sequence. |
| Inspection | The same resolved grid, observations and report used by export | A selectable terrain plan, slope and elevation views, water evidence, cross sections, validation and staging. |

## Pilot decisions

- Use an approximately 80.7-unit station grid with two adjacent strips for the shoulders. Share the regional origin, end rails and light-foundation zone. Freeze the shared station and the adjacent normal samples so a seed change preserves neighboring edge vertices and normals.
- Retain both approach meshes and their collision. Use the existing deck and its cross-sections at both inner shoulder rails. Two outer skins extend to the Phase 6 toe references. A hill mesh, three terrain underlays and four approach meshes inform collision checks. Terrain heights come from faces and surveyed rails.
- Use installed grass and rock from the verified local TXD. The nine profiles vary roughness, slope and surface choice. Candidate region material choices still require visual review before another site uses them.
- Bind the staged package to the exact Phase 6 baseline. Keep the old archive and IDE registered for the road. Replace the active Phase 6 IPL entry with one that retains the road and lamp and references the two new fill models. The backup restores the original IPL registration.
- Require the approved manifest and a matching disposable working copy for the runtime trial. Verify game launch, both driving directions, dismounted shoulder contact, the center chunk seam, the lamp base and the retained approach joins. Collect streaming, save/reload and frame-time measurements before wider deployment.

The pilot uses a corridor design boundary. World-scale coastline tracing, bridge and tunnel rules, river and lake reconstruction, cross-region profiles and LOD budgeting require their own approved survey and validation. [Terrain guide](../docs/TERRAIN_GENERATION.md)

Independent review returned **REQUIRES CORRECTIONS**. [Combined review](../docs/PHASE_06_08_REVIEW.md) · [Developer remediation](PHASE_06_08_REMEDIATION.md)
