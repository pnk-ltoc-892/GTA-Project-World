"""Buildings, objects and places in the map viewer: pe_map_things.py, and the addresses that serve them."""
from pathlib import Path
import gzip
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules")]
import pe_map_page as page  # noqa: E402
import pe_map_server as server  # noqa: E402
import pe_map_things as T  # noqa: E402

MODEL = dict(name="House1", type="building", use="house", axis=0, box=[-5, -4, 5, 4], walls=300, up=80)
PLAN = dict(title="A town", lots=[dict(front=[100, 0], out=0., house=[-5, 5, 1, 9], use="shop", name="shop1", model=7)], objects=[dict(kind="tree", name="oak", x=1, y=2), dict(kind="lamp", name="lamp1", x=1, y=2)],
            essential=[dict(service="church", name="church1", at=[5, 5])], open_blocks=[dict(kind="park", at=[9, 9], place="A town"), dict(kind="open grass or soil", at=[9, 9], place="A town")],
            sites=[dict(type="stadium", at=[50, 50], why="drawn", copy=dict(half=[90, 80]))])


def rows():
    return T.Rows(lambda x, y: "Here" if x < 1000 else "")


class Things(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual([0, 1, 5, 6, 7, 8, None], [T.category(*k) for k in (("building", "house"), ("building", "shop"), ("building", "low building"), ("plant",), ("street object",), ("fence or wall",), ("ground",))])

    def test_trees_signs_and_land_are_no_buildings(self):
        self.assertEqual((6, 8), (T.category("building", "mid-height building", "sm_fir_scabg"), T.category("building", "shop", "vgnmallsigns03")))
        self.assertEqual(3, T.category("building", "office", "sawmill"))
        self.assertTrue(T.terrain("chettest007", dict(MODEL, box=[-170, -170, 170, 170])))
        self.assertTrue(T.terrain("unknown7", dict(MODEL, box=[-170, -170, 170, 170], walls=100, up=90000)))
        self.assertFalse(T.terrain("stadium", dict(MODEL, box=[-170, -170, 170, 170], walls=90000, up=90000)))

    def test_ours_counts_an_object_once_and_leaves_our_ground_out(self):
        r, item = rows(), ("house1", (10., 20., 5.), (0., 0., 0., 1.), "a.img", 0, 1, "txd")
        T.ours(r, {(0, 0): [item, ("own_ground", (0., 0., 0.), (0., 0., 0., 1.), "a.img", 0, 1, "txd")], (0, 1): [item]}, {"8": MODEL})
        self.assertEqual(1, len(r.buildings))
        self.assertEqual([0, T.OURS], r.buildings[0][:2])
        self.assertEqual([8], r.models)

    def test_a_region_still_to_build_lacks_all_of_its_plan(self):
        r = rows()
        T.lacking(r, PLAN, False, [dict(at=[3, 3], kind="farm")])
        self.assertEqual([[1, T.MISSING]], [b[:2] for b in r.buildings])
        self.assertEqual(2, sum(map(len, r.objects.values())))
        self.assertEqual({"farm", "park", "stadium"}, {p[4] for p in r.places})

    def test_a_finished_region_lacks_only_its_open_wishes(self):
        r = rows()
        T.lacking(r, PLAN, True)
        self.assertEqual(([], 0), (r.buildings, len(r.objects)))
        self.assertEqual({"church", "park", "stadium"}, {p[4] for p in r.places})

    def test_files_are_written_and_an_old_cell_goes(self):
        r = rows()
        T.lacking(r, PLAN, False)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder/"things").mkdir()
            (folder/"things/9_9.json.gz").write_bytes(b"")
            T.write(r, folder)
            data = json.loads(gzip.decompress((folder/"things.json.gz").read_bytes()))
            self.assertEqual(["0_0.json.gz"], [p.name for p in (folder/"things").iterdir()])
        self.assertEqual((T.CATS, ["Here"]), (data["cats"], data["areas"]))
        self.assertTrue(all(len(row) == 12 for row in data["rows"]))



class BuiltPart(unittest.TestCase):
    def test_only_the_rest_of_a_plan_is_still_to_build(self):
        from pe_map_things import beyond, within
        plan = dict(title="t", lots=[dict(front=[0, 100]), dict(front=[0, 5000])], objects=[dict(x=0, y=100)], open_blocks=[dict(at=[0, 4200])], sites=[dict(at=[0, 4199])])
        rest = beyond(plan, within(dict(edge=4200)))
        self.assertEqual([1, 0, 1, 0], [len(rest[k]) for k in ("lots", "objects", "open_blocks", "sites")])
        self.assertEqual("t", rest["title"])

    def test_a_part_made_of_map_regions(self):
        from pe_map_things import within
        basin = within(dict(part="in:21"))
        self.assertTrue(basin(2460, 5195))
        self.assertFalse(basin(16186, 13738))


if __name__ == "__main__":
    unittest.main()
