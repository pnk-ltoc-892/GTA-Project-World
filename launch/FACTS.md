# GTA Project: fact sheet

The single source for the images, posts, website and download. State of 1 January 2027, Version 1.1.
Each number names its source. What is not on this page is not claimed anywhere.

**Name:** GTA Project. **Made by:** PNK -- THE DEVELOPER. Both set by the owner on 1 January 2027.

## What it is

A fan-made map mod for Grand Theft Auto: San Andreas (PC) that fills in the unfinished land of an existing mod, **Project Eagle** by the Project Eagle Mod Team. I built the missing ground, water, roads and towns between its cities with my own Python tools, working with an AI coding agent.

**What it is not:** a new game, a map made from scratch, or an official part of Project Eagle. The cities Los Santos, San Fierro, Las Venturas, Liberty City, Vice City, Carcer City, Bullworth and others were already in Project Eagle.

## Timeline

From the Git history (104 commits on the main branch) and the project's notes.

| Date | What happened |
|---|---|
| 2 December 2026 | Tools to read the game's files, an index of the whole world, a list of its parts. First trials in the game: a strip of ground, a road, one building. The first trial crashed at the start, was taken back and then corrected |
| 13 December | One saved state of a first attempt at the whole map: nearly flat ground, about 3 km of road, one building |
| 14 to 24 December | No record in the project |
| 25 December | Audits, a new plan, and a new way of building ground, region by region |
| 26 and 27 December | Ground and water of the whole map finished. Surveys of all roads and cities of the base mod |
| 27 and 28 December | First complete region, the Los Santos extension. An early version of its city was refused and built again |
| 28 and 29 December | Vice City's island town, Southern towns, Right city |
| 29 and 30 December | Argal town, Left city, Jackalope city, Half-built city, Anywhere City. On 30 December nine northern regions were taken out of the plan to finish a smaller world |
| 31 December | The south, Basin town, loose road ends, empty blocks, airfields, 210 holes. A tour of 60 places without a crash. Approved as Version 1 |
| 1 January 2027 | Project cleaned up, new pause map, Version 1.1 |

## Key numbers

One game unit is counted as one metre.

### Safe to use

| Fact | Number | Source |
|---|---|---|
| Land on the whole map | 302 km² | `world.json` of the world survey; counted again on 1 January: 301.96 |
| The same count inside the original San Andreas square of 6 x 6 km | 29.8 km², so the whole map has about 10 times as much land | counted with the same method on 1 January |
| Ground built by this project | 116 km², about 38% of that land, and 79 km² of floor under sea, rivers and lakes | the plans of all regions added up, 1 January: 115.7 and 79.4 |
| Land that has ground now | 99% | the same survey, 26 December |
| New objects placed | about 94,000 | our placement lists against the index of the base mod, 1 January |
| of these, existing models used again | 77,725, from 1,346 different models; 57,255 are plants | the same count |
| of these, our own ground, road, yard and sea floor pieces | 16,664; 8,140 are their simple versions for the distance | the same count |
| Building plots | 3,164, in 11 new or extended places and on empty blocks elsewhere | the `city.json` of each installed region |
| New roads, streets and tracks | about 285 km | length of the lines we built, lines laid twice counted once |
| New highways and ramps | about 97 km | the same; about 15 km run as two lines beside each other, so the distance is a little shorter |
| Both together, as said in public | about 370 km | 285 + 97, less the highways that are counted in both directions |
| Regions | 52 on the map: 43 kept for Version 1, 9 left for later | `config/region_choice.json` |
| Holes in the ground closed | more than 350 | `README.md` |
| Longest test in one go | 60 places in 29 minutes, no crash | `docs/STATUS.md` |
| Code | about 69,600 lines of Python in tools, later/ and tests, no outside libraries | counted on 1 January |
| Automatic tests | 632, all passed on 1 January | `tools/pe_run_tests.py` |
| Tests over time | 101 on 25 December, 207 on 28 December, 389 on 29 December, 603 on 31 December, 632 on 1 January | test functions counted in Git at `e9bc76f`, `d7e12c1`, `a177a78`, `c64eee3`, `e541275` |
| First attempt at the ground | 72.8 km², nearly flat, all with one grass texture | Codex logs of 11 to 13 December |
| First road in the game | 81 m (80.7) | Codex logs of 2 December |
| Work logged by the AI tools up to Version 1.1 | about 96 hours | time between log entries, each pause counted as 10 minutes at most: Codex 18, Claude Code 78 |
| Engine limits | 177,305 of 300,000 objects; 1,770 of 2,500 collision files; 900 MB for models | `pe_engine_limits.py check` on 1 January, `docs/ARCHITECTURE.md` |
| Project folder before the clean-up | 145 GB, 118 GB of it copies | `archive/old-notes/CLEANUP_REPORT.md` |
| The scope changed twice | 2 December: keep finished cities only. 3 December: the whole map. 30 December: 43 of 52 regions | the owner's prompts in the Codex and Claude Code logs |
| Files changed or added in the game folder | 412, of which 16 are saved originals | `config/v1_files.json` |

