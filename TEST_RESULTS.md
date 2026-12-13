# Project Eagle test results

## Jackalope rail bank and rail inventory, 2026-12-12

On parent `3a4f04d6888d`, stage with `python tools/pe_block_ground.py 85400 85924 --finish lm_sand --bank pe26d41c98e5107879b 6179.5 6316 344 --neighbors 85402`. The installed bank continues the existing sand projection. Both side edges remain open. Of 1,449 native radar samples none were water-like. Both decoded surfaces had zero measured stock overlap. Across 294 traces maximum gap was 0.006440 and maximum step 0.005212. Maximum height difference over projected render and collision intersections was 0.006708. Maximum bank grade was 35.44%. Rehearsal restored 747 files.

On `5d9c87bce11c`, the field tool read ground Z 20.7983 from collision instead of using model origin Z 14.6786. [Arrival on sand](analysis/phase9c_block_ground/3a4f04d6888d5504de7c8c84d24e83888ddedf828fb74461948f4354b9835ae6/85400/bank-c7ffeb277d84/cumulative/runtime/bank-arrival.png) measured actor offset 0.994061. [Track endpoint](analysis/phase9c_block_ground/3a4f04d6888d5504de7c8c84d24e83888ddedf828fb74461948f4354b9835ae6/85400/bank-c7ffeb277d84/cumulative/runtime/bank-road.png) lies outside the new mesh. Placement 85402 gave stock collision Z 25.869083 and rail render Z 25.866621 at (6242.89, 341.108). Actor offset was 0.992717. Teleporter configuration returned to the original SHA-256. JP population fallbacks persist.

Full discovery initially caught a redundant draw-mesh lookup. After sharing the lookup, `python -B -m unittest discover -s tests` passed 95 tests. Coverage includes changing road envelopes, grid rounding, disconnected edges, multiple material passes and grade-separated track candidates.

## Jackalope highway ground, 2026-12-12

On parent `4338505f8db1`, stage with `python tools/pe_block_ground.py 85400 85924 --finish lm_sand --underpass 6172.948 197.117 6317.72 295.985 14.63 --neighbors 85402`. Reuse western placement 85924's CordilleraS material, UV projection and collision surface 74. The interpolated grade and continuation to the open edges are design choices. The underpass option expects a western land edge, southern and eastern streets and a surveyed open northern boundary. It rejects unsupported grids, missing contacts and low deck clearance.

50 tests passed. 3,774 radar samples were dry. Across 208 contact traces the largest gap was 0.003425, step 0.002367 and render to collision height difference 0.003318. No measured stock overlap. Collision clearance measured 12.5992. The original upward render scan measured 13.5297. An independent scan including downward faces measured 12.5984 and is now part of the survey. Lamp 84365 has both bounds above Z 28.78. The two exposed edges are excluded from crossing tests and stored for continued construction.

Rehearsal restored 744 files. Build `3a4f04d6888d` initialized 246 drawable zones. [Initial sand and grass](analysis/phase9c_block_ground/4338505f8db1368a2ce59828da761adc568c04ab1929dad5a11da92614f4d65a/85400/underpass-a8b62d13b656/cumulative/runtime/under-sand.png) and [walk toward the arena](analysis/phase9c_block_ground/4338505f8db1368a2ce59828da761adc568c04ab1929dad5a11da92614f4d65a/85400/underpass-a8b62d13b656/cumulative/runtime/under-walk.png). The actor reached (6236.97, 281.581, 15.723), 36.01 units from the placement center and 0.997105 above decoded ground. Teleporter slot 2 was restored. The log still reports JP population fallbacks.

## Jackalope north plaza, 2026-12-12

49 tests passed. On parent `5a3aefb9ed22`, run `python tools/pe_block_ground.py 85426 85426 --finish phx_pave --enclosed 6243.5 130.4 6388.6 177.2 14.629 --neighbors 85400 85402 85428`. The survey window selects a pavement level above the lower road surface. Both decoded layers were checked against the full surrounding geometry. For joined blocks, the generator allows a mean perimeter deficit of 0.004 units on collision and 0.0001 on render, with individual crossing gaps capped at 0.008. Single-model fits retain the original area tolerance.

1,776 dry radar samples and 231 normal crossings passed. Maximum sampled gap 0.005858, curb 0.002908 and render to collision height difference 0.002966. No measured stock overlap. Uncovered perimeter slivers measured 1.2011 square units on collision and 0.0093 on render. Rehearsal restored 741 files. Build `4338505f8db1` initialized 246 drawable zones. At (6316.04, 156.624), actor Z 15.6293 was 0.999968 above decoded collision. Teleporter slot 2 was restored. [Pavement](analysis/phase9c_block_ground/5a3aefb9ed22a4d735f4c29351ff24478dd7ba9a783df46b7aaf4ed5e2c918d1/85426/joined-3bfafb71bf07/cumulative/runtime/north-paving.png) and [street crossing with next gap visible](analysis/phase9c_block_ground/5a3aefb9ed22a4d735f4c29351ff24478dd7ba9a783df46b7aaf4ed5e2c918d1/85426/joined-3bfafb71bf07/cumulative/runtime/north-walk.png). Pedestrians and vehicles were visible. JP group and population files still fall back to defaults.

## Jackalope K, 2026-12-12

48 tests passed across block ground, world build, stock junctions, road construction, cumulative construction, terrain and prototype. Rehearsal restored 738 files. The opening passed 648 dry radar samples and 43 boundary traces. Decoded areas measured 2,409.013 square units of collision and 2,409.466 of render geometry.

On `5a3aefb9ed22`, [field records](analysis/phase9c_block_ground/5b7ff87b680018f68e1a1fbfd1a14cd341044b9c76bd464b13ab596a52d9d796/85426/cumulative/runtime/) show actor Z 15.6282 over collision Z 14.628225 at (6371.03, 78.8353). The walk ended outside the patch at (6364.68, 111.633) with the same actor Z. Stock placement 85426 supplies the endpoint collision. World initialization reported 246 drawable zones. ModelVariation fell back to default cargrp, pedgrp and popcycle files for JP. Regional behavior remains unverified.

## Vice City block and fork checks, 2026-12-12

