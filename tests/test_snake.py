import re
import unittest
from datetime import date

from helpers import SVG_NS, calendar_response, parse_svg

import activity
import night
import snake

END = date(2026, 12, 24)


def calendar(counts):
    cal = activity.parse_calendar(calendar_response(END, counts))
    return cal, activity.compute_stats(cal)


class WanderTest(unittest.TestCase):
    def setUp(self):
        self.path = snake.wander(53, seed=7)

    def test_moves_one_square_at_a_time_and_loops_back_without_a_jump(self):
        for (c1, r1), (c2, r2) in zip(self.path, self.path[1:] + self.path[:1]):
            self.assertEqual(abs(c1 - c2) + abs(r1 - r2), 1, ((c1, r1), (c2, r2)))

    def test_stays_on_the_grid(self):
        self.assertTrue(all(0 <= c < 53 and 0 <= r < 7 for c, r in self.path))

    def test_never_turns_straight_back_on_itself_even_where_the_loop_closes(self):
        p = self.path
        for seed in range(30):
            p = snake.wander(53, seed=seed)
            for before, _, after in zip(p, p[1:] + p[:1], p[2:] + p[:2]):
                self.assertNotEqual(before, after, seed)

    def test_a_grid_one_week_wide_still_gets_a_route(self):
        path = snake.wander(1, seed=3)
        self.assertTrue(all(c == 0 and 0 <= r < 7 for c, r in path))
        for (c1, r1), (c2, r2) in zip(path, path[1:] + path[:1]):
            self.assertEqual(abs(c1 - c2) + abs(r1 - r2), 1)

    def test_roams_across_most_of_the_grid(self):
        columns = {c for c, _ in self.path}
        self.assertGreaterEqual(len(columns), 53 * 0.6)

    def test_takes_a_while_to_come_round(self):
        self.assertGreaterEqual(len(self.path), snake.MIN_STEPS)

    def test_the_same_day_gives_the_same_route_and_another_day_a_new_one(self):
        self.assertEqual(self.path, snake.wander(53, seed=7))
        self.assertNotEqual(self.path, snake.wander(53, seed=8))


class RenderTest(unittest.TestCase):
    def setUp(self):
        counts = [0, 3, 0, 0, 12, 1, 0] * 52 + [2]
        self.cal, self.stats = calendar(counts)
        self.svg = snake.render(self.cal, self.stats, "ManpreetKaur04")
        self.root = parse_svg(self.svg)

    def by_class(self, tag, cls):
        return [e for e in self.root.iter(SVG_NS + tag) if (e.get("class") or "").split()[:1] == [cls]]

    def test_every_day_has_a_square(self):
        self.assertEqual(len(self.by_class("rect", "cell")), len(self.cal.days))

    def test_nothing_gets_eaten(self):
        lit = [r for r in self.by_class("rect", "cell") if "lit" in r.get("class")]
        self.assertEqual(len(lit), self.stats.active_days)
        self.assertNotRegex(self.svg, r"\.(cell|lit)\b[^{]*\{[^}]*animation")
        self.assertNotIn("food", self.svg)
        self.assertNotIn("@keyframes eat", self.svg)

    def test_the_snake_is_four_rounded_squares_that_shrink_towards_the_tail(self):
        segments = self.by_class("g", "seg")
        self.assertEqual(len(segments), snake.LENGTH)
        self.assertEqual(snake.LENGTH, 4)
        sizes = []
        for g in segments:
            rect = g.find(SVG_NS + "rect")
            self.assertGreater(float(rect.get("rx")), 0)
            sizes.append(float(rect.get("width")))
        self.assertEqual(sizes, sorted(sizes))  # drawn tail first, head (largest) last
        self.assertEqual(self.svg.count("@keyframes slither"), 1)

    def test_the_route_changes_with_the_day(self):
        counts = [0, 3, 0, 0, 12, 1, 0] * 52 + [2]
        week_before = activity.parse_calendar(calendar_response(date(2026, 12, 17), counts))
        self.assertEqual(len(week_before.weeks), len(self.cal.weeks))
        other = snake.render(week_before, activity.compute_stats(week_before), "ManpreetKaur04")
        frames = lambda svg: re.search(r"@keyframes slither\{(.*?)\}\}", svg).group(1)
        self.assertNotEqual(frames(self.svg), frames(other))

    def test_shows_the_numbers_and_says_it_only_wanders(self):
        text = " ".join("".join(t.itertext()) for t in self.root.iter(SVG_NS + "text"))
        self.assertIn(f"{self.stats.total:,} contributions", text)
        self.assertIn(f"{self.stats.active_days} active days", text)
        self.assertIn("it just wanders", text)

    def test_first_frame_and_reduced_motion(self):
        self.assertIn("prefers-reduced-motion", self.svg)
        self.assertNotIn("scale(0)", self.svg)
        for g in self.by_class("g", "seg"):
            self.assertIn("translate(", g.get("transform"))  # in place even with motion off

    def test_has_a_stick_figure(self):
        self.assertIn('class="stick', self.svg)

    def test_follows_the_colour_theme(self):
        paper = night.get_palette("paper")
        svg = snake.render(self.cal, self.stats, "x", p=paper)
        self.assertIn(paper.second, svg)
        self.assertNotIn(night.NEON.second, svg)


if __name__ == "__main__":
    unittest.main()
