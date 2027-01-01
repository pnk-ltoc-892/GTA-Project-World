# Map viewer

The map of the world as it stands today, in the browser, with its regions. Since 2026-12-30 it has one view; the older ones are in the Git history.

## Start

```powershell
& 'C:\msys64\ucrt64\bin\python.exe' -B tools/world_inspector.py serve
```

It prints the address, normally <http://127.0.0.1:8765/>, and opens the browser. Only this computer can reach it. If the port is busy, it uses the next free one. Press Ctrl+C to stop it.

| Option | Effect |
|---|---|
| `--port 9000` | Try another port first |
| `--no-browser` | Only print the address |

The desktop window (`world_inspector.py view`) still works as before.

## Use

- **The map:** what stands in the game has the map's own colours. **Pink** is still to build: lines, buildings, places (rings) and dirt areas. What the pause map draws and the game lacks is taken off, so nothing looks built that isn't.
- **Regions:** 52 areas, cut by how the land looks in the game (snow, desert, forest, town), each round or oval and about as large as a city. Yellow is not marked, green is retained, red with a dark veil is removed.
- **Mark a region:** click it on the map or in the list, then **Retain** or **Remove**. A second click on the same button takes the choice back. Every click is saved at once in `config/region_choice.json`. **Remove all not marked** marks the rest in one go.
- **What a choice does:** removed regions lose their pink marks and are not built for now. Nothing is deleted from the game or the plans. In the game's pause menu a removed region lies under a grey veil, after `pe_atlas_map.py build` and `pe_map_install.py install`.
- **Move:** drag to pan, scroll to zoom. **Search:** a region or city. `http://127.0.0.1:8765/#8200/-3250/0.3` opens a place at a scale.
- **Refresh map:** processes whatever changed in the game or the plans, then reloads.

**The game's pause menu has a map of its own** since 2027-01-01: `pe_atlas_map.py`, drawn from the game itself, with nothing planned on it. To have the viewer's map with its marks in the game while building: `pe_map_install.py install --working` (`--plain` leaves out the pink, `--no-regions` the region marks). `back` brings in the map from before the atlas map, `restore` the original's.

The terms below belong to the data behind the map, which the building tools use.

## What the terms mean

| Status | Meaning |
|---|---|
| Built | On the pause map, and at least 90% of it is in the game |
| Missing | On the pause map, and at most 10% of it is in the game |
| Partial | In between, or built but everything it should join is missing |
| Extra | In the game, not on the pause map |
| Uncertain | Needs the owner's decision. None are left since 2026-12-27 |

