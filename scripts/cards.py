"""Build the profile's sheets and README.md from profile.json.

    python3 scripts/cards.py            # writes assets/*.svg and README.md

Edit profile.json, not the generated files. Set "design" there to "sheets"
(the default) or "motherboard", and "theme" to any name in blueprint.THEMES.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blueprint as bp  # noqa: E402
import motherboard  # noqa: E402
import night  # noqa: E402
from blueprint import Theme  # noqa: E402

FULL = 880          # full-width sheets
HALF = 434          # project cards, two to a row
MARGIN = 24


def _accent(theme: Theme, i: int) -> str:
    return theme.accents[i % len(theme.accents)]


def _accent_cls(theme: Theme, i: int) -> str:
    return f"a{i % len(theme.accents)}"


# ---------------------------------------------------------------- hero


def render_hero(profile: dict, theme: Theme = bp.DEFAULT) -> str:
    t = theme
    name = profile["name"].upper()
    name_size, name_spacing = 44, 6
    x = 40
    name_w = bp.text_width(name, name_size, name_spacing)

    block_x, block_w = (612 if t.offset_shadow else 620), 240
    copy_w = block_x - x - 24
    tag_size = 16
    tag_chars = bp.chars_that_fit(copy_w, tag_size)
    tagline = bp.clamp(bp.wrap(profile["tagline"], tag_chars), 2, tag_chars)
    focus_items = list(profile.get("focus", []))

    role = profile["role"].upper()
    role_size, role_spacing = 12, 2.5
    role_w = bp.text_width(role, role_size, role_spacing)
    dim_y = 118
    dim_x2 = x + max(name_w, role_w + 40)
    mid = (x + dim_x2) / 2
    gap_l, gap_r = mid - role_w / 2 - 10, mid + role_w / 2 + 10

    parts = []
    extra_css = ""
    if t.game:
        # Name in pixel lettering with a drop shadow; role as a blinking prompt.
        scale = bp.fit_pixel_scale(name, block_x - x - 22, 6)
        shadow = max(2, scale // 2)
        parts.append(bp.pixel_text(name, x + shadow, 46 + shadow, scale, fill=t.pixel_shadow or t.ink_faint))
        parts.append(bp.pixel_text(name, x, 46, scale,
                                   fill="url(#namefill)" if t.name_gradient else t.ink))
        parts.append(
            f'<text x="{x}" y="{dim_y + 4.5}" font-size="{role_size}" class="red" font-weight="700" '
            f'letter-spacing="{role_spacing}">▶ {bp.esc(role)}<tspan class="blink">_</tspan></text>'
        )
        extra_css = ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    else:
        if t.offset_shadow:
            parts.append(bp.text(x + 3, 99, name, name_size, weight=700, spacing=name_spacing,
                                 fill=t.offset_shadow))
        parts.append(bp.text(x, 96, name, name_size, weight=700, spacing=name_spacing,
                             fill="url(#namefill)" if t.name_gradient else ""))
        # Dimension line under the name, broken in the middle for the role.
        parts.append(
            f'<path d="M{x} {dim_y}H{gap_l:.1f}M{gap_r:.1f} {dim_y}H{dim_x2:.1f}'
            f"M{x - 5} {dim_y + 5}L{x + 5} {dim_y - 5}M{dim_x2 - 5:.1f} {dim_y + 5}L{dim_x2 + 5:.1f} {dim_y - 5}\" "
            f'stroke="{t.ink_dim}" stroke-width="1" fill="none"/>'
        )
        parts.append(bp.text(mid, dim_y + 4.5, role, role_size, cls="red", anchor="middle", spacing=role_spacing))

    y = 156
    for line in tagline:
        parts.append(bp.text(x, y, line, tag_size))
        y += 23
    if focus_items:
        spans = []
        for i, item in enumerate(focus_items):
            if i:
                spans.append('<tspan class="faint"> · </tspan>')
            spans.append(f'<tspan class="{_accent_cls(t, i)}">{bp.esc(item)}</tspan>')
        parts.append(f'<text x="{x}" y="{y + 4}" font-size="13" font-weight="700">{"".join(spans)}</text>')
    height = max(int(y + 34), 210)

    # Title block, as on the corner of a drawing sheet.
    fields = {"login": profile["login"], "role": profile["role"],
              "main": focus_items[0] if focus_items else profile["role"]}
    rows = [(label, value.format(**fields)) for label, value in bp.words(t)["block"]]
    block_y, row_h = 48, 30
    parts += [
        f'<rect x="{block_x}" y="{block_y}" width="{block_w}" height="{row_h * len(rows)}" '
        f'fill="{t.panel}" stroke="{t.ink_dim}" stroke-width="1"/>',
        f'<path d="M{block_x + 92} {block_y}V{block_y + row_h * len(rows)}" stroke="{t.ink_faint}"/>',
    ]
    value_chars = bp.chars_that_fit(block_w - 92 - 20, 12)
    for i, (label, value) in enumerate(rows):
        ry = block_y + i * row_h
        if i:
            parts.append(f'<path d="M{block_x} {ry}H{block_x + block_w}" stroke="{t.ink_faint}"/>')
        parts.append(bp.text(block_x + 10, ry + 19, label, 9.5, cls="dim", spacing=1.2))
        parts.append(bp.text(block_x + 102, ry + 19.5, bp.clamp([value], 1, value_chars)[0], 12))

    return bp.sheet(
        FULL, height, "\n".join(parts),
        title=f"{profile['name']}: {profile['role']}",
        desc=f"{profile['tagline']} {' · '.join(focus_items)}".strip(),
        label=bp.words(t)["hero"],
        label_right=f"github.com/{profile['login']}",
        extra_css=extra_css,
        theme=t,
    )


# ---------------------------------------------------------------- notes


def render_notes(profile: dict, theme: Theme = bp.DEFAULT) -> str:
    t = theme
    size, leading = 14, 22
    num_x, text_x = 40, 72
    chars = bp.chars_that_fit(FULL - text_x - 40, size)
    title = bp.words(t)["notes_title"]
    if t.game:
        parts = [
            bp.pixel_text(title, num_x + 2, 50, 3, fill=t.pixel_shadow or t.ink_faint),
            bp.pixel_text(title, num_x, 48, 3, fill=t.accents[0]),
        ]
    else:
        parts = [
            bp.text(num_x, 64, title, 15, weight=700, spacing=3),
            f'<path d="M{num_x} 74H{num_x + bp.text_width(title, 15, 3):.0f}" stroke="{t.accent}" stroke-width="2"/>',
        ]
    y = 104
    for i, note in enumerate(profile["notes"], start=1):
        marker = "▶" if t.game else f"{i}."
        parts.append(bp.text(num_x, y, marker, size, cls=_accent_cls(t, i - 1), weight=700))
        for line in bp.wrap(note, chars):
            parts.append(bp.text(text_x, y, line, size))
            y += leading
        y += 8
    height = int(y + 14)
    return bp.sheet(
        FULL, height, "\n".join(parts),
        title="General notes",
        desc=" ".join(f"{i}. {n}" for i, n in enumerate(profile["notes"], start=1)),
        label=bp.words(t)["notes"],
        theme=t,
    )


# ---------------------------------------------------------------- projects


def _repo_path(url: str) -> str:
    return url.split("github.com/", 1)[-1].rstrip("/")


def render_project(project: dict, letter: str, theme: Theme = bp.DEFAULT, index: int = 0) -> str:
    t = theme
    accent = _accent(t, index)
    width, height = HALF, 238
    inner = width - 2 * MARGIN

    bar_w = width - (22 if t.offset_shadow else 16) - 8
    parts = [f'<rect x="12" y="11" width="{bar_w}" height="4" rx="2" fill="{accent}"/>']

    cx, cy, r = width - 42, 44, 16
    if t.game:
        # Level badge: the level number in pixel lettering on a block of the card's colour.
        number = str(index + 1)
        nw = bp.pixel_width(number, 3)
        parts.append(
            f'<rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="{accent}" '
            f'shape-rendering="crispEdges"/>'
            + bp.pixel_text(number, cx - nw / 2, cy - 10.5, 3, fill=t.bg)
        )
    else:
        # Detail callout bubble: letter over sheet number, filled with the card's colour.
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{accent}"/>'
            f'<path d="M{cx - r + 3} {cy}H{cx + r - 3}" stroke="{t.bg}" stroke-width="1"/>'
            + bp.text(cx, cy - 4, letter, 11, anchor="middle", weight=700, fill=t.bg)
            + bp.text(cx, cy + 11, "03", 8.5, anchor="middle", fill=t.bg)
        )

    name_size, desc_size, leading = 19, 13, 19
    name_chars = bp.chars_that_fit(inner - 2 * r - 14, name_size)
    name_lines = bp.clamp(bp.wrap(project["name"], name_chars), 2, name_chars)
    y = 76
    for line in name_lines:
        parts.append(bp.text(MARGIN, y, line, name_size, weight=700))
        y += 24

    stack_y = height - 50
    desc_chars = bp.chars_that_fit(inner, desc_size)
    max_desc = max(1, int((stack_y - 18 - (y + 2)) // leading) + 1)
    y += 2
    for line in bp.clamp(bp.wrap(project["description"], desc_chars), max_desc, desc_chars):
        parts.append(bp.text(MARGIN, y, line, desc_size, cls="dim"))
        y += leading

    stack = " · ".join(project.get("stack", []))
    if stack:
        parts.append(bp.text(MARGIN, stack_y, bp.clamp([stack], 1, bp.chars_that_fit(inner, 12))[0],
                             12, weight=700))

    cta = bp.words(t)["cta"]
    cta_w = bp.text_width(cta, 12)
    parts.append(f'<path d="M{MARGIN} {height - 38}H{width - MARGIN}" stroke="{t.ink_faint}"/>')
    repo = _repo_path(project["url"])
    repo_chars = bp.chars_that_fit(inner - cta_w - 16, 10.5)
    parts.append(bp.text(MARGIN, height - 19, bp.clamp([repo], 1, repo_chars)[0], 10.5, cls="faint"))
    parts.append(bp.text(width - MARGIN, height - 19, cta, 12, cls=_accent_cls(t, index),
                         anchor="end", weight=700))

    return bp.sheet(
        width, height, "\n".join(parts),
        title=project["name"],
        desc=f"{project['description']} Built with {stack}.",
        label=bp.words(t)["project"].format(letter=letter, n=index + 1),
        theme=t,
    )


# ---------------------------------------------------------------- stack


def render_stack(profile: dict, theme: Theme = bp.DEFAULT) -> str:
    t = theme
    code_x, items_x, right = 40, 136, FULL - 40
    size, pad, gap, row_h = 12.5, 9, 8, 32
    col_code, col_items = bp.words(t)["stack_cols"]
    tag_rx = 2 if t.frame == "pixel" else 12
    parts = [
        bp.text(code_x, 62, col_code, 9.5, cls="dim", spacing=1.2),
        bp.text(items_x, 62, col_items, 9.5, cls="dim", spacing=1.2),
        f'<path d="M{code_x} 72H{right}" stroke="{t.ink_dim}"/>',
    ]
    y = 72
    for r, row in enumerate(profile["stack"]):
        colour = _accent(t, r)
        # Lay the items out as tags, wrapping onto extra lines as needed.
        placements, line, x = [], 0, items_x
        for item in row["items"]:
            w = bp.text_width(item, size) + 2 * pad
            if x + w > right and x > items_x:
                line, x = line + 1, items_x
            placements.append((item, x, line, w))
            x += w + gap
        top = y + 10
        parts.append(bp.text(code_x, top + 17, row["code"], 12, cls=_accent_cls(t, r), weight=700, spacing=1.5))
        for item, ix, ln, w in placements:
            ty = top + ln * row_h
            parts.append(
                f'<rect x="{ix:.1f}" y="{ty}" width="{w:.1f}" height="24" rx="{tag_rx}" '
                f'fill="{colour}" fill-opacity="0.16" stroke="{colour}" stroke-width="1.2"/>'
            )
            parts.append(bp.text(ix + pad, ty + 16.5, item, size))
        y = top + (line + 1) * row_h + 2
        parts.append(f'<path d="M{code_x} {y}H{right}" stroke="{t.ink_faint}" stroke-dasharray="3 3"/>')
    height = int(y + 26)
    summary = "; ".join(f"{r['code']}: {', '.join(r['items'])}" for r in profile["stack"])
    return bp.sheet(
        FULL, height, "\n".join(parts),
        title="Materials schedule: the tools I build with",
        desc=summary,
        label=bp.words(t)["stack"],
        label_right=bp.words(t)["stack_right"],
        theme=t,
    )


# ---------------------------------------------------------------- README


def _night_readme(profile: dict) -> str:
    def block(*imgs: str) -> list[str]:
        return ['<p align="center">', *(f"  {i}" for i in imgs), "</p>", ""]

    def img(src: str, alt: str, width: str = "100%", href: str = "") -> str:
        tag = f'<img src="{src}" width="{width}" alt="{bp.esc(alt)}">'
        return f'<a href="{bp.esc(href)}">{tag}</a>' if href else tag

    login = profile["login"]
    questions = " ".join(p.get("question") or f"What is {p['name']}?" for p in profile["projects"])
    out = ["<!-- Generated by scripts/cards.py from profile.json. Edit profile.json, not this file. -->", ""]
    out += block(img("assets/hero.svg", f"{profile['name']}: {profile['role']}. {profile.get('tagline', '')}"))
    out += block(img("assets/about.svg", f"About me. Questions my projects answer: {questions} "
                                         f"Right now: {profile.get('now', '')}"))
    if profile.get("links"):
        out += block(*(img(f"assets/link-{i}.svg", f"{link['label']}: {link['url']}", "24%", link["url"])
                       for i, link in enumerate(profile["links"][:4], start=1)))
    out += block(*(img(f"assets/project-{i}.svg", f"{p['name']}: {p['description']}", "49%", p["url"])
                   for i, p in enumerate(profile["projects"], start=1)))
    tools = ", ".join(night._tools(profile))
    out += block(img("assets/tools.svg", f"Tools I build with: {tools}."))
    out += block(img("assets/activity.svg",
                     f"{login}'s last 12 months of contributions as a 3D city: one building per day, taller on "
                     "busier days, with totals and streaks. Updated daily."))
    out += block(img("assets/snake.svg",
                     f"A snake eats its way through {login}'s contribution graph. Updated daily."))
    return "\n".join(out)


def build_readme(profile: dict) -> str:
    if profile.get("design") == "night":
        return _night_readme(profile)

    def img(src: str, alt: str, width: str = "100%") -> str:
        return f'<img src="{src}" width="{width}" alt="{bp.esc(alt)}">'

    board = profile.get("design") == "motherboard"
    lead_alt = "{}: {}. {}".format(profile["name"], profile["role"], profile["tagline"])
    if board:
        lead_alt += " Drawn as a motherboard: " + "; ".join(
            f"{label.title}: {' '.join(label.lines)}" for label in motherboard.board_labels(profile))
    out = [
        "<!-- Generated by scripts/cards.py from profile.json. Edit profile.json, not this file. -->",
        "",
        '<p align="center">',
        "  " + img("assets/board.svg" if board else "assets/hero.svg", lead_alt),
        "</p>",
        "",
    ]
    if profile.get("links"):
        links = " · ".join(
            f'<a href="{bp.esc(link["url"])}">{bp.esc(link["label"])}</a>' for link in profile["links"]
        )
        out += ['<p align="center">', f"  {links}", "</p>", ""]
    notes_alt = "General notes: " + " ".join(
        f"{i}. {n}" for i, n in enumerate(profile["notes"], start=1)
    )
    out += ['<p align="center">', f"  {img('assets/notes.svg', notes_alt)}", "</p>", ""]
    out.append('<p align="center">')
    for i, p in enumerate(profile["projects"], start=1):
        alt = f"{p['name']}: {p['description']}"
        out.append(f'  <a href="{bp.esc(p["url"])}">{img(f"assets/project-{i}.svg", alt, "49%")}</a>')
    out += ["</p>", ""]
    stack_alt = "Tools I build with. " + "; ".join(
        f"{r['code']}: {', '.join(r['items'])}" for r in profile["stack"]
    )
    if not board:
        out += ['<p align="center">', f"  {img('assets/stack.svg', stack_alt)}", "</p>", ""]
    out += [
        '<p align="center">',
        "  " + img(
            "assets/activity.svg",
            f"Elevation drawing of {profile['login']}'s last 12 months on GitHub: one building per week, "
            "one lit floor per day with contributions, with totals and streaks. Redrawn nightly.",
        ),
        "</p>",
        "",
        '<p align="center"><sub>Every sheet is drawn from <a href="profile.json">profile.json</a> by '
        '<a href="scripts">a small Python script</a>; the elevation redraws itself every night.</sub></p>',
        "",
    ]
    return "\n".join(out)


# ---------------------------------------------------------------- main


NIGHTLY = {"activity.svg", "snake.svg"}  # drawn by the nightly job, not here


def _build_night(profile: dict, out: Path) -> None:
    p = night.get_palette(profile.get("theme"))
    cards = {"hero.svg": night.render_hero(profile, p), "about.svg": night.render_about(profile, p),
             "tools.svg": night.render_tools(profile, p)}
    for i, link in enumerate(profile.get("links", [])[:4]):
        cards[f"link-{i + 1}.svg"] = night.render_link(link, i, p)
    for i, project in enumerate(profile["projects"]):
        cards[f"project-{i + 1}.svg"] = night.render_project(project, i, p)
    for name, svg in cards.items():
        (out / name).write_text(svg)
    for old in out.glob("*.svg"):
        if old.name not in cards and old.name not in NIGHTLY:
            old.unlink()


def main(argv: list[str] | None = None) -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Build profile sheets and README from profile.json")
    parser.add_argument("--profile", default=str(root / "profile.json"))
    parser.add_argument("--out", default=str(root / "assets"))
    parser.add_argument("--readme", default=str(root / "README.md"))
    args = parser.parse_args(argv)

    profile = json.loads(Path(args.profile).read_text())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if profile.get("design") == "night":
        _build_night(profile, out)
        Path(args.readme).write_text(build_readme(profile))
        return
    theme = bp.get_theme(profile.get("theme"))
    if profile.get("design") == "motherboard":
        (out / "board.svg").write_text(motherboard.render_board(profile))
        for stale in ("hero.svg", "stack.svg"):
            (out / stale).unlink(missing_ok=True)
    else:
        (out / "hero.svg").write_text(render_hero(profile, theme))
        (out / "stack.svg").write_text(render_stack(profile, theme))
        (out / "board.svg").unlink(missing_ok=True)
    (out / "notes.svg").write_text(render_notes(profile, theme))
    for i, project in enumerate(profile["projects"]):
        (out / f"project-{i + 1}.svg").write_text(
            render_project(project, "ABCDEFGHIJ"[i], theme, i))
    Path(args.readme).write_text(build_readme(profile))


if __name__ == "__main__":
    main()
