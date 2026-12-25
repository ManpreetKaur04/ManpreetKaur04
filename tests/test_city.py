import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from helpers import SVG_NS, calendar_response, parse_svg

import activity
import city
import night

END = date(2026, 12, 24)


def calendar(counts):
    cal = activity.parse_calendar(calendar_response(END, counts))
    return cal, activity.compute_stats(cal)


def numbers(points: str):
    values = [float(v) for v in re.split(r"[ ,]+", points.strip())]
    return list(zip(values[::2], values[1::2]))


class HeightTest(unittest.TestCase):
    def test_empty_days_are_flat(self):
        self.assertEqual(city.building_height(0, 10), 0)

    def test_busier_days_are_taller(self):
        self.assertLess(city.building_height(1, 10), city.building_height(5, 10))
        self.assertLess(city.building_height(5, 10), city.building_height(10, 10))

    def test_the_busiest_day_reaches_the_top(self):
        self.assertEqual(city.building_height(10, 10), city.MAX_HEIGHT)

    def test_an_empty_year_does_not_divide_by_zero(self):
        self.assertEqual(city.building_height(0, 0), 0)


class OrderTest(unittest.TestCase):
    def test_draws_from_the_back_to_the_front(self):
        cells = [(2, 0), (0, 0), (1, 1), (0, 2), (1, 0)]
        order = city.draw_order(cells)
        self.assertEqual(order[0], (0, 0))
        for (w1, d1), (w2, d2) in zip(order, order[1:]):
            self.assertLessEqual(w1 + d1, w2 + d2)


class RenderTest(unittest.TestCase):
    def setUp(self):
        counts = [0, 3, 0, 0, 12, 1, 0] * 52 + [2]
        self.cal, self.stats = calendar(counts)
        self.svg = city.render(self.cal, self.stats, "ManpreetKaur04", today=END)
        self.root = parse_svg(self.svg)

    def days(self):
        return [g for g in self.root.iter(SVG_NS + "g") if (g.get("class") or "").startswith("day")]

    def test_one_building_per_day(self):
        self.assertEqual(len(self.days()), len(self.cal.days))

    def test_quiet_days_are_flat_tiles_and_busy_days_are_blocks(self):
        flat = [g for g in self.days() if g.get("class") == "day quiet"]
        blocks = [g for g in self.days() if g.get("class") == "day busy"]
        self.assertEqual(len(flat), sum(1 for d in self.cal.days if d.count == 0))
        self.assertTrue(all(len(g.findall(SVG_NS + "polygon")) == 1 for g in flat))
        self.assertTrue(all(len(g.findall(SVG_NS + "polygon")) == 3 for g in blocks))

    def test_everything_is_drawn_inside_the_card(self):
        width, height = float(self.root.get("width")), float(self.root.get("height"))
        for poly in self.root.iter(SVG_NS + "polygon"):
            for x, y in numbers(poly.get("points")):
                self.assertTrue(0 <= x <= width and 0 <= y <= height, (x, y))

    def test_shows_the_years_numbers(self):
        text = " ".join("".join(t.itertext()) for t in self.root.iter(SVG_NS + "text"))
        self.assertIn(f"{self.stats.total:,}", text)
        self.assertIn(str(self.stats.active_days), text)
        self.assertIn(f"{self.stats.longest_streak} days", text)
        self.assertIn(f"{self.stats.current_streak} day", text)
        self.assertIn(activity.short_date(self.stats.busiest_day), text)
        self.assertIn("updated 24 Dec 2026", text)

    def test_marks_the_busiest_day(self):
        self.assertIn('class="peak"', self.svg)

    def test_has_a_stick_figure(self):
        self.assertIn('class="stick', self.svg)

    def test_first_frame_and_reduced_motion(self):
        self.assertIn("prefers-reduced-motion", self.svg)
        self.assertNotIn("scale(0)", self.svg)
        self.assertNotRegex(self.svg, r"from\{[^}]*opacity:0[;}]")

    def test_follows_the_colour_theme(self):
        ocean = night.get_palette("ocean")
        svg = city.render(self.cal, self.stats, "x", today=END, p=ocean)
        self.assertIn(ocean.bg_top, svg)
        self.assertIn(ocean.tile, svg)
        self.assertNotIn(night.NEON.tile, svg)

    def test_an_empty_year_still_draws(self):
        cal, stats = calendar([0] * 365)
        root = parse_svg(city.render(cal, stats, "someone", today=END))
        self.assertNotIn('class="peak"', city.render(cal, stats, "someone", today=END))
        self.assertTrue(root.find(SVG_NS + "title").text)


class NightlyScriptTest(unittest.TestCase):
    """activity.py is what the nightly job runs: with the night design it draws the
    city and the snake, in the theme profile.json names."""

    def run_main(self, tmp: Path, theme=None):
        (tmp / "calendar.json").write_text(json.dumps(calendar_response(END, [1, 0, 4] * 122)))
        profile = {"login": "x", "design": "night", **({"theme": theme} if theme else {})}
        (tmp / "profile.json").write_text(json.dumps(profile))
        activity.main(["x", str(tmp / "activity.svg"), "--input", str(tmp / "calendar.json"),
                       "--profile", str(tmp / "profile.json")], env={})

    def test_draws_the_city_and_the_snake_side_by_side(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.run_main(tmp)
            self.assertIn("one building per day", (tmp / "activity.svg").read_text())
            card = (tmp / "snake.svg").read_text()
            parse_svg(card)
            self.assertIn("610 contributions", card)
            self.assertIn("it just wanders", card)

    def test_uses_the_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.run_main(tmp, theme="ember")
            ember = night.get_palette("ember")
            self.assertIn(ember.bg_top, (tmp / "activity.svg").read_text())
            self.assertIn(ember.bg_top, (tmp / "snake.svg").read_text())


if __name__ == "__main__":
    unittest.main()
