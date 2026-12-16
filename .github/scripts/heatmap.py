"""Draw GitHub's contribution heatmap as SVG (dark + light), using GitHub's own data and colours.

Usage: GITHUB_TOKEN=... python heatmap.py <username> <out_dir>
"""
import datetime as dt
import json
import os
import sys
import urllib.request

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}"""

# GitHub's own palettes, NONE -> FOURTH_QUARTILE
THEMES = {
    "dark": {"bg": "#0d1117", "text": "#7d8590", "title": "#e6edf3", "cells": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]},
    "light": {"bg": "#ffffff", "text": "#656d76", "title": "#1f2328", "cells": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]},
}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
CELL, GAP = 10, 3
PITCH = CELL + GAP
LEFT, TOP = 34, 52
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in body:
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(cal, t):
    weeks = cal["weeks"]
    width = LEFT + len(weeks) * PITCH + 10
    height = TOP + 7 * PITCH + 34
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="100%" height="100%" rx="6" fill="{t["bg"]}"/>',
        f'<g font-family="{FONT}">',
        f'<text x="{LEFT}" y="22" font-size="14" font-weight="600" fill="{t["title"]}">'
        f'{cal["totalContributions"]:,} contributions in the last year</text>',
    ]
    last_month = None
    for w, week in enumerate(weeks):
        x = LEFT + w * PITCH
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        # label a month on the first week that starts in it, like GitHub (skip a cramped first column)
        if first.month != last_month and first.day <= 7 and w < len(weeks) - 2:
            out.append(f'<text x="{x}" y="{TOP - 8}" font-size="10" fill="{t["text"]}">{first.strftime("%b")}</text>')
        last_month = first.month
        for d in week["contributionDays"]:
            y = TOP + d["weekday"] * PITCH
            out.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
                f'fill="{t["cells"][LEVEL[d["contributionLevel"]]]}"/>'
            )
    for i, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="2" y="{TOP + i * PITCH + 9}" font-size="10" fill="{t["text"]}">{name}</text>')
    ly = TOP + 7 * PITCH + 14
    lx = width - 10 - 5 * PITCH - 34
    out.append(f'<text x="{lx - 30}" y="{ly + 9}" font-size="10" fill="{t["text"]}">Less</text>')
    for i, c in enumerate(t["cells"]):
        out.append(f'<rect x="{lx + i * PITCH}" y="{ly}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>')
    out.append(f'<text x="{lx + 5 * PITCH + 4}" y="{ly + 9}" font-size="10" fill="{t["text"]}">More</text>')
    out.append("</g></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    login, out_dir = sys.argv[1], sys.argv[2]
    cal = fetch(login, os.environ["GITHUB_TOKEN"])
    assert cal["weeks"], "no contribution data returned"
    os.makedirs(out_dir, exist_ok=True)
    for name, theme in THEMES.items():
        path = os.path.join(out_dir, f"heatmap-{name}.svg")
        with open(path, "w") as f:
            f.write(render(cal, theme))
        print("wrote", path)