47 tests passed across block ground, world build, stock junctions, road construction, cumulative construction, terrain and prototype. Rehearsals restored 723 files for the block batch and 735 for the divided crossing. The four blocks passed 138 paired traces with zero measured gap or step and 1,847 dry radar samples. On `5f9c447b6cb3`, actor height was 1.0 unit above decoded collision on all four surfaces. [View from G](analysis/phase9c_block_ground/a43b30431f56717c0f4aaec9991d19cb718a51ba87793d465c326c45860daa3c/120178/cumulative/runtime/g-filled.png) and [position and image records](analysis/phase9c_block_ground/a43b30431f56717c0f4aaec9991d19cb718a51ba87793d465c326c45860daa3c/120178/cumulative/runtime/).

On `5b7ff87b6800` the [divided crossing](analysis/phase9c_primary_route_surveys/5f9c447b6cb3c7328048d2986ef3944cc3058b84e01f3ad9e1602a29c4f84e8f/fla4-1651-124-fit/cumulative/runtime/north-junction.png) supported the player 0.9999975 units above collision. The maximum sampled approach gap was 0.000004 units. No stock overlap was measured. Slot 2 was restored. The [first session log](analysis/phase9c_primary_route_surveys/5f9c447b6cb3c7328048d2986ef3944cc3058b84e01f3ad9e1602a29c4f84e8f/fla4-1651-124-fit/cumulative/runtime/ab134ca7976d-PECore.log) reported a zone repaint timeout and popcycle_vc.dat fallback. Both the source and disposable installation contain only the default popcycle.dat. The [repeat session](analysis/phase9c_primary_route_surveys/5f9c447b6cb3c7328048d2986ef3944cc3058b84e01f3ad9e1602a29c4f84e8f/fla4-1651-124-fit/cumulative/runtime/loader_receipt.json) confirmed world initialization and 246 drawable zones. The repeat startup does not establish Vice City population fidelity.

## Stock crossing lighting, 2026-12-12

Release `a43b30431f56` initialized in game. Rehearsal restored 723 files. All seven COL members matched their previous versions byte for byte. The exporter sampled 200 to 302 nearby vertices per donor and verified all 98 generated vertices after encoding. The [earlier view at 06:26](analysis/phase9c_primary_route_surveys/0c7afb14265cb9434a1b64418c02dd6c693069fc0e34d4a2a23ad66fc88726c2/crossings-eef99b2de4e9/cumulative/runtime/j-144.png) and [revised view at 06:46](analysis/phase9c_primary_route_surveys/b7cc286b50d847e341f69b8e205b2306d91888ec33a6cd1a8472eac85e83f105/crossings-663cc0a3272d/cumulative/runtime/j-144-light.png) show reduced contrast at the crossing. The time difference limits visual comparison. Slot 2 was restored and its original hash verified. No nighttime result yet.

45 tests passed with `python -B -m unittest tests.test_world_build tests.test_stock_junction_fit tests.test_road_construction tests.test_cumulative_construction tests.test_terrain tests.test_prototype`. The independent [two-road fit](analysis/phase9c_primary_route_surveys/a43b30431f56717c0f4aaec9991d19cb718a51ba87793d465c326c45860daa3c/fla4-1651-142-fit/fit.json) passed individual traces but failed the area gate and was excluded.

## Four enclosed crossings above indexed water, 2026-12-12

Build `b7cc286b50d8` passed 43 tests including primary pool exhaustion, supplemental allocation, water elevation bounds and disconnected edge rejection. Rehearsal restored 711 files. All 30 junction resource hashes were present in the package. The four repairs passed 80 traces, with zero measured stock collision overlap. All 205 radar samples were dry. The world initialized after restoring the intro window. At [fla4:1585:144](analysis/phase9c_primary_route_surveys/0c7afb14265cb9434a1b64418c02dd6c693069fc0e34d4a2a23ad66fc88726c2/crossings-eef99b2de4e9/cumulative/runtime/j-144.png) model 54500 supported the player 1.00002 units above decoded collision. Temporary slot 2 was restored. The three other J sites, normal streaming, vehicle routes and reload remain open. The donor uses RGB 135 by day and 35 by night on all 4,762 vertices. The generated road uses white and lacks the donor night colors.

## Narrow crossing batch, 2026-12-12

Build `0c7afb14265c` passed 35 tests in the stock junction, road construction, cumulative construction, terrain and prototype suites. The rehearsal restored 702 files. All 18 junction asset digests were present in the package. Across 55 seam traces the maximum gap was under 0.000001 units. Maximum measured collision overlap was 0.000184 square units with zero height step. The intro paused until the game window was restored. Loader logs then confirmed world initialization.

| Site | Node | Actor height above decoded road | Evidence |
|---|---|---:|---|
| G | fla4:1651:11 | 0.99219 | [Adjacent ground gap](analysis/phase9c_primary_route_surveys/ca73dbf08df176a4ece0914ffd16f581469c088598ff5cee5ff6379a62430dc9/crossings-a336aab153eb/cumulative/runtime/g-crossing.png) |
| H | fla4:1774:131 | 0.99997 | [Cottonmouth](analysis/phase9c_primary_route_surveys/ca73dbf08df176a4ece0914ffd16f581469c088598ff5cee5ff6379a62430dc9/crossings-a336aab153eb/cumulative/runtime/h-crossing.png) |
| I | fla4:1900:153 | 0.99996 | [Lighter finish](analysis/phase9c_primary_route_surveys/ca73dbf08df176a4ece0914ffd16f581469c088598ff5cee5ff6379a62430dc9/crossings-a336aab153eb/cumulative/runtime/i-crossing.png) |

The temporary teleport configuration returned to SHA-256 `3ff118bbd0e7716e19821d93269b4ca20ac9eff4db262b82b7cf03c4fb037df2`. Teleport visits verify local support only.

## Region 25 junction, 2026-12-12

Build `ca73dbf08df1` passed 34 tests across stock junction fit, road construction, cumulative construction, terrain and prototype. Rollback rehearsal restored 698 files. The 20 contact traces had a maximum gap of 0.000214 units. The stock angular opening omitted a 0.07428 square unit collision wedge. Direct decoded collision intersection measured 0.01935 square units with zero height difference and 0.0000921 square units missing from the measured opening. Render overlap was 0.000843 square units with a maximum 0.07412 height difference. Inspect the curb seam again in daylight.

