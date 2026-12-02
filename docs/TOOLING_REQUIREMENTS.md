# Tooling requirements

The shipped audit uses Python standard-library readers for directory enumeration, local text scans, IMG VER2 directories, bounded binary IPL headers and FLA4 extent/count checks. Packaged programs and third-party parsers were evaluated from local or upstream evidence and were not installed or executed.

| Candidate | Use on the installed corpus | Fit and remaining work |
| --- | --- | --- |
| SATK GTA | First candidate for low-level read-only IMG v1/v2, text/binary IPL, IDE, ZON, resource DAT, water, DFF/TXD, COL and GXT readers. | MIT, Python 3.12+. Feed explicit paths or bounded member slices. Its higher-level index and SQLite cache have vanilla/profile assumptions and disk side effects. Compare local fixtures first, including expanded IDs and PE-specific sections. [Format docs](https://github.com/qxlies/satk-gta/blob/main/docs/en/formats.md) [Index docs](https://github.com/qxlies/satk-gta/blob/main/docs/en/index.md) [Packaging](https://github.com/qxlies/satk-gta/blob/main/pyproject.toml) |
| INU Core GTA | Independent Python implementation for IMG, text/binary IPL, IDE, DFF, TXD, COL, zones, water and resource DAT comparisons. | GPL-3.0, Python 3.9+ with NumPy. It includes writers. Use reader entry points only. Its map and path helpers have stock routing assumptions, so validate 64×64 FLA4 sectors, custom sections and reference semantics separately. [Project and source](https://github.com/INU-ez/INU_Core_GTA) |
| rwfury | Candidate for RenderWare chunk processing and comparison against stock-style loose navigation. | MIT, Python 3.10+, no dependencies listed. Upstream documents stock NODES and Fastman92 VER2/VER3. Installed archive members use FLA4, which needs validated custom handling. [Project documentation](https://github.com/Hancapo/rwfury) |
| DragonFF | Blender inspection for selected DFF, TXD and COL assets and imported placements. | Use a curated fixture and explicit archive resolution. Its map fallback has stock archive assumptions and needs characterization on the expanded PE scene. [Map importer](https://github.com/Parik27/DragonFF/wiki/Map-Importer) [Map source](https://github.com/Parik27/DragonFF/blob/master/gtaLib/map.py) |
| Fastman92 upstream | Reference for map sector formulas and the expandable path loader. | Version-match source when possible and test any layout against installed member boundaries and IDs. The 4,096 FLA4 members all pass the observed terminator calculation. More decoding is needed for the meaning of traffic flags and vehicle links. [Source and releases](https://github.com/fastman92/fastman92_limit_adjuster) |
| Sanny Builder, PE analysis | Script decompilation and static module analysis. | Use the installed CLEO version and PECore opcode definitions when available. A stock opcode table may mislabel PE-specific behavior. PE imports, exports and strings are inspectable statically. Hook ordering requires additional evidence. [Sanny Builder source and releases](https://github.com/sannybuilder/dev) [Ghidra](https://github.com/NationalSecurityAgency/ghidra) [pefile](https://github.com/erocarrera/pefile) |

## Validation fixtures

- `game/S&S/Cdimages/vice/GAME_BINVC.IMG::airport_stream0.ipl` tests the IMG index, binary IPL header and INST records. Include a CARS-bearing member when comparing reader coverage.
- `game/S&S/maps/lc/comn.ipl`, `game/S&S/Cdimages/liberty/comNtop.ide` and `game/S&S/Cdimages/liberty/GAME_LC.IMG` test an IPL-to-IDE-to-model-and-texture chain. Add collision record resolution and LOD link checks before interpreting geometry.
- `game/S&S/Cdimages/default/paths.img::nodes1134.dat` tests FLA4. The five count words are 704 total, 282 vehicle, 422 pedestrian, 293 car links and 1,460 adjacency entries. `nodes2927.dat` in the same archive supplies an edge test where stored ownership differs from coordinate-derived ownership.
- `game/S&S/Cdimages/default/radar.img::radar0.txd` tests a 256×256 DXT1 tile. Match known landmarks before fixing image-axis orientation. `game/ProperRadarSA.txd` requires separate mapping.
- `game/S&S/Cdimages/perra/int_perra.ide` and `game/S&S/AirportBlips.ipl` test preservation of custom section names. `game/S&S/maps/pt/peachprops.ipl:1179–1185` tests missing interior fields and mixed delimiters.
- `game/data/pecore_gps_graph.pegg` and `game/data/weather_graph_grid.pewg` need separate schema validation. Treat the header/count probes as fixtures and leave undocumented fields opaque until their reader behavior is corroborated.

The installed `game/img_builder.py` and `game/Img creation tool.py` are authoring utilities that can write archives. The bundled GGMM is likewise an editor. Their source or presence documents available workflows without establishing safe read-only behavior for this snapshot.

