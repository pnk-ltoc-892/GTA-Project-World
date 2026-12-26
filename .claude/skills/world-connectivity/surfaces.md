# Surfaces

Written by `tools/road-survey/write_tables.py` from measured data; don't edit the tables by hand. All figures are measured [M]. Texture names are lower case; look the piece up by its model.

## Continuing an existing surface

1. Take the **end edge** of the existing road: its exact points, not only its centre and width. New points must equal the old ones.
2. Take over the texture, the texture dictionary of the model, the number of texture strips across, and the texture position at the edge, so markings run on.
3. Repeat the texture at the lengths below. Half of the road is usually one strip 5 wide, mirrored for the other half.
4. Take over direction and slope at the end, then change them gradually (limits in SKILL.md).
5. Take over kerb, pavement and verge. End them only as described in connections.md.
6. Prefer a width the surface already has (table). Taper between widths over one or two pieces [I].

## Road, street and highway surfaces

`Along` and `across` are the length one texture repeat covers. `Widths` are the usual choices with their share of length.

| Texture | Main use | km | Widths | Along | Across | Ground or pavement beside it | Main places | Example |
|---|---|---:|---|---:|---:|---|---|---|
| `cos_hiwaymid_256` | highway | 132 | 35 (29%), 15 (13%), 25 (11%), 12.5 (9%) | 12.79 | 5.0 | `desgreengrass`, `grass_128hv` | Cheyenne/Frostwater, Redland 05 | (-3004, 3474) |
| `road_yellowline256hv` | road | 103 | 20 (47%), 10 (44%) | 6.52 | 5.0 | `grass_dirt_64hv`, `desmuddesgrsblend` | Independence, Redland 05 | (7123, 4999) |
| `tar_1line256hv` | road | 75 | 20 (54%), 12.5 (17%), 15 (6%), 22.5 (6%) | 5.65 | 5.0 | `des_dirt1`, `desgreengrass` | SA countryside, Jackalope | (-2862, -908) |
| `dt_road` | road | 54 | 20 (82%), 10 (8%) | 6.86 | 5.0 | `grass_128hv`, `desgreengrass` | Cheyenne/Frostwater, Vice City | (-2761, -504) |
| `snpedtest1` | street | 40 | 10 (71%), 20 (12%) | 9.65 | 5.01 | `sjmhoodlawn41`, `sidelatino1_lae` | Los Santos, SA countryside | (-6, -1328) |
| `road2_256` | street | 37 | 10 (66%), 20 (9%), 7.5 (5%) | 6.8 | 5.0 | `kbpavement_testconc`, `paveb256` | Vice City | (10924, -10523) |
| `pchroaddark1` | street | 33 | 10 (76%), 20 (9%) | 14.2 | 4.74 | `image`, `pchsidewalk2` | Redland 06 | (11382, -2504) |
| `rctarroad` | road | 32 | 10 (93%) | 6.25 | 5.0 | `fwdirtygrass`, `rcgrassdirty` | Cheyenne/Frostwater, Rose City | (-3004, 5646) |
| `sf_road5` | street | 32 | 10 (54%), 15 (21%), 17.5 (8%) | 10.01 | 5.01 | `sf_pave6`, `heliconcrete` | San Fierro, SA countryside | (-2815, -462) |
| `hiwaymidlle_256` | road | 25 | 12.5 (67%), 10 (24%) | 14.94 | 5.75 | `hiwayoutside_256`, `hiwayinside5_256` | Las Venturas, Redland 06 | (924, 740) |
| `vegasroad1_256` | street | 25 | 10 (77%), 17.5 (7%), 12.5 (7%) | 10.01 | 5.01 | `vegaspavement2_256`, `blendpavement2b_256` | Las Venturas | (1439, 653) |
| `cv_highway` | highway | 24 | 35 (59%), 15 (13%), 25 (9%), 30 (6%) | 6.99 | 5.0 | `beach59`, `beach1504` | Redland 06, Vice City | (10800, -4074) |
| `ws_freeway3` | road | 22 | 27.5 (20%), 10 (19%), 25 (12%), 50 (6%) | 6.28 | 6.14 | `desgreengrass`, `ws_rotten_concrete1` | San Fierro, Redland 06 | (-2860, -820) |
| `pr_hiwayrd2` | highway | 21 | 17.5 (72%), 12.5 (12%) | 11.89 | 7.0 | `block2`, `pr_cementbarrier` | Carcer City, Redland 05 | (5231, 9259) |
| `upt_road` | street | 17 | 10 (62%), 20 (20%), 12.5 (8%) | 5.0 | 5.15 | `curb_64h`, `gb_pavement` | Carcer City, Cottonmouth | (9407, 8042) |
| `roadnew4_512` | street | 15 | 10 (78%), 15 (10%) | 5.0 | 5.0 | `paveb256`, `desmuddesgrsblend` | Cheyenne/Frostwater, Redland 04 | (-2722, 4902) |
| `phx_ctyroad1` | street | 15 | 10 (92%) | 5.0 | 5.0 | `phx_pave`, `phx_subpave` | Jackalope | (5906, -72) |
| `road_argals256hv` | road | 15 | 20 (71%), 25 (14%), 10 (7%) | 12.45 | 5.0 | `ce_ground01.desgreengrass`, `caravanprk_sfn_desertgryard256` | Redland 07, Redland 06 | (11000, -1003) |
| `zion_road_normal` | road | 14 | 12.5 (78%), 20 (14%) | 10.68 | 4.64 | `zion_normal_sand`, `zion_sand` | Jackalope, Redland 04 | (3500, 2200) |
| `fwtarcustom1` | road | 14 | 10 (64%), 20 (32%) | 7.87 | 5.0 | `fwdirtygrass`, `desgreengrass` | Cheyenne/Frostwater, Rose City countryside | (-2682, 4902) |
| `tar_1linefreewy` | road | 13 | 12.5 (36%), 20 (21%), 15 (16%), 22.5 (11%) | 11.96 | 5.98 | `des_dirt1`, `des_grass2dirt1` | SA countryside, SA desert | (-2252, 2677) |
| `der_road` | street | 12 | 10 (45%), 5 (19%), 25 (11%), 12.5 (8%) | 5.0 | 5.05 | `der_pavetile`, `der_paveroad_s` | Cottonmouth, Carcer City | (9474, 7970) |
| `wb_rd1` | street | 12 | 10 (51%), 12.5 (28%) | 5.0 | 5.0 | `wb_rdcurb`, `boston_pave1` | Redland 05, Unzoned | (5968, 9381) |
| `tar_1line256hvblenddrt` | road | 12 | 12.5 (59%), 15 (29%) | 8.82 | 6.0 | `grasstype4_mudblend`, `grasstype10` | SA countryside, San Fierro | (-2502, -2672) |
| `mountainsfs_dt_road` | road | 12 | 20 (89%), 10 (5%) | 11.96 | 4.75 | `ce_ground01.desgreengrass`, `ce_ground10.sw_grass01` | Redland 07, Redland 06 | (9449, 1997) |
| `road_1line256hv128` | highway | 11 | 10 (24%), 35 (22%), 25 (21%), 20 (13%) | 10.18 | 5.0 | `grass_128hv`, `curb_64h` | Independence, Liberty City | (10322, 6701) |
| `sg_rodovia1` | road | 10 | 25 (38%), 20 (22%), 22.5 (15%), 27.5 (8%) | 10.52 | 5.87 | `ce_ground01.desgreengrass`, `ce_ground01.sw_stonesgrass` | Redland 07, Redland 08 | (10791, 671) |
| `wb_rd3` | street | 10 | 20 (73%), 17.5 (8%), 22.5 (6%) | 5.0 | 5.0 | `boston_pave1`, `wb_rdcurb` | Unzoned, Redland 05 | (5346, 8584) |
| `roadnew4_256` | road | 10 | 10 (65%), 20 (17%), 15 (7%) | 5.45 | 5.0 | `pavebsand256`, `desgreengrass` | SA countryside, SA desert | (-1616, 2672) |
| `tar_freewyleft` | road | 9 | 12.5 (88%), 20 (5%) | 10.63 | 6.1 | `grasstype4_mudblend`, `grasstype4` | SA countryside, Jackalope | (-2524, -2267) |
| `rcroad2` | street | 8 | 10 (55%), 20 (24%), 15 (9%) | 5.0 | 5.0 | `rcsidewalk1`, `rcbrokersidewalk` | Rose City | (-2073, 5947) |
| `road_whiteline256hv` | highway | 8 | 35 (34%), 10 (30%), 20 (17%) | 10.58 | 5.0 | `grass_128hv`, `curb_64h` | Independence, Redland 08 | (10359, 6644) |
| `phx_hiwaymid2` | highway | 8 | 30 (48%), 25 (23%), 32.5 (15%) | 7.65 | 5.0 | `conc_wall2_128h`, `hiwayinside5_256` | Jackalope | (5665, 174) |
| `tar_1lineb` | road | 8 | 17.5 (64%) | 7.81 | 4.99 | `grass_128hv`, `sw_grass01a` | Upstate Liberty | (12974, 9436) |
| `pr_hiwayrd1a` | road | 8 | 10 (46%), 20 (42%) | 5.0 | 5.0 | `curb_64h`, `cia_grass_dirtblend` | Carcer City | (8904, 9820) |
| `sg_rodovia2` | highway | 8 | 25 (64%), 22.5 (14%), 45 (6%) | 8.48 | 6.15 | `ce_ground01.desgreengrass`, `sg_calçadafudida` | Redland 07, Redland 08 | (13856, 4496) |
| `ac_yelloline` | street | 8 | 10 (79%), 15 (7%), 20 (5%) | 5.0 | 5.15 | `ac_pave`, `grass_128hv` | Redland 05 | (5986, 5244) |
| `road_testv2` | road | 7 | 25 (61%), 20 (27%) | 8.97 | 6.08 | `ce_ground01.desgreengrass`, `grasstype4` | Redland 08, Redland 07 | (10926, 1078) |
| `ys_roadmid` | road | 7 | 17.5 (27%), 12.5 (20%), 15 (19%), 22.5 (14%) | 14.25 | 8.55 | `ys_roadside`, `cunt_trock` | Rose City, Rose City countryside | (-3238, 7887) |
| `ys_roadmid1way` | highway | 7 | 10 (98%) | 7.79 | 4.99 | `ys_roadside`, `ys_roadside3` | Redland 02, Rose City | (-3020, 7882) |
| `road_yellowline256hv128` | street | 7 | 20 (47%), 10 (32%), 12.5 (10%) | 5.0 | 4.99 | `curb_64h`, `dt_pavement` | Independence, Vice City | (-2929, 3709) |
| `road_2line256hv` | street | 7 | 10 (88%), 17.5 (5%) | 6.3 | 5.11 | `curb_64h`, `pavedark128` | Liberty City, Upstate Liberty | (13286, 8509) |
| `road_blank256hv` | road | 7 | 120 (23%), 7.5 (23%), 20 (8%), 70 (8%) | 8.0 | 8.0 | `conc_wall_stripd128h`, `curb_64h` | Liberty City, Upstate Liberty | (10439, 5340) |
| `road_1line256hv` | street | 7 | 10 (83%) | 6.29 | 5.12 | `curb_64h`, `pave03_128` | Liberty City | (13875, 7588) |
| `cia_road_blank` | street | 6 | 10 (57%), 7.5 (23%) | 5.0 | 5.0 | `curb_64h`, `cia_sidewalk01` | Carcer City, Cottonmouth | (9988, 8209) |
| `road_no_yellowline256hv` | highway | 6 | 15 (86%), 35 (7%) | 6.99 | 5.0 | `lncntrysideconcrete`, `cia_grass` | Cottonmouth | (9384, -5000) |
| `freeway2_las2_dt_road` | road | 6 | 20 (81%), 22.5 (5%) | 13.91 | 5.0 | `ce_ground01.desgreengrass`, `ce_ground02.sw_sandgrass` | Redland 06, Redland 07 | (11175, -2006) |
| `tar_freewyright` | road | 6 | 12.5 (93%) | 10.24 | 6.12 | `grasstype4_mudblend`, `grasstype4` | SA countryside, Los Santos | (-2538, -2314) |
| `roads_lahills_snpedtest1` | road | 6 | 25 (51%), 12.5 (16%), 10 (11%), 20 (10%) | 13.96 | 5.2 | `ce_ground01.desgreengrass`, `fwdirtygrass` | Redland 07, Redland 06 | (10802, 604) |
| `der_road2` | street | 5 | 19.94 | 5.0 | 5.03 | `der_pavetile`, `der_pavetilegrass` | Cottonmouth | (10482, -6401) |
| `phx_hiway` | street | 5 | 20 (88%) | 5.0 | 5.0 | `phx_pave`, `hiwayinside5_256` | Jackalope | (6404, -310) |
| `ni_countrysideroad2` | road | 5 | 20 (92%) | 5.0 | 5.0 | `ni_grass`, `ni_forestfloorgrasstrans` | Unzoned, Redland 08 | (15743, 11008) |
| `chu_road` | road | 5 | 12.5 (64%), 10 (10%), 120 (6%) | 12.0 | 9.0 | `chu_sidewalkslab`, `chu_concrete` | Carcer City | (9670, 9737) |
| `wb_rd3c` | road | 5 | 19.96 | 4.99 | 5.0 | `ni_grass`, `overpassbellytx` | Unzoned, Redland 08 | (15991, 11580) |
| `newroad256hv` | road | 5 | 10 (60%), 12.5 (34%) | 7.9 | 5.0 | `grass_128hv`, `grass_64hv` | Independence, Carcer City | (9238, 5906) |
| `vegasdirtyroad1_256` | road | 4 | 10 (91%), 12.5 (5%) | 10.01 | 5.01 | `vegasdirtypave1_256`, `vegasdirtypaveblend1` | Las Venturas | (992, 1953) |
| `wb_rd2b` | street | 4 | 10 (53%), 12.5 (36%) | 9.88 | 5.44 | `wb_rdcurb`, `wb_junc1` | Redland 05 | (5994, 9706) |
| `cs_roads_tar_1line256hv` | road | 4 | 20 (86%), 15 (5%) | 12.82 | 5.0 | `lm_sand`, `vgs_rockbot1a` | Jackalope, Redland 03 | (5916, 732) |
| `cunteroads2.tar_1line256hv` | street | 4 | 10 | 5.0 | 5.0 | `paveb256` | Redland 06, Cottonmouth | (7662, 5645) |
| `fwroad2` | street | 3 | 10 | 5.0 | 5.0 | `fwsidewalk`, `fwindussidewalk1` | Cheyenne/Frostwater | (1492, 4921) |
| `wb_rd4` | street | 3 | 10 | 5.0 | 5.1 | `boston_pave1`, `wb_junc2` | Unzoned | (15885, 11913) |
| `ws_carpark2` | road | 3 | 57.5 (13%), 7.5 (10%), 10 (10%), 25 (10%) | 10.0 | 10.0 | `paveslab1`, `stormdrain2_nt` | San Fierro, Los Santos | (-2567, 630) |
| `sf_junction5` | street | 3 | 15.58 | 5.0 | 6.69 | `sf_pave6`, `kbpavement_test` | San Fierro, SA countryside | (-2803, -70) |
| `bow_road_cntr2` | road | 3 | 10 | 5.0 | 5.05 | `gb_der_pavetile`, `curb_64h` | Cottonmouth, Carcer City | (9887, 9637) |
| `wb_rd3flip` | street | 3 | 11.86 | 7.85 | 5.93 | `wb_rdcurb`, `wb_junc1` | Redland 05 | (5847, 9381) |
| `tar_1line256hvblenddrtdot` | road | 3 | 19.99 | 4.98 | 5.0 | `grass_128hv`, `grasstype4_mudblend` | Redland 05, SA countryside | (-24, -1522) |
| `road_yellowline_white` | highway | 3 | 15.99 | 5.01 | 5.0 | `grass_128hv`, `conc_wall_stripd128h` | Upstate Liberty | (12494, 9848) |
| `wb_rd3d` | road | 3 | 35 | 5.0 | 5.0 | `ni_grass`, `mattextures.fencekb_64h` | Unzoned, Upstate Liberty | (15935, 11707) |
| `des_1line256` | road | 3 | 12.5 (49%), 10 (46%) | 7.91 | 6.0 | `des_dirt1`, `des_redrockbot` | SA desert, Unzoned | (-665, 2496) |
| `road_whiteline256hv_1` | road | 3 | 19.3 | 10.88 | 4.96 | `ce_ground01.desgreengrass`, `ce_ground14_desmuddesgrsblend` | Redland 06, Redland 07 | (9542, 2394) |
| `cc_roaddt` | street | 3 | 10 | 5.0 | 5.0 | `curb_64h`, `cc_dtfloor` | Carcer City | (10143, 10428) |
| `ys_roadmid1waynot` | highway | 3 | 9.98 | 7.79 | 4.99 | `ys_roadside` | Redland 02, Rose City | (-3054, 7892) |
| `tar_lineslipway` | road | 3 | 10 | 8.65 | 9.31 | `desertstones256`, `grasstype5_dirt` | SA countryside, Las Venturas | (-1545, -1598) |
| `fwindusroad` | street | 3 | 10 | 5.0 | 5.0 | `fwindussidewalk4`, `fwindussidewalk3` | Cheyenne/Frostwater, Rose City | (-715, 7943) |
| `ys_roadmidnot` | road | 2 | 16.28 | 10.96 | 7.75 | `ys_roadside`, `ysconcretemanky` | Rose City, Redland 02 | (-3228, 7868) |
| `sth_dotline` | road | 2 | 10 | 5.0 | 5.1 | `sth_whiteline`, `grasstype10` | Redland 05, Redland 04 | (5997, 4718) |
| `fwroad1` | street | 2 | 20 | 5.0 | 5.0 | `fwindussidewalk1`, `fwindussidewalk3` | Cheyenne/Frostwater | (998, 5076) |
| `zrc_street1l_swap_d` | road | 2 | 7.5 (39%), 10 (26%), 5 (18%) | 2.14 | 2.0 | `zrc_curbing_swap_d`, `zbu_sidewalkm_swap_d` | Unzoned | (13491, 11743) |
| `indust_road` | street | 2 | 9.89 | 5.49 | 4.95 | `gb_sidewalk` | Carcer City | (9454, 9371) |
| `pr_hiwayrd2a` | highway | 2 | 13.64 | 9.88 | 4.94 | `pr_cementbarrier`, `wb_rdcurb` | Redland 05 | (5231, 9244) |
| `cos_hiwaymid_testbv_peachhre` | highway | 2 | 33.09 | 13.14 | 4.75 | `ce_ground01.desgreengrass`, `caravanprk_sfn_desertgryard256` | Redland 07, Redland 06 | (9930, 2171) |
| `ni_countrysideroad8` | road | 2 | 30 | 5.0 | 5.15 | `ni_grass`, `ni_rockgrasstrans` | Unzoned, Redland 08 | (15617, 11440) |
| `bow_bigroad` | street | 2 | 12.41 | 7.78 | 7.71 | `ind_trainyard_kerb`, `bow_bigpave` | Carcer City | (9980, 10442) |