The actor was 1.0000025 units above collision at (6817.12, 9873.8). Slot 2 was restored. [Fit](analysis/phase9c_primary_route_surveys/30af88c406d8049f1faa4bb702ad5f8b2a96d5b3020faefe7c9340fb3e0ccf29/fla4-2921-176-fit/fit.json), [road and landscape gap](analysis/phase9c_primary_route_surveys/30af88c406d8049f1faa4bb702ad5f8b2a96d5b3020faefe7c9340fb3e0ccf29/fla4-2921-176-fit/cumulative/runtime/region25-traffic.png). This visit verifies local support only. Traffic routing, scenery streaming and reload remain open.

## Jackalope City road and sidewalk repair, 2026-12-12

Installed `30af88c406d8` on the disposable game. Map marker E is junction `fla4:2089:1001`. The 400 square units of decoded collision include 350 of roadway and 50 of raised sidewalk, plus eight vertical curb triangles. Separate render and collision boundaries match the measured stock edges. The maximum sampled opening across 20 traces was 0.00036 units. The welded render outline leaves 0.00564 square units uncovered and 0.01932 overlapping at the edge. The material choice uses existing CordilleraS phx_middle and phx_pave. Rehearsal restored all 695 files. Thirty-two regression tests passed. [Fit](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/fla4-2089-1001-fit/fit.json) and [updated map](analysis/installed_work_map/Project-Eagle-installed-work.png).

One teleport attempt showed missing scenery. A fresh run from the visible exterior with the destination slot verified showed the crossing, curbs and vehicles. The player stood 1.00776 units above decoded collision. Temporary slot 2 was restored. The surrounding road approaches still show exposed gaps in the landscape. Survey the nearby land, repeat the streaming transition, and check vehicle turns and pedestrian traversal. Twelve other junction candidates remain under review, with six additional stock-supported sites retained. [Game view](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/fla4-2089-1001-fit/cumulative/runtime/fresh-jackalope.png), [traffic](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/fla4-2089-1001-fit/cumulative/runtime/fresh-loaded.png), [position](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/fla4-2089-1001-fit/cumulative/runtime/stock-fla4-2089-1001/teleport-position.json) and [initial session](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/fla4-2089-1001-fit/cumulative/runtime/jackalope-stream.png).

## Region 27 four-way pavement repair, 2026-12-12

At `fla4:2028:95` the player fell below the stock road and reached Z -1.67095. The protected regional cell contains a measured internal opening between wk_road14 and wk_road15. The repair adds 2,819.68 square units of pavement and preserves the neighboring stock models. It is tracked as a junction repair, separately from constructed route length. All 733 native radar samples passed the water screen. Checks found no conflicts with other installed work, rail or utility geometry. Twenty approach traces measured a maximum gap of 0.000958. The independent stock collision grids leave 0.223 square units of projected collision overlap along the perimeter and 0.00034 square units uncovered. [Fit](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/fit.json)

The first repair on `e8963a16139f` supported the player 0.99982 above decoded collision. Its tiled njroad1 texture repeated yellow lines through the crossing. Release `3d7c938a40fa` uses the same dictionary's njroad2clean asphalt with identical render vertices and retained collision. Scratch rollback restored 694 files. [Baseline](analysis/phase9c_material_review/d037f8ce0699628129a100d0a0cd51138e423cd3c871a05dd29b306bf1107798/boundary_layout/cumulative/runtime/stock-fla4-2028-95/teleport-position.json) and [first repair](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/cumulative/runtime/stock-fla4-2028-95/teleport-position.json). [Installed work map](analysis/installed_work_map/Project-Eagle-installed-work.png) marks this junction D.

The corrected release initialized in game. The player walked off the repaired crossing onto stock ground and returned. The game recorded Z 6.85917 against collision Z 5.85934. Repeated yellow lines were absent. Vehicles and pedestrians appeared locally. Verify driving, route continuity and reload separately. Temporary slot 2 was restored. [Pavement](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/finish-668b28c7567d/cumulative/runtime/junction-ground.png) ? [Walk](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/finish-668b28c7567d/cumulative/runtime/junction-crossing.png) ? [Return](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/finish-668b28c7567d/cumulative/runtime/junction-return.png) ? [Measured position](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/finish-668b28c7567d/cumulative/runtime/stock-fla4-2028-95/teleport-position.json)

The full graph screen found 92 junctions lacking a stock center contact with stock anchors on every approach and 1,712 needing more contact evidence. Of the 92, nineteen had a gap larger than one unit bounded in all 32 sampled directions in both physical layers. These are candidates requiring exact footprint, regional material, stock protection and water checks. [Queue](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/junction_queue.json) ? [Screen](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/junction_rays.json)

The 19-junction follow-up identified six sites with existing collision near road height from other asset categories. Thirteen remain under review. The game reproduced a second fall-through in Jackalope City at `fla4:2089:1001`, X 7416.125, Y 657.25. The opening measures 400 square units in collision. Its four 10-unit road mouths sit about 0.2 units below the adjoining pavement corners. The single-surface fit failed the collision support check. The next repair requires separate road and raised corner surfaces with the existing CordilleraS materials and an in-game crossing check. [Site results](analysis/phase9c_primary_route_surveys/3d7c938a40fabe836d61b8254e32b61e7708dedbfd13a53512636fdce06f18f8/qualification.json) and [Jackalope baseline](analysis/phase9c_primary_route_surveys/b25e35a1b17f02fa220792fffa7f106688976857614fb96bee6a6f4c59e98772/fla4-2028-95-fit/finish-668b28c7567d/cumulative/runtime/cors-road99-baseline.png).

## Installed terrain walk on cell 281524

On installed build `b25e35a1b17f`, the player walked 31.12 game units from the center of fitted terrain cell 281524. At (3,302.75, ?1,116.25), the game recorded actor Z 10.50 and the installed collision measured Z 9.50. The temporary teleport slot was restored. This verifies local on-foot ground contact. Region 25, vehicle traversal, streaming and save/reload remain open. [Ground screenshot](analysis/phase9c_material_review/d037f8ce0699628129a100d0a0cd51138e423cd3c871a05dd29b306bf1107798/boundary_layout/cumulative/runtime/boundary-ground.png) ? [Position measurement](analysis/phase9c_material_review/d037f8ce0699628129a100d0a0cd51138e423cd3c871a05dd29b306bf1107798/boundary_layout/cumulative/runtime/place00604/281524/teleport-position.json)

## Regional boundary release runtime check

