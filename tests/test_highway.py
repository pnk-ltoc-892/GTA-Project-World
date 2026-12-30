from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

import pe_highway as H
import pe_highway_check as C


def flat(x, y):
    return 5. if x < 300 else -10.


def solved(rows, under=flat):
    lines = {}
    for n, r in rows.items():
        r = H.snapped(r, lines)
        line = lines[n] = H.Line(n, r, under)
        pins = {}
        for key, end in (("from", 0), ("to", -1)):
            if isinstance(r.get(key), str):
                pins[end] = lines[r[key]].z[lines[r[key]].nearest(*line.pts[end])[0]]
            elif key in r:
                pins[end] = r[key]
        line.heights(pins)
    H.join(list(lines.values()))
    build = H.Build()
    build.lines = list(lines.values())
    for line in lines.values():
        build.line(line)
    return lines, build.faces


class HighwayTests(unittest.TestCase):
    def test_stays_above_ground_and_water_inside_the_slope(self):
        lines, faces = solved(dict(a=dict(profile="twin", points=[[0, 0], [600, 0]], **{"from": 9., "to": 9.})))
        a = lines["a"]
        self.assertTrue(all(z >= g+H.CLEAR-.01 for z, g in zip(a.z, a.ground)))
        self.assertTrue(all(z >= H.WATER-.01 for z in a.z))
        self.assertLessEqual(a.steep, .051)
        self.assertTrue(any(f.get("leg") for f in faces))

    def test_side_road_meets_the_edge_and_opens_the_wall(self):
        lines, _ = solved(dict(a=dict(profile="twin", points=[[0, 0], [200, 0]], **{"from": 12., "to": 12.}, over=[[[100, 0], 12.]]),
                               b={"profile": "road", "points": [[100, 9], [100, 150]], "from": "a"}))
        self.assertAlmostEqual(lines["b"].pts[0][1], 12.5, places=3)
        self.assertAlmostEqual(lines["b"].z[0], lines["a"].z[lines["a"].nearest(100, 0)[0]], places=3)
        self.assertTrue(any(lines["a"].open[0]))
        self.assertFalse(any(lines["a"].open[1]))

    def test_a_corner_never_reaches_into_its_own_road(self):
        lines, _ = solved(dict(a=dict(profile="twin", points=[[0, 0], [200, 0]], **{"from": 12., "to": 12.})))
        a = lines["a"]
        self.assertTrue(H.Build.within((100, a.half(5)-1), a))
        self.assertFalse(H.Build.within((a.pts[5][0], a.half(5)), a))

    def test_road_surface_faces_up(self):
        _, faces = solved(dict(a=dict(profile="twin", points=[[0, 0], [150, 0], [200, 150]], narrow=45)))
        for f in faces:
            if f["look"] in ("lane", "median", "road", "bank"):
                a, b, c = f["p"]
                self.assertGreater((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]), 0)

    def test_loose_end_is_found(self):
        rows = dict(a=dict(profile="twin", points=[[0, 0], [200, 0]]), b={"profile": "ramp", "points": [[50, 60], [150, 60]], "beside_to": "a"})
        lines = {n: dict(points=[(*map(float, p), 5.) for p in r["points"]], dirs=[(1, 0)]*2, half=H.PROFILES[r["profile"]]["half"], halves=[H.PROFILES[r["profile"]]["half"]]*2) for n, r in rows.items()}
        self.assertEqual([r[0] for r in C.loose({"b": lines["b"], "a": lines["a"]}, dict(lines=dict(a={"from": 5, "to": 5}, b={"from": 5, "beside_to": "a"})))], ["b"])

    def test_settings_name_only_roads_that_come_first(self):
        for area in json.loads((ROOT/"config/highways.json").read_text("utf-8")).values():
            seen = set()
            for name, row in area["lines"].items():
                for key in ("from", "to", "beside_from", "beside_to"):
                    if isinstance(row.get(key), str):
                        self.assertIn(row[key], seen, f"{name} joins {row[key]}")
                seen.add(name)


class Surfaces(unittest.TestCase):
    def test_a_texture_lies_the_way_its_settings_say(self):
        looks = {"lane": dict(texture="a", period=10.), "road": dict(texture="b", period=4., turned=True)}
        self.assertEqual((.25, 2.), H.Build(looks).laid("lane", .25, 20.))
        self.assertEqual((5., .25), H.Build(looks).laid("road", .25, 20.))
        self.assertEqual((.25, 5.), H.Build(dict(looks, road=dict(texture="b", period=4.))).laid("road", .25, 20.))

    def test_a_middle_line_goes_between_the_lanes(self):
        build = H.Build({"lane": dict(texture="a", period=10., turned=True, flip=True)})
        self.assertEqual((2., 0.), build.laid("lane", 1., 20.))


if __name__ == "__main__":
    unittest.main()