## Off-road surfaces

Width is the middle half. `Traffic` is the share laid near traffic points; low means scenery tracks.

| Texture | Width | Slope, middle / 90% | Traffic | Main places | Example |
|---|---|---|---:|---|---|
| `dirttracksgrass256` | 8 to 13 | 3 / 9% | 40% | Cheyenne/Frostwater, Unzoned | (3019, 6454) |
| `ce_ground02` | 6 to 6 | 1 / 4% | 33% | Vice City, Cottonmouth | (12917, -3852) |
| `ce_ground01.dirttracksgrass256` | 11 to 13 | 6 / 14% | 32% | Redland 07, Redland 08 | (13373, 4871) |
| `sw_dirttrack` | 12 to 13 | 4 / 11% | 97% | Cheyenne/Frostwater | (3734, 6165) |
| `lndarkgrasstrack` | 11 to 14 | 6 / 13% | 8% | Cheyenne/Frostwater | (1702, 8541) |
| `rcforestysoil_elizabetch_1` | 7 to 17 | 4 / 11% | 35% | Redland 07 | (14304, 1708) |
| `desmudgrass` | 13 to 13 | 1 / 3% | 15% | Cheyenne/Frostwater | (2757, 7344) |
| `desmuddesgrsblend` | 6 to 6 | 1 / 1% | 100% | Vice City | (14490, -5333) |
| `woodboards1` | 6 to 6 | 2 / 5% | 12% | Vice City, Redland 06 | (12788, -4460) |
| `sw_farmroad01` | 12 to 12 | 1 / 2% | 60% | Cheyenne/Frostwater | (4839, 5886) |
| `desmud` | 6 to 6 | 1 / 1% | 100% | Vice City | (14375, -5308) |
| `lngrassdirtpath` | 7 to 7 | 5 / 7% | 7% | Cheyenne/Frostwater | (1941, 7710) |
| `was_scrpyd_ground_track_crv` | 9 to 13 | 0 / 11% | 12% | Redland 08 | (13453, 4698) |
| `des_dirttrack1` | 6 to 10 | - | 100% | Unzoned, Redland 04 | (-1508, 2144) |
| `cw2_mounttrail` | 6 to 9 | - | 100% | SA countryside | (-2504, -2008) |
| `cw2_mounttrailblank` | 21 to 60 | - | 100% | SA countryside | (-1016, -2374) |
| `ni_dirttracks` | 5 to 9 | - | 100% | Unzoned, Redland 08 | (16393, 11144) |
| `desmudtrail` | 6 to 12 | - | 100% | SA countryside | (-1004, -1710) |
| `dirttracksforest` | 9 to 14 | - | 100% | SA countryside | (-582, -188) |

