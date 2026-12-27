# City survey

A catalogue of what the finished cities are made of, and a map of every block still to fill. Covers the whole map. Los Santos and Central city were done first; the rest followed on 2026-12-27.

It reads the original game's index and the pause map. It never writes to the game.

## Findings and status, 2026-12-27

The whole map is covered. Nothing is installed in the game, and the survey is not committed to Git.

- **Coverage:** the blocks come from x -5000 to 18600 and y -12000 to 15200. The map draws no buildings outside that box (checked). The catalogue reads every full-detail outdoor object of the original game: 114,992 objects in 24 areas. Interiors and distant versions are left out.
- **Catalogue:** 34,386 models, 4,334 of them buildings. 197 models could not be read; they are placed 288 times and are missing from it.
- **Still to fill:** 624 blocks with drawn buildings, 313 blocks with nothing drawn, 23 partly built, and 220 groups of buildings on open land. That is 2,693 drawn buildings, of which 2,630 have a suggested building.
- **Left out on purpose:** about 1,700 unbuilt shapes drawn on open land, nearly all outside the named unfinished cities and on the original game's own ground, where the game was built differently from the drawing. They are in `loose.json`. Also 79 finished blocks that look unlike the map.
- **What a finished city is made of,** by built land over ten cities: downtown 29%, homes 23%, mixed 16%, shops 13%, industrial 9%, apartments 6%, public 5%.

| Place | Empty, buildings drawn | Empty, nothing drawn | Partly built | Groups on open land | Buildings to place | Hectares | Essential buildings needed |
|---|---|---|---|---|---|---|---|
| Central city | 149 | 5 | 3 | 21 | 656 | 242 | 80 |
| West city | 65 | 3 | 0 | 10 | 144 | 100 | 40 |
| Half-built city (south-east) | 98 | 1 | 5 | 17 | 733 | 100 | 52 |
| Left city (south) | 98 | 68 | 0 | 5 | 281 | 97 | 37 |
| Jackalope city | 14 | 63 | 1 | 8 | 51 | 80 | 41 |
| Right city and suburb (south) | 0 | 100 | 0 | 2 | 4 | 68 | 31 |
| Argal town | 27 | 2 | 0 | 4 | 73 | 44 | 20 |
| Vice City | 15 | 3 | 0 | 6 | 69 | 39 | - |
| Los Santos extension | 34 | 5 | 0 | 2 | 101 | 22 | 5 |
| Vice City north-west gap | 18 | 0 | 0 | 7 | 76 | 21 | 4 |
| Redland 07 | 12 | 1 | 0 | 1 | 27 | 20 | - |
| Redland 06 | 12 | 5 | 0 | 1 | 25 | 18 | - |
| Basin town | 0 | 15 | 0 | 0 | 0 | 13 | 15 |
| Redland 03 | 17 | 8 | 0 | 17 | 69 | 12 | - |
| North-east port | 6 | 11 | 2 | 0 | 16 | 12 | 12 |
| Lake town | 12 | 1 | 0 | 1 | 24 | 11 | 4 |
| Highway town | 2 | 4 | 0 | 4 | 9 | 9 | 4 |
| High town | 1 | 4 | 0 | 3 | 8 | 9 | 4 |
| Redland 05 | 5 | 3 | 3 | 15 | 37 | 8 | - |
| Cheyenne/Frostwater | 7 | 0 | 0 | 3 | 18 | 8 | - |
| Redland 02 | 6 | 0 | 0 | 62 | 122 | 7 | - |
| Bullworth | 0 | 0 | 1 | 2 | 5 | 5 | - |
| East island towns | 10 | 0 | 0 | 4 | 46 | 5 | 4 |
| Carcer City | 3 | 0 | 0 | 2 | 7 | 4 | - |
| San Fierro | 1 | 0 | 3 | 0 | 7 | 4 | - |
| South-west town | 0 | 7 | 0 | 0 | 0 | 3 | 4 |
| SA countryside | 1 | 0 | 2 | 2 | 7 | 3 | - |
| Rose City | 2 | 0 | 0 | 0 | 3 | 2 | - |
| Los Santos | 1 | 0 | 1 | 0 | 10 | 2 | - |
| Liberty City | 0 | 0 | 1 | 0 | 2 | 2 | - |
| Upstate Liberty | 1 | 0 | 0 | 5 | 8 | 2 | - |
| Las Venturas | 1 | 0 | 0 | 0 | 1 | 2 | - |
| Redland 04 | 0 | 1 | 0 | 2 | 2 | 1 | - |
| Cape town | 4 | 0 | 0 | 2 | 18 | 1 | 4 |
| Cottonmouth | 0 | 0 | 1 | 4 | 13 | 1 | - |
| Tip town | 0 | 2 | 0 | 0 | 0 | 1 | 4 |
| Independence | 1 | 0 | 0 | 0 | 1 | 0 | - |
| Other land | 0 | 1 | 0 | 1 | 1 | 0 | - |
| Rose City countryside | 1 | 0 | 0 | 0 | 2 | 0 | - |
| Jackalope | 0 | 0 | 0 | 1 | 1 | 0 | - |
| Upstate east shore | 0 | 0 | 0 | 6 | 16 | 0 | 15 |

