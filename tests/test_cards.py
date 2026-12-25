import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import SVG_NS, parse_svg

import blueprint as bp
import cards

PROFILE = {
    "login": "ManpreetKaur04",
    "name": "Manpreet Kaur",
    "role": "Software engineer",
    "tagline": "Full-stack products & AI tools with guardrails.",
    "focus": ["Elixir", "Python", "TypeScript"],
    "links": [
        {"label": "LinkedIn", "url": "https://example.com/in/someone"},
    ],
    "notes": [
        "Building a multi-tenant platform in Elixir and Phoenix.",
        "AI features get a deterministic backstop <always>.",
    ],
    "projects": [
        {
            "name": "R&D <Auditor>",
            "url": "https://github.com/ManpreetKaur04/ai-legal-compliance-auditor",
            "description": "Checks agreements for missing clauses. " * 12,
            "stack": ["Python", "LlamaIndex", "Claude API"],
        },
        {
            "name": "Valuation Predictor",
            "url": "https://github.com/ManpreetKaur04/property-valuation-predictor",
            "description": "Forecasts property values a year out.",
            "stack": ["Python", "XGBoost"],
        },
    ],
    "stack": [
        {"code": "LANG", "items": ["Elixir", "Python", "TypeScript", "SQL"]},
        {"code": "OPS", "items": ["Docker", "Terraform"]},
    ],
}


def texts(root):
    return [t for t in root.iter(SVG_NS + "text")]


def font_size(el):
    return float(el.get("font-size"))


class HeroTest(unittest.TestCase):
    def test_valid_svg_with_name_role_and_focus(self):
        svg = cards.render_hero(PROFILE)
        parse_svg(svg)
        self.assertIn("MANPREET KAUR", svg)
        self.assertIn("Software engineer", svg)
        self.assertIn("Elixir", svg)
        self.assertIn("&amp;", svg)  # tagline's & is escaped


class NotesTest(unittest.TestCase):
    def test_numbers_each_note_and_escapes_it(self):
        svg = cards.render_notes(PROFILE)
        parse_svg(svg)
        self.assertIn("&lt;always&gt;", svg)
        self.assertRegex(svg, r">1\.<")
        self.assertRegex(svg, r">2\.<")

    def test_height_grows_with_the_notes(self):
        short = parse_svg(cards.render_notes({**PROFILE, "notes": ["one"]}))
        long = parse_svg(cards.render_notes({**PROFILE, "notes": ["one " * 60] * 4}))
        self.assertGreater(int(long.get("height")), int(short.get("height")))


class ProjectCardTest(unittest.TestCase):
    def setUp(self):
        self.project = PROFILE["projects"][0]
        self.svg = cards.render_project(self.project, "A")
        self.root = parse_svg(self.svg)

    def test_escapes_the_name(self):
        self.assertIn("R&amp;D &lt;Auditor&gt;", self.svg)

    def test_labels_the_detail_letter(self):
        self.assertIn("DETAIL A", self.svg)

    def test_long_descriptions_are_clamped_and_every_line_fits_the_card(self):
        width = int(self.root.get("width"))
        for t in texts(self.root):
            content = "".join(t.itertext())
            x = float(t.get("x"))
            anchor = t.get("text-anchor", "start")
            w = bp.text_width(content, font_size(t), float(t.get("letter-spacing", 0)))
            left = x - w if anchor == "end" else x
            self.assertGreaterEqual(left, 0, content)
            self.assertLessEqual(left + w, width, content)
        self.assertIn("…", self.svg)

    def test_a_four_line_description_is_not_cut(self):
        desc = " ".join(["word"] * 38)  # four lines at the card's width
        svg = cards.render_project({**self.project, "name": "Short", "description": desc}, "B")
        self.assertNotIn("…", svg)

    def test_shows_the_stack(self):
        self.assertIn("LlamaIndex", self.svg)


class StackTest(unittest.TestCase):
    def test_lists_each_row(self):
        svg = cards.render_stack(PROFILE)
        parse_svg(svg)
        for row in PROFILE["stack"]:
            self.assertIn(row["code"], svg)
            for item in row["items"]:
                self.assertIn(item, svg)


class ReadmeTest(unittest.TestCase):
    def setUp(self):
        self.md = cards.build_readme(PROFILE)

    def test_links_each_project_card_to_its_repo(self):
        for i, p in enumerate(PROFILE["projects"]):
            self.assertIn(f'href="{p["url"]}"', self.md)
            self.assertIn(f'assets/project-{i + 1}.svg', self.md)

    def test_alt_text_is_escaped_and_descriptive(self):
        self.assertIn('alt="R&amp;D &lt;Auditor&gt;: Checks agreements', self.md)

    def test_includes_every_sheet(self):
        for name in ("hero", "notes", "stack", "activity"):
            self.assertIn(f"assets/{name}.svg", self.md)

    def test_has_a_links_row_only_when_there_are_links(self):
        self.assertIn("https://example.com/in/someone", self.md)
        bare = cards.build_readme({**PROFILE, "links": []})
        self.assertNotIn("example.com", bare)

    def test_every_img_has_alt_text(self):
        for tag in re.findall(r"<img [^>]*>", self.md):
            self.assertRegex(tag, r'alt="[^"]+"')


