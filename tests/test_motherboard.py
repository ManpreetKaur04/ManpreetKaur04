import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import SVG_NS, parse_svg

import blueprint as bp
import cards
import motherboard as mb

PROFILE = {
    "login": "ManpreetKaur04",
    "name": "Manpreet Kaur",
    "role": "Software engineer",
    "tagline": "Full-stack products & AI tools.",
    "focus": ["Elixir", "Python"],
    "links": [],
    "notes": ["One note."],
    "projects": [
        {"name": f"Project {i}", "url": f"https://github.com/x/p{i}", "description": "d", "stack": ["Py"]}
        for i in range(1, 5)
    ],
    "stack": [
        {"code": "LANG", "items": ["Elixir", "Python", "TypeScript", "SQL"]},
        {"code": "WEB", "items": ["Phoenix", "LiveView", "FastAPI", "Django", "React"]},
        {"code": "AI/ML", "items": ["Claude API", "LlamaIndex", "LangChain", "scikit-learn"]},
        {"code": "DATA", "items": ["PostgreSQL", "Oban", "Redis", "Chroma"]},
        {"code": "OPS", "items": ["Docker", "Terraform", "AWS", "Fly.io", "GitHub Actions"]},
    ],
}


def flat_texts(root):
    """Text drawn flat on the image (not printed on the board in perspective)."""
    printed = set()
    for g in root.iter(SVG_NS + "g"):
        if "silk" in g.get("class", "").split():
            printed.update(id(t) for t in g.iter(SVG_NS + "text"))
    return [t for t in root.iter(SVG_NS + "text") if id(t) not in printed]


def inside(point, polygon):
    """Strictly inside a convex polygon whose corners are listed in order."""
    px, py = point
    signs = set()
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
        if cross == 0:
            return False
        signs.add(cross > 0)
    return len(signs) == 1


class IsoTest(unittest.TestCase):
    def test_the_back_corner_of_the_board_is_the_origin(self):
        self.assertEqual(mb.iso(0, 0), (mb.OX, mb.OY))

    def test_x_runs_right_and_down(self):
        x, y = mb.iso(100, 0)
        self.assertGreater(x, mb.OX)
        self.assertGreater(y, mb.OY)

    def test_y_runs_left_and_down(self):
        x, y = mb.iso(0, 100)
        self.assertLess(x, mb.OX)
        self.assertGreater(y, mb.OY)

    def test_height_lifts_straight_up(self):
        x0, y0 = mb.iso(50, 50, 0)
        x1, y1 = mb.iso(50, 50, 20)
        self.assertEqual(x0, x1)
        self.assertLess(y1, y0)

    def test_a_box_shows_three_faces(self):
        self.assertEqual(mb.box((0, 0, 10, 10, 0, 5), "#111", "#222", "#333").count("<polygon"), 3)


def apart(tops, heights, spacing):
    return all(tops[i] + heights[i] + spacing <= tops[i + 1] for i in range(len(tops) - 1))


class LayoutTest(unittest.TestCase):
    def test_leaves_boxes_where_they_want_to_be_when_there_is_room(self):
        self.assertEqual(mb.layout_column([100, 300], [50, 50], top=50, bottom=500, spacing=8), [100, 300])

    def test_pushes_crowded_boxes_apart_by_their_heights(self):
        tops = mb.layout_column([100, 110, 120], [40, 70, 40], top=50, bottom=500, spacing=8)
        self.assertTrue(apart(tops, [40, 70, 40], 8))

    def test_keeps_boxes_inside_their_room(self):
        heights = [40, 40, 40]
        tops = mb.layout_column([480, 490, 500], heights, top=50, bottom=500, spacing=8)
        self.assertLessEqual(tops[-1] + heights[-1], 500)
        self.assertGreaterEqual(tops[0], 50)
        self.assertTrue(apart(tops, heights, 8))

    def test_keeps_the_order_it_was_given(self):
        tops = mb.layout_column([300, 100, 200], [20, 20, 20], top=50, bottom=500, spacing=8)
        self.assertEqual(tops, sorted(tops))


