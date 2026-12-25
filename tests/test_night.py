import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import SVG_NS, parse_svg

import cards
import night

PROFILE = {
    "login": "ManpreetKaur04",
    "design": "night",
    "name": "Manpreet Kaur",
    "role": "Software engineer",
    "status": "Tests first, always",
    "now": "multi-tenant sales software in Elixir & LiveView.",
    "tagline": "I build full-stack products.",
    "focus": ["Elixir", "Python", "TypeScript", "PostgreSQL"],
    "links": [],
    "notes": [],
    "projects": [
        {"name": "AI Legal Compliance Auditor", "url": "https://github.com/ManpreetKaur04/ai-legal-compliance-auditor",
         "question": "Can an AI check a sales agreement without making things up?",
         "description": "Scans sales agreements for missing clauses. A rule engine decides; Claude can only escalate.",
         "stack": ["Python", "LlamaIndex", "Claude API"]},
        {"name": "Docu-Mind", "url": "https://github.com/ManpreetKaur04/Docu-Mind",
         "description": "Ask questions about PDFs in plain language.", "stack": ["FastAPI", "React"]},
    ],
    "stack": [
        {"code": "LANG", "items": ["Elixir", "Python", "SQL"]},
        {"code": "DATA", "items": ["PostgreSQL", "Oban", "Python"]},
    ],
}


def texts(root):
    return ["".join(t.itertext()) for t in root.iter(SVG_NS + "text")]


def all_text(root):
    return " ".join(texts(root))


class FirstFrameMixin:
    """Every card must look complete on its first frame and respect reduced motion."""

    def check_card(self, svg, width):
        root = parse_svg(svg)
        self.assertEqual(root.tag, SVG_NS + "svg")
        self.assertEqual(root.get("width"), str(width))
        self.assertTrue(root.find(SVG_NS + "title").text.strip())
        self.assertIn("prefers-reduced-motion", svg)
        self.assertNotIn("scale(0)", svg)
        self.assertNotRegex(svg, r"from\{[^}]*opacity:0[;}]")
        return root


def contrast(a, b):
    def lum(c):
        r, g, b_ = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        f = lambda x: x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b_)
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class PaletteTest(unittest.TestCase):
    def test_there_are_plenty_of_themes(self):
        self.assertGreaterEqual(len(night.THEMES), 8)
        self.assertIn("neon", night.THEMES)

    def test_no_theme_means_neon(self):
        self.assertIs(night.get_palette(None), night.NEON)

    def test_an_unknown_theme_lists_the_choices(self):
        with self.assertRaises(ValueError) as caught:
            night.get_palette("plaid")
        self.assertIn("sunset", str(caught.exception))

    def test_every_theme_keeps_text_readable(self):
        for name, p in night.THEMES.items():
            for bg in (p.bg_top, p.bg_bottom):
                self.assertGreaterEqual(contrast(p.ink, bg), 7, name)
                self.assertGreaterEqual(contrast(p.dim, bg), 4.5, name)
                self.assertGreaterEqual(contrast(p.faint, bg), 3, name)
                self.assertGreaterEqual(contrast(p.accent, bg), 4.5, name)
            self.assertGreaterEqual(contrast(p.accent_ink, p.accent), 4.5, name)

    def test_every_card_follows_the_theme(self):
        sunset = night.get_palette("sunset")
        for svg in (night.render_hero(PROFILE, sunset), night.render_about(PROFILE, sunset),
                    night.render_project(PROFILE["projects"][0], 0, sunset), night.render_tools(PROFILE, sunset),
                    night.render_link({"label": "Site", "url": "https://x.dev"}, 0, sunset)):
            self.assertIn(sunset.accent, svg)
            self.assertIn(sunset.bg_top, svg)
            self.assertNotIn(night.NEON.accent, svg)
            self.assertNotIn(night.NEON.bg_top, svg)

    def test_stick_figures_follow_the_theme(self):
        paper = night.get_palette("paper")
        self.assertIn(paper.stick, night.Crew(paper).css())


class FitTest(unittest.TestCase):
    def test_short_text_is_left_alone(self):
        self.assertEqual(night.fit("hello", 10), "hello")

    def test_long_text_ends_in_an_ellipsis_within_the_limit(self):
        self.assertEqual(night.fit("hello wonderful world", 12), "hello wonde…")


