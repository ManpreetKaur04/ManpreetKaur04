"""Shared test helpers: path setup and a fake GitHub contribution calendar."""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

SVG_NS = "{http://www.w3.org/2000/svg}"


def level_for(count: int) -> str:
    if count == 0:
        return "NONE"
    if count <= 2:
        return "FIRST_QUARTILE"
    if count <= 5:
        return "SECOND_QUARTILE"
    if count <= 9:
        return "THIRD_QUARTILE"
    return "FOURTH_QUARTILE"


def calendar_response(end: date, counts: list[int], total: int | None = None) -> dict:
    """Build a GraphQL-shaped response whose last day is `end`.

    Weeks start on Sunday, as GitHub's do, so the first week may be partial.
    """
    start = end - timedelta(days=len(counts) - 1)
    weeks: list[dict] = []
    for offset, count in enumerate(counts):
        day = start + timedelta(days=offset)
        # Python: Monday=0 .. Sunday=6. A week begins on Sunday.
        if not weeks or day.weekday() == 6:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append(
            {
                "date": day.isoformat(),
                "contributionCount": count,
                "contributionLevel": level_for(count),
            }
        )
    return {
        "data": {
            "user": {
                "contributionsCollection": {
                    "contributionCalendar": {
                        "totalContributions": sum(counts) if total is None else total,
                        "weeks": weeks,
                    }
                }
            }
        }
    }


def parse_svg(text: str) -> ET.Element:
    """Parse SVG text, failing the test with a useful message if it is not XML."""
    return ET.fromstring(text)
