# Anne–Argal South prototype trial

The project owner approved the RDREG07 site at **X 10,090–10,225 and Y 2,570–2,650** and confirmed the added stretch worked in-game with revised manifest `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1`. The disposable copy has the tested package installed. [Runtime receipt](../analysis/phase6_runtime_receipt.json)

## Candidate selection

| Rank | Site and FLA4 proposal endpoints | Read-only evidence and complexity |
| --- | --- | --- |
| 1 | Anne–Argal South, RDREG07. (10105.000, 2633.875, 40.750) to (10210.625, 2586.875, 42.000). | DFF and COL faces support both approaches. Five intermediate centerline stations in the first survey returned no face hits from 20 below to 5 above the preview elevation. The denser survey bound the site to two seams. No intersecting water polygon was indexed. Relatively low complexity at crest height, with deeper terrain and streaming behavior still open. |
| 2 | Leonida–Argal South, RDREG06. (11466.500, −3177.625, 22.375) to (11582.250, −3056.625, 29.375). | The west road is near 22.21. The eastern vehicle anchor projects onto an observed road near 18.79. Existing terrain and a lower highway cross the approach. Requires more vertical and clearance work. |
| 3 | Cheyenne dirt-road lead. (3003.750, 6093.250, 148.250) to (3156.000, 6058.625, 152.000). | Existing collidable dirt and grass continue along the sampled line. Useful for a road-surface or navigation study, with less opportunity to test missing terrain. |
| Screened out | RDREG04. (7441.875, 3995.875, 33.125) to (7459.500, 3959.125, 33.250). | Existing `smwroad88` render and collision supported all nine initial centerline samples. The navigation break does not establish a physical gap. |

## Baseline and staged result

The package baseline records eight exterior non-LOD placements, their linked LODs and relevant DFF, TXD, COL and IPL content digests. It includes four nearby vehicle segments, 372 sampled locations across three traces, the planning snapshot and executable/configuration hashes. Static render and collision readings are available. Runtime frame time, streaming and memory need measurements on launch. [Baseline JSON](../analysis/prototype_anne_argal/78620492585abdca7ea1a42b4f6414d503df8ae92b96dc93f3e5d994acb85dd7/baseline.json) · [Before map](../analysis/prototype_anne_argal/78620492585abdca7ea1a42b4f6414d503df8ae92b96dc93f3e5d994acb85dd7/before.svg)

- The shared crest spans 80.710 game units along the centerline. The paved strip and 2-unit shoulders share lateral vertices. Sidewalls extend to lower references from the retained approach envelopes. This is a bounded embankment prototype. Full-depth terrain contact and presentation need in-game inspection.
- The two approaches define the individual seam vertices. The maximum sampled grade was 4.56%. Across 60 probes at each seam, the largest horizontal residual was 0.10 game units and the largest vertical residual was 0.001. No retained crest-height hits appeared at the generated crest triangle centroids. The exported COL crest was within 0.0034 game units of its DFF crest at the sampled centroids.
- From 504 recorded socket pairs, three records passed the 8-unit width screen. The two `wb_road143` bindings had ambiguous dependencies or collision. Their 81.951-unit socket separation and 1.976-unit height difference also failed the observed 79.557-unit endpoint chord and 0.447-unit rise. The short ramp was too short. The stage generated only the missing strip and reused the `argalcode` textures `mountainsfs_dt_road` and `grasslong256`.
- One existing `mlamppost` (1294, `streetlights`) sits on the east-facing shoulder. Its pivot is (10153.885, 2619.809, 45.543), with measured ground Z 41.025. Its rotated footprint fits the shoulder. [After map](../analysis/prototype_anne_argal/78620492585abdca7ea1a42b4f6414d503df8ae92b96dc93f3e5d994acb85dd7/after.svg)

## Export and rollback

New models 30998 and 30999 were absent from indexed definitions, placements and the loose IDE scan. The revised export uses a fresh VER2 IMG for the two static DFFs and the `pe6argal.col` member, with text IDE and IPL files. The COL triangle winding matches the observed approach colliders. The prototype models use a single render level with a 180-unit draw distance, and the existing approaches retain their authored LODs. The patch adds IMG, IDE and IPL declarations to the working-copy `data/gta.dat`. FLA confirmed both models and the COL member loaded. [Revised stage manifest](../analysis/prototype_anne_argal/0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1/manifest.json) · [Validation JSON](../analysis/prototype_anne_argal/0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1/validation.json)