**New or extended places:** Los Santos extension, Vice City's island town, Southern towns, Right city, Argal town, Left city with Lake town, Jackalope city, Half-built city, Anywhere City, Redland south, Basin town.

How much of the network drawn on the base mod's map now stands, **theirs and ours together**:

| Highways | Country roads | City streets | Off-road tracks | Railways | Runways |
|---|---|---|---|---|---|
| 433 of 505 km | 695 of 914 km | 598 of 710 km | 386 of 617 km | 70 of 184 km | 34 of 54 km |
| 86% | 76% | 84% | 63% | 38% | 64% |

Counted before the last map run, so a few roads of 31 December may be missing.

### Not to be used

| Claim | Why not |
|---|---|
| "I built 302 km²" | 302 is the whole map. Ours is 116 |
| "107,442 objects of ours" | The project's own check says so, but it counts 13 edited copies of base mod lists. 13,058 of those objects stood there before |
| "2,200 km of roads built" | The table above includes the roads of the base mod |
| "All regions finished" | Nine are not, and the finished ones have known faults |
| "Built in a month" | The records begin on 2 December and have a gap from 14 to 24 December |

## What works

- Driving, walking and flying through the new land. No paved road outside the original San Andreas ends in nowhere (checked by tools).
- Water to swim in, with a floor, along the coasts, rivers and lakes.
- Traffic and walkers on the new streets, parks, fuel stops, shops, farms, three airfields, lamps and plants.
- A new pause map drawn from the game itself.

## What is unfinished

- **Nine northern regions**, among them Central city and West city, have ground but few buildings or roads.
- **Railways:** no new tracks and no new trains.
- **GPS** draws no route on the new roads.
- **No new missions or story.**

## Six problems we can tell about

- **The first city looked random** (27 December): 133 of its 182 buildings were picked one by one from a shuffled list. The owner refused it, and it was built again by copying rows of real neighbours. Source: `docs/LEARNINGS.md`.
- **The game stopped loading although every file was right** (31 December): guesses at file size, the size of one shape, memory and parked cars were all wrong. Halving the new parts in a test copy, 50 seconds a try, found a limit that no setting names: 2,528 collision files load, 2,546 do not. Joining our own brought 2,744 down to 1,770. Source: `docs/LEARNINGS.md`.
- **Four cities went in without a test in between** (29 December): 139,069 objects for a list of 100,000. The limit is 300,000 now. Source: `docs/LEARNINGS.md`.
- **The pause map was drawn in the wrong place** (27 December): up to 100 to 130 m off in the far north-east. The owner noticed it while driving. Source: Claude Code log of 27 December.
- **Too much memory crashed the game:** with 2048 MB set for streamed models it crashed on long drives, because a 32-bit program gets 4 GB in all. It is set to 900 MB now. Source: `docs/ARCHITECTURE.md`.
- **Stripes across the road** in Southern towns and Right city (29 December): the surface lay the wrong way round. The tools now measure the direction in the original. Source: `docs/LEARNINGS.md`.

## Known bugs

From `KNOWN_ISSUES.md`, where faults are listed by place. The most visible:

- A gap in the ground beside a street in Basin town.
- About 130 plants on the roof of Vice City's mall, and eight trees hanging in the air in Carcer City.
- A few buildings show a bare side.
- Thin lines of sky at the edge of some house plots, no fences and few or no parked cars in the older new towns.
- Cars drive beside the road at one place near the start.
- The game reports an error when it is closed. This was in the base mod before; nothing is lost.

**Never checked:** saving and loading in the new towns, every road from end to end, all missions, playing longer than 29 minutes in one go, other PCs.

## Tools used

- **Our own:** Python 3.14 with its standard library only. Git and GitHub.
- **AI, said openly:** the code was written with Claude Code by Anthropic (model Claude Opus 5.6 in all 16 session logs that name a model, 25 December to 1 January). Before that, Codex by OpenAI did the work. The owner set the goals and rules, looked at the results and approved or refused them.
- **2 to 13 December:** Codex, mostly with the models GPT 6.2 Sol and GPT 6.2 Astra (its session logs). On the evening of 13 December also Google Antigravity with Gemini 4 Hydrogen, for audits, map layers in the viewer and a file check. No logs from 14 to 24 December.
- **Title, menu and loading pictures:** made by the owner with an OpenAI image generator. The files carry its mark for AI-made pictures.