The disposable game initialized the world on release `b25e35a1b17f`. Its fresh loader logs record every expected IDE, IPL and collision archive registration. All 21 terrain, road construction and cumulative construction regression tests passed. Field traversal on the split terrain remains open. [Loader receipt](analysis/phase9c_material_review/d037f8ce0699628129a100d0a0cd51138e423cd3c871a05dd29b306bf1107798/boundary_layout/cumulative/runtime/loader_receipt.json)

## Region 23 material correction · 2026-12-11

Release `aba129f449ce…` loaded the Region 23 grass correction in game. The character appeared standing on textured ground after loading the destination for cell 281525. The loader receipt verifies the registered files. Exact actor height, moving across the material boundary and save/reload remain open. The temporary teleport setting was restored and verified. The archive check compared render and collision vertices for all nine replacements with their installed parents. Scratch rollback restored 680 files. [Game screenshot](analysis/phase9c_material_review/d0dcd929b352720e03ad28d484196f51546c32b0f3c39b1a67491f9abdc8d8cc/region-23-40e67a80d1a5/cumulative/runtime/region23-ground.png) · [Loader receipt](analysis/phase9c_material_review/d0dcd929b352720e03ad28d484196f51546c32b0f3c39b1a67491f9abdc8d8cc/region-23-40e67a80d1a5/cumulative/runtime/loader_receipt.json)

## Whole-network stock road survey · 2026-12-11

On release `d0dcd929b352…`, all 150,370 published intervals were enumerated. Of these, 100,047 have stock road-class render and collision contacts at both endpoints, 1,999 at one endpoint, and 48,324 at neither. Endpoints alone do not establish pavement continuity. The six detailed cross-sections used up to two units between stations and lateral offsets of −3, 0 and +3 units. The two Liberty City sections had paired surfaces at 84/84 and 93/93 probes, and Las Venturas had 120/120. The two sections measured between the three `wk_road` placements had 12/75 and 17/69 respectively. The `cors_road90` to `wk_road25` section had 12/90 and intersected indexed water. These are offline stock surface observations. The road survey made no changes to the installed game. [Raw samples and source placements](analysis/phase9c_primary_route_surveys/bounded_cross_sections.json)

## Terrain boundary release · 2026-12-11

The game reached world initialization with the new registration. In Liberty City the actor stood 0.994 units above a new quarter cell. In RDREG03 the actor walked across the shared edge between quarters 0 and 2 of cell 280037 and finished 35.94 horizontal units from the drop point, exactly 1.000 unit above decoded collision. The test restored the temporary teleport configuration. Driving, AI, population and save/reload require separate evidence. [Loader receipt](analysis/phase9c_terrain_quarters/de5f1587e45d587345a65eab5ec56716feb6434668fa09bcb0c292d00285547b/releases/605/runtime/loader_receipt.json) · [Liberty City position](analysis/phase9c_terrain_quarters/de5f1587e45d587345a65eab5ec56716feb6434668fa09bcb0c292d00285547b/releases/605/runtime/place00550/teleport-position.json) · [RDREG03 crossing](analysis/phase9c_terrain_quarters/de5f1587e45d587345a65eab5ec56716feb6434668fa09bcb0c292d00285547b/releases/605/runtime/place00224/teleport-position.json)

All 77 automated tests passed. The serialized-asset check compared every placed surface to its expected triangle geometry and collision, checked the 8% grade budget and reconciled elevations where a smaller surface meets a full cell. The release preserved all 19,206 prior placement, definition, render and collision identities and all 13 road files by content. Two scratch applications and two rollbacks restored the original 600-file rehearsal set. [Rehearsal](analysis/phase9c_terrain_quarters/de5f1587e45d587345a65eab5ec56716feb6434668fa09bcb0c292d00285547b/releases/605/deployment_rehearsal.json) · [Installed manifest receipt](analysis/phase9c_terrain_quarters/de5f1587e45d587345a65eab5ec56716feb6434668fa09bcb0c292d00285547b/releases/605/installation_receipt.json)

## Expanded dry terrain in game · 2026-12-10

All 76 automated tests passed. The road navigation rehearsal on this same release found 174 of 178 sampled vehicle nodes more than one unit away from physical pavement. It verified reversible height edits offline. Of 186 affected link centerlines, 174 passed surface sampling after the candidate changes and 12 remain open. The active game retains its previous navigation data. [Link measurements](analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/navigation_link_qualification.json)

The game initialized manifest `b449500607e6…`. The player visited three previously unrepresented terrain groups in the same game session. Recorded actor origins were 1.008 units above decoded collision in Rose City, 1.008 in Independence and 1.000 in RDREG04. The test restored the temporary teleporter configuration to its stock checksum after every visit. These checks establish streamed ground contact at the three sampled positions. [Loader receipt](analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/runtime/loader_receipt.json) · [Rose City](analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/runtime/place00488/teleport-position.json) · [Independence](analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/runtime/place00525/teleport-position.json) · [RDREG04](analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/runtime/place00478/teleport-position.json)

The game logged fallback to the base vehicle group, pedestrian group and population schedule when it entered Rose City and Independence. Regional traffic counts, pedestrian movement and save/reload remain unverified. [Population log](analysis/phase9c_dry_transitions/64092a2c2656e86f2bc9d03ca59db4968c96895442050e1d2cfca49171edd388/releases/536/runtime/field-population.log)

## Western approach field visit · 2026-12-06

The game initialized release `a3ed634e2352…`. At `fla4:2025:10` the game recorded the actor at (6750.620, −521.157, 17.348). Decoded installed collision was at Z 16.349, a separation of 0.999 units. The temporary teleporter slot was restored to its original checksum. The 241-station crossing survey recovered a 20-unit-wide, five-vertex stock pavement edge with a maximum render/collision snapping distance of 0.0054 units. The far-bank connection remains unbuilt. [Game position](analysis/phase9c_western_approach/outgoing_to_2024_128/cumulative/runtime/fla4-2025-10/teleport-position.json) · [Game view](analysis/phase9c_western_approach/outgoing_to_2024_128/cumulative/runtime/west-road-contact.png) · [Survey](analysis/phase9c_western_approach/outgoing_to_2024_128/cumulative/crossing_survey.json)

## Western road and navigation checkpoint · 2026-12-05