A dash means essential buildings were not worked out: that is only done for the named unfinished places.

### Not done yet

1. The owner's corrections to district types (button "Colour by district type" on the page).
2. A full layout for a first place: exact positions, directions and objects. The owner chose the Los Santos extension on 2026-12-27, as region 1 of [region-plan.md](region-plan.md). Its streets were built that day by the road pilot, so rerun from `blocks.py` first.
3. Positions on blocks with nothing drawn. Seven of these have no example buildings either.
4. A look by eye at each building before it is placed. Only samples were checked outside Los Santos.
5. Fire stations and fuel stations are under-counted in finished cities, because few have a telling name.

## See it

Open `data/city-survey/index.html` in a browser. It holds game art, so it stays on this computer and out of Git. The map background uses the picture tiles in `data/road-network/viewer/tiles`, which the map viewer makes.

## Run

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

## Files in data/city-survey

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

## Block states

| State | Meaning |
|---|---|
| empty | The map draws buildings, and none stand there |
| blank | A paved city block with nothing drawn and nothing standing |
| partly built | Some of the drawn buildings stand |
| built | Most of the drawn buildings stand |
| finished, unlike the map | Original development that does not match the drawing; leave it |
| no buildings drawn, nothing to build | Parks, fields, verges and open land |

## How the plan is made

- **Essential buildings** are recognised from a hand-checked list (`services` in `config/city_survey.json`), telling model names, and the original game's entrance markers. Pieces closer than 160 units count as one.
- **Counts are low.** Most buildings have no telling name, and entrance markers exist only in Los Santos, San Fierro and Las Venturas. The low rate counts all cities, the high one only those where the building was found.
- **What a place needs** is the middle of the two rates times its area, but at least the smallest number for its size (`LEAST` in `plan.py`, our own choice). Stadiums, town halls, stations and the like go by city, not by area. Places in `joined` belong to a finished city and follow the rate only.
- **Suggested building:** right size first, then the right use for the block, a door or window, a sensible height, the look of the nearest finished cities, and few repeats. Models in `not_for_filling` are never suggested.
- **Blocks with nothing drawn** get a number of buildings and a mix from finished blocks of the same type. Their positions are not planned yet.
- **Objects for a block** are the commonest loose objects on finished blocks of its type, as an average count.

## What to know

- **Look at each building before using it.** Types come from names, textures and shape. In a sample of 120 closed buildings outside Los Santos, about 15 were something else, mostly bridges, signs, canopies and tanks. Los Santos was checked by eye.
- **`gap`** is near 0 for a building closed on all sides. Only those under 0.15 are offered for drawn shapes; the others have an open or shared side.
- **`unfinished model`** means most of its textures do not exist, so it would look blank in the game.
- **Front side:** "sure" means doors or windows and the nearest street agree. "Unsure" ones need a look before use.
- **Detail layers** (fire escapes, fences and plants for a whole block in one model) only fit the block they were made for.
- **District type of an empty block is a rough guess** from the map. Homes are recognised best; downtown and shops look alike.
- **Fit compares length, width and how full the outline is,** not height or style.
- **Block numbers come from the position,** so they stay the same unless the block's shape changes.
