from math import pi
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_neighbourhood_plan as plan  # noqa: E402
import pe_plots as plots  # noqa: E402
import pe_yard_ground as yard  # noqa: E402

SQUARE = [(0, 0), (0, 40), (40, 40), (40, 0)]  # clockwise, as the plots are
HOUSE = [(10, 10), (20, 10), (20, 18), (10, 18)]


class Plots(unittest.TestCase):
    def test_rings_close(self):
        ring, = plots.rings(list(zip(SQUARE, SQUARE[1:]+SQUARE[:1])))
        self.assertEqual((set(ring), plots.area(ring)), (set(SQUARE), -1600))

    def test_mask_keeps_buildings_apart_and_inside(self):
        mask = plots.Mask(SQUARE)
        self.assertEqual(mask.land, 1600)
        self.assertTrue(plan.Planner.inside(mask, HOUSE))
        self.assertFalse(plan.Planner.inside(mask, [(x+25, y) for x, y in HOUSE]))
        mask.take(HOUSE)
        self.assertFalse(plan.Planner.inside(mask, [(x+5, y+4) for x, y in HOUSE]))

    def test_turned_building_keeps_its_parts(self):
        rows = plots.Builder(lambda x, y: 5.)
        part = dict(id=2, model=2, name="sign", type="sign", pos=(12, 10, 8), quat=(0, 0, 0, 1))
        house = dict(id=1, model=1, name="house", type="building", pos=(10, 10, 3), quat=(0, 0, 0, 1), low=-3., level=0., ring=HOUSE, parts=[part])
        self.assertTrue(rows.house(house, pi/2, plots.move(pi/2, (10, 10), (100, 50)), 0, "x"))
        self.assertEqual([r["at"] for r in rows.rows], [[100, 50, 8], [100, 52, 13]])

    def test_uneven_ground_is_refused(self):
        house = dict(id=1, model=1, name="house", type="building", pos=(10, 10, 3), quat=(0, 0, 0, 1), low=-3., level=0., ring=HOUSE, parts=[])
        self.assertFalse(plots.Builder(lambda x, y: x*.2).house(house, 0, plots.move(0, (0, 0), (0, 0)), 0, "x"))

    def test_overlap_check(self):
        self.assertFalse(plots.apart(HOUSE, [(x+5, y+4) for x, y in HOUSE]))
        self.assertTrue(plots.apart(HOUSE, [(x+11, y) for x, y in HOUSE]))


class Rows(unittest.TestCase):
    street = staticmethod(lambda x, y: (0, "road") if y < 0 or x > 40 else None)

    def test_only_sides_with_a_street_are_frontage(self):
        runs = plan.chains(SQUARE, self.street)
        self.assertEqual(len(runs), 2)
        self.assertTrue(all(all(abs(p[1]) < .01 or abs(p[0]-40) < .01 for p in r) for r in runs))

    def test_a_lot_looks_out_to_its_street(self):
        south = next(r for r in plan.chains(SQUARE, self.street) if all(abs(p[1]) < .01 for p in r))
        (x, y), out = plan.spot(south, 4, 20)
        self.assertAlmostEqual(out % (2*pi), 3*pi/2, 3)
        self.assertAlmostEqual(y, 0, 3)
        self.assertIsNone(plan.spot(south, 30, 20))

    def test_a_house_across_a_bend_is_refused(self):
        run = [(x*2., 0.) for x in range(10)]+[(18+k*1.4, k*1.4) for k in range(1, 10)]
        self.assertIsNotNone(plan.spot(run, 0, 14))
        self.assertIsNone(plan.spot(run, 10, 16))

    def test_a_terrace_follows_the_slope_of_the_ground(self):
        a, b, c = plan.fitted([(x, y, .1*x-.2*y+5) for x in (0, 5, 9) for y in (0, 4, 8)])
        self.assertAlmostEqual(a, .1)
        self.assertAlmostEqual(b, -.2)
        self.assertAlmostEqual(c, 5)

    def test_ground_is_compared_by_shape_not_height(self):
        planner = plan.Planner.__new__(plan.Planner)
        planner.shapes = {1: [(0, .5, 0.), (0, 10, 1.), (0, 20, 2.)]}  # rises to the back
        planner.height = lambda x, y: 30+y*.1  # looks out to -y, so the back is higher here too
        self.assertLess(planner.unlike({}, 1, (0, 0), -pi/2), .1)
        planner.height = lambda x, y: 30-y*.1
        self.assertGreater(planner.unlike({}, 1, (0, 0), -pi/2), 3)

    def test_a_strange_lot_is_refused(self):
        lot = dict(id=1, small=[], out=0, base=10, main=dict(level=10, district="Ganton", model=5, use="house", type="building", ring=[(0, 0), (0, 9), (9, 9), (9, 0)]), surfaces=[("grass", 90), ("tar", 5)], span=[0, 20], slope=1, bare=0)
        places, rule = {1: dict(quat=(0, 0, 0, 1))}, dict(districts=["Ganton"], uses=["house"])
        self.assertTrue(plan.usable(lot, rule, places, {"tar"}))
        self.assertFalse(plan.usable(lot, dict(rule, districts=["Richman"]), places, {"tar"}))
        self.assertFalse(plan.usable(lot, dict(rule, uses=["shop"]), places, {"tar"}))


