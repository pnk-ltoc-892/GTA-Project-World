from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from pe_world_build import WorldBuild, compile_plan, encoded
from pe_world_build_export import validate, pack_model, archive_batch, construction_scope, stable_ids
from pe_prototype_formats import validate_buffers
from pe_world_build_geometry import Survey, city_job, road_job, terrain_job


class ModelPoolTest(unittest.TestCase):
    def test_extension_preserves_reservations_and_skips_stock(self):
        import sqlite3
        from types import SimpleNamespace
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript('CREATE TABLE ide(model_id); CREATE TABLE placement(model_id);'
                         'INSERT INTO ide VALUES(8); INSERT INTO placement VALUES(9);')
        world=SimpleNamespace(stock=True,db=db,_world=db,budget=dict(model_id_range=[12,12]))
        self.assertEqual(stable_ids(world,['original']),{'original':12})
        with self.assertRaisesRegex(ValueError,'exhausted'):
            stable_ids(world,['next'])
        world.budget.update(supplemental_model_ids=[8,11],reserved_model_ids=[10])
        self.assertEqual(stable_ids(world,['original','next']),{'original':12,'next':11})
        self.assertEqual(stable_ids(world,['next']),{'next':11})
        world.budget.update(supplemental_model_ids=[8,12])
        with self.assertRaisesRegex(ValueError,'precede'):
            stable_ids(world,['next'])


def box(x,y,u,v):
    return [(x,y),(u,y),(u,v),(x,v)]


def ground(x,y,u,v,z=0):
    a,b,c,d = [(*p,z) for p in box(x,y,u,v)]
    return [(a,b,c),(a,c,d)]


BUDGET = dict(evidence="offline test bounds",faces_per_model=1000,tile=32,instances_per_ipl=200,
              models_per_archive=16,archive_bytes=1000000,img_slots=16,ipl_slots=16,
              generated_models=200,generated_instances=300,model_id_range=[55000,55500])
MATERIAL = dict(texture="tex",dictionary="dict",draw_distance=120,surface=0)