class CrewTest(unittest.TestCase):
    def test_a_figure_has_a_head_a_body_and_four_limbs(self):
        crew = night.Crew()
        root = parse_svg(f'<svg xmlns="http://www.w3.org/2000/svg">{crew.add("walk", 100, 200)}</svg>')
        self.assertEqual(len([c for c in root.iter(SVG_NS + "circle") if c.get("class") == "head"]), 1)
        limbs = [g for g in root.iter(SVG_NS + "g") if "limb" in (g.get("class") or "").split()]
        self.assertEqual(len(limbs), 4)

    def test_every_kind_draws(self):
        crew = night.Crew()
        for kind in night.KINDS:
            parse_svg(f'<svg xmlns="http://www.w3.org/2000/svg">{crew.add(kind, 50, 50)}</svg>')

    def test_unknown_kinds_are_refused(self):
        with self.assertRaises(ValueError):
            night.Crew().add("moonwalk", 0, 0)

    def test_pacing_figures_get_their_own_keyframes(self):
        crew = night.Crew()
        crew.add("run", 10, 100, pace=200)
        crew.add("walk", 10, 100, pace=120)
        css = crew.css()
        self.assertIn("@keyframes pace-0", css)
        self.assertIn("@keyframes pace-1", css)

    def test_pacing_turns_the_figure_round_at_each_end(self):
        crew = night.Crew()
        crew.add("walk", 10, 100, pace=120)
        self.assertIn("scaleX(-1)", crew.css())

    def test_pace_distance_allows_for_the_figure_scale(self):
        crew = night.Crew()
        crew.add("walk", 10, 100, scale=0.5, pace=100)
        self.assertIn("translateX(200.0px)", crew.css())

    def test_standing_figures_rest_with_legs_and_arms_apart_when_motion_is_off(self):
        css = night.Crew().css()
        self.assertRegex(css, r"\.leg-a,\.arm-b\{transform:rotate\(\d+deg\)\}")
        self.assertRegex(css, r"\.leg-b,\.arm-a\{transform:rotate\(-\d+deg\)\}")

    def test_turning_round_pivots_on_the_feet_not_the_moving_outline(self):
        self.assertIn(".face{transform-origin:0 0}", night.Crew().css())

    def test_only_standing_kinds_can_pace(self):
        with self.assertRaises(ValueError):
            night.Crew().add("sit", 0, 0, pace=50)


class HeroTest(FirstFrameMixin, unittest.TestCase):
    def setUp(self):
        self.svg = night.render_hero(PROFILE)
        self.root = self.check_card(self.svg, night.FULL)

    def test_shows_name_handle_and_status(self):
        text = all_text(self.root)
        self.assertIn("Manpreet Kaur", text)
        self.assertIn("@ManpreetKaur04", text)
        self.assertIn("Tests first, always", text)

    def test_role_line_adds_focus_only_while_it_fits(self):
        role = next(t for t in texts(self.root) if t.startswith("Software engineer"))
        self.assertIn("Elixir", role)
        self.assertLessEqual(night.sans_width(role, night.ROLE_SIZE), night.HERO_TEXT_W)

    def test_a_long_name_shrinks_to_fit(self):
        long = {**PROFILE, "name": "Maximiliana Wolfeschlegelsteinhausen"}
        root = parse_svg(night.render_hero(long))
        name = next(t for t in root.iter(SVG_NS + "text") if "name" in (t.get("class") or "").split())
        width = night.sans_width("".join(name.itertext()), float(name.get("font-size")), bold=True)
        self.assertLessEqual(width, night.HERO_TEXT_W)

    def circles(self, cls):
        return [c for c in self.root.iter(SVG_NS + "circle") if c.get("class") == cls]

    def test_draws_an_atom_with_four_orbits_and_an_electron_on_each(self):
        self.assertEqual(len(self.circles("orbit")), 4)
        self.assertEqual(len(self.circles("electron")), 4)

    def test_each_orbit_turns_at_its_own_speed(self):
        speeds = re.findall(r"\.spin-\d\{animation:spin ([\d.]+)s linear infinite\}", self.svg)
        self.assertEqual(len(speeds), 4)
        self.assertEqual(len(set(speeds)), 4)
        self.assertIn("@keyframes spin{to{transform:rotate(360deg)}}", self.svg)

    def test_the_nucleus_shows_code_brackets(self):
        self.assertIn("&lt;/&gt;", self.svg)

    def test_the_atom_fits_on_the_card_beside_the_name(self):
        r = max(float(c.get("r")) for c in self.circles("orbit"))
        self.assertGreaterEqual(night.ATOM_CX - r, 44 + night.HERO_TEXT_W)
        self.assertLessEqual(night.ATOM_CX + r, night.FULL - 16)
        self.assertGreaterEqual(night.ATOM_CY - r, 8)
        self.assertLessEqual(night.ATOM_CY + r, night.HERO_H - 8)

    def test_has_a_dotted_grid_behind_it(self):
        self.assertIn('fill="url(#dots)"', self.svg)

    def test_the_name_card_has_no_stick_figures(self):
        self.assertNotIn('class="stick', self.svg)

    def test_escapes_text(self):
        svg = night.render_hero({**PROFILE, "status": "R&D <lab>"})
        parse_svg(svg)
        self.assertIn("R&amp;D &lt;lab&gt;", svg)


