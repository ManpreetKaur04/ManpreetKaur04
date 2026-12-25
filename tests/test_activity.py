import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from helpers import SVG_NS, calendar_response, parse_svg

import activity

END = date(2026, 12, 24)  # a Thursday


def weeks_for(counts, end=END, total=None):
    return activity.parse_calendar(calendar_response(end, counts, total))


class ParseCalendarTest(unittest.TestCase):
    def test_reads_weeks_days_counts_and_levels(self):
        cal = weeks_for([0, 3, 12])
        days = [d for w in cal.weeks for d in w]
        self.assertEqual([d.date for d in days],
                         [date(2026, 12, 22), date(2026, 12, 23), date(2026, 12, 24)])
        self.assertEqual([d.count for d in days], [0, 3, 12])
        self.assertEqual([d.level for d in days], [0, 2, 4])
        self.assertEqual(cal.total, 15)

    def test_raises_with_the_api_message_on_graphql_errors(self):
        with self.assertRaisesRegex(RuntimeError, "Could not resolve to a User"):
            activity.parse_calendar({"errors": [{"message": "Could not resolve to a User"}]})

    def test_raises_when_the_user_is_missing(self):
        with self.assertRaisesRegex(RuntimeError, "no user"):
            activity.parse_calendar({"data": {"user": None}})


class StatsTest(unittest.TestCase):
    def test_total_and_active_days(self):
        s = activity.compute_stats(weeks_for([0, 2, 0, 5, 1]))
        self.assertEqual(s.total, 8)
        self.assertEqual(s.active_days, 3)

    def test_total_prefers_the_calendar_figure(self):
        # GitHub's total can include contributions without a day breakdown we sum.
        s = activity.compute_stats(weeks_for([1, 1], total=10))
        self.assertEqual(s.total, 10)

    def test_longest_streak_spans_consecutive_active_days(self):
        s = activity.compute_stats(weeks_for([1, 1, 0, 1, 1, 1, 0, 1]))
        self.assertEqual(s.longest_streak, 3)
        self.assertEqual(s.longest_streak_start, date(2026, 12, 20))
        self.assertEqual(s.longest_streak_end, date(2026, 12, 22))

    def test_current_streak_survives_a_quiet_today(self):
        # Today (last day) has nothing yet; the run ending yesterday still counts.
        s = activity.compute_stats(weeks_for([0, 1, 1, 1, 0]))
        self.assertEqual(s.current_streak, 3)

    def test_current_streak_includes_today_when_active(self):
        s = activity.compute_stats(weeks_for([0, 1, 1]))
        self.assertEqual(s.current_streak, 2)

    def test_current_streak_is_zero_after_two_quiet_days(self):
        s = activity.compute_stats(weeks_for([1, 1, 0, 0]))
        self.assertEqual(s.current_streak, 0)

    def test_busiest_day_is_the_first_maximum(self):
        s = activity.compute_stats(weeks_for([4, 9, 2, 9]))
        self.assertEqual(s.busiest_day, date(2026, 12, 22))
        self.assertEqual(s.busiest_day_count, 9)

    def test_busiest_week_by_total_contributions(self):
        # 2026-12-24 is Thursday: last week holds Sun 20 .. Thu 24 (5 days).
        counts = [3] * 7 + [1] * 5
        cal = weeks_for(counts)
        s = activity.compute_stats(cal)
        self.assertEqual(s.busiest_week_index, len(cal.weeks) - 2)
        self.assertGreater(s.busiest_week_count, 5)

    def test_an_empty_year(self):
        s = activity.compute_stats(weeks_for([0] * 30))
        self.assertEqual((s.total, s.active_days, s.longest_streak, s.current_streak), (0, 0, 0, 0))
        self.assertIsNone(s.busiest_day)
        self.assertIsNone(s.busiest_week_index)


class RenderTest(unittest.TestCase):
    def setUp(self):
        counts = ([0, 1, 4, 0, 7, 12, 2] * 52)[:364] + [3]
        self.cal = weeks_for(counts)
        self.stats = activity.compute_stats(self.cal)
        self.svg = activity.render(self.cal, self.stats, login="ManpreetKaur04")
        self.root = parse_svg(self.svg)

    def buildings(self):
        return [g for g in self.root.iter(SVG_NS + "g") if g.get("class", "").split()[:1] == ["bldg"]]

    def test_is_valid_svg(self):
        self.assertEqual(self.root.tag, SVG_NS + "svg")

    def test_one_building_per_week(self):
        self.assertEqual(len(self.buildings()), len(self.cal.weeks))

    def test_one_floor_per_active_day(self):
        for week, g in zip(self.cal.weeks, self.buildings()):
            floors = [r for r in g.iter(SVG_NS + "rect") if r.get("class") == "floor"]
            self.assertEqual(len(floors), sum(1 for d in week if d.count > 0))

    def test_shows_formatted_stats(self):
        self.assertIn(f"{self.stats.total:,}", self.svg)
        self.assertIn(str(self.stats.active_days), self.svg)

    def test_marks_the_busiest_week_in_redline(self):
        self.assertIn('class="redline"', self.svg)
        self.assertIn("busiest week", self.svg)

    def test_buildings_stay_visible_before_any_animation_runs(self):
        # Link previews and some apps only capture the first frame; nothing may start invisible.
        self.assertNotIn("scaleY(0)", self.svg)
        self.assertNotRegex(self.svg, r"from\{[^}]*opacity:0[;}]")

    def test_says_when_it_was_updated(self):
        self.assertIn("updated 24 Dec 2026", self.svg)

    def test_title_names_the_user(self):
        title = self.root.find(SVG_NS + "title").text
        self.assertIn("ManpreetKaur04", title)

    def test_escapes_the_login(self):
        svg = activity.render(self.cal, self.stats, login="a&b")
        parse_svg(svg)
        self.assertIn("a&amp;b", svg)

    def test_an_empty_year_renders_without_annotations(self):
        cal = weeks_for([0] * 365)
        svg = activity.render(cal, activity.compute_stats(cal), login="x")
        parse_svg(svg)
        self.assertNotIn("busiest week", svg)
        self.assertNotIn("day streak", svg)


