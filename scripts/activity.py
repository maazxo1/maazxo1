"""Draws the last year of GitHub activity. Run daily by .github/workflows, using GitHub's own API."""

import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

from lettering import Lettering

HERE = Path(__file__).parent
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(user, token):
    body = json.dumps({"query": QUERY, "variables": {"u": user}}).encode()
    headers = {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile"}
    request = urllib.request.Request("https://api.github.com/graphql", body, headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def longest_streak(days):
    best = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        best = max(best, run)
    return best


def draw(calendar):
    t = Lettering(HERE / "fonts/Urbanist.ttf")
    ink, dim = "#f3f5ff", "#a3acca"
    days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    weeks = [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"])) for w in calendar["weeks"]]
    streak = longest_streak(days)
    facts = [
        (calendar["totalContributions"], "contributions this year"),
        (sum(1 for d in days if d["contributionCount"]), "days with new work"),
        (streak, "day longest streak"),
    ]
    out = []
    for i, (number, label) in enumerate(facts):
        y = 84 + i * 84
        figure = f"{number:,}"
        out.append(t.text(figure, 44, y, 56, 800, "url(#g)" if i == 0 else ink, track=-1))
        out.append(t.text(label, 44 + t.width(figure, 56, 800, -1) + 16, y - 2, 23, 500, dim))
    left, right, base, top = 480, 1156, 246, 44
    step = (right - left) / len(weeks)
    peak = max(max(n for _, n in weeks), 1)
    month, last = None, 0
    for i, (day, n) in enumerate(weeks):
        x = left + i * step
        height = max((base - top) * (n / peak) ** 0.6, 4) if n else 4
        fill = "url(#v)" if n else "#1b2342"
        out.append(f'<rect x="{x:.1f}" y="{base - height:.1f}" width="{step - 3.5:.1f}" height="{height:.1f}" rx="3" fill="{fill}"/>')
        name = date.fromisoformat(day).strftime("%b")
        if name != month and x - last > 48 and x < right - 36:
            out.append(t.text(name, x, base + 30, 18, 500, dim))
            last = x
        month = name
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 304" width="1200" height="304" role="img">'
        f"<title>{calendar['totalContributions']} contributions in the last year</title><defs>"
        '<linearGradient id="g" x1="0" x2="1"><stop stop-color="#818cf8"/><stop offset="1" stop-color="#c084fc"/></linearGradient>'
        f'<linearGradient id="v" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{top}" y2="{base}">'
        '<stop stop-color="#c084fc"/><stop offset="1" stop-color="#5b63d8"/></linearGradient></defs>'
        '<rect x="1" y="1" width="1198" height="302" rx="23" fill="#0b1022" stroke="#222b4d" stroke-width="2"/>' + "".join(out) + "</svg>\n"
    )


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(draw(fetch(os.environ["PROFILE_USER"], os.environ["GITHUB_TOKEN"])), encoding="utf-8", newline="\n")
