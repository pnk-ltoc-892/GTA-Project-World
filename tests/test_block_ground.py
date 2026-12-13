from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from pe_block_ground import loops,merge_scan_cut,fan,area,perimeter_level,enclosed_ring
from pe_underpass_ground import perimeter,clearance
from pe_graded_front import envelope,strip,shoulder_bank,paired_grade,stitch


class GroundTests(unittest.TestCase):
    def test_opposing_edges_keep_shoulders_and_all_bends(self):
        south=[(0,0,3),(15,-1,5),(40,0,2)]
        north=[(0,20,10),(8,20,10),(28,20,10),(40,20,10)]
        ring=shoulder_bank(south,north,(0,0,0))
        self.assertEqual(ring['fitted'],[south,north])
        self.assertAlmostEqual(ring['area'],820)
        for foot,toe,crest,top in ring['front']:
            self.assertEqual(toe[2],foot[2])
            self.assertEqual(crest[2],top[2])
            self.assertEqual(top[1]-crest[1],1.5)
        with self.assertRaises(ValueError):stitch(north,south)

    def test_steep_profile_requires_matching_collision(self):
        face=((0,0,0),(10,0,0),(0,10,12))
        visual=[(face,None,'sand')]
        self.assertAlmostEqual(paired_grade(visual,[face[::-1]])['grade'],1.2)
        with self.assertRaises(ValueError):
            paired_grade(visual,[tuple((x,y,z+1) for x,y,z in face)])

    def test_offset_bend_retains_step_instead_of_smoothing_across_road(self):
        faces=[((0,10,1),(10,10,1),(0,11,1)),((10,10.005,1),(20,10.005,1),(20,11,1))]
        chain=envelope(faces,0,20,9,12,retain_steps=True)
        self.assertIn((10+1/128,10.005,1),chain)

    def test_bank_resolves_crossing_roads_and_preserves_grid(self):
        roads=[((0,30,10),(40,40,10),(0,45,10)),((0,40,10),(40,30,10),(40,45,10))]
        rail=envelope(roads,0,40,1,41)
        self.assertIn((20,35,10),rail)
        south=((0,0,4),(40,0,5))
        bank=strip(rail,south,True)
        self.assertAlmostEqual(bank['area'],1300)
        self.assertLessEqual(bank['max_gap'],.008)
        self.assertEqual(bank,strip(envelope(roads[::-1],0,40,1,41),south,True))
        with self.assertRaises(ValueError):
            envelope(roads,-1,40,1,41)

    def test_bank_rejects_discontinuous_road(self):
        roads=[((0,30,10),(20,30,10),(0,45,10)),((20,30,12),(40,30,12),(40,45,12))]
        with self.assertRaises(ValueError):
            envelope(roads,0,40,1,41)

    def test_underpass_measured_grade_and_open_front(self):
        land=[((0,0,4),(0,15,4.25),(-10,0,4))]
        roads=[((0,0,4),(40,0,4),(40,30,4))]
        ring,center=perimeter(land,roads,(0,0,40,30,4),True)
        self.assertAlmostEqual(ring['area'],1200)
        self.assertEqual(sum(s['front'] for s in ring['sectors']),2)
        self.assertGreater(center[2],4)
        surface=fan(ring['sectors'],center)
        self.assertGreater(clearance(surface,[((0,0,15),(40,0,15),(40,30,15))]),10)
        with self.assertRaises(ValueError):
            clearance(surface,[((0,0,15),(40,0,15),(40,30,5))])
        with self.assertRaises(ValueError):
            perimeter(land,roads,(0,0,40,60,4),True)
        with self.assertRaises(ValueError):
            perimeter(land,roads+[((40.003,12,4),(45,12,4),(45,13,4))],(0,0,40,30,4),True)

    def test_multi_road_grid_and_rejected_gaps(self):
        points=[(0,0,2),(145.003,0,2),(145.003,46.644,2),(0,46.644,2)]
        ring=dict(sectors=[dict(a=a,b=b) for a,b in zip(points,points[1:]+points[:1])],
                  open_arc_bound=0,max_radial_jump=0,overlap=0)
        edges,center,_=enclosed_ring(ring,(72,23,2),True)
        for edge in edges:
            for coord,origin in zip(edge['a'],center):
                self.assertAlmostEqual((coord-origin)*128,round((coord-origin)*128))
            self.assertTrue(0<=edge['a'][0]<=145.003 and 0<=edge['a'][1]<=46.644)
        for key in ('open_arc_bound','max_radial_jump','overlap'):
            with self.assertRaises(ValueError):
                enclosed_ring({**ring,key:.2},center,True)

    def test_level_comes_from_boundary_and_ignores_interior(self):
        faces=[((0,0,14.6),(10,0,14.6),(5,5,30)),
               ((0,10,14.6),(0,0,14.4),(5,5,30))]
        self.assertEqual(perimeter_level((0,0,10,10),faces),14.6)
        with self.assertRaises(ValueError):
            perimeter_level((40,40,60,60),faces)

    def test_collision_boundary_ignores_internal_diagonals(self):
        a,b,c,d=(0,0,1),(30,0,1),(30,20,1),(0,20,1)
        faces=[(a,c,b),(a,d,c)]
        self.assertEqual(list(loops(faces)),[(0,0,30,20)])
        self.assertEqual(list(loops(faces+[(a,d,(4,4,1))])),[])

    def test_scan_cut_preserves_area_and_real_corner(self):
        origin=(0,0,0)
        ring=[(5,0,0),(5,.001,0),(5,5,0),(-5,5,0),(-5,-5,0),(5,-5,0)]
        sectors=[dict(a=a,b=b) for a,b in zip(ring,ring[1:]+ring[:1])]
        merged=merge_scan_cut(sectors)
        self.assertEqual(len(merged),5)
        self.assertAlmostEqual(sum(map(area,fan(merged,origin))),100)
        sectors[0]['b']=(4.999,.001,0)
        self.assertEqual(merge_scan_cut(sectors),sectors)