class MainTest(unittest.TestCase):
    def test_renders_from_a_saved_response_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cal.json"
            out = Path(tmp) / "out" / "activity.svg"
            src.write_text(json.dumps(calendar_response(END, [1, 2, 3])))
            activity.main(["ManpreetKaur04", str(out), "--input", str(src)])
            parse_svg(out.read_text())

    def test_needs_a_token_to_fetch(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(SystemExit, "GH_TOKEN"):
                activity.main(["someone", str(Path(tmp) / "a.svg")], env={})


import blueprint as bp  # noqa: E402


class ThemedRenderTest(unittest.TestCase):
    def test_windows_take_the_themes_colour_for_their_level(self):
        theme = bp.get_theme("dusk")
        cal = weeks_for([1, 3, 7, 12])  # levels 1..4, all in one week
        svg = activity.render(cal, activity.compute_stats(cal), "x", theme=theme)
        floors = [r for r in parse_svg(svg).iter(SVG_NS + "rect") if r.get("class") == "floor"]
        self.assertEqual([f.get("fill") for f in floors], list(theme.windows))

    def test_sun_only_in_themes_that_have_one(self):
        cal = weeks_for([1, 2, 3])
        stats = activity.compute_stats(cal)
        self.assertIn('class="sun"', activity.render(cal, stats, "x", theme=bp.get_theme("dusk")))
        self.assertNotIn('class="sun"', activity.render(cal, stats, "x", theme=bp.get_theme("blueprint")))

    def test_every_theme_renders(self):
        cal = weeks_for(([0, 1, 4, 0, 7, 12, 2] * 52)[:364] + [3])
        stats = activity.compute_stats(cal)
        for theme in bp.THEMES.values():
            parse_svg(activity.render(cal, stats, "x", theme=theme))

    def test_main_reads_the_theme_from_the_profile(self):
        riso = bp.get_theme("riso")
        with tempfile.TemporaryDirectory() as tmp:
            src, prof, out = Path(tmp) / "cal.json", Path(tmp) / "profile.json", Path(tmp) / "a.svg"
            src.write_text(json.dumps(calendar_response(END, [1, 2, 3])))
            prof.write_text(json.dumps({"theme": "riso"}))
            activity.main(["x", str(out), "--input", str(src), "--profile", str(prof)])
            self.assertIn(riso.bg, out.read_text())

class ArcadeActivityTest(unittest.TestCase):
    def setUp(self):
        cal = weeks_for(([0, 1, 4, 0, 7, 12, 2] * 52)[:364] + [3])
        self.stats = activity.compute_stats(cal)
        self.cal = cal
        self.svg = activity.render(cal, self.stats, "x", theme=bp.get_theme("arcade"))

    def test_counts_score_and_combos(self):
        parse_svg(self.svg)
        self.assertIn("SCORE", self.svg)
        self.assertIn("BEST COMBO", self.svg)

    def test_a_player_runs_along_the_ground(self):
        self.assertIn('class="player"', self.svg)
        plain = activity.render(self.cal, self.stats, "x", theme=bp.get_theme("blueprint"))
        self.assertNotIn('class="player"', plain)

    def test_the_busiest_week_is_the_boss(self):
        self.assertIn("BOSS WEEK", self.svg)

    def test_the_streak_reads_as_a_combo(self):
        self.assertIn(f"{self.stats.longest_streak}x COMBO", self.svg)

class GameSpritesTest(unittest.TestCase):
    def setUp(self):
        self.cal = weeks_for(([0, 1, 4, 0, 7, 12, 2] * 52)[:364] + [3])
        self.stats = activity.compute_stats(self.cal)

    def test_every_sprite_is_a_rectangle_of_pixels(self):
        for name, rows in activity.SPRITES.items():
            self.assertEqual(len({len(r) for r in rows}), 1, name)

    def test_every_game_theme_puts_its_sprite_on_screen(self):
        for theme in bp.THEMES.values():
            if not theme.game:
                continue
            with self.subTest(theme=theme.name):
                self.assertIn(theme.sprite, activity.SPRITES)
                svg = activity.render(self.cal, self.stats, "x", theme=theme)
                parse_svg(svg)
                self.assertIn('class="player', svg)

    def test_a_two_colour_sprite_paints_its_second_colour(self):
        knight = bp.get_theme("dungeon")
        svg = activity.render(self.cal, self.stats, "x", theme=knight)
        player = svg[svg.index('class="player'):]
        self.assertIn(f'fill="{knight.sprite_colours[1]}"', player)

    def test_flying_sprites_fly_above_the_rooftops(self):
        ship = activity.render(self.cal, self.stats, "x", theme=bp.get_theme("starfighter"))
        self.assertIn('class="player fly"', ship)

    def test_a_ground_colour_lays_a_strip_of_ground(self):
        meadow = bp.get_theme("meadow")
        svg = activity.render(self.cal, self.stats, "x", theme=meadow)
        self.assertIn(f'fill="{meadow.ground}"', svg)

if __name__ == "__main__":
    unittest.main()