Manifest `632a078d0054…` passed the package rehearsal and verification of 493 installed paths. The outgoing dry leg added 183.57 road units. Its fitted footprint cleared the checked stock and parent road surfaces. Local driving and AI behavior on this revision remain open. [Installation receipt](analysis/phase9c_western_approach/outgoing_to_2025_11/cumulative/installation_receipt.json)

Of 176 vehicle nodes sampled on the cumulative road assembly, 172 differed from the pavement height by more than one unit. The largest difference was 24.17 units. An offline rehearsal verified byte-reversible candidate height edits. After those edits, 172 of 184 affected link centerlines passed the surface check and 12 still needed work. No navigation edits were installed. [Link-by-link results](analysis/phase9c_western_approach/outgoing_to_2025_11/cumulative/navigation_link_qualification.json)

## Full dry-interior release · 2026-12-05

Manifest `84611f6cb695…` installed 14,044 cells across 455 batches. In-game player positions confirmed ground contact at one sampled location in each of 13 land ownership groups, including unzoned land. These observations cover the sampled positions. Road traversal, vehicle and pedestrian behavior, traffic and population, and save/reload require their own results tied to the installed release. [Per-location field records](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/455/91c32c499218baf5958f8e2d99181f60e16206831c3a8b9ccab7340c370fb78b/runtime/field_coverage.json)

## Dry-interior terrain field tests · 2026-12-04

| Installed release | Actual result |
| --- | --- |
| 64 cells, region 25 | The game registered both scenes, three IDEs and three collision members. The actor landed near (6718.75, 8218.75), walked 82.25 units, and stood at Z 10.3649 over generated collision at Z 9.3696. A distant city visit and return passed visually. [Game position](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/1/runtime/teleport-position.json) · [Return](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/1/runtime/stream-return.png) |
| 1,024 cells, four regions | All 24 installed files matched. The first launch exited before world initialization. The retry registered every expected IDE, IPL and collision member and reached world initialization. The player landed on generated grass in each region. [Loader records](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/16/runtime/loader_receipt.json) · [Region 12](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/16/runtime/region12-contact.png) · [Region 22](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/16/runtime/region22-contact.png) · [Region 23](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/16/runtime/region23-contact.png) · [Region 25](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/16/runtime/region25-contact.png) |

Windows recorded `ssmptw.asi+0xD2BA` access violations for both launch PIDs, including the run that reached gameplay. The cause of the first exit remains unresolved. The known `std.data.dll+0x16F6DD` shutdown fault also recurred on normal close of the earlier 64-cell run. Neither event establishes a terrain capacity limit.

The full staged export of 455 batches passed scratch apply, repeat apply and repeat rollback against its junction parent. The rehearsal restored all 24 baseline files byte for byte. The 96-batch successor to the four-region build restored all 42 baseline files. The Python regression suite passed all 74 tests. [Full export rehearsal](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/455/deployment_rehearsal.json) · [96-batch rehearsal](analysis/phase9c_dry_interiors/606fe87b2a43a45ae07a5974f89f0c01a0b40dd6f1869b0f656ecd1133115712/releases/96/deployment_rehearsal.json)

## Phase 9C · Cumulative eastern connection · 2026-12-03

All 74 regression tests passed. Rebuilding the release twice against the verified B1 installation produced manifest `dc86653d24015e8d1b0377882a1327b67a7abe54a595c98737673d1f68f64b62`. The validator checked a continuous surface of 4,255 triangles, paired render and collision, retained IDs and the corrected 194.19-unit² overlap. Maximum serialized contact delta at the stock attachment was 0.00649 game units. Repeated scratch apply and rollback restored all 22 baseline files. The six installed paths matched the released hashes in an independent readback. [Rehearsal](analysis/phase9c_eastern_approach/cumulative/deployment_rehearsal.json) · [Fit evidence](analysis/phase9c_eastern_approach/fit_report.json)

The disposable executable reached world initialization. Mod Loader recorded both new IDEs and the scene IPL, and the limit adjuster loaded COL members `pe178fb024db000.col` and `pe178fb024db001.col`. During normal window close the crash reporter logged the previously recorded `std.data.dll +0x0016F6DD` in `LdrShutdownProcess`. Route-specific DFF streaming, contact, return and reload are pending. [Runtime receipt](analysis/phase9c_eastern_approach/cumulative/runtime/loader_receipt.json) · [Shutdown log](analysis/phase6_working_game/ProjectEagle_crashes/2026-12-03_17-45-22.log)

## Phase 9C · RDREG03 construction batch · 2026-12-03

The regression suite passed 71 tests, including exact shared-edge coverage, deterministic reconstruction, a water exclusion and a full-world claim rejected for an unqualified plan. For RDREG03, the original independent road/terrain clipping produced overlapping faces after collision-grid rounding. Fitting terrain to the serialized road perimeter removed the overlaps. The final validator accounted for exactly 31,250 units² with paired interior edges and matching DFF/COL geometry. The road has 110 missing cross-section intervals, 880 faces and seven models. Its surrounding terrain has 460 faces and 12 models.

The source-baseline stage is `fbf20f1493f996e50bcd12ec7bc5aebee508a178b40d56aa56a134c9917753cf`. The disposable-game trial stage is `12b1d1ebb57f17f7aa264b5a73a3b956cdae4ac7a4bb76e81578cfe86459545a`. The actual target passed dry-run. Scratch apply, repeat apply, rollback and repeat rollback restored all 17 baseline files and their hashes. The runtime trial remains pending. [Stage receipt](analysis/phase9c_construction_batch/stage_receipt.json) · [Deployment rehearsal](analysis/phase9c_construction_batch/deployment_rehearsal.json)

## Phase 9C · Map-derived landmass survey · 2026-12-03