class Yards(unittest.TestCase):
    def test_carving_loses_and_doubles_nothing(self):
        land = [[(0, 0), (30, 0), (0, 30)]]
        inside, outside = yard.carve(land, [(5, 5), (40, 2), (38, 12), (4, 14)])
        self.assertAlmostEqual(sum(map(yard.flat, inside+outside)), 450, 6)
        self.assertTrue(inside and outside)
        for poly in outside:
            x, y = sum(p[0] for p in poly)/len(poly), sum(p[1] for p in poly)/len(poly)
            again, _ = yard.carve([poly], [(5, 5), (40, 2), (38, 12), (4, 14)])
            self.assertLess(sum(map(yard.flat, again)), 1e-6, (x, y))

    def test_a_shape_elsewhere_changes_nothing(self):
        land = [[(0, 0), (30, 0), (0, 30)]]
        self.assertEqual(yard.carve(land, [(50, 50), (60, 50), (60, 60)]), ([], land))


class OpenLand(unittest.TestCase):
    def test_open_land_and_country_towns_keep_the_terrain(self):
        self.assertTrue(yard.keeps(dict(city="los-santos", build=False)))
        self.assertTrue(yard.keeps(dict(city="sa-countryside")))
        self.assertFalse(yard.keeps(dict(city="los-santos")))

    def test_a_city_block_with_few_houses_keeps_the_terrain(self):
        self.assertTrue(yard.keeps(dict(city="los-santos"), .05, .12))
        self.assertFalse(yard.keeps(dict(city="los-santos"), .3, .12))

    def test_ground_chosen_by_hand_stays(self):
        self.assertFalse(yard.keeps(dict(city="los-santos", build=False, yard="grass_128hv")))
        self.assertFalse(yard.keeps(dict(city="sa-countryside", between="yard")))

    def test_an_open_block_loses_no_ground(self):
        block = [(0., 0.), (0., 40.), (60., 40.), (60., 0.)]
        city = dict(plots=[block], closed=1, kinds=["wood"], lots=[])
        tri = ((1., 1., 5.), (59., 1., 5.), (30., 39., 5.))
        areas = {"wood": dict(name="wood", city="los-santos", districts=[], build=False, plot_style="shops")}
        look = lambda n: ("grass", "land", 10., (99,)*4, (9,)*4)
        self.assertEqual((set(), []), yard.surfaces(city, areas, {}, [(7, 7, tri)], {}, {}, terrain_look=look)[:2])


