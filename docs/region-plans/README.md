# Region plans

One plan for each region that is left, made on paper before any building, from the rules in [city-rules.md](../city-rules.md). How to build from them: [build-procedure.md](../build-procedure.md).

Made by `tools/city-rules/plan_docs.py`. **Approved by the owner on 2026-12-28.** What is built so far: [regions.md](../regions.md). The same plan on the map: view "New map" in the map viewer.

Regions of one round can be planned and prepared side by side; installing is done one at a time.

| Round | Region | Resembles | Effort | Other roads kept, km | km to build | Blocks | Buildings | Rules kept | Too steep | Tools to make first |
|---:|---|---|---|---|---:|---:|---:|---|---:|---|
| 1 | [Argal town and the river gap](04-argal-town.md) | Independence + Carcer City + Upstate Liberty | small | 33 of 48 | 47 | 29 | 212 | 72 of 77 | 0 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 1 | [Anywhere City](11-anywhere-city.md) | Redland 05 + Independence | small | 4 of 6 | 4 | 8 | 30 | 23 of 27 | 0 | tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 2 | [Half-built city (south-east)](02-half-built-city.md) | Redland 06 + San Fierro + Carcer City | medium | 12 of 20 | 16 | 96 | 385 | 114 of 129 | 6 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 2 | [Jackalope city](05-jackalope-city.md) | Las Venturas + Jackalope + SA desert | large | 72 of 110 | 93 | 68 | 218 | 75 of 86 | 1 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 2 | [South-west town, Tip town, East island towns and the southern hills](08c-southern-towns.md) | SA countryside | medium | 52 of 67 | 83 | 19 | 83 | 55 of 60 | 4 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 3 | [Basin town, North-east port and Upstate east shore](07-basin-port-shore.md) | Rose City + Cheyenne/Frostwater; San Fierro + Unzoned; Upstate Liberty | large | 128 of 163 | 165 | 34 | 121 | 72 of 74 | 49 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 3 | [Left city and Lake town](08a-left-city.md) | San Fierro + Los Santos; SA countryside | large | 97 of 119 | 126 | 179 | 405 | 139 of 155 | 7 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 3 | [Right city, its suburb and the airport](08b-right-city.md) | Los Santos + San Fierro | medium | 52 of 60 | 75 | 91 | 357 | 96 of 101 | 0 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 4 | [Central city, Farm belt and Bay peninsula](06-central-city.md) | Los Santos + Las Venturas + San Fierro + Carcer City | large | 118 of 149 | 170 | 150 | 728 | 218 of 235 | 10 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 4 | [West city and Green hills](09a-west-city.md) | San Fierro + Liberty City | medium | 72 of 90 | 99 | 58 | 282 | 91 of 99 | 0 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 4 | [Cape town, the two snow towns and Runway mountain](09b-northern-towns.md) | SA countryside; SA countryside + SA desert in snow | large | 88 of 117 | 108 | 14 | 93 | 39 of 43 | 2 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 5 | [Redland, countryside and small leftovers](10-redland-and-leftovers.md) | Cottonmouth + Carcer City + Liberty City | large | 63 of 110 | 47 | 88 | 245 | 148 of 153 | 14 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |

**Together:** 1,032 km of roads and rails, 834 blocks, 3,159 buildings. Rules kept: 1,142 of 1,239. Real districts of the original keep 96% under the same check.

- **Map of all plans:** `data/region-plans/index.html` (open it in a browser).
- **Everything planned, piece by piece:** `data/region-plans/<region>.json.gz`.
- **Drafts for the build tools:** `data/region-plans/build/<region>.json`.
- **Settings:** `config/region_plans.json` says which places, lines and styles belong to each region.

To make them again after a change: see [build-procedure.md](../build-procedure.md), "Plan again".
