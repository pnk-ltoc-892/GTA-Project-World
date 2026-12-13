import io
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from contextlib import closing

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE / "tools"))

import pe_world_formats as formats
from pe_world_index import build, open_index
from pe_world_radar import RadarGrid, radar_texture, sample
from world_inspector import verify


def chunk(tag, data):
    return struct.pack("<III",tag,len(data),0x1803ffff)+data


class CodecTests(unittest.TestCase):
    def test_img_directory_rejects_out_of_bounds(self):
        header = b"VER2"+struct.pack("<I",1)
        entry = struct.pack("<IHH24s",1,1,0,b"model.dff")
        data = (header+entry).ljust(4096,b"\0")
        self.assertEqual(list(formats.img_directory(io.BytesIO(data),len(data))),
                         [(0,"model.dff",2048,2048)])
        with self.assertRaises(formats.FormatError):
            list(formats.img_directory(io.BytesIO(data[:-1]),4095))

    def test_text_ipl_preserves_record_indices_and_flags(self):
        raw = b"INST\n101, bridge, 512, 17, 21, 3, 0, 0, 0, 1, 2\ninvalid\n102 tree 1 40 51 6 0 0 0 1 -1\nend\n"
        warnings=[]
        rows = list(formats.ipl(raw,lambda *args:warnings.append(args)))
        self.assertEqual([r.slot for r in rows],[0,2])
        self.assertEqual(rows[0].flags,512)
        self.assertEqual(rows[0].lod,2)
        self.assertEqual(rows[1].position,(40,51,6))
        self.assertEqual(warnings[0][0],3)

    def test_binary_ipl_nonzero_offsets_and_extended_ids(self):
        header = [0]*18
        header[0]=1
        header[6]=92
        record=struct.pack("<7fiIi",15000.25,-9400.25,12,0,0,0,1,199999,0x404,60)
        raw=b"bnry"+struct.pack("<18I",*header)+bytes(16)+record
        row,=formats.ipl(raw,lambda *_:None)
        self.assertEqual((row.model,row.flags,row.lod),(199999,0x404,60))
        self.assertEqual(row.position,(15000.25,-9400.25,12))
        with self.assertRaises(formats.FormatError):
            list(formats.ipl(raw[:-1],lambda *_:None))

    def test_ide_custom_section_and_txd_parent(self):
        raw=b"tobjy\n36425, peraint_lights, perramisc, 25, 0, 9, 18\nend\ntxdp\nperramisc, misc\nend"
        result=list(formats.ide(raw,lambda *_:None))
        self.assertEqual(result[0][1:5],("tobjy",36425,"peraint_lights","perramisc"))
        self.assertEqual(result[1][2:5],(None,"perramisc","misc"))

    def test_zone_normalizes_corners_preserving_raw(self):
        raw=b"zone\nLC01, 3, 22, 8, 30, 10, -5, 5, 5, UNUSED\nend"
        row,=formats.zones(raw,lambda *_:None)
        self.assertEqual(row[5],(10,-5,5,22,8,30))
        self.assertIn("22, 8, 30",row[6])

    def test_col_bundle_reads_each_record(self):
        def record(version,label):
            prefix=struct.pack("<4sI22sH",version,64,label,0)
            first=bytes(16) if version==b"COLL" else b""
            last=b"" if version==b"COLL" else bytes(16)
            return prefix+first+struct.pack("<6f",-2,-3,-4,5,6,7)+last
        rows=list(formats.col(record(b"COLL",b"Bridge")+record(b"COL3",b"road")+bytes(100)))
        self.assertEqual([(r[0],r[3]) for r in rows],[("Bridge",0),("road",72)])
        self.assertEqual(rows[0][4],rows[1][4])

    def test_dff_geometry_and_clockwise_ipl_yaw(self):
        points=((0,0,0),(4,0,0),(0,2,1))
        geo=struct.pack("<4I4f2I",0,0,len(points),1,0,0,0,6,1,0)
        geo+=b"".join(struct.pack("<3f",*xyz) for xyz in points)
        data=chunk(0x10,chunk(0x1a,chunk(0x0f,chunk(1,geo))))
        bounds,hull,_,_=formats.dff(data)
        self.assertEqual(bounds,(0,0,0,4,2,1))
        quat=formats.instance_rotation((0,0,math.sqrt(.5),math.sqrt(.5)),0)
        world, polygon=formats.footprint(bounds,hull,(10,20,30),quat)
        for value,expected in zip(world,(10,16,30,12,20,31)):
            self.assertAlmostEqual(value,expected)
        self.assertEqual(len(polygon),3)

    def test_fla4_cross_sector_link_is_not_reassigned(self):
        tile=2927
        raw=bytearray(b"\xff\xff\xff\xffFLA4"+struct.pack("<5I",1,1,0,0,1)+bytes(44+1162)+b"EOF\0")
        struct.pack_into("<3H",raw,28+16,0,tile,0)
        struct.pack_into("<I3i",raw,28+24,1,89999,82342,0)
        struct.pack_into("<2H",raw,72,2926,32)
        nodes,edges=formats.fla4(raw,tile)
        self.assertEqual(nodes[0][4],11249.875)
        self.assertEqual(edges,[(tile*65536,2926*65536+32)])
        with self.assertRaises(formats.FormatError):
            formats.fla4_node_heights(raw,tile,{0:(0,130)})
        struct.pack_into("<3H",raw,28+8,89999&65535,82342&65535,0)
        raised = formats.fla4_node_heights(raw,tile,{0:(0,130)})
        self.assertEqual(formats.fla4(raised,tile)[0][0][6],16.25)
        self.assertEqual(formats.fla4_node_heights(raised,tile,{0:(130,0)}),raw)
        with self.assertRaises(formats.FormatError):
            formats.fla4_node_heights(raised,tile,{0:(0,130)})
        with self.assertRaises(formats.FormatError):
            formats.fla4(raw[:-1],tile)

    def test_radar_grid_and_dxt1(self):
        grid=RadarGrid(48000,96)
        tile,u,v=grid.world_to_tile(14790.226563,7977.443848)
        self.assertEqual(tile,3149)
        self.assertAlmostEqual(grid.tile_to_world(tile,u,v)[1],7977.443848)
        self.assertEqual(grid.world_to_tile(-24000,24000),(0,0,0))
        self.assertIsNone(grid.world_to_tile(24000,-24000))
        rgb=struct.pack("<HHI",0xf800,0,0)*4096
        header=bytearray(92)
        struct.pack_into("<I",header,0,9)
        header[8:15]=b"radar99"
        header[76:80]=b"DXT1"
        struct.pack_into("<2H",header,80,256,256)
        struct.pack_into("<I",header,88,len(rgb))
        texture, data=radar_texture(chunk(0x16,chunk(0x15,chunk(1,header+rgb))))
        self.assertEqual(texture,"radar99")
        self.assertEqual(sample(data,255,255),(255,0,0))

    def test_refuses_database_inside_game(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with self.assertRaisesRegex(ValueError,"analysis/"):
                build(root,root/"game"/"world.sqlite")


class InstalledWorldTests(unittest.TestCase):
    @unittest.skipUnless((WORKSPACE/"analysis/project_eagle_world.sqlite").is_file(),"build the local index first")
    def test_installed_geometry_navigation_and_radar(self):
        with closing(open_index(WORKSPACE/"analysis/project_eagle_world.sqlite")) as db:
            checks=verify(db)
            self.assertTrue(all(check["passed"] for check in checks.values()),checks)
            for size in (250,1000,4000):
                origins=db.execute("SELECT sum(objects) FROM coverage WHERE size=?",(size,)).fetchone()[0]
                expected=db.execute("SELECT count(*) FROM placement WHERE interior=0 AND is_lod=0").fetchone()[0]
                self.assertEqual(origins,expected)
            self.assertEqual(db.execute("SELECT count(*) FROM placement_spatial").fetchone()[0],
                             db.execute("SELECT count(*) FROM placement").fetchone()[0])


if __name__=="__main__":
    unittest.main()