class AboutTest(FirstFrameMixin, unittest.TestCase):
    def setUp(self):
        self.svg = night.render_about(PROFILE)
        self.root = self.check_card(self.svg, night.FULL)

    def items(self, root=None):
        root = root if root is not None else self.root
        return [g for g in root.iter(SVG_NS + "g") if (g.get("class") or "").startswith("item")]

    def test_one_rotating_item_per_project(self):
        self.assertEqual(len(self.items()), len(PROFILE["projects"]))

    def test_the_first_item_shows_on_the_first_frame_and_the_rest_wait(self):
        first, *rest = self.items()
        self.assertNotEqual(first.get("opacity"), "0")
        self.assertTrue(all(g.get("opacity") == "0" for g in rest))

    def test_uses_the_projects_question(self):
        self.assertIn("without making things up?", all_text(self.root))

    def test_a_project_without_a_question_gets_one(self):
        self.assertIn("What is Docu-Mind?", all_text(self.root))

    def test_shows_what_im_doing_right_now(self):
        self.assertIn("multi-tenant sales software", all_text(self.root))

    def test_text_fits_the_card(self):
        for t in self.root.iter(SVG_NS + "text"):
            content = "".join(t.itertext())
            size = float(t.get("font-size"))
            bold = t.get("font-weight") == "700"
            width = (night.sans_width(content, size, bold) if "sans" in (t.get("class") or "")
                     else len(content) * size * 0.6)
            x = float(t.get("x"))
            left = x - width if t.get("text-anchor") == "end" else x
            self.assertGreaterEqual(left, 0, content)
            self.assertLessEqual(left + width, night.FULL - 16, content)

    def test_a_long_right_now_line_is_shortened(self):
        root = parse_svg(night.render_about({**PROFILE, "now": "building things " * 30}))
        line = next(t for t in texts(root) if t.startswith("Right now"))
        self.assertTrue(line.endswith("…"))
        self.assertLessEqual(62 + night.sans_width(line, 15, bold=True), night.FULL - 24)

    def test_has_a_stick_figure(self):
        self.assertIn('class="stick', self.svg)


class ProjectTest(FirstFrameMixin, unittest.TestCase):
    def setUp(self):
        self.svg = night.render_project(PROFILE["projects"][0], 0)
        self.root = self.check_card(self.svg, night.HALF)

    def test_shows_name_description_stack_and_a_way_in(self):
        text = all_text(self.root)
        self.assertIn("AI Legal Compliance Auditor", text)
        self.assertIn("Scans sales agreements", text)
        self.assertIn("Python · LlamaIndex · Claude API", text)
        self.assertIn("open repo", text)

    def test_description_wraps_inside_the_card(self):
        lines = [t for t in self.root.iter(SVG_NS + "text") if t.get("class") == "sans desc"]
        self.assertGreaterEqual(len(lines), 2)
        for t in lines:
            width = night.sans_width("".join(t.itertext()), float(t.get("font-size")))
            self.assertLessEqual(float(t.get("x")) + width, night.HALF - 20)

    def test_a_very_long_name_is_shortened(self):
        root = parse_svg(night.render_project({**PROFILE["projects"][0], "name": "Name " * 30}, 0))
        title = root.findall(SVG_NS + "text")[0]
        width = night.sans_width("".join(title.itertext()), float(title.get("font-size")), bold=True)
        self.assertLessEqual(24 + width, night.HALF - 24)

    def test_a_very_long_description_is_cut_to_four_lines(self):
        project = {**PROFILE["projects"][0], "description": "word " * 200}
        root = parse_svg(night.render_project(project, 0))
        lines = [t for t in root.iter(SVG_NS + "text") if t.get("class") == "sans desc"]
        self.assertEqual(len(lines), night.DESC_LINES)
        self.assertEqual(night.DESC_LINES, 4)
        self.assertTrue("".join(lines[-1].itertext()).endswith("…"))

    def test_has_a_stick_figure(self):
        self.assertIn('class="stick', self.svg)


