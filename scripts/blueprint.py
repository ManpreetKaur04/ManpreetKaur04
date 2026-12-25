"""Drawing kit shared by every profile sheet: themes, text measuring, the sheet frame.

Everything is set in a monospace face, like drafting lettering, which also lets
us measure text without a font engine: each character advances CHAR_W em.
"""

from __future__ import annotations

from dataclasses import dataclass

FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Advance width of one monospace character, as a fraction of the font size.
CHAR_W = 0.6


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str                         # paper colour
    panel: str                      # fill for boxes drawn on the paper
    ink: str                        # main text and lines
    ink_dim: str
    ink_faint: str
    accent: str                     # redline annotations
    accents: tuple[str, ...]        # one per project card / stack row / stat
    windows: tuple[str, str, str, str]  # lit-window colour for activity levels 1..4
    paper: str = "grid"             # grid | stars | dots
    grid_minor: str = ""
    grid_major: str = ""
    gradient: tuple[str, ...] = ()  # background, top to bottom; empty for flat paper
    name_gradient: tuple[str, ...] = ()
    offset_shadow: str = ""         # print-style offset shadow behind frames and the name
    sun: tuple[str, ...] = ()       # a setting sun behind the skyline, top to bottom
    style: str = "drafting"         # which set of WORDS the sheets use
    game: bool = False              # pixel lettering, numbered levels and a sprite
    frame: str = "rounded"          # rounded | pixel | hud
    frame_colour: str = ""          # defaults to ink_faint
    pixel_shadow: str = ""          # drop shadow behind pixel lettering
    sprite: str = ""                # which sprite runs across the activity drawing
    sprite_colours: tuple[str, ...] = ()  # main colour, then the colour for '+' pixels
    sprite_flies: bool = False
    ground: str = ""                # a solid strip of ground under the skyline


