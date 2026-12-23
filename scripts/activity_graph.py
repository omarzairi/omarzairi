"""Draw the last 31 days of GitHub contributions as an SVG card (standard library only).

    GITHUB_TOKEN=... python scripts/activity_graph.py omarzairi activity.svg
"""

import json
import os
import sys
import urllib.request
from datetime import date

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }"""
DAYS = 31
WIDTH, HEIGHT = 495, 195                      # same size as the streak card
LEFT, RIGHT, TOP, BOTTOM = 42, 475, 58, 160   # plot area


def fetch_days(login: str, token: str) -> list[tuple[str, int]]:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "activity-graph"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = sorted((d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"])
    return days[-DAYS:]


def render(days: list[tuple[str, int]]) -> str:
    busiest = max(count for _, count in days)
    # 4 grid steps of a round size (1, 2, 5, 10, 20, 50...) that cover the busiest day
    step = next(m * 10 ** e for e in range(9) for m in (1, 2, 5) if 4 * m * 10 ** e >= busiest)
    top = 4 * step

    def x(i: int) -> float:
        return LEFT + i * (RIGHT - LEFT) / max(1, len(days) - 1)

    def y(count: float) -> float:
        return BOTTOM - count / top * (BOTTOM - TOP)

    points = " ".join(f"{x(i):.1f},{y(count):.1f}" for i, (_, count) in enumerate(days))
    grid = "".join(
        f'<line x1="{LEFT}" y1="{y(v):.1f}" x2="{RIGHT}" y2="{y(v):.1f}" stroke="#2f3549"/>'
        f'<text x="{LEFT - 8}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>' for v in range(0, top + 1, step))
    labels = "".join(
        f'<text x="{x(i):.1f}" y="{BOTTOM + 19}" text-anchor="middle">'
        f'{date.fromisoformat(day):%b} {date.fromisoformat(day).day}</text>'
        for i, (day, _) in enumerate(days) if i % 6 == 0)
    dots = "".join(f'<circle cx="{x(i):.1f}" cy="{y(count):.1f}" r="2.5"/>' for i, (_, count) in enumerate(days))
    total = sum(count for _, count in days)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" font-family="'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif">
<title>{total} contributions in the last {len(days)} days</title>
<rect width="{WIDTH}" height="{HEIGHT}" rx="4.5" fill="#1a1b27"/>
<text x="25" y="33" font-size="17" font-weight="600" fill="#70a5fd">Contribution activity</text>
<text x="{RIGHT}" y="33" font-size="12" fill="#38bdae" text-anchor="end">{total} in the last {len(days)} days</text>
<g font-size="10" fill="#38bdae">{grid}{labels}</g>
<polygon points="{LEFT},{BOTTOM} {points} {RIGHT},{BOTTOM}" fill="#bf91f3" fill-opacity="0.18"/>
<polyline points="{points}" fill="none" stroke="#bf91f3" stroke-width="2" stroke-linejoin="round"/>
<g fill="#70a5fd">{dots}</g>
</svg>
"""


if __name__ == "__main__":
    login, out = sys.argv[1:3]
    with open(out, "w", encoding="utf-8", newline="\n") as file:
        file.write(render(fetch_days(login, os.environ["GITHUB_TOKEN"])))
    print(f"Wrote {out}")