Two independent runs produced identical polygon, bitmap and report bytes. The 6,346 disjoint survey rectangles sum to the reported inferred grid area. Checks verified 223 individual decode or binding diagnostics, four site reports and the earlier installation hashes. The 169 interior and 136 perimeter probes per lead found no cell with complete edge support. The scan supplied zero qualified construction jobs. [Survey and evidence](docs/PHASE_09C_LANDMASS_EXECUTION.md#map-derived-landmass-and-physical-survey)

## Phase 9C · Landmass preflight · 2026-12-03

Verified that the blocked-region queue includes all 72 unique source map zones and the map uses 1,887 terrain bounds cells across the 9,216-tile radar frame. The prior seven installed overlay paths and the original registration matched their recorded checksums. The queue has zero scheduled chunks and zero staged payload bytes. [Coverage report](docs/PHASE_09C_LANDMASS_EXECUTION.md)

## Phase 9B · Regional generation and batch staging · 2026-12-02

All 69 tests passed in 27.414 seconds, including the existing prototype regressions. The new cases cover two unrelated coordinate domains, interrupted-and-resumed batch generation, exact serialized render/COL contact, water exclusion, retained road approaches, partial road cells, isolation and reproducible multiple-building selection on matched ground. The complete published graph compiled to 150,370 undirected anchor pairs. The current publication alone provides no build-qualified dispositions.

A separate offline two-region run generated 1,301 static models and placements and staged 45 files under manifest `fd6387bc6cdb2cf6d19ae9d73ad43e3e27603081842c8ff563c8acda6479975e`. Export verified texture dependencies, archive buffers, text registrations and collision contact. Repeating export reproduced the same manifest and payload hashes. An index extraction at the established CM03 survey read 191 terrain faces per layer and 764 road render and 734 road collision faces. The scope had no new approved complete survey mask. Gameplay and streaming-capacity testing for the generalized pipeline remain open. [World build workflow](docs/WORLD_BUILD.md)

## Phase 9A · Readiness audit verification · 2026-12-02

All 65 existing tests passed in 25.458 seconds. Two full audit runs produced byte-identical backlog JSON (SHA-256 `1e3ab61baf5972ad7ca05e46eef5c79e7a0c2a79860587c75813da048988dce6`). Independent set comparisons found every source proposal, endpoint lead and missing-physical review ID exactly once in its output queue. Checks also verified all 1,711 zone IDs, 23 region groups, Bullworth's isolation, seven installed overlay path hashes and the file links in the five audit documents. Runtime evidence came from the existing gameplay session. [Audit](docs/FULL_WORLD_READINESS_AUDIT.md) · [Baseline](docs/WORLD_COVERAGE_BASELINE.md)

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

## Phase 5 logical roads · 2026-12-02

| Check | Result |
| --- | --- |
| Unit and installed-index tests | 24 passed. New fixtures covered bounded COL3 faces, incomplete contact, raster thinning and junctions, opposing endpoints, water crossing, invalid at-grade joins, separated levels, explicit isolation, accepted revision stability and retained navigation. |
| Inspector smoke checks | Map, asset browser and logical road editor passed. The road editor selected a proposal, drew its overlay and displayed the connectivity check. |
| Installed surface coverage | 5,906 road footprint proxies, 180 sampled DFF corridors and 57 sampled COL-supported corridors. The coverage report contains 43,930 findings classified by evidence limits. |
| Installed topology and candidates | 147,175 vehicle nodes and 300,739 unique non-self directed links. 2,118 duplicate links and 83 self links were recorded in the source audit. The target retained all unique directed links. Ranked 71 pending links, including 25 between distinct weak components. |
| Region access | Two-way directed reachability for selected anchors in 22 of 23 authored region groups. Bullworth has no vehicle anchor. 110 weak components are enumerated separately. |
| Radar | Native 500-unit Liberty City window with 288 center samples and 557 offset samples produced 14 low-confidence lines, one with no nearby mapped evidence in the screen. |
| Publication | Published with the project owner's intentional-isolation exception for Bullworth (region 14). The export matches all 147,175 draft nodes and 300,739 draft edges, has zero topology issues, and contains zero accepted repairs. The planning database passed SQLite's quick check. |

The published target validates logical topology over installed data. Physical traversability, GPS semantics, final elevations and any true absence of road geometry require further survey. [Road reconstruction guide](docs/LOGICAL_ROAD_NETWORK.md)

## Phase 6 Anne–Argal South · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 31 passed. New tests exercise static DFF, COL3 and IMG round trips, collision winding, additive registration, the installed survey and deterministic regeneration. Patch tests cover explicit manifest approval, the protected original path, dependency and dirty-file rejection, interrupted apply and rollback. |
| Inspector | Map, asset browser, road editor and prototype preview smoke checks passed. The existing map displays the approved footprint, observed samples and staged terrain, road and prop overlays. |
| Geometry | 66 stations and an 80.710-unit centerline. The maximum sampled grade is 4.56%. At 120 seam probes the maximum XY residual was 0.10 and maximum Z residual 0.001 game units. Generated crest triangle centroids found no retained crest-height intersection. |
| Export | Reparsed two DFFs, two COL3 records, two IDE definitions and three IPL placements. Render-to-contact residuals stayed below 0.0034 game units at sampled crest triangle centroids. Both texture names resolve in the reused TXD. |
| Disposable copy | Dry-run, apply, rollback to five known before-states, deterministic regeneration and reapply passed. All 2,084 restored file paths and sizes match the input tree after rollback. [Working-copy receipt](analysis/phase6_working_copy_checks.json) |
| Live testing | Two patched launches failed at 13:20:46 and 13:21:40. Both primary crashes report a read access violation at `0x42240000` in the loading-screen/level-loader stack and name `data\pe_phase6\corridor.col` as the last file loaded. The later `std.data.dll` write violation is in process shutdown and matches an older baseline crash offset. [Crash notes and comparison test](docs/ANNE_ARGAL_TRIAL.md#loading-crash) |
| Post-crash copy state | The installed patch matched its approved manifest before rollback. Rollback and a read-only dry-run verified the five targets of the initial trial in their original states. |
| Baseline launch comparison | The project owner confirmed gameplay after rollback. PECore recorded world initialization and radio-region entry. The 13:31:08 crash signature in `std.data.dll` matches the prior shutdown fault. |
| Revised registration trial | All 31 tests passed after placing collision in the IMG. Both DFFs and the COL, IDE and IPL bytes match the first trial. The working copy passed apply, rollback, reapply and hash checks for the four paths in approved manifest `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1`. |
| Revised live trial | The project owner confirmed the added stretch worked in-game. Mod Loader recorded the IDE and IPL. FLA recorded the loaded road (30998), fill (30999), streamed COL (265732) and retained approach models. The older `std.data.dll` shutdown error recurred at 13:40:40. [Runtime receipt](analysis/phase6_runtime_receipt.json) |

This evidence covers the approved Anne–Argal South site. A timed performance comparison, a dedicated save/reload test and a wider return-route trial remain unmeasured.

## Phase 7 Anne–Argal terrain pilot · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 35 passed, including four terrain engine and patch tests. |
| Coverage and seam | 520 missing shoulder cells generated, 260 retained road cells excluded. The shared station 33 matched across eight top edges and two cliff toes. Independent regeneration, water/protected masks and rigid-asset qualification passed focused tests. |
| Protected geometry | Checked against 5,155 existing render and COL faces. The 31 intended approach contacts were within 0.00421 game units of their surveyed seam. No other crest-height overlaps were found. Lamp ground changed by at most 0.000080 game units at its tested footprint points. |
| Export | The two DFFs and two streamed COL3 models in an 80 KiB IMG passed round-trip verification. The maximum sampled difference between collision and rendered terrain was 0.00347 game units. Text placement round trips preserved the Phase 6 road and lamp. |
| Reproducibility and performance | The rural build regenerated identical staged files. All nine profiles passed the offline build and export checks in 2.87–3.37 seconds each on this workspace. [Offline results](analysis/phase7_terrain_performance.json) |
| Inspector | Terrain preview, all five layers, chunk selection and cross-section movement passed the Tk smoke test. |
| Working copy | The approved Phase 6 baseline matches all before-state hashes and required dependencies in the read-only check for manifest `b583b99518943ba9b3905870b9d07323cd3db4f980b374958aaa7e4e3bd75278`. Phase 7 activation and rollback passed on a synthetic fixture. Game launch, gameplay and runtime performance for the actual package remain pending. |

[Terrain instructions and scope](docs/TERRAIN_GENERATION.md)

## Phase 8 Anne–Argal physical road pilot · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 40 passed, including five new construction and patch tests. |
| Route and profile | Regenerated 80.710 game units across 66 stations. Candidate alignment XY residual was below 0.001; perpendicular width was 7.687–8.545 units; maximum longitudinal grade at the sampled deck columns was 1.21%; maximum successive centerline heading change was 9.62°. |
| Existing interfaces | Both shoulder rails matched the tested Phase 6 fill and staged Phase 7 terrain exactly. Eighty approach checks stayed within 0.10 XY and 0.000025 Z game units. Tested 6,455 retained or terrain faces with no unapproved crest-height intersections. |
| Asset selection | Three catalogue records passed the nominal width screen. No qualified rigid chain fit the approved footprint. The procedural deck reused the tested road raster. |
| Export | One DFF with 520 top faces and one streamed COL3 record with 520 faces round-tripped in a 30 KiB IMG. All 585 wheel-track and centerline collision probes hit within 0.00371 game units of render elevation. |
| Determinism and UI | Repeated staging produced identical files and manifest `fba6efbba63d0d9f0b7d1ba1a6760682ee71aef4eb91c61c1103b9f624ac70f3`. Tk rendered all construction layers and disabled staging for the unqualified modular preview. |
| Infrastructure fixtures | Tests cover two rigid placements on a rotated route, variable-width road with a pinned grade and crown, shoulder attachment, T and four-way junctions, a roundabout island, and single-span clearance. |
| Patch and runtime | Synthetic modular apply, reapply and rollback verified the known baseline and rejected a changed dependency. The actual staged road package passed read-only validation against the disposable Phase 6 copy. Gameplay, streaming, save/reload and runtime rollback remain pending approval and trial. |

[Road construction and runtime checks](docs/ROAD_CONSTRUCTION.md)

### Independent review of Phases 6–8 · 2026-12-02

All three packages rebuilt byte for byte, all 47 tests passed, and the three Inspector smoke tests passed. Read-only checks matched the installed Phase 6 hashes and the Phase 7/8 before-states. Independent inspection of Phase 7 confirmed identical serialized positions, COL positions, normals and UVs at all 12 shared points. Scratch probes reproduced the transaction read-set issue, zero-area quantized collision acceptance, invalid green-lighting of terrain exclusions and rigid coverage, and unchecked modular seam and crossfall defects. Phase 6 retains its bounded gameplay evidence. Actual Phase 7/8 runtime and rollback remain unverified. [Evidence and reproduction](docs/PHASE_06_08_REVIEW.md) · [Developer remediation](plans/PHASE_06_08_REMEDIATION.md)

### Preflight corrections for Phases 7–8 · 2026-12-02

| Check | Result |
| --- | --- |
| Automated validation | 55 tests passed. Scratch transactions exercised changed stage payloads and evidence, changed backups, mismatched approved copy and a changed target resource before activation. Terrain, road and COL regression cases reject the inputs reproduced by the review. |
| Phase 6 control | Regenerated the complete applied package byte for byte. All four installed paths matched manifest `0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1`. |
| Phase 7 terrain | Rebuilt manifest `b583b99518943ba9b3905870b9d07323cd3db4f980b374958aaa7e4e3bd75278` unchanged. Seeds 7093 and 7094 matched all 14 serialized seam attribute tuples, representing 12 positions with separate top and wall attributes where required. |
| Phase 8 road | Rebuilt manifest `77c863e9199f3c5d2caa9bd7260da10ab6d97ace5ad0fd6d614f7c36123de7c5`. Its game payload is byte-identical to the reviewed road package. The added crossfall check recorded 1.31% against the pilot's configured 8% cap. All 585 contact probes still pass. |
| Inspector and working copy | Terrain and road smoke tests passed. Both packages passed read-only checks against the exact Phase 6 baseline and sources. Gameplay, streaming, save and reload, and actual rollback remain pending. [Current preflight receipt](analysis/phase6_08_preflight.json) |

## Phase 9 Cottonmouth urban calibration · 2026-12-02

| Check | Result |
| --- | --- |
| Automated suite | 47 passed, including seven urban geometry, survey and placement tests. |
| City survey | The CM02 rectangle at X 9330–9375 and Y −4470 to −4425 returned 45 ground contacts, 49 protected road hits and six protected placement hits on a 100-point lattice. All local survey DFF/COL bindings decoded. The 20-unit window screen found zero candidates within the 0.16-unit design relief limit. [Bounded survey](analysis/phase9_cm02_survey.json) |
| Layout | The calibration preserved streets, sidewalk clearance and the planned open-space reserve. Three parcels retain road frontage and leave separate front access and back garden reservations. Area residual was zero and there were no unapproved overlaps. |
| Model and ground | Ten stock assets passed binding and foundation qualification for the low-rise style. Three distinct stock placements fit. The greatest sampled under-footprint relief was 0.064 game units. No new models or textures were required. |
| Styles and reproducibility | All nine style configurations generated and validated. Seven produced stock placements on the calibration block. Downtown and rural-town left their plots unresolved under the configured fit criteria. Repeated low-rise generation matched manifest `71d314b03e781846e9cefc6672f96cf8e7889102874ed68929745faad3473ae4` and all staged bytes. [Style timings and results](analysis/phase9_style_validation.json) |
| Inspector and locks | The Tk smoke test exercised the survey, parcel, before/after and validation layers and retained a locked stock placement when the seed changed. The integration test retained the locked placement with density set to zero and rejected a stale lock source. |
| Export and runtime | The three stock IPL records round-tripped in calibration space. The package has no registration payload and has no in-game trial. Actual site and manifest approval remain required. |

[Calibration and gameplay scope](docs/URBAN_GENERATION.md)

### Independent Phase 9 review · 2026-12-02

| Check | Result |
| --- | --- |
| Repeated offline tests | All 47 tests and the Inspector smoke test passed on the reviewed implementation. Two independent default builds matched the staged artifact byte for byte in 1.386 and 1.226 seconds. |
| Independent dependency read | All 17 loose or archived dependency records matched member name, bytes and SHA-256. |
| Adversarial geometry fixtures | Nested street loops overlapped. A Phase 8 bend surface extended past the urban right-of-way mask. A translated parcel passed area validation. Separate render and collision triangulations concealed a 0.10-unit foundation discrepancy. |
| Revision probes | A modified nonunit quaternion survived a lock and an over-cap stock model was retained. A malformed prior scene caused a `KeyError`. |
| Engine evidence | The patch reader refused the calibration manifest. The only working-copy journal and gameplay receipt were from Phase 6. Phase 9 compatibility, streaming, save/reload and rollback still require an approved trial. |

Review outcome is **REQUIRES CORRECTIONS**. [Findings and reproduction](docs/PHASE_09_REVIEW.md) · [Developer remediation](plans/PHASE_09_REMEDIATION.md)

### Combined trial and Phase 9 correction checks · 2026-12-02

| Check | Result |
| --- | --- |
| Combined Phases 6–8 | The exact approved manifest `b6ec7882e88c783ad132ea346f3516376a1e51cd8fa62a64c5492472f5780c87` applied to the disposable copy. Read-only inspection verified all six affected files. The combined IPL holds road 30995, shoulder models 30996 and 30997, and the retained lamp 1294. Serialized render and collision matched for all 134 common rail checks. Gameplay and actual rollback are pending. [Apply receipt](analysis/anne_argal_integrated_apply_receipt.json) |
| Regression and recovery | All 62 automated tests passed. The new combined transaction fixture verified apply and rollback to the exact Phase 6 registration. Independent rebuilds of the combined stage matched. |
| Phase 9 calibration | The corrected preview still places three stock assets on three parcels. Regressions cover nested and grade-separated blocks, the Phase 8 turn reservation, translated equal-area parcels, crossing render/COL triangles, over-cap locked height, bad quaternions and altered stage content. The Inspector smoke test passed. The preview has no game registration. |
| Phase 9 site qualification | CM02 and the sampled CM04 lead did not yield a qualifying ground window. CM05 yielded six flat windows with no demonstrated street-level access. No Phase 9 game package was created or applied. [Land and access evidence](docs/URBAN_GENERATION.md#pilot-scope) |

### CM03 Phase 9 field preflight · 2026-12-02

| Check | Result |
| --- | --- |
| Site | Reviewed plot at X 10910–10930, Y −5915 to −5895. Exact lot support relief was 0.01782 units. The lot and approach are clear of indexed water and measured protection. |
| Sidewalk and vehicle link | Five section traces between the frontage and the existing sidewalk had zero projected support gap. Maximum render/COL height separation was 0.00255 units. Linked the measured road to observed FLA4 addresses 1582:676 and 1582:677 in the unchanged published graph. |
| Stock instance and package | Model 111261 passed fit, binding and text IPL round trip. The field stage regenerated byte for byte. The patch adds one IPL registration to the verified combined copy and passed a read-only check. [Field preflight](analysis/phase9_cm03_field_preflight.json) |
| Regression and recovery | 65 automated tests and the city Inspector smoke test passed. The scratch phase 9 apply and rollback preserved all Phase 6–8 resources and refused a changed prerequisite. Gameplay and actual rollback are pending. |

[Trial procedure and locator](docs/URBAN_GENERATION.md#cm03-field-trial)

The owner approved manifest `db1d8c0e8cb104cd463c3a1c48bcfda3a47c7e9b000628f0f9aba715620cdb2a` for the disposable copy. Apply and read-only post-apply verification passed for both affected paths. Direct inspection verified that the combined Anne–Argal and CM03 IPL lines appear once each and that the installed CM03 IPL references stock model 111261. The original game registration still matches its recorded baseline. [Apply receipt](analysis/phase9_cm03_field_apply_receipt.json)

### Phase 7–9 gameplay confirmation · 2026-12-02

| Check | Result |
| --- | --- |
| Anne–Argal South · Phases 7 and 8 | The owner reported the combined terrain and road site worked in game. The loader recorded the west and east shoulder models (30996 and 30997), the road deck (30995), and both streamed collision members (265733 and 265734). |
| Cottonmouth CM03 · Phase 9 | The owner reported the CM03 site worked in game. The loader recorded the stock building model (111261). |
| Shutdown | The 19:04:06 log records the same write access violation in `std.data.dll` at module offset `0x0016F6DD` as the 13:31:08 baseline. Both backtraces reach `LdrShutdownProcess`. |
| Remaining qualification | Individual checklist observations, streaming return, save/reload and runtime headroom lack separate recorded results. Checksum-verified rollback of the installed combined and CM03 packages remains open. The gameplay report covers the two installed pilots. |

[Loader log](analysis/phase6_working_game/fastman92limitAdjuster.log#L8387) · [Latest shutdown log](analysis/phase6_working_game/ProjectEagle_crashes/2026-12-02_19-04-06.log) · [Baseline shutdown log](analysis/phase6_working_game/ProjectEagle_crashes/2026-12-02_13-31-08.log) · [Test maps](analysis/Post-Phase6-Gameplay-Test-Overview.png)
