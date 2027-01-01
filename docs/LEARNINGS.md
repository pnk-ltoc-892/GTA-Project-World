# Lessons: what works and what doesn't

The owner asked on 2026-12-27 to keep this while building region by region, so each region profits from the ones before.

## How to use it

- **Before a region or a new tool:** read the topics it touches. Don't try again what is listed as not working, unless the reason no longer holds.
- **While building:** add an entry as soon as something is proven or fails. Don't wait for the end; a session can stop at any time.
- **After a region:** fill in its row under "Region by region", merge entries that say the same, and correct entries that proved wrong.
- **An entry** says what was done, what happened and why, and where it was seen. Mark it "seen in game", "measured" or "guess". Failures count as much as successes.
- **If a lesson is a fixed rule,** also put it where it is applied: the tool's check, its settings, or the `world-connectivity` skill.
- **Not here:** faults at one place go to [KNOWN_ISSUES.md](../KNOWN_ISSUES.md), the state of the work to [STATUS.md](STATUS.md), and the owner's rules to [direction.md](rules/direction.md).

Lessons about ground and water are at the end, under "Terrain and water", and in [terrain-toolkit.md](guides/terrain-toolkit.md).

## Region by region

| Region | Worked well | Didn't work | Do differently next time |
|---|---|---|---|
| Road pilot beside Los Santos, 2026-12-27 | Cutting roads into the installed ground; checking by script before the game | Driving late: only then did walkers on the ramps show up | Plan crossings with the old promenade and its walkers from the start |
| 1. Los Santos extension, 2026-12-27 | The traffic test first; the second city, copied as rows of real neighbours with their ground; checks that find floating, sunk or overlapping buildings before the game | Single buildings picked by size looked random and the owner refused them; one yard surface for a plot; land outside the street-ringed plots was missed at first | Compare the Real-map with the pause map before the first install, and look at every surface texture before using it |
| 3. Vice City, 2026-12-28 | Planning and building together with one test at the end; raised highways that cut no ground; only Vice City buildings, by neighbourhood; a drive of my own before the owner's test | Trimming against an even street width; grass through low roads was found only by driving | Run the grass and trim steps straight after the city, and drive every new highway before handing over |
| Southern towns (2026-12-29) | Real bends from the original's roads, one smooth curve at every joint, plants cleared with the roads; each fault corrected in the tools, not by hand | Installed twice before the joints were right; a curve tool that quietly lost junctions; merged plants no check could see | Draw every joint from above before installing; count junctions before and after; ask the game's own lists what stands in a picture |
| Right city (2026-12-29) | The look step: faults measured or seen in drawings and put right in the tools before the first install; installed once with the new tools, and nothing had to be corrected after the look in game (29 pictures) | The houses were planned three times, because each look at the pictures showed one more kind of fault (buried houses, boards in walls); both are checks now | Two neighbouring regions should share one highway surface, or change it at a joint |
| The south (10a), 2026-12-31 | Houses on thin plates on the original's ground; stops beside existing country roads; correcting with a small patch (`pe_patch.py`); looking at about 45 places in the game | A fault in the traffic step rolled the whole region back; a narrow bridge met a dual carriageway; the original's traffic lines ran beside our highways | Run the traffic dry-run before `install`; look at both ends of every bridge on the old side; run `pe_ghost_traffic.py` for the region; compare the plan's highways with standing ones before listing them as missing |

## Roads

| Works | Doesn't work | Proof |
|---|---|---|
| Test the whole space above a road against every original face, upright ones and small plants included (`intruders` in `pe_highway_check.py`) | Looking only at surfaces from above, or at objects' centre points: it missed 38 plant models, a swamp mound over a town street, a crash barrier and four palm trunks | Vice City, 2026-12-28 |
| When original swamp plants or mounds are in the way, load our own copy of their text placement list with trimmed copies (`pe_original_trim.py`). Works only for lists that `gta.dat` names, not for the ones inside archives | Leaving them, or removing a whole plant model that covers 200 units | Vice City, seen in game 2026-12-28 |
| Before drawing a link into an existing city, map its walls at the edge. Where every gap is closed, pass above on pillars | Following the map line: Vice City's west shore has no opening for a car between y -6480 and -7410 | Vice City downtown link |
| Try a big cut in separate clusters at the same time; the failing one shows itself in seconds | One run of the whole network, 100 seconds for one error | `vice-island` |
| After building a road close above grassy ground, give the covered ground a plain surface type (`pe_road_grass.py`) | Only checking models: the game sprouts its own grass on solid ground, and it grew through the cloverleaf's lanes | Seen while driving, Vice City 2026-12-28 |
| Trim originals against the true outline of the pavement and against the plots, once the city is planned (`pe_original_trim.py <network> after <city>`) | An even width from the middle of the street: at a wide corner mud stood 1.4 above the pavement, and swamp plants stood in a hotel | Vice City 2026-12-28 |
| Over original swamp and water, carry the original highway's shape along the route on pillars or low banks (`pe_highway.py`): no ground is cut and long, curved bridges and ramps come with it | Cutting original ground, or repeating straight original deck pieces along a curved route | Vice City, 14 km, driven in part 2026-12-28 |
| Let the tool snap joining roads onto the edge, and check that every end meets something (`pe_highway_check.py`) | Ends typed by hand: 3 to 7 units short, and three ramps missed a highway that bent too early. Only a picture showed it | Vice City cloverleaf |
| Name every ground plan a road network lies on (`"plan": [..]` in `config/road_areas.json`); gap fills count, as `inner-gaps/gap03` | Cutting only one plan: past its edge the road lay on uncut ground with jagged side strips | Vice City island, measured 2026-12-28 |
| Lay out a town's twin lines 12 apart as single streets with `add` | Using the traced lines: dozens of pieces under 20 long | Vice City island, trial cut without overlaps |
| Give a region its own surfaces with `looks` and `light` | The Los Santos surfaces as a fixed list | Vice City island |
| Cut the road into the ground plan and replace only the touched tiles | Laying road pieces on top of the ground: they flicker, and ground pokes through | Pilot, measured and seen in game |
| Join mapped points closer than 7 units into one junction | Keeping them apart: surfaces overlap and the cut fails | Pilot, measured |
| Banks that widen with their height | A fixed bank 3 wide: up to 4.4 high on steep ground | Dry run, measured |
| Trace from the corrected map picture | The old picture: 20 to 130 units off in some areas | Seen in game |
| Keep the map lines an area was built from (`lines.json`) | Reading them again from the viewer: names change once a road is built | Pilot |
| The original bridge `cs_roadbridge04` for spans of about 80 | | Two of three driven in game |
| Lay short joining roads over the ground as raised "road" lines (`tools/city-rules/connect_ends.py`): no tile is cut, 95 roads solve in 80 s and go in as one release in 2:30 min | Cutting every short road into the ground with `roads`: hours for the same number | Joining roads, 2026-12-31 |
| Look at both ends of every proposed road from above before building (`72` x 72 around each end): about half of the proposals were wrong | Trusting "both ends lie near a road": lines through guard rails, loops and yards, or beside a standing road | Missing roads, 2026-12-31 |
| Decide first which planned roads lead somewhere, and cut off the rest again and again (`missing_roads.py choose`) | Building every pink line: 51 paved ones would have ended in nowhere | 2026-12-31 |
| Ask the world index for all names in one query (`originals` in `pe_map_game.py`): 1 s | One query per name: more than 9 minutes, and four processes at once looked as if they had died | 2026-12-31 |

Not proven yet: steep hills, cuts into original ground, long or curved bridges, tunnels, interchanges, rails.

## City, buildings and objects

**The first city of region 1 was refused by the owner on 2026-12-27:** 133 of 182 buildings were picked one by one from a shuffled list. Buildings are now copied as rows of real neighbours. Rows below that mention whole blocks, approved lists or single buildings describe the old method.

