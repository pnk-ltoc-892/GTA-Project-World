import json
import sqlite3
import struct
import sys
import unittest
from contextlib import closing
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(WORKSPACE/"tools"))
from pe_asset_registry import dump
from pe_road_geometry import col_triangles, sections
from pe_road_network import (SCHEMA, add_intent, add_proposal, publish, review, target_graph,
                             validate_paths, validate_target)
from pe_road_raster import chains, thin
from pe_road_topology import BoundsGrid, components, neighbors, proposals, segment_index
from pe_world_formats import FormatError
from pe_world_index import SCHEMA as INDEX_SCHEMA, WORLD_SCHEMA


class SurfaceTests(unittest.TestCase):
    def test_bounded_col3_triangle_record(self):
        header = bytearray(120)
        vertices = struct.pack("<12h",0,0,0,1280,0,0,1280,1024,0,0,1024,0)
        faces = struct.pack("<3H2B",0,1,2,1,255)+struct.pack("<3H2B",0,2,3,1,255)
        struct.pack_into("<4sI22sH",header,0,b"COL3",len(header)+len(vertices)+len(faces)-8,b"ramp",4)
        struct.pack_into("<H",header,76,2)
        struct.pack_into("<2I",header,96,len(header)-4,len(header)+len(vertices)-4)
        record = header+vertices+faces
        triangles = col_triangles(b"prefix"+record,6,"ramp")
        self.assertEqual(triangles[0][2],(10,8,0))
        sockets = [{"position":[0,4,0],"width":8},{"position":[10,4,0],"width":8}]
        self.assertEqual(sections(sockets,triangles,triangles),(True,True,18))
        self.assertEqual(sections(sockets,triangles,triangles[:1]),(True,False,18))
        with self.assertRaisesRegex(FormatError,"COL2/COL3"):
            col_triangles(record[:-1],0,"ramp")


class ScreeningTests(unittest.TestCase):
    def test_face_to_face_components_and_water(self):
        nodes = {1:(0,0,0),2:(10,0,0),3:(20,0,0),4:(45,0,0),5:(55,0,0),6:(65,0,0),
                 7:(0,10,8),8:(10,10,8),9:(20,10,8)}
        edges = {(1,2),(2,3),(4,5),(5,6),(7,8),(8,9)}
        weak,_,_ = neighbors(nodes,edges)
        member,sizes = components(weak)
        segments,grid = segment_index(nodes,edges)
        water = {3:[(30,-3),(35,-3),(35,3),(30,3)]}
        water_grid = BoundsGrid(20)
        water_grid.add((30,-3,35,3),3)
        candidates = list(proposals(nodes,weak,member,sizes,segments,grid,water,water_grid))
        self.assertEqual([(a,b) for a,b,_,_ in candidates],[(3,4)])
        self.assertEqual(candidates[0][-1]["water_polygons"],[3])

    def test_skeleton_connectivity(self):
        mask = {(x,y) for x in range(11) for y in range(3)}
        skel = thin(mask)
        self.assertTrue(skel and len(skel)<len(mask))
        self.assertEqual(len(list(chains(skel))),1)
        path = list(chains({(x,0) for x in range(5)}|{(2,y) for y in range(3)}))
        self.assertEqual(len(path),3)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.world = self.enterContext(closing(sqlite3.connect(":memory:")))
        self.world.row_factory = sqlite3.Row
        self.world.executescript(INDEX_SCHEMA+WORLD_SCHEMA)
        self.world.executemany("INSERT INTO node VALUES(?,0,?,1,?,?,?,0)",
            [(i,i,x,y,z) for i,x,y,z in ((1,0,0,0),(2,10,0,0),(3,40,0,0),(4,50,0,0))])
        self.world.executemany("INSERT INTO node_link VALUES(?,?)",[(1,2),(2,1),(3,4),(4,3)])
        self.db = self.enterContext(closing(sqlite3.connect(":memory:")))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        hierarchy = json.loads((WORKSPACE/"config/road_hierarchy.json").read_text(encoding="utf-8"))
        stats = {"basis":"test","hierarchy":hierarchy,"vehicle_directed_edges":4,
                 "anchors":{"1":{"anchor":1},"2":{"anchor":4}}}
        self.db.executemany("INSERT INTO road_meta VALUES(?,?)",
                            [("report",dump(stats)),("basis","test"),("snapshot","fixture")])

    def test_approved_graph_preserves_base_and_revision(self):
        self.assertEqual(validate_target(self.db,self.world)["weak_components"],2)
        with self.assertRaisesRegex(ValueError,"intentional isolation"):
            publish(self.db,self.world,"unconnected test",{})
        row = add_proposal(self.db,self.world,2,3,None,"matched test anchors")
        with self.assertRaisesRegex(ValueError,"requires direction"):
            review(self.db,self.world,row["id"],"accepted","missing width and direction")
        review(self.db,self.world,row["id"],"accepted","checked both ways",
               direction="both",road_class="residential",width=8)
        pub = publish(self.db,self.world,"approved synthetic revision",{})["publication"]
        approved = target_graph(self.db,self.world,pub)
        self.assertEqual(approved["validation"]["weak_components"],1)
        self.assertEqual(approved["validation"]["target_directed_edges"],6)
        self.assertEqual(len(approved["edges"]),6)
        self.assertEqual(approved["repairs"][0]["constraints"]["min_corridor_width"],8)
        review(self.db,self.world,row["id"],"rejected","subsequent review")
        self.assertEqual(target_graph(self.db,self.world,pub),approved)
        self.assertEqual(len(target_graph(self.db,self.world)["edges"]),4)

    def test_grade_separation_and_t_junction(self):
        at_grade = [(2,5,-5,0),(3,5,0,0)]
        separate = [[5,-5,10],[5,5,10]]
        conflicts = validate_paths(self.world,[("t",(2,3),[list(p[1:]) for p in at_grade])])
        self.assertIn("without a shared junction",conflicts[0])
        self.assertEqual(validate_paths(self.world,[("over",(2,3),separate)]),[])

    def test_intended_correction_keeps_source(self):
        raster = add_intent(self.db,[[0,0,None],[1,1,None]],"traced candidate")
        corrected = add_intent(self.db,[[0,0,None],[2,2,None]],"followed clearer edge",raster["id"])
        self.assertEqual(corrected["adjusts"],raster["id"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM road_authored").fetchone()[0],2)


if __name__=="__main__":
    unittest.main()
