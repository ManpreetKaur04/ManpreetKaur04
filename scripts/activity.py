"""Draw the last 12 months of GitHub activity as a building elevation.

One building per week. Each day with any contributions adds a floor, and the
window's brightness follows GitHub's own intensity level for that day. A week
of daily work is a seven-storey building, so height shows consistency and a
single huge day can't flatten the rest of the year.

    GH_TOKEN=... python3 scripts/activity.py LOGIN assets/activity.svg
    python3 scripts/activity.py LOGIN out.svg --input saved-response.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blueprint as bp  # noqa: E402
from blueprint import Theme  # noqa: E402

LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int


@dataclass(frozen=True)
class Calendar:
    weeks: list[list[Day]]
    total: int

    @property
    def days(self) -> list[Day]:
        return [d for week in self.weeks for d in week]


@dataclass(frozen=True)
class Stats:
    total: int
    active_days: int
    longest_streak: int
    longest_streak_start: date | None
    longest_streak_end: date | None
    current_streak: int
    busiest_day: date | None
    busiest_day_count: int
    busiest_week_index: int | None
    busiest_week_count: int


def fetch(login: str, token: str) -> dict:
    """Ask GitHub's GraphQL API for the user's contribution calendar."""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-elevation-drawing",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"GitHub API returned {err.code}: {err.read().decode()[:300]}") from err


def parse_calendar(response: dict) -> Calendar:
    if response.get("errors"):
        raise RuntimeError("; ".join(e.get("message", "unknown error") for e in response["errors"]))
    user = (response.get("data") or {}).get("user")
    if not user:
        raise RuntimeError("GitHub returned no user for that login")
    raw = user["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [
            Day(
                date=date.fromisoformat(d["date"]),
                count=int(d["contributionCount"]),
                level=LEVELS.get(d.get("contributionLevel", "NONE"), 0),
            )
            for d in week["contributionDays"]
        ]
        for week in raw["weeks"]
    ]
    weeks = [w for w in weeks if w]
    total = raw.get("totalContributions")
    if total is None:
        total = sum(d.count for w in weeks for d in w)
    return Calendar(weeks=weeks, total=int(total))


def compute_stats(cal: Calendar) -> Stats:
    days = cal.days

    longest = 0
    longest_start = longest_end = None
    run = 0
    run_start = None
    previous = None
    for d in days:
        if d.count > 0:
            if run and previous is not None and d.date - previous == timedelta(days=1):
                run += 1
            else:
                run, run_start = 1, d.date
            if run > longest:
                longest, longest_start, longest_end = run, run_start, d.date
        else:
            run = 0
        previous = d.date

    # Today may simply not have happened yet: a streak ending yesterday still counts.
    i = len(days) - 1
    if i >= 0 and days[i].count == 0:
        i -= 1
    current = 0
    while i >= 0 and days[i].count > 0:
        current += 1
        i -= 1

    busiest = None
    for d in days:
        if d.count > 0 and (busiest is None or d.count > busiest.count):
            busiest = d

    week_sums = [sum(d.count for d in w) for w in cal.weeks]
    best_week = None
    for index, total in enumerate(week_sums):
        if total > 0 and (best_week is None or total > week_sums[best_week]):
            best_week = index

    return Stats(
        total=cal.total,
        active_days=sum(1 for d in days if d.count > 0),
        longest_streak=longest,
        longest_streak_start=longest_start,
        longest_streak_end=longest_end,
        current_streak=current,
        busiest_day=busiest.date if busiest else None,
        busiest_day_count=busiest.count if busiest else 0,
        busiest_week_index=best_week,
        busiest_week_count=week_sums[best_week] if best_week is not None else 0,
    )


def short_date(d: date) -> str:
    return f"{d.day} {d.strftime('%b')}"


def plural(n: int, word: str) -> str:
    return f"{word}" if n == 1 else f"{word}s"


WIDTH, HEIGHT = 880, 348
LEFT, RIGHT = 40, 840
GROUND = 196
FLOOR = 16


# Small original sprites that cross the skyline in the game themes.
# '#' pixels take the theme's first sprite colour, '+' pixels its second.
SPRITES: dict[str, tuple[str, ...]] = {
    "robot": (
        "..#.#..",
        "..###..",
        ".#####.",
        ".#.#.#.",
        ".#####.",
        "..###..",
        ".#####.",
        ".#...#.",
    ),
    "blob": (
        "..####..",
        ".######.",
        "##+##+##",
        "########",
        ".######.",
        ".#.##.#.",
    ),
    "ship": (
        ".##......",
        ".####....",
        "+######..",
        "++#######",
        "+######..",
        ".####....",
        ".##......",
    ),
    "knight": (
        "..###...",
        ".#####..",
        ".#.#.#.+",
        ".#####.+",
        "..###..+",
        ".######+",
        "#.###...",
        "..#.#...",
        ".##.##..",
    ),
    "bunny": (
        ".#...#.",
        ".#...#.",
        ".##.##.",
        ".#####.",
        "##.#.##",
        "#######",
        ".##+##.",
        ".#####.",
        "##...##",
    ),
}
SPRITE_SCALE = {"ship": 2}
HOP = {"bunny": 7, "blob": 4}


def _sprite_scale(t: Theme) -> int:
    return SPRITE_SCALE.get(t.sprite, 3)


def _css(t: Theme) -> str:
    run = 0
    if t.sprite:
        run = RIGHT - LEFT - len(SPRITES[t.sprite][0]) * _sprite_scale(t) - 20
    return f"""