| Works | Doesn't work | Proof |
|---|---|---|
| Read Vice City's models through their draw list (`true_materials` in `pe_wetland.py`), and count road pieces the survey files as "detail layer" or "interior" (`also` in `config/neighbourhoods.json`) | Reading the triangle list: it names one material for the whole model, so streets looked like pavement and only 121 lots were found instead of 346. Check a new city's street textures first | Measured 2026-12-28; Los Santos reads the same as before |
| Copying **lots in their original order** along one street: house, garage, fences, plants and ground together (`pe_neighbourhoods.py`, `pe_neighbourhood_plan.py`) | Choosing buildings by size and type: a mansion's garage stood alone seven times, and one plot mixed 11 districts | Owner's look, then measured |
| One real neighbourhood for each area, set in `config/region_builds.json` | One list of "homes" for the whole city | Owner's look, 2026-12-27 |
| Finding the front of **each placed copy** by its way to the original roadway | One front side for each model: for 89 of 182 buildings, copies disagreed | Measured |
| Cutting the original ground out with its light and laying it on our terrain (`pe_yard_ground.py`) | One surface for a whole plot | Seen from above beside the original |
| Checks that ask whether something belongs there | Checks for floating and overlapping only: all passed on the refused city | Region 1 |
| A plan page beside the real places (`pe_plan_page.py`) before building | Judging by numbers | Region 1 |
| Letting hand-drawn plot outlines overlap the pavement | Outlines that stop short of it: no lot fits | Seaside, region 1 |
| Look at a picture of each suggested building before using it | Trusting the type alone: about 15 of 120 were bridges, signs or tanks | Survey sample |
| Whole finished blocks fit most empty ones: 779 of 937 by size | Choosing 2,630 buildings one by one from 950 models takes far longer | Measured, not built yet |
| Looking once at every possible building of a city on picture sheets (347 for Los Santos) and keeping an approved list in `config/region_builds.json` | Leaving out bad ones as they turn up: hillside houses on stilts, trailers and story houses kept coming | Region 1, 2026-12-27 |
| Taking plots from the edges of the built streets, plus outlines by hand for land that streets don't close in | Only the closed plots: the seaside and the south-west block were missed until the Real-map was compared with the pause map | Region 1, 2026-12-27 |
| Copying houses only from places where their floor is near their street's height | Copies from hillsides: buried 8 to 10 deep or floating | Found by the check, 2026-12-27 |
| Yard surfaces on exactly the ground triangles inside a plot, taken out of the ground tile | | Measured: area matches, tiles otherwise byte for byte |
| Single buildings along the street after block copying | Relying on whole blocks: our plots are irregular, so usually only 1 to 5 buildings of a block fit | Region 1, measured |
| Looking at a texture before using it for a yard | Trusting its name: `sjmhoodlawn41` is cracked concrete | Seen in game 2026-12-27 |
| Grass beside a dirt track | Bare dirt beside it: the track can't be seen | Seen in game 2026-12-27 |
| Run the survey steps one at a time | Overlapping runs: they overwrite `blocks.json` | Happened 2026-12-27 |

## Traffic and pedestrians

Tool: `tools/pe_paths.py`; streets are listed in `config/paths.json`. `tools/game-check/traffic.py` counts who moves.

| Works | Doesn't work | Proof |
|---|---|---|
| Writing new points into `paths.img`, rebuilt from the original each time; undo is byte for byte | | 95 points on one street, seen in game 2026-12-27: 17 people on foot and about 9 cars, both ways, keeping right |
| Starting in tile 1956 (x 3000 to 3750, y -1500 to -750), which was empty | | Measured; no original point was touched |
| Points every 16 for cars and 12 for walkers, on the built surface; walks 7.5 from the middle | | Seen in game |
| Leaving out people who sit in cars when counting walkers | Counting every person: drivers looked like walkers | First count, 2026-12-27 |

| Joining our points to the old network at the four road joins | | Seen at one join (2890, -1137): a car drove from our street into Los Santos. The other three are checked by script only |
| One-way highway sides set in `config/paths.json` | | Both directions measured in game, 2026-12-27 |

Not proven yet: more than one lane each way, and signals. In tiles that already have points, new vehicle points move the numbers of the old walking points; the tool renumbers their links, tested by script only.

## Placing buildings

| Works | Doesn't work | Proof |
|---|---|---|
| Give every house a ground of its own from a table of combinations, unlike its close neighbours (`pe_yard_mix.py`), and draw "terrain" with the look and direction of the land around it | One yard surface for a whole neighbourhood: brown squares round every house. A measured style that says "no path" left all 90 houses of the Southern towns without one | Owner, 2026-12-29; tried on three planned regions |
| Choose surfaces by their picture, and only seamless ones: many ground textures of the original have a kerb, a red line or a grass edge painted in | Choosing by name or by how often a texture is used | Samples of 15 cities, 2026-12-29 |
| Pave between plots only where plots cover over 35% of the block, and take away plants that would grow out of concrete | Paving every block of a city: West city would have lost 3,258 plants and its green hills | Trial, 2026-12-29 |
| Choosing each lot by comparing the shape of its original ground with ours, then fitting the rest with a terrace that has the original slope | Choosing by width and order, and looking at the ground afterwards: 25 of 183 buildings had walls ending in the air | Region 1, 2026-12-27 |
| A terrace level with the street in front, cut into the hill behind | A flat terrace raised to the highest point: steps too high, most houses refused | Region 1, 2026-12-27 |
| Looking level at each building from four sides (`pe_building_sound.py`). Walls are not drawn from behind, so buildings that leaned on a neighbour are open there | Trusting the outline: 12 of 183 had an open side | Region 1, 2026-12-27 |
| Planning each plot's ground for the place, from a short list of solid textures | Cutting it from around the original house: 73 textures in one city, with pieces of road and hedge among them | Region 1, 2026-12-28 |
| Drawing fences along the plot's own edges, as the original game does in its ground models | Copying fence objects with the house: they stand at odd places | Region 1, 2026-12-28 |
| Measuring heights on the finished ground, after the roads are cut in | The terrain before the roads: up to 0.35 off beside pavements | Region 1, 2026-12-28 |
| One decision for each border: the whole fence line, or none | Leaving out single pieces beside a neighbour's fence: 17 loose stubs | Region 1, 2026-12-28 |
| Building in layers and testing each pair (`pe_layers.py`) | Placing trees and lamps without looking at fences and drives: 16 clashes | Region 1, 2026-12-28 |
| Refusing places on a bend | One straight house across a bend: it stands askew | Region 1, 2026-12-27 |
| Testing every building again when all neighbours stand, and replacing the ones that fail | Testing only at the moment of placing: a later terrace changed the ground beside 4 buildings | Region 1, 2026-12-27 |
| Leaving out overhead wires, traffic lights and anything that hung on something not copied | Copying every object of a lot: wires and a bridge barrier floated | Region 1, 2026-12-27 |

## Planning and building whole regions

