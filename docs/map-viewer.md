# Road and rail map viewer

The World Inspector's browser map. It compares the roads and railways drawn on the pause map with those in the game. All map results are shown here.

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

- **Move:** drag to pan and scroll to zoom. Short lines appear as you zoom in.
- **Views:** Intended, Built, Both, Swipe (drag the white handle), Side by side, and **New map**.
- **New map** is the plan for everything still to be built, kept apart from the pause map and from what stands. It has its own background, switches, legend and table. Nothing in it counts as built. White lines stand already; red ones are highways to build; blue, yellow, brown and black ones other lines to build; dashed pink ones are left out; orange ones become highway links. White rings are compact interchanges, with a pink ring for the size drawn on the pause map. Orange diamonds are objects that touch finished roads. Click anything for the reason; click a region in the table to go there. `http://127.0.0.1:8765/#new-map` opens it directly.
- The New map is made by `tools/city-rules/plan_proposal.py` (lines and table) and `tools/pe_plan_map.py` (background).
- **Buildings and objects** (own switches, in every view): filled shapes stand in the game, with a bright edge when we built them; pale, dashed ones are planned and still missing. The colour is the kind: homes, shops, public buildings, offices, industry. Trees and small objects show when you zoom in. White dots are special places, such as parks, farms and stations; hollow ones with a yellow name are missing. "Built" hides everything missing. Click one for its name, picture, state and position; search finds buildings and places by name; the table counts them by kind and region.
- The building data is made by `tools/pe_map_things.py` on every refresh: originals from `data/city-survey`, ours from the installed releases, missing from `data/region-plans`. Pieces of terrain, trees and boards that the survey calls buildings are sorted out there.
- **A view at a place:** `http://127.0.0.1:8765/#both/8200/-3250/0.3` opens a view at x, y and a scale.
- **Background:** pause map, Real-map, the game as installed now, or plain, with an opacity slider.
- **Switches:** each type, status and icon group. The region list filters lines, icons and the summary.
- **Click** a line or icon for its details. **Copy coordinates** copies the segment's ID, start, middle and end.
- **Names** (switch under Names): cities in white are finished, yellow ones are still to build. They come from `config/map_names.json`; search finds them too.
- **Search:** a city or region name, or the ID of a segment, structure or off-road area.
- **Off-road areas** (switch under Type) are filled brown when built and hatched when missing.
- **Bridges, tunnels and interchanges** follow their icon switches. Pink instead of white means missing or unfinished.
- **Map lines no segment covers:** shows, dotted, everything the tracing left out.
- **Real-map:** the map as we really built it. It starts as a copy of the pause map; each region draws what it built differently (`tools/pe_real_map.py`). The coloured lines still come from the pause map.
- **Old map:** the pause map as the game shipped it. "Pause map" is the corrected picture installed on 2026-12-27, and the coloured lines are traced from it.
- **Refresh:** processes whatever changed in the game or the scripts, then reloads. With no changes it takes a few seconds.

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

Orange lines and dots mark built roads that fall short of a road in a finished city. Click one for its measurements, or pick from the list under the summary. The switch is under **Check**. The segment's notes mention them too, but its status stays Built.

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
| `tools/pe_map_tiles.py` | Cuts the backgrounds into zoom tiles |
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
- If the page was open during an update, reload it. It refuses to draw data with types it doesn't know.
- "Built" means a surface or path is there. Unfinished places are shown separately.
- "In the game" means drawn or covered by a traffic or train path. It has not been test-driven.
- Vegetation and small objects are left out of the in-game picture.
