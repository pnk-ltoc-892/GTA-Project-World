# Terrain generation

Open **Terrain** in World Inspector. The plan shows the generated shoulder strips, the existing road deck, retained meshes and the shoreline review status. Select either chunk or both and switch between missing terrain, elevation, slope, water and boundaries, and validation. Click the plan or move the slider to inspect a cross section. Choose a profile and seed, then build the preview or stage a package.

## Reproduce the Anne–Argal pilot

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/world_inspector.py terrain-stage --dry-run
& $python -B tools/world_inspector.py terrain-stage
& $python -B tools/world_inspector.py view --terrain-smoke
```

The regional configuration records the tested source manifest, nine profiles, seed and stable model IDs. The build requires the current world index and Phase 5 road publication, the asset registry, and the Phase 6 package and runtime receipt. Profiles change seeded detail and existing materials. Their slope ceilings and texture choices are design parameters. Each stage directory contains `scene.json`, `validation.json`, `baseline.json`, `config.json`, payload hashes and a rollback backup. [Regional configuration](../config/terrain_anne_argal.json)

The solver uses cross sections from the tested road and fill, meshes the missing cells, and measures relief directly against retained DFF and COL triangles. The road shares the inner shoulder rails. Source terrain and collision are retained. Seeded relief tapers at fixed edges, and frozen sample rows support independent chunk builds. The rigid asset path verifies complete crest coverage, no excess footprint, render/collision heights and exact cap edges. No retained terrain instance screened at this site fit the crest. Broad asset registry results are candidate leads.

The two chunks use separate model IDs, a shared origin, an existing TXD, world-aligned top UVs, independent vertical UVs and per-face grass and rock assignments. Render normals include one neighboring row. Collision shares the geometry and uses signed 16-bit coordinates at 1/128-unit resolution in the streamed COL3 member. The pilot uses the tested local 180-unit draw distance and has no separate LOD placements. The loader and budgets for larger regions require runtime measurement.

The original geometry survey found no indexed water polygon in the site rectangle. Local radar depicts water near the corridor, so the intended shoreline remains unresolved. Generation is confined to the tested shoulder and sidewall footprint. It makes no change to water files or navigation.

## Working-copy trial and rollback

The package requires a disposable copy already running the exact validated Phase 6 package. A read-only check verifies the affected paths, the installed Phase 6 resources, engine inputs, and affected asset members. After approval of the replacement plan, target copy and exact manifest, the installer writes and verifies the new resources before publishing the revised IPL registration. Rollback restores the approved Phase 6 registration and removes only the files created for that package. Preserve the Phase 6 stage and close the game while applying or rolling back.

```powershell
$target = 'analysis/phase6_working_game'
$stage = Get-Content analysis/phase7_stage_summary.json -Raw | ConvertFrom-Json
& $python -B tools/world_inspector.py terrain-patch dry-run --package $stage.stage --target $target
& $python -B tools/world_inspector.py terrain-patch apply --package $stage.stage --target $target --approval $stage.manifest_sha256 --approved-target $target
& $python -B tools/world_inspector.py terrain-patch rollback --package $stage.stage --target $target --approval $stage.manifest_sha256 --approved-target $target
```

During the trial, use the Phase 6 Anne–Argal map as a locator. Drive through from both sides, then walk both shoulders around the midpoint and lamp. Look for a line or step across either shoulder, collision gaps, grass and rock texture issues, flicker at the approaches and unexpected exposure of sidewalls. Leave and return to the corridor to test streaming, and record the result and any loading or crash logs. [Phase 6 map and route](ANNE_ARGAL_TRIAL.md)
