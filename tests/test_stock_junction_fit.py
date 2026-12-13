from pathlib import Path
from struct import pack
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from pe_terrain_material_contacts import material_faces
from pe_stock_junction_fit import stock_intersection, crossing_donor, separated_crossing, crossing_rim
from pe_stock_road_clearance import water_clearance
from pe_junction_lighting import relight,colors
from pe_prototype_formats import dff,child,RW
from pe_road_geometry import render_triangles


class StockJunctionTest(unittest.TestCase):
    def test_short_curb_return_cannot_flatten_a_sidewalk(self):
        lip=dict(a=(0,0,1.12),b=(.01,0,1.12))
        self.assertEqual(list(crossing_rim([lip],1)),[(0,0,1)])
        with self.assertRaises(ValueError):
            list(crossing_rim([dict(lip,b=(1,0,1.12))],1))

    def test_lighting_round_trip_preserves_surface(self):
        pts=[(0,0,0),(1,0,0),(0,1,0)]
        raw=dff(pts,[(0,1,2)],[(0,0),(1,0),(0,1)],'road','test',normals=[(0,0,1)]*3)
        pair=((135,135,135,255),(35,35,35,255))
        result,values=relight(raw,(0,0,0),[(p,pair) for p in pts])
        self.assertEqual(values['vertices'],3)
        self.assertEqual(render_triangles(raw),render_triangles(result))
        self.assertEqual(colors(child(child(child(result,16),26),15),RW),[pair]*3)
        with self.assertRaises(ValueError):
            relight(raw,(50,0,0),[(pts[0],pair)])

    def test_water_check_uses_highest_water_and_lowest_surface(self):
        def layer(z):
            return dict(open_arc_bound=0,max_radial_jump=0,
                        sectors=[dict(a=(0,0,z),b=(1,1,z))])
        opening=dict(layers=dict(render=layer(14),collision=layer(13.9)))
        contacts=dict(placements=[123],contacts={i:{'0':dict(s=5)} for i in range(4)})
        def allowed(polygon):
            rows=water_clearance(opening,[dict(id=7,polygon=polygon)])
            return separated_crossing(dict(water=[7],water_clearance=rows),opening,contacts)
        flat='[[0,0,0],[0,1,0],[1,1,0]]'
        self.assertTrue(allowed(flat))
        self.assertFalse(allowed('[[0,0,0],[0,1,4],[1,1,0]]'))
        opening['layers']['render']['open_arc_bound']=.01
        self.assertFalse(allowed(flat))
        with self.assertRaises(ValueError):
            allowed('[]')

    def test_crossing_preserves_stock_stripes_and_rejects_steps(self):
        road = dict(texture='dt_road',s=10,placement=7,render_z=2,collision_z=2)
        stripe = dict(road,texture='crossing_law',s=0)
        self.assertEqual(crossing_donor([stripe,road]),road)
        lane=dict(road,texture='road2_256')
        divider=dict(road,texture='road26_256',s=5)
        self.assertEqual(crossing_donor([stripe,lane,divider],divided=True),lane)
        with self.assertRaises(ValueError):
            crossing_donor([stripe,lane,divider])
        for invalid in ([stripe], [road], [road,None], [road,dict(stripe,collision_z=2.15)],
                        [road,stripe,dict(road,texture='pavement')]):
            with self.assertRaises(ValueError):
                crossing_donor(invalid)

    def test_stock_overlap_excludes_elevated_deck_and_vertical_walls(self):
        face = [(0,0,0),(1,0,0),(0,1,0)]
        raised = [(x,y,.01) for x,y,_ in face]
        bridge = [(x,y,4) for x,y,_ in face]
        wall = [face[0],face[1],bridge[1]]
        hit = stock_intersection([face],[raised[::-1],bridge,wall])
        self.assertAlmostEqual(hit['stock_overlap'],.5)
        self.assertAlmostEqual(hit['stock_step'],.01)

    def test_draw_materials_replace_placeholder_indices(self):
        mesh = pack('<13I',0,2,6,3,0,0,1,2,3,1,1,3,2)
        faces = [(1,0,0,2),(3,1,0,2)]
        with patch('pe_terrain_material_contacts.fmt.child',side_effect=[b'',mesh]):
            self.assertEqual(material_faces(b'',faces,['road','pave']),[faces[0],(3,1,1,2)])
        with patch('pe_terrain_material_contacts.fmt.child',side_effect=[b'',mesh]):
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                material_faces(b'',faces[:1],['road','pave'])
