# Files

What each folder and tool is for. The lists of tools come from the first sentence of each file; its full description is at the top of the file.

## Which tool for which task

| Task | Tool |
|---|---|
| Set up a clone; is everything here? | `pe_setup.py` |
| Compare the game with Version 1, make a new version or its download | `pe_v1.py` |
| Correct something small in a finished place | `pe_patch.py`; one object: `--remove name,x,y` |
| Build a region | `build_region.py`, [build-procedure.md](guides/build-procedure.md) |
| Look at a place in the game | `pe_game_tour.py`, `pe_region_views.py`, `game-check/` |
| Measure and draw a place before installing | `pe_look.py`, `pe_preview.py` |
| Install or undo a release | `pe_region_install.py` |
| Ground and water | [terrain-toolkit.md](guides/terrain-toolkit.md) |
| Traffic and walkers | `pe_paths.py`, `pe_ghost_traffic.py` |
| Pause map | `pe_atlas_map.py` draws it from the game, `pe_map_install.py` installs it, `pe_pause_map_image.py` saves it as a picture. Its data: `pe_map_build.py`, `pe_latest_map.py` |
| Map viewer | `world_inspector.py serve`, [map-viewer.md](guides/map-viewer.md) |
| The game stops or crashes | `pe_engine_limits.py`, `pe_fewer_collisions.py`, [ARCHITECTURE.md](ARCHITECTURE.md#limits) |
| An old release, or a file of the original | `pe_history.py`, `pe_original.py` |

## Folders

| Folder | Holds |
|---|---|
| `config/` | All settings, see below |
| `docs/` | Where things stand and what we know: STATUS, ARCHITECTURE, FILES, FINDINGS, LEARNINGS |
| `docs/guides/` | How to do it: build a region, terrain, routes, map viewer, surveys, Git |
| `docs/rules/` | What holds: the owner's rules, and the rules measured from finished cities |
| `docs/state/` | Written by tools: regions worked on, state of the whole map, plans of unfinished regions |
| `docs/engine/` | The game's file formats, loading and limits, as found in the original |
| `later/` | The nine regions taken out of V1: plans, settings, tools |
| `tests/` | Tests, run with `tools/pe_run_tests.py` |
| `.claude/skills/` | `build-region` and `world-connectivity`, for Claude Code |
| `analysis/` | `active_construction_receipt.json` and `working_copy_sha256_baseline.json` (what is installed), `project_eagle_world.sqlite` (index of the original), `regions/` (plans and working data of each region), `neighbourhoods/` (survey of the original cities), `history/` (older releases), `paths/`, `latest_map/`, `real_map/`, `map_correction/`, `atlas_map/` (traffic and maps) |
| `data/` | Measured data and caches: `road-network/` (map lines, viewer), `city-survey/`, `city-rules/`, `region-plans/`, `design/` |

Left from the first trials, small, and still opened by some tools: `analysis/phase9c_construction_batch` (parent of the first release), `construction_backlog.json`, `construction_inventory.json`, `regional_terrain_ledger.geojson`, `urban_cm03_trial`. Not needed by anything: `phase9b_offline_batch`, `prototype_anne_argal`, `road_anne_argal`, `terrain_anne_argal`, `urban_cottonmouth`; they are in `history/` and only remain because Windows locks them.

## Settings in `config/`

| File | Holds |
|---|---|
| `game.json` | Where the game lies |
| `atlas_map.json` | Colours, widths, hill shading and grey veil of the game's pause map |
| `original_files.json`, `v1_files.json` | Size and checksum of the original's files, and of what Version 1 changes |
| `region_plans.json`, `region_settings/` | The regions, their rounds, and the full settings of each |
| `before_curves/` | Settings of seven regions before their first run: start from these after changing a road tool |
| `region_status.json` | Every place worked on and its state (makes [regions.md](state/regions.md)) |
| `region_choice.json`, `map_regions.json`, `layout_choices.json`, `map_names.json` | Kept and removed regions, their borders, choices and names |
| `regions.json`, `recipes/`, `heights/`, `inner_gaps*.json`, `missing_textures.json`, `blank_textures.json` | Terrain, water, and repairs of the original |
| `road_areas.json`, `highways.json`, `connections.json`, `road_types.json`, `road_transitions.json`, `road_hierarchy.json`, `route_crossings.json`, `dead_ends.json`, `dropped_lines.json` | Roads: areas, types, joints, ends, and planned lines left out with the reason |
| `paths.json`, `ghost_traffic.json`, `traffic_ties.json` | Traffic |
| `region_builds.json`, `neighbourhoods.json`, `neighbourhood_styles.json`, `yard_mixes.json`, `open_blocks.json`, `fill_parts.json`, `not_buildings.json`, `roadside_communities.json`, `object_rules.json` | Towns, plots, objects |
| `city_rules.json`, `city_survey.json`, `city_views.json` | Rules measured from the finished cities |
| `fly_checkpoints.json` | Stops of the flying carpet |
| `prototype_*.json`, `road_anne_argal.json`, `terrain_anne_argal.json`, `urban_*.json`, `construction_batch.json` | First trials of 2026; some tools and tests still read them |

## Tools

| File | What it does |
|---|---|
| `audit_game_inventory.py` | Inventory Project Eagle from read-only file handles |
| `build_region.py` | Build one region from its plan with a handful of commands: build_region.py <region> <stage> (or: build_region.py list) |
| `pe_anne_argal_trial.py` | Stage a single Anne–Argal trial scene from the verified Phase 6–8 packages |
| `pe_artwork.py` | Our own title, loading and menu pictures and the name "GTA Project" in the working copy: pe_artwork.py install <zip> \| restore |
| `pe_asset_geometry.py` | Supplement the world index with bounded DFF metadata and road end sections |
| `pe_asset_registry.py` | Build and query a local catalogue derived from the World Inspector index |
| `pe_asset_view.py` | Asset catalogue panel for the existing Tk World Inspector |
| `pe_atlas_map.py` | The game's pause map, drawn from the game itself in the v_atlas look: pe_atlas_map.py build \| check \| look <png> x,y,size ... |
| `pe_baseline_verify.py` | Verify and update the SHA-256 baseline for the cumulative working copy |
| `pe_blank_textures.py` | Textures that original models ask for and their own texture file lacks, so that they show blank: pe_blank_textures.py x0 y0 x1 y1 out.json |
| `pe_building_sound.py` | Whether original buildings look right where they are placed: closed on every side, standing on the ground, square to the street |
| `pe_clear_zones.py` | No-object zones around roads: one rule for the planners and for the check |
| `pe_construction_batch.py` | Prepare the first ledger-selected terrain and primary road batch for World Inspector |
| `pe_construction_ledger.py` | Reconcile the installed map and published target into local construction ledgers |
| `pe_construction_trial.py` | Prepare and rehearse a construction batch on the recorded CM03 trial baseline |
| `pe_cumulative_construction.py` | Join a fitted approach to the installed batch and stage a reversible successor |
| `pe_curves.py` | Give our roads the bends of the original game's roads: pe_curves.py <region> [--write] |
| `pe_delaunay.py` | Delaunay triangulation of scattered points in plain Python |
| `pe_design.py` | The design: where every single thing of a region still to build will stand |
| `pe_draped_tracks.py` | Off-road tracks over the original's own land: pe_draped_tracks.py <region> [--write] |
| `pe_engine_limits.py` | Room in the game's engine for everything we place: pe_engine_limits.py check \| install \| restore |
| `pe_fewer_collisions.py` | Pack our collision shapes into fewer files: pe_fewer_collisions.py look \| stage \| install |
| `pe_finished_map.py` | The map as it will look when the kept regions are finished: pe_finished_map.py [picture] |
| `pe_fly_mod.py` | Build the inspection carpet: a CLEO script for flying anywhere on the full map |
| `pe_game_tour.py` | Visit a list of places in the working copy of the game and take a screenshot of each |
| `pe_ghost_traffic.py` | Traffic lines of the original game that run over open land: pe_ghost_traffic.py [--write] |
| `pe_ground_holes.py` | Places without any ground, original or ours, water not looked at: pe_ground_holes.py x0 y0 x1 y1 step out.json |
| `pe_ground_scan.py` | Find land without ground in the installed game, or list what lies at a point |
| `pe_highway.py` | Raised and embanked roads that carry the original highway's shape along a route, over swamp and water: pe_highway.py <network> |
| `pe_highway_check.py` | Check a planned highway network before it is built: pe_highway_check.py <network> |
| `pe_highway_paths.py` | Traffic points for raised highways (pe_highway.py), used by pe_paths.py |
| `pe_hill_region.py` | Plan a hilly region with smooth shorelines from the colours of the pause map |
| `pe_history.py` | The older releases in a small store: pe_history.py add <folder>  |
| `pe_house_plots.py` | The plot of a house: its bounds, its shaped ground, its path, drive and fence |
| `pe_house_study.py` | How the original game lays out the plot around its houses: pe_house_study.py <city> |
| `pe_hud.py` | The map on the screen in the style of GTA 5, in the working copy: pe_hud.py install \| install full \| restore |
| `pe_inner_gaps.py` | Fill the small gaps inside finished land from their own surroundings |
| `pe_interchange.py` | Compact interchanges for config/highways.json, in place of the large star-shaped ones: pe_interchange.py <network> [--write] |
| `pe_interior_terrain.py` | Build collision-supported dry interiors from the full geographical ledger |
| `pe_junction_lighting.py` | Transfer measured day/night road colors onto generated static crossings |
| `pe_landmass_atlas.py` | Derive a survey atlas from the installed radar, water and terrain evidence |
| `pe_latest_map.py` | The latest map: the world as it stands today |
| `pe_layers.py` | A region is built in layers, and a later layer gives way to every earlier one |
| `pe_layout_trim.py` | Takes planned lines out of the layout that lead nowhere, and cuts the rest back to their last junction (the owner, 2026-12-30) |
| `pe_look.py` | Look at a planned region before anything is installed: pe_look.py <region> [roads] |
| `pe_make_way.py` | Take away what earlier regions placed where a new road or highway of this region now runs: pe_make_way.py <region> |
| `pe_map_build.py` | Match the pause map's routes with the routes in the game and prepare the map viewer's data |
| `pe_map_classify.py` | Decide the type of every line on the pause map: highway, interchange, runway, road, track or rail |
| `pe_map_correct.py` | Correct the pause map picture where its blocks are drawn off their true place |
| `pe_map_game.py` | Top-down picture of the game as installed, and a mask of its road, track and rail surfaces, in 500-unit tiles |
| `pe_map_install.py` | Put our pause map and its script (zoom, hidden icons) into the game, or take it out again: pe_map_install.py install \| back \| restore, `--working` for the map viewer's map with its marks |
| `pe_map_page.py` | The page of the map viewer: the latest map, its regions, and the owner's choice for each of them |
| `pe_map_regions.py` | The regions of the map viewer, which the owner marks as kept or removed (2026-12-30) |
| `pe_map_server.py` | Road and rail map in the browser, for this computer only |
| `pe_map_things.py` | Buildings, objects and special places for the map viewer: what stands in the game and what the plans still lack |
| `pe_map_tiles.py` | Zoom tiles for the map viewer's one background: the latest map (pe_latest_map.py), without its pink marks |
| `pe_mend_ground.py` | Mend the original ground of a region: pe_mend_ground.py <region> (first step of "roads"; about a minute) |
| `pe_missing_textures.py` | Bring back original models that never draw because their texture dictionary does not exist |
| `pe_neighbourhood_plan.py` | Plan a region's city from real neighbourhoods: pe_neighbourhood_plan.py <region> |
| `pe_neighbourhoods.py` | Read how a finished city is put together, lot by lot: pe_neighbourhoods.py <city> [district ...] |
| `pe_object_clear.py` | Check that no object touches a road or bridge and that the no-object zones are kept: pe_object_clear.py <area> [<area> ...] [--staged file.ipl] |
| `pe_old_roadside.py` | Small communities beside the original's own country roads: pe_old_roadside.py <region> [--write] |
| `pe_open_blocks.py` | Parks, squares and car parks on the empty blocks inside a town, so that it isn't only houses and bare grass |
| `pe_original.py` | The unchanged original game in game/, made from our game: pe_original.py check \| fill \| empty \| keep <file> |
| `pe_original_blocks.py` | Blocks whose edge is an original street: holes of the original world that our own ground fills |
| `pe_original_ends.py` | Find where original roads stop, so that ours can go on from there: pe_original_ends.py <network> [--write] |
| `pe_original_tears.py` | Lowered points of trimmed originals (pe_original_trim.py) that an untrimmed neighbour shares: a gap would open there |
| `pe_original_trim.py` | Own copies of original swamp models that reach into new roads: pe_original_trim.py <network> [part/parts \| after <city>] |
| `pe_parked.py` | Parked cars of a new town, as rows of the "cars" section of its placement list: pe_region_complete.py stage calls rows() |
| `pe_passes.py` | Give highways the height to pass over the streets that run below them: pe_passes.py <region> [--write] |
| `pe_patch.py` | Correct an installed region only where it changed: pe_patch.py <region> roads\|city\|grass  |
| `pe_paths.py` | Add traffic and pedestrian points for our own streets to the working copy's paths.img, or take them out again |
| `pe_pause_map_image.py` | Save the pause map of the game in root/ as one picture: pe_pause_map_image.py [picture] (default artifacts/pause-map.png) |
| `pe_plan_page.py` | A page that shows a planned city from above, each area beside the real place it copies: pe_plan_page.py <region> |
| `pe_plots.py` | Plots between built streets, room on them, and standing original buildings on our ground |
| `pe_preview.py` | Pictures of models without starting the game: a small textured renderer in plain Python |
| `pe_prototype.py` | Build the approved Anne–Argal prototype and produce deterministic previews |
| `pe_prototype_formats.py` | Small, bounded writers for the Phase 6 static mesh subset |
| `pe_prototype_patch.py` | Apply or restore the approved prototype package on a verified working copy |
| `pe_prototype_site.py` | Read the approved Phase 6 site and sample observed surface evidence |
| `pe_prototype_view.py` | Before/after controls for the approved site within World Inspector |
| `pe_rail_inventory.py` | Locate rail draw surfaces in mixed stock meshes without assigning the whole mesh to rail |
| `pe_raised_links.py` | Connect ordinary roads and raised roads of a region where they are planned to meet: pe_raised_links.py <region> [--write] |
| `pe_real_map.py` | The Real-map: the map as we really built it, kept beside the pause map |
| `pe_region_check.py` | Check a staged region in one pass by decoding the packaged files themselves |
| `pe_region_complete.py` | Build a planned city into a release: pe_region_complete.py <region> [check \| stage \| map] |
| `pe_region_holes.py` | Picture holes in and around a planned region, and list its separate waters |
| `pe_region_install.py` | Install or undo a staged region (terrain, then water) in the working copy |
| `pe_region_map.py` | Mark every region worked on: a numbered map and a matching list |
| `pe_region_release.py` | Package a planned region as a reversible release: models, collision, distant copies, placements |
| `pe_region_stage.py` | Build one region from start to finish, or undo it, with a report after each step |
| `pe_region_surfaces.py` | Decode finished ground around a region: surfaces, exposed edges, water and road nodes |
| `pe_region_terrain.py` | Grow terrain inward from finished edges, borrowing its shape from finished ground nearby |
| `pe_region_views.py` | Take aimed screenshots of a region from the flying carpet, and put them on one sheet |
| `pe_road_approach.py` | Fit a published road approach between an installed batch and a stock pavement edge |
| `pe_road_build.py` | Prepare and stage the Phase 8 construction pilot from immutable survey evidence |
| `pe_road_cli.py` | World Inspector command-line entry points for logical roads |
| `pe_road_construction.py` | Station-based road geometry, rigid asset placement and infrastructure checks |
| `pe_road_construction_view.py` | Physical construction preview inside the existing World Inspector |
| `pe_road_cut.py` | Cut a planned road network into the installed ground and stage it as one reversible release |
| `pe_road_geometry.py` | Bounded road-surface checks and topology geometry in game units |
| `pe_road_grass.py` | Stop the game's own grass and stones from growing through our roads: pe_road_grass.py <network> [--stage] |
| `pe_road_mesh.py` | Build the faces of a planned road network: strips, junctions, corners, crossings and kerbs |
| `pe_road_net.py` | Turn the map viewer's missing lines of one area into road centre lines with junctions, widths and heights |
| `pe_road_network.py` | Build, review and export a logical reconstruction over the read-only world index |
| `pe_road_raster.py` | Extract review candidates from bounded windows of the installed radar |
| `pe_road_topology.py` | Logical graph algorithms using authoritative FLA4 addresses |
| `pe_road_transitions.py` | Proper transitions where different kinds of road meet, by config/road_transitions.json: used by pe_road_mesh.meshed() |
| `pe_road_view.py` | Logical road editor hosted by the World Inspector |
| `pe_roadside.py` | Small communities along the country roads of a region: pe_roadside.py <region> [--write] |
| `pe_route_crossings.py` | List where mapped roads and rails cross water, and which crossings already have a bridge deck |
| `pe_run_tests.py` | Run every test file in four processes at once (about 20 seconds) |
| `pe_sea_border.py` | The sea between the kept land and the regions that wait (the owner's decision of 2026-12-30): pe_sea_border.py |
| `pe_sea_floor.py` | Give mapped water a surface to swim in and a solid bottom, wherever one of them is missing |
| `pe_settings.py` | Build settings of every region: settings(root, "road_areas" \| "highways" \| "region_builds" \| "paths") |
| `pe_setup.py` | Make a fresh clone ready to work: pe_setup.py [work pack.zip] [--index] |
| `pe_simple_png.py` | Write an RGB PNG from rows of bytes, without external libraries |
| `pe_stock_curbs.py` | Construct chamfered sidewalk corners at stock road openings with two measured levels |
| `pe_stock_junction_contacts.py` | Recover the first paired stock render and collision contact on each junction trace |
| `pe_stock_junction_fit.py` | Fit stock-material junction pavement to the surveyed edges of an installed road opening |
| `pe_stock_junction_release.py` | Append an independently fitted stock junction to the reversible cumulative game build |
| `pe_street_things.py` | What stands along a new city's streets: lamps, signals, wire poles, hydrants, bins, benches, news stands, street trees, rubbish |
| `pe_terrain.py` | Survey the Phase 7 pilot and stage terrain through the tested streamed-COL route |
| `pe_terrain_engine.py` | Generate terrain on a surveyed station grid with immutable boundary rails |
| `pe_terrain_guard.py` | Check a road release against the ground it was cut into, by decoding both packages |
| `pe_terrain_join.py` | Fit a retained terrain triangulation to a quantized, connected road overlay |
| `pe_terrain_material_contacts.py` | Measure local stock UVs, collision surfaces and grade to installed terrain |
| `pe_terrain_view.py` | Terrain plan, elevation and cross-section controls for World Inspector |
| `pe_test_marks.py` | Shows on the game's pause map which regions are ready to test: pe_test_marks.py [list] |
| `pe_texture_color.py` | Average colours of stock textures, used to tint reused ground towards its neighbours |
| `pe_tile_release.py` | Replace single ground tiles in the installed release, and add new models beside them, as one reversible release |
| `pe_topview.py` | Pictures straight from above, in plain Python: ground and models with small textures |
| `pe_urban.py` | Read-only city surveys and reproducible stock-asset urban previews |
| `pe_urban_engine.py` | District allocation and geometry-qualified building placements |
| `pe_urban_field.py` | Qualify and stage one world-space Cottonmouth parcel on the combined trial copy |
| `pe_urban_geometry.py` | Planar urban block and parcel geometry in Project Eagle world units |
| `pe_urban_view.py` | City planning and stock building preview in World Inspector |
| `pe_v1.py` | Version 1 of the game: pe_v1.py check \| record \| pack <folder> |
| `pe_water_plan.py` | Plan a region's missing sea-level water from the pause map and write it to config/regions.json |
| `pe_water_release.py` | Add a region's missing water rectangles to the installed water file, as a reversible release |
| `pe_wetland.py` | Plant wetland with the original swamp's own reeds and trees, set on new ground one by one |
| `pe_wetland_clear.py` | Keep our own wetland plants away from roads: pe_wetland_clear.py <region> [<more areas>] (reports only) |
| `pe_where.py` | Where the game lies: game(workspace) |
| `pe_world_build.py` | Checkpointed build queue for an approved Project Eagle world revision |
| `pe_world_build_export.py` | Validate and stage a combined, checksummed world overlay without writing to game |
| `pe_world_build_geometry.py` | Regional survey, land, road and district jobs for the world builder |
| `pe_world_build_survey.py` | Extract draft, level-aware survey evidence from the current world index |
| `pe_world_formats.py` | Bounded readers for the formats used by the Project Eagle world |
| `pe_world_index.py` | Build a read-only spatial index of the local Project Eagle game |
| `pe_world_radar.py` | Read the installed radar IMG texture data and map it onto world coordinates |
| `pe_world_survey.py` | Survey the whole pause map: finished land, missing land and the edges to grow from |
| `pe_world_view.py` | Tk map for the Project Eagle world index |
| `pe_yard_ground.py` | The ground of a city block, drawn for the place itself: every house has its own shaped plot with lawn, path, drive and fence (pe_house_plots.py), and the rest of the block has the ... |
| `pe_yard_mix.py` | Which ground every house gets: a mix of concrete, pathway, gravel, lawn and our own terrain, another one than its neighbours have |
| `pe_zones.py` | City people and cars in the new towns: pe_zones.py plan <region> \| install \| restore |
| `world_inspector.py` | Build, inspect and validate the local Project Eagle world |

### `city-rules/`: Planning and rules of cities, checks of towns and roads

| File | What it does |
|---|---|
| `base.py` | Shared readers for the study of how finished cities are put together |
| `blocks_rules.py` | How finished blocks are filled and how they lie on the land: size, share built over, buildings each, what stands in the middle, ground against the streets around |
| `border_ends.py` | Join a region's streets to the streets of installed regions: border_ends.py <region> [--write] |
| `bridge_ends.py` | Room between raised roads and the junctions they lead to: bridge_ends.py <region> [--write] |
| `check_plan.py` | Look for hard faults in a region plan, with its own geometry: check_plan.py [region ...] |
| `check_region.py` | Hold a city against the rules of the place it copies: check_region.py <built region> <its roads> \| --original <city> <district> \| --plan <file> |
| `connect_ends.py` | Build the roads of config/connections.json over the ground as it is installed: connect_ends.py <region> [name  |
| `country.py` | Open country: how houses group along roads, and how thickly trees and bushes stand on each kind of ground |
| `curves.py` | The bends of the original game's roads, as shapes our own roads can take over: curves.py |
| `dead_ends.py` | Paved roads of the finished game that end in nowhere: dead_ends.py [--all] Writes data/region-plans/dead-ends.json |
| `district_things.py` | Street objects per km around every original neighbourhood: district_things.py Writes data/city-rules/district_things.json |
| `earlier_roads.py` | Roads that an earlier phase of this project built (models named pe..., installed before the regions): earlier_roads.py [region ...] |
| `feet.py` | Where each street object and plant really touches the ground, and which way it reaches: feet.py |
| `fill_blocks.py` | Fill the bare blocks of finished towns: fill_blocks.py <part> prepare \| plan \| look \| install (parts: config/fill_parts.json) |
| `form.py` | The shape of a whole city, and how streets and houses take a slope: form.py Writes data/city-rules/form.json |
| `gap_survey.py` | What is missing anywhere on the map, small things too, and where the viewer's plan disagrees with the game: gap_survey.py |
| `ground_moved.py` | The two ground rules a road network fails most often, measured on the cut in memory: ground_moved.py <road area> |
| `ground_plans.py` | Which finished ground plan lies where: ground_plans.py Writes data/region-plans/ground_plans.json {name: [100-unit cells]} |
| `half_built.py` | Finish the half-built roads of a region: half_built.py <region> [--write] (first step of "roads") |
| `hidden.py` | The layers one doesn't see on a map: parked cars, named zones, population, distant copies, night windows, draw distances |
| `highway_blocks.py` | Find the blocks that streets and a highway close together: highway_blocks.py <roads area> <highways> |
| `join_ends.py` | Where a paved road that ends in nowhere could go on: join_ends.py Writes data/region-plans/joins.json |
| `junctions.py` | What stands at a junction: signals, crossings, lamps, and how the arms are arranged |
| `layout.py` | One simple form for a city on paper, read from a built region, an original district or a plan, so all three can be checked alike |
| `looks.py` | How finished cities look by day and night: light of the ground, light under lamps, lights built into models, colours of buildings next to each other, signs and roof parts that belong to ... |
| `loose_ends.py` | Raised roads that end in nothing: loose_ends.py <region> |
| `lot_rules.py` | How lots sit along a street: width, setback, gaps, order of neighbours, repeats, straightness, heights, corners |
| `lots.py` | Read every finished city lot by lot, with the same reader the region planner uses: lots.py [city ...] |
| `mend_all.py` | Close the small holes of all finished regions, and give blank road textures a stand-in, as one small release: mend_all.py settings \| look \| install |
| `merge_blocks.py` | Join blocks that are too small for city buildings, by leaving out the street between them |
| `missing_roads.py` | Which roads of the plan that don't stand yet are worth building: missing_roads.py measure paved\|track, then missing_roads.py choose; after connect_ends.py 13-missing-roads: ... |
| `near_ground.py` | Keep the planned heights of a region's roads near the ground they cross: near_ground.py <region> [--write] |
| `not_buildings.py` | Models that the survey files as buildings but that must not be planned as one: checked by eye |
| `nothing_lost.py` | Is everything of a region's plan built, or is there a reason why not? nothing_lost.py <region> [package] |
| `objects.py` | Where street objects and plants stand: distance from the kerb, spacing, distance to junctions, which part of a lot |
| `open_blocks.py` | What finished cities do with ground that is not built over: parks, squares, car parks, yards, open land |
| `open_ends.py` | Give every loose end of a region's streets, roads and tracks somewhere to go: open_ends.py <region> [--write] |
| `people.py` | Who walks and drives where: the kind of every named zone, how busy it is through the day, which people and cars it gets |
| `plan_blocks.py` | Decide what every unfinished block becomes and which buildings stand in it, by the measured rules |
| `plan_choice.py` | Choose which missing roads to build and which to drop: plan_choice.py (after plan_routes.py) |
| `plan_docs.py` | Write docs/state/region-plans/<region>.md and its README from the region plans: plan_docs.py Every figure comes from the plan files |
| `plan_heights.py` | Ground heights of our finished terrain inside every unfinished block: plan_heights.py [part of parts] Writes data/region-plans/cache/heights-<part>.pickle |
| `plan_layout.py` | The safest layout for the regions still to build: plan_layout.py Writes config/layout_choices.json, data/region-plans/layout.json and docs/state/region-plans/layout.md plan_layout.py apply ... |
| `plan_life.py` | What a plan needs besides roads and buildings: yard styles, road surfaces with their light, zones with their people, open blocks by kind, whole special places to copy, and the signs and ... |
| `plan_page.py` | A map page of all region plans: plan_page.py Writes data/region-plans/index.html and one small data file per region |
| `plan_proposal.py` | The whole plan in one file for the map viewer's pink marks: plan_proposal.py Writes data/road-network/viewer/proposal.json.gz |
| `plan_raised.py` | Turn the planned highways, interchanges and bridges into lines for config/highways.json: plan_raised.py [region id ...] |
| `plan_region.py` | Write the complete paper plan of remaining regions: plan_region.py [region id ...] (all when none given) |
| `plan_routes.py` | Plan every missing road, track and rail with its finished height: plan_routes.py Writes data/region-plans/cache/routes.pickle |
| `plan_things.py` | Put lamps, signals, poles, hydrants, trees and the rest along the streets by the measured rules |
| `plan_to_build.py` | Turn region plans into drafts of the settings that the build tools read |
| `roadside.py` | How far the original game keeps objects from its roads: roadside.py Writes data/city-rules/roadside.json |
| `rulebook.py` | Turn the measurements into rules and test each on a city it was not made from: rulebook.py Writes config/city_rules.json |
| `service_lots.py` | Original lots that can be copied for each service a town needs, such as a fuel station or a clinic |
| `single_streets.py` | Streets that the pause map draws twice, side by side, become one: used by plan_to_build.py; alone it only reports: single_streets.py [region ...] |
| `sources.py` | Every real neighbourhood that can be copied: what stands there, how many lots suit copying, its streets, lamps, trees and slopes |
| `special.py` | How airports, harbours, stations, stadiums, parks, golf courses, fuel stations, farms and other special places are laid out inside |
| `split_region.py` | Take a part of a region out as a region of its own, so that it can be built earlier: split_region.py <region> <new region> <part> <title> |
| `standing_roads.py` | Which missing roads of the plans really stand, a little beside the planned line: standing_roads.py [region ...] |
| `standing_streets.py` | Planned streets that lie on a road which already stands, original or from an earlier phase: standing_streets.py [--write] <region ...> |
| `state.py` | What is done, partly done and missing on the whole map: state.py Writes data/region-plans/state.json and docs/state/whole-map-state.md |
| `streets.py` | The street frame every measurement uses: which street a place belongs to, how far from its kerb and from the next junction, and what kind of street it is |
| `swatches.py` | A picture of the chosen surfaces of every city, to check them by eye: swatches.py [city ...] |
| `textures.py` | Which textures are roadway and which are pavement in each finished city, read from where traffic and walkers go: textures.py |
| `track_ends.py` | Fit a region's lines to the original roads that stand there: track_ends.py <region> [--write] |
| `traffic_ties.py` | Where a road's surface goes on but its traffic ends: traffic_ties.py [--write] |
| `transitions.py` | How two kinds of road meet in the original game: transitions.py Writes data/city-rules/transitions.json and config/road_transitions.json |
| `under.py` | Two small things nothing else covers: which collision surface lies under each kind of ground (it decides grip, sound, dust and the plants the game grows by itself), and the narrow back ... |
| `water.py` | The water surface of the installed game: surface(x, y) gives its height, or None on dry land |
| `why_refused.py` | Why houses are refused on the blocks of a planned city, counted by reason: why_refused.py <region>-city <block,block,...> |
| `yards.py` | The surfaces of every city as the road builder needs them, and the yards and fences as the plot builder needs them: yards.py [city ...] |

### `city-rules/by_hand/`: Decisions by hand for each region

| File | What it does |
|---|---|
| `02-half-built-city.py` | Decisions made by hand for 02-half-built-city: applied to its settings by build_region.py 02-half-built-city fresh, or by running this file |
| `05-jackalope-city.py` | Decisions made by hand for 05-jackalope-city: applied once to its fresh settings by build_region.py 05-jackalope-city fresh |
| `07-basin-port-shore.py` | Decisions made by hand for 07-basin-port-shore: applied once to its fresh settings by build_region.py 07-basin-port-shore fresh |
| `07a-basin-town.py` | Decisions made by hand for 07a-basin-town: applied to its settings by build_region.py 07a-basin-town fresh, or by running this file |
| `08a-left-city.py` | Decisions made by hand for 08a-left-city: applied once to its fresh settings by build_region.py 08a-left-city fresh |
| `08b-right-city.py` | Decisions made by hand for 08b-right-city: applied once to its fresh settings by build_region.py 08b-right-city fresh |
| `08c-southern-towns.py` | Decisions made by hand for 08c-southern-towns: applied once to its fresh settings by build_region.py 08c-southern-towns fresh |
| `10a-redland-south.py` | Decisions made by hand for 10a-redland-south: applied to its settings by build_region.py 10a-redland-south fresh, or by running this file |
| `11-anywhere-city.py` | Decisions made by hand for 11-anywhere-city: applied to its settings by build_region.py 11-anywhere-city fresh, or by running this file |

### `city-survey/`: The survey of all buildings and places

| File | What it does |
|---|---|
| `block_fit.py` | How many empty blocks a whole finished block would fit, by size and by where its buildings stand: block_fit.py (measures only) |
| `blocks.py` | Cut the whole map into blocks from the pause map, with the buildings drawn on them: blocks.py |
| `city.py` | Shared readers for the city survey: places, map pictures and original models |
| `draw.py` | Draw the catalogue's models in their real textures, buildings with their front towards the viewer: draw.py [part parts] |
| `grade.py` | Judge every block: what stands there, ground level, district type, and which buildings of the catalogue fit the drawn shapes: grade.py |
| `models.py` | Measure every original model placed on the map into one catalogue: models.py [part parts] |
| `page.py` | Build the local review page, data/city-survey/index.html: page.py |
| `places.py` | Work out how a finished city is put together: which side of each building faces the street, what belongs to it, and what each block holds |
| `plan.py` | Decide what each place still needs and suggest a building for every gap: plan.py |
| `sheet.py` | Put model pictures on one sheet: sheet.py <out.png> <columns> id id  |
| `sort_models.py` | Sort measured models into types, from shape and textures first and names second: sort_models.py |

### `road-survey/`: The survey of all roads and rails

| File | What it does |
|---|---|
| `along.py` | Height along the road every 2 units: roughness, crests and dips |
| `backbone.py` | The shortest set of missing roads that joins every built part of the road network |
| `check.py` | Check the study and the skill: check.py [folder of a second run] |
| `choose_tests.py` | Pick two sets of test places by fixed seed, before any learning |
| `classes.py` | Sort textures and links into kinds |
| `common.py` | Shared readers for the road and rail study |
| `compare_map.py` | Compare each traced map line with original surfaces |
| `complete.py` | How complete the built roads and railways are, measured in the game as installed |
| `crossings.py` | Grade-separated crossings, ramps, carriageways and highways through cities |
| `draw.py` | Shaded top views and cross-sections of places: draw.py name x,y,size  |
| `function.py` | Lamps, signals, signs, pedestrian paths, path point placement and collision |
| `ground_fit.py` | How closely the missing routes can follow the ground we already built, and which terrain tiles they touch |
| `make_rules.py` | Condense the measurements into the ranges the skill uses |
| `map_shift.py` | Where the pause map picture is drawn off its true place |
| `map_shift_points.py` | Local shift (game minus map) along the real roads, for pe_map_correct.py |
| `mapcrop.py` | Pause-map pixels: class of each pixel, and enlarged crops |
| `measure.py` | Measure locked test places and score saved predictions: measure.py A |
| `missing.py` | Which mapped routes exist and which are missing |
| `network.py` | Routes, curves, slopes, junctions, ends and surface changes from traffic links |
| `offroad.py` | Off-road tracks: routes, climbs, ends and how they join roads |
| `patches.py` | Brown areas of the pause map that are not lines: dirt patches and wide off-road bands |
| `peek.py` | Quick look at stored sections: texture votes and surface coverage by region |
| `plan_numbers.py` | Figures for the road and rail plan, per work area |
| `predict.py` | Predict how a locked test place is built: predict.py A |
| `profiles.py` | Turn stored sections into measured edges, widths, banks and joins |
| `rail.py` | Train paths compared with track pieces |
| `rail_classes.py` | Main line, tram, subway and elevated rail described separately |
| `rail_pieces.py` | Track surfaces anywhere in the world, with and without a train path |
| `refine.py` | Follow-up questions raised by test set A |
| `sections.py` | Cut a cross-section through every original traffic link and store its profile |
| `slices.py` | Draw cross-sections of chosen roads: slices.py name x,y  |
| `stages.py` | Divide the missing routes into building stages |
| `structures.py` | Bridges, raised roads and tunnels found by shape along traffic links |
| `surfaces.py` | Surface catalogue: how each road texture is laid (scale, width, mirrored halves) and where |
| `terrain.py` | How the ground is shaped beside each road type |
| `trace_map.py` | Trace every line on the pause map into centre lines |
| `track_pieces.py` | Off-road pieces named dirt road, with or without traffic links |
| `trails.py` | Dirt trails, runways and unreadable models under the traced lines and patches |
| `under_missing.py` | What lies under mapped routes that look missing on original land |
| `write_tables.py` | Write the skill's surface tables from measured data |

### `game-check/`: Driving and looking in the running game

| File | What it does |
|---|---|
| `car.py` | Put the player in a car: car.py pid [x y z angle] (with a place: go there and call up a hearse first) |
| `common.py` | Shared by the in-game check scripts: folders, reading the running game, keys |
| `drive.py` | Drive a route by itself and measure it: drive.py pid route[:back] speed [picture at metre ...] |
| `loader.py` | What the running game is loading, once a second: loader.py pid [seconds] |
| `places.py` | Choose viewpoints for a built region: places.py <region> [how many districts] |
| `route.py` | Plan a drive along built roads: route.py area name x,y x,y (start and end; the nearest junctions are used) |
| `sheet.py` | Put the pictures of drive.py on one sheet, _sheet.png: sheet.py [folder] |
| `traffic.py` | Watch the cars and walkers near the player: traffic.py pid [seconds] [distance] |
| `visit.py` | Aimed screenshots as pe_region_views.py makes them, with the frame rate at each place: visit.py pid folder places.json |