class WrapItemsTest(unittest.TestCase):
    def test_short_lists_stay_on_one_line(self):
        self.assertEqual(mb.wrap_items(["Elixir", "Python"], 29), ("Elixir · Python",))

    def test_lines_break_between_items_and_are_balanced(self):
        self.assertEqual(mb.wrap_items(["Elixir", "Python", "TypeScript", "SQL"], 29),
                         ("Elixir · Python", "TypeScript · SQL"))

    def test_a_long_row_uses_three_lines_without_cutting_anything(self):
        items = ["Claude API", "LlamaIndex", "LangChain", "scikit-learn", "XGBoost", "pandas"]
        lines = mb.wrap_items(items, 29)
        self.assertEqual(len(lines), 3)
        self.assertEqual(" · ".join(lines), " · ".join(items))


class LabelsTest(unittest.TestCase):
    def test_each_known_stack_row_sits_on_a_part(self):
        titles = {label.title for label in mb.board_labels(PROFILE)}
        for title in ("CPU · LANGUAGES", "CHIPSET · WEB", "GPU · AI / ML", "MEMORY · DATA", "POWER · OPS"):
            self.assertIn(title, titles)

    def test_unknown_codes_are_left_off(self):
        profile = {**PROFILE, "stack": PROFILE["stack"] + [{"code": "MISC", "items": ["Zig"]}]}
        text = " ".join(" ".join(label.lines) for label in mb.board_labels(profile))
        self.assertNotIn("Zig", text)

    def test_links_go_on_the_io_ports(self):
        linked = {**PROFILE, "links": [{"label": "LinkedIn", "url": "https://x"}]}
        io = next(l for l in mb.board_labels(linked) if l.part == "io")
        self.assertIn("LinkedIn", " ".join(io.lines))

    def test_without_links_the_io_ports_show_the_github_profile(self):
        io = next(l for l in mb.board_labels(PROFILE) if l.part == "io")
        self.assertIn("github.com/ManpreetKaur04", " ".join(io.lines))

    def test_long_item_lists_wrap_onto_two_lines(self):
        ops = next(l for l in mb.board_labels(PROFILE) if l.part == "power")
        self.assertEqual(len(ops.lines), 2)


