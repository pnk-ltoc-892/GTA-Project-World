# Project Eagle test results

## Phase 4 asset intelligence · 2026-12-02

| Check | Result |
| --- | --- |
| `python -B -m unittest discover -s tests -v` | 18 passed, including existing installed-world landmarks and new material, render-section, duplicate binding, missing collision, correction, parcel screening and cache tests. |
| `world_inspector.py view --smoke` and `view --asset-smoke` | Passed. The asset browser found bridge model 21556, drew its local hull and focused placement 99713 on the existing map. The normal map smoke also passed. |
| Installed catalogue | 67,256 profiles and 1,463 sampled city or district profiles. The cold build decoded 67,197 mesh entries. A profile rules refresh reused all 67,197. A repeat build reused the catalogue with zero mesh decodes. SQLite integrity and foreign keys passed. |
| Liberty City bridge control | `arc_bridge.dff` resolves inside its IMG. Observed LOD model 21629 and indexed collision bounds are present. DFF metadata records 1,596 vertices, 774 triangles and four base texture names. Automatic sockets remain unknown. |
| Representative queries | Deterministic lists for rectangular residential parcel fit with Liberty City usage, flat terrain extent/relief, and model-local road width/heading. `gtw_road1B10` yields two 10-unit render sections and adjacent candidates. |
| Source integrity | The original world-index SHA-256 remains `326996cfd37f7260df0b37f57ae22749c1fc17d9961ae192c78e20416af3014e`. The catalogue writes under `analysis/`, using read-only source handles. |

The bridge check compares the indexed installation and Inspector hull/placement. In-engine appearance, active texture and collision precedence, and traversability require a working-copy trial. Taxonomy and fit remain screening tools. True setbacks, block areas, geometric street spacing, architectural styles, frontage and verified contact surfaces are still open. [Asset library guide](docs/ASSET_LIBRARY.md) · [Phase 5](plans/PHASE_05.md)