THEMES: dict[str, Theme] = {
    t.name: t
    for t in (
        Theme(
            name="blueprint",
            bg="#0e2c4f", panel="#0b2443",
            ink="#d8ecff", ink_dim="#93b8dc", ink_faint="#5a84b0",
            accent="#ff8a5b",
            accents=("#ffb547", "#3ee0c5", "#ff6fb5", "#a78bfa", "#7dd3fc"),
            windows=("#ffe9a8", "#ffc94d", "#ff9a3c", "#ff5f6d"),
            paper="grid", grid_minor="#15375e", grid_major="#1d4673",
        ),
        Theme(
            name="dusk",
            bg="#1a1240", panel="#1d1445",
            ink="#fdf4ff", ink_dim="#d4bfe9", ink_faint="#8e74b3",
            accent="#ff7eb6",
            accents=("#fcd34d", "#ff9e6d", "#ff7eb6", "#c084fc", "#5eead4"),
            windows=("#fde68a", "#fdba74", "#fb7185", "#f472b6"),
            paper="stars",
            gradient=("#110c30", "#24144b", "#3b1a55"),
            name_gradient=("#fcd34d", "#ff7eb6", "#c084fc"),
            sun=("#fcd34d", "#fb7185", "#a21caf"),
        ),
        Theme(
            name="riso",
            bg="#f7f0e4", panel="#fffaf1",
            ink="#1f2544", ink_dim="#4a5170", ink_faint="#8d8fa3",
            accent="#e8553a",
            accents=("#e8553a", "#00897b", "#c98a00", "#3150c9", "#d6337f"),
            windows=("#f6c445", "#f29b38", "#e8553a", "#3150c9"),
            paper="dots", grid_minor="#ddd0ba",
            offset_shadow="#ff8fb1",
        ),
        Theme(
            name="arcade",
            bg="#0f0b1e", panel="#18112f",
            ink="#f5f3ff", ink_dim="#b9b3d9", ink_faint="#6b6491",
            accent="#ff4d6d",
            accents=("#facc15", "#22d3ee", "#a3e635", "#f472b6", "#fb923c"),
            windows=("#22d3ee", "#a3e635", "#facc15", "#ff4d6d"),
            paper="scanlines", grid_minor="#ffffff",
            name_gradient=("#facc15", "#fb923c", "#ff4d6d"),
            style="arcade", game=True, frame="pixel", frame_colour="#7c3aed", pixel_shadow="#7c3aed",
            sprite="robot", sprite_colours=("#22d3ee", "#facc15"),
        ),
        Theme(
            name="pocket",
            bg="#9bbc0f", panel="#8bac0f",
            ink="#0f380f", ink_dim="#306230", ink_faint="#4f7a28",
            accent="#0f380f",
            accents=("#0f380f", "#306230", "#0f380f", "#306230", "#0f380f"),
            windows=("#6b8c1f", "#4f7a28", "#306230", "#0f380f"),
            paper="lcd", grid_minor="#8bac0f",
            style="pocket", game=True, frame="pixel", frame_colour="#0f380f", pixel_shadow="#6b8c1f",
            sprite="blob", sprite_colours=("#0f380f", "#9bbc0f"), ground="#306230",
        ),
        Theme(
            name="starfighter",
            bg="#05060f", panel="#0a1020",
            ink="#e0f7ff", ink_dim="#8fb8c9", ink_faint="#3e5f73",
            accent="#ff3df2",
            accents=("#00e5ff", "#ff3df2", "#ffe600", "#39ff14", "#ff8a00"),
            windows=("#00e5ff", "#39ff14", "#ffe600", "#ff3df2"),
            paper="stars",
            name_gradient=("#00e5ff", "#7f7bff", "#ff3df2"),
            style="starfighter", game=True, frame="hud", frame_colour="#00e5ff", pixel_shadow="#1b2a55",
            sprite="ship", sprite_colours=("#e0f7ff", "#ff8a00"), sprite_flies=True,
        ),
        Theme(
            name="dungeon",
            bg="#15110e", panel="#1f1915",
            ink="#f3e2c0", ink_dim="#c9b38a", ink_faint="#7d6a4f",
            accent="#ff7b39",
            accents=("#f2b84b", "#ff7b39", "#4fb0c6", "#7bc950", "#c77dff"),
            windows=("#ffd27a", "#ffb347", "#ff7b39", "#e8432b"),
            paper="bricks", grid_minor="#2b231d",
            name_gradient=("#ffe08a", "#f2b84b", "#c8862a"),
            style="dungeon", game=True, frame="pixel", frame_colour="#f2b84b", pixel_shadow="#5a3a1a",
            sprite="knight", sprite_colours=("#c9d1d9", "#f2b84b"), ground="#4a3d31",
        ),
        Theme(
            name="meadow",
            bg="#d4f0ff", panel="#ffffff",
            ink="#233047", ink_dim="#46566f", ink_faint="#8496ad",
            accent="#e8590c",
            accents=("#e03131", "#1971c2", "#2f9e44", "#e67700", "#9c36b5"),
            windows=("#ffd43b", "#ffa94d", "#ff6b6b", "#cc5de8"),
            paper="clouds",
            gradient=("#9fd8ff", "#cdeeff", "#eefaff"),
            name_gradient=("#ff6b6b", "#fcc419", "#51cf66"),
            style="meadow", game=True, frame="pixel", frame_colour="#233047", pixel_shadow="#233047",
            sprite="bunny", sprite_colours=("#a9744f", "#ff8fab"), ground="#51cf66",
        ),
    )
}

DEFAULT = THEMES["blueprint"]


def get_theme(name: str | None) -> Theme:
    if not name:
        return DEFAULT
    try:
        return THEMES[name]
    except KeyError:
        raise ValueError(f"Unknown theme {name!r}. Choose one of: {', '.join(THEMES)}") from None