class HousePlots(unittest.TestCase):
    """Two houses side by side on a flat block of 60 by 40 with the street along y = 0; plots look out to -y."""
    def setUp(self):
        import pe_house_plots as hp
        from random import Random
        self.hp, self.dice = hp, Random(1)
        def lot(x):
            house = [-5., 5., 6., 16.]
            return dict(source=x, plot=0, front=(x, 0.), out=-pi/2, house=house, boxes=[house], pad=[-5.7, 5.7, 5.3, 16.7], top=[0., 0., 11.])
        self.plots = [hp.Plot(lot(15.)), hp.Plot(lot(40.))]
        self.free = lambda x, y: 0 < x < 60 and 0 < y < 40
        hp.grow(self.plots, self.free, plan.apart)
        self.style = dict(front=1., side=1., back=1., drive=0., fences=dict(front=["low"], back=["tall"]))

    def test_plots_fill_the_room_and_never_overlap(self):
        a, b = self.plots
        self.assertTrue(plan.apart(a.corners(), b.corners()))
        self.assertAlmostEqual(a.rect[2], 0, 3)
        for p in self.plots:
            self.assertTrue(all(self.free(x+.01*(30-x), y+.01*(20-y)) for x, y in p.corners()))

    def test_ground_is_level_at_the_house_and_meets_the_terrain_at_the_edge(self):
        p = self.plots[0]
        self.assertAlmostEqual(p.height(*p.world(0, 10), 10.), 11)
        for x, y in p.corners():
            self.assertAlmostEqual(p.height(x, y, 10.), 10, 6)

    def test_a_fence_leaves_the_path_open_and_is_not_doubled(self):
        stand = []
        for p in self.plots:
            self.hp.arrange(p, self.style, 0., [], self.dice)
            self.hp.fence(p, self.style, self.dice, [(q, r) for q in self.plots for r in q.lot["boxes"]], self.free, stand)
            self.assertTrue(p.lot["path"] and p.lot["fence"])
            for f in p.lot["fence"]:
                (a, b), (c, d) = f["ends"]
                if abs(b-d) < .01 and b < 1:
                    self.assertFalse(min(a, c) < 0 < max(a, c))
        for p in self.plots:
            self.assertFalse(self.hp.loose_runs(p.lot["fence"]))
        self.assertEqual(len(self.hp.loose_runs([dict(ends=[[0, 0], [2, 0]]), dict(ends=[[9, 0], [11, 0]]), dict(ends=[[11, 0], [11, 5]])])), 1)
        spots = [(x, y) for x, y, _ in stand]
        self.assertEqual(len(spots), len({(round(x), round(y)) for x, y in spots}))

    def test_later_layers_give_way_to_earlier_ones(self):
        from pe_layers import clashes
        p = self.plots[0]
        self.hp.arrange(p, self.style, 0., [], self.dice)
        self.plots[1].lot.update(path=None, drive=None, fence=[])
        p.lot["fence"] = [dict(kind="low", ends=[[-8, .4], [-6, .4]], along=0)]
        thing = lambda kind, u, v: dict(type=kind, at=[*p.world(u, v), 0], quad=None, part_of=None)
        street = lambda x, y: (10, "road") if y < -5 else (10, "pave") if y < 0 else None
        rows = [thing("plant", 0, 10), thing("plant", 0, 3), thing("plant", -7, .5), thing("street object", 0, -2), thing("street object", 5, -8), thing("plant", 7, 3)]
        count, _ = clashes([q.lot for q in self.plots], rows, street)
        self.assertEqual(dict(count), {"plants in houses": 1, "plants in plots": 1, "plants in fences": 1, "street objects in plots": 1, "street objects in roads": 1})

    def test_a_high_step_at_the_street_is_refused(self):
        p = self.plots[0]
        self.assertIsNone(self.hp.steep(p, lambda x, y: 10.8))
        self.assertIsNotNone(self.hp.steep(p, lambda x, y: 1.))


if __name__ == "__main__":
    unittest.main()
