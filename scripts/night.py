"""The "night" design: glassy cards with stick figures running around them.

Cards: render_hero, render_about, render_project, render_tools and render_link.
The 3D contribution city (city.py) and the snake (snake.py) use this kit too.
Every card takes a Palette; THEMES holds the choices and profile.json's "theme"
picks one.

Everything is an SVG shown through <img>, so: no scripts, no web fonts, and every
card must look complete on its first frame (static renderers stop there). Motion
is CSS only and switches off for people who ask for reduced motion.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import blueprint as bp
from icons import ICONS

FULL, HALF = 880, 434



@dataclass(frozen=True)
class Palette:
    name: str
    bg_top: str
    bg_bottom: str
    border: str
    ink: str          # main text
    dim: str          # secondary text
    faint: str        # footers, idle dots
    accent: str       # labels, the handle badge, links
    accent_ink: str   # text on the accent
    second: str       # the other three colours: electrons, glows, the city's year, the snake
    third: str
    fourth: str
    ok: str           # "online" dots
    stick: str        # the stick figures
    tile: str         # quiet days
    wash: str         # faint fill for badges and tiles
    dot: str          # the hero's dotted grid


def _palette(name, bg_top, bg_bottom, border, ink, dim, faint, accent, accent_ink, second, third,
             fourth, ok, stick, tile, light=False) -> Palette:
    return Palette(name, bg_top, bg_bottom, border, ink, dim, faint, accent, accent_ink, second, third,
                   fourth, ok, stick, tile, "#0000000a" if light else "#ffffff0d",
                   "#00000014" if light else "#ffffff14")


THEMES: dict[str, Palette] = {p.name: p for p in (
    _palette("neon", "#0b1026", "#121a42", "#2a3366", "#eef1fb", "#a3abcf", "#6f79a8", "#ff7eb6", "#1b1033",
             "#7cf2ff", "#a78bfa", "#ffb86b", "#4ade80", "#c9d4ff", "#1c2552"),
    _palette("aurora", "#04161b", "#0a2a31", "#1d4a52", "#e9fbf7", "#9cc9c2", "#5f8f89", "#5ef2b8", "#03241a",
             "#7cc8ff", "#c8a2ff", "#ffe27a", "#a3ff7a", "#c6f5ea", "#123a40"),
    _palette("sunset", "#1a0a1c", "#2c1130", "#5a2a55", "#fff1ea", "#e0b3b8", "#a07080", "#ff9a5a", "#2a0d05",
             "#ff5f8f", "#ffd166", "#b18cff", "#7ee08a", "#ffd9cc", "#3d1a40"),
    _palette("ocean", "#03122a", "#0a2350", "#1f3f78", "#eaf4ff", "#9fb8dd", "#6380ad", "#4cc9f0", "#031526",
             "#4895ef", "#90e0ef", "#f9c74f", "#52e3a4", "#cfe6ff", "#12305f"),
    _palette("forest", "#07130b", "#10251a", "#24452f", "#effbea", "#a8c9a8", "#6a8d6f", "#a3e635", "#142005",
             "#34d399", "#fbbf24", "#f472b6", "#86efac", "#d7f5d0", "#183522"),
    _palette("mono", "#0c0c0e", "#18181b", "#2f2f35", "#f4f4f5", "#a1a1aa", "#71717a", "#f4f4f5", "#0c0c0e",
             "#a1a1aa", "#d4d4d8", "#e4e4e7", "#4ade80", "#e4e4e7", "#232327"),
    _palette("candy", "#18122a", "#251c3a", "#3f3360", "#fff7fd", "#cbbfe0", "#8d80ad", "#ffb3d9", "#2b1020",
             "#a0f0d8", "#c9b6ff", "#ffe9a0", "#a0f0d8", "#f3e8ff", "#2f2648"),
    _palette("ember", "#120806", "#24100b", "#4a2219", "#fff3ec", "#d9b3a5", "#9a7466", "#ff6b3d", "#1f0700",
             "#ffb347", "#ff3d6e", "#ffe08a", "#9be564", "#ffd8c8", "#341710"),
    _palette("paper", "#fbfaf7", "#f1eee6", "#dcd6c8", "#1d1b16", "#57524a", "#7d776b", "#b5381a", "#ffffff",
             "#17695f", "#5b4bd6", "#c07a1a", "#17695f", "#3b3a36", "#e6e1d5", light=True),
)}
NEON = THEMES["neon"]


def get_palette(name: str | None) -> Palette:
    if name is None:
        return NEON
    if name not in THEMES:
        raise ValueError(f"unknown theme {name!r}; choose from {', '.join(THEMES)}")
    return THEMES[name]


def mix(a: str, b: str, t: float) -> str:
    """A colour `t` of the way from `a` to `b`."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def levels(p: Palette) -> tuple[str, str, str, str]:
    """Colours for the four contribution levels, from quiet to busiest."""
    return tuple(mix(p.tile, p.accent, t) for t in (0.35, 0.58, 0.8, 1.0))