WORDS: dict[str, dict] = {
    "drafting": {
        "hero": "SHEET 01 · PROFILE",
        "notes": "SHEET 02 · GENERAL NOTES",
        "notes_title": "GENERAL NOTES",
        "project": "DETAIL {letter} · SHEET 03",
        "stack": "SHEET 04 · MATERIALS SCHEDULE",
        "stack_right": "what it's built with",
        "stack_cols": ("CODE", "MATERIAL"),
        "activity": "SHEET 05 · ELEVATION — LAST 12 MONTHS",
        "activity_right": "1 building = 1 week · 1 floor = 1 active day",
        "cta": "open repo →",
        "stats": ("CONTRIBUTIONS", "ACTIVE DAYS", "LONGEST STREAK", "CURRENT STREAK", "BUSIEST DAY"),
        "busiest": "busiest week",
        "streak": "{n}-day streak",
        "block": (("DRAWN BY", "@{login}"), ("SCALE", "1 : 1"), ("SHEETS", "05"), ("REVISED", "nightly")),
    },
    "arcade": {
        "hero": "PLAYER 1",
        "notes": "QUEST LOG",
        "notes_title": "QUEST LOG",
        "project": "LEVEL {n}",
        "stack": "INVENTORY",
        "stack_right": "equipped skills",
        "stack_cols": ("SLOT", "ITEMS"),
        "activity": "HIGH SCORES — LAST 12 MONTHS",
        "activity_right": "1 tower = 1 week · 1 block = 1 day played",
        "cta": "PRESS START ▶",
        "stats": ("SCORE", "DAYS PLAYED", "BEST COMBO", "COMBO", "HI-SCORE DAY"),
        "busiest": "BOSS WEEK",
        "streak": "{n}x COMBO",
        "block": (("PLAYER", "@{login}"), ("CLASS", "{role}"), ("MAIN", "{main}"), ("SAVE", "auto · nightly")),
    },
    "pocket": {
        "hero": "PLAYER SELECT",
        "notes": "OBJECTIVES",
        "notes_title": "OBJECTIVES",
        "project": "CART {n}",
        "stack": "ITEM BAG",
        "stack_right": "items carried",
        "stack_cols": ("POCKET", "ITEMS"),
        "activity": "SAVE FILE — LAST 12 MONTHS",
        "activity_right": "1 tower = 1 week · 1 block = 1 day played",
        "cta": "PLAY ▶",
        "stats": ("EXP", "DAYS PLAYED", "BEST RUN", "RUN", "BEST DAY"),
        "busiest": "TOP WEEK",
        "streak": "{n}-DAY RUN",
        "block": (("NAME", "@{login}"), ("TYPE", "{role}"), ("MOVE", "{main}"), ("SAVE", "every night")),
    },
    "starfighter": {
        "hero": "PILOT PROFILE",
        "notes": "MISSION BRIEFING",
        "notes_title": "BRIEFING",
        "project": "MISSION {n}",
        "stack": "LOADOUT",
        "stack_right": "systems online",
        "stack_cols": ("BAY", "MODULES"),
        "activity": "FLIGHT LOG — LAST 12 MONTHS",
        "activity_right": "1 tower = 1 week · 1 block = 1 day flown",
        "cta": "LAUNCH ▶",
        "stats": ("SCORE", "DAYS FLOWN", "BEST CHAIN", "CHAIN", "TOP SORTIE"),
        "busiest": "BOSS WAVE",
        "streak": "{n}-DAY CHAIN",
        "block": (("PILOT", "@{login}"), ("ROLE", "{role}"), ("CRAFT", "{main}"), ("SYNC", "nightly")),
    },
    "dungeon": {
        "hero": "HERO",
        "notes": "ADVENTURER'S JOURNAL",
        "notes_title": "JOURNAL",
        "project": "QUEST {n}",
        "stack": "SPELLBOOK",
        "stack_right": "known spells",
        "stack_cols": ("SCHOOL", "SPELLS"),
        "activity": "DUNGEON RUNS — LAST 12 MONTHS",
        "activity_right": "1 tower = 1 week · 1 floor = 1 day delved",
        "cta": "ENTER ▶",
        "stats": ("GOLD", "DAYS DELVED", "LONGEST RUN", "CURRENT RUN", "BEST LOOT"),
        "busiest": "DRAGON WEEK",
        "streak": "{n}-DAY RUN",
        "block": (("HERO", "@{login}"), ("CLASS", "{role}"), ("WEAPON", "{main}"), ("REST", "each night")),
    },
    "meadow": {
        "hero": "NEW GAME",
        "notes": "CHARACTER BIO",
        "notes_title": "ABOUT ME",
        "project": "STAGE {n}",
        "stack": "POWER-UPS",
        "stack_right": "collected so far",
        "stack_cols": ("TYPE", "POWER-UPS"),
        "activity": "SKYLINE RUN — LAST 12 MONTHS",
        "activity_right": "1 tower = 1 week · 1 block = 1 day played",
        "cta": "HOP IN ▶",
        "stats": ("STARS", "DAYS PLAYED", "BEST STREAK", "STREAK", "BEST DAY"),
        "busiest": "BONUS WEEK",
        "streak": "{n}-DAY STREAK",
        "block": (("PLAYER", "@{login}"), ("ROLE", "{role}"), ("FAVE", "{main}"), ("SAVE", "nightly")),
    },
}


