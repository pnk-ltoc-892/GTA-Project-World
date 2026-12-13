# Phase 9 independent architecture and implementation review

**Decision — REQUIRES CORRECTIONS.** The Cottonmouth calibration is a reproducible offline prototype. Phase 9 acceptance requires a reviewed in-world block, a correct buildability and support check, and an approved game trial. The current preview is suitable as a regression fixture. Hold production parcel, placement and access handoffs to Phase 10 until the relevant gates in the remediation plan pass. No critical defect prevents further offline development.

Reviewed implementation commit `66e00f7` against the Phase 9 brief, the pre-implementation plan at `ce33f41`, the plan introduced by `66e00f7`, architecture decision D13 and the canonical world model. D13 supports using the calibration for development. The original and updated plans both require a reviewed real district for promotion. [Phase specification](../plans/PHASE_09.md) · [Canonical model](WORLD_DATA_SCHEMA.md) · [Decisions](DECISIONS.md)

**Follow-up · 2026-12-02.** After this review, the owner confirmed gameplay at the approved one-building CM03 site. The loader recorded stock model 111261. This supplies initial engine evidence for the stock placement. Detailed runtime checks, installed-package rollback and real multi-block promotion remain open. [Gameplay evidence](../TEST_RESULTS.md#phase-79-gameplay-confirmation--2026-12-02)

## Independently verified

- Reran all 47 tests and the Tk city-generation smoke test. Independently rebuilt the default calibration twice in 1.386 and 1.226 seconds. All five manifest-listed files and the manifest itself matched the staged bytes. Manifest SHA-256 is `71d314b03e781846e9cefc6672f96cf8e7889102874ed68929745faad3473ae4`.
- Read the 17 recorded dependencies directly from their loose paths or indexed VER2 member slots. Member names, lengths and SHA-256 hashes matched. The three selected models, `cms_oldh13`, `cms_oldh24` and `cms_oldh26`, each had a single candidate IDE, DFF, TXD and COL in their indexed profiles. All three declare `facade_verified=false`. Exact source bytes and parser results are offline evidence. Loader precedence, actual doorway access, collision and streaming remain open. [Asset qualification](../tools/pe_urban.py#L50) · [Engine constraints](ENGINE_CONSTRAINTS.md)
- The staged manifest says `deployable=false`. It contains a stock text IPL preview with synthetic coordinates and no game-path registration or backup. The existing patch reader rejected it. The disposable copy contains the Phase 6 journal for `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1` and no Phase 9 registration. The only runtime receipt is Phase 6. The review ran without game writes or a game launch. [Export](../tools/pe_urban.py#L227) · [Patch reader](../tools/pe_prototype_patch.py#L47) · [Phase 6 trial](ANNE_ARGAL_TRIAL.md)

## Findings

| ID | Severity and status | Evidence and consequence |
| --- | --- | --- |
| H1 | **High · confirmed acceptance gap** | `build` always calls `fixture`, enforces exactly one block, supplies a hardcoded zoning context and always passes a style override. The published road entry is checked for the isolation exception, but road edges and physical frontage are absent from generation inputs. `survey` always emits an empty developable set. The city selector changes the observations while generation stays on the fixture. CM02 is a legitimate read-only lead and its 20-unit relief screen found no match. The implemented entry points cannot validate an approved world-space block, promote a district or prove independence of unrelated blocks. [Survey and fixture](../tools/pe_urban.py#L172) · [Build and selection](../tools/pe_urban.py#L269) · [Inspector](../tools/pe_urban_view.py#L92) |
| H2 | **High · confirmed geometry defects** | Same-level, disconnected nested street loops produce two overlapping block exteriors, of areas 1,600 and 144. Separate street levels also return overlapping XY faces, with no downstream ground-level allocation contract. Consecutive street spans produce independent right-of-way rectangles. For a right-angle bend, `(10.5, -0.5)` is on the Phase 8 road surface but outside both reserved rectangles. The validator also accepts a translated, same-area parcel entirely outside its available land. These behaviors defeat the canonical hole, protection and union-coverage guarantees once geometries extend past the calibration. [Road reservations and topology](../tools/pe_urban_geometry.py#L112) · [Parcel coverage validator](../tools/pe_urban_engine.py#L223) |
| H3 | **High · confirmed foundation false pass** | `GroundSurface.support` clips render and collision separately and samples each set of clipped vertices plus regularly spaced points. It misses intersections between their triangulation edges. A one-unit square with alternating corner heights and opposite diagonals passed with 21 samples. A direct query at its center rejected a 0.10-unit render/collision disagreement under the 0.06-unit tolerance. This can admit a rigid placement over mismatched support even when projected coverage is complete. Stock foundation qualification also relies on the lowest COL triangle vertices and overall render bounds. Whether those vertices represent a usable structural base for a given model is unverified. [Ground support](../tools/pe_urban_engine.py#L59) · [Stock foundations](../tools/pe_urban.py#L50) |
| H4 | **High · confirmed revision and lock defects** | `--previous` accepts editable scene JSON without verifying manifest bytes or an approved revision. A modified prior quaternion with squared norm 1.004802 was accepted, preserved and serialized unchanged. A locked `cms_oldh26` with qualified height 8.4044776 survives a cap of 8.403 because the catalogue height is 8.4027052 and the final validator omits the exact height check. The regular selector checks the qualified height. This violates the contract that incompatible locks block regeneration and the canonical requirement to preserve approved transforms and provenance. [Revision and lock checks](../tools/pe_urban.py#L257) · [Qualification shortlist](../tools/pe_urban.py#L90) · [Selection and final validation](../tools/pe_urban_engine.py#L195) |
| H5 | **High · open engine and rollback qualification** | There is no Phase 9 game trial, loader receipt, registration package, save/reload evidence, streaming margin, or before/after rollback inventory. The stock IPL round trip and existing Phase 6 loader evidence establish a plausible route for a future small trial. They do not establish engine compatibility for the Phase 9 models, their assets or their proposed location. The preview's refusal by the patch reader is appropriate. [Preview format](../tools/pe_urban.py#L227) · [Runtime acceptance](URBAN_GENERATION.md#in-world-acceptance) |
| M1 | **Medium · confirmed scaling cost, unverified production impact** | On the same local run, the block extractor processed 100, 300 and 600 disjoint edges in 0.0176, 0.1244 and 0.4936 seconds. Its all-pairs edge pass and the validator's all-pairs polygon pass are quadratic. Build also hashes the full world index, loads the catalogue source map, and probes ground repeatedly per candidate. These costs are acceptable at calibration scale. No multi-block workload, memory ceiling or UI responsiveness budget is demonstrated. [Edge validation](../tools/pe_urban_geometry.py#L155) · [Build](../tools/pe_urban.py#L269) · [Ground placement](../tools/pe_urban_engine.py#L144) |
| M2 | **Medium · confirmed diagnostics and snapshot risk** | Passing the urban configuration file as `--previous` with a lock raises an uncaught `KeyError: 'index_sha256'` and prints a traceback. Build hashes the world index before separate survey and build reads and verifies stock files at the end. A mid-run index replacement is an untested mixed-snapshot risk. Phase 6 and Phase 8 already use an end-of-build index signature check. [CLI path](../tools/world_inspector.py#L185) · [Lock reader](../tools/pe_urban.py#L257) · [Existing snapshot check](../tools/pe_prototype_site.py#L201) |
| L1 | **Low · confirmed preview representation gap** | The pattern library advertises three reservation roles for some styles, then zips them with exactly two geometries. For example, suburban parking and the low-rise fence line are listed in the pattern, but the generated parcel carries no such reservation. Phase 10 needs an explicit distinction between intended roles and realized geometry. [Patterns](../tools/pe_urban_engine.py#L105) |

## Architecture and acceptance assessment

| Review area | Result |
| --- | --- |
| Reuse, interfaces and maintainability | Appropriate use of the existing read-only index, catalogue, installed parsers, terrain solver, Phase 8 section generator, Tk Inspector and content-addressed publisher. The main path couples fixture input, candidate screening, allocation and report generation in one function. Separate the input adapter and prepare one bounded real site while keeping the existing geometry modules. [Architecture](WORLD_GENERATION_ARCHITECTURE.md) |
| Spatial correctness and preservation | The reviewed package creates no live placements. The default calibration preserves its intentional reserves and passes its simple frontage and fit checks. H2 and H3 prevent those checks from justifying preservation of a real district. Real water, roads, developed structures, approved parks and unknown footprints need to reach the same exact validation path. [Protection rules](REGION_CLASSIFICATION.md) |
| Determinism and independent regeneration | Byte-identical default rebuild and same-block lock preservation were demonstrated. A different seed and density can preserve a lock in the fixture. Canonical owner, parent and approval identity, cross-block inventory/repetition scope, stable unaffected output and concurrent revision publication were unverified. [Tests](../tests/test_urban.py#L80) |
| Stock dependencies and engine compatibility | Strong indexed provenance for the chosen stock models and bounded render/COL parsing. Direct TXD candidates resolve offline. Full material, collider choice, facade choice, registered LOD behavior and configured pool headroom remain runtime or site questions. Current code introduces no new binary writer. |
| Export, rollback and subsequent phases | Keep calibration exports as review-only artifacts. Use a source-qualified and explicitly approved working-copy package to test text IPL activation and byte-identical restore. Treat Phase 9 results as provisional inputs to Phase 10 and later navigation until in-world clearance, access, locks and replay are validated. [Phase 10 specification](../plans/PHASE_10.md) |

## Minimal reproduction

Run from the workspace with `PYTHONPATH=tools` and the project's Python interpreter. These probes use synthetic inputs or read-only staged data. Expected corrected behavior is specified in the remediation plan.

```python
from pe_terrain_engine import area
from pe_urban_engine import CityValidator, GroundSurface
from pe_urban_geometry import CityBlockExtractor, LocalStreetPlanner, overlaps, rect

def road(key, points):
    return {"id": key, "points": [(*p, 0) for p in points],
            "width": 2, "sidewalk": 0, "level": 0}

outer, inner = rect(0, 0, 40, 40), rect(14, 14, 26, 26)
streets = LocalStreetPlanner().import_layout([
    road("outer", (*outer, outer[0])), road("inner", (*inner, inner[0])),
])
blocks = CityBlockExtractor().extract(streets, rect(-2, -2, 42, 42))
print([area(b["polygon"]) for b in blocks], overlaps(*(b["polygon"] for b in blocks)))
# Reviewed output: [1600.0, 144.0] True

translated = {"parcels": [{"key": "p", "polygon": rect(20, 20, 30, 30)}],
              "residual": [], "available": [rect(0, 0, 10, 10)]}
print(CityValidator().validate([translated], [], [], {"max_repeat": 1}, 1, None, []))
# Reviewed output reports max_area_delta=0 and no overlap, despite the displaced parcel.

a, b, c, d = (0, 0, 0), (1, 0, .1), (1, 1, 0), (0, 1, .1)
surface = GroundSurface([(a, b, c), (a, c, d)], [(a, b, d), (b, c, d)])
print(len(surface.support(rect(0, 0, 1, 1))))  # Reviewed output: 21
surface.height((.5, .5))  # Raises: ground render and collision disagree
```

For the lock regressions, load the default staged `scene.json` into memory and select the parcel whose placement is `cms_oldh26`. Build with `height=8.403`, `density=0`, that scene as `revision`, and that parcel as the sole lock. The reviewed implementation retains the over-cap model. For the transform case, set the first two components of the first placement's stored quaternion to `0.049` without changing its footprint, and lock that parcel at `density=0`. The reviewed implementation returns the edited quaternion. Run `urban-preview --previous config/urban_cottonmouth.json --lock example --dry-run` to reproduce the malformed-revision diagnostic. [Implementation-ready remediation](../plans/PHASE_09_REMEDIATION.md)
