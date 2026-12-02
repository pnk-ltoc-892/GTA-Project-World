from pathlib import Path
import sys
import unittest

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE/"tools"))

from pe_terrain_engine import area
from pe_urban import build, fixture, read_json, survey
from pe_urban_engine import BuildingPlacementEngine, GroundSurface
from pe_urban_geometry import CityBlockExtractor, LocalStreetPlanner, ParcelGenerator, overlaps, rect, subtract


class UrbanGeometryTests(unittest.TestCase):
    def test_concave_exclusion_keeps_disjoint_area_and_a_hole(self):
        extent = rect(0,0,20,20)
        reserve = ((4,4),(11,4),(11,7),(7,7),(7,12),(4,12))
        remainder = subtract([extent],reserve)
        self.assertAlmostEqual(sum(map(area,remainder))+area(reserve),area(extent))
        self.assertTrue(all(not overlaps(r,reserve) for r in remainder))
        self.assertFalse(any(overlaps(a,b) for i,a in enumerate(remainder) for b in remainder[:i]))

    def test_perimeter_spur_and_grade_separation(self):
        def road(key,points,level=0):
            return {"id":key,"points":[(*p,level*8) for p in points],
                    "width":4,"sidewalk":1,"level":level}
        layout = [road("perimeter",[(0,0),(15,0),(30,0),(30,25),(0,25),(0,0)]),
                  road("cul-de-sac",[(15,0),(15,10)]),
                  road("bridge",[(-5,15),(35,15)],1)]
        planner = LocalStreetPlanner()
        boundary = rect(-1,-1,31,26)
        blocks = CityBlockExtractor().extract(planner.import_layout(layout),boundary)
        self.assertEqual(len(blocks),1)
        self.assertEqual(area(blocks[0]["polygon"]),750)
        self.assertNotIn("cul-de-sac", {f["edge"] for f in blocks[0]["frontages"]})
        with self.assertRaisesRegex(ValueError,"lacks a shared node"):
            CityBlockExtractor().extract(planner.import_layout([
                *layout[:2],road("bad",[(3,6),(27,6)])
            ]),boundary)

    def test_all_planner_patterns_connect_to_the_entrance(self):
        planner = LocalStreetPlanner()
        layouts = []
        for pattern in ("grid","irregular","suburban","industrial","mixed"):
            streets = planner.propose([0,0,100,130],pattern,30,(45,0),z=5,width=6,sidewalk=2)
            entrance = streets[0]
            self.assertEqual(entrance["points"][0],(45,0,5))
            self.assertTrue(all(set(road["points"]) & set(entrance["points"]) for road in streets[1:]))
            layouts.append(tuple(tuple(road["points"]) for road in streets))
        self.assertNotEqual(layouts[0],layouts[1])
        self.assertNotEqual(layouts[0],layouts[2])

    def test_fixture_parcels_have_frontage_and_preserve_reserves(self):
        cfg = read_json(WORKSPACE/"config/urban_cottonmouth.json")
        roads,_,extent = fixture(cfg)
        block = CityBlockExtractor().extract(roads,extent)[0]
        barriers = [{"polygon":p} for road in roads for p in road["reserved"]]+[{"polygon":cfg["open_space"]}]
        parcels,open_land,available = ParcelGenerator().subdivide(block,barriers,cfg["parcel_defaults"],"south")
        self.assertEqual(len(parcels),3)
        self.assertTrue(all(p["street"]=="south" and p["frontage"][0][1]==10 for p in parcels))
        self.assertAlmostEqual(sum(map(area,available)),
                               sum(area(p["polygon"]) for p in parcels+open_land))
        self.assertTrue(all(not overlaps(p["polygon"],b["polygon"]) for p in parcels for b in barriers))

    def test_building_respects_pivot_and_rejects_a_ground_hole(self):
        ground = [((0,0,5),(30,0,5),(30,30,5)),((0,0,5),(30,30,5),(0,30,5))]
        asset = {"name":"fixture","id":42,"key":"test","footprint":rect(3,-2,12,6),"base":-4}
        parcel = {"key":"plot","inward":(0,1),"frontage":[(0,0),(25,0)],"buildable":rect(3,3,22,22)}
        fitted = BuildingPlacementEngine().place(parcel,asset,GroundSurface(ground,ground),.1)
        self.assertEqual(fitted["position"][2],9)
        self.assertAlmostEqual(fitted["setback"],3)
        with self.assertRaisesRegex(ValueError,"hole"):
            BuildingPlacementEngine().place(parcel,asset,GroundSurface(ground,ground[:1]),.1)


@unittest.skipUnless((WORKSPACE/"analysis/project_eagle_world.sqlite").is_file() and
                     (WORKSPACE/"analysis/asset_registry.sqlite").is_file() and
                     (WORKSPACE/"analysis/world_builder.sqlite").is_file(),
                     "requires the local private world and asset snapshots")
class InstalledUrbanTests(unittest.TestCase):
    def test_seeded_calibration_export_and_lock(self):
        index = WORKSPACE/"analysis/project_eagle_world.sqlite"
        first,scene,bundle = build(WORKSPACE,index)
        second,_,rebuilt = build(WORKSPACE,index)
        self.assertEqual(bundle,rebuilt)
        self.assertEqual(first["manifest_sha256"],second["manifest_sha256"])
        self.assertEqual((first["parcels"],first["placements"],first["distinct_assets"]),(3,3,3))
        self.assertTrue(all({r["role"] for r in p["reservations"]}=={"front approach","back garden"}
                            for p in scene["blocks"][0]["parcels"]))
        self.assertIn(b'"deployable":false',bundle["manifest.json"])
        self.assertTrue(all("gta.dat" not in p for p in bundle))
        placed = scene["placements"][0]
        _,locked,_ = build(WORKSPACE,index,seed=913,density=0,revision=scene,lock=[placed["parcel"]])
        self.assertEqual(locked["placements"],[placed])
        with self.assertRaisesRegex(ValueError,"matching source"):
            build(WORKSPACE,index,revision={**scene,"index_sha256":"stale"},lock=[placed["parcel"]])

    def test_cm02_is_protected_until_developable_area_is_reviewed(self):
        result = survey(WORKSPACE,WORKSPACE/"analysis/project_eagle_world.sqlite")
        self.assertEqual(result["zone"]["code"],"CM02")
        self.assertEqual(result["developable_polygons"],[])
        self.assertGreater(result["surface_samples"]["counts"]["ground contact"],0)
        self.assertGreater(result["surface_samples"]["counts"]["protected road"],0)
