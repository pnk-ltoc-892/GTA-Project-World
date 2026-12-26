# Session handover

Written 2026-12-26 for a new session with no memory of the earlier ones. Read [direction.md](direction.md) (the owner's rules) first, then this. Details per region are in [context.md](context.md); open small issues are in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

## Where things stand

- **Goal:** build the playable world to match the pause-menu map, connected end to end, by reusing what the game already has.
- **Step 1 of 3 (terrain and water) is in progress.** Step 2 is rail, roads and other connections. Step 3 is buildings, trees, lights and objects.
- **Map:** 302.0 km² of mapped land, 218.7 finished (72%), 83.3 missing.
- **Approved by the owner:** Argal river gap, bay peninsula, basin town, inner gaps, north-east hills. Nothing is waiting for review. The tracker is `config/region_status.json`.
- **Left to build:** south (35.3 km²), north-west (39.8 km²), one 1.0 km² gap at x 12190 to 14000, y -7500 to -6060, and about 700 specks (4.1 km² together).
- **Installed in the working copy, oldest first:** Argal terrain, Argal water, bay terrain, bay water, inner-gaps terrain, inner-gaps water, north-east terrain, north-east water. Only the newest can be undone, so undo in reverse order. The baseline has 5,767 files, all verified.
- **Branch:** `phase/9-urban-generation`.

## Suggested next task: plan the south

The south was suggested to the owner as the next region because its edges are lower than the north-west's; the owner has not confirmed it yet. Nothing has been planned or built. Propose the layout, split into stages, and wait for a clear yes.

What is known:
- **Extent:** x 2940 to 10190, y -8560 to -190. Map picture: `analysis/pause_map/south.png` (x 2500 to 11000, y -9000 to 500, 1.95 units per pixel). Survey picture: `analysis/region_boundaries/world.png`; yellow is next to finished land, purple is far from it.
- **Finished edges to grow from:** north-east side (x 7400 to 10000, y -300 to -2000), east side along the river (x 9100 to 9600, y -2300 to -6500), and a short one in the north-west (x 2900 to 3700, y -950 to -1500). Edge heights are mostly 1 to 25. The south and west are open sea.
- **What the map shows** (read by eye, coordinates approximate): olive grassland nearly everywhere; brown dry land in the north centre (x 6500 to 9000, y -400 to -2000) and in patches further south; a lake near 5600, -2800; rivers from the north and west joining in the middle; a large airport near 7000, -2700; a large city near 8400, -3200; a second city on the west coast near 3900, -4500; a third town near 5600, -6600; swamp in the south-east near 9000, -6300; beaches down to a narrow southern tip near 8000, -8500; small islands near 9400, -7400.
- **The survey finds no ground under the cities and airport drawn there** (not checked in game). For now they need level, gently graded sites. The owner's rule is that every mapped road and rail route is reserved.
- **A reasonable order:** the north-east part first, then the centre with the airport and city, then the west coast, then the southern tip and swamp.
- **Ask the owner** how the land should feel. For the north-east they gave a colour reading: light green is raised hills, brown is off-road ground, grey is rock and mountain, yellow is beach, and water should flow smoothly past the land. The south uses olive and brown as base colours, so that reading may not carry over.

Two things to solve before building:
1. **Model numbers are running out.** The range used so far ends at 35822 and only 35394 to 35822 (429) is free. The north-east used 718 for 14.6 km², so the south needs about 1,700 at the same tile size. The largest free ranges below 65,536 are 46396 to 48011 (1,616), 18631 to 19999 (1,369), 11682 to 12799 (1,118), 64922 to 65535 (614), 40070 to 40669 (600) and 49423 to 49999 (577). Above that there are thousands, but the collision writer stores only 16 bits, so they are untested. `model_ids` in `config/regions.json` takes one range per region; give each stage its own, or extend `pe_region_release.py` to take several. Larger tiles (`tile` in the recipe, now 250) also save numbers. None of the new ranges has been tested in game, so try a small batch first.
2. **`pe_hill_region.py` was written for the north-east.** It holds the general method, but a flatter, drier region needs its own recipe. `config/recipes/farm-lowland.json` (bay) and `river-hills.json` (north-east) are the two to start from.

## How a region is built

Run from the project root. Set `$python = 'C:\msys64\ucrt64\bin\python.exe'` and use `-B`. The north-east is the best example. Plan in stages of about 5 to 15 km².

1. **Look:** `tools/pe_pause_map_image.py` for map pictures, `tools/pe_world_survey.py` for what is missing (about 35 seconds).
2. **Settings:** add the region to `config/regions.json` and a recipe in `config/recipes/`. Add it to `config/region_status.json` as "proposed" and run `tools/pe_region_map.py`.
3. **Plan land:** `tools/pe_hill_region.py <region>` (5 minutes for 14.6 km²; `--same-survey` about 3). Look at `analysis/regions/<region>/preview.png` beside the map.
4. **Plan water:** `tools/pe_water_plan.py <region>`. It can run at the same time as step 3. It writes the pieces into `config/regions.json`.
5. **Package and check:** `tools/pe_region_release.py <region>`, then `tools/pe_region_check.py <region>`.
6. **Find holes:** `tools/pe_region_holes.py <region> x,y,size ...` draws them in red and lists separate waters, which shows broken rivers.
7. **Install:** close the game, then `tools/pe_region_install.py install <region>` (terrain, then water, each verified). Undo with `rollback`.
8. **See it in game once:** see below. Fix what matters in one go; put small things in the issues file.
9. **Finish:** update the tracker, `config/fly_checkpoints.json` (then `tools/pe_fly_mod.py install`), `context.md`, `KNOWN_ISSUES.md` and this file. Rerun the survey and the tests.

Settings in `config/regions.json` for a hill region:

| Key | Meaning |
|---|---|
| `box`, `cells_of` | Area, and a point inside the missing land to fill |
| `leave` | Boxes to leave out, for a later stage. Leaves a cut edge until that stage is built |
| `also` | Boxes the survey counts as finished but that have empty pockets to fill |
| `level`, `pads` | Boxes where grey means paving, not rock; and boxes to flatten, with a height |
| `channels` | Water hidden under roads on the map: x0, y0, x1, y1, half width |
| `donors` | Finished ground whose small shapes are borrowed |
| `water_area` | Boxes and seed points for the water plan |

## Looking in game

- `tools/pe_game_tour.py launch --wait 45` prints the process id. Usually it goes straight into the world after 40 to 70 seconds; close the notice with `keys <pid> space`. If it says "still loading", the intro is playing: run `begin <pid>` to start a new game.
- `tools/pe_region_views.py <pid> <region> places.json` takes aimed screenshots and makes one sheet in `analysis/regions/tour/<region>/_sheet.png`. It sends real key presses, so the game must stay in front.
- `tools/pe_game_tour.py close <pid>`. Close only a game you started.
- By hand: O starts the flying carpet and J goes through the checkpoints.
- A crash report in `std.data.dll` when the game closes is normal and was there before this work.
- The camera has a warm haze in the morning, so colours in screenshots look browner than they are.

## Lessons that cost time

- **Roll back before replanning.** The region's own installed ground counts as finished otherwise. The planner refuses, but packaging tools don't.
- **The survey counts saved plans as finished.** Before a full replan of a region, move its `plan.pickle` away and rerun `pe_world_survey.py`.
- **Original sea bed (`seabed_...`) lies 30 to 80 below mapped land.** It must be ignored under land, or it leaves pools and holes.
- **Original cliffs and walls continue underground.** Joining their feet drags land below the sea, so planning cuts them at 1.5 above the water.
- **Roads drawn over rivers hide the water** and can split a river or remove a narrow one. Check the list of separate waters, then add `channels`.
- **Textures:** names with blend, trans, mix or edge make stripes when repeated. Textures with few smaller versions turn black in the distance. The dictionary `argalcode` holds the ground textures in use.
- **Bridge decks are not ground edges.** The tools detect raised pieces; land runs under them.
- **Planned water in `config/regions.json` counts as existing** even before it is installed. Delete the region's `water` list before planning its water again.
- **Python scripts in Git Bash** need relative or `C:/` paths, not `/c/...`.
- **`analysis/project_eagle_world.sqlite`** indexes only the original game, never what was built since.

## Working with the owner

- Get a clear yes for each region or stage before building. Propose with a marked map picture and plain words.
- When asking for approval, put one plain question at the end.
- Commit and push only when asked. The owner is the sole author: no co-author line and no AI attribution in commits or pull requests. Force-push only with approval.
- Never change `game/`. Never commit anything from `game/` or `analysis/`. Bullworth stays unconnected by road.
- Don't rebuild for small issues beside existing development. Terrain we build ourselves must be essentially complete.
- Keep commands short: run independent slow steps at the same time.
- Keep the project and the owner's details out of requests to outside services.

## Not decided yet

- Which licence the README should name.
- Whether the public GitHub repository should be private.
