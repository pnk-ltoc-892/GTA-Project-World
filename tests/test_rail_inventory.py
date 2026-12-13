from pathlib import Path
from struct import pack
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from pe_rail_inventory import proximity,Spatial
from pe_terrain_material_contacts import draw_faces,material_faces


class RailInventoryTests(unittest.TestCase):
    def test_crossing_at_other_height_is_not_a_match(self):
        paths=Spatial([('rail',(0,0,8),(100,0,12))],lambda s:s[1:])
        self.assertEqual(proximity((50,1,10),paths),(1,0,'rail'))
        self.assertIsNone(proximity((50,0,15),paths))
        self.assertIsNone(proximity((110,0,12),paths))

    def test_multiple_passes_are_evidence_but_ambiguous_for_uv_transfer(self):
        mesh=pack('<3I',0,2,6)+b''.join(pack('<5I',3,k,0,1,2) for k in (0,1))
        triangles=[(1,0,0,2)]*2
        textures=['ws_traintrax1','ground']
        with patch('pe_terrain_material_contacts.fmt.child',return_value=mesh):
            self.assertEqual([f[2] for f in draw_faces(None,triangles,textures)],[0,1])
            with self.assertRaisesRegex(ValueError,'Ambiguous'):
                material_faces(None,triangles,textures)
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                list(draw_faces(None,triangles[:1],textures))
