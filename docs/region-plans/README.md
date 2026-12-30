# Region plans

One plan for each region that is left, made on paper before any building, from the rules in [city-rules.md](../city-rules.md). How to build from them: [build-procedure.md](../build-procedure.md).

Made by `tools/city-rules/plan_docs.py`. **Approved by the owner on 2026-12-28.** What is built so far: [regions.md](../regions.md). The same plan on the map: the pink marks in the map viewer.

Regions of one round can be planned and prepared side by side; installing is done one at a time.

| Round | Region | Resembles | Effort | Other roads kept, km | km to build | Blocks | Buildings | Rules kept | Too steep | Tools to make first |
|---:|---|---|---|---|---:|---:|---:|---|---:|---|
| 0 | [Argal town and the river gap](04-argal-town.md) | Independence + Carcer City + Upstate Liberty | finished | 8 of 24 | 47 | 29 | 212 | 72 of 77 | 0 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 0 | [Jackalope city](05-jackalope-city.md) | Las Venturas + Jackalope + SA desert | finished | 46 of 83 | 93 | 68 | 218 | 75 of 86 | 1 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 0 | [Left city and Lake town](08a-left-city.md) | San Fierro + Los Santos; SA countryside | finished | 32 of 53 | 126 | 179 | 405 | 139 of 155 | 7 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 0 | [Right city, its suburb and the airport](08b-right-city.md) | Los Santos + San Fierro | finished | 15 of 22 | 75 | 91 | 357 | 96 of 101 | 0 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 0 | [South-west town, Tip town, East island towns and the southern hills](08c-southern-towns.md) | SA countryside | finished | 28 of 42 | 83 | 19 | 83 | 55 of 60 | 4 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 1 | [Half-built city (south-east)](02-half-built-city.md) | Redland 06 + San Fierro + Carcer City | medium | 12 of 20 | 16 | 96 | 385 | 114 of 129 | 6 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 3 | [Anywhere City](11-anywhere-city.md) | Redland 05 + Independence | small | 4 of 6 | 4 | 8 | 30 | 23 of 27 | 0 | tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 4 | [Redland, countryside and small leftovers](10-redland-and-leftovers.md) | Cottonmouth + Carcer City + Liberty City | large | 63 of 110 | 47 | 88 | 251 | 162 of 166 | 14 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 5 | [Basin town, North-east port and Upstate east shore](07-basin-port-shore.md) | Rose City + Cheyenne/Frostwater; San Fierro + Unzoned; Upstate Liberty | large | 128 of 163 | 165 | 34 | 121 | 72 of 74 | 49 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 9 | [Central city, Farm belt and Bay peninsula](../../later/plans/06-central-city.md) | Los Santos + Las Venturas + San Fierro + Carcer City | large | 119 of 151 | 171 | 150 | 712 | 228 of 245 | 10 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 9 | [West city and Green hills](../../later/plans/09a-west-city.md) | San Fierro + Liberty City | medium | 73 of 91 | 101 | 58 | 285 | 88 of 93 | 0 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |
| 9 | [Cape town, the two snow towns and Runway mountain](../../later/plans/09b-northern-towns.md) | SA countryside; SA countryside + SA desert in snow | large | 95 of 124 | 120 | 14 | 93 | 39 of 43 | 2 | rail layer; tunnel entrances and insides; joins on original ground; zone layer; site copier |

**Together:** 1,048 km of roads and rails, 834 blocks, 3,152 buildings. Rules kept: 1,163 of 1,256. Real districts of the original keep 96% under the same check.

- **Map of all plans:** `data/region-plans/index.html` (open it in a browser).
- **Everything planned, piece by piece:** `data/region-plans/<region>.json.gz`.
- **Drafts for the build tools:** `data/region-plans/build/<region>.json`.
- **Settings:** `config/region_plans.json` says which places, lines and styles belong to each region.

To make them again after a change: see [build-procedure.md](../build-procedure.md), "Plan again".
