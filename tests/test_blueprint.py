import unittest

from helpers import SVG_NS, parse_svg

import blueprint as bp


class EscapeTest(unittest.TestCase):
    def test_escapes_all_xml_special_characters(self):
        self.assertEqual(bp.esc("a & b < c > d \" e ' f"),
                         "a &amp; b &lt; c &gt; d &quot; e &#39; f")

    def test_leaves_plain_text_alone(self):
        self.assertEqual(bp.esc("Elixir / Phoenix"), "Elixir / Phoenix")


class WrapTest(unittest.TestCase):
    def test_breaks_on_word_boundaries_within_width(self):
        lines = bp.wrap("the quick brown fox jumps over the lazy dog", 15)
        self.assertEqual(lines, ["the quick brown", "fox jumps over", "the lazy dog"])
        self.assertTrue(all(len(line) <= 15 for line in lines))

    def test_hard_splits_a_word_longer_than_the_width(self):
        self.assertEqual(bp.wrap("abcdefghij", 4), ["abcd", "efgh", "ij"])

    def test_empty_text_gives_no_lines(self):
        self.assertEqual(bp.wrap("", 10), [])
        self.assertEqual(bp.wrap("   ", 10), [])

    def test_collapses_runs_of_whitespace(self):
        self.assertEqual(bp.wrap("a   b\n c", 10), ["a b c"])


class ClampTest(unittest.TestCase):
    def test_keeps_lines_that_fit(self):
        self.assertEqual(bp.clamp(["one", "two"], 3, 10), ["one", "two"])

    def test_truncates_with_an_ellipsis_on_the_last_kept_line(self):
        lines = bp.clamp(["first line", "second line", "third line"], 2, 11)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1].endswith("…"))
        self.assertTrue(all(len(line) <= 11 for line in lines))


class TextWidthTest(unittest.TestCase):
    def test_monospace_width_scales_with_length_and_size(self):
        self.assertAlmostEqual(bp.text_width("abcd", 10), 4 * 10 * bp.CHAR_W)

    def test_letter_spacing_adds_to_each_character(self):
        self.assertAlmostEqual(bp.text_width("abcd", 10, 2), 4 * 10 * bp.CHAR_W + 8)
        self.assertEqual(bp.chars_that_fit(100, 10, 4), 10)

    def test_chars_that_fit_is_the_inverse(self):
        n = bp.chars_that_fit(100, 10)
        self.assertLessEqual(bp.text_width("x" * n, 10), 100)
        self.assertGreater(bp.text_width("x" * (n + 1), 10), 100)


class SheetTest(unittest.TestCase):
    def test_sheet_is_valid_svg_with_title_desc_and_viewbox(self):
        svg = bp.sheet(400, 120, body="<g/>", title="T & co", desc="D <x>", label="SHEET 01")
        root = parse_svg(svg)
        self.assertEqual(root.tag, SVG_NS + "svg")
        self.assertEqual(root.get("viewBox"), "0 0 400 120")
        self.assertEqual(root.get("role"), "img")
        self.assertEqual(root.find(SVG_NS + "title").text, "T & co")
        self.assertEqual(root.find(SVG_NS + "desc").text, "D <x>")

    def test_sheet_draws_its_label(self):
        svg = bp.sheet(400, 120, body="", title="t", desc="d", label="SHEET 07 · NOTES")
        self.assertIn("SHEET 07 · NOTES", svg)

    def test_sheet_respects_reduced_motion(self):
        svg = bp.sheet(400, 120, body="", title="t", desc="d", label="x")
        self.assertIn("prefers-reduced-motion", svg)


class ThemeTest(unittest.TestCase):
    def test_offers_the_three_themes(self):
        self.assertTrue({"blueprint", "dusk", "riso", "arcade"} <= set(bp.THEMES))

    def test_unknown_theme_names_the_choices(self):
        with self.assertRaisesRegex(ValueError, "blueprint"):
            bp.get_theme("neon")

    def test_every_theme_has_four_window_colours_and_several_accents(self):
        for theme in bp.THEMES.values():
            self.assertEqual(len(theme.windows), 4, theme.name)
            self.assertGreaterEqual(len(theme.accents), 4, theme.name)

    def test_sheet_paints_each_theme(self):
        for theme in bp.THEMES.values():
            svg = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=theme)
            parse_svg(svg)
            self.assertIn(theme.bg, svg)

    def test_gradient_theme_fills_the_background_with_it(self):
        svg = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=bp.get_theme("dusk"))
        self.assertIn('fill="url(#bg)"', svg)
        self.assertIn("<linearGradient", svg)

    def test_print_theme_draws_an_offset_shadow(self):
        riso = bp.get_theme("riso")
        svg = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=riso)
        self.assertIn(f'fill="{riso.offset_shadow}"', svg)

    def test_defines_a_text_class_per_accent(self):
        theme = bp.get_theme("blueprint")
        svg = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=theme)
        for i, colour in enumerate(theme.accents):
            self.assertIn(f".a{i}{{fill:{colour}}}", svg)

    def test_starry_paper_is_the_same_every_run(self):
        dusk = bp.get_theme("dusk")
        one = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=dusk)
        two = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=dusk)
        self.assertEqual(one, two)
        self.assertIn('class="star"', one)

