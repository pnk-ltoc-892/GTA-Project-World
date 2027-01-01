# Posts

Every number comes from [FACTS.md](FACTS.md). Put the real address in place of `[WEBSITE LINK]`. Alt text for each picture is in [images/CAPTIONS.md](images/CAPTIONS.md).

## LinkedIn 1: the story

**Pictures:** `01-hero-tall.jpg`, then `02-what-i-added-tall.jpg`

<!-- post -->
I made a fan-made map mod for GTA San Andreas on PC. I call it GTA Project.

It is built on Project Eagle, a mod that already had San Andreas, Vice City, Liberty City and Carcer City on one map. Large parts between the cities were unfinished. I wanted to drive through them, so I started filling them in.

I added 116 km² of ground, about 370 km of roads and tracks, and 3,164 building plots. The whole map now has 302 km² of land.

It did not go well at first. In my first city, most buildings were picked one by one from a list. It looked random, so I rejected it. We built it again by copying how real neighbourhoods in the game are laid out. That worked much better.

"We" is me and AI coding tools, mainly Claude Code. They wrote the code. I set the rules, checked the results and decided what stayed.

It is not finished. Nine northern regions are still mostly empty, and there are no new railways or missions.

It's an unofficial, non-commercial fan project. More pictures and the full story: [WEBSITE LINK]

#GTASanAndreas #Modding #Python
<!-- end -->

## LinkedIn 2: what I learned

**Pictures:** `05-how-it-was-built.jpg`, then `02-what-i-added.jpg`

<!-- post -->
I've been building GTA Project, a fan-made map mod for GTA San Andreas. It fills in unfinished land in an existing mod called Project Eagle.

The map is made by Python tools. They read the game's files, shape the ground, lay roads, place buildings and check the result. AI coding tools wrote the code, mainly Claude Code. I directed the work and tested it.

The problem that taught me most: one day the game stopped loading. Every file was correct on its own. We guessed at file size and memory, and every guess was wrong.

So we made a test copy and kept removing half of the new parts. Each try took 50 seconds. The cause was a limit no setting mentions: 2,528 collision files load, 2,546 don't. We joined ours together and went from 2,744 to 1,770.

What I learned:
• Halve the problem instead of guessing.
• Correct files don't mean a working game. Start it after every change.
• AI tools need clear rules and someone who looks at the result.

Still unfinished: nine regions, railways, and GPS on the new roads.

Unofficial and non-commercial. [WEBSITE LINK]

#Python #Modding #GameDev
<!-- end -->

## X: one post

**Picture:** `01-hero.jpg`

<!-- x -->
I made GTA Project, a fan-made map mod for San Andreas, built on the Project Eagle mod.

I added 116 km² of ground, about 370 km of roads and tracks, and new towns. AI tools wrote the code, I directed it.

Nine regions are still unfinished.

[WEBSITE LINK]
<!-- end -->

## X: thread

**1.** Picture: `01-hero.jpg`

<!-- x -->
This is GTA Project, a fan-made map mod for GTA San Andreas on PC.

It is built on Project Eagle, a mod that already had several GTA cities on one map. I filled in unfinished land between them.

The whole map has 302 km² of land.
<!-- end -->

**2.** Picture: `02-what-i-added.jpg`

<!-- x -->
The colours show what I added:

Orange: 116 km² of ground
Pink: about 370 km of roads and tracks
Turquoise: 3,164 plots with buildings

Grey was there before, made by the Project Eagle team and Rockstar.
<!-- end -->

**3.** Picture: `05-how-it-was-built.jpg`

<!-- x -->
Each town is built in layers. Ground first, then roads, then buildings, plants and lamps.

Python tools do the building. AI coding tools, mainly Claude Code, wrote them. I set the rules, tested, and rejected what looked wrong. The first city had to be built again.
<!-- end -->

**4.** Picture: `04-a-right-city.jpg`

<!-- x -->
The hardest bug: the game stopped loading, and every file was fine.

We kept removing half of the new parts until we found it. 2,528 collision files load, 2,546 don't. No setting mentions this limit.

We joined ours together. Now there are 1,770.
<!-- end -->

**5.** Picture: `04-b-left-city.jpg`

<!-- x -->
What's not done:

Nine northern regions are mostly empty.
No new railways or missions.
GPS doesn't work on the new roads.
Some trees still hang in the air.

I'll fix the known bugs first.
<!-- end -->

**6.** Picture: `03-size.jpg`

<!-- x -->
It's an unofficial, non-commercial fan project, not affiliated with Rockstar Games or Take-Two. Thanks to the Project Eagle team, whose mod it is built on.

More pictures and how it was made: [WEBSITE LINK]

#GTASanAndreas #Modding
<!-- end -->
