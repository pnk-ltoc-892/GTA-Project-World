"""Ground round the houses: tools/pe_yard_mix.py."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_yard_mix as mix  # noqa: E402
from pe_yard_ground import hard  # noqa: E402

TOWN, CITY = dict(name="town", city="sa-countryside", plot_style="sa-countryside/MONT"), dict(name="city", city="san-fierro", plot_style="san-fierro/OCEAF")


def house(n, area="town", **more):
    return dict(dict(source=n, area=area, plot=0, front=[n*14., 0.], out=-1.5707963, pad=[-4., 4., 3., 12.], rect=[-6., 6., 0., 20.], top=[0., 0., 5.], lawn="des_dirt2", path=None, drive=None), **more)


def row(area, count=60):
    done = []
    for n in range(count):
        r = house(n, area["name"])
        r["ground"] = mix.choose(area, {}, r, done)
        done.append(r)
    return done


class Mixes(unittest.TestCase):
    def test_every_surface_is_seamless_ground_and_never_a_road(self):
        roads = {t for c in json.loads((ROOT/"config/neighbourhood_styles.json").read_text("utf-8"))["cities"].values() for t in c["road"]}
        for city, groups in mix.book()["surfaces"].items():
            self.assertGreaterEqual(len(groups["concrete"]), 3, city)
            self.assertTrue(groups["paving"] and groups["grass"], city)
            self.assertFalse(roads & {t for g in groups.values() for t in g}, city)

    def test_town_houses_change_between_concrete_pathway_and_terrain(self):
        rows = row(TOWN)
        fronts = [r["ground"]["front"] for r in rows]
        self.assertIn(mix.TERRAIN, fronts)
        self.assertTrue(set(fronts) & set(mix.surfaces(TOWN)["concrete"]))
        self.assertTrue(set(fronts) & set(mix.surfaces(TOWN)["paving"]))
        self.assertFalse(mix.sameness(rows))
        same = sum(a["ground"]["mix"] == b["ground"]["mix"] and a["ground"]["front"] == b["ground"]["front"] for a, b in zip(rows, rows[1:]))
        self.assertLessEqual(same, 6)

    def test_cities_are_mostly_concrete_in_several_textures(self):
        rows = row(CITY)
        have = mix.surfaces(CITY)
        paved = {*have["concrete"], *have["paving"], *have["gravel"]}
        self.assertGreater(sum(r["ground"]["front"] in paved for r in rows), .75*len(rows))
        self.assertGreaterEqual(len({r["ground"]["front"] for r in rows} & paved), 4)
        self.assertNotIn(mix.TERRAIN, {r["ground"][k] for r in rows for k in ("front", "back")})

    def test_a_path_stands_out_and_the_plan_is_the_same_every_time(self):
        for area in (TOWN, CITY):
            rows = row(area)
            self.assertTrue(all(r["ground"]["path"] != r["ground"]["front"] for r in rows))
            self.assertEqual(rows, row(area))

    def test_vice_city_and_areas_that_ask_for_it_keep_their_style(self):
        self.assertIsNone(mix.choose(dict(name="v", city="vice-city", plot_style="Ocean"), {}, house(1), []))
        self.assertIsNone(mix.choose(dict(TOWN, ground="style"), {}, house(1), []))
        self.assertEqual(mix.at(mix_plot(house(1)), dict(path="p"), "lawn", 1.), "des_dirt2")

    def test_a_house_with_a_mix_gets_a_path_where_its_town_has_none(self):
        self.assertFalse(mix.ways(TOWN, dict(no_path=True), dict(mix="x"))["no_path"])
        self.assertTrue(mix.ways(TOWN, dict(no_path=True), None)["no_path"])

    def test_nothing_grows_out_of_concrete(self):
        ground = dict(mix="x", front="heliconcrete", back=mix.TERRAIN, path="crazypave", drive="heliconcrete", apron="heliconcrete")
        r = house(0, ground=ground)
        from pe_house_plots import Plot
        plot, block = Plot(r), [(-50, -50), (50, -50), (50, 50), (-50, 50)]
        tree = lambda x, y: dict(type="plant", at=[x, y, 0.])
        things = [tree(*plot.world(5, 1)), tree(*plot.world(5, 15)), tree(-40, -40), dict(type="street object", at=[*plot.world(5, 1), 0.])]
        self.assertEqual(mix.misplaced([r], [block], {}, things), [0])
        self.assertEqual(mix.misplaced([r], [block], {"0": "heliconcrete"}, things), [0, 2])
        self.assertEqual(mix.misplaced([r], [block], {"0": "desgreengrass"}, things), [0])

    def test_one_ground_round_many_houses_is_named(self):
        ground = dict(mix="all concrete", front="heliconcrete", back="heliconcrete")
        self.assertTrue(mix.sameness([house(n, ground=ground) for n in range(12)]))
        self.assertFalse(mix.sameness([house(n) for n in range(12)]))

    def test_paved_sand_is_no_beach(self):
        self.assertEqual([hard(t) for t in ("pavebsand256", "desertstones256", "desertgravelgrass256", "sandnew_law", "heliconcrete")], [4, 6, 9, 33, 4])


def mix_plot(lot):
    from pe_house_plots import Plot
    return Plot(lot)


if __name__ == "__main__":
    unittest.main()
