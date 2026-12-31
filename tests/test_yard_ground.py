"""Edges and fences of house plots: tools/pe_yard_ground.py."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_yard_ground as yard  # noqa: E402
from pe_house_plots import FACES, Plot, cuts, fence_faces  # noqa: E402

LOOK = dict(texture="heliconcrete", book="b", day=(1, 1, 1, 255), night=(1, 1, 1, 255), repeat=4.)


def lot(top=5., fence=()):
    return dict(front=[0., 0.], out=0., house=[-4., 4., 3., 12.], rect=[-6., 6., 0., 20.], pad=[-4., 4., 3., 12.], top=[0., 0., top], path=[-1., 1., 0., 3.], drive=None, plot=0, fence=list(fence))


def edges_of(r, land=lambda x, y: 4.):
    """The edge of a plot on terrain of two triangles."""
    p, edges = Plot(r), {}
    for tri in ([(-60., -60.), (60., -60.), (60., 60.)], [(-60., -60.), (60., 60.), (-60., 60.)]):
        for poly in yard.carve([tri], p.corners())[0]:
            for part in yard.pieces_of(poly, p, cuts(p)):
                yard.border(edges, [(*q, p.height(*q, land(*q)), land(*q)) for q in part], LOOK)
    return p, edges


class Edges(unittest.TestCase):
    def test_only_the_outline_of_a_plot_is_left(self):
        p, edges = edges_of(lot())
        self.assertAlmostEqual(sum(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a, b, _ in edges.values()), 64., 3)
        for a, b, _ in edges.values():
            u, v = p.local((a[0]+b[0])/2, (a[1]+b[1])/2)
            self.assertLess(min(abs(u+6), abs(u-6), abs(v), abs(v-20)), 1e-6)

    def test_every_edge_goes_down_into_the_ground_and_meets_the_plot(self):
        _, edges = edges_of(lot())
        rows = yard.sealed(edges.values(), LOOK)
        self.assertEqual(len(rows), 4*len(edges))  # level with the land: a strip seen from both sides
        self.assertAlmostEqual(min(q[2] for f in rows for q in f["p"]), 4.-yard.DEEP)
        self.assertAlmostEqual(max(q[2] for f in rows for q in f["p"]), 4.+yard.LIP)

    def test_a_step_gets_a_wall_that_faces_the_lower_side(self):
        side = lambda f: (f["p"][1][1]-f["p"][0][1], -(f["p"][1][0]-f["p"][0][0]))  # outward for an anticlockwise edge
        for top, sign in ((5., 1), (4.5, -1)):
            a, b = (0., 0.), (2., 0.)  # the plot lies above this line
            rows = yard.sealed([((*a, top, 4.75), (*b, top, 4.75), LOOK)], LOOK)
            self.assertEqual({f["part"] for f in rows}, {"wall"})
            self.assertEqual(len(rows), 2)
            self.assertLess(side(rows[0])[1]*sign, 0)
            self.assertAlmostEqual(max(q[2] for f in rows for q in f["p"]), max(top, 4.75))
            self.assertAlmostEqual(min(q[2] for f in rows for q in f["p"]), min(top, 4.75)-yard.DEEP)

    def test_what_is_planned_and_not_drawn_is_named(self):
        piece = dict(kind="w", ends=[[-5.6, 1.], [-5.6, 3.]], along=0.)
        r = lot(fence=[piece])
        p, edges = edges_of(r)
        looks = dict(w=dict(texture="t", shape="wall", height=1.5, repeat=2., v=[1., 0.]))
        drawn = [dict(part="fence", p=q) for q, _, _ in fence_faces(p, looks, lambda x, y: 4.)]
        self.assertEqual(len(drawn), FACES)
        closed = [dict(f, plot=0, front=tuple(r["front"])) for f in yard.sealed(edges.values(), LOOK)]
        self.assertEqual(yard.undrawn([r], drawn+closed), (1, 1., []))
        planned, there, gaps = yard.undrawn([r], closed[:len(closed)//2])
        self.assertEqual((planned, there, len(gaps)), (1, 0., 1))


class OnOriginalLand(unittest.TestCase):
    """A plot on the original's own ground is a plate on top of it."""
    def test_the_plate_never_goes_below_the_land(self):
        p = Plot(dict(lot(top=3.), over=True))  # planned 1 lower than the land: that can't be dug away
        self.assertAlmostEqual(p.height(-8., 0., 4.), 4.05)
        self.assertAlmostEqual(Plot(lot(top=3.)).height(*p.world(0., 8.), 4.), 3.)

    def test_a_higher_house_keeps_its_level(self):
        p = Plot(dict(lot(top=5.), over=True))
        self.assertAlmostEqual(p.height(*p.world(0., 8.), 4.), 5.)

    def test_edge_is_closed_down_to_the_land(self):
        _, edges = edges_of(dict(lot(top=4.), over=True))
        rows = yard.sealed(edges.values(), LOOK)
        self.assertTrue(rows)
        self.assertLess(min(q[2] for f in rows for q in f["p"]), 4.-yard.DEEP+.01)

    def test_layers_on_each_other_count_once_with_the_highest(self):
        low, middle, high = ([(0, 0, z), (n, 0, z), (0, n, z)] for z, n in ((-1, 20), (0, 10), (1, 5)))
        found = {t[0][2]: sum(map(yard.flat, parts)) for t, parts in yard.uppermost([middle, high, low])}
        self.assertEqual({-1: 150., 0: 37.5, 1: 12.5}, {k: round(v, 3) for k, v in found.items()})


if __name__ == "__main__":
    unittest.main()