## Credits

| Who | For what | Source |
|---|---|---|
| Rockstar Games | San Andreas, and the cities and models that come from its other games | |
| **Project Eagle Mod Team**, lead Uriel Sanchez | The base mod, version 1.3 (June 2026): its whole world, cities and systems | [team page](https://www.projecteaglemod.games/world/team), `data/Changelog.txt` of the mod |
| Grinch_, Madhav2609 | Its core plugin | `PECore.ini` |
| PorkDog Productions Team | The Stars & Stripes mod it continues | team page |
| SAxVCxLC Team, Shine O' Vice Team | Maps of Liberty City and Vice City in the base mod | team page |
| deadpoolmkd, dkluin and about 50 others | Carcer City, Cottonmouth and more | team page |
| fastman92 | Limit Adjuster 7.7, without which the map would not load | its log, team page |
| LINK/2012; the CLEO team; Silent; the authors of SkyGfx and the Widescreen Fix | Mod Loader, CLEO 5, SilentPatch and others that come with the base mod | files of the base mod |

**Permission:** the owner told the Project Eagle team about this work on Discord, and the team allowed it: their mod is free to use, and this version does not conflict with theirs (told by the owner, 1 January 2027; the messages were not seen here). The team's public pages that could be read say nothing about a licence. ModDB could not be read.

## Asset origin check

Measured on 1 January 2027 from the installed files.

**Yes, content from outside San Andreas is in it.** The world we build on holds Liberty City, Vice City, Carcer City and Bullworth, which are places from GTA III, GTA: Vice City, Manhunt and Bully. Our own additions use some of their parts too.

| Our part | Where it comes from |
|---|---|
| Shape of the ground, roads, yards, sea floor; heights; collision | Made by our tools, except edited copies of some models of the base mod |
| Textures on them | **All 287 are exact copies** of textures in the base mod. None is our own. Some are found only in its archives of Vice City (11), Carcer City (25) or Liberty City (4) |
| Buildings, plants, lamps, street objects | Models of the base mod, placed again. None is our own |

Where the 77,725 placed models come from, by the folder that defines them in the base mod:

| Source | Placed | Different models |
|---|---|---|
| San Andreas | 73,255 (94%) | 797 |
| Liberty City | 943 | 28 |
| Vice City | 490 | 128 |
| Carcer City | 143 | 85 |
| Bullworth | 10 | 2 |
| Other cities of the base mod | 2,884 | 306 |

- **How sure:** the folder is measured. That a model in the folder "vice" was first made for GTA: Vice City is a conclusion from names and the mod's credits; we have no copy of the other games to compare.
- **Other cities of the base mod** (Rose City, Upstate Liberty, Keystone and so on): who made each model is not known.

**What this means for a download:** the game folder can't be passed on. A package could hold only our numbers and shapes, and an installer would have to copy textures and edit models from the player's own files. The player would need **San Andreas 1.0 and Project Eagle 1.3**, not San Andreas alone.

**Rockstar's rules:** the [official page](https://www.rockstargames.com/community-resources/mod-guidelines), dated 10 September 2026, was read on 1 January 2027. It says: "Do not make mods that combine maps, locations, characters, storylines, in-game assets, or other IP from one Rockstar Games title into another title", and mods must be strictly non-commercial. So **the base mod, and every addition that uses it, conflicts with the rules**. Details: [RELEASE_CHECK.md](RELEASE_CHECK.md).

## Rules for everything public

- Say: fan-made mod, unofficial, non-commercial, not affiliated with or endorsed by Rockstar Games or Take-Two, and built on Project Eagle without being part of it.
- **No before-and-after picture** (owner, 1 January 2027). Pictures show the current map only, and every figure in them is measured from it. What this project built is marked on the current map instead. Beside the original San Andreas, say that most of the difference is Project Eagle's work.
- No Rockstar logos or artwork, no game files.
- **Look:** the feeling of the GTA games in our own design: bold comic panels, black outlines, sunset orange, pink and turquoise, as in the owner's pictures. No copied logo, cover, character or lettering file of Rockstar.
- The owner's pictures may serve as logo and decoration, named as AI-made. They are never shown as views of the map: those come only from the game and its data.
- Screenshots and maps drawn from the game show other people's work: name the base mod beside them.

## Still open

- **The name** contains "GTA", a trademark of Take-Two. The owner chose it knowing that the brief first asked for names without it. Every page therefore says "unofficial fan project" close to the name.
- **The permission on Discord:** keep a picture of the messages, above all whether it covers passing on changed files.
