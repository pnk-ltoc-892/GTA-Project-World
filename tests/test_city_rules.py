"""The rule book, the planner's geometry and both checkers, with faults put in on purpose."""
from collections import Counter
from math import pi
from pathlib import Path
import copy
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools/city-rules")]
READY = (ROOT/"data/city-rules/lots.json").exists() and (ROOT/"data/city-survey/blocks.json").exists()


class Rules(unittest.TestCase):
    def test_every_range_is_in_order_and_says_where_it_holds(self):
        rules = json.loads((ROOT/"config/city_rules.json").read_text("utf-8"))["ranges"]
        self.assertGreater(len(rules), 100)
        for name, r in rules.items():
            self.assertLessEqual(r["low"], r["middle"], name)
            self.assertLessEqual(r["middle"], r["high"], name)
            self.assertIn(r["use"], ("everywhere", "by city"), name)

    def test_each_place_belongs_to_one_region(self):
        regions = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["regions"]
        places = Counter(p for r in regions for p in r["places"])
        self.assertEqual([p for p, n in places.items() if n > 1], [])
        lines = Counter(a for r in regions for a in r["route_areas"] if a)
        self.assertEqual([a for a, n in lines.items() if n > 1], [])


    def test_every_yard_style_is_complete(self):
        made = json.loads((ROOT/"config/neighbourhoods.json").read_text("utf-8"))
        more = json.loads((ROOT/"config/neighbourhood_styles.json").read_text("utf-8"))
        self.assertGreater(len(more["plots"]), 150)
        for name, style in more["plots"].items():
            self.assertTrue(style["lawn"] and style["path"] and style["wall"], name)
            for side, fences in style.get("fences", {}).items():
                for f in fences:
                    self.assertIn(f, more["fences"], f"{name} {side}")
        road = {t for c in {**more["cities"], **made["cities"]}.values() for t in c["road"]}
        for name, s in {**more["plots"], **made["plots"]}.items():
            self.assertFalse(road & {*s["lawn"], s["path"], s["drive"], s["apron"]}, f"{name} has a road surface in its yard")
        sys.path.insert(0, str(ROOT/"tools"))
        import pe_neighbourhoods
        joined = pe_neighbourhoods.settings()
        for part in ("cities", "fences", "plots"):
            for name, value in made[part].items():
                self.assertEqual(joined[part][name], value, "settings made by hand come first")

    def test_what_is_no_building_is_named_once(self):
        rows = json.loads((ROOT/"config/not_buildings.json").read_text("utf-8"))["models"]
        n = Counter(m for v in rows.values() for m in v)
        self.assertEqual([m for m, k in n.items() if k > 1], [])


@unittest.skipUnless((ROOT/"data/city-rules/people.json").exists() and (ROOT/"data/city-rules/open_blocks.json").exists(), "needs the survey data")
class Life(unittest.TestCase):
    def test_zone_kind_comes_from_the_copied_neighbourhood(self):
        import plan_life as V
        kind, _, like = V.zone_of("los-santos", ["Las Colinas"], "homes")
        self.assertTrue(like)
        self.assertNotIn(kind, V.WILD)
        self.assertEqual(V.zone_of("los-santos", ["Ganton"], "homes")[0], "average homes", "gang land belongs to the story")
        self.assertEqual(V.zone_of("carcer-city", [""], "downtown")[0], "business", "Carcer City sets no kinds")

    def test_yard_style_suits_the_kind_of_block(self):
        import plan_life as V
        have = V.styles()[0]
        self.assertFalse(have[V.style("los-santos", ["Willowfield"], "homes")].get("paved"))
        self.assertTrue(have[V.style("los-santos", ["Willowfield"], "industrial")].get("paved"), "no lawns round a warehouse")

    def test_a_block_in_a_neighbours_zone_gets_its_own(self):
        import plan_life as V
        ring = lambda x, y: [[x, y], [x+10, y], [x+10, y+10], [x, y+10]]
        plots = [dict(id="1", area="a", ring=ring(0, 0)), dict(id="2", area="a", ring=ring(90, 90)), dict(id="3", area="b", ring=ring(40, 40))]
        rows = [dict(area="a", code="PXX000", box=[0, 0, 60, 60], kind="shopping", people_of="LS"), dict(area="b", code="PXX001", box=[0, 0, 100, 100], kind="industry", people_of="LS")]
        self.assertLess(V.zone_hits(rows, plots), 1)
        self.assertEqual(V.zone_hits(V.fitted(rows, plots), plots), 1)
        self.assertEqual(len({r["code"] for r in rows}), len(rows))

    def test_open_blocks_get_a_use(self):
        from random import Random
        import plan_life as V
        blocks = [dict(id=str(i), place="p", area=4000+i*10, at=[i*50, 0], ground="green" if i % 2 else "paved", range=1) for i in range(20)]
        blocks.append(dict(id="hill", place="p", area=9000, at=[0, 0], ground="green", range=40, why="too steep"))
        plots = [dict(id="h", area="homes 1", ring=[[0, 30], [900, 30], [900, 60], [0, 60]])]
        V.sort_open(blocks, [dict(name="homes 1", kind="homes")], plots, {"p": "los-santos"}, {"p": 2}, Random(1))
        kinds = Counter(b["kind"] for b in blocks)
        self.assertNotIn(None, kinds)
        self.assertGreaterEqual(kinds["car park"], 2)
        self.assertEqual(blocks[-1]["kind"], V.OPEN_LAND)


