# Engine capacity and reversible deployment

| Resource | Actual installed or measured evidence | B1 demand |
| --- | --- | --- |
| Model IDs | Installed FLA log assigns 200,000 DFF IDs and 65,000 entries each for TXD and COL. The tested COL3 writer uses 16-bit model hints. The exporter screens stock IDE and placement IDs, with an additional check against the active pilot IDEs. | 19 new unique model IDs, 19 IDE definitions, 19 DFF members, 19 static IPL placements. No new texture dictionary. |
| Archives and placements | 512 configured IMG slots, 2,560 binary IPL slots and 24,000 configured INST/file. Source registration contains 60 IMG, 183 IDE and 268 IPL directives. The pilot disposable registration contains 63, 186 and 270 respectively. These are file registrations and can differ from live slot usage. | One IMG, one IDE file, one IPL file, one packed COL member with 19 model records. The IMG is 124,928 bytes. |
| Faces and collision | Earlier positive gameplay included two terrain models with 660 and 640 triangles and a 520-triangle deck. | 460 terrain and 880 road triangles across 12 and 7 models respectively. Peak per-model face count is 295. Render/COL round trip and full boundary incidence passed. |
| Streaming, draw and LOD | 2,048 MiB configured streaming memory, 3,000 handles, 15,000 visible LOD pointers. PECore reports an 80 FPS cap. Historical logs contain no route-specific resident peaks or p95/p99 frame times. | 150-unit draw distance, one reused stock TXD, zero new LOD placements. Measure the far approach, sudden visibility and collision streaming during B1. |
| Offline scale fixture | The two-region fixture staged 1,301 unique model definitions/DFFs, 1,301 placements, 21 IMG files, 21 IDEs, two IPLs and one registration file. | Separate offline format evidence. Fixture size gives no live-world capacity estimate. |

B1 uses one installed material dictionary, `argalcode`, and the stock rasters `mountainsfs_dt_road` and `grasslong256`. Its offline budget caps face count at 650 per model, archive size at 1 MiB and models at 64. Dynamic memory headroom remains unmeasured. Keep the installed adjuster values for the trial. [Staging budget](../config/construction_batch.json) · [Engine evidence](ENGINE_CONSTRAINTS.md)

## Disposable trial

The source-baseline export and disposable trial package have separate manifests. The trial keeps the existing Anne–Argal and CM03 registrations, pins their dependencies and backs up the exact current disposable registration. Its dry-run passed against that game copy. A scratch copy of the 17 relevant baseline files passed apply, repeat apply, rollback and repeat rollback with identical final membership and hashes. There is no B1 gameplay receipt yet. [Dry-run and rollback rehearsal](../analysis/phase9c_construction_batch/deployment_rehearsal.json)

B1 is installed on the designated disposable copy. Use standing authorization for reversible production batches. The CLI arguments bind the operation to the exact verified manifest and target and can be supplied directly from the release record. Run dry-run and apply with the game closed. [Installation receipt](../analysis/phase9c_construction_batch/installation_receipt.json)

```powershell
$py = 'C:\msys64\ucrt64\bin\python.exe'
$target = 'analysis/phase6_working_game'
$sha = '12b1d1ebb57f17f7aa264b5a73a3b956cdae4ac7a4bb76e81578cfe86459545a'
$package = "analysis/phase9c_construction_batch/trial_packages/$sha"
& $py -B tools/pe_construction_trial.py dry-run --package $package --target $target
& $py -B tools/pe_construction_trial.py apply --package $package --target $target --approved-target $target --approval $sha
```

For recovery or a scheduled rollback check, restore the recorded parent with the following command. Reapply a passing production batch after a rollback check.

```powershell
& $py -B tools/pe_construction_trial.py rollback --package $package --target $target --approved-target $target --approval $sha
```

The shared installer journals the manifest and target, verifies new resources before registration, and restores registration before removing hash-matched payloads. A diverged file stops the transaction for review. Re-running the same approved action recovers interrupted known states. The B1 adapter currently supports the recorded CM03 parent. Bind later cumulative releases to their actual parent registration, ID registry and active archive members.

## Progressive capacity measurement

Capture a cold baseline, a warm baseline and the same two runs with B1. Record settings, route, elapsed load time, frames and p95/p99 frame time, peak process working set, reported streaming memory if available, missing models and collision delay. Keep unavailable counters explicitly unknown. Record a screenshot or loader evidence at both ends, test save/reload and rehearse rollback on the actual disposable copy. Use zero missing collision, zero new loader faults and stable reload as release requirements. Set the performance margin from the measured baseline variance.

Next stage the 440-unit eastern approach with B1 in the same streaming halo. Then stage a second adjoining interval, followed by a geographically unrelated region. Increase only one major resource dimension per measurement. Record actual maximum resident models and frame-time delta before increasing the budget. A working B1 qualifies its measured footprint. Dense city sectors, LOD-heavy roads and bridges require separate measurements.
