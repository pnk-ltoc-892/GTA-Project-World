# Captions and alt text

All pictures are drawn from the current map of Version 1. There are no in-game screenshots, as the owner decided. None shows a scene made by AI. The logo is the owner's own AI-made artwork. Numbers come from [FACTS.md](../FACTS.md).

| File | Size | Caption | Alt text |
|---|---|---|---|
| `01-hero.jpg` | 1600x900 | The whole map of Version 1: 302 km² of land. | Map of a large island world with six labelled cities: San Fierro, Las Venturas, Los Santos, Carcer City, Liberty City and Vice City. Land in the far north is greyed out. |
| `01-hero-tall.jpg` | 1080x1350 | The same picture for LinkedIn. | As above, in upright format. |
| `02-what-i-added.jpg` | 1600x900 | What I added: ground in orange, roads in pink, buildings in turquoise. Grey was there before. | The same map in grey. Large orange areas in the north and south mark new ground, pink lines new roads and turquoise spots new buildings. |
| `02-what-i-added-tall.jpg` | 1080x1350 | The same picture for LinkedIn. | As above, in upright format. |
| `03-size.jpg` | 1600x900 | San Andreas, Vice City and Liberty City at the same scale as the whole map. | Three cut-out maps beside the whole map, all at one scale: San Andreas 30 km² of land, Vice City 7 km², Liberty City 4 km², the whole map 302 km². |
| `03-size-tall.jpg` | 1080x1350 | The same picture for LinkedIn. | As above, in upright format. |
| `04-a-right-city.jpg` | 1600x900 | Right city: new ground, new roads, new town. | Close map view of a town with a dense street grid between highways and rivers. |
| `04-b-left-city.jpg` | 1600x900 | Left city, a new town around a bay in the south. | Close map view of a coastal town that curves around a bay. |
| `04-c-argal-town.jpg` | 1600x900 | Argal town, a new town beside the river. | Close map view of a town with a square street grid on the bank of a wide river. |
| `04-d-vice-highways.jpg` | 1600x900 | New highways and a cloverleaf in the wetlands near Vice City. | Close map view of yellow highways crossing green wetlands and meeting in a cloverleaf junction. |
| `04-e-jackalope.jpg` | 1600x900 | Jackalope city, a desert city, with buildings on its empty blocks. | Close map view of a city in brown desert, with highways crossing in its middle. |
| `04-f-basin-town.jpg` | 1600x900 | Basin town: new streets and homes below the snow. | Close map view of a green hillside town with winding roads and a snowy mountain in the corner. |
| `05-how-it-was-built.jpg` | 1600x900 | How a town was built: ground, then roads, then buildings, plants and lamps. | Three panels of the same place seen at an angle: bare green ground, then streets, then simple blocks for buildings with trees between them. |

## How the numbers and outlines were made

- **Cities in the size picture:** they are cut out of this map, so they are the versions that stand in it: San Andreas from GTA San Andreas, and Vice City and Liberty City as the Project Eagle team built them into the base mod. The areas are measured land inside the outlines in the picture, not official figures. San Andreas is the square of 6 by 6 km. Liberty City's western district is joined to the land behind it here, so its outline on that side is approximate.
- **What I added:** small mends of a few metres are drawn a little larger than they are, otherwise they would not be visible.
- **How it was built:** the bare ground is today's map with roads, lots and buildings left out. It is not a picture from that day. Buildings are boxes with the real outline and height of each model.

## Make the pictures again

`launch/make/collect.py`, `layers.py` and `closeups.py`, then `pictures.py`. They read the game and the working data, and write only to `artifacts/launch/` and `launch/images/`.
