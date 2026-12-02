import json
import sqlite3
import struct
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE / "tools"))
from pe_asset_geometry import mesh_metadata, road_sections
from pe_asset_registry import (adjacent_modules, build_registry, catalogue_path, classify, inspect_profile,
                               open_registry, save_correction, search_assets, style_reports)
from pe_world_formats import FormatError
from pe_world_index import SCHEMA, WORLD_SCHEMA
from test_world_inspector import chunk


def road_mesh(invalid=False):
    vertices = ((0,0,0),(20,0,0),(20,8,1),(0,8,1))
    triangles = ((1,0,0,9 if invalid else 2),(2,0,0,3))
    body = struct.pack("<4I",0,2,len(vertices),1)
    body += b"".join(struct.pack("<4H",*face) for face in triangles)
    body += struct.pack("<4f2I",0,0,0,22,1,0)
    body += b"".join(struct.pack("<3f",*v) for v in vertices)
    frame = struct.pack("<I12fi4x",1,1,0,0,0,1,0,0,0,1,0,0,0,-1)
    materials = chunk(8,chunk(7,chunk(6,chunk(2,b"asphalt\0"))))
    clump = chunk(14,chunk(1,frame)) + chunk(26,chunk(15,chunk(1,body)+materials))
    return chunk(16,clump+chunk(20,chunk(1,struct.pack("<4I",0,0,0,0))))


class GeometryTests(unittest.TestCase):
    def test_geometry_sections_and_material(self):
        result = mesh_metadata(road_mesh(), True, True)
        self.assertEqual(result["counts"]["triangles"],2)
        self.assertEqual(result["textures"],["asphalt"])
        self.assertEqual(result["bounds"],(0,0,0,20,8,1))
        # Excess end roll blocks automatic sockets while retaining geometry evidence.
        self.assertIsNone(result["sockets"])
        faces = [((0,0,0),(20,0,2),(20,8,2)),((0,0,0),(20,8,2),(0,8,0))]
        ends = road_sections(faces)
        self.assertEqual([s["width"] for s in ends],[8,8])
        self.assertEqual(ends[1]["position"],[20,4,2])
        self.assertIsNone(road_sections(faces+[tuple((x,y,z+10) for x,y,z in f) for f in faces]))

    def test_invalid_triangle_fails_bounded_decode(self):
        with self.assertRaisesRegex(FormatError,"index exceeds"):
            mesh_metadata(road_mesh(invalid=True), True)

    def test_classification_uses_geometry_and_authored_use(self):
        self.assertEqual(classify("district",None,{},(0,0,0,12,12,40),
                                  "objs","building",5,False)[:3],("building","high-rise","medium"))
        self.assertEqual(classify("house",None,{},None,"cars","other",0,False)[:2],
                         ("population","vehicle"))
        self.assertEqual(classify("pumpfirescape","housing",{},(0,0,0,9,5,9),
                                  "objs","building",1,False)[:2],("environment","decorative"))


class RegistryTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.workspace = Path(temporary)
        (self.workspace/"game").mkdir()
        (self.workspace/"analysis").mkdir()
        self.index = self.workspace/"analysis/index.sqlite"
        self.path = catalogue_path(self.workspace,self.index)
        model = self.workspace/"game/road_curve.dff"
        model.write_bytes(road_mesh())
        with closing(sqlite3.connect(self.index)) as db, db:
            db.executescript(SCHEMA+WORLD_SCHEMA+"PRAGMA user_version=1;")
            db.executemany("INSERT INTO asset VALUES(?,?,?,?,?,?,?,?,?)", (
                (1,"game/road_curve.dff",None,None,0,model.stat().st_size,".dff","road_curve",0),
                (2,"game/synthetic.ide",None,None,0,123,".ide","synthetic",0),
                (3,"game/synthetic.ipl",None,None,0,125,".ipl","synthetic",0),
                (4,"game/alternate.img","road_curve.dff",8,2048,4096,".dff","road_curve",1),
            ))
            db.execute("INSERT INTO ide VALUES(1,2,17,'objs',300,'road_curve','null','definition')")
            db.execute("INSERT INTO model_binding VALUES(1,1,1,NULL,NULL,32,?,'road','null')",
                       ('{"ide":[1],"dff":[1,4],"txd":[],"col":[]}',))
            db.execute("""INSERT INTO placement(
                       id,asset_id,source_slot,model_id,authored_name,flags,interior,x,y,z,qx,qy,qz,qw,
                       lod_index,binding_id,is_lod) VALUES(4,3,0,300,'road_curve',0,0,2,2,0,0,0,0,1,-1,1,0)""")
            db.execute("INSERT INTO placement_spatial VALUES(4,2,22,2,10)")
            db.execute("""INSERT INTO zone(id,line,code,type,region,minx,miny,minz,maxx,maxy,maxz)
                       VALUES(1,1,'SYN',3,1,0,0,-5,50,50,5)""")

    def test_incremental_and_snapshot_validated_corrections(self):
        first = build_registry(self.workspace,self.index)
        self.assertEqual(first["decoded_meshes"],1)
        self.assertTrue(build_registry(self.workspace,self.index)["reused_catalogue"])
        with closing(open_registry(self.path,self.index)) as db:
            profiles = search_assets(db,"300")
            key = profiles[0]["key"]
            result = inspect_profile(db,key)
            self.assertEqual(len(result["alternatives"]["models"]),2)
            self.assertIsNone(result["collision"]["source"])
            self.assertEqual(result["usage"]["zones"][0]["count"],1)
            self.assertEqual(style_reports(db)[0]["zone"],"SYN")
        sockets = [{"position":[0,4,0],"direction":[-2,0],"width":8},
                   {"position":[20,4,1],"direction":[3,0],"width":8}]
        save_correction(self.path,self.index,key,"road","straight",sockets,"surveyed render ends")
        with closing(open_registry(self.path,self.index)) as db:
            rows = search_assets(db,"300",subtype="straight",road_width=8,heading=0)
            self.assertEqual([p["key"] for p in rows],[key])
            self.assertEqual(inspect_profile(db,key)["road"]["length"],20)
            self.assertEqual(adjacent_modules(db,key,0)[0]["rotation_degrees"],0)
            rows = search_assets(db,"300",road_width=12,include_rejected=True)
            self.assertFalse(rows[0]["matches"])
            self.assertIn("10 percent",rows[0]["rejected_because"][0])
        with closing(sqlite3.connect(self.index)) as index, index:
            index.execute("INSERT INTO meta VALUES('extra','new index content')")
        with self.assertRaisesRegex(ValueError,"changed"):
            with closing(open_registry(self.path,self.index)):
                pass
        updated = build_registry(self.workspace,self.index)
        self.assertEqual((updated["decoded_meshes"],updated["cached_meshes"]),(0,1))
        with closing(open_registry(self.path,self.index)) as db:
            self.assertTrue(inspect_profile(db,key)["correction"]["active"])

    def test_bad_fit_and_invalid_manual_correction(self):
        build_registry(self.workspace,self.index)
        with closing(open_registry(self.path,self.index)) as db:
            key = search_assets(db,"300")[0]["key"]
            with self.assertRaises(ValueError):
                search_assets(db,plot=[float("nan"),10])
        with self.assertRaisesRegex(ValueError,"two sockets"):
            save_correction(self.path,self.index,key,None,None,[{}],"invalid")

    def test_source_change_requires_new_observation_snapshot(self):
        build_registry(self.workspace,self.index)
        model = self.workspace/"game/road_curve.dff"
        model.write_bytes(road_mesh(invalid=True))
        with self.assertRaisesRegex(ValueError,"sources changed"):
            build_registry(self.workspace,self.index)
        with closing(open_registry(self.path,self.index)) as registry:
            row = inspect_profile(registry,search_assets(registry,"300")[0]["key"])
            self.assertEqual(row["geometry"]["counts"]["triangles"],2)
        with closing(sqlite3.connect(self.index)) as index, index:
            index.execute("INSERT INTO meta VALUES('changed','re-indexed')")
        self.assertEqual(build_registry(self.workspace,self.index)["decoded_meshes"],1)
        with closing(open_registry(self.path,self.index)) as registry:
            row = inspect_profile(registry,search_assets(registry,"300")[0]["key"])
            self.assertIn("triangle index exceeds",row["geometry"]["diagnostics"][0])

    def test_plot_query_rejects_barrier_sized_envelope(self):
        build_registry(self.workspace,self.index)
        with closing(sqlite3.connect(self.path)) as db, db:
            key, raw = db.execute("SELECT key,detail FROM profile").fetchone()
            detail = json.loads(raw)
            detail.update(category="building", subtype="residential", dimensions=[12,1,1])
            db.execute("""UPDATE profile SET category='building', subtype='residential',
                       width=12,depth=1,height=1,detail=? WHERE key=?""",(json.dumps(detail),key))
        with closing(open_registry(self.path,self.index)) as registry:
            self.assertEqual(search_assets(registry,plot=[24,28]),[])
            rejected = search_assets(registry,plot=[24,28],include_rejected=True)[0]
            self.assertIn("two-unit minimum",rejected["rejected_because"][0])


if __name__ == "__main__":
    unittest.main()