## Rail surfaces

`Strip` is the width of the texture strip under the path point; a main-line track is several strips, 7 wide in all.

| Class | Surfaces | Strip | Ceiling | Curve radius, tight 5% / middle |
|---|---|---|---|---|
| main line | `ws_traintrax1` | 3.0 | 5.36 | 83 / 271 |
| tram | `sf_tramline2`, `cm_tramtrack` | 2.74, 3.79 | 6.06 | 23 / 112 |
| subway | `sub_track`, `rail3_64hv` | 2.22, 2.24 | 5.12 | 119 / 299 |
| elevated | `metal_ss_595`, `railhi_64v` | 2.51, 2.95 | open | 48 / 106 |

Ballast beside main-line track: `ws_traingravel`, `ws_traingravelblend`, `sw_traingravelb1`, `traingravel`.

## Surfaces that meet along one route

Only pairs of different road surfaces seen meeting at three places or more, with both used for over 1.5 km. Use these for standalone networks. `New model` is the share where the change falls on a model boundary; a low share means the change is drawn inside one piece.

| First | Second | Places | New model | Example |
|---|---|---:|---:|---|
| `sf_junction5` (street) | `sf_road5` (street) | 220 | 53% | (-2007, -1005) |
| `road_1line256hv128` (highway) | `road_whiteline256hv` (highway) | 219 | 9% | (12628, 5084) |
| `crossing_law` (road) | `snpedtest1` (street) | 166 | 52% | (1320, -2464) |
| `der_road` (street) | `der_road2` (street) | 136 | 10% | (10392, -6395) |
| `ys_roadmid` (road) | `ys_roadmidnot` (road) | 98 | 14% | (-3233, 7877) |
| `wb_rd1` (street) | `wb_rd2b` (street) | 89 | 20% | (6066, 9703) |
| `crossing_law` (road) | `vegasroad1_256` (street) | 73 | 36% | (2001, 673) |
| `crossing_law` (road) | `roadnew4_512` (street) | 71 | 7% | (435, -593) |
| `wb_rd1` (street) | `wb_rd4` (street) | 62 | 18% | (16258, 11652) |
| `wb_rd3` (street) | `wb_rd4` (street) | 61 | 10% | (16422, 11618) |
| `pchcrosswalkdark` (street) | `pchroaddark1` (street) | 58 | 0% | (12621, -2998) |
| `cos_hiwaymid_256` (highway) | `cos_hiwaymid_testbv_peachhre` (highway) | 57 | 12% | (11424, -757) |
| `tar_freewyleft` (road) | `tar_freewyright` (road) | 55 | 15% | (-2458, -2520) |
| `lnroadblenddark` (road) | `mountainsfs_dt_road` (road) | 51 | 6% | (14214, -72) |
| `crossing_law2` (street) | `fwroad2` (street) | 46 | 13% | (2117, 4440) |
| `road_argals256hv` (road) | `roadtotowerargalt` (road) | 44 | 14% | (14043, -2316) |
| `wb_rd3` (street) | `wb_rd3d` (road) | 44 | 7% | (16379, 11123) |
| `road_blank256hv` (road) | `road_yellowline256hv` (road) | 39 | 51% | (10434, 5340) |
| `wb_rd1` (street) | `wb_rd3flip` (street) | 38 | 13% | (5899, 9536) |
| `wb_rd1` (street) | `wb_rd3d` (road) | 36 | 14% | (16585, 11028) |
| `crossing_law2` (street) | `fwroadclean` (street) | 35 | 9% | (1446, 5234) |
| `crossing_law` (road) | `roadnew4_256` (road) | 33 | 39% | (9674, -1644) |
| `sg_rodovia1` (road) | `sg_rodovia2` (highway) | 33 | 24% | (14233, 1739) |
| `crossing_law` (road) | `dt_road` (road) | 32 | 53% | (14184, -4722) |
| `ys_roadmid1way` (highway) | `ys_roadmid1waynot` (highway) | 32 | 12% | (-3047, 7889) |
| `road_2line256hv` (street) | `road_blank256hv` (road) | 31 | 65% | (14172, 7299) |
| `pr_hiwayrd2` (highway) | `pr_hiwayrd2a` (highway) | 29 | 21% | (5219, 9258) |
| `crossing_law` (road) | `phx_ctyroad1` (street) | 27 | 11% | (6268, -50) |
| `wb_rd1` (street) | `wb_rd3` (street) | 26 | 8% | (6674, 9746) |
| `road_2line256hv` (street) | `road_yellowline256hv` (road) | 23 | 22% | (11231, 5417) |
| `road_yellowline256hv` (road) | `tar_1line256hv` (road) | 22 | 5% | (8222, 2360) |
| `cos_hiwaymid_256` (highway) | `phx_hiwaymid2` (highway) | 21 | 38% | (5653, 168) |
| `tar_1linefreewy` (road) | `tar_lineslipway` (road) | 21 | 38% | (-352, 578) |
| `dt_road` (road) | `road_yellowline256hv` (road) | 19 | 37% | (10082, 2699) |
| `crossing_law2` (street) | `fwindusroad` (street) | 18 | 11% | (888, 5022) |
| `phx_hiwaymid1` (road) | `phx_hiwaymid2` (highway) | 18 | 0% | (6334, 246) |
| `cos_hiwaymid_256` (highway) | `tar_1line256hv` (road) | 16 | 50% | (1696, -616) |
| `rctarroad` (road) | `roadnew4_512` (street) | 16 | 6% | (343, 4190) |
| `road_blank256hv` (road) | `road_blanktrans128hv` (road) | 16 | 0% | (12583, 8978) |
| `crossing_law2` (street) | `rcroad2` (street) | 15 | 0% | (-1692, 6727) |
| `road_yellowline256hv` (road) | `road_yellowline_white` (highway) | 15 | 13% | (13369, 8984) |
| `cos_hiwaymid_256` (highway) | `phx_hiwaymid1` (road) | 14 | 7% | (6460, 240) |
| `freeway2_las2_dt_road` (road) | `roadtotowerargalt` (road) | 14 | 0% | (14339, -1694) |
| `road_1line256hv128` (highway) | `road_yellowline256hv` (road) | 14 | 7% | (11718, 5872) |
| `road_2line256hv` (street) | `road_yellowline_white` (highway) | 14 | 21% | (12698, 9664) |
| `tar_1linefreewy` (road) | `tar_freewyleft` (road) | 14 | 7% | (654, 2118) |
| `road_1line256hv` (street) | `road_2line256hv` (street) | 13 | 23% | (14652, 6678) |
| `cos_hiwaymid_256` (highway) | `dt_road` (road) | 12 | 33% | (1331, -2368) |
| `cos_hiwaymid_256` (highway) | `hiwaymidlle_256` (road) | 12 | 50% | (1959, -1515) |
| `cos_hiwaymid_256` (highway) | `snpedtest1` (street) | 12 | 33% | (1331, -2230) |
| `fwtarcustom1` (road) | `rctarroad` (road) | 12 | 0% | (-2542, 4898) |
| `road_2line256hv` (street) | `road_whiteline256hv_1` (road) | 12 | 0% | (13303, -676) |
| `roadnew4_512` (street) | `tar_1line256hv` (road) | 12 | 33% | (536, -140) |
| `wb_rd1` (street) | `wb_rd3c` (road) | 12 | 8% | (16602, 11016) |
| `wb_rd3` (street) | `wb_rd3c` (road) | 12 | 17% | (16768, 11598) |
| `crossing_law` (road) | `greyground256` (road) | 11 | 91% | (1969, 703) |
| `rcroad2` (street) | `rcroadclean` (street) | 11 | 0% | (-2162, 6464) |
| `wb_rd2b` (street) | `wb_rd3` (street) | 11 | 0% | (6747, 9249) |
| `cos_hiwaymid_256` (highway) | `road_yellowline256hv` (road) | 10 | 0% | (10444, 5247) |
| `des_dirttrack1` (track) | `tar_1line256hv` (road) | 10 | 90% | (-1364, 2174) |
| `dt_road` (road) | `snpedtest1` (street) | 10 | 20% | (1414, -2286) |
| `mountainsfs_dt_road` (road) | `road_testv2` (road) | 10 | 0% | (10921, -2497) |
| `cos_hiwaymid_256` (highway) | `rctarroad` (road) | 9 | 67% | (-1748, 4907) |
| `newroad256hv` (road) | `road_yellowline256hv` (road) | 9 | 33% | (9069, 5707) |
| `roadnew4_256` (road) | `roadnew4_512` (street) | 9 | 89% | (681, -711) |
| `lnroadblenddark` (road) | `road_whiteline256hv_1` (road) | 8 | 0% | (13455, -2470) |
| `road_1line256hv` (street) | `road_blank256hv` (road) | 8 | 25% | (12886, 7488) |
| `road_yellowline256hv` (road) | `road_yellowline256hv128` (street) | 8 | 0% | (11063, 5716) |
| `road_yellowline256hv` (road) | `roadnew4_512` (street) | 8 | 38% | (9219, 5949) |
| `tar_1line256hv` (road) | `tar_1line256hvblenddrt` (road) | 8 | 75% | (-2011, -2515) |
| `tar_1line256hvblend2` (road) | `tar_1line256hvblenddrt` (road) | 8 | 25% | (-1470, -821) |
| `cos_hiwaymid_256` (highway) | `roadnew4_256` (road) | 7 | 100% | (2310, 325) |
| `crossing_law2` (street) | `fwroad1` (street) | 7 | 14% | (1155, 4976) |
| `dt_road` (road) | `road2_256` (street) | 7 | 43% | (12676, -6008) |
| `road_1line256hv128` (highway) | `road_yellowline256hv128` (street) | 7 | 14% | (12158, 6636) |
| `road_blanktrans128hv` (road) | `road_yellowline256hv` (road) | 7 | 100% | (12705, 8843) |
| `road_whiteline256hv` (highway) | `road_yellowline256hv` (road) | 7 | 14% | (11890, 5000) |
| `road_whiteline256hv` (highway) | `road_yellowline256hv128` (street) | 7 | 29% | (12007, 6332) |
| `roadnew4_256` (road) | `tar_1line256hv` (road) | 7 | 29% | (1284, -604) |
| `tar_1line256hv` (road) | `tar_lineslipway` (road) | 7 | 14% | (-148, 612) |
| `wb_rd3c` (road) | `wb_rd3d` (road) | 7 | 0% | (15881, 11810) |
| `cia_road_blank` (street) | `crossing_law` (road) | 6 | 0% | (10108, 7984) |
| `cos_hiwaymid_256` (highway) | `crossing_law2` (street) | 6 | 17% | (7182, -129) |
| `des_1line256` (road) | `des_dirttrack1` (track) | 6 | 100% | (-293, 3144) |
| `fwroad1` (street) | `rctarroad` (road) | 6 | 100% | (1473, 4049) |
| `phx_ctyroad1` (street) | `phx_hiway` (street) | 6 | 33% | (6418, -226) |
| `pr_hiwayrd2` (highway) | `wb_rd1` (street) | 6 | 0% | (6221, 9265) |
| `road_1line256hv128` (highway) | `road_blank256hv` (road) | 6 | 0% | (10808, 5920) |
| `sf_road5` (street) | `ws_carpark2` (road) | 6 | 100% | (-2566, 583) |
| `sf_road5` (street) | `ws_freeway3` (road) | 6 | 100% | (-1923, -597) |
| `tar_1line256hv` (road) | `zion_road_normal` (road) | 6 | 50% | (4988, 1024) |
| `crossing_law` (road) | `tar_1line256hv` (road) | 5 | 80% | (370, -1155) |
| `crossing_law2` (street) | `hiwaymidlle_256` (road) | 5 | 0% | (2066, 852) |
| `cw2_weeroad1` (road) | `tar_1line256hvblenddrt` (road) | 5 | 100% | (-615, -1238) |
| `dt_road` (road) | `rctarroad` (road) | 5 | 0% | (3048, 4718) |
| `mountainsfs_dt_road` (road) | `road_whiteline256hv_1` (road) | 5 | 20% | (12414, 756) |
| `mountainsfs_dt_road` (road) | `roadtotowerargalt` (road) | 5 | 0% | (11312, -2999) |
| `pr_hiwayrd2a` (highway) | `wb_rd1` (street) | 5 | 0% | (6332, 9265) |
| `rctarroad` (road) | `tar_1line256hv` (road) | 5 | 60% | (48, 3720) |
| `road_yellowline256hv` (road) | `tar_1lineb` (road) | 5 | 20% | (13024, 9413) |
| `sf_junction5` (street) | `ws_freeway3` (road) | 5 | 80% | (-1987, -1018) |
| `tar_1line256hv` (road) | `tar_freewyleft` (road) | 5 | 0% | (5001, 934) |
| `wb_rd3c` (road) | `wb_rd4` (street) | 5 | 0% | (16690, 11595) |
| `cos_hiwaymid_256` (highway) | `rcroad2` (street) | 4 | 0% | (-2304, 7342) |
| `cos_hiwaymid_256` (highway) | `road_whiteline256hv` (highway) | 4 | 0% | (12258, 5930) |
| `crossing_law2` (street) | `phx_hiway` (street) | 4 | 50% | (6748, 728) |
| `cunteroads2.tar_1line256hv` (street) | `road_yellowline256hv` (road) | 4 | 0% | (10337, -4140) |
| `cw2_mountroad` (road) | `cw2_mounttrail` (track) | 4 | 0% | (-2446, -2081) |
| `der_road` (street) | `upt_road` (street) | 4 | 25% | (11552, -6117) |
| `dt_road` (road) | `fwtarcustom1` (road) | 4 | 25% | (4314, 5001) |
| `dt_road` (road) | `tar_1line256hv` (road) | 4 | 25% | (-2204, -989) |
| `freeway2_las2_dt_road` (road) | `mountainsfs_dt_road` (road) | 4 | 25% | (11172, -2010) |
| `freeway2_las2_dt_road` (road) | `road_argals256hv` (road) | 4 | 0% | (11180, -1824) |
| `fwroad1` (street) | `fwroadclean` (street) | 4 | 50% | (1751, 4355) |
| `fwroad2` (street) | `fwroadclean` (street) | 4 | 25% | (1927, 4675) |
| `greyground256` (road) | `vegasroad1_256` (street) | 4 | 100% | (1877, 703) |
| `newroad256hv` (road) | `road_1line256hv128` (highway) | 4 | 0% | (12275, 7041) |
| `pchroaddark1` (street) | `ws_freeway3` (road) | 4 | 25% | (12444, -2642) |
| `road_argals256hv` (road) | `road_whiteline256hv_1` (road) | 4 | 0% | (13443, -2801) |
| `sw_farmroad01` (road) | `tar_1line256hv` (road) | 4 | 100% | (-68, -186) |
| `tar_1line256hvblenddrt` (road) | `tar_freewyleft` (road) | 4 | 25% | (-1874, -2692) |
| `alo_bridgeroad2` (road) | `der_road` (street) | 3 | 67% | (10730, -5040) |
| `cos_hiwaymid_testbv_peachhre` (highway) | `roads_lahills_snpedtest1` (road) | 3 | 0% | (11824, -547) |
| `cunteroads2.tar_1line256hv` (street) | `dt_road` (road) | 3 | 67% | (13851, -3552) |
| `cunteroads2.tar_1line256hv` (street) | `tar_1line256hv` (road) | 3 | 100% | (9400, -404) |
| `cunteroads2.tar_1line256hv` (street) | `tar_1line256hvblenddrtdot` (road) | 3 | 33% | (7654, 5630) |
| `des_1line256` (road) | `tar_1line256hv` (road) | 3 | 33% | (-149, 3338) |
| `dt_road` (road) | `road_yellowline256hv128` (street) | 3 | 67% | (14220, -6549) |
| `fwtarcustom1` (road) | `tar_1line256hv` (road) | 3 | 100% | (2676, 4142) |
| `hiwaymidlle_256` (road) | `road_yellowline256hv` (road) | 3 | 100% | (9312, -869) |
| `pr_hiwayrd2` (highway) | `upt_road` (street) | 3 | 100% | (9826, 8778) |
| `road2_256` (street) | `road_yellowline256hv128` (street) | 3 | 33% | (11631, -10582) |
| `road2_256` (street) | `tar_1line256hv` (road) | 3 | 33% | (14162, -8743) |
| `road_2line256hv` (street) | `road_blanktrans128hv` (road) | 3 | 100% | (13182, 9248) |
| `road_argals256hv` (road) | `road_testv2` (road) | 3 | 0% | (13698, -1589) |
| `road_argals256hv` (road) | `roads_lahills_snpedtest1` (road) | 3 | 33% | (10808, 608) |
| `road_testv2` (road) | `roads_lahills_snpedtest1` (road) | 3 | 0% | (13580, -1576) |
| `road_yellowline256hv` (road) | `roadnew4_256` (road) | 3 | 0% | (9389, -1609) |

**Textures made for a change of surface:** `tar_1line256hvtodirt` and `des_roadedge1` (tar to dirt), `tar_1line256hvblenddrt` (tar with dirt edges), `roadyellowgrassblend` and `roadnjgrassblend` (road to grass), `road_blanktrans128hv`, `rcroadtrans`, `vegasroad2totar`, `hiwayend_256`, `dirttracksgrass256tosnow` (dirt to snow). Repeat none of these along a road: they are for one piece only.