- **City or outer road:** decided by how densely roads lie around it, on the map or in the game.
- **Highway:** a double or thick black line that runs on. Gaps between highways are filled in; short pieces and small groups that join none count as roads.
- **Interchange:** a star-shaped junction of highways. Its pieces have the type "highway interchange", and the whole has its own `JX` ID.
- **Airport runway:** a straight black band with a white centre line, or a runway in the game.
- **Railway:** only dark red lines, their grey tunnels, and tunnels inferred between two railway ends that face each other (named in the notes).
- **Off-road track:** every brown line, and wide brown bands. **Off-road area:** a brown patch.
- **Bridge:** a strip that carries a line over water or a drop, or a raised road in the game. Loose road ends are followed across such strips and joined.
- **Tunnel:** a grey line. It takes the type of the line it continues. Roads the game has underground but the map leaves out are joined too, and their notes say so.
- **San Andreas** counts as complete for off-road tracks and areas (owner's rule). The note says where we found only plain ground.
- **Length:** in game units; 1 km is 1,000 units. A highway drawn as two lines counts once in the summary.
- **Height:** the top surface in the last terrain survey, so on a bridge or in a tunnel it is not the road's own height.
- **Confidence:** a score from the measured share, length and joins. It is a guide, not a measured error rate.
- **IDs** stay the same as long as the line's ends and middle do.

## Unfinished places

Built roads that fall short of a road in a finished city are listed in `unfinished.json.gz` with their measurements. The segment's notes mention them too, but its status stays Built.

**The standard:** on roads well inside the finished original cities, the ground beside the road carries on, or a wall, parapet or bridge side closes the edge. Fewer than 1% of road sides there simply stop in the air for 50 units or more.

| Kind | Meaning |
|---|---|
| Open slit | A gap between the road and ground at about the same height |
| No bank | The road's side stops above lower ground, with no slope or wall |
| Bare bridge side | A raised road that is only a thin sheet, without a side or parapet |
| Nothing beside | No ground was found beside or below |
| Open end | The road stops in the air. This kind was not checked against collision |

`tools/road-survey/complete.py` measures this every 25 units along each built line, in the game as installed. "Collision" says whether the game's solid surface is open there too.

It does not judge missing bridge supports, small cracks or how natural a slope looks: finished cities vary too much in these for a fair test.

## Data

| File | Purpose |
|---|---|
| `tools/pe_map_game.py` | Draws the installed game from above and marks road, track and rail surfaces |
| `tools/pe_finished_map.py` | The map as it will look when the kept regions are finished, without marks: switch "Finished map", or `/?finished` |
| `tools/pe_sea_border.py` | The sea between the kept land and the removed regions |
| `tools/pe_atlas_map.py` | Draws the game's pause map: land, water, roads, rails, buildings and heights from the game, colours from `config/atlas_map.json` |
| `tools/pe_test_marks.py` | Marks each region on the working map as TEST (green border), PARTLY (yellow stripes), TO BUILD (kept, blue stripes) or REMOVED (red), from what it still lacks. `pe_map_install.py install --working` draws the marks, `--no-regions` leaves them out |
| `tools/pe_design.py` | Collects the design of the regions still to build: every object where the builder will put it. Shown when you zoom in; lists in `data/design/`. Run it after `build_region.py <region> city` |
| `tools/pe_latest_map.py` | Draws the latest map, for the viewer, and the land colours of the pause map |
| `tools/pe_layout_trim.py` | Leaves out planned roads that lead nowhere and cuts the rest back to their last junction |
| `tools/pe_map_regions.py` | The regions, the owner's choice, and what each holds. `cut` divides the land again, and refuses once a region is marked |
| `tools/pe_map_tiles.py` | Cuts the map into zoom tiles |
| `tools/pe_real_map.py` | Draws the Real-map from the shapes each region saves |
| `tools/pe_map_build.py` | Matches the pause map with the game. Run it alone to update the data; `--all` starts from scratch |
| `tools/pe_map_classify.py` | Decides highway, interchange, runway or road |
| `tools/pe_map_server.py`, `tools/pe_map_page.py` | The local server and the page |
| `tools/road-survey/` | Traces the pause map (`trace_map.py`, `compare_map.py`, `missing.py`), finds brown patches and bridge strips (`patches.py`) and trails in the game (`trails.py`). For the building plan: `ground_fit.py` and `backbone.py` |

Results are kept in `data/road-network/viewer/` (about 240 MB), which Git ignores. Game files are only read. The original game comes from the World Inspector's index, and our own additions from the files listed in the working copy's `gta.dat`.

## Limits

- The pause map doesn't draw stations, so a missing station can't be shown.
- Some original models can't be opened by our reader (11.6 km of lines). They count as built, because the owner confirmed those two regions are finished off-road land.
- 128 km of missing tracks lie on finished original land. About a quarter of San Andreas's trails are plain dirt that we can't tell from the ground, so some of these may exist already. Their notes say so.
- Along canyons, the map's brown shading looks like tracks, so some lines there may not be routes.
- Buildings are judged by their outline and colours from above, so a small shed or yard may be drawn wrongly.
- "Built" means a surface or path is there. Unfinished places are shown separately.
- "In the game" means drawn or covered by a traffic or train path. It has not been test-driven.
- Vegetation and small objects are left out of the in-game picture.
