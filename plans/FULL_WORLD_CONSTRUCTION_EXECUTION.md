# Full-world construction execution

Use the frozen land and graph inventory as the denominator. Resume from the receipt named by the active pointer and reconcile it with the construction ledger before selecting work. Qualify and install each reversible batch under standing authorization. The cumulative release validator checks the installed parent, shared collision-grid edges, surface union, unique graph pairs and the registration change. Apply measured resource budgets per archive and check seams, dependencies and streaming across the installed set. [Active installation](../analysis/active_construction_receipt.json) · [Construction ledger](../analysis/construction_backlog.json)

| Sequence | Geographical scope | Release requirement |
| --- | --- | --- |
| B1 · Installed | RDREG03, 31,250 units², nine published graph pairs and 217.21 road units | 19 model/placement pairs installed and verified. Record gameplay while the eastern approach proceeds. |
| B2 · Eastern approach installed | B1 east end to stock `redl_road77`, 439.91 fitted units | Paired stock and generated attachment verified. Both archives loaded in game. Drive the installed connection and check the streamed seams. |
| B3 · Western approach partially installed | B1 west end to stock `cors_road22`, 2,735.35 surveyed units | Read the last installed socket from the active release before extending the dry route. Retain completed junctions. Water record 631 intersects the final 430 units and requires a qualified crossing. Verify the eventual attachment to stock pavement and drive the route in game. |
| B4 · Primary regional routes | Published anchor routes for groups 1–13, 15–16 and 22–28, including shared paths | Use the priority ledger, merge shared segment ownership and test each new connection into an existing developed region. Advance a geographically unrelated clear region while a structure is deferred. |
| B5 · Remaining land and roads | Every remaining owned component in those groups, owner 0, local Bullworth work in group 14, and out-of-frame dispositions | Fill screened dry interiors in regional batches. Reconcile coast conflicts, protected subpolygons, level-specific repairs and unclassified secondary routes. Preserve Bullworth isolation. |
| World logic | Every applicable district, route and regional boundary as its physical dependencies qualify | Verify vehicle routes in the intended directions, pedestrian crossings and access, traffic and population behavior, streaming transitions and save/reload. Record the installed revision, route and observed result. Track failed and untested behaviors by location. |
| World release | All 23 groups, 72 map zones, unzoned land, outlier and entire published network | Every area and interval has exactly one approved disposition. All required generated assets are validated, staged, installed and runtime tested. Report still-deferred geography or explicit owner-approved exclusions. |

## Reproduce the original B1 release

These commands operate from the workspace. The ledger reads the private installed game and existing world index. It writes derived data only under `analysis/`. The plan and historic logs remain private. Use the same checkpoint directory for stable model IDs.

```powershell
$py = 'C:\msys64\ucrt64\bin\python.exe'
$plan = 'analysis/phase9c_construction_batch/plan.json'
$state = 'analysis/phase9c_construction_batch/state'
& $py -B tools/pe_construction_ledger.py
& $py -B tools/pe_construction_batch.py
& $py -B tools/world_inspector.py world-generate queue --plan $plan --state $state
& $py -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope region --id 23
& $py -B tools/world_inspector.py world-generate validate --plan $plan --state $state
$build = & $py -B tools/world_inspector.py world-generate export --plan $plan --state $state | ConvertFrom-Json
& $py -B tools/pe_construction_batch.py --record-stage (Join-Path $build.stage 'manifest.json')
$target = 'analysis/phase6_working_game'
$release = Get-Content -Raw analysis/phase9c_construction_batch/deployment_rehearsal.json | ConvertFrom-Json
& $py -B tools/pe_construction_trial.py dry-run --package $release.package --target $target
```

Verify the exit code of each step before continuing. Use `world-generate resume --plan $plan --state $state` after interruption. A job with unresolved geometry needs corrected evidence or configuration before retry. When B2 is frozen, add it to the reviewed inventory and generate against that revision. Keep the registry across releases so model IDs retain their owners. World-scale commands are documented in the regional CLI guide. Point them at the future complete approved world plan. The B1 plan describes two jobs. For the next batch, derive a new scope from the full-world ledger, verify its evidence and bind the package to the installed parent under standing authorization. [CLI](../docs/WORLD_BUILD.md) · [Capacity and exact trial commands](../docs/ENGINE_CAPACITY_AND_DEPLOYMENT.md)

## Coverage accounting

The 11 December release installed 605 terrain batches and retained 177 constructed road intervals. The full-network survey checks all 150,370 published intervals against source geometry. It identified 66 primary-route leads bounded by stock contacts and five with an open end. A lead can cross existing pavement carried by a differently classified model. Before laying road, inspect the entire proposed width, original surfaces at all levels, water and the current installed overlay. Qualify both attachments and keep traffic and pedestrian observations open for the route. [Current installation](../analysis/active_construction_receipt.json) · [Network survey](../analysis/phase9c_primary_route_surveys/primary_road_survey.json) · [Detailed cross-sections](../analysis/phase9c_primary_route_surveys/bounded_cross_sections.json)

On 10 December the cumulative build reached 17,706 installed dry cells across 536 geographic batches. Three newly represented region groups passed actual ground-contact sampling on this release. The western road ends at `fla4:2024:128`. Use the measured stock edge and water transects to qualify the bank, bridge and junction. Keep the 12 open navigation links and local traffic, pedestrian and reload checks in the queue. [Current coverage](../analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/terrain-coverage.svg) · [Field results](../TEST_RESULTS.md) · [Western crossing](../docs/PRIMARY_ROAD_CONSTRUCTION_PLAN.md)

At the 5 December checkpoint through `fla4:2025:11`, the cumulative road assembly covered 2,986.39 road units across 175 published graph pairs. The dry-interior layer had 14,044 installed cells. Track later increments from the active pointer and remaining geography from the ledger. Open world-logic checks include lane geometry, neighboring links, pedestrian access and actual traffic along the route. [Road checkpoint](../analysis/phase9c_western_approach/outgoing_to_2025_11/cumulative/installation_receipt.json) · [Dry-interior field checks](../analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/455/91c32c499218baf5958f8e2d99181f60e16206831c3a8b9ccab7340c370fb78b/runtime/field_coverage.json)

Area and length refer to horizontal projection in game units. Count the union of serialized road and terrain once. Retained geometry, water and protection keep their own classes. Keep ambiguous and failed work visible in the denominator. Packet counts distinguish model definitions, DFFs, COL records, archive members and IPL placements. Runtime state advances only from a receipt tied to the exact installation and route. [Geographical inventory](../analysis/regional_terrain_ledger.geojson) · [Coverage and remainder](../analysis/construction_backlog.json)