class PixelFontTest(unittest.TestCase):
    def test_every_glyph_is_five_by_seven(self):
        for ch, rows in bp.GLYPHS.items():
            self.assertEqual(len(rows), 7, ch)
            self.assertTrue(all(len(r) == 5 for r in rows), ch)

    def test_covers_letters_digits_and_common_punctuation(self):
        for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -.!?:/'&":
            self.assertIn(ch, bp.GLYPHS)

    def test_width_is_six_cells_per_character_less_the_trailing_gap(self):
        self.assertEqual(bp.pixel_width("AB", 3), (2 * 6 - 1) * 3)

    def test_draws_one_run_per_horizontal_stretch_of_pixels(self):
        # I is .###. / ..#.. five times / .###.
        self.assertEqual(bp.pixel_runs("I", 0, 0, 1).count("M"), 7)

    def test_lowercase_is_drawn_as_uppercase(self):
        self.assertEqual(bp.pixel_runs("i", 0, 0, 1), bp.pixel_runs("I", 0, 0, 1))

    def test_unknown_characters_are_blank(self):
        self.assertEqual(bp.pixel_runs("€", 0, 0, 1), "")

    def test_pixel_text_is_a_crisp_path(self):
        svg = bp.pixel_text("HI", 0, 0, 2)
        self.assertIn('class="pixel"', svg)
        self.assertIn("crispEdges", svg)

    def test_fit_scale_picks_the_largest_scale_that_fits(self):
        self.assertEqual(bp.fit_pixel_scale("ABCD", 100, 10), 4)  # 23 cells wide
        self.assertEqual(bp.fit_pixel_scale("ABCD", 1000, 6), 6)
        self.assertEqual(bp.fit_pixel_scale("ABCD" * 20, 10, 6), 1)


class ArcadeSheetTest(unittest.TestCase):
    def test_arcade_frames_have_stepped_pixel_corners(self):
        svg = bp.sheet(300, 100, body="", title="t", desc="d", label="x", theme=bp.get_theme("arcade"))
        parse_svg(svg)
        self.assertIn('class="pixel-frame"', svg)

    def test_each_style_has_its_own_words(self):
        self.assertEqual(bp.words(bp.get_theme("blueprint"))["cta"], "open repo →")
        self.assertIn("PRESS START", bp.words(bp.get_theme("arcade"))["cta"])

GAME_THEMES = ("arcade", "pocket", "starfighter", "dungeon", "meadow")


class GameThemesTest(unittest.TestCase):
    def test_offers_five_game_themes(self):
        for name in GAME_THEMES:
            self.assertTrue(bp.get_theme(name).game, name)

    def test_every_theme_has_every_word(self):
        expected = set(bp.WORDS["drafting"])
        for theme in bp.THEMES.values():
            self.assertEqual(set(bp.words(theme)), expected, theme.name)

    def test_game_themes_each_speak_their_own_language(self):
        ctas = {bp.words(bp.get_theme(n))["cta"] for n in GAME_THEMES}
        self.assertEqual(len(ctas), len(GAME_THEMES))

    def test_hud_frame_has_corner_brackets(self):
        svg = bp.sheet(300, 100, body="", title="t", desc="d", label="x",
                       theme=bp.get_theme("starfighter"))
        parse_svg(svg)
        self.assertIn('class="hud-frame"', svg)

    def test_sprite_runs_can_pick_out_a_second_colour(self):
        rows = ("#+#",)
        self.assertEqual(bp.sprite_runs(rows, 0, 0, 1).count("M"), 2)
        self.assertEqual(bp.sprite_runs(rows, 0, 0, 1, char="+").count("M"), 1)

if __name__ == "__main__":
    unittest.main()
