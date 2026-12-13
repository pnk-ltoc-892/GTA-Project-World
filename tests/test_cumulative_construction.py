from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from pe_cumulative_construction import validate_surface, supersede
from pe_road_construction import pavement_edge
from pe_road_approach import stock_attachment
from pe_interior_release import terrain_identities
from pe_interior_terrain import piece_bounds, placement_key, quarter_heights
from pe_terrain_material_contacts import render_uv
from pe_terrain_material_release import bind_styles
from pe_world_build_export import instances,pack_model
from pe_terrain_join import fit_terrain


def rectangle(x,y,u,v):
    a,b,c,d = ((x,y,0),(u,y,0),(u,v,0),(x,v,0))
    return [(a,b,c),(a,c,d)]


class CumulativeConstruction(unittest.TestCase):
    def test_material_change_targets_one_instance_of_shared_model(self):
        a,b=(31.25,31.25,9.),(93.75,31.25,9.)
        files={"tiles.ipl":instances([dict(position=p,quaternion=(0,0,0,1),id=55002,name="shared") for p in (a,b)])}
        roster={str(placement_key(*a[:2])):dict(position=list(a),parent_model="shared",id=55003,model="regional")}
        self.assertEqual(bind_styles(files,roster),{"shared":1,"regional":1})
        applied=dict(files)
        bind_styles(files,roster)
        self.assertEqual(files,applied)
        changed={**next(iter(roster.values())),"position":list(b)}
        with self.assertRaises(ValueError):
            bind_styles(files,{next(iter(roster)):changed})

    def test_regional_uv_survives_dff_origin_and_axis_reversal(self):
        origin=(1000,400,0)
        uv=((.1,.02,-78),(.01,-.1,12))
        material=dict(texture="grass",dictionary="local",draw_distance=150,surface=10)
        _,payload,_=pack_model("field",55001,origin,rectangle(1000,400,1020,420),material,uv_transform=uv)
        for _,decoded in render_uv(payload,lambda p:tuple(a+b for a,b in zip(origin,p))):
            for got,want in zip(decoded,uv):
                for x,y in zip(got,want):
                    self.assertAlmostEqual(x,y,places=3)

    def test_crossing_parent_rail_creates_one_closed_surface(self):
        old = rectangle(0,0,10,10)
        addition = rectangle(5,3,16,7)
        retained,sliced = fit_terrain(old,addition)
        faces = [f for group in retained+sliced for f in group]
        # The overlay starts inside the old rectangle, passes through its
        # diagonal and exits its east boundary. Both layers share all new cuts.
        self.assertEqual(validate_surface([("joined",None,faces,None)],124),124)
        self.assertEqual((retained,sliced),fit_terrain(old,addition))
        with self.assertRaises(ValueError):
            validate_surface([("missing face",None,faces[1:],None)],124)

    def test_oriented_pavement_edge_requires_both_sides_of_alignment(self):
        faces = rectangle(0,-3,10,3)
        self.assertEqual(pavement_edge(faces,(0,0,0),(1,0),half_width=4),[(0,-3,0),(0,3,0)])
        with self.assertRaises(ValueError):
            pavement_edge(faces,(0,4,0),(1,0),half_width=8)

    def test_graph_endpoint_inside_stock_pavement_uses_the_exterior_edge(self):
        faces = rectangle(0,-5,15,5)
        rail,details = stock_attachment({"render":faces,"collision":faces},(3,0,0),(-7,0),10)
        self.assertEqual(rail,[(0,-5,0),(0,5,0)])
        self.assertEqual(details["intersection"],(0,0,0))
        with self.assertRaises(ValueError):
            stock_attachment({"render":faces,"collision":rectangle(1,-5,15,5)},(3,0,0),(-7,0),10)

    def test_regrouped_terrain_preserves_each_placed_instance(self):
        def scene(rows):
            return ("inst\n"+"\n".join(rows)+"\nend\n").encode()
        row = "50001, hill, 0, 31.25, 31.25, 8, 0, 0, 0, 1, -1"
        other = row.replace("31.25, 31.25","93.75, 31.25")
        before = terrain_identities({"a.ipl":scene([row])})
        after = terrain_identities({"b.ipl":scene([other,row])})
        self.assertFalse(before-after)
        moved = terrain_identities({"b.ipl":scene([other])})
        self.assertTrue(before-moved)

    def test_quarter_terrain_follows_parent_diagonal_and_retained_rails(self):
        z = [40,46,43,39]
        quarters = [quarter_heights(z,n) for n in range(4)]
        self.assertEqual(quarters[0],[40,43,41.5,39.5])
        self.assertEqual(quarters[0][1:3],[quarters[1][0],quarters[1][3]])
        self.assertEqual(quarters[0][2:4],[quarters[2][1],quarters[2][0]])
        for slot in (None,0,1,2,3):
            x,y,u,v = piece_bounds(403771,slot)
            self.assertEqual(placement_key((x+u)/2,(y+v)/2),403771 if slot is None else f"403771/{slot}")

    def test_successor_registration_preserves_other_packages(self):
        before = b"IMG data\\a.img\r\nIMG data\\old.img\r\nIDE data\\a.ide\r\nIPL data\\a.ipl\r\n"
        new = supersede(before,{"data/old.img":"parent"},{"data/new.img":b"bytes"})
        self.assertIn(b"IMG data\\a.img\r\nIMG data\\new.img\r\n",new)
        self.assertNotIn(b"old.img",new)
        with self.assertRaises(ValueError):
            supersede(before,{"data/foreign.img":"parent"},{"data/new.img":b"bytes"})


if __name__=="__main__":
    unittest.main()
