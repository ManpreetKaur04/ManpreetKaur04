"""A snake that wanders over the contribution graph without eating anything.

The snake is four rounded squares, shrinking towards the tail. Each night it gets
a new route: it glides to one random spot on the grid after another, turning
naturally on the way, then comes back to where it started so the loop never
jumps. Every square stays exactly as it is, commits included.

Motion is CSS only: one shared keyframe path, with each segment a step behind the
one in front. On the first frame, and for people who ask for reduced motion, the
snake simply waits where its route begins.
"""

from __future__ import annotations

import random

import activity
import night
from night import NEON, Palette

W = night.FULL
PITCH, CELL = 15, 11
ROWS = 7
SIZES = (13.5, 11.5, 10.1, 9.3)     # head to tail
LENGTH = len(SIZES)
STEP = 0.11                         # seconds to glide one square
MIN_STEPS = 300
TOP = 58

Move = tuple[int, int]


def _sweeping(path: list[tuple[int, int]]) -> bool:
    """True when the loop never doubles straight back, including where it closes."""
    n = len(path)
    return all(path[i] != path[(i + 2) % n] for i in range(n))


def _attempt(weeks: int, rng: random.Random) -> list[tuple[int, int]]:
    start = (rng.randrange(weeks), rng.randrange(ROWS))
    path = [start]
    last: Move | None = None

    def inside(c: int, r: int) -> bool:
        return 0 <= c < weeks and 0 <= r < ROWS

    def step_towards(cur: tuple[int, int], target: tuple[int, int]) -> Move:
        dc, dr = target[0] - cur[0], target[1] - cur[1]
        options = [m for m in ((1 if dc > 0 else -1, 0) if dc else None,
                               (0, 1 if dr > 0 else -1) if dr else None) if m]
        back = (-last[0], -last[1]) if last else None
        forward = [m for m in options if m != back]
        if not forward:   # the target is straight behind: swing out sideways first
            side = [(0, 1), (0, -1)] if last and last[1] == 0 else [(1, 0), (-1, 0)]
            forward = [m for m in side if inside(cur[0] + m[0], cur[1] + m[1])]
            return rng.choice(forward) if forward else back   # a one-week grid leaves no room
        if last in forward and (len(forward) == 1 or rng.random() < 0.72):
            return last
        return rng.choice([m for m in forward if m != last] or forward)

    def travel(target: tuple[int, int]) -> None:
        nonlocal last
        cur = path[-1]
        while cur != target:
            last = step_towards(cur, target)
            cur = (cur[0] + last[0], cur[1] + last[1])
            path.append(cur)

    while len(path) < MIN_STEPS:
        here = path[-1][0]
        far = [c for c in range(weeks) if abs(c - here) >= weeks // 3]
        travel((rng.choice(far), rng.randrange(ROWS)))
    travel(start)
    path.pop()            # the last square is the start again; the loop closes on its own
    return path


def wander(weeks: int, seed: int) -> list[tuple[int, int]]:
    """A closed route of (week, weekday) squares, the same for the same seed. It
    never doubles back unless the grid is too narrow to turn round in."""
    rng = random.Random(seed)
    for _ in range(200):
        path = _attempt(weeks, rng)
        if _sweeping(path):
            break
    return path


def _centre(x0: float, c: int, r: int) -> tuple[float, float]:
    return x0 + c * PITCH + CELL / 2, TOP + r * PITCH + CELL / 2


def render(cal: activity.Calendar, stats: activity.Stats, login: str, *, p: Palette = NEON) -> str:
    weeks = len(cal.weeks)
    x0 = (W - (weeks * PITCH - (PITCH - CELL))) / 2
    shades = night.levels(p)
    seed = cal.days[-1].date.toordinal() if cal.days else 0
    path = wander(weeks, seed)
    n = len(path)
    period = n * STEP

    cells, months = [], []
    for w, week in enumerate(cal.weeks):
        for day in week:
            r = (day.date.weekday() + 1) % 7
            lit = day.count > 0
            fill = shades[max(day.level, 1) - 1] if lit else p.tile
            cells.append(f'<rect class="cell{" lit" if lit else ""}" x="{x0 + w * PITCH:.1f}" y="{TOP + r * PITCH}" '
                         f'width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}"/>')
        first = next((d for d in week if d.date.day == 1), None)
        if first:
            months.append(night.text(x0 + w * PITCH, TOP + ROWS * PITCH + 14, first.date.strftime("%b"), 10,
                                     fill=p.faint, sans=False))

    frames = []
    for k in range(n + 1):
        cx, cy = _centre(x0, *path[k % n])
        frames.append(f"{k / n * 100:.3f}%{{transform:translate({cx:.1f}px,{cy:.1f}px)}}")
    segments = []
    for k in reversed(range(LENGTH)):           # tail first, so the head is drawn on top
        sx, sy = _centre(x0, *path[(n - k) % n])
        size = SIZES[k]
        segments.append(
            f'<g class="seg" transform="translate({sx:.1f} {sy:.1f})" style="animation-delay:{-(period - k * STEP):.2f}s">'
            f'<rect x="{-size / 2:.2f}" y="{-size / 2:.2f}" width="{size}" height="{size}" rx="{size * 0.31:.1f}" '
            f'fill="{p.second}"/></g>'
        )

    line = (f"{stats.total:,} contributions · {stats.active_days} active days · "
            f"longest streak {stats.longest_streak} days")
    floor = TOP + ROWS * PITCH + 54
    height = floor + 18
    crew = night.Crew(p)
    body = (
        "".join(cells) + "".join(months) + "".join(segments)
        + night.text(24, floor - 4, line, 12, fill=p.dim, sans=False)
        + crew.add("run", W - 250, floor, scale=0.7, pace=210, delay=1)
    )
    css = (crew.css() + f".seg{{animation:slither {period:.2f}s linear infinite}}"
           f"@keyframes slither{{{''.join(frames)}}}")
    return night.card(
        W, height, body, p=p, css=css, label="~/snake",
        label_right="it just wanders. your commits stay.",
        title=f"A snake wandering over {login}'s contribution graph",
        desc=f"A snake wanders over {login}'s last 12 months of contributions without eating any of them. "
             f"{line}. A new route every day.",
        glows=((p.third, 140, -10, 260, 90), (p.accent, 760, height + 10, 260, 90)),
    )