| Works | Doesn't work | Proof |
|---|---|---|
| Running the real builder on a plan, in memory, before anybody approves it | Trusting the plan's own checks: they passed while the builder failed in 9 of 12 regions | All regions, 2026-12-28 |
| Asking the game's water file whether ground lies under water | Taking every original surface as land: 20 km of planned road lay on sea and river beds | All regions, 2026-12-28 |
| Making streets drawn twice into one before building (`Net.unzip`) | Merging only their junctions: the two then leave in the same direction, and their corners meet trillions of units away | Argal town, 2026-12-28 |
| A junction where two lines cross or come too close (`cross`, `meet`, `branch`) | Expecting the map's lines to share a junction where they touch | Left city: 77 changes made by itself in 705 lines, 2026-12-28 |
| Looking for a road's edge inside another road (`buried`) | Comparing edges only: roads that overlap without a common edge aren't found | Argal town, 2026-12-28 |
| Comparing the result with the plan's heights | Reading only "no overlap, not steep": once every road came out at height 0, and those checks still passed | Argal town, 2026-12-28 |
| Rebuilding the finished areas in memory after a change to a shared tool, and comparing face by face | Assuming a new option leaves old areas alone | Los Santos extension and Vice City came out identical, 2026-12-28 |
| Timing where a slow tool spends its time first. Two lookups took nearly all of it: a region's roads went from over 8 minutes to about 1 | Waiting, or running it less often | Argal town, 2026-12-28 |
| One settings file and one range of model numbers for each region | One shared file: regions built side by side would overwrite each other | 2026-12-28 |
| Two twin lines of a highway as one road with a middle strip | Building each drawn line: joins between them zigzag | All highways, 2026-12-28 |
| Trees at least 20 from a highway, none on the ground of an interchange | Filling the ground between ramps with plants: they came through the decks | Vice City, seen by the owner 2026-12-28 |
| Looking for a standing road up to 34 beside every missing line, with all lane textures of the original roads (`standing_roads.py`) | Trusting the survey's "missing" and "partly built": 116 such roads already stand, some with a rare texture | All regions, 2026-12-28 |
| Putting a highway's end on the original end it continues, found from the road's cut edge (`pe_original_ends.py`) | The pause map's end point: it lay 20 to 285 off, once in the middle of a standing bridge | Argal town, Southern towns, 2026-12-28 |
| A raised road for every join between a street, a highway and a standing road (`pe_raised_links.py`); it never cuts the ground | Letting streets end at the planned crossing point: heights and edges don't meet | Argal town, 2026-12-28 |
| Two road ends facing each other below a highway as one road that passes under it | Linking each of them up to the highway: no room to climb | Southern towns, 2026-12-28 |
| One street where the map draws two less than 26 apart (`single_streets.py`) | Building both | 48 in the whole plan, 2026-12-28 |
| Leaving out off-road tracks that would need a bridge | Short track bridges over ravines: slopes over 100% | Southern towns, 2026-12-28 |
| `"grade": 0.075` and a pinned border height for a highway over mountains | The usual 5%: a viaduct 30 above the ground | Southern towns, 2026-12-28 |
| Filling open blocks between built ones until about 30% stay open, and more districts of the same city where houses run out | Building only the blocks the paper plan chose: 155 lots and an empty centre, then 298 and a real town | Argal town, 2026-12-28 |
| Street furniture as a last layer, by the rates of the copied neighbourhood (`pe_street_things.py`) | Lamps alone | Argal town: 60 of 72 rules kept instead of 43 of 60, 2026-12-28 |
| Measuring a signal or lamp from the foot of its pole (`data/city-rules/feet.json`) | From the model's origin, which hangs over the lane | Argal town, 2026-12-28 |
| First the regions whose blocks lie on our own ground: Argal, Southern towns, Left, Right, West, Northern, then Jackalope, Central and Basin | Anywhere City and Half-built city early: their blocks lie on original ground between original streets, which needs one more tool | Counted for all regions, 2026-12-28 |
| Sampling where a slow tool spends its time, then remembering what never changes and checking only changed blocks: 226 to 105 s with the same houses | Cutting checks | House planner, 2026-12-28 |
| `build_region.py install` starts only when `roads`, `city` and `stage` have all passed since the last change, and a step that is repeated loses its old "passed" first | Commands chained in a script: the ground check of the Southern towns failed, and the next command installed the roads all the same. They were rolled back within the hour | Seen 2026-12-28, 2 cracks and 658 moved places in the working copy |
| Join small blocks before cutting (`merge_blocks.py`): original shop blocks are about 107 by 70, downtown blocks 139 by 86 | Building every street the map draws: Left city's middle block had 3,456 square units, too small for shops with a yard | Measured, Left city |
| Ask a second and third similar city where a block stays empty (`second` in the area, set by `build_region.py`) | San Fierro alone for Left city's flat downtown: its lots were built for slopes, and only 13 of 71 are flat and narrow | Measured, Left city |
| Leave out planned lines that the original already has. Look at the original from above first | Trusting the survey's "missing": 11 highways and floating bridges of the Northern towns existed or led nowhere | Northern towns |
| Measure the ground along a line before changing its kind (`under` heights) | Turning a bridge into a cutting because its ends were low: a valley with a cliff lay between, and the ground moved 34 | Southern towns, found by the guard |
| Lift the ends of low bridges to the ground on both sides (`abutments` in `pe_raised_links.py`) and let them keep a flat deck (`gentle="bridge"`) | Planned deck heights: humps of 50% and more, or ends buried in the bank | Southern towns, West city |
| Close blocks between streets and a highway as blocks of their own (`highway_blocks.py`), but only where the streets alone don't close them | Tracing them all: West city had two outlines over each other and ten pairs of overlapping houses | West city |
| Keep buildings from under every raised road, in all blocks (`viaducts` in `pe_neighbourhood_plan.py`) | Checking only blocks beside the highway: 12 shops reached into the space over it | West city |
| Give a loose road end the nearest bend ahead, or the straight itself (`open_ends.py`), and keep a road once another ends on it | Bends only: an end 40 from a long straight stayed open | Test, 2026-12-28 |
| Keep decisions made by hand in `tools/city-rules/by_hand/<region>.py`; `build_region.py <region> fresh` applies them to new settings | Typing them into the settings: lost at the next draft, as the traffic setting `ends` was in four regions | 2026-12-28 |
| Bring every road to within 3 of the ground on both sides before cutting (`near_ground.py`), junctions together, bridge ends first | Planned heights as they are: hundreds of places where the ground moved over 6 | Right city: 0 left; Left city: 10, then 0 |
| Check the moved ground on the cut in memory (`ground_moved.py`, 6 s, a step of `roads`): it names the road beside each place | Waiting for the guard at staging, many minutes later | Same findings as the guard, 2026-12-28 |
| Hilly regions set their own `slopes`, and a mountain road its own `"grade"`; both reach the planner and the road builder | A steeper limit in the planner alone: the builder flattened the road to 13% again and stood 7 off the ground | Northern towns |
| Turn hair-thin ground pieces beside a road (`turned` in `pe_road_cut.py`), again and again until none is left, also across two ground triangles of one kind | One pass: it left steps of 0.2 where thin pieces lay side by side | West city 12 steps to 0, Left city 3 to 0 |
| A track along a cliff is left out; a road 1 to 3 from a shore is moved a little | Looking for heights that suit both sides | Left city |
| Join the traffic of two regions where their highways meet (`meet` in `pe_highway_paths.py`); an end that waits for the next region gets a way to turn round | Asking every highway end for an original road nearby: the traffic step stopped at the border of the Southern towns | Southern towns |
| Check every end of every raised road on the built surfaces (`loose_ends.py`, a step of `roads`), against streets, original roads and the neighbouring regions | "Meets a street" in the plan: 10 bridges of the Southern towns and 8 of Argal stood 0.4 to 2.3 above or below their street, and 14 ends of three other regions lay 10 to 40 from it | Six regions, 0 left; Argal and the Southern towns taken out and built again |
| At least 26 of street between a bridge and the next junction (`bridge_ends.py`), its end held to the bridge's height (`"meets"` in the area) | Short stubs: the network merges anything under 22 into the junction, and a gap opens behind the bridge | West city, Right city |
| Leave the last junction before a bridge where there is room | A side road beginning right beside the bridge: both lie on each other | Northern towns |
| Write a region's new settings over the old file, and let readers wait a moment | Moving the old file away first: another region's city step reads all settings files, and West city's stopped on Left city's missing file | 2026-12-28 |
| Ask `pe_ground_scan.py at x,y` what stands somewhere before calling it empty; roads of an earlier phase (models `pe...`) are known to `earlier_roads.py` only | The original game files alone: 2 km of good roads beside Jackalope looked like holes in the ground | Jackalope, found before anything was built |
| End a new highway where the original one begins (`shortened` in `pe_original_ends.py`), and leave out a bridge that already stands | The pause map's end: two highways ran 127 and 266 along the original road | Jackalope |
| Compare planned streets with the roads that stand (`standing_streets.py`, part of `fresh`) | Building every street of the plan: 14 of Jackalope's lay on original roads | Jackalope; the other six regions were clean |
| Treat -20 in a ground plan as a gap, not as a height | Junctions beside an earlier road were pulled down by 13 | Jackalope |
| Count road faces wound either way when joining an original road | Only upward ones: the joining piece passed the road beside it and folded | Jackalope |
| Join street traffic across region borders (`border` in `pe_paths.py`), and use one point where two regions, or a street and the original game, put a point on the same place (`one_point`) | Joining highways only: 103 driving points of Right city were cut off; West city's traffic stopped on a link 0.15 long | Right city, West city, 2026-12-29 |
| Let the ground of two regions share its border points (`stitched` in `pe_road_cut.py`), but leave slivers along the edge alone | Each region cutting its own side: cracks where two ground plans meet; and slivers cut by their own corner stopped the city check | Argal, West city, 2026-12-29 |
| Measure clearance at an original road's end only up to 1.5 above it (`leads`) | Counting bridges and roofs above it: street ends were lifted to them | Central city, 2026-12-29 |
| Lead a street to the original road there is, and drop its old fixed end | Pinning an outdated end: a crack at the shore that the guard refused | Argal, 2026-12-29 |
| Judge whether a line doubles an original road by the surface, whichever way its faces point | Looking only at faces that point up: the dirt roads round Jackalope point down, and ten tracks were laid over them. The trim stopped the install | Jackalope, 2026-12-29 |
| Leave a road out when original ground would have to be lowered by more than 8 (`DEEPEST` in `pe_original_trim.py`), and run `pe_original_tears.py` after a trim | Lowering every original in the way: 47 units of cliff would have gone and torn away from its neighbour | Jackalope, 2026-12-29 |
| Hold the corners that an untrimmed neighbour shares (`shared` in `pe_original_trim.py`) while ground is lowered | Lowering all three corners of a wide triangle: a cliff corner 60 units from the street came down by 14 | Jackalope, 2026-12-29 |
| Give a ground point that lies on the road's edge the road's own height (`on_edge` in `pe_road_cut.py`) | The average of the edge round it: steps of .1 to .2 that show as cracks | Jackalope, 2026-12-29 |
| After `install`, let `pe_make_way.py` take our own older objects off new roads (a step of `install` now) | Checking only what the region itself placed: a highway ran through a shop that Left city had placed three hours before | Jackalope, 2026-12-29 |
| **Before planning a town between original streets** (Half-built city, Redland, Anywhere City): scan it for missing ground (`pe_ground_holes.py`), blank textures (`pe_blank_textures.py`) and roads that break off, and mend those with the region | Taking original streets as complete: blank surfaces, pits and unfinished crossings were first seen in game, by the owner | Jackalope, 2026-12-30 |
| Compare the surface at each place when counting doubled ground | Comparing totals: one harmless edge stopped the install, and a real double could have hidden behind one that went away | Jackalope, 2026-12-29 |
| Stop a picture series when the game says "indoors" (area code, `pe_region_views.py`) | Going on: 3 pictures of an empty world | 2026-12-29 |
| **To do before Half-built city:** neighbouring ground pieces share every corner, or something solid lies below the joint | Plots cut into the ground with nothing below: hairlines of sky at the plot edges, seen by the owner | Argal town, Left city, Jackalope, 2026-12-30 |
| Run `stage` right after `roads`, before `city`: it finds bad joints 10 minutes earlier. `city` comes after, then `install` | `city` first: it had to be planned three times | Jackalope, 2026-12-29 |
| Look first at what the old city has already: its bridges, quays and elevated highways. Go on from the end of an old elevated highway, measured from its cut edge | Following the plan: Central city's `hw3` ran 450 beside the old viaduct, and streets crossed the old city's ground or its skyscrapers | Central city, 2026-12-29 |
| One through highway, with every other as a fork on it, named in one direction | Highways that end on each other: they refer to each other in a circle | Central city, Basin town, 2026-12-29 |
| On a climbing road, a joining road beside it is not a crossing (`joints` in `pe_highway_check.py`) | Comparing heights of points 20 apart: false alarms at every fork on a slope | Basin town, 2026-12-29 |
| Give a hilly region its `slopes` from the start, and each steep connecting road the grade its plan needs, counting the level part at both junctions (`needs` in `by_hand/07-basin-port-shore.py`) | One limit for all: a short steep road pulls its junctions up to 8 off the ground | Basin town, 2026-12-29 |
| Two short bridges over one shallow bay become one, and a stretch under a new highway that leads nowhere is left out | Building every short bridge of the plan: corners in the air and turned faces | Basin town, 2026-12-29 |
| Start the game after every city, and count all placed objects against the engine's limit (`pe_engine_limits.py`, a step of `install`) | Verified files alone: four cities went in unseen, 139,069 objects for a list of 100,000, and the game stopped while loading at `0x005381A5` in `LoadObjectInstance`. The limit is 300,000 now | 2026-12-29 |
| Count the collision files (`.col`) of all archives before every install: `pe_engine_limits.py` fails above 2,500, and `pe_fewer_collisions.py install` joins ours without changing a shape (2,744 became 1,770) | Installing seven parts in a row with only file checks: from part 15 on the game stopped while loading, at a random place in the memory manager. 2,528 files load, 2,546 do not, and no setting names this limit | Finishing the map, 2026-12-31 |
| Find a crash by halving in a test copy (`analysis/`, large files as hard links, own `gta.dat` with the load list of an earlier release): 50 seconds a try, nothing rolled back. Name each part by its content; the files are renumbered with every release | Guessing at limits: file size, size of one shape, memory and parked cars were all wrong. Installing refuses files with a second name, so delete the copy first | Finishing the map, 2026-12-31 |
| Hold a plate over a hole below everything that stands, at its corners and one step beyond (`below`, `tucked` in `pe_mend_ground.py`), and check it with a second reader (`Standing`) before installing | Reading only the files listed under "regions": our first ground lies in others, and half of the plates (32,000 of 65,000 square units) would have flickered on it | Finishing the map, 2026-12-31 |
| Add new traffic links to those that are there | `traffic_ties.py --write` after an install: roads linked earlier no longer count as open ends, so 317 of 328 links left the list | Finishing the map, 2026-12-31 |
| Reading the engine's own count of streamed models (0x8E4CB4, limit at 0x8A5A80) beside the memory of the whole game during a drive | Lowering `Memory available` by guess: 2048 to 1400 helped nothing, since each counted MB takes about 2.4 MB of the 4 GB the game can have | Finish of the map, 2026-12-31 |
| A road onto an airfield without traffic (`"traffic": false`) | Giving every joining road cars: they drove beside the runway | Finish of the map, 2026-12-31 |
| A check that shows its progress and starts with the places in question | Two large checks at the same time without any output: 12 minutes for nothing | Finish of the map, 2026-12-31 |
| Lay every highway surface as its settings say (`turned`, `period`, and `flip` where the texture's line belongs in the middle), from the direction measured in the original | One fixed way for all: stripes across the lanes of Southern towns, and narrow bridges that looked like planks | Southern towns, Right city, seen in game 2026-12-29 |
| Open land, and all land between the plots of a country town, keeps the terrain's own ground (`keeps` in `pe_yard_ground.py`) | The yard surface of the copied city on every block: dark car park ground in the middle of meadows | Southern towns, Right city, seen in game 2026-12-29 |
| A road that lies in a cutting comes up to the ground before a raised link takes over, and the highway check fails on any slope above 20% (`jumps`) | Trusting the average slope: one link in most regions dropped 2 to 3 within six units | Southern towns, 2026-12-29 |
| A city block whose plots cover less than an eighth of it keeps the terrain between them (`sparse`) | Paving a whole hill for three buildings | West city, seen in game 2026-12-29 |
| Joints of raised roads: rounded corners up to 12, banks and side walls that follow the curve, a middle strip that runs to a point, slip lanes that grow out of the highway's edge from no width, pavements that run out over 16 before a link (`Build.corners`, `Line.leave` in `pe_highway.py`) | Laying straight strips against each other: star shapes with square corners, holes in the banks and ramps with blunt ends. The owner saw it in every new city | All new cities, 2026-12-29 |
| Draw the joints from above before installing, and test that every spot of a joint has exactly one surface (`tests/test_interchange.py`) | Checks that only measure slopes and clearances | 2026-12-29 |
| Releases are staged against the original engine settings: `build_region.py` puts the original limit back for `stage` and `install` and raises it again as the last step. After a stop in between run `pe_engine_limits.py install` before starting the game | Leaving the raised limit in place: staging refuses it | 2026-12-29 |
| A link that meets a street's end at more than 35 degrees bends into it over the street's last 24 (`swing` in `pe_raised_links.py`) | Ending it square across the street's end | Southern towns at 6886, -7108, seen in game 2026-12-29 |
| Plain concrete for the middle strip of a highway | `crossing_law`: its dark patch repeats every 5 units and shows as bands across | Southern towns, seen in game 2026-12-29 |
| Bends copied from the original's roads (`pe_curves.py`, first step of "roads"; 5,600 real bends in `data/city-rules/curves.json`). Usual radius now 150 to 190 on roads, as in the original (194) | Lines drawn from the map and only rounded at their corners: usual radius 110, tightest 13 | All new cities, owner's finding 2026-12-29 |
| Count the junctions as the road builder finds them before and after any tool that moves roads, and leave a road alone where one would be lost | Trusting the ends' distances: 7 of 68 junctions fell apart, 5 blocks and 23 houses were gone | `junctions` in `pe_curves.py`, found by the city check |
| The planner makes every test of the final check itself and replaces the house (`on_road` in `pe_neighbourhood_plan.py`) | Testing only plants and house parts against the roads: beside a bend a house leaned over the street, found minutes later by the check | Southern towns, 7961, -8410 |
| Pieces that go on as each other (street, link, bridge) get their bends as one road | Each piece by itself: a kink at every seam | `chains` in `pe_curves.py` |
| A road swings into a highway in one curve and may keep 30 degrees of slant (`swung` in `pe_highway.py`) | A straight last piece of 14 set square to the highway: a kink of radius 8 to 17 | Southern towns' links |
| A fork's slip lanes get a real highway bend and the size that makes them round; one that would be sharper than 20 is left out | One size for all: radius 11 at a slanted fork | `pe_interchange.py` |
| When a road moves sideways, its height follows the ground and the ground 8 beside it is looked at too | Old heights on new ground: banks of more than 6 | `ground_moved.py`, OR-JXGEY |
| Look inside merged models: `pe_wetland_clear.py` takes our wetland plants off roads, in the same release as the roads, and checks after every install | An object check that sees a merged patch of hundreds of plants as one object: 63 plants stood on or beside the highways unnoticed | Southern towns, owner's finding 2026-12-29 |
| Find what a thing in a picture is by listing everything the game loads there, then measure it | Guessing from its look: "the game's own undergrowth" was wrong, our ground has no such surface | The same trees |
| Look for two test classes with one name: Python runs only the last | Trusting the number of passed tests: eight tests in `test_neighbourhoods.py` never ran | 2026-12-29 |
| Look before installing: `pe_look.py`, last step of `roads` (8 s) and of `city`. It measures bends, double surfaces, slopes and the room under every raised road, and draws every joint with its real textures and the busiest streets | Finding looks in game after a full install: every city was built two or three times | Right city, 2026-12-29: six faults found and put right before anything was installed |
| Checks that report everything in one run (`LOOKS` in `build_region.py`); a failed one still blocks the next stage | Stopping at the first fault: the next one showed up a run later | Right city, 2026-12-29 |
| Highways climb over every street that goes on below them (`pe_passes.py`, a step of `roads`) | Checking raised roads only against each other: three streets of Right city and one of the Southern towns ran into the side of a highway with 0 to 2 free | 2026-12-29 |
| Where a street goes on as a link, both take the ground's height at the new place (`lift` in `pe_curves.py`) | Keeping the old height at the seam: a jump of 2.6 at the end of `link-gm6dg` | Right city, 2026-12-29 |
| Take jogs of one or two points out of a highway's line first (`unjogged`) | Rounding them: a bend of radius 41 on a highway | Right city, `hw5` |
| Start `roads` from a copy of the settings taken before the first run, when a tool has changed | Running it on its own result: roads marked `"curved"` are skipped | `config/before_curves/<region>.json` |
| Copy only buildings that show at least 2.8 above their ground (`buried` in `pe_neighbourhood_plan.py`; the city check "every building shows above its ground") | Taking every level lot: houses that stand below their street in Los Santos, bridge legs and distant models came along and left empty plots. The check for sinking allowed them as "deep foundations" | Right city, 2026-12-29: 13 of 402, seen in the look pictures as thin outlines |
| Test the whole shape of a street object against the buildings (`into` in `pe_street_things.py`; city check "no street object goes into a building") | Testing only its foot: a billboard went 13 deep into a taller building and the arms of wire poles into walls. A board that hangs over a lower roof is right, as in Los Santos | Right city, 2026-12-29: 14 objects |
| Compare what stands with what the plan asked for: the city check "the plan's essential buildings stand" | Trusting the plan: its essential buildings (30 in Right city, among them fuel stations, police and a hospital) got as far as the settings and were never handed to the builder. No check noticed, two cities were built without them | Owner's question, 2026-12-29 |
| 5.5 free below raised roads, 6 as built, measured over existing roads too | 4.6: the tallest vehicle is 4.8 high, and only one original crossing in twenty is that low. Roads that stood there before were not measured at all | Owner, 2026-12-29 |
| Furnish every kind of road, not only streets | `pe_street_things.py` skips everything that is not a street: 3 objects along 16 km of highway, 38 along 44 km of country road, against 45 per km of street | Owner's note, counted 2026-12-29 |
| At most three heavy steps side by side: memory is the limit, not the processor. Never `fresh` a region while its `city` runs | One job for each processor thread | 2026-12-28 |

## Checking in game

| Works | Doesn't work | Proof |
|---|---|---|
| Driving the new highways once before the owner's test | Relying on views from the air: they did not show the grass in the lanes | Vice City 2026-12-28 |
| Checking what a script reads before believing it: the survey's `World` shows the original models, not our installed copies | Reporting its hits as faults: a swamp mound "on the street" had long been trimmed | Vice City 2026-12-28 |
| Planning a turn with points round the corner | Straight lines between two roads: the car cut the corner and stuck on the end of a wall | Vice City 2026-12-28 |
| `begin <pid>` when the intro or menu is showing | Sending keys at once after "still loading" | 2026-12-27 |
| Calling up a car with a phrase without a B | Old cheat codes; phrases with a B freeze the player | 2026-12-27 |
| Restarting the game when teleports land in the wrong place | Trying again and again in the same game | 2026-12-27 |
| Ending the automatic drive before a road's end | Turning round at the end: it drove into the river | 2026-12-27 |
| Logging position and car health all the way | Pausing the log for a picture: the cause of a knock was lost | 2026-12-27 |

## Working method

| Works | Doesn't work | Proof |
|---|---|---|
| Counting what is drawn in the finished package | Counting what was planned: the check reported walls and fences of four towns as made, none was drawn | Survey, 2026-12-30 |
| Comparing plan and result item by item, with a reason for whatever is missing | A list "still by hand" that no tool and no person reads: 654 half-built roads, all special places, zones and parked cars got lost that way | Survey, 2026-12-30 |
| One name for one thing in a long function | Using `ground` for the terrain and again for the paving of a plot: from the second plot on every edge was lost without an error | `pe_yard_ground.py`, 2026-12-30 |
| Scanning an original town for holes, blank textures, broken-off roads and bare streets before building in it | Taking everything original as complete | Jackalope city, survey 2026-12-30 |
| Looking at the map picture of a few doubtful spots before believing a percentage | Trusting "a road lies along 90% of the line": 331 hectares of our own dirt and rock ground counted as road | Survey, 2026-12-30 |
| Deciding steep, doubled and tunnel roads in the layout (`plan_layout.py`) | Finding them one by one in `roads` | Regions built so far |
| Refusing to work with roads that were cut from an older ground | Reading them anyway: after Right city was installed, Left city's saved roads no longer matched the ground they share, and the land seemed 10 to 50 units above the road. A finished neighbour means `roads` again | Left city, 2026-12-29 |
| Taking the front of two faces that lie back to back when judging walls | Taking whichever came first: the small countryside fuel station, planks with a face on both sides, was refused as 86% open | Argal town, 2026-12-29 |
| Asking for the level ground that the main building itself needs when choosing a spot | Only looking at how uneven the whole site is: the fuel stop got its café but no station | Argal town, 2026-12-29 |
| Looking at every service building on its finished plot before any house is placed, and moving it while blocks are still empty | Looking only after the houses: school and clothes shop were taken away for a steep plot and found no other place | Argal town, 2026-12-29 |
| Trying another city's building where none of the town's own fits | Only the own cities: Argal's one "fire station" was an ordinary building and was refused 942 times | Argal town, 2026-12-29 |
| Reserving squares and car parks among the shops before the houses, the smallest flat blocks that do | Only the land left over: it slopes, so Argal got two parks and nothing else | Argal town, 2026-12-29 |
| Refusing a rounded corner that reaches into its own road, and trying a smaller one (`within` in `pe_highway.py`) | Any corner that is clear of other roads: where a link swings outward its side wall stood 1 unit inside the lane | Argal town, 2026-12-29 |
| A road that meets a link on a slope keeps to the ground's height at its end | Letting it dive to its own planned height: a link never digs, so the joint had a step of 36% | Argal town, 2026-12-29 |
| Even textures on squares and between city buildings ("banded" in `config/yard_mixes.json` names the others) | Any paving: some have broad bands and look like planks when repeated over a large area | Argal town, 2026-12-29 |
| When two buildings are too close, taking away only the last one, and barring only that spot | Taking away both and barring them in the whole block: a fuel stop lost its station | Argal town, 2026-12-29 |
| Pictures of a town with the region's own road surfaces (`cut.use` in `pe_plan_page.py`) | The standard surfaces: the picture showed stripes across streets that were right | Argal town, 2026-12-29 |
| Large buildings (mall, stadium) as services that get a block of their own, the rest of it their car park | Copying whole places piece by piece: their ground does not fit ours | Prepared for Left city, 2026-12-29 |
| Starting a highway at the height of the ground there, and the road that leads to it as well | The planned height, 2 below the ground: a step of 35% at the first metre | Left city, 2026-12-29 |
| Starting a bridge at the edge of the junction before it, at the junction's own height | At the middle of the junction and at the plan's height: the junction lay 1 to 2 off the bridge | Left city, 2026-12-29 |
| Looking at the ground beside a street near water, and leaving out a street that a neighbour already replaces | Keeping every drawn street: one ran along a steep shore, and its new line lay on the street beside it | Left city, 2026-12-29 |
| Rounding the first bend of a highway by hand where it leaves a standing one | Leaving it to the fitting of bends, which only takes jogs out of highways | Left city, 2026-12-29 |
| Testing every service building once on level ground when the list of them is made (`sound_on_level` in `service_lots.py`) | Finding out at each place: a school with a wall that ends above level ground was refused 40 times, and used up the tries of all others | Left city, 2026-12-29 |
| Country stops outside every block with houses and off planned railways (`built_up`, `planned_rails` in `pe_roadside.py`) | Only off roads and highways: one stood among the houses of a large block, one had a railway through its middle | Left city, 2026-12-29 |
| Keeping planned railway lines free while houses are placed | Planning houses without the rails of the last round: four buildings in Right city stand on one | Right city, seen in the viewer 2026-12-29 |
| Drawing the map from what the game holds: roads by surface, houses by outline, empty blocks by the colour of the ground | Showing the pause map with marks on top: unbuilt cities looked finished in the viewer and in the pause menu | Whole map, 2026-12-30 |
| Trimming a layout: measure each road end against the whole line beside it (45 units), and count crossings on the level as junctions | Comparing only end with end (24 units): it dropped 40 km of good roads | Draft layout, 2026-12-30 |
| Joining road pieces into whole roads before looking for places beside them | Looking at each piece between two junctions: most are too short, and 27 km of road seemed to have room for few places | West city, 2026-12-29 |
| Loading only the few buildings needed from another city | Loading whole cities for a fire station: 8.7 GB of memory | Argal town, 2026-12-29 |
| Lifting the end of a highway to the ground together with its street (`abutments` in `pe_raised_links.py`) | Correcting each end by hand: Jackalope had a dozen | Jackalope city, 2026-12-29 |
| Taking out a street that shrinks to nothing when its neighbours are joined below a highway (`under` in `pe_raised_links.py`) | Leaving it: a road without length stops the whole cut with a division by zero | Jackalope city, 2026-12-29 |
| Asking whether an original road has a surface before a highway climbs over it (`is_built` in `pe_passes.py`) | Trusting the traffic points alone: some original roads were planned and never built, and two highways climbed over nothing | Jackalope city, 2026-12-29 |
| Using the holes between original streets as blocks (`"original_blocks": true` in the city's settings, `pe_original_blocks.py`) wherever a city already has streets of its own | Only the blocks between our streets: Jackalope got 7 blocks instead of 76. Large buildings, parks and squares must be allowed there too (`old` in `pe_neighbourhood_plan.py`) | Jackalope city, 2026-12-29 |
| Comparing each planned line with the original surface first (`tools/city-rules/track_ends.py`): where a city already stands, most drawn links exist | Building all lines of the plan: 9 of the Half-built city's 14 links doubled an original road | Half-built city and Redland, 2026-12-29 |
| Leading an open track end to the nearest original road over the gentlest ground, clear of our own lines (`lead` in `track_ends.py`) | Leaving tracks that begin and end in open country, or leading one back along itself | Redland, 2026-12-29 |
| Taking a ground texture from a file that really holds it (`holder` in `pe_yard_ground.py`); purple in a picture means the texture is missing | The file named by the first face: some original ground gets its texture from a parent file | Jackalope city, 2026-12-29 |
| When a new neighbour squeezes the plot of a service, the neighbour goes (`gives_way` in `pe_neighbourhood_plan.py`) | Taking the service away: a school, two clothes shops and a restaurant were lost after they had stood well | Jackalope city, 2026-12-29 |
| Building part of a large region earlier as a region of its own (`tools/city-rules/split_region.py`, "parts" in `config/region_plans.json`) | Starting all of Redland, which reaches over the whole map | Redland south, 2026-12-29 |
| Letting a hilly city have retaining walls up to 2.2 and a low one before wide buildings (`"wall_height"` in the city's settings) | One limit of 1.0 for all: 40 of 41 services were refused in Half-built city, and the houses round them | Half-built city, design, 2026-12-30 |
| Counting why places are refused, block by block, before changing a limit | Loosening limits by guess: the front step brought three more houses, the walls and the open blocks brought the rest | Half-built city, design, 2026-12-30 |
| Asking for services once each and checking what stands beside them; the original had an arena next to the planned stadium | Four clothes shops of which the game has one copyable building, 57 wide | Half-built city, design, 2026-12-30 |
| Giving every block between streets houses (`"original_blocks"`, `"fill_blocks"`) | Only the blocks named on paper: Basin town had 103 plots and empty blocks between its new streets, then 194 | Basin town, design, 2026-12-30 |
| Looking at what stands on a planned house's place before counting it as missing (`taken` in `pe_map_things.py`) | Trusting the paper plan: 133 of 968 houses were planned on top of original buildings | Whole map, 2026-12-30 |
| Working out the whole design in `analysis/` before asking for approval (`pe_design.py`): seconds to minutes a region, and every object can be looked at in the viewer | Showing only lines and house outlines from paper | Kept regions, 2026-12-30 |
| Running at most two regions side by side | Three at once: every step took two to three times as long | Kept regions, 2026-12-30 |
| Checking the road network town by town (`networks` in `pe_sea_border.py`) | Taking the lines on the map for connected: Vice City had no road to the rest, a bridge of 240 was missing | Whole map, 2026-12-30 |
| Opening the very file that goes to the owner before naming it | Judging it by smaller test pictures: the large one lacked the whole south, because the viewer kept only 700 map images | Finished map, 2026-12-30 |
| Tinting the two colours of a DXT1 block: 1,300 map images marked in seconds, nothing gets blurred | Reading a block's look from one of its two colours: flat ground is often stored as a mix of black and white | Pause map, 2026-12-30 |
| Drawing the pause map from the models, the water file and the traffic lines, and taking only the colours of open land from the drawn map (`pe_atlas_map.py`) | Recolouring the drawn map: about a fifth of the game's road surface is not on it, and its soft edges leave brown and white specks in every new colour | Pause map, 2027-01-01 |
| Looking at the whole picture after the numbers were right: a mountain painted as a house, a tunnel that had vanished and a corner without land showed at once | Trusting 1.2% and 0% of faulty roads: they measure only what the reader can open | Pause map, 2027-01-01 |
| Looking at the pause map in the game at every zoom: the map lies there three times (`radar.img`, `ProperRadarSA.txd`, `map` in `models/fronten2.txd`) | Changing `radar.img` alone: from afar and in the overview the old map stayed, with an island the game doesn't have | Pause map, 2027-01-01 |
| Leaving out what stands above 850: rooms the game hides in the sky, 734 objects | Taking the topmost surface everywhere: a bar's floors lay as green squares in the bay of Vice City | Pause map, 2027-01-01 |
| Starting the game again only when `tasklist` shows no `gta_sa.exe`; closing its crash window with Exit. | Killing the process while the crash window is open: it stays, and every further start crashes in `isAlreadyRunning` | Pause map, 2027-01-01 |
| Storing every map image in all its sizes, down to one pixel, each drawn for its size with wider highways, and letting the game blend between them | One size only: zoomed out, the game skips most of the pixels, and the map flickers and breaks up | Pause map, 2027-01-01 |
| Changing the program's code from a small CLEO script after the start, and looking at the bytes in the running game first | Changing `gta_sa.exe`: the limit adjuster and other plugins rewrite the same places at the start | Pause map, 2027-01-01 |
| Trying new code in the memory of the running game before it goes into the script: a fault shows in seconds | Installing and starting again for each trial: 2 minutes each | Pause map, 2027-01-01 |
| Blending between sizes only while the map images are drawn (`additions` in `pe_map_install.py`), and leaving the open sea without images | Blending for the whole menu: some icons turned into black squares, and black bars ran through the sea | Pause map, 2027-01-01 |
| Reading from the game's memory which menu page is open before pressing keys or turning the wheel | Sending keys blindly: once the display page was open, and the wheel turned the owner's brightness down | Pause map, 2027-01-01 |
| Keeping the picture of a menu on which its text is complete | The largest file of several: it was the world behind the menu | Pause map, 2027-01-01 |
| Letting a reader stop when a file is missing, and putting the whole path into the key of a cache | Swallowing every error and keying by file name: after the game moved to `root/`, the list of our models still named the old folder, and 1,748 tiles were drawn without our ground. With `game/` empty the original's models were silently left out as well | Map run, 2027-01-01 |
| Asking first whether a road stands where a half-built one ends (`tools/city-rules/half_built.py`) | Closing every gap of the list: most gaps in Half-built city were no gaps | Half-built city, 2026-12-30 |
| Laying a track that runs over the original's own land onto it, cut from the triangles below it (`pe_draped_tracks.py`) | Giving it its own heights: half of each track lay up to 9 below the surface, and dozens of originals would have had to change | Half-built city, 2026-12-30 |
| Names of textures with at most 31 letters | Longer names: they are cut off in the file and draw blank, seen in the game | Half-built city, 2026-12-30 |
| Putting mended and trimmed copies of originals into one release, and changing a list that an earlier release copied in that copy (`replaced` in `pe_original_trim.py`) | Replacing the original list a second time: it is loaded no longer, and the release stops | Half-built city, 2026-12-30 |
| Keeping a tree as far from streets and roofs as its crown reaches (`green` in `pe_neighbourhood_plan.py`) | A fixed 3 units round the trunk: crowns 40 wide hid streets and houses | Half-built city, 2026-12-30 |
| Looking at what the original already has before planning a special place: a fenced level field with terminals and a tower lacked only its runway | Copying a whole airport of 62 hectares on to it | Half-built city, 2026-12-30 |
| Setting the kind of the zones that stand (`pe_zones.py`, one small CLEO script) | Adding zones of our own: names were there already, and a new zone could spoil saved games | Half-built city, 2026-12-30, not seen in the game yet |
| Counting why house places are refused: on steep ground it is the shape of the ground (7 of 10), not the number of buildings to choose from | Widening the limit for the ground: 1.6 to 2.2 brought 11 more places at first, and none in the end | Half-built city, 2026-12-30 |
| Adding a region to `built_regions` in `config/region_plans.json` before its install run draws the maps | Installing first: every building that stood stayed pink in the pause menu, and the maps had to be drawn again. To repair it afterwards: `plan_proposal.py`, `gap_survey.py`, `pe_map_things.py`, `pe_latest_map.py`, `pe_map_install.py install`, in this order, about 3 minutes | Half-built city, 2026-12-30 |
| Drawing and measuring the "missing" pieces of a finished town before planning a release for them (`pe_look.picture`, `pe_mend_ground.look`) | Trusting the list of gaps: of two streets and two holes in Argal town only one crack was real | Argal town, 2026-12-30 |
| Measuring the original at both ends of every planned highway piece and half-built street before building it (heights across the road, not only along it) | Building the plan's lines: of eleven pieces in Anywhere City one bridge and one short street were needed. A highway that "stopped short" met the shore road level already, and an airport without a runway had one, on ground that counts as a building | Anywhere City, 2026-12-30 |
| Ending a raised road where the original road is level along its length, and a short street on the pavement of the streets it joins | Ending on a road that climbs 16 to 25%, or in the middle of its lanes: ledges of .4 to 1.4 | Anywhere City, 2026-12-30 |
| Holding both ends of a short piece (`leads` in `pe_road_cut.py`, names ending in " a" and " b") | The second end was dropped without a word | Anywhere City, 2026-12-30 |
| `pe_paths.py dry-run` before an install (20 s): it finds road ends the traffic can't use | Finding it out in the middle of the install: corners are rounded to 1/128, so very short links ended 4 mm past their own faces | Anywhere City, 2026-12-30 |
| A finished city goes into `config/region_status.json`; `pe_region_map.py` writes `docs/state/regions.md` from it | Adding the row to `docs/state/regions.md` by hand: the next run drops it | Anywhere City, 2026-12-30 |
| Looking in the game under highway decks beside our parks | Trusting "places without ground: 0": a deck overhead counts as ground, so a hole of 1,400 m2 below one passed every check | Anywhere City, 2026-12-30 |
| Houses on finished ground, the original's or ours, as thin plates on top of it (`over` in `pe_yard_ground.py`): the ground stays, so no tile has to be made again | Shaping only the ground of the region being built: whole blocks and all original country roads stayed empty | South, 2026-12-30 |
| Asking the model survey what an "other" model is before calling a place groundless | Trusting the kinds of `World` alone: deserts whose sand is "other" had 12 places for stops instead of 80 | South, 2026-12-30 |
| A search that asks for the same ground as the step that builds: highest place no more than a step above the front (`on_top` in `pe_old_roadside.py`) | A looser rule in the search: 3 of 11 stops stayed empty and 4 had no fuel station, by 2 to 20 cm | South, 2026-12-30 |
| Leading a track round a slope by itself (`way_round` in `pe_draped_tracks.py`): 5 of 6 steep tracks saved | Laying it along the map's line and dropping it when too steep | South, 2026-12-30 |
| Comparing a part's roads with the whole region's settings and the approved layout before building | Trusting the split: 11 tracks between y 2600 and 4200 had been left behind | South, 2026-12-30 |
| Sampling the ground across a "missing" piece of highway first: it stood 25 to 35 beside the plan's line | Building a deck where the plan's line has nothing below it | South, 2026-12-30 |
| Telling land by its measured shape (wide, nearly all faces up: `meadow` in `pe_old_roadside.py`) | Trusting the label "plant" or "vegetation": about 2,500 meadows such as `argls_grass386` carry it, so blocks on them counted as full | South, 2026-12-30 |
| Adding a region to `built_regions` first and then trying the traffic (`pe_paths.py dry-run`) | The dry run before that: it leaves the new region out, so a road without a link stopped the install halfway | South, 2026-12-31 |
| Asking how high the ground lies before a missing piece is dug: below 1 it needs a bridge (`dry` in `half_built.py`) | A highway piece on a river bed, 6 under water, beside our own bridge of the same highway | South, 2026-12-31 |
| Correcting an installed region with `pe_patch.py`: only the parts that differ go in | Rolling back three layers and installing all of them again for one piece of road (an hour) | South, 2026-12-31, now the owner's rule |
| A name of its own for every step of `build_region.py` | Two steps called "map data": had the second failed, a restart would have passed over it | South, 2026-12-31 |
| Switching off the original's traffic lines where it never had a road, once our land and highways are there (`pe_ghost_traffic.py`, then `pe_paths.py install`) | Leaving them: cars drove half on our highways and half through the grass beside them, 9 to 25 off | South, found by the owner 2026-12-31 |
| Opening the end of a two-lane bridge to the full width where it meets a dual carriageway: a "twin" line with `half_from` 5 and `half_to` the old road's half width, in a bend of 200 | A narrow bridge into the middle of a 39 wide road: both outer lanes ended at an open edge over the river | South, seen in game 2026-12-31 |
| A part of a plan counts as built on the maps (`beyond` in `pe_map_things.py`, `parts` in `pe_latest_map.py`) | Only whole plans: finished blocks of the south stayed pink | South, 2026-12-31 |
| Counting an end of our own new road as something to join when a half-built road is judged (`end_of_ours` in `half_built.py`), up to 40 away because the bends move ends | Asking only for original roads: OR-GCHBX and OR-9ZDRJ of the approved layout were called "ends in the open" and left out, and a new road of 240 led to nothing | Basin town, 2026-12-31 |
| Leaving out what lies in a region the owner removed in every step that reads the whole plan (`kept` in `half_built.py`) | Taking all of plan 07 for Basin town: seven pieces of road in the North-east port, one failed the highway check | Basin town, 2026-12-31 |
| Sampling the original's surface across the whole width beside a new highway curve before choosing it | The curve that looks best on paper: it ran into a rock 26 high at its edge | Basin town, 2026-12-31 |
| Skipping a planned block that lies inside a block of our own streets (`covered` in `pe_original_blocks.py`) | Handing out 15 blocks twice: houses stood in each other, and the city check failed | Basin town, 2026-12-31 |
| Measuring the original's surface at every end of a new road or track (2 before to 10 after the end) and holding the end there (`leads`) | Trusting "meets nothing" as a known false alarm for dirt tracks: two ends stood 0.8 and 1.0 off the original track | Basin town, 2026-12-31 |
| Asking whether each planned connecting piece of a highway was really built (`dropped` in `loose_ends.py`), and leaving out the settings of the plan a part was taken from | Taking the copy of a highway in the larger plan for its neighbour: `hw48` ended in the grass, 14 before the street, and all checks passed | Basin town, 2026-12-31 |
| Raising a street to the ground where it runs along the border of an original piece | Lowering the original piece (`settle`): the tool holds only corners shared with other originals, so it came away from our own ground and left a gap with sky (NR49). `still in the road: 0` says nothing about gaps | Basin town, 2026-12-31 |
| Comparing only what belongs to the part with the plan (`only` in `nothing_lost.py`), and one highway of ours with both drawn carriageways (`TWIN`) | The whole plan for a part of it: 156 "lost" roads, two of them real | Basin town, 2026-12-31 |
| Trying the traffic of a region before it is installed: `pe_paths.py dry-run <region>` | `dry-run` without the name: it counts installed regions only, also when the region is in `built_regions` | Basin town, 2026-12-31 |
| `build_region.py <region> install --until "Real-map"`, looking in the game, and only then the map data | The whole install in one command: 25 minutes of map data come before the first look, and again after a correction | Basin town, 2026-12-31 |
| Looking at the finished map picture of a new town before saying it is up to date; a part made of map regions counts as built too (`within` in `pe_map_things.py`) | Trusting the steps, which all passed: the maps knew only parts cut at a line, and half of the town stayed pink. Correcting it took 2 minutes: `pe_map_things.py`, `gap_survey.py`, `pe_latest_map.py`, `pe_map_install.py install`, not the long map run | Basin town, 2026-12-31 |
| Independent checks side by side in one command | Long single commands | Whole project |
| Showing a drawn picture of a new screen layout first, and keeping a `restore` for each change to the look of the game | Changing several parts of the display at once: the owner kept only the map and took the rest back | Screen display, 2026-12-31 |
| Waiting for "world ready" before pressing a key in a test, and taking only pictures while the owner plays | Pressing the key while the game was still loading: the picture proved nothing. Keys sent while the owner is at the keyboard mix with theirs | Screen display, 2026-12-31 |
| Looking in game | Drawing textured city views with `pe_preview.py` in several processes: no picture after five minutes, and it slowed everything else | Region 1, 2026-12-27 |
| Waiting for an install to end before the next step | Watching for text in its log | North, 2026-12-26 |
| Undoing a release, comparing every file, then installing again | Assuming that undo works | Map picture and pilot |

## Terrain and water

From building the ground of the whole map, 2026-12-25 to 27. How to use the tools: [terrain-toolkit.md](guides/terrain-toolkit.md).

What the water taught:
- **The pause map shows blue where the game has no water.** Before this, the sea along the whole east coast and several rivers had no surface at all. `tools/pe_sea_floor.py report` measures it.
- **The engine stores each water corner once and holds 15,200.** Water can lie unseen under solid land, so pieces may be large there; `water-tidy` uses this.
- **On low beaches the water must run on until the ground rises out of it.** Stopping at the map's shoreline leaves square steps.
- **Some original objects sit 1,000 units below ground.** Ignore anything under -110 when looking for a bottom.

What the north taught:
- **The engine's water list holds 9,999 entries.** A rectangle costs one entry for every 500-unit block it shares, plus an end mark. Above the limit the game draws grey spikes in the sky or a black screen. The check rule "water list has room" warns; `tools/pe_water_release.py water-tidy` repacks all added water. Keep `water-tidy` the newest release: after adding water, roll it back, install, and run it again.
- **Models without a texture file never draw but still collide.** 53 dictionaries of the Anneland maps have names too long for an archive. `tools/pe_missing_textures.py` draws copies; stand-ins are in `config/missing_textures.json`. Install it before the gap sets, or fills flicker through the airport paving.
- **The survey counts floors classed as buildings as missing,** and saved plans as finished even when they are not installed.
- **192 original models cannot be opened by our reader but do draw in game** (`game_grap`, `game_cye`). Seen in game: the ground there is solid.
- **A scan for bare ground must count steep and downward faces,** or cliffs look like holes. `tools/pe_ground_scan.py scan` does it.
- **Use the neighbour's own texture file beside old cliffs** (`config/recipes/cliff-shore.json`). Pale rock beside dark cliffs looks like broken shards.
- **A camera below the ground sees through it.** Check the height with `tools/pe_ground_scan.py at x,y` before calling something a hole.
- **Never start an install or packaging step until the previous one has ended.** Wait on the process, not on text in a log.
- **`firm` cities** keep a fixed height that roads must join; use it for runways.

What the south taught:
- **Border finder:** blended ground is stored several times over. Count each triangle once, or borders with it are missed and slits appear.
- **Finish with a border pass.** Collect the blocks that still have gaps and build them as one last small region (`south-seams`).
- **Counting gaps:** include the older flat ground the project generated before the pilot, or it shows up as false gaps.
- **Small islands need `bold`,** or the shore rule flattens their hills. Measure positions from the map colours, not from a scaled picture.
- **Compare planned heights with the approved concept before installing.**
- **Roads set the heights.** Measure how high the mapped roads can climb before choosing town and peak heights.

What the pilot taught:
- **Ground plans rebuild byte for byte,** so the cut is made in the plan and only touched tiles are replaced.
- **Two mapped points closer than 7 units are one junction.** Kept apart, their surfaces overlap and the cut fails.
- **Los Santos ends in a wall about 2 high** behind its promenade. Roads cross it on a ramp laid over the original models.
- **Textures differ in direction.** `tar_1line256hv` runs sideways and `dirttracksgrass256` shows the full width. See `TURNED` and `FULL` in `pe_road_mesh.py`.
- **The pilot's map lines are kept** in `analysis/regions/<area>/lines.json`, because the viewer renames lines once they are built.
- **Upright kerb faces are in the collision** and must be left out when comparing it with the drawn surface.

**What cost time:**

- **Roll back before replanning.** The region's own installed ground counts as finished otherwise. The planner refuses, but packaging tools don't.
- **The survey counts saved plans as finished.** Before a full replan of a region, move its `plan.pickle` away and rerun `pe_world_survey.py`.
- **Install each stage before planning the next.** A plan joins only to ground that is installed. Plans made ahead overlap each other instead of meeting.
- **Original sea bed (`seabed_...`) lies 30 to 80 below mapped land.** It must be ignored under land, or it leaves pools and holes.
- **Original cliffs and walls continue underground.** Joining their feet drags land below the sea, so planning cuts them at 1.5 above the water.
- **Roads drawn over rivers hide the water** and can split a river or remove a narrow one. Check the list of separate waters, then add `channels`.
- **Textures:** names with blend, trans, mix or edge make stripes when repeated. Textures with few smaller versions turn black in the distance. The dictionary `argalcode` holds the ground textures in use.
- **Wait for the world before the screenshot tour.** The log says "world init" while the screen is still black or in the menu. Take one `look` first.
- **Yellow-green river water in morning shots is the sun's reflection,** not a missing surface. Check `data/water.dat` before adding water.
- **Bridge decks are not ground edges.** The tools detect raised pieces; land runs under them.
- **Planned water in `config/regions.json` counts as existing** even before it is installed. Delete the region's `water` list before planning its water again.
- **Python scripts in Git Bash** need relative or `C:/` paths, not `/c/...`.
- **`analysis/project_eagle_world.sqlite`** indexes only the original game, never what was built since.

## Moving the project (2027-01-01)

- **Try a fresh clone, not only the project folder.** It showed that tests reached the real game through `PE_GAME`, that receipts named the game by its place, and that the first package was missing in the store.
- **Run a tool several times before blaming the surroundings.** A clone gave 5 differing parts and the project 3; two more runs showed that the tool itself varies (WM8).
- **A page made by a tool must be made once after moving it.** `state.py` built its path in pieces and wrote to the old place, though all links looked right.
- **The MSYS2 Python can mix `\` and `/` in paths.** Replace them before comparing names.
