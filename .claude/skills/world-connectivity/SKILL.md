---
name: world-connectivity
description: How this game's roads, highways, off-road tracks, railways, bridges, tunnels and junctions are built and merged into terrain, measured from the original game. Use when planning, generating, reviewing or fixing any road, track, rail, bridge, tunnel or junction for Project Eagle, or when choosing road surfaces.
---

# World connectivity

Units are game units (1 unit is about 1 metre). Each rule is tagged **[M]** measured from the original game, or **[I]** inferred by us. Ranges run from the 5th to the 95th percentile unless stated.

## Order of preference
1. **Continue.** A route that grows from an existing road keeps that road's surface, width family, edge and markings. (Owner's rule.)
2. **Reuse.** A standalone network uses existing surfaces in combinations that meet somewhere in the game: [surfaces.md](surfaces.md).
3. **Combine** the closest patterns.
4. **Invent** only when 1 to 3 fail. Log it in [invented.md](invented.md), and show the owner major ones first.

Scripts may bend and stretch a surface along a route. Bridges, tunnel entrances, signs and lights stay original pieces.

## First, know what the line is
Read [map-reading.md](map-reading.md) before classifying or planning anything: it has the owner's rules for railways, brown strips, bridges, highways, interchanges, runways and off-road areas.

## Decision guide
| Situation | Use | Details |
|---|---|---|
| Thick or double black line | Highway: 10, 12.5, 15, 25 or 35 wide; median slope under 1%, keep under 7% | patterns: Highways |
| Thin black line in open country | Road, 10 or 20 wide, no kerb, ground flush with its edge | patterns: Country roads |
| Thin black line between buildings | Street, 10 wide, 0.15 kerb, 5-wide pavement | patterns: City streets |
| Star or clover where highways meet | Interchange, in a compact form (owner, 2026-12-28): `diamond` where two highways cross, `fork` where one ends on another. `tools/pe_interchange.py` | [transitions.md](transitions.md) |
| Two types of road meet or go on as one another | A change of width, height and edge over 12 to 45 units, a level landing before the junction | [transitions.md](transitions.md) |
| Black band with a white centre line | Airport runway, never part of a highway | map-reading |
| Brown patch | Off-road area: open dirt ground joined to the tracks around it | map-reading |
| Strip across water, brown strips included | Bridge that joins the roads on both banks | patterns: Bridges |
| Brown line, or grey in the snowfield | Track, 6 to 10 wide (up to 13 on some surfaces), no kerb, follows the hill | patterns: Off-road tracks |
| Dark red line | Railway, 7 wide per track with ballast | patterns: Railways |
| Grey line outside the snowfield | Tunnel on the line it continues | patterns: Tunnels |
| Ground gently rolling (under 1.5 height difference within 20) | Lay the road on it; no bank | terrain |
| Slope across the route | Level shelf: bank up on one side, down on the other | terrain: Hillside |
| Slope along the route above the type's limit | Lengthen with curves first, then cut or fill, then bridge or tunnel [I] | terrain: Choosing |
| Water, or a drop deeper than about 6 | Bridge | patterns: Bridges |
| Highway meets a road | Pass over or under, joined by ramps | connections |
| Railway meets a road | Level crossing at about 90 degrees where both are level; otherwise bridge | connections |

## Limits by type
| | Highway | Road | Street | Track | Main railway |
|---|---|---|---|---|---|
| Usual width [M] | 10 to 35 | 10 or 20 | 10 (20 on main streets) | 6 to 10 | 7 per track |
| Slope, middle / 90% / 99% [M] | 1 / 7 / 17% | 2 / 11 / 26% | 0 / 9 / 25% | 5 / 19 / 39% | 2 / 10 / 17% |
| Curve radius, tight 5% / middle [M] | 70 / 277 | 35 / 194 | 27 / 153 | 30 / 146 | 83 / 271 |
| Edge to ground [M] | flush | flush | 0.15 kerb | flush | flush ballast |
| Between junctions, middle [M] | 295 | 112 | 80 | 244 | - |

Aim for the middle to 90% range. Use the 99% value only where the map leaves no choice [I].

## Files
- [map-reading.md](map-reading.md): what each mark on the pause map is
- [patterns.md](patterns.md): each pattern, with real locations and measurements
- [connections.md](connections.md): what may join what, and how
- [terrain.md](terrain.md): how the ground meets each type. **Read this before building anything**
- [surfaces.md](surfaces.md): surface catalogue, which surfaces meet, how to continue one
- [variety.md](variety.md): how to avoid repetition
- [transitions.md](transitions.md): how types of road meet, compact interchanges, and the zone without objects around roads
- [mistakes.md](mistakes.md): traps, and how well the skill tested
- `rules.json`: every range in machine-readable form, for scripts

To measure again: scripts in `tools/road-survey/`, results in `data/road-network/`.
