# Physical road construction

Open **Road construction** in World Inspector. The corridor plan shows the retained approaches, Phase 6 road, candidate alignment and generated deck. The lower panel plots the wheel-track and centerline elevations. Inspect modular candidates, choose a generation mode, change the crown, regenerate the corridor, or stage export. The bridge view shows catalogue leads. The T-junction, four-way, roundabout and bridge examples use synthetic geometry for inspection.

## Pilot inputs and limits

- Anne–Argal South uses 66 surveyed cross sections in RDREG07 and the Phase 5 candidate centerline. The input records the exact tested Phase 6 package and the staged Phase 7 comparison. The proposal remains outside the published repairs. [Regional configuration](../config/road_anne_argal.json)
- The 8-unit nominal roadway has two design lanes and allows travel in both directions. Perpendicular width, rather than the diagonal distance across a skewed seam, gives 7.687–8.545 game units. The pipeline measures station turn and grade against the configured limits.
- The module solver screens road class, lane count, LOD, sockets, render faces, collision and protected overlap. Its rigid transforms never rescale stock assets. Three catalogue records met the width screen. Each needed review and none qualified for this footprint. Auto mode chose the surveyed procedural strip.
- The generated deck uses the installed `argalcode` road raster and tested UV layout. The crown fades to zero at both surveyed approach edges. The lateral deck rails remain fixed and match the tested fill and staged Phase 7 terrain at all 66 stations.
- The physical road preflight checks crossfall independently of longitudinal grade. The staged deck measured a maximum crossfall of 1.31% against the configured 8% limit for this pilot.
- Junction triangulation and ring generation require actual socket boundaries. The bridge tool checks a bounded deck design against surveyed lower faces and an explicit depth budget. The synthetic previews establish geometry behavior. For piers, retaining structures and grade-separated networks, the executing agent records the site survey, design decision and tests under standing authorization.
- The road package is independent of the Phase 7 trial. Use the Phase 6 copy with baseline hashes matching the Phase 8 package. Restore Phase 6 before switching between the Phase 7 and Phase 8 trial packages.

## Reproduce the stage

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/world_inspector.py construction-stage --dry-run
& $python -B tools/world_inspector.py construction-stage
& $python -B tools/world_inspector.py view --construction-smoke
```

The content-addressed directory in `analysis/road_anne_argal` records the graph and survey sources, geometry preview, asset decisions, seam and collision measurements, runtime checklist, payload hashes and original registration backup. `--mode modular --dry-run` shows the failed catalogue requirements and emits a report. `--mode procedural` and `--crown` can generate distinct staged packages.

## Working-copy test

Close the game before apply or rollback. Verify the exact copy and package with `construction-patch dry-run`. Apply and rollback use the explicitly approved target copy and exact manifest SHA-256. Apply verifies the new IMG, IDE and IPL before switching registration. The original Phase 6 asset files remain in place for the retained fill and lamp. Rollback restores the Phase 6 registration by checksum and removes only Phase 8 files matching their staged hashes.

```powershell
$target = 'analysis/phase6_working_game'
$stage = Get-Content analysis/phase8_stage_summary.json -Raw | ConvertFrom-Json
& $python -B tools/world_inspector.py construction-patch dry-run --package $stage.stage --target $target
& $python -B tools/world_inspector.py construction-patch apply --package $stage.stage --target $target --approval $stage.manifest_sha256 --approved-target $target
& $python -B tools/world_inspector.py construction-patch rollback --package $stage.stage --target $target --approval $stage.manifest_sha256 --approved-target $target
```

Follow the [Anne–Argal locator map](../analysis/Anne-Argal-South-map.png). Drive the curve from both directions and check the transition at both ends with an ordinary car. Walk across both road edges near the lamp. Stream away and return, then repeat after a save and reload. Record loader evidence for the Phase 8 IDE, IPL, generated road model and IMG collision member. If any driveability or loading failure occurs, record position, time, vehicle and the latest crash or loader output. Compare the route again after rollback. Junction, bridge and wider regional streaming require later approved fixtures.