class RenderBoardTest(unittest.TestCase):
    def setUp(self):
        self.svg = mb.render_board(PROFILE)
        self.root = parse_svg(self.svg)

    def test_is_an_accessible_svg(self):
        self.assertEqual(self.root.tag, SVG_NS + "svg")
        self.assertIn("Manpreet Kaur", self.root.find(SVG_NS + "title").text)

    def test_prints_the_name_on_the_board(self):
        printed = [
            "".join(t.itertext())
            for g in self.root.iter(SVG_NS + "g") if "silk" in g.get("class", "").split()
            for t in g.iter(SVG_NS + "text")
        ]
        self.assertIn("MANPREET KAUR", printed)

    def test_shows_every_stack_item(self):
        for row in PROFILE["stack"]:
            for item in row["items"]:
                self.assertIn(item, self.svg)

    def test_one_empty_slot_per_project(self):
        self.assertEqual(self.svg.count('class="slot"'), 4)

    def test_no_more_than_four_slots(self):
        many = {**PROFILE, "projects": PROFILE["projects"] * 2}
        self.assertEqual(mb.render_board(many).count('class="slot"'), 4)

    def test_a_signal_pulses_along_every_trace(self):
        traces = self.svg.count('class="trace"')
        self.assertGreater(traces, 10)
        self.assertEqual(self.svg.count('class="pulse"'), traces)

    def test_flat_text_fits_inside_the_image(self):
        width = int(self.root.get("width"))
        for t in flat_texts(self.root):
            content = "".join(t.itertext())
            w = bp.text_width(content, float(t.get("font-size")), float(t.get("letter-spacing", 0)))
            x = float(t.get("x"))
            left = {"end": x - w, "middle": x - w / 2}.get(t.get("text-anchor"), x)
            self.assertGreaterEqual(left, 0, content)
            self.assertLessEqual(left + w, width, content)

    def label_boxes(self, svg_root=None):
        root = svg_root if svg_root is not None else self.root
        return [
            (float(r.get("x")), float(r.get("y")), float(r.get("width")), float(r.get("height")))
            for r in root.iter(SVG_NS + "rect") if r.get("class") == "label"
        ]

    def test_one_label_box_per_label(self):
        self.assertEqual(len(self.label_boxes()), len(mb.board_labels(PROFILE)))

    def test_labels_do_not_overlap(self):
        boxes = self.label_boxes()
        for i, (x1, y1, w1, h1) in enumerate(boxes):
            for x2, y2, w2, h2 in boxes[i + 1:]:
                overlap = x1 < x2 + w2 and x2 < x1 + w1 and y1 < y2 + h2 and y2 < y1 + h1
                self.assertFalse(overlap, ((x1, y1), (x2, y2)))

    def test_labels_sit_clear_of_the_board(self):
        board = [(0, 0), (mb.BW, 0), (mb.BW, mb.BD), (0, mb.BD)]
        # The board's outline, and the outline raised to the tallest part on it.
        outlines = [[mb.iso(x, y, z) for x, y in board] for z in (0, mb.TALLEST)]
        for x, y, w, h in self.label_boxes():
            for corner in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
                for outline in outlines:
                    self.assertFalse(inside(corner, outline), corner)

    def test_label_text_lines_up_on_the_left_in_both_columns(self):
        for t in flat_texts(self.root):
            if "label" in (t.get("class") or ""):
                self.assertIn(t.get("text-anchor"), (None, "start"))

    def test_nothing_in_a_real_stack_row_is_cut_off(self):
        ai = ["Claude API", "LlamaIndex", "LangChain", "scikit-learn", "XGBoost", "pandas"]
        profile = {**PROFILE, "stack": [{"code": "AI/ML", "items": ai}]}
        root = parse_svg(mb.render_board(profile))
        drawn = " ".join("".join(t.itertext()) for t in flat_texts(root))
        self.assertNotIn("…", drawn)
        for item in ai:
            self.assertIn(item, drawn)
        for x, y, w, h in self.label_boxes(root):
            self.assertLessEqual(y + h, int(root.get("height")))

    def test_nothing_starts_invisible(self):
        self.assertNotIn("scale(0)", self.svg)
        self.assertNotRegex(self.svg, r"from\{[^}]*opacity:0[;}]")

    def test_respects_reduced_motion(self):
        self.assertIn("prefers-reduced-motion", self.svg)

    def test_escapes_text(self):
        svg = mb.render_board({**PROFILE, "name": "R&D <Lab>"})
        parse_svg(svg)
        self.assertIn("R&amp;D &lt;LAB&gt;", svg)

    def test_a_long_name_shrinks_to_fit_its_spot_on_the_board(self):
        svg = mb.render_board({**PROFILE, "name": "Maximiliana Wolfeschlegelsteinhausen"})
        root = parse_svg(svg)
        name = next(t for g in root.iter(SVG_NS + "g") if "silk" in g.get("class", "").split()
                    for t in g.iter(SVG_NS + "text") if t.get("class") == "name")
        width = bp.text_width("".join(name.itertext()), float(name.get("font-size")),
                              float(name.get("letter-spacing", 0)))
        self.assertLessEqual(width, mb.NAME_SPACE)


class DesignSwitchTest(unittest.TestCase):
    def test_motherboard_design_draws_the_board_and_leads_the_readme_with_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "profile.json").write_text(json.dumps({**PROFILE, "design": "motherboard"}))
            cards.main(["--profile", str(tmp / "profile.json"), "--out", str(tmp / "assets"),
                        "--readme", str(tmp / "README.md")])
            parse_svg((tmp / "assets" / "board.svg").read_text())
            readme = (tmp / "README.md").read_text()
            self.assertIn("assets/board.svg", readme)
            self.assertNotIn("assets/hero.svg", readme)
            self.assertNotIn("assets/stack.svg", readme)
            self.assertLess(readme.index("assets/board.svg"), readme.index("assets/notes.svg"))

    def test_the_sheets_design_is_unchanged(self):
        readme = cards.build_readme(PROFILE)
        self.assertIn("assets/hero.svg", readme)
        self.assertNotIn("assets/board.svg", readme)


if __name__ == "__main__":
    unittest.main()
