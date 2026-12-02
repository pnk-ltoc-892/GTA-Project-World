# Phase 4 asset library

World Inspector reads the installation through the existing schema 1 observation index. The asset library adds a local `analysis/asset_registry.sqlite` database of model profiles, usages, LOD links, style summaries and reviewed corrections. The game and the observation index are read-only inputs.

## Run

Use Python 3.12 or later with SQLite RTree. On this workstation:

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/world_inspector.py assets-build
& $python -B tools/world_inspector.py view
```

Open **Asset library** in the viewer. Search name or model ID, filter category and subtype, choose an authored zone and inspect its counts and distributions. The preview draws the model-local hull and any candidate end sections. **Show placements** highlights all indexed instances of the selected variant. **Correct selection** accepts a category/subtype review or two model-local sockets with XYZ, XY outward direction and width. Supply a note so later reviewers can trace the decision.

## Interfaces

```powershell
& $python -B tools/world_inspector.py assets 21556 --include-rejected
& $python -B tools/world_inspector.py assets --category road --road-width 10 --heading 0 --limit 5
& $python -B tools/world_inspector.py assets --category road --subtype bridge --span 20 --include-rejected --limit 5
& $python -B tools/world_inspector.py assets --category building --subtype residential --plot 24 28 --style city:LC01:29 --limit 5
& $python -B tools/world_inspector.py assets --category terrain --subtype flat --terrain-extent 60 60 --max-relief 3 --limit 5
& $python -B tools/world_inspector.py asset KEY
& $python -B tools/world_inspector.py asset-mates KEY --end 0
& $python -B tools/world_inspector.py styles city:LC01:29
& $python -B tools/world_inspector.py asset-correct KEY --category road --subtype bridge --note 'Reviewed model and its authored placement'
```

Use the key from an `assets` query. Optional `--sockets` takes a JSON array of two objects with `position`, `direction`, and `width`. `assets --include-rejected` reports failed fit tests. If a corrected category or socket has stale evidence it appears inactive; review against the new profile before saving again.

## Evidence and ranking

Profiles start with observed model bindings, unused IDE definitions and unbound DFF occurrences in the manifest-selected index. A DFF that only appears as an alternate remains in its candidate's dependency list. The stable profile key includes the authored definition, model ID and exact model source where known. Each archive source retains the member spelling and directory index. Details include alternative models and dictionaries, transitive TXD parent names and candidates, candidate collision records, and transitive observed LOD profiles. Counts refer to authored usage; runtime precedence requires separate evidence.

Local dimensions and hull come from indexed or decoded DFF vertices. Bounded clump and geometry readers supply root frame origins, complexity and base material texture names. A listed texture name is a model dependency lead. Raster resolution and plugin texture stages need a version-specific reader. [RenderWare geometry and material stream reference](https://github.com/aap/librw/blob/master/src/geometry.cpp)

Taxonomy combines IDE role, model and texture terms, actual geometry and authored usage. Shape-derived tall or flat labels have thresholds. Ambiguous bindings, unsupported geometry, missing collision and dependent arrangements require review. Large suspected combined building meshes are excluded from parcel searches. The user can correct labels and end sections, with evidence tied to the underlying profile fingerprint. Corrections do not confer export approval.

A pair of automatic road sockets comes from the exposed end edges of contiguous upward-facing render triangles. These supply endpoints, outward directions, widths and elevation difference where measurable. Stepped, wide-crossfall, stacked or fragmented ends can remain unknown. The width/span filter uses a 10% tolerance, and the axis filter uses 10 degrees from the requested model-local heading. Adjacent-module lookup computes the rigid rotation needed to oppose the selected outward direction. It screens geometry only. Lane count, markings, exact curve topology and collision-face continuity need additional evidence.

Parcel fit uses the local bounding envelope in the two orthogonal orientations and requires at least two game units on each building axis. Terrain extent uses the corresponding rotated envelope and maximum relief. Candidate ranking uses eligibility, fit error, classification confidence, style usage, observed exterior frequency, name and stable key. A positive match is a fit candidate for inspection. Survey all frontage, ground contact, supporting collision, locks and dependencies before using it in a generator.

City and district profiles use exterior non-LOD placement origins within authored XYZ zone bounds. Overlapping zones are independent samples and their counts should not be added. Heights, box areas, type counts, densities, repeated models and 50-unit neighborhood co-occurrences are measured from indexed assets and inferred taxonomy. Confirmed setbacks, street spacing, blocks, entrances and architectural style are currently unknown. AABBs and navigation links cannot establish those properties. Procedural defaults remain a separate empty field until approved.

## Refresh and recovery

Run `assets-build` after an Inspector rebuild. The catalogue caches by index digest and source inventory signature. Unchanged builds decode zero meshes. On an index change, retained source/extent stamps reuse unaffected DFF metadata and only stale entries decode again. A container change invalidates its members. The refresh transaction preserves the old catalogue on failure and keeps correction records attached to their prior evidence. If installed sources changed, rebuild the observation index before refreshing. The generated database stays excluded from Git. Back it up locally to preserve review corrections, then close the viewer before restoring a backup.

See [validation results](../TEST_RESULTS.md) and the [remaining surface qualification](../plans/PHASE_05.md).
