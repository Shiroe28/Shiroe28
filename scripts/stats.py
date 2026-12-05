"""Writes assets/stats.svg from the GitHub GraphQL API.

Runs in .github/workflows/stats.yml. Needs GITHUB_TOKEN and GH_USER in the env.
"""
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USER = os.environ.get("GH_USER", "Shiroe28")
YEAR = dt.date.today().year

QUERY = """
query($login: String!, $from: DateTime!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
    }
    pullRequests { totalCount }
    year: contributionsCollection(from: $from) {
      totalCommitContributions
      restrictedContributionsCount
    }
    lastYear: contributionsCollection {
      contributionCalendar { totalContributions }
    }
  }
}
"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {
        "login": USER, "from": f"{YEAR}-01-01T00:00:00Z"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
        "User-Agent": "profile-stats"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def render(u):
    rows = [
        ("flame", "Contributions (last year)", u["lastYear"]["contributionCalendar"]["totalContributions"]),
        ("git-commit", f"Commits ({YEAR})", u["year"]["totalCommitContributions"] + u["year"]["restrictedContributionsCount"]),
        ("git-pull-request", "Pull requests", u["pullRequests"]["totalCount"]),
        ("repo", "Public repos", u["repositories"]["totalCount"]),
    ]
    icons = json.loads((ROOT / "icons.json").read_text())
    text, icon = "#e59b4f", "#f2c14e"
    lh, top = 30, 30
    h = top + lh * len(rows) - 6
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="{h}" viewBox="0 0 400 {h}" role="img" aria-label="GitHub stats for {USER}">',
           "<style>text{font:600 15px 'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif}"
           ".v{font-weight:700}.r{opacity:0;animation:in .5s ease forwards}"
           "@keyframes in{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}</style>"]
    for i, (ic, label, value) in enumerate(rows):
        y = top + i * lh
        out.append(
            f'<g class="r" style="animation-delay:{i * 0.12:.2f}s">'
            f'<svg x="20" y="{y - 13}" width="16" height="16" viewBox="0 0 16 16" fill="{icon}">{icons[ic]}</svg>'
            f'<text x="46" y="{y}" fill="{text}">{label}:</text>'
            f'<text class="v" x="380" y="{y}" fill="{text}" text-anchor="end">{value:,}</text></g>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    out = ROOT.parent / "assets" / "stats.svg"
    out.write_text(render(fetch()), encoding="utf-8")
    print(out.read_text()[:0] or f"wrote {out}")