@unittest.skipUnless(READY, "needs the survey data")
class Planner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import check_plan
        import check_region
        import plan_blocks
        import plan_routes
        import plan_to_build
        cls.plan, cls.region, cls.blocks, cls.routes, cls.build = check_plan, check_region, plan_blocks, plan_routes, plan_to_build

    def test_overlap_of_outlines(self):
        a = [(0, 0), (10, 0), (10, 10), (0, 10)]
        move = lambda x, y: [(p[0]+x, p[1]+y) for p in a]
        self.assertTrue(self.blocks.overlap(a, move(5, 5)))
        self.assertTrue(self.blocks.overlap([(-5, 4), (15, 4), (15, 6), (-5, 6)], a), "a cross has no corner inside the other")
        self.assertFalse(self.blocks.overlap(a, move(11, 0)))

    def test_floor_street_and_standing_buildings(self):
        land = self.blocks.Land([("street", 5, [(0, 0), (100, 0)])], {"b": [(x, y, 20.) for x in range(0, 101, 10) for y in range(0, 61, 10)]}, [(x, 0, 20.) for x in range(0, 101, 10)])
        self.assertTrue(land.road_at(50, 4.9))
        self.assertFalse(land.road_at(50, 5.6))
        self.assertEqual(land.level(50, 9), 20.)
        self.assertFalse(land.taken([(40, 20), (60, 20), (60, 40), (40, 40)]))
        land.originals.add(50, 30, ([(48, 28), (52, 28), (52, 32), (48, 32)], 3))
        self.assertTrue(land.taken([(40, 20), (60, 20), (60, 40), (40, 40)]))

    def test_heights_keep_the_limit_and_stay_local(self):
        z = {n: 0. for n in range(41)}
        z[20] = 30.
        links = [(n, n+1, .5) for n in range(40)]
        self.routes.relax(z, links, {0, 40}, {}, 4000)
        self.assertEqual((z[0], z[40]), (0., 0.))
        self.assertLess(max(abs(z[a]-z[b]) for a, b, _ in links), .56)

    def test_a_roof_is_not_ground(self):
        ground = [(x*12, y*12, 5.) for x in range(12) for y in range(12)]
        roof = [(p[0], p[1], 40.) if 48 <= p[0] <= 60 and 48 <= p[1] <= 60 else p for p in ground]
        self.assertEqual(len(self.routes.roofs_in(roof)), 4)
        hill = [(x, y, x*.5) for x, y, _ in ground]
        self.assertEqual(self.routes.roofs_in(hill), set())

    def city(self):
        """A small sound plan: one street, five houses in a row, one lamp."""
        lots = [dict(plot="b", area="homes 1", front=[20.+25*k, 10.], out=-pi/2, house=[-8., 8., 3., 18.], z=5.15, street=5., name=f"house{k}") for k in range(5)]
        return dict(lots=lots, plots=[dict(id="b", ring=[[0, 8], [140, 8], [140, 60], [0, 60]], area="homes 1", standing=[])], issues=[],
                    routes=[dict(id="CR-1", kind="street", works=[], points=[[12.*k, 0, 5.] for k in range(13)])], objects=[dict(kind="lamp", name="lamp", x=30, y=5.6)])

    def kinds(self, plan):
        return {f[0] for f in self.plan.faults(plan)}

    def test_a_sound_plan_has_no_faults(self):
        self.assertEqual(self.kinds(self.city()), set())

    def test_faults_put_in_are_found(self):
        def change(what):
            plan = copy.deepcopy(self.city())
            what(plan)
            return self.kinds(plan)
        self.assertIn("two buildings overlap", change(lambda p: p["lots"][1].update(front=[30., 10.])))
        self.assertIn("building in a planned road", change(lambda p: p["lots"][0].update(front=[20., -8.])))
        self.assertIn("building outside its block", change(lambda p: p["lots"][0].update(front=[20., 70.])))
        self.assertIn("floor away from its street", change(lambda p: p["lots"][0].update(z=9.)))
        self.assertIn("line too steep and not listed", change(lambda p: p["routes"][0]["points"][5].__setitem__(2, 9.)))
        self.assertIn("object in a planned road", change(lambda p: p["objects"][0].update(y=2.)))
        self.assertIn("object inside a building", change(lambda p: p["objects"][0].update(x=20., y=20.)))
        self.assertIn("overlaps a building of the original", change(lambda p: p["plots"][0].update(standing=[[[18, 15], [22, 15], [22, 19], [18, 19]]])))
        self.assertIn("no real building", change(lambda p: p["lots"][0].update(model=3333)), "a bridge leg")
        track = dict(id="TR-1", kind="track", works=[], points=[[20., 6.+12*k, 5.] for k in range(4)])
        self.assertIn("building in a planned road", change(lambda p: p["routes"].append(track)), "a track right through the middle")

    def test_the_rule_check_accepts_an_original_and_refuses_repeats(self):
        import layout
        real = layout.original("los-santos", "Ganton")
        good = self.region.check(real)
        self.assertGreaterEqual(good["passed"], .85*good["of"])
        bad = copy.deepcopy(real)
        for v in bad["lots"]:
            v["model"] = 1
            v["house"] = [v["house"][0], v["house"][1], v["house"][2]+40, v["house"][3]+40]
        broken = {r["rule"] for r in self.region.check(bad)["rows"] if not r["ok"]}
        self.assertTrue({"same building within 100", "distance from the pavement"} <= broken, broken)

    def test_plots_find_their_area(self):
        plots = [dict(area="a", ring=[[0, 0], [10, 0], [10, 10], [0, 10]]), dict(area="b", ring=[[20, 0], [30, 0], [30, 10], [20, 10]])]
        found, lost = self.build.match([[(21, 1), (29, 1), (29, 9), (21, 9)], [(1, 1), (9, 1), (9, 9), (1, 9)], [(50, 50), (60, 50), (60, 60)]], plots)
        self.assertEqual((found, lost), ({"b": [0], "a": [1]}, [2]))


if __name__ == "__main__":
    unittest.main()