The built-in writers implement a small static subset and use the project's existing readers for round-trip checks. Blender with DragonFF is an independent import and inspection option if later visual diagnosis needs it. The installed IMG builder's useful archive-layout evidence informed the small writer. Archive rewriting and new TXDs add no value to this trial. [DragonFF DFF reference](https://github.com/Parik27/DragonFF/blob/master/gtaLib/dff.py) · [DragonFF COL reference](https://github.com/Parik27/DragonFF/blob/master/gtaLib/col.py)

From the workspace, the commands below operate on the approved copy. Close the game before every apply or rollback. The rollback restores `gta.dat` and removes only package-created files with matching hashes. An interrupted apply or rollback can be retried from the recorded journal. If a file differs from both known states, the script requires review before further changes.

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
$sha = '0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1'
$package = Join-Path (Get-Location).Path "analysis/prototype_anne_argal/$sha"
$copy = Join-Path (Get-Location).Path 'analysis/phase6_working_game'
& $python -B tools/world_inspector.py prototype-stage --dry-run
& $python -B tools/world_inspector.py prototype-patch dry-run --package $package --target $copy
& $python -B tools/world_inspector.py prototype-patch rollback --package $package --target $copy --approval $sha --approved-target $copy
& $python -B tools/world_inspector.py prototype-patch apply --package $package --target $copy --approval $sha --approved-target $copy
```

Use **Phase 6 prototype** in World Inspector to fit the region, toggle baseline, road, terrain and placement, inspect validation, or regenerate the staged package.

## Loading crash

The two patched launches on 2026-12-02 failed at 13:20:46 and 13:21:40. Both log `0xC0000005` at `0x42240000` with `LoadingScreenLoadingFile` and `CFileLoader::LoadLevel` on the stack. The loader recorded the new IDE and the crash reporter named the new loose COL as the last file loaded. The return address `0x005B9258` in the installed executable is inside the loading-screen call made as level loading approaches the first IPL. The logs identify the failing startup sequence. They leave collision bytes, registration interaction and rendering hooks as hypotheses. [Primary crash](../analysis/phase6_working_game/ProjectEagle_crashes/2026-12-02_13-21-40.log) · [Loader log](../analysis/phase6_working_game/modloader/modloader.log)

The paired 13:21:53 log shows a write access violation in `std.data.dll` during process shutdown, after the primary crash log was written. Its module offset `0x0016F6DD` also occurs in the historical original-installation log. Use the earlier failure for initial triage. [Shutdown crash](../analysis/phase6_working_game/ProjectEagle_crashes/2026-12-02_13-21-53.log) · [Historical crash](../game/ProjectEagle_crashes/2026-12-02_00-45-09.log)

The owner confirmed the verified baseline reached gameplay. PECore logged world initialization and radio-region entry. The 13:31:08 log still records the shutdown fault, including the same `std.data.dll` offset. [Baseline shutdown log](../analysis/phase6_working_game/ProjectEagle_crashes/2026-12-02_13-31-08.log)

The revised trial changed collision registration. The installed Argal South IMG contains four COL members, including `argalsroads.col`, and the upstream streaming reader registers COL slots from IMG directory entries. The revised archive preserves the same DFFs and COL records, moves the COL records into `pe6argal.col`, and omits the loose `COLFILE` directive. IDE and IPL bytes match the first trial. The revised launch reached gameplay and the user confirmed the prototype stretch was usable. The old shutdown exception recurred after the session. [Streaming reader](https://github.com/gta-reversed/gta-reversed/blob/master/source/game_sa/Streaming.cpp) · [Runtime receipt](../analysis/phase6_runtime_receipt.json)

## Live game test

Use the disposable copy and an isolated game-save/profile setup. Use the same executable, profile, vehicle, graphics settings and route in the baseline and patched runs. To measure a clean comparison first, roll back on the copy, record the baseline below, exit and reapply. The historic shortcut points to another install. Launch the executable from the copy's own working directory.

```powershell
Start-Process -FilePath (Join-Path $copy 'gta_sa.exe') -WorkingDirectory $copy
```

1. Start a local test session. Record the launch result and new loader/game log entries. Using the test profile's coordinate teleport utility or the existing road, reach the west approach at **(10105.000, 2633.875, 40.796)**. If teleporting, place the player slightly above that ground elevation. Test the existing road and then an unchanged route away from the site.
2. In the patched run, walk from the west seam **(10110.093, 2633.460, 40.796)** to the middle **(10147.451, 2618.275, 41.025)** and the east seam **(10180.142, 2595.744, 41.243)**. Walk onto both shoulders and around the lamppost. Expect continuous footing and visible road, terrain and fixture textures. Inspect the fill sidewalls from outside the strip.
3. Drive both ways through the seams at low speed and then repeat at moderate speed. Look for wheel clipping, a bump, fall-through, an invisible wall or vehicle launch. Use a manually driven car. This patch preserves the Phase 5 navigation and GPS data.
4. Stream the site out beyond its draw distance, return from both approaches, and reload a test save from the isolated profile. Check model appearance, contact and textures. Return to an existing city along a known valid route and compare against the baseline. Record series of frame times, load delay and process memory where available.
5. Exit the live trial, roll back the working copy, confirm every manifest path reports original state, and repeat the approaches. The prototype should disappear and existing models should still load. A repeat stage should generate the same manifest hash. Keep timestamps, screenshots and loader messages with the test notes.

Treat a load error, changed retained route, unavailable contact surface or archive/binding conflict as a failed live trial. Report the exact coordinates and build hash before revising the prototype. [Phase 6 specification](../plans/PHASE_06.md)

## Phase 7 and 8 trial sequence

Both packages use `analysis/phase6_working_game` with the exact tested Phase 6 package active. The current preflight verifies that state. Test one package at a time and restore the Phase 6 hashes between trials. Use the same approaches and vehicle in both runs. [Locator map](../analysis/Anne-Argal-South-map.png) · [Preflight receipt](../analysis/phase6_08_preflight.json)

1. **Phase 7 terrain.** The manifest is `b583b99518943ba9b3905870b9d07323cd3db4f980b374958aaa7e4e3bd75278`. Walk both shoulders across the midpoint and around the lamp. Check for a visible or physical seam, gaps, misplaced textures and contact at both approaches. Inspect the sidewalls and observe water at the corridor. Drive through in both directions, stream out and return, and reload an isolated save. Exit the game, restore Phase 6 and verify the hashes. [Terrain procedure](TERRAIN_GENERATION.md#working-copy-trial-and-rollback)
2. **Phase 8 road.** The manifest is `77c863e9199f3c5d2caa9bd7260da10ab6d97ace5ad0fd6d614f7c36123de7c5`. This trial uses the Phase 6 shoulders and lamp. Drive through both approaches and across the bend in both directions. Check for bumps, steering pull, clipping and fall-through. Walk across the road edges, then repeat after streaming out and after a save reload. Exit the game and verify the Phase 6 restoration. [Road procedure](ROAD_CONSTRUCTION.md#working-copy-test)

Each apply and rollback uses the approved manifest and copy. Retain the phase number, launch time, coordinates, symptom and new loader or crash log for any failure so that startup and shutdown faults can be distinguished.

## Combined Anne–Argal gameplay trial

The project owner approved installing manifest `b6ec7882e88c783ad132ea346f3516376a1e51cd8fa62a64c5492472f5780c87` on `analysis/phase6_working_game`. The combined IPL activates the Phase 7 shoulders and Phase 8 deck and retains the Phase 6 lamp. The original approaches remain active. Both source IMG and IDE pairs are copied byte for byte. All 134 saved lateral rail checks match in render and quantized collision at load coordinates. The installer verified all six affected file hashes. [Apply receipt](../analysis/anne_argal_integrated_apply_receipt.json)

Launch `gta_sa.exe` from the disposable copy with that directory as its working directory. Use the map to reach the west approach and follow the same stretch through the east seam. Drive both ways, walk both shoulders at the middle and around the lamp, then stream away and return and reload the test save. Record the test time and location of any bumps, fall-through, missing materials or crashes. [Locator map](../analysis/Anne-Argal-South-map.png)

The owner confirmed the combined site worked in game on 2026-12-02. The loader recorded the new deck, both shoulders and both collision members. The result applies to the installed combination. Separate streaming, save/reload, and runtime headroom measurements remain open. [Gameplay evidence](../TEST_RESULTS.md#phase-79-gameplay-confirmation--2026-12-02) · [Gameplay map](../analysis/Anne-Argal-Phase7-8-Gameplay-Test-Map.png)

The combined package has its own activation journal. The stand-alone Phase 7 and 8 packages require the restored Phase 6 baseline. Use `integrated-patch dry-run` to verify the current installed state. Roll back the CM03 package first if it is active because it changes the combined registration. An approved `integrated-patch rollback` restores the tested Phase 6 scene registration and removes the five combined-trial resources. Scratch rollback was verified. Rollback on the installed copy remains open.

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
$copy = Join-Path (Get-Location).Path 'analysis/phase6_working_game'
$stage = Get-Content analysis/anne_argal_integrated_summary.json -Raw | ConvertFrom-Json
& $python -B tools/world_inspector.py integrated-patch dry-run --package $stage.stage --target $copy
Start-Process -FilePath (Join-Path $copy 'gta_sa.exe') -WorkingDirectory $copy
```