class ToolsTest(FirstFrameMixin, unittest.TestCase):
    def setUp(self):
        self.svg = night.render_tools(PROFILE)
        self.root = self.check_card(self.svg, night.FULL)

    def tiles(self, root=None):
        root = root if root is not None else self.root
        return [g for g in root.iter(SVG_NS + "g") if (g.get("class") or "").startswith("tile")]

    def test_one_tile_per_tool_without_repeats(self):
        self.assertEqual(len(self.tiles()), 5)  # Elixir, Python, SQL, PostgreSQL, Oban

    def test_known_tools_get_their_logo_and_unknown_ones_their_name(self):
        logos = [g for g in self.tiles() if g.get("class") == "tile logo"]
        named = [g for g in self.tiles() if g.get("class") == "tile named"]
        self.assertEqual(len(logos), 3)
        self.assertEqual({"".join(t.itertext()) for g in named for t in g.iter(SVG_NS + "text")}, {"SQL", "Oban"})

    def test_tiles_stay_inside_the_card_and_wrap_onto_more_rows(self):
        many = {**PROFILE, "stack": [{"code": "X", "items": [f"Tool number {i}" for i in range(30)]}]}
        root = parse_svg(night.render_tools(many))
        height = float(root.get("height"))
        for g in self.tiles(root):
            rect = g.find(SVG_NS + "rect")
            x, y = float(rect.get("x")), float(rect.get("y"))
            self.assertGreaterEqual(x, 16)
            self.assertLessEqual(x + float(rect.get("width")), night.FULL - 16)
            self.assertLessEqual(y + float(rect.get("height")), height - 16)
        self.assertGreater(height, float(self.root.get("height")))

    def test_logos_that_would_vanish_into_the_card_use_the_text_colour(self):
        self.assertEqual(night.readable("#092E20", night.NEON), night.NEON.ink)
        self.assertEqual(night.readable("#61DAFB", night.NEON), "#61DAFB")
        paper = night.get_palette("paper")
        self.assertEqual(night.readable("#61DAFB", paper), paper.ink)

    def test_has_a_stick_figure(self):
        self.assertIn('class="stick', self.svg)


class LinkTest(FirstFrameMixin, unittest.TestCase):
    def test_shows_the_label_and_where_it_goes(self):
        svg = night.render_link({"label": "LinkedIn", "url": "https://www.linkedin.com/in/someone"}, 0)
        root = self.check_card(svg, night.LINK_W)
        self.assertIn("LinkedIn", all_text(root))
        self.assertIn("linkedin.com/in/someone", all_text(root))

    def test_a_long_address_is_shortened_to_fit(self):
        svg = night.render_link({"label": "Site", "url": "https://" + "a" * 80 + ".dev"}, 1)
        root = parse_svg(svg)
        value = next(t for t in root.iter(SVG_NS + "text") if "value" in (t.get("class") or "").split())
        width = night.sans_width("".join(value.itertext()), float(value.get("font-size")), bold=True)
        self.assertLessEqual(float(value.get("x")) + width, night.LINK_W - 30)


NIGHT = {**PROFILE, "links": [{"label": "LinkedIn", "url": "https://linkedin.com/in/x"}]}


class ReadmeTest(unittest.TestCase):
    def setUp(self):
        self.readme = cards.build_readme(NIGHT)

    def order(self, *names):
        return [self.readme.index(n) for n in names]

    def test_sections_come_in_order(self):
        positions = self.order("assets/hero.svg", "assets/about.svg", "assets/link-1.svg",
                               "assets/project-1.svg", "assets/tools.svg", "assets/activity.svg",
                               "assets/snake.svg")
        self.assertEqual(positions, sorted(positions))

    def test_projects_and_links_are_clickable(self):
        self.assertIn('<a href="https://github.com/ManpreetKaur04/Docu-Mind"><img src="assets/project-2.svg"', self.readme)
        self.assertIn('<a href="https://linkedin.com/in/x"><img src="assets/link-1.svg"', self.readme)

    def test_no_links_row_without_links(self):
        self.assertNotIn("link-1.svg", cards.build_readme(PROFILE))

    def test_every_image_has_alt_text(self):
        for img in re.findall(r"<img [^>]*>", self.readme):
            self.assertRegex(img, r'alt="[^"]{10,}"')

    def test_build_writes_every_card_and_clears_out_old_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "assets").mkdir()
            for stale in ("notes.svg", "stack.svg", "board.svg", "link-3.svg", "snake.svg"):
                (tmp / "assets" / stale).write_text("<svg/>")
            (tmp / "profile.json").write_text(json.dumps(NIGHT))
            cards.main(["--profile", str(tmp / "profile.json"), "--out", str(tmp / "assets"),
                        "--readme", str(tmp / "README.md")])
            written = sorted(p.name for p in (tmp / "assets").iterdir())
            self.assertEqual(written, ["about.svg", "hero.svg", "link-1.svg", "project-1.svg",
                                       "project-2.svg", "snake.svg", "tools.svg"])
            for name in written:
                if name != "snake.svg":  # drawn by the nightly job; the stale one is left alone
                    parse_svg((tmp / "assets" / name).read_text())

    def test_the_theme_in_profile_json_colours_the_cards(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "profile.json").write_text(json.dumps({**NIGHT, "theme": "forest"}))
            cards.main(["--profile", str(tmp / "profile.json"), "--out", str(tmp / "assets"),
                        "--readme", str(tmp / "README.md")])
            self.assertIn(night.get_palette("forest").accent, (tmp / "assets" / "hero.svg").read_text())


if __name__ == "__main__":
    unittest.main()
