"""Section 1 of the motherboard design: the board itself.

You are the processor. Each row of the stack in profile.json sits on a part of the
board (languages on the CPU, web on the chipset, AI/ML on the GPU, data in memory,
ops on the power connector), your links come out of the I/O ports, and there is an
expansion slot for each project card below. Signals pulse along the traces.

The board is drawn in isometric projection: board coordinates (x across, y deep,
z up) map to the image through iso(). Labels stay flat so they remain readable.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import blueprint as bp

W, H = 880, 560
OX, OY, K = 392, 150, 0.62       # where the board's back corner sits, and its scale
A, B = 0.866 * K, 0.5 * K        # cos 30 and sin 30, scaled
BW, BD = 640, 460                # board width (x) and depth (y)

BG = "#04060b"
PCB = "#0c2a22"
PCB_EDGE = "#1b5c47"
COPPER = "#c9a227"
SIGNAL = "#67f3ff"
TEXT = "#cbd5e1"
DIM = "#94a3b8"
SILK = "#e6fff7"

LABEL_W = 210        # widest a label's item lines may run
TITLE_SIZE, ITEM_SIZE, ITEM_LEADING = 14, 12, 16
NAME_SPACE = 228     # board units the printed name may span
MAX_SLOTS = 4
TALLEST = 46         # height of the tallest part (the memory sticks), in board units

# The board is a diamond, so labels go in the four corners of the image around it.
COLUMN_X = {"left": 24, "right": W - 24 - LABEL_W}
CORNER = {"io": "tl", "chipset": "tl", "cpu": "tr", "memory": "tr", "gpu": "bl", "power": "br"}
# The vertical room (top, bottom) each corner has before its labels would touch the
# board; RenderBoardTest.test_labels_sit_clear_of_the_board holds these to the geometry.
ROOM = {"tl": (58, 200), "tr": (58, 256), "bl": (357, 548), "br": (413, 548)}
SPACING = 8

PART_FOR_CODE = {
    "LANG": ("cpu", "CPU · LANGUAGES"),
    "WEB": ("chipset", "CHIPSET · WEB"),
    "AI/ML": ("gpu", "GPU · AI / ML"),
    "DATA": ("memory", "MEMORY · DATA"),
    "OPS": ("power", "POWER · OPS"),
}

# Where each label's pointer touches its part: board x, y and height z.
ANCHORS = {
    "io": (135, 48, 38),
    "chipset": (145, 155, 20),
    "gpu": (190, 320, 32),
    "cpu": (305, 205, 16),
    "memory": (492, 214, 46),
    "power": (596, 190, 26),
}


@dataclass(frozen=True)
class Label:
    part: str
    title: str
    lines: tuple[str, ...]


# ---------------------------------------------------------------- geometry


def iso(x: float, y: float, z: float = 0) -> tuple[float, float]:
    """Board coordinates to image coordinates."""
    return OX + (x - y) * A, OY + (x + y) * B - z * K


def _poly(points, fill: str, stroke: str = "none", cls: str = "") -> str:
    pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
    c = f' class="{cls}"' if cls else ""
    return f'<polygon{c} points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="0.8"/>'


def box(spec: tuple, top: str, right: str, front: str, stroke: str = "#00000066",
        top_cls: str = "") -> str:
    """A solid block: its top and the two faces that look towards the viewer."""
    x0, y0, x1, y1, z0, z1 = spec
    return (
        _poly([iso(x1, y0, z1), iso(x1, y1, z1), iso(x1, y1, z0), iso(x1, y0, z0)], right, stroke)
        + _poly([iso(x0, y1, z1), iso(x1, y1, z1), iso(x1, y1, z0), iso(x0, y1, z0)], front, stroke)
        + _poly([iso(x0, y0, z1), iso(x1, y0, z1), iso(x1, y1, z1), iso(x0, y1, z1)], top, stroke, top_cls)
    )


def plane(z: float) -> str:
    """A transform that draws board coordinates flat on a surface at height z."""
    return f"matrix({A:.4f} {B:.4f} {-A:.4f} {B:.4f} {OX} {OY - z * K:.2f})"


def _path(points, z: float = 0) -> str:
    return "M" + "L".join("{:.1f} {:.1f}".format(*iso(x, y, z)) for x, y in points)


# ---------------------------------------------------------------- labels


def _greedy(items: list[str], chars: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for item in items:
        candidate = f"{current} · {item}" if current else item
        if len(candidate) <= chars or not current:
            current = candidate
        else:
            lines.append(current)
            current = item
    if current:
        lines.append(current)
    return lines


def wrap_items(items: list[str], chars: int, max_lines: int = 3) -> tuple[str, ...]:
    """Join items with ' · ', breaking between items (never inside one) into lines of
    about equal length, so a short last item is not left on its own."""
    lines = _greedy(items, chars)
    for target in range(1, chars + 1):
        balanced = _greedy(items, target)
        if len(balanced) <= len(lines):
            lines = balanced
            break
    return tuple(bp.clamp(lines, max_lines, chars))


def board_labels(profile: dict) -> list[Label]:
    chars = bp.chars_that_fit(LABEL_W, ITEM_SIZE)
    labels = []
    for row in profile.get("stack", []):
        if row["code"] in PART_FOR_CODE:
            part, title = PART_FOR_CODE[row["code"]]
            labels.append(Label(part, title, wrap_items(row["items"], chars)))
    links = [f"github.com/{profile['login']}"] + [link["label"] for link in profile.get("links", [])]
    labels.append(Label("io", "I/O · LINKS", wrap_items(links, chars)))
    return labels


def layout_column(desired: list[float], heights: list[float], top: float, bottom: float,
                  spacing: float) -> list[float]:
    """Tops for boxes of `heights`, in order, as near `desired` as the room allows,
    with at least `spacing` between one box's bottom and the next one's top."""
    tops: list[float] = []
    for i, d in enumerate(desired):
        floor = tops[-1] + heights[i - 1] + spacing if tops else top
        tops.append(max(d, top, floor))
    if tops and tops[-1] + heights[-1] > bottom:
        tops[-1] = bottom - heights[-1]
        for i in range(len(tops) - 2, -1, -1):
            tops[i] = min(tops[i], tops[i + 1] - spacing - heights[i])
    return tops


def _box_height(label: Label) -> float:
    return 32 + ITEM_LEADING * len(label.lines)


def _draw_labels(labels: list[Label]) -> str:
    corners: dict[str, list[tuple[Label, tuple[float, float]]]] = {c: [] for c in ROOM}
    for label in labels:
        corners[CORNER[label.part]].append((label, iso(*ANCHORS[label.part])))
    out = []
    for corner, entries in corners.items():
        entries.sort(key=lambda e: e[1][1])
        side = "left" if corner.endswith("l") else "right"
        heights = [_box_height(label) for label, _ in entries]
        desired = [ay - h / 2 for (_, (_, ay)), h in zip(entries, heights)]
        tops = layout_column(desired, heights, *ROOM[corner], SPACING)
        x = COLUMN_X[side]
        for (label, (ax, ay)), top, h in zip(entries, tops, heights):
            left, width = x - 9, LABEL_W + 18
            edge_x = left + width if side == "left" else left
            out.append(
                f'<path d="M{edge_x:.1f} {top + h / 2:.1f}L{ax:.1f} {ay:.1f}" stroke="{SIGNAL}" '
                f'stroke-opacity="0.55" stroke-width="1" fill="none"/>'
                f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="3" fill="{SIGNAL}"/>'
                f'<rect class="label" x="{left}" y="{top:.1f}" width="{width}" height="{h}" rx="4" '
                f'fill="{BG}" fill-opacity="0.85" stroke="{SIGNAL}" stroke-opacity="0.3"/>'
            )
            title_y = top + 19
            out.append(
                f'<text class="label-title {side}" x="{x}" y="{title_y:.1f}" font-size="{TITLE_SIZE}" '
                f'font-weight="700" letter-spacing="1.5" fill="{SIGNAL}">{bp.esc(label.title)}</text>'
            )
            for i, line in enumerate(label.lines):
                out.append(
                    f'<text class="label-item" x="{x}" y="{title_y + 20 + i * ITEM_LEADING:.1f}" '
                    f'font-size="{ITEM_SIZE}" fill="{TEXT}">{bp.esc(line)}</text>'
                )
    return "".join(out)


# ---------------------------------------------------------------- the board


TRACE_ROUTES = (
    [[(360, 172 + k * 14), (410, 172 + k * 14)] for k in range(4)]                        # CPU to memory
    + [[(250, 176 + k * 12), (222, 176 + k * 12), (180, 134 + k * 12)] for k in range(3)]  # CPU to chipset
    + [[(268 + k * 14, 260), (268 + k * 14, 288)] for k in range(3)]                       # CPU to GPU
    + [[(360, 220 + k * 8), (566, 220 + k * 8)] for k in range(3)]                         # CPU to power
    + [[(290 + k * 12, 150), (290 + k * 12, 44 + k * 10), (230, 44 + k * 10)] for k in range(3)]  # CPU to I/O
    + [[(340, 150), (340, 100), (390, 50), (520, 50)]]                                     # CPU to BIOS
)


def _slot_routes(slots: int) -> list:
    return [[(120 + k * 14, 190), (120 + k * 14, 374 + k * 20)] for k in range(slots)]  # chipset to slots


def _board_surface() -> str:
    parts = [box((0, 0, BW, BD, -12, 0), PCB, "#071a15", "#051310", PCB_EDGE)]
    for gx in range(40, BW, 40):
        parts.append(f'<path d="{_path([(gx, 0), (gx, BD)])}" stroke="#123b2f" stroke-width="0.7"/>')
    for gy in range(40, BD, 40):
        parts.append(f'<path d="{_path([(0, gy), (BW, gy)])}" stroke="#123b2f" stroke-width="0.7"/>')
    return "".join(parts)


def _traces(slots: int) -> str:
    out = []
    for i, route in enumerate(list(TRACE_ROUTES) + _slot_routes(slots)):
        d = _path(route)
        out.append(f'<path class="trace" d="{d}" stroke="{COPPER}" stroke-opacity="0.75" stroke-width="1.6" fill="none"/>')
        out.append(
            f'<path class="pulse" style="animation-delay:{(i * 0.37) % 3:.2f}s" d="{d}" '
            f'stroke="{SIGNAL}" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
        )
    return "".join(out)


def _silkscreen(profile: dict, slots: int) -> str:
    """Text printed flat on the board: slot numbers, and the name like a model name."""
    name = profile["name"].upper()
    size = math.floor(min(26.0, (NAME_SPACE / max(len(name), 1) - 1) / bp.CHAR_W) * 100) / 100
    initials = "".join(w[0] for w in profile["name"].split()[:2]).upper()
    rows = [
        f'<text class="name" x="400" y="404" font-size="{size:.2f}" font-weight="800" letter-spacing="1" '
        f'fill="{SILK}" fill-opacity="0.92">{bp.esc(name)}</text>',
        f'<text x="401" y="424" font-size="10" letter-spacing="1.2" fill="{SILK}" fill-opacity="0.7">'
        f"{bp.esc(profile['role'].upper())} · @{bp.esc(profile['login'])}</text>",
        f'<text x="401" y="441" font-size="8.5" letter-spacing="1" fill="{SILK}" fill-opacity="0.45">'
        f"{bp.esc(initials)}-01 MAINBOARD · HAND-ROUTED</text>",
    ]
    for i in range(slots):
        rows.append(
            f'<text x="338" y="{382 + i * 20}" font-size="8.5" letter-spacing="1" fill="{SILK}" '
            f'fill-opacity="0.6">SLOT {i + 1}</text>'
        )
    return f'<g class="silk" transform="{plane(0)}" font-family="{bp.FONT}">{"".join(rows)}</g>'


def _parts(profile: dict, slots: int) -> str:
    """Every component, drawn back to front."""
    initials = "".join(w[0] for w in profile["name"].split()[:2]).upper()
    drawables: list[tuple[float, str]] = []

    def add(depth: float, svg: str) -> None:
        drawables.append((depth, svg))

    # Rear I/O shield with ports on its front face.
    io = box((40, 16, 230, 80, 0, 38), "#aeb6c2", "#7d8592", "#5d6470")
    for px in (60, 104, 148, 192):
        io += _poly([iso(px, 80, 30), iso(px + 24, 80, 30), iso(px + 24, 80, 14), iso(px, 80, 14)], "#111827")
    add(310, io)

    # Chipset with a finned heatsink.
    chipset = box((110, 120, 180, 190, 0, 8), "#1f2937", "#111827", "#0b1220")
    for f in range(6):
        fx = 116 + f * 10
        chipset += box((fx, 126, fx + 4, 184, 8, 20), "#9ca3af", "#6b7280", "#4b5563")
    add(370, chipset)

    # BIOS chip and the coin battery.
    add(626, box((520, 34, 556, 70, 0, 5), "#111827", "#0b1220", "#05080f"))
    add(660, f'<g transform="{plane(4)}"><circle cx="598" cy="64" r="18" fill="#cbd5e1" stroke="#64748b"/>'
             f'<circle cx="598" cy="64" r="11" fill="none" stroke="#94a3b8"/></g>')

    # The CPU: a glowing socket, the chip, and the chip's markings.
    cpu = (
        f'<g transform="{plane(0.5)}"><rect class="halo" x="236" y="136" width="138" height="138" rx="10" '
        f'fill="{SIGNAL}" fill-opacity="0.16"/></g>'
        + box((250, 150, 360, 260, 0, 6), "#2a2f3a", "#1c2028", "#14171d")
        + box((261, 161, 349, 249, 6, 16), "#d4d9e1", "#a7aebb", "#8b93a1")
        + f'<g class="silk" transform="{plane(16)}" font-family="{bp.FONT}" fill="#2b2f38">'
        f'<text x="270" y="196" font-size="24" font-weight="800" letter-spacing="1">{bp.esc(initials)}</text>'
        f'<text x="270" y="214" font-size="7.5" letter-spacing="0.6">{bp.esc(profile["role"].upper())}</text>'
        f'<text x="270" y="238" font-size="6.5" fill="#5b6270">@{bp.esc(profile["login"])}</text></g>'
    )
    add(620, cpu)

    # Capacitors around the socket and the board.
    for cx, cy in ((232, 132), (372, 134), (372, 270), (232, 272), (388, 330), (88, 226), (520, 300)):
        add(cx + cy + 16, box((cx, cy, cx + 8, cy + 8, 0, 12), "#d4a24c", "#a77b2c", "#7d5a1d"))

    # GPU in the top slot, with two spinning fans and an accent stripe.
    gpu = box((50, 288, 330, 352, 0, 32), "#1f2937", "#111827", "#0b1220")
    gpu += _poly([iso(50, 352, 26), iso(330, 352, 26), iso(330, 352, 22), iso(50, 352, 22)], "#f472b6")
    for fx in (120, 260):
        blades = "".join(
            f'<path d="M{fx} 320L{fx + 23 * math.cos(math.radians(a)):.1f} {320 + 23 * math.sin(math.radians(a)):.1f}" '
            f'stroke="#4b5563" stroke-width="7" stroke-linecap="round"/>'
            for a in range(0, 360, 60)
        )
        gpu += (
            f'<g transform="{plane(32)}"><circle cx="{fx}" cy="320" r="27" fill="#0b1220" stroke="#374151"/>'
            f'<g class="fan">{blades}</g><circle cx="{fx}" cy="320" r="6" fill="#f472b6"/></g>'
        )
    add(682, gpu)

    # Empty expansion slots, one per project card below.
    for i in range(slots):
        y = 374 + i * 20
        slot = box((60, y, 330, y + 10, 0, 7), "#111827", "#0b1220", "#05080f")
        slot += f'<g transform="{plane(7)}"><rect x="66" y="{y + 3}" width="258" height="4" fill="{COPPER}" fill-opacity="0.55"/></g>'
        add(330 + y + 10, f'<g class="slot">{slot}</g>')

    # Memory sticks with lit tops that cycle colour.
    for k, x0 in enumerate((410, 434, 458, 482)):
        stick = box((x0, 110, x0 + 10, 310, 0, TALLEST), "#22d3ee", "#1e2a5a", "#151d40", top_cls="led")
        add(x0 + 10 + 310, stick.replace('class="led"', f'class="led" style="animation-delay:{k * 0.4:.1f}s"'))

    # Power connector with its pins, and a blinking power light.
    pins = "".join(
        f'<rect x="{px}" y="{py}" width="9" height="7" fill="#facc15"/>'
        for py in range(150, 234, 12) for px in (576, 592, 608)
    )
    power = (
        box((566, 140, 626, 240, 0, 26), "#2d3340", "#1f242e", "#171b23")
        + f'<g transform="{plane(26)}">{pins}</g>'
        + f'<g transform="{plane(0)}"><circle class="power-led" cx="610" cy="262" r="6" fill="#22c55e"/></g>'
    )
    add(866, power)

    drawables.sort(key=lambda d: d[0])
    return "".join(svg for _, svg in drawables)


def _dust(count: int = 46) -> str:
    seed = 7_349
    dots = []
    for _ in range(count):
        seed = seed * 48271 % 2147483647
        x = seed % W
        seed = seed * 48271 % 2147483647
        y = seed % H
        seed = seed * 48271 % 2147483647
        dots.append(f'<circle cx="{x}" cy="{y}" r="{0.5 + (seed % 8) / 10:.1f}" fill="#9fd8e8" fill-opacity="{0.15 + (seed % 5) / 20:.2f}"/>')
    return "".join(dots)


CSS = f"""
.pulse{{stroke-dasharray:9 320;animation:flow 3s linear infinite}}
@keyframes flow{{to{{stroke-dashoffset:-329}}}}
.float{{animation:float 6s ease-in-out infinite}}
@keyframes float{{50%{{transform:translateY(-8px)}}}}
.fan{{transform-box:fill-box;transform-origin:center;animation:spin 1.6s linear infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.halo{{animation:halo 2.6s ease-in-out infinite}}
@keyframes halo{{50%{{fill-opacity:.42}}}}
.led{{animation:rgb 6s linear infinite}}
@keyframes rgb{{0%,100%{{fill:#22d3ee}}33%{{fill:#a78bfa}}66%{{fill:#f472b6}}}}
.power-led{{animation:blink 1.2s steps(1) infinite}}
@keyframes blink{{50%{{fill:#14532d}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}
"""


def render_board(profile: dict) -> str:
    slots = min(len(profile.get("projects", [])), MAX_SLOTS)
    labels = board_labels(profile)
    login = profile["login"]
    header = (
        f'<text x="24" y="40" font-size="12" font-weight="700" letter-spacing="2.5" fill="{SIGNAL}">'
        f"~/mainboard</text>"
        f'<text x="{W - 24}" y="40" font-size="11" letter-spacing="1" fill="{DIM}" text-anchor="end">'
        f"github.com/{bp.esc(login)}</text>"
    )
    shadow_x = iso(BW / 2, BD / 2)[0]
    body = "".join([
        f'<rect width="{W}" height="{H}" rx="12" fill="{BG}"/>',
        '<radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#0f3b4a" stop-opacity=".85"/>'
        f'<stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>',
        f'<ellipse cx="440" cy="310" rx="430" ry="240" fill="url(#glow)"/>',
        _dust(),
        f'<ellipse cx="{shadow_x:.0f}" cy="{H - 18}" rx="280" ry="13" fill="#000" fill-opacity="0.6"/>',
        f'<g class="float">{_board_surface()}{_traces(slots)}{_silkscreen(profile, slots)}{_parts(profile, slots)}</g>',
        _draw_labels(labels),
        header,
    ])
    stack_desc = "; ".join(f"{l.title}: {' '.join(l.lines)}" for l in labels)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-labelledby="title desc" font-family="{bp.FONT}">'
        f'<title id="title">{bp.esc(profile["name"])}, {bp.esc(profile["role"])}: a motherboard of the stack</title>'
        f'<desc id="desc">A circuit board with {bp.esc(profile["name"])} as the processor. {bp.esc(stack_desc)}. '
        f"{slots} expansion slots for the projects below.</desc>"
        f"<style>{CSS}</style>{body}</svg>\n"
    )