def words(theme: Theme) -> dict:
    return WORDS[theme.style]


# A 5x7 pixel alphabet for arcade lettering: drawn as blocks, so no font files are needed.
_GLYPH_ROWS = """
A .###. #...# #...# ##### #...# #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .###. #...# #.... #.... #.... #...# .###.
D ####. #...# #...# #...# #...# #...# ####.
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .###. #...# #.... #.### #...# #...# .####
H #...# #...# #...# ##### #...# #...# #...#
I .###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.
J ..### ...#. ...#. ...#. ...#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# #...# ##..# #.#.# #..## #...# #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# #.#.# .#.#.
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ####. ....# ....# .###. ....# ....# ####.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... ####. ....# ....# #...# .###.
6 .###. #.... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ..#.. .#... .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ....# .###.
- ..... ..... ..... .###. ..... ..... .....
. ..... ..... ..... ..... ..... .##.. .##..
! ..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..
? .###. #...# ....# ...#. ..#.. ..... ..#..
: ..... .##.. .##.. ..... .##.. .##.. .....
/ ....# ....# ...#. ..#.. .#... #.... #....
' ..#.. ..#.. .#... ..... ..... ..... .....
& .##.. #..#. #.#.. .#... #.#.# #..#. .##.#
"""
GLYPHS: dict[str, tuple[str, ...]] = {
    line[0]: tuple(line[2:].split()) for line in _GLYPH_ROWS.strip().splitlines()
}
GLYPHS[" "] = (".....",) * 7


def pixel_width(text: str, scale: float) -> float:
    """Width of `text` in pixel lettering: 5 cells per glyph plus a 1-cell gap between."""
    return max(len(text) * 6 - 1, 0) * scale


