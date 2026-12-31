# The surveys

Two surveys measured the original game: its buildings and places (`tools/city-survey/`) and its roads and rails (`tools/road-survey/`). What they found is in [FINDINGS.md](../FINDINGS.md). They only read; both need the original in `game/` (`tools/pe_original.py fill`). Results are in `data/`, which comes with the work pack.

## Roads and rails

The rules drawn from it are the skill `world-connectivity` (`.claude/skills/`); each is marked as measured or inferred. Tested on 50 unseen places: 86% of its predictions were right in the last round. It is good at road type, surface, width and kerbs, weak at the back edge of pavements and the exact slope of a bank, and has thin evidence for bridges, rail and tracks.

```powershell
& $python -B tools/road-survey/check.py    # checks data and skill, about 30 seconds
```

## Buildings and places

### See it

A catalogue of what the finished cities are made of, and of every block on the pause map. The counts of what is still to fill are from 2026-12-27, before the towns were built.

Open `data/city-survey/index.html` in a browser. It holds game art, so it stays on this computer and out of Git. The map background uses the picture tiles in `data/road-network/viewer/tiles`, which the map viewer makes.

### Run

Run in this order. Each step uses the ones before it.

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/city-survey/models.py       # measure every model; keeps those already measured
& $python -B tools/city-survey/sort_models.py  # sort into types; corrections are in config/city_survey.json
& $python -B tools/city-survey/blocks.py       # blocks and drawn buildings from the pause map; keeps its shapes
& $python -B tools/city-survey/places.py       # fronts, sets, contents of each block
& $python -B tools/city-survey/draw.py         # draw buildings from their front; only new or changed ones
& $python -B tools/city-survey/grade.py        # state and type of each block, fitting buildings, recipes, totals
& $python -B tools/city-survey/plan.py         # what each place needs, and a building for every gap
& $python -B tools/city-survey/page.py         # the review page
```

- Each step takes about a minute or less. The first `blocks.py` run takes up to five.
- Run them one at a time and let each finish: several rewrite `blocks.json`, so overlapping runs undo each other. Do not run them during a game install. They start fewer processes when memory is low (`workers()` in `city.py`).
- After roads change, rerun from `blocks.py`. After changing how shapes are read, or when the pause map is corrected or restored, raise `VERSION` in `blocks.py`. Version 2 uses the corrected map installed on 2026-12-27.
- Names and boxes of unfinished cities are in `config/city_survey.json` under `fill_areas`.

### Files in data/city-survey

| File | Holds |
|---|---|
| `models.json`, `models/` | Each model: type, use, size, front side, textures, cities it is used in, and its picture |
| `<city>/places.json` | Each placed object: position, block, district, and the building it belongs to |
| `<city>/sets.json` | Each building with its signs, roof parts and lights, as offsets from the building |
| `blocks.json` | Each block: shape, streets, drawn buildings, contents, state, type, ground level, fitting buildings |
| `sites.json` | Drawn buildings missing on open land |
| `fill.json` | Totals to fill, by place |
| `plan.json` | District shares and essential buildings of finished cities, needs of each place, suggested buildings and objects |
| `recipes.json` | What each district type is made of, over all finished cities |

### Block states

| State | Meaning |
|---|---|
| empty | The map draws buildings, and none stand there |
| blank | A paved city block with nothing drawn and nothing standing |
| partly built | Some of the drawn buildings stand |
| built | Most of the drawn buildings stand |
| finished, unlike the map | Original development that does not match the drawing; leave it |
| no buildings drawn, nothing to build | Parks, fields, verges and open land |

### How the plan is made

- **Essential buildings** are recognised from a hand-checked list (`services` in `config/city_survey.json`), telling model names, and the original game's entrance markers. Pieces closer than 160 units count as one.
- **Counts are low.** Most buildings have no telling name, and entrance markers exist only in Los Santos, San Fierro and Las Venturas. The low rate counts all cities, the high one only those where the building was found.
- **What a place needs** is the middle of the two rates times its area, but at least the smallest number for its size (`LEAST` in `plan.py`, our own choice). Stadiums, town halls, stations and the like go by city, not by area. Places in `joined` belong to a finished city and follow the rate only.
- **Suggested building:** right size first, then the right use for the block, a door or window, a sensible height, the look of the nearest finished cities, and few repeats. Models in `not_for_filling` are never suggested.
- **Blocks with nothing drawn** get a number of buildings and a mix from finished blocks of the same type. Their positions are not planned yet.
- **Objects for a block** are the commonest loose objects on finished blocks of its type, as an average count.

### What to know

- **Look at each building before using it.** Types come from names, textures and shape. In a sample of 120 closed buildings outside Los Santos, about 15 were something else, mostly bridges, signs, canopies and tanks. Los Santos was checked by eye.
- **`gap`** is near 0 for a building closed on all sides. Only those under 0.15 are offered for drawn shapes; the others have an open or shared side.
- **`unfinished model`** means most of its textures do not exist, so it would look blank in the game.
- **Front side:** "sure" means doors or windows and the nearest street agree. "Unsure" ones need a look before use.
- **Detail layers** (fire escapes, fences and plants for a whole block in one model) only fit the block they were made for.
- **District type of an empty block is a rough guess** from the map. Homes are recognised best; downtown and shops look alike.
- **Fit compares length, width and how full the outline is,** not height or style.
- **Block numbers come from the position,** so they stay the same unless the block's shape changes.
