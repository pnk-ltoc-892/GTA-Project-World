# Reconstruction architecture decisions

| ID | Decision and reason | Revisit when |
| --- | --- | --- |
| D01 | Extend the v1 index logically through a revisioned planning sidecar. The index builder atomically replaces its output; embedding hand edits in that file would lose approvals. | A validated migration preserves both source indexes and user revisions across rebuilds. |
| D02 | Use source locators and dependency fingerprints for persistent identity; reserve game IDs only at export. SQLite row IDs and IMG basenames have narrower scope. | A supported format lacks a stable locator; define a versioned locator for that format. |
| D03 | Separate observation, intent and proposed geometry. Preserve existing developed areas and existing infrastructure by default. | A reviewer approves a scoped change to a lock or socket. |
| D04 | One upstream graph/elevation solution owns seam samples. Independent terrain and road consumers read the same anchors. | Trials show the selected constraints cannot represent a needed bridge, tunnel or junction. |
| D05 | Start with existing IDs and text placement into a qualified working-copy registration path. No first-trial dependency on custom binary writers. | Reuse cannot fit an approved gap and round-trip plus runtime tests qualify the required writer. |
| D06 | Keep the existing Tk viewer and CLI. Expose the same query/result interface to both. Use optional GIS tooling only at the import boundary. | A measured usability, precision or performance limit justifies a specific dependency. |
| D07 | Treat 250-unit chunks, sampling intervals and all fit thresholds as design parameters. Keep FLA4 addresses, zone codes, LOD references and streamed ownership in their authored namespaces. | A documented fixture justifies changing parameter versions and revalidating affected revisions. |
| D08 | The project owner directed that Bullworth (BLW01, region 14) remain intentionally isolated from the primary road network. This exception is recorded in the published Phase 5 target. | The project owner explicitly revises the isolation decision. |
| D09 | Qualify physical seams with sampled render and COL faces before generation. Anne–Argal South exposed an actual coverage gap while two higher-ranked navigation leads crossed existing geometry. | A larger site requires wider surface readers or a survey of unsampled coverage. |
| D10 | Stage two new static DFF/COL3 models and one reused placement for Anne–Argal South. The measured module alternatives failed seam fit or asset qualification. Pack assets into a new IMG and use add-only registration on the approved copy. | Live load, contact or streaming reveals an unsupported format or registration assumption. |

Open decisions include active mod precedence, safe runtime headroom, exact face and lane format coverage, package registration, traffic/GPS writer support, and suitable GIS source and projection. Each has an experiment or a blocking dependency in the [constraints](ENGINE_CONSTRAINTS.md) and [phase backlog](../plans/IMPLEMENTATION_BACKLOG.md).