class MultiRegion(unittest.TestCase):
    def test_road_clearing_replays_serialized_edges(self):
        from collections import Counter
        from pe_terrain_engine import area
        footprint = box(0,0,240,120)
        survey = Survey(dict(approval="test",complete=[footprint]))
        road = road_job(dict(centerline=[[9,20,5],[111,57,5],[226,99,5]],width=9,
                             material=MATERIAL),survey,BUDGET)
        spec = dict(polygons=[footprint],fit_serialized_road=True,spacing=12,material=MATERIAL,
                    profile=dict(datum=[0,0],plane=[5,0,0],max_slope=.08))
        terrain = terrain_job(spec,survey,[road],BUDGET)
        self.assertEqual(terrain,terrain_job(spec,survey,[road],BUDGET))
        faces = [f for result in (road,terrain) for _,_,fs in result["meshes"] for f in fs]
        self.assertAlmostEqual(sum(map(area,faces)),240*120)
        edges = Counter((a,b) for face in faces for a,b in zip(face,(*face[1:],face[0])))
        for (a,b),count in edges.items():
            self.assertEqual(count,1)
            if not edges[b,a]:
                self.assertTrue(a[0]==b[0] and a[0] in (0,240) or a[1]==b[1] and a[1] in (0,120))
        wet = Survey(dict(approval="test",complete=[footprint],water=[box(1,1,5,5)]))
        with self.assertRaisesRegex(ValueError,"clearing"):
            terrain_job(spec,wet,[road],BUDGET)

    def test_scope_cannot_promote_a_preview(self):
        from types import SimpleNamespace
        preview,_ = construction_scope(SimpleNamespace(plan={}))
        self.assertFalse(preview["full_world_complete"])
        _,findings = construction_scope(SimpleNamespace(plan={"coverage_release":{"kind":"world"}}))
        self.assertTrue(findings)

    def test_batch_resume_and_serialized_collision_on_two_regions(self):
        with TemporaryDirectory() as directory, ExitStack() as stack:
            folder = Path(directory)
            def put(filename,value):
                body = encoded(value)
                (folder/filename).write_bytes(body)
                return sha256(body).hexdigest()
            road = [[12000,4,0],[12016,4,0],[12032,4,0]]
            graph = dict(validation={"intentional_isolation":{"14":"isolated"}},
                         edges=[{"from":"1","to":"2","centerline":road[:2]},
                                {"from":"2","to":"3","centerline":road[1:]}])
            survey1 = dict(approval="test",complete=[box(12000,0,12032,20)])
            survey2 = dict(approval="test",complete=[box(-7150,-7000,-7100,-6950)],
                           water=[box(-7130,-7000,-7120,-6990)])
            regions = {name:{"survey":name+".json","sha256":put(name+".json",s)}
                       for name,s in (("east",survey1),("west",survey2))}
            def land(name,xy,boundary):
                return dict(id=name,kind="terrain",region=name,approval="test",polygons=[boundary],
                            spacing=4,material=MATERIAL,profile=dict(plane=[0,0,0],datum=xy,max_slope=.3))
            plan = dict(schema=1,approval="offline",budget=BUDGET,regions=regions,
                        graph={"path":"graph.json","sha256":put("graph.json",graph)},
                        jobs=[land("east",[12000,0],box(12000,8,12032,20)),
                              land("west",[-7150,-7000],box(-7150,-7000,-7100,-6950))],
                        road_rules=[dict(id="main",region="east",boundary=survey1["complete"][0],
                                         job=dict(width=4,approval="test",material=MATERIAL))])
            put("plan.json",plan)
            world = WorldBuild(folder,folder/"plan.json",folder/"state",stack,strict_sources=False)
            world.generate("region","east")
            self.assertEqual(world.result("west")[0],"pending")
            with patch("pe_world_build.terrain_job",side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    world.generate()
            self.assertEqual(world.result("west")[0],"pending")
            world = WorldBuild(folder,folder/"plan.json",folder/"state",stack,strict_sources=False)
            first = world.result("east")[1]
            report = world.generate()
            self.assertEqual(report["unassigned_edges"],0)
            self.assertTrue(validate(world)["valid"],validate(world)["findings"])
            self.assertEqual(first,world.result("east")[1])
            self.assertEqual(world.generate()["jobs"]["west"]["status"],"done")
            west = world.result("west")[1]
            self.assertAlmostEqual(west["area"]["generated"],2400)
            self.assertGreater(len(west["meshes"]),1)
            _,origin,faces = west["meshes"][0]
            model,render,collision = pack_model("pe_test",55000,origin,faces,MATERIAL)
            archive = archive_batch([(model,render,collision)],"pe_test.col")
            self.assertEqual(validate_buffers(archive,[model],"pe_test.col")[0]["max_contact_delta"],0)
            world.generate("region","west",force=True)
            self.assertEqual(west,world.result("west")[1])
            self.assertEqual(first,world.result("east")[1])

    def test_road_gap_and_existing_attachments(self):
        surfaces = ground(0,-2,10,2)+ground(20,-2,30,2)
        survey = Survey(dict(approval="test",complete=[box(0,-3,30,3)],
                             road=dict(render=surfaces,collision=surfaces)))
        road = road_job(dict(centerline=[[0,0,0],[30,0,0]],width=4,material=MATERIAL),survey,BUDGET)
        self.assertFalse(road["unresolved"])
        self.assertEqual(road["intervals"],{"missing":5,"retained":10})
        empty = Survey(dict(approval="test",complete=[]))
        self.assertTrue(road_job(dict(centerline=[[0,0,0],[30,0,0]],width=4,material=MATERIAL),empty,BUDGET)["unresolved"])
        irregular = ground(0,-2,11,2)+ground(19,-2,30,2)
        survey = Survey(dict(approval="test",complete=[box(0,-3,30,3)],
                             road=dict(render=irregular,collision=irregular)))
        partial = road_job(dict(centerline=[[0,0,0],[30,0,0]],width=4,material=MATERIAL),survey,BUDGET)
        self.assertFalse(partial["unresolved"])
        self.assertEqual(partial["intervals"]["partial"],2)

    def test_isolation_rejects_a_corridor_crossing(self):
        scope = box(0,-5,30,5)
        survey = Survey(dict(approval="test",complete=[scope],isolation=[box(10,-5,20,5)]))
        road = dict(centerline=[[0,0,0],[30,0,0]],width=4,material=MATERIAL)
        with self.assertRaisesRegex(ValueError,"intentionally isolated"):
            road_job(road,survey,BUDGET)

    def test_world_space_multi_building_selection(self):
        x,y = -11000,3800
        boundary = box(x,y,x+100,y+60)
        r = [(a,b,0) for a,b in box(x+3,y+3,x+97,y+57)]
        streets = [{"id":str(i),"width":4,"level":0,"sidewalk":1,"points":[a,b]}
                   for i,(a,b) in enumerate(zip(r,r[1:]+r[:1]))]
        surface = ground(x,y,x+100,y+60)
        survey = Survey(dict(approval="test",complete=[boundary],terrain=dict(render=surface,collision=surface),
                             road=dict(render=surface,collision=surface)))
        spec = dict(id="city",boundary=boundary,streets=streets,max_instances=50,seed=5,
                    scoring=dict(fit=1,style=1,repeat=.1,variation=.1))
        style = dict(id="low-rise",min_width=14,max_width=28,plot_width=22,min_depth=10,max_depth=22,
                     front_setback=3,rear_setback=2,side_setback=2,min_height=2,max_height=20,
                     max_repeat=10,max_ground_relief=.12,density=1)
        stock = [dict(key="asset",id=1,name="stock",height=4,footprint=box(-3,-4,3,4),base=0,style_usage=3)]
        a = city_job(spec,survey,[],style,stock)
        self.assertGreater(len(a["placements"]),1)
        self.assertEqual(a,city_job(spec,survey,[],style,stock))