.player{{animation:run {14 if t.sprite_flies else 22}s linear infinite}}
@keyframes run{{from{{transform:translateX(0)}}to{{transform:translateX({run}px)}}}}
.bob{{animation:bob .5s steps(1) infinite}}
@keyframes bob{{50%{{transform:translateY(-{HOP.get(t.sprite, 3)}px)}}}}
.floor{{animation:light .6s ease-out both;animation-delay:var(--d,0ms)}}
@keyframes light{{from{{opacity:.2}}to{{opacity:1}}}}
.pin{{animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.shell{{fill:{t.panel};stroke:{t.ink_dim};stroke-width:1}}
.lot{{fill:none;stroke:{t.ink_faint};stroke-width:1;stroke-dasharray:2 2}}
.redline path,.redline line{{stroke:{t.accent};fill:none}}
.cell{{fill:{t.panel};stroke:{t.ink_faint};stroke-width:1}}
"""


def _building(index: int, week: list[Day], x: float, width: float, t: Theme) -> str:
    active = [d for d in week if d.count > 0]
    # Shells are always drawn; only the windows animate, lighting up west to east,
    # so the first frame (all a static renderer sees) still shows the whole skyline.
    parts = [f'<g class="bldg" style="--d:{index * 22}ms">']
    if not active:
        parts.append(f'<rect class="lot" x="{x:.1f}" y="{GROUND - 3}" width="{width:.1f}" height="3"/>')
    else:
        top = GROUND - len(active) * FLOOR - 4
        parts.append(
            f'<rect class="shell" x="{x:.1f}" y="{top}" width="{width:.1f}" height="{GROUND - top}"/>'
        )
        for storey, day in enumerate(active):
            y = GROUND - (storey + 1) * FLOOR + 3
            colour = t.windows[min(max(day.level, 1), 4) - 1]
            parts.append(
                f'<rect class="floor" x="{x + 2:.1f}" y="{y}" width="{max(width - 4, 1):.1f}" '
                f'height="{FLOOR - 6}" fill="{colour}">'
                f"<title>{short_date(day.date)}: {day.count} {plural(day.count, 'contribution')}</title>"
                f"</rect>"
            )
    parts.append("</g>")
    return "".join(parts)


def _sun(t: Theme) -> str:
    if not t.sun:
        return ""
    # A horizon glow that always shows above the rooftops, and the sun itself at the far east.
    cx, r = RIGHT - 34, 46
    return (
        f'<rect class="sun" x="{LEFT - 10}" y="{GROUND - 150}" width="{RIGHT - LEFT + 20}" height="150" '
        f'fill="url(#glow)"/>'
        f'<path d="M{cx - r:.1f} {GROUND}A{r} {r} 0 0 1 {cx + r:.1f} {GROUND}Z" fill="url(#sunfill)"/>'
    )


def _player(t: Theme) -> str:
    """The theme's sprite at the start of its run: on the street, or in the sky if it flies."""
    if not t.sprite:
        return ""
    rows, scale = SPRITES[t.sprite], _sprite_scale(t)
    colours = t.sprite_colours or (t.accents[1], t.accent)
    y = 38 if t.sprite_flies else GROUND - len(rows) * scale - 1
    paths = []
    for char, colour in (("#", colours[0]), ("+", colours[1])):
        d = bp.sprite_runs(rows, LEFT + 6, y, scale, char=char)
        if d:
            paths.append(f'<path d="{d}" fill="{colour}" shape-rendering="crispEdges"/>')
    cls = "player fly" if t.sprite_flies else "player"
    return f'<g class="{cls}"><g class="bob">{"".join(paths)}</g></g>'


def _month_labels(cal: Calendar, xs: list[float]) -> str:
    labels = []
    last_x = -100.0
    for index, week in enumerate(cal.weeks):
        firsts = [d for d in week if d.date.day == 1]
        if not firsts:
            continue
        x = xs[index]
        if x - last_x < 34:
            continue
        labels.append(bp.text(x, GROUND + 17, firsts[0].date.strftime("%b").upper(), 10,
                              cls="faint", spacing=1))
        last_x = x
    return "".join(labels)


def _week_index(cal: Calendar, day: date) -> int:
    for index, week in enumerate(cal.weeks):
        if week[0].date <= day <= week[-1].date:
            return index
    raise ValueError(day)


def _streak_dimension(cal: Calendar, stats: Stats, xs: list[float], width: float, t: Theme) -> str:
    if stats.longest_streak < 2:
        return ""
    x1 = xs[_week_index(cal, stats.longest_streak_start)]
    x2 = xs[_week_index(cal, stats.longest_streak_end)] + width
    y = GROUND + 30
    label = bp.words(t)["streak"].format(n=stats.longest_streak)
    mid = (x1 + x2) / 2
    half = bp.text_width(label, 10) / 2
    mid = min(max(mid, LEFT + half), RIGHT - half)
    return (
        f'<g class="redline">{bp.dimension_line(x1, x2, y, t.accent, tick=4)}</g>'
        + bp.text(mid, y + 14, label, 10, cls="red", anchor="middle", weight=700)
    )


def _busiest_annotation(cal: Calendar, stats: Stats, xs: list[float], width: float, t: Theme) -> str:
    if stats.busiest_week_index is None:
        return ""
    week = cal.weeks[stats.busiest_week_index]
    floors = sum(1 for d in week if d.count > 0)
    cx = xs[stats.busiest_week_index] + width / 2
    top = GROUND - floors * FLOOR - 4
    elbow_y = 62
    label = (
        f"{bp.words(t)['busiest']} · {short_date(week[0].date)} – {short_date(week[-1].date)}"
        f" · {stats.busiest_week_count:,} contributions"
    )
    label_w = bp.text_width(label, 11)
    if cx > (LEFT + RIGHT) / 2:
        end_x, anchor, text_x = cx - 18, "end", cx - 22
        text_x = max(text_x, LEFT + label_w)
    else:
        end_x, anchor, text_x = cx + 18, "start", cx + 22
        text_x = min(text_x, RIGHT - label_w)
    return (
        f'<g class="redline"><path d="M{cx:.1f} {top - 3}V{elbow_y}H{end_x:.1f}" stroke-width="1"/>'
        f'<circle class="pin" cx="{cx:.1f}" cy="{top - 3}" r="2.5" fill="{t.accent}"/></g>'
        + bp.text(text_x, elbow_y + 4, label, 11, cls="red", anchor=anchor, weight=700)
    )


def _stat_cells(stats: Stats, t: Theme) -> str:
    names = bp.words(t)["stats"]
    cells = [
        (names[0], f"{stats.total:,}", ""),
        (names[1], f"{stats.active_days:,}", ""),
        (names[2], f"{stats.longest_streak}", f" {plural(stats.longest_streak, 'day')}"),
        (names[3], f"{stats.current_streak}", f" {plural(stats.current_streak, 'day')}"),
        (
            names[4],
            f"{stats.busiest_day_count:,}" if stats.busiest_day else "–",
            f" on {short_date(stats.busiest_day)}" if stats.busiest_day else "",
        ),
    ]
    top, height = 262, 54
    width = (RIGHT - LEFT) / len(cells)
    parts = []
    for i, (label, value, unit) in enumerate(cells):
        x = LEFT + i * width
        colour_cls = f"a{i % len(t.accents)}"
        parts.append(f'<rect class="cell" x="{x:.1f}" y="{top}" width="{width:.1f}" height="{height}"/>')
        parts.append(
            f'<rect x="{x + 1:.1f}" y="{top + 1}" width="3" height="{height - 2}" '
            f'fill="{t.accents[i % len(t.accents)]}"/>'
        )
        parts.append(bp.text(x + 14, top + 17, label, 9.5, cls="dim", spacing=1.2))
        unit_span = f'<tspan font-size="11" class="dim">{bp.esc(unit)}</tspan>' if unit else ""
        parts.append(
            f'<text x="{x + 14:.1f}" y="{top + 43}" font-size="22" font-weight="700" class="{colour_cls}">'
            f"{bp.esc(value)}{unit_span}</text>"
        )
    return "".join(parts)


def render(cal: Calendar, stats: Stats, login: str, theme: Theme = bp.DEFAULT) -> str:
    t = theme
    n = max(len(cal.weeks), 1)
    pitch = (RIGHT - LEFT) / n
    width = pitch * 0.72
    xs = [LEFT + i * pitch + (pitch - width) / 2 for i in range(len(cal.weeks))]

    buildings = "".join(_building(i, w, xs[i], width, t) for i, w in enumerate(cal.weeks))
    if t.ground:
        ground = (
            f'<rect x="{LEFT - 10}" y="{GROUND}" width="{RIGHT - LEFT + 20}" height="5" fill="{t.ground}"/>'
            f'<path d="M{LEFT - 10} {GROUND + 8}H{RIGHT + 10}" stroke="{t.ink_faint}" '
            f'stroke-width="0.8" stroke-dasharray="6 4"/>'
        )
    else:
        ground = (
            f'<path d="M{LEFT - 10} {GROUND}H{RIGHT + 10}" stroke="{t.ink}" stroke-width="1.5"/>'
            f'<path d="M{LEFT - 10} {GROUND + 4}H{RIGHT + 10}" stroke="{t.ink_faint}" '
            f'stroke-width="0.8" stroke-dasharray="6 4"/>'
        )
    updated = cal.days[-1].date if cal.days else date.today()
    right_x = WIDTH - (26 if t.offset_shadow else 20)
    footer = (
        bp.text(LEFT - 20, HEIGHT - 16 - (6 if t.offset_shadow else 0),
                f"@{login} · redrawn nightly by GitHub Actions", 10, cls="faint")
        + bp.text(right_x, HEIGHT - 16 - (6 if t.offset_shadow else 0),
                  f"updated {updated.day} {updated.strftime('%b')} {updated.year}", 10,
                  cls="faint", anchor="end")
    )
    body = "".join([
        _sun(t),
        ground,
        buildings,
        _month_labels(cal, xs),
        _streak_dimension(cal, stats, xs, width, t),
        _busiest_annotation(cal, stats, xs, width, t),
        _stat_cells(stats, t),
        _player(t),
        footer,
    ])
    return bp.sheet(
        WIDTH, HEIGHT, body,
        title=f"{login}'s last 12 months on GitHub, drawn as a building elevation",
        desc=(
            f"{stats.total:,} contributions on {stats.active_days} active days. "
            f"Longest streak {stats.longest_streak} days, current streak {stats.current_streak} days. "
            "One building per week, one lit floor per day with contributions."
        ),
        label=bp.words(t)["activity"],
        label_right=bp.words(t)["activity_right"],
        extra_css=_css(t),
        theme=t,
    )


def main(argv: list[str] | None = None, env: dict | None = None) -> None:
    env = os.environ if env is None else env
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("login")
    parser.add_argument("out")
    parser.add_argument("--input", help="render from a saved GraphQL response instead of fetching")
    parser.add_argument("--profile", default=str(root / "profile.json"),
                        help="profile.json to take the design and theme from")
    parser.add_argument("--snake-out", help="where the night design puts the snake (default: beside OUT)")
    args = parser.parse_args(argv)

    profile_path = Path(args.profile)
    profile = json.loads(profile_path.read_text()) if profile_path.exists() else {}

    if args.input:
        response = json.loads(Path(args.input).read_text())
    else:
        token = env.get("GH_TOKEN") or env.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Set GH_TOKEN (or GITHUB_TOKEN) to fetch the contribution calendar.")
        response = fetch(args.login, token)

    cal = parse_calendar(response)
    stats = compute_stats(cal)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if profile.get("design") != "night":
        out.write_text(render(cal, stats, args.login, bp.get_theme(profile.get("theme"))))
        return

    import city
    import night
    import snake

    p = night.get_palette(profile.get("theme"))
    out.write_text(city.render(cal, stats, args.login, p=p))
    snake_out = Path(args.snake_out) if args.snake_out else out.with_name("snake.svg")
    snake_out.write_text(snake.render(cal, stats, args.login, p=p))


if __name__ == "__main__":
    main()