class MainTest(unittest.TestCase):
    def test_writes_every_card_and_the_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "profile.json").write_text(json.dumps(PROFILE))
            cards.main(["--profile", str(tmp / "profile.json"), "--out", str(tmp / "assets"),
                        "--readme", str(tmp / "README.md")])
            for name in ("hero", "notes", "stack", "project-1", "project-2"):
                parse_svg((tmp / "assets" / f"{name}.svg").read_text())
            self.assertIn("assets/hero.svg", (tmp / "README.md").read_text())


def assert_text_fits(test, root):
    width = int(root.get("width"))
    for t in texts(root):
        content = "".join(t.itertext())
        x = float(t.get("x"))
        w = bp.text_width(content, font_size(t), float(t.get("letter-spacing", 0)))
        left = x - w if t.get("text-anchor", "start") == "end" else x
        if t.get("text-anchor") == "middle":
            left = x - w / 2
        test.assertGreaterEqual(left, 0, content)
        test.assertLessEqual(left + w, width, content)


class ThemedCardsTest(unittest.TestCase):
    def test_each_project_card_gets_its_own_accent(self):
        theme = bp.get_theme("blueprint")
        a = cards.render_project(PROFILE["projects"][0], "A", theme, 0)
        b = cards.render_project(PROFILE["projects"][1], "B", theme, 1)
        self.assertIn(f'fill="{theme.accents[0]}"', a)
        self.assertIn(f'fill="{theme.accents[1]}"', b)
        self.assertNotIn(f'fill="{theme.accents[1]}"', a)

    def test_stack_rows_use_different_accents(self):
        theme = bp.get_theme("blueprint")
        svg = cards.render_stack(PROFILE, theme)
        self.assertIn(f'stroke="{theme.accents[0]}"', svg)
        self.assertIn(f'stroke="{theme.accents[1]}"', svg)

    def test_every_theme_renders_every_sheet_and_text_fits(self):
        for theme in bp.THEMES.values():
            with self.subTest(theme=theme.name):
                parse_svg(cards.render_hero(PROFILE, theme))
                parse_svg(cards.render_notes(PROFILE, theme))
                parse_svg(cards.render_stack(PROFILE, theme))
                for i, p in enumerate(PROFILE["projects"]):
                    assert_text_fits(self, parse_svg(cards.render_project(p, "AB"[i], theme, i)))

    def test_gradient_name_in_a_theme_that_has_one(self):
        svg = cards.render_hero(PROFILE, bp.get_theme("dusk"))
        self.assertIn('fill="url(#namefill)"', svg)

    def test_print_theme_offsets_a_second_copy_of_the_name(self):
        svg = cards.render_hero(PROFILE, bp.get_theme("riso"))
        self.assertEqual(svg.count(">MANPREET KAUR<"), 2)

    def test_main_uses_the_profiles_theme(self):
        riso = bp.get_theme("riso")
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "profile.json").write_text(json.dumps({**PROFILE, "theme": "riso"}))
            cards.main(["--profile", str(tmp / "profile.json"), "--out", str(tmp / "assets"),
                        "--readme", str(tmp / "README.md")])
            self.assertIn(riso.bg, (tmp / "assets" / "hero.svg").read_text())

class ArcadeCardsTest(unittest.TestCase):
    def setUp(self):
        self.t = bp.get_theme("arcade")

    def test_hero_spells_the_name_in_pixel_letters(self):
        svg = cards.render_hero(PROFILE, self.t)
        parse_svg(svg)
        self.assertIn('class="pixel"', svg)
        self.assertIn("PLAYER 1", svg)

    def test_a_long_pixel_name_still_clears_the_title_block(self):
        svg = cards.render_hero({**PROFILE, "name": "Maximiliana Wolfeschlegelsteinhausen"}, self.t)
        runs = re.findall(r"M([\d.]+) [\d.]+h([\d.]+)", svg)
        self.assertTrue(runs)
        self.assertLessEqual(max(float(x) + float(w) for x, w in runs), 590)

    def test_projects_are_levels_you_start(self):
        svg = cards.render_project(PROFILE["projects"][1], "B", self.t, 1)
        self.assertIn("LEVEL 2", svg)
        self.assertIn("PRESS START", svg)

    def test_notes_become_a_quest_log(self):
        self.assertIn("QUEST LOG", cards.render_notes(PROFILE, self.t))

    def test_stack_becomes_an_inventory(self):
        self.assertIn("INVENTORY", cards.render_stack(PROFILE, self.t))

class GameCardsTest(unittest.TestCase):
    def test_every_game_theme_letters_the_name_in_pixels_and_numbers_its_projects(self):
        for theme in bp.THEMES.values():
            if not theme.game:
                continue
            with self.subTest(theme=theme.name):
                self.assertIn('class="pixel"', cards.render_hero(PROFILE, theme))
                card = cards.render_project(PROFILE["projects"][1], "B", theme, 1)
                self.assertIn(bp.words(theme)["project"].format(letter="B", n=2), card)
                self.assertIn(bp.esc(bp.words(theme)["cta"]), card)

if __name__ == "__main__":
    unittest.main()
