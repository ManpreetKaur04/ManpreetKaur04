"""The last 12 months of contributions as a 3D city: one building per day.

Weeks run left to right into the distance, weekdays run front to back, and a
building's height grows with that day's contributions. Quiet days are flat
tiles. Colour drifts from cyan through violet to pink across the year. Someone
sits on the roof of the busiest day while another figure jogs along the street.
"""

from __future__ import annotations

import math
from datetime import date

import activity
import night
from night import NEON, Palette, mix

W, H = 880, 440
OX, OY = 120, 118            # screen position of the first week's first weekday
EX = (10.4, 4.3)             # one week further along, on screen
EY = (-8.0, 6.2)             # one weekday further forward, on screen
FOOT = 0.78                  # a building's footprint, as a share of its plot
MAX_HEIGHT = 70


def building_height(count: int, busiest: int) -> float:
    if count <= 0 or busiest <= 0:
        return 0
    return 5 + (MAX_HEIGHT - 5) * math.sqrt(min(count, busiest) / busiest)


def draw_order(cells: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """(week, weekday) plots sorted so that nearer buildings are drawn over farther ones."""
    return sorted(cells, key=lambda c: (c[0] + c[1], c[1]))


def _point(x: float, y: float, z: float = 0) -> tuple[float, float]:
    return OX + x * EX[0] + y * EY[0], OY + x * EX[1] + y * EY[1] - z


def _poly(points, fill: str) -> str:
    return '<polygon points="{}" fill="{}"/>'.format(
        " ".join(f"{px:.1f},{py:.1f}" for px, py in points), fill)


def _year_colour(week: int, weeks: int, p: Palette) -> str:
    t = week / max(weeks - 1, 1)
    return mix(p.second, p.third, t * 2) if t < 0.5 else mix(p.third, p.accent, (t - 0.5) * 2)


def _building(w: int, d: int, count: int, level: int, busiest: int, weeks: int, p: Palette) -> str:
    x0, y0, x1, y1 = w, d, w + FOOT, d + FOOT
    h = building_height(count, busiest)
    if h == 0:
        return f'<g class="day quiet">{_poly([_point(x0, y0), _point(x1, y0), _point(x1, y1), _point(x0, y1)], p.tile)}</g>'
    top = mix(p.bg_bottom, _year_colour(w, weeks, p), (0.55, 0.7, 0.85, 1.0)[max(level, 1) - 1])
    return (
        '<g class="day busy">'
        + _poly([_point(x1, y0, h), _point(x1, y1, h), _point(x1, y1), _point(x1, y0)], mix(top, "#000000", 0.32))
        + _poly([_point(x0, y1, h), _point(x1, y1, h), _point(x1, y1), _point(x0, y1)], mix(top, "#000000", 0.5))
        + _poly([_point(x0, y0, h), _point(x1, y0, h), _point(x1, y1, h), _point(x0, y1, h)], top)
        + "</g>"
    )


def _stars(p: Palette, count: int = 40) -> str:
    seed, out = 90_210, []
    for i in range(count):
        seed = seed * 48271 % 2147483647
        x = 660 + seed % 210 if i % 2 else 20 + seed % 300
        seed = seed * 48271 % 2147483647
        y = 50 + seed % 330 if i % 2 else 230 + seed % 140
        cls = ' class="twinkle"' if i % 5 == 0 else ""
        out.append(f'<circle{cls} cx="{x}" cy="{y}" r="{0.6 + (seed % 9) / 10:.1f}" fill="{p.ink}" fill-opacity=".4" '
                   f'style="animation-delay:{(seed % 30) / 10}s"/>')
    return "".join(out)


def _stat_rows(stats: activity.Stats, p: Palette) -> str:
    rows = [
        ("CONTRIBUTIONS", f"{stats.total:,}", p.second),
        ("ACTIVE DAYS", str(stats.active_days), p.third),
        ("LONGEST STREAK", f"{stats.longest_streak} days", p.accent),
        ("CURRENT STREAK", f"{stats.current_streak} {activity.plural(stats.current_streak, 'day')}", p.ok),
    ]
    if stats.busiest_day:
        rows.append((f"BUSIEST · {activity.short_date(stats.busiest_day)}", f"{stats.busiest_day_count:,}", p.ink))
    out = []
    for i, (label, value, colour) in enumerate(rows):
        y = 84 + i * 62
        out.append(night.text(704, y, label, 10.5, fill=p.dim, sans=False, spacing=1.2))
        out.append(night.text(704, y + 31, value, 28, fill=colour, bold=True))
    return "".join(out)


def render(cal: activity.Calendar, stats: activity.Stats, login: str, *, today: date | None = None,
           p: Palette = NEON) -> str:
    today = today or date.today()
    crew = night.Crew(p)
    weeks = len(cal.weeks)
    busiest = max((d.count for d in cal.days), default=0)
    plots = {}
    for w, week in enumerate(cal.weeks):
        for day in week:
            plots[(w, (day.date.weekday() + 1) % 7)] = day
    buildings = "".join(
        _building(w, d, plots[(w, d)].count, plots[(w, d)].level, busiest, weeks, p)
        for w, d in draw_order(list(plots))
    )
    peak = ""
    if stats.busiest_day and busiest:
        w, d = next(cell for cell, day in plots.items() if day.date == stats.busiest_day)
        rx, ry = _point(w + FOOT / 2, d + FOOT, MAX_HEIGHT)
        peak = (f'<circle class="peak" cx="{rx:.1f}" cy="{ry - 30:.1f}" r="4" fill="{p.accent}"/>'
                + crew.add("sit", rx - 3, ry, scale=0.55))
    floor = H - 44
    footer = (f"one building per day · taller = more contributions · "
              f"updated {today.day} {today.strftime('%b %Y')}")
    body = (
        _stars(p)
        + buildings + peak
        + _stat_rows(stats, p)
        + f'<line x1="24" y1="{floor + 0.5}" x2="330" y2="{floor + 0.5}" stroke="{p.border}" stroke-dasharray="2 5"/>'
        + crew.add("run", 40, floor, scale=0.78, pace=250, delay=1)
        + night.text(24, H - 18, footer, 11, fill=p.faint, sans=False)
    )
    css = crew.css() + (
        ".twinkle{animation:twinkle 3s ease-in-out infinite}@keyframes twinkle{50%{opacity:.15}}"
        ".peak{animation:peak 1.6s ease-in-out infinite}@keyframes peak{50%{opacity:.3}}"
    )
    when = (f" The busiest day was {activity.short_date(stats.busiest_day)} with {stats.busiest_day_count} contributions."
            if stats.busiest_day else "")
    return night.card(
        W, H, body, p=p, css=css, label="~/city", label_right="",
        title=f"{login}'s last 12 months on GitHub as a 3D city",
        desc=f"{login}'s last 12 months of contributions as a city, one building per day, taller on busier days. "
             f"{stats.total:,} contributions on {stats.active_days} days; longest streak {stats.longest_streak} days.{when} "
             "Updated daily.",
        glows=((p.third, 420, -20, 380, 120), (p.accent, 760, H + 10, 260, 100)),
    )