SANS = "'Inter', 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = bp.FONT

REDUCE = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def sans_width(text: str, size: float, bold: bool = False) -> float:
    """A generous estimate of how wide `text` renders in the sans stack."""
    return len(text) * size * (0.62 if bold else 0.56)


def sans_chars(width: float, size: float, bold: bool = False) -> int:
    return int(width / (size * (0.62 if bold else 0.56)))


def fit(content: str, chars: int) -> str:
    """`content` cut to at most `chars` characters, ending in an ellipsis if cut."""
    return content if len(content) <= chars else content[: chars - 1].rstrip(" ,.;:-") + "…"


def mono_width(text: str, size: float, spacing: float = 0) -> float:
    return bp.text_width(text, size, spacing)


def _luminance(colour: str) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(int(colour[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable(colour: str, p: Palette) -> str:
    """The colour itself, or the text colour when it would vanish into the card."""
    return colour if contrast(colour, p.bg_bottom) >= 2 else p.ink


def text(x: float, y: float, content: str, size: float, *, fill: str, sans: bool = True,
         bold: bool = False, anchor: str = "", cls: str = "", spacing: float = 0, extra: str = "") -> str:
    classes = " ".join(c for c in ("sans" if sans else "mono", cls) if c)
    attrs = [f'class="{classes}"', f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{size}"', f'fill="{fill}"']
    if bold:
        attrs.append('font-weight="700"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if spacing:
        attrs.append(f'letter-spacing="{spacing}"')
    if extra:
        attrs.append(extra)
    return f"<text {' '.join(attrs)}>{bp.esc(content)}</text>"


# ---------------------------------------------------------------- stick figures

KINDS = ("run", "walk", "wave", "sit", "type")
STANDING = {"run", "walk", "wave"}

CREW_CSS = """
.stick{{stroke:{stick};stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round;fill:none}}
.stick .head{{fill:{stick};stroke:none}}
.limb{{transform-box:fill-box;transform-origin:50% 0}}
.limb-h{{transform-box:fill-box;transform-origin:0 50%}}
.face{{transform-origin:0 0}}
.leg-a,.arm-b{{transform:rotate(18deg)}}
.leg-b,.arm-a{{transform:rotate(-18deg)}}
.wave .arm-a{{transform:rotate(165deg)}}
.run .leg-a,.run .arm-b{{animation:run .42s ease-in-out infinite alternate}}
.run .leg-b,.run .arm-a{{animation:run .42s ease-in-out infinite alternate-reverse}}
.run .bob{{animation:bob .21s ease-in-out infinite alternate}}
.walk .leg-a,.walk .arm-b{{animation:walk .55s ease-in-out infinite alternate}}
.walk .leg-b,.walk .arm-a{{animation:walk .55s ease-in-out infinite alternate-reverse}}
.wave .arm-a{{animation:wave .5s ease-in-out infinite alternate}}
.sit .shin-a{{animation:kick 1.3s ease-in-out infinite alternate}}
.sit .shin-b{{animation:kick 1.3s ease-in-out infinite alternate-reverse}}
.type .fore-a{{animation:tap .24s ease-in-out infinite alternate}}
.type .fore-b{{animation:tap .24s ease-in-out infinite alternate-reverse}}
@keyframes run{{from{{transform:rotate(-40deg)}}to{{transform:rotate(40deg)}}}}
@keyframes walk{{from{{transform:rotate(-22deg)}}to{{transform:rotate(22deg)}}}}
@keyframes bob{{to{{transform:translateY(-2.5px)}}}}
@keyframes wave{{from{{transform:rotate(145deg)}}to{{transform:rotate(205deg)}}}}
@keyframes kick{{from{{transform:rotate(-6deg)}}to{{transform:rotate(30deg)}}}}
@keyframes tap{{from{{transform:rotate(-8deg)}}to{{transform:rotate(12deg)}}}}
"""


def _limb(cls: str, x1, y1, x2, y2, horizontal: bool = False) -> str:
    kind = "limb-h" if horizontal else "limb"
    return f'<g class="{kind} {cls}"><line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/></g>'


def _standing(kind: str) -> str:
    """Feet at (0, 0), about 44 units tall, drawn symmetric so it can turn round."""
    arm_a = (_limb("arm-a", 0, -29, 0, -16) if kind != "wave"
             else _limb("arm-a", 0, -29, 0, -16))
    body = (
        '<circle class="head" cx="0" cy="-38" r="5.5"/>'
        '<line x1="0" y1="-32" x2="0" y2="-15"/>'
        + arm_a + _limb("arm-b", 0, -29, 0, -16)
        + _limb("leg-a", 0, -15, 0, 0) + _limb("leg-b", 0, -15, 0, 0)
    )
    return f'<g class="bob">{body}</g>' if kind == "run" else body


def _sitting() -> str:
    """Seat (hip) at (0, 0), facing right, legs dangling over an edge."""
    return (
        '<circle class="head" cx="0" cy="-23" r="5.5"/>'
        '<line x1="0" y1="-17.5" x2="0" y2="0"/>'
        '<line x1="0" y1="-13" x2="-7" y2="0"/><line x1="0" y1="-13" x2="6" y2="-2"/>'
        '<line x1="0" y1="0" x2="10" y2="0"/>'
        + _limb("shin-a", 10, 0, 10, 13) + _limb("shin-b", 9, 0, 9, 13)
    )


def _typing() -> str:
    """Seat (hip) at (0, 0), facing right, hands out in front at y = -6."""
    return (
        '<circle class="head" cx="2.5" cy="-23" r="5.5"/>'
        '<line x1="0" y1="0" x2="1.5" y2="-17.5"/>'
        '<line x1="0" y1="0" x2="11" y2="0"/><line x1="11" y1="0" x2="11" y2="14"/>'
        '<line x1="1.2" y1="-13" x2="7" y2="-6"/>'
        + _limb("fore-a", 7, -6, 15, -6, horizontal=True)
        + _limb("fore-b", 7, -5, 14, -5, horizontal=True)
    )


class Crew:
    """The stick figures on one card. Each card is its own SVG, so the keyframe
    names only need to be unique within a card."""

    def __init__(self, p: Palette = NEON) -> None:
        self._p = p
        self._css: list[str] = []
        self._count = 0

    def add(self, kind: str, x: float, y: float, *, scale: float = 1.0, pace: float = 0,
            seconds: float | None = None, delay: float = 0, flip: bool = False) -> str:
        """A figure standing (or sitting) at x, y. With `pace`, it walks or runs that
        many px to the right and back, turning round at each end."""
        if kind not in KINDS:
            raise ValueError(f"unknown figure {kind!r}; choose from {', '.join(KINDS)}")
        if pace and kind not in STANDING:
            raise ValueError(f"a {kind!r} figure stays put; only {sorted(STANDING)} can pace")
        figure = _standing(kind) if kind in STANDING else _sitting() if kind == "sit" else _typing()
        inner = f'<g class="stick {kind}"{" transform=\"scale(-1 1)\"" if flip else ""}>{figure}</g>'
        if pace:
            i = self._count
            self._count += 1
            seconds = seconds or pace / (70 if kind == "run" else 28) * 2
            self._css.append(
                f".pace-{i}{{animation:pace-{i} {seconds:.1f}s linear {-delay:.1f}s infinite}}"
                f".face-{i}{{animation:face-{i} {seconds:.1f}s steps(1,end) {-delay:.1f}s infinite}}"
                f"@keyframes pace-{i}{{50%{{transform:translateX({pace / scale:.1f}px)}}}}"
                f"@keyframes face-{i}{{0%{{transform:scaleX(1)}}50%,100%{{transform:scaleX(-1)}}}}"
            )
            inner = f'<g class="pace-{i}"><g class="face face-{i}">{inner}</g></g>'
        return f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})">{inner}</g>'

    def css(self) -> str:
        return CREW_CSS.format(stick=self._p.stick) + "".join(self._css)


# ---------------------------------------------------------------- the card


def card(width: int, height: int, body: str, *, p: Palette, title: str, desc: str, label: str = "",
         label_right: str = "", css: str = "", glows: tuple = ()) -> str:
    """A rounded card. `glows` are (colour, cx, cy, rx, ry) soft lights behind the content."""
    defs = [
        f'<linearGradient id="bg" x1="0" y1="0" x2="0.35" y2="1"><stop offset="0" stop-color="{p.bg_top}"/>'
        f'<stop offset="1" stop-color="{p.bg_bottom}"/></linearGradient>'
    ]
    lights = []
    for i, (colour, cx, cy, rx, ry) in enumerate(glows):
        defs.append(
            f'<radialGradient id="glow{i}"><stop offset="0" stop-color="{colour}" stop-opacity=".30"/>'
            f'<stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>'
        )
        lights.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#glow{i})"/>')
    head = []
    if label:
        head.append(text(24, 36, label, 12, fill=p.accent, sans=False, bold=True, spacing=0.5))
    if label_right:
        head.append(text(width - 24, 36, label_right, 12, fill=p.dim, anchor="end"))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">'
        f'<title id="title">{bp.esc(title)}</title><desc id="desc">{bp.esc(desc)}</desc>'
        f"<defs>{''.join(defs)}<clipPath id=\"frame\"><rect width=\"{width}\" height=\"{height}\" rx=\"14\"/></clipPath></defs>"
        f"<style>.sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}{css}{REDUCE}</style>"
        f'<g clip-path="url(#frame)"><rect width="{width}" height="{height}" fill="url(#bg)"/>{"".join(lights)}</g>'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="13.5" fill="none" stroke="{p.border}"/>'
        f"{''.join(head)}{body}</svg>\n"
    )


def _pill(x: float, y: float, label: str, p: Palette, *, filled: bool, dot: str = "") -> tuple[str, float]:
    """A rounded label; returns the SVG and its width."""
    h = 32
    if filled:
        w = mono_width(label, 14) + 28
        svg = (f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="16" fill="{p.accent}"/>'
               + text(x + 14, y + 21, label, 14, fill=p.accent_ink, sans=False, bold=True))
    else:
        w = sans_width(label, 14) + (40 if dot else 28)
        svg = f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="16" fill="{p.wash}" stroke="{p.border}"/>'
        tx = x + 14
        if dot:
            svg += f'<circle class="blink" cx="{x + 17}" cy="{y + 16}" r="4" fill="{dot}"/>'
            tx = x + 29
        svg += text(tx, y + 21, label, 14, fill=p.ink)
    return svg, w


# ---------------------------------------------------------------- hero

HERO_H = 280
HERO_TEXT_W = 480
NAME_SIZE = 58
ROLE_SIZE = 20
# The atom on the right: four rings round a "</>" nucleus, one electron on each,
# every ring turning at its own speed. (radius, dashed, which palette colour,
# electron size, starting angle, seconds per turn)
ATOM_CX, ATOM_CY = 726, 140
ORBITS = (
    (40, False, "accent", 6.5, 20, 8),
    (64, True, "second", 6, 150, 13),
    (88, False, "third", 5, 250, 19),
    (112, True, "fourth", 4.5, 320, 27),
)


def _role_line(profile: dict) -> list[str]:
    parts = [profile["role"]]
    for item in profile.get("focus", []):
        if sans_width(" / ".join(parts + [item]), ROLE_SIZE) > HERO_TEXT_W:
            break
        parts.append(item)
    return parts


def _atom(p: Palette) -> tuple[str, str]:
    """The atom's SVG and the CSS that turns its rings."""
    rings, css = [], ["@keyframes spin{to{transform:rotate(360deg)}}"]
    for i, (r, dashed, role, size, angle, seconds) in enumerate(ORBITS):
        colour = getattr(p, role)
        dash = ' stroke-dasharray="3 9"' if dashed else ""
        ex = r * math.cos(math.radians(angle))
        ey = r * math.sin(math.radians(angle))
        rings.append(
            f'<circle class="orbit" r="{r}" fill="none" stroke="{p.ink}" stroke-opacity=".16" stroke-width="1.4"{dash}/>'
            f'<g class="spin-{i}"><circle cx="{ex:.1f}" cy="{ey:.1f}" r="{size * 2.2:.1f}" fill="{colour}" fill-opacity=".18"/>'
            f'<circle class="electron" cx="{ex:.1f}" cy="{ey:.1f}" r="{size}" fill="{colour}"/></g>'
        )
        css.append(f".spin-{i}{{animation:spin {seconds}s linear infinite}}")
    nucleus = (
        f'<circle class="halo" r="34" fill="{p.accent}" fill-opacity=".22"/>'
        f'<circle r="24" fill="{p.accent}"/>'
        + text(0, 5, "</>", 15, fill=p.accent_ink, sans=False, bold=True, anchor="middle")
    )
    css.append("[class^=spin-]{transform-origin:0 0}.halo{animation:pulse 3s ease-in-out infinite}")
    return f'<g transform="translate({ATOM_CX} {ATOM_CY})">{"".join(rings)}{nucleus}</g>', "".join(css)


def render_hero(profile: dict, p: Palette = NEON) -> str:
    name = profile["name"]
    size = min(NAME_SIZE, math.floor(HERO_TEXT_W / (len(name) * 0.62) * 10) / 10)
    role = _role_line(profile)
    role_svg = (
        f'<text class="sans" x="44" y="166" font-size="{ROLE_SIZE}" fill="{p.dim}">'
        + f'<tspan fill="{p.accent}"> / </tspan>'.join(bp.esc(part) for part in role)
        + "</text>"
    )
    handle, hw = _pill(44, 192, "@" + profile["login"], p, filled=True)
    status = ""
    if profile.get("status"):
        status, _ = _pill(44 + hw + 12, 192, profile["status"], p, filled=False, dot=p.ok)
    atom, atom_css = _atom(p)
    body = (
        '<defs><pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.1" fill="{p.dot}"/></pattern></defs>'
        f'<rect x="1" y="1" width="{FULL - 2}" height="{HERO_H - 2}" rx="13" fill="url(#dots)"/>'
        + text(44, 72, "~ $", 18, fill=p.accent, sans=False, bold=True)
        + f'<rect class="cursor" x="86" y="58" width="10" height="17" fill="{p.accent}"/>'
        + text(44, 132, name, size, fill=p.ink, bold=True, cls="name")
        + role_svg + handle + status
        + atom
    )
    css = atom_css + (
        ".cursor{animation:blink 1s steps(1,end) infinite}.blink{animation:pulse 2s ease-in-out infinite}"
        "@keyframes blink{50%{opacity:0}}@keyframes pulse{50%{opacity:.35}}"
    )
    return card(
        FULL, HERO_H, body, p=p, css=css,
        title=f"{name}, {profile['role']}",
        desc=f"{name}: {' / '.join(role)}. @{profile['login']}. {profile.get('status', '')}. "
             "Beside the name, electrons circle a code-bracket nucleus.",
        glows=((p.third, 150, 40, 260, 150), (p.accent, 430, 330, 260, 110), (p.second, 790, 260, 240, 140)),
    )


# ---------------------------------------------------------------- about

ABOUT_H = 248
ABOUT_TEXT_W = 700
SECONDS_PER_ITEM = 4.5


def _first_sentence(description: str) -> str:
    return re.split(r"(?<=[.!?])\s", description.strip(), maxsplit=1)[0]


def _rotation_css(count: int) -> str:
    """Keyframes that show item i for its share of the loop, with a short cross-fade."""
    if count < 2:
        return ""
    period = SECONDS_PER_ITEM * count
    fade = 0.5 / period * 100
    rules = []
    for i in range(count):
        start, end = i / count * 100, (i + 1) / count * 100
        if i == 0:
            frames = (f"0%{{opacity:1}}{end - fade:.2f}%{{opacity:1}}{end:.2f}%{{opacity:0}}"
                      f"{100 - fade:.2f}%{{opacity:0}}100%{{opacity:1}}")
        else:
            frames = (f"0%{{opacity:0}}{start:.2f}%{{opacity:0}}{start + fade:.2f}%{{opacity:1}}"
                      f"{end - fade:.2f}%{{opacity:1}}{end:.2f}%{{opacity:0}}100%{{opacity:0}}")
        rules.append(f".item-{i}{{animation:item-{i} {period:.1f}s linear infinite}}@keyframes item-{i}{{{frames}}}")
    return "".join(rules)


def render_about(profile: dict, p: Palette = NEON) -> str:
    crew = Crew(p)
    projects = profile["projects"]
    items, dots = [], []
    for i, project in enumerate(projects):
        question = project.get("question") or f"What is {project['name']}?"
        q_lines = bp.clamp(bp.wrap(question, sans_chars(ABOUT_TEXT_W, 26, bold=True)), 2,
                           sans_chars(ABOUT_TEXT_W, 26, bold=True))
        parts = [text(44, 82 + j * 32, line, 26, fill=p.ink, bold=True) for j, line in enumerate(q_lines)]
        y = 82 + (len(q_lines) - 1) * 32
        parts.append(f'<rect x="44" y="{y + 12}" width="44" height="3" rx="1.5" fill="{p.accent}"/>')
        parts.append(text(44, y + 40, project["name"], 13, fill=p.accent, sans=False, bold=True))
        chars = sans_chars(ABOUT_TEXT_W, 15)
        for j, line in enumerate(bp.clamp(bp.wrap(_first_sentence(project["description"]), chars), 2, chars)):
            parts.append(text(44, y + 62 + j * 20, line, 15, fill=p.dim))
        hidden = ' opacity="0"' if i else ""
        items.append(f'<g class="item-{i}"{hidden}>{"".join(parts)}</g>')
        dx = FULL - 24 - (len(projects) - 1 - i) * 14
        dots.append(f'<circle cx="{dx - 4}" cy="32" r="3.5" fill="{p.faint}"/>'
                    f'<g class="dot item-{i}"{hidden}><circle cx="{dx - 4}" cy="32" r="3.5" fill="{p.accent}"/></g>')
    now = ""
    if profile.get("now"):
        line = fit(f"Right now: {profile['now']}", sans_chars(FULL - 24 - 62, 15, bold=True))
        now = (f'<circle class="blink" cx="48" cy="{ABOUT_H - 31}" r="4" fill="{p.ok}"/>'
               + text(62, ABOUT_H - 26, line, 15, fill=p.ink, bold=True))
    perch = (
        f'<rect x="784" y="104" width="56" height="56" rx="12" fill="{p.wash}" stroke="{p.border}"/>'
        + text(812, 146, "?", 34, fill=p.accent, bold=True, anchor="middle")
        + crew.add("sit", 806, 104, scale=0.9)
    )
    body = "".join(items) + "".join(dots) + now + perch
    css = crew.css() + _rotation_css(len(projects)) + (
        ".blink{animation:pulse 2s ease-in-out infinite}@keyframes pulse{50%{opacity:.35}}")
    questions = " ".join(pr.get("question") or f"What is {pr['name']}?" for pr in projects)
    return card(
        FULL, ABOUT_H, body, p=p, css=css, label="~/about",
        title="About me",
        desc=f"Questions my projects answer: {questions} Right now: {profile.get('now', '')}",
        glows=((p.third, 760, 60, 260, 140), (p.second, 120, 260, 260, 90)),
    )


# ---------------------------------------------------------------- projects

PROJECT_H = 232
DESC_LINES = 4


def _repo(url: str) -> str:
    return re.sub(r"^https?://(www\.)?github\.com/", "", url).rstrip("/")


def render_project(project: dict, index: int, p: Palette = NEON) -> str:
    crew = Crew(p)
    w = HALF
    name = project["name"]
    size = 20.0
    while size > 15 and sans_width(name, size, bold=True) > w - 48:
        size -= 0.5
    name = fit(name, sans_chars(w - 48, size, bold=True))
    chars = sans_chars(w - 48, 13.5)
    desc = bp.clamp(bp.wrap(project["description"], chars), DESC_LINES, chars)
    stack = project.get("stack", [])[:3]
    colour = next((readable(ICONS[s][0], p) for s in stack if s in ICONS), p.accent)
    floor = 190
    figure = crew.add("run" if index % 2 else "walk", w - 168 + (index % 2) * 20, floor,
                      scale=0.72, pace=120, delay=index * 1.7)
    body = (
        text(24, 48, name, size, fill=p.ink, bold=True)
        + "".join(text(24, 78 + i * 20, line, 13.5, fill=p.dim, cls="desc") for i, line in enumerate(desc))
        + f'<line x1="24" y1="{floor + 0.5}" x2="{w - 24}" y2="{floor + 0.5}" stroke="{p.border}" stroke-dasharray="2 5"/>'
        + figure
        + f'<circle cx="30" cy="{floor + 22}" r="5" fill="{colour}"/>'
        + text(42, floor + 27, " · ".join(stack), 12.5, fill=p.dim)
        + text(w - 24, floor + 27, "open repo →", 12.5, fill=p.accent, sans=False, bold=True, anchor="end")
    )
    glow = (p.second, p.accent, p.third)[index % 3]
    return card(
        w, PROJECT_H, body, p=p, css=crew.css(),
        title=f"{project['name']}",
        desc=f"{project['name']}: {project['description']} Built with {', '.join(project.get('stack', []))}. "
             f"Repository {_repo(project['url'])}.",
        glows=((glow, w - 40, -10, 180, 110),),
    )


# ---------------------------------------------------------------- tools

TILE, TILE_GAP = 50, 10


def _tools(profile: dict) -> list[str]:
    seen: list[str] = []
    for row in profile.get("stack", []):
        for item in row["items"]:
            if item not in seen:
                seen.append(item)
    return seen


def _tile_width(name: str) -> float:
    return TILE if name in ICONS else max(TILE, mono_width(name, 12) + 24)


def render_tools(profile: dict, p: Palette = NEON) -> str:
    crew = Crew(p)
    tools = _tools(profile)
    usable = FULL - 64
    rows: list[list[str]] = [[]]
    used = 0.0
    for name in tools:
        tw = _tile_width(name)
        if rows[-1] and used + TILE_GAP + tw > usable:
            rows.append([])
            used = 0.0
        used += (TILE_GAP if rows[-1] else 0) + tw
        rows[-1].append(name)
    tiles = []
    top = 58
    for r, row in enumerate(rows):
        row_w = sum(_tile_width(n) for n in row) + TILE_GAP * (len(row) - 1)
        x = (FULL - row_w) / 2
        y = top + r * (TILE + TILE_GAP)
        for name in row:
            tw = _tile_width(name)
            frame = f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{TILE}" rx="12" fill="{p.wash}" stroke="{p.border}"/>'
            if name in ICONS:
                colour, path = ICONS[name]
                s = 28 / 24
                tiles.append(
                    f'<g class="tile logo">{frame}<path transform="translate({x + (tw - 28) / 2:.1f} {y + 11}) '
                    f'scale({s:.4f})" fill="{readable(colour, p)}" d="{path}"/></g>'
                )
            else:
                tiles.append(f'<g class="tile named">{frame}'
                             + text(x + tw / 2, y + 30, name, 12, fill=p.ink, sans=False, bold=True, anchor="middle")
                             + "</g>")
            x += tw + TILE_GAP
    floor = top + len(rows) * (TILE + TILE_GAP) + 44
    height = floor + 22
    body = (
        "".join(tiles)
        + f'<line x1="24" y1="{floor + 0.5}" x2="{FULL - 24}" y2="{floor + 0.5}" stroke="{p.border}" stroke-dasharray="2 5"/>'
        + crew.add("walk", 60, floor, scale=0.8, pace=520, delay=3)
        + crew.add("wave", FULL - 70, floor, scale=0.8)
    )
    return card(
        FULL, height, body, p=p, css=crew.css(), label="~/tools", label_right="what I build with",
        title="Tools I build with", desc="Tools I build with: " + ", ".join(tools) + ".",
        glows=((p.accent, 120, height + 20, 260, 90), (p.second, 780, -10, 240, 100)),
    )


# ---------------------------------------------------------------- links

LINK_W, LINK_H = 250, 64


def _address(url: str) -> str:
    return re.sub(r"^(https?://)?(www\.)?|^mailto:", "", url).rstrip("/")


def render_link(link: dict, index: int, p: Palette = NEON) -> str:
    value = link.get("text") or _address(link["url"])
    value = fit(value, sans_chars(LINK_W - 30 - 54, 11.5, bold=True))
    accent = (p.accent, p.second, p.third, p.ok)[index % 4]
    body = (
        f'<circle cx="30" cy="32" r="14" fill="{p.wash}" stroke="{p.border}"/>'
        + text(30, 37, link["label"][:1].upper(), 14, fill=accent, sans=False, bold=True, anchor="middle")
        + text(54, 27, link["label"], 11, fill=p.dim)
        + text(54, 45, value, 11.5, fill=p.ink, bold=True, cls="value")
        + text(LINK_W - 16, 38, "→", 15, fill=accent, anchor="end")
    )
    return card(LINK_W, LINK_H, body, p=p, title=f"{link['label']}: {value}", desc=f"{link['label']}: {link['url']}",
                glows=((accent, LINK_W, 0, 120, 60),))
