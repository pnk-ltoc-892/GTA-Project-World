# Regional and full-world generation

The first actual-map road and land batch now uses this CLI with a frozen geographic inventory. Its release path validates the selected polygon, road-node chain, serialized edge incidence and covered area. The target-specific trial adapter checks the current pilot registration and uses the existing journaled installer. See the exact build and recovery commands in the [construction execution plan](../plans/FULL_WORLD_CONSTRUCTION_EXECUTION.md).

Phase 9B adds the `world-generate` command to World Inspector. It compiles jobs from a reviewed plan and the published road graph, stages procedural terrain and road geometry with streamed collision, and places qualified stock buildings. It also records unresolved survey coverage and dependencies. The existing Phase 6–9 commands remain available for reproducing their gameplay pilots. [Execution specification](../plans/FULL_MAP_EXECUTION_SPECIFICATION.md)

## Prepare the reviewed inputs

Plans and their local survey evidence belong under `analysis/`. Supply the following JSON fields. Paths in a plan resolve relative to the plan file. Coordinates are Project Eagle game units.

| Plan field | Contract |
| --- | --- |
| `schema`, `approval` | Schema 1 and the project review or approval reference. Each job also carries its own scoped `approval`. For routine production, cite the recorded scope decision made under the [standing authorization](../AGENTS.MD#modification-rules). |
| `graph` | `path` and `sha256` of the complete published target JSON. Reciprocal edges share one physical alignment. The input must retain the Bullworth isolation decision. |
| `snapshots` | SHA-256 of the current world `index`, asset `catalogue` and original `registration` file. Survey documents carry the same `index_sha256`. |
| `regions` | Dictionary keyed by stable region ID. Each entry contains `survey` and `sha256`. A region without jobs needs a reviewed `disposition` of retained, deferred or isolation-exempt and an `evidence` reference. |
| `road_dispositions` | Reviewed records of `status`, `evidence` and `edges` as graph node pairs. The allowed statuses are retained, deferred and isolation-exempt. |
| `budget` | Positive measured limits for `tile`, `faces_per_model`, `archive_bytes`, `models_per_archive`, `img_slots`, `ipl_slots`, `instances_per_ipl`, `generated_models` and `generated_instances`, plus `model_id_range`, optional `reserved_model_ids`, and a measurement reference in `evidence`. IMG and IPL limits are **free** slots. The tested writer uses IDs up to 65,535, local COL coordinates within the signed compression range, and no newly authored LOD dependencies. |
| `jobs` | List of objects with unique `id`, `kind`, `region`, `approval`, optional integer `level` and optional `depends` job IDs. IDs remain stable across revisions. |
| `road_rules` | Optional rules with `id`, `region`, approved XY `boundary` and a road `job` template. The compiler groups unassigned edges into maximal degree-two chains. Explicit jobs and dispositions take precedence. Closed chains need reviewed splits/sockets. |
| `connections` | Optional rows `[corridor_id, socket, other_id, socket]`. Corridors expose `start` and `end`. Junctions define named boundary edges. The validator compares the endpoints after collision quantization. |

The survey request contains `polygons`, a two-value `z_range` and optional `protected` masks. Survey extracts transformed DFF and COL terrain/road triangles, water, conservative occupied bounds, and unresolved bindings from the index. The draft reports unbounded source candidates. A review can set `approval` and add independently reviewed `complete` masks, or pass `reviewed_complete` and the approval with the request. Complete masks certify the search scope for a missing-surface decision. Survey output keeps `terrain` and `road` layers in separate `render` and `collision` arrays. Use `unknown`, `water` and `protected` to exclude unresolved or reserved areas. Record reviewed surface edits in the survey revision. Bounding boxes and navigation links alone cannot establish absence.

If a surveyed ground or road asset has a different index category, `surface_overrides` maps reviewed placement IDs to `terrain` or `road`. The extractor still requires matching render and collision sources.

| Job kind | Additional fields and behavior |
| --- | --- |
| Terrain | `polygons` is an array of simple outer XY polygon rings. Supply holes with water/protection masks. Give a grid `spacing`, seed and `profile` with XY `datum`, `plane` as [base Z, X slope, Y slope], `max_slope`, and optional `amplitude`, `wavelength` and `road_grade_distance`. Road dependencies provide grading rails and exclude deck faces. Use a common grid and height parameters on independently regenerated shared edges. |
| Road | Provide either `centerline` XYZ points, a published graph `nodes` chain, or a cyclic XYZ `junction` footprint. Specify `width` for strips, with optional `end_width`, `lanes`, elevation pins as [arc-length fraction, Z], `max_grade`, `max_turn` and `retained_ends`. Junction `sockets` maps names to boundary-edge indices. `stock_modules` can shortlist catalogue keys for exact fitting in shorter missing spans. A `bridge` with surveyed `lower_faces`, `span_limit`, `clearance` and `depth` produces a single-span clearance design for review. |
| Terrain and road materials | `material` carries `dictionary`, `texture`, numeric COL `surface`, `draw_distance` and the indexed TXD `source` locator. The source and raster must resolve. The package reuses installed textures. |
| City or district | Supply an XY `boundary`, `streets` with `id`, XYZ `points`, `width`, `sidewalk` and `level`. Streets require measured or dependency-provided support. Give `style_catalogue` with `parcel_defaults` and `styles` indexed by name, `style` or a reviewed `style_context`, `scoring`, `max_instances` and optional `seed`. Each style points to a reference profile in the reusable asset catalogue. Optional `developable` and `exclusions` limit land use, `blocks` selects stable extracted block IDs, and `locked_placements` supplies accepted transforms to revalidate. A city can contain several district jobs and several blocks per job. Group districts under one plan region for a city-wide run. |

## Run from the project workspace

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
$plan = 'analysis/approved_world_plan.json'
$state = 'analysis/world_build'

& $python -B tools/world_inspector.py world-generate survey --survey-request analysis/survey_request.json |
    Set-Content -Encoding utf8 analysis/survey_draft.json

& $python -B tools/world_inspector.py world-generate queue --plan $plan --state $state
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope region --id REGION_ID
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope road --id CORRIDOR_ID
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope city --id DISTRICT_JOB_ID
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope terrain
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope road
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope city
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope world
& $python -B tools/world_inspector.py world-generate resume --plan $plan --state $state
& $python -B tools/world_inspector.py world-generate generate --plan $plan --state $state --scope region --id REGION_ID --force
& $python -B tools/world_inspector.py world-generate validate --plan $plan --state $state
& $python -B tools/world_inspector.py world-generate export --plan $plan --state $state
```

Use the same state directory for stable model IDs across revisions. SQLite transactions checkpoint each result. Inputs and completed dependency outputs fingerprint reusable jobs. Resume retries failed work and runs pending work. A revised survey or plan supplies new evidence for unresolved work. Force generation invalidates dependent checkpoints. Validation checks script outcomes, graph coverage, cross-job geometry and nominated road sockets. Export requires a valid plan, then writes a content-addressed package with checksums and registration backup under the staging directory. Use its manifest to compare installed and proposed paths. Use the [production installer](ENGINE_CAPACITY_AND_DEPLOYMENT.md) for supported packages on the designated copy. It must verify the before-hash and, on rollback, restore the parent registration before removing matching unreferenced payloads.

## Qualification boundary

The published graph provides 150,370 physical anchor-pair keys for disposition. The local installation lacks a reviewed full-world land-use and surface atlas, a complete set of dispositions and a measured regional streaming budget. Its generation queue remains incomplete until those inputs exist. The current stage is an additive static overlay. Bridge structures, general grade-separated clearances, production LOD allocation, engine budgets under adjacent streaming loads, and whole-world gameplay and rollback require qualification. The staged package is suitable for offline inspection. [Coverage baseline](WORLD_COVERAGE_BASELINE.md) · [Engine constraints](ENGINE_CONSTRAINTS.md)