def fit_pixel_scale(text: str, max_width: float, max_scale: int) -> int:
    """The largest whole scale (at least 1) at which `text` fits across `max_width`."""
    cells = max(len(text) * 6 - 1, 1)
    return max(1, min(max_scale, int(max_width // cells)))


def sprite_runs(rows: tuple[str, ...], x: float, y: float, scale: float, char: str = "#") -> str:
    """Path data for the `char` pixels of a bitmap, one rectangle per horizontal run."""
    runs = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            if row[c] != char:
                c += 1
                continue
            start = c
            while c < len(row) and row[c] == char:
                c += 1
            w = (c - start) * scale
            runs.append(f"M{x + start * scale:g} {y + r * scale:g}h{w:g}v{scale:g}h-{w:g}z")
    return "".join(runs)


def pixel_runs(text: str, x: float, y: float, scale: float) -> str:
    """Path data for `text` in pixel lettering."""
    return "".join(
        sprite_runs(GLYPHS[ch], x + i * 6 * scale, y, scale)
        for i, ch in enumerate(text.upper())
        if ch in GLYPHS
    )


def pixel_text(text: str, x: float, y: float, scale: float, fill: str = "", cls: str = "pixel") -> str:
    """Pixel lettering as one crisp-edged path. (x, y) is the top-left corner."""
    paint = f' fill="{fill}"' if fill else ""
    return f'<path class="{cls}" d="{pixel_runs(text, x, y, scale)}"{paint} shape-rendering="crispEdges"/>'


def esc(text: object) -> str:
    """Escape text for use in SVG/HTML content or a double-quoted attribute."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def text_width(text: str, size: float, spacing: float = 0) -> float:
    """Rendered width of `text` at `size`, with `spacing` extra px per character."""
    return len(text) * (size * CHAR_W + spacing)


def chars_that_fit(width: float, size: float, spacing: float = 0) -> int:
    """How many characters at `size` fit across `width` px."""
    return int(width / (size * CHAR_W + spacing) + 1e-9)


def wrap(text: str, width: int) -> list[str]:
    """Greedy word wrap to lines of at most `width` characters.

    Whitespace runs collapse to one space; a word longer than `width` is split.
    """
    lines: list[str] = []
    current = ""
    for word in text.split():
        while len(word) > width:
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:width])
            word = word[width:]
        if not word:
            continue
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def clamp(lines: list[str], max_lines: int, width: int) -> list[str]:
    """Keep at most `max_lines`, ending the last kept line with an ellipsis if cut."""
    if len(lines) <= max_lines:
        return list(lines)
    kept = list(lines[:max_lines])
    last = kept[-1]
    if len(last) + 1 > width:
        last = last[: width - 1]
        if " " in last:
            last = last[: last.rindex(" ")]
    kept[-1] = last.rstrip(" ,.;:-") + "…"
    return kept


def text(x: float, y: float, content: str, size: float, *, cls: str = "",
         anchor: str = "start", weight: int | None = None, spacing: float = 0,
         fill: str = "") -> str:
    """One line of escaped text."""
    attrs = [f'x="{x:g}"', f'y="{y:g}"', f'font-size="{size:g}"']
    if cls:
        attrs.append(f'class="{cls}"')
    if fill:
        attrs.append(f'fill="{fill}" style="fill:{fill}"')
    if anchor != "start":
        attrs.append(f'text-anchor="{anchor}"')
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if spacing:
        attrs.append(f'letter-spacing="{spacing:g}"')
    return f"<text {' '.join(attrs)}>{esc(content)}</text>"


def dimension_line(x1: float, x2: float, y: float, color: str, tick: float = 5) -> str:
    """An architectural dimension line: a rule with 45-degree ticks at each end."""
    return (
        f'<path d="M{x1:g} {y:g}H{x2:g}'
        f"M{x1 - tick:g} {y + tick:g}L{x1 + tick:g} {y - tick:g}"
        f'M{x2 - tick:g} {y + tick:g}L{x2 + tick:g} {y - tick:g}" '
        f'stroke="{color}" stroke-width="1" fill="none"/>'
    )


def _stops(colours: tuple[str, ...]) -> str:
    last = max(len(colours) - 1, 1)
    return "".join(f'<stop offset="{i / last:.2f}" stop-color="{c}"/>' for i, c in enumerate(colours))


def _stars(width: int, height: int) -> str:
    """A fixed scatter of faint stars, the same on every run for the same size."""
    seed = (width * 7919 + height * 104729) % 2147483647 or 1
    stars = []
    for _ in range(max(3, width * height // 9000)):
        seed = seed * 48271 % 2147483647
        x = 12 + seed % max(width - 24, 1)
        seed = seed * 48271 % 2147483647
        y = 12 + seed % max(height - 24, 1)
        seed = seed * 48271 % 2147483647
        r = 0.5 + (seed % 9) / 10
        opacity = 0.25 + (seed % 6) / 10
        stars.append(f'<circle class="star" cx="{x}" cy="{y}" r="{r:.1f}" fill-opacity="{opacity:.2f}"/>')
    return "".join(stars)


CLOUD = (
    "...####.....",
    ".########.#.",
    "############",
    ".##########.",
)


def _clouds(width: int, height: int) -> str:
    """A few pixel clouds drifting across the top of the sheet, fixed for a given size."""
    seed = (width * 104729 + height * 7919) % 2147483647 or 1
    clouds = []
    for i in range(max(2, width // 220)):
        seed = seed * 48271 % 2147483647
        x = 30 + (i * width // max(2, width // 220)) + seed % 60
        seed = seed * 48271 % 2147483647
        y = 34 + seed % max(int(height * 0.35), 8)
        d = sprite_runs(CLOUD, x, y, 4)
        clouds.append(f'<path class="cloud" d="{d}" fill="#ffffff" fill-opacity="0.75" shape-rendering="crispEdges"/>')
    return "".join(clouds)


def _paper(theme: Theme, width: int, height: int) -> tuple[str, str]:
    """Pattern definitions and the layer that draws them, for the theme's paper."""
    if theme.paper == "grid":
        defs = (
            f'<pattern id="minor" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="{theme.grid_minor}" stroke-width="0.6"/></pattern>'
            f'<pattern id="paper" width="50" height="50" patternUnits="userSpaceOnUse"><rect width="50" height="50" fill="url(#minor)"/><path d="M50 0H0V50" fill="none" stroke="{theme.grid_major}" stroke-width="0.8"/></pattern>'
        )
        return defs, f'<rect width="{width}" height="{height}" rx="10" fill="url(#paper)"/>'
    if theme.paper == "dots":
        defs = (
            f'<pattern id="paper" width="14" height="14" patternUnits="userSpaceOnUse">'
            f'<circle cx="7" cy="7" r="1" fill="{theme.grid_minor}"/></pattern>'
        )
        return defs, f'<rect width="{width}" height="{height}" rx="10" fill="url(#paper)"/>'
    if theme.paper == "stars":
        return "", _stars(width, height)
    if theme.paper == "lcd":
        defs = (
            f'<pattern id="paper" width="3" height="3" patternUnits="userSpaceOnUse">'
            f'<path d="M3 0V3M0 3H3" stroke="{theme.grid_minor}" stroke-width="0.6"/></pattern>'
        )
        return defs, f'<rect width="{width}" height="{height}" rx="10" fill="url(#paper)"/>'
    if theme.paper == "bricks":
        defs = (
            f'<pattern id="paper" width="32" height="16" patternUnits="userSpaceOnUse">'
            f'<path d="M0 0.5H32M0 8.5H32M16 0V8M0.5 8V16" stroke="{theme.grid_minor}" '
            f'stroke-width="1" fill="none"/></pattern>'
        )
        return defs, f'<rect width="{width}" height="{height}" rx="10" fill="url(#paper)"/>'
    if theme.paper == "clouds":
        return "", _clouds(width, height)
    if theme.paper == "scanlines":
        defs = (
            f'<pattern id="paper" width="4" height="4" patternUnits="userSpaceOnUse">'
            f'<rect width="4" height="1" fill="{theme.grid_minor}" fill-opacity="0.045"/></pattern>'
        )
        return defs, f'<rect width="{width}" height="{height}" rx="10" fill="url(#paper)"/>'
    return "", ""


def _hud_frame(width: int, height: int, colour: str, faint: str, arm: int = 22) -> str:
    """A thin frame with bright targeting brackets at each corner, like a cockpit display."""
    x0, y0, x1, y1 = 8, 8, width - 8, height - 8
    brackets = (
        f"M{x0} {y0 + arm}V{y0}H{x0 + arm}M{x1 - arm} {y0}H{x1}V{y0 + arm}"
        f"M{x1} {y1 - arm}V{y1}H{x1 - arm}M{x0 + arm} {y1}H{x0}V{y1 - arm}"
    )
    return (
        f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="{faint}" '
        f'stroke-width="1" stroke-dasharray="2 4"/>'
        f'<path class="hud-frame" d="{brackets}" fill="none" stroke="{colour}" stroke-width="2.5" '
        f'shape-rendering="crispEdges"/>'
    )


def _pixel_frame(width: int, height: int, colour: str, step: int = 4) -> str:
    """A frame with stepped, notched corners, like a game dialogue box."""
    x0, y0, x1, y1, s = 8, 8, width - 8, height - 8, step
    d = (
        f"M{x0 + 2 * s} {y0}H{x1 - 2 * s}V{y0 + s}H{x1 - s}V{y0 + 2 * s}H{x1}"
        f"V{y1 - 2 * s}H{x1 - s}V{y1 - s}H{x1 - 2 * s}V{y1}"
        f"H{x0 + 2 * s}V{y1 - s}H{x0 + s}V{y1 - 2 * s}H{x0}"
        f"V{y0 + 2 * s}H{x0 + s}V{y0 + s}H{x0 + 2 * s}Z"
    )
    return (
        f'<path class="pixel-frame" d="{d}" fill="none" stroke="{colour}" stroke-width="3" '
        f'shape-rendering="crispEdges"/>'
    )


def sheet(width: int, height: int, body: str, *, title: str, desc: str, label: str,
          label_right: str = "", extra_css: str = "", theme: Theme = DEFAULT) -> str:
    """A complete SVG on the theme's paper, with a frame and a sheet label."""
    t = theme
    paper_defs, paper_layer = _paper(t, width, height)
    defs = [paper_defs]
    if t.gradient:
        defs.append(f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">{_stops(t.gradient)}</linearGradient>')
    if t.name_gradient:
        defs.append(f'<linearGradient id="namefill" x1="0" y1="0" x2="1" y2="0">{_stops(t.name_gradient)}</linearGradient>')
    if t.sun:
        defs.append(f'<linearGradient id="sunfill" x1="0" y1="0" x2="0" y2="1">{_stops(t.sun)}</linearGradient>')
        defs.append(
            f'<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{t.sun[1]}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{t.sun[1]}" stop-opacity="0.45"/></linearGradient>'
        )

    # Game frames are square-cornered; the others are rounded.
    rx = "" if t.frame in ("pixel", "hud") else ' rx="10"'
    if not rx:
        paper_layer = paper_layer.replace(' rx="10"', "")
    layers = [f'<rect width="{width}" height="{height}"{rx} fill="{t.bg}"/>']
    if t.gradient:
        layers.append(f'<rect width="{width}" height="{height}"{rx} fill="url(#bg)"/>')
    if t.offset_shadow:
        # Print look: a solid frame with a flat colour block knocked out behind it.
        fw, fh = width - 22, height - 22
        layers += [
            f'<rect x="14" y="14" width="{fw}" height="{fh}" rx="6" fill="{t.offset_shadow}"/>',
            f'<rect x="8" y="8" width="{fw}" height="{fh}" rx="6" fill="{t.bg}"/>',
            paper_layer.replace(f'width="{width}" height="{height}" rx="10"',
                                f'x="8" y="8" width="{fw}" height="{fh}" rx="6"'),
            f'<rect x="8" y="8" width="{fw}" height="{fh}" rx="6" fill="none" stroke="{t.ink}" stroke-width="1.6"/>',
        ]
    elif t.frame == "pixel":
        layers += [paper_layer, _pixel_frame(width, height, t.frame_colour or t.ink_faint)]
    elif t.frame == "hud":
        layers += [paper_layer, _hud_frame(width, height, t.frame_colour or t.ink_faint, t.ink_faint)]
    else:
        layers += [
            paper_layer,
            f'<rect x="8" y="8" width="{width - 16}" height="{height - 16}" rx="5" fill="none" stroke="{t.ink_faint}" stroke-width="1"/>',
        ]

    accent_css = "\n".join(f".a{i}{{fill:{c}}}" for i, c in enumerate(t.accents))
    right_x = width - (26 if t.offset_shadow else 20)
    right = text(right_x, 28, label_right, 11, cls="dim", anchor="end", spacing=1) if label_right else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" font-family="{FONT}">
<title id="title">{esc(title)}</title>
<desc id="desc">{esc(desc)}</desc>
<defs>{''.join(defs)}</defs>
<style>
text{{fill:{t.ink}}}
.dim{{fill:{t.ink_dim}}}
.faint{{fill:{t.ink_faint}}}
.red{{fill:{t.accent}}}
.star{{fill:{t.ink}}}
{accent_css}
{extra_css}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}
</style>
{''.join(layers)}
{text(20, 28, label, 11, cls="dim", spacing=1.5)}
{right}
{body}
</svg>
"""
