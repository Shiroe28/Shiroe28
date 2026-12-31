"""Writes assets/stats-<hash>.svg from the GitHub GraphQL API.

Runs in .github/workflows/stats.yml. Needs STATS_TOKEN (or GITHUB_TOKEN) and GH_USER in the env.
"""
import datetime as dt
import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USER = os.environ.get("GH_USER", "Shiroe28")
# Philippine time, so the card rolls over at local midnight instead of 8 am.
YEAR = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).year
# STATS_TOKEN (a personal token) also counts private repos; GITHUB_TOKEN only sees public ones.
TOKEN = os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN")

QUERY = """
query($login: String!, $from: DateTime!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER) { totalCount }
    pullRequests { totalCount }
    mergedPullRequests: pullRequests(states: MERGED) { totalCount }
    issues { totalCount }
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
        "Authorization": f"bearer {TOKEN}",
        "User-Agent": "profile-stats"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def count_up(x, y, value, attrs, begin, dur=1.4, frames=28):
    """Number that counts up from 0 on load. The final value is the element's
    resting state, so it still shows if a viewer doesn't run SVG animations."""
    step = dur / frames
    out = []
    shown = None
    for k in range(frames):
        p = k / frames
        v = round(value * (1 - (1 - p) ** 3))  # ease-out cubic
        if v == shown:
            continue
        shown = v
        out.append(f'<text x="{x}" y="{y}" {attrs} opacity="0">{v:,}'
                   f'<set attributeName="opacity" to="1" begin="{begin + k * step:.3f}s" dur="{step * 1.02:.3f}s"/></text>')
    # dur extends while later frames would still be showing; recompute with real end
    out.append(f'<text x="{x}" y="{y}" {attrs}>{value:,}'
               f'<set attributeName="opacity" to="0" begin="0.05s" dur="{begin + dur - 0.05:.3f}s"/></text>')
    return "".join(out)


def render(u):
    rows = [
        ("git-commit", f"Commits ({YEAR})", u["year"]["totalCommitContributions"] + u["year"]["restrictedContributionsCount"]),
        ("flame", "Contributions (last year)", u["lastYear"]["contributionCalendar"]["totalContributions"]),
        ("git-pull-request", "Pull requests", u["pullRequests"]["totalCount"]),
        ("git-merge", "Pull requests merged", u["mergedPullRequests"]["totalCount"]),
        ("issue-opened", "Issues", u["issues"]["totalCount"]),
        ("repo", "Repositories", u["repositories"]["totalCount"]),
    ]
    icons = json.loads((ROOT / "icons.json").read_text())
    text, icon, track = "#e59b4f", "#f2c14e", "#e59b4f"
    # Same aspect ratio as assets/lofi-dino.webp so both halves line up.
    W, H = 400, 281
    lh = 40
    top = (H - lh * (len(rows) - 1)) / 2 - 4
    biggest = max(r[2] for r in rows) or 1
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats for {USER}">',
           "<style>text{font:600 15px 'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif}</style>"]
    for i, (ic, label, value) in enumerate(rows):
        y = top + i * lh
        begin = 0.3 + i * 0.15
        bar = max(4, 340 * value / biggest)
        out.append(
            f'<svg x="24" y="{y - 13}" width="16" height="16" viewBox="0 0 16 16" fill="{icon}">{icons[ic]}</svg>'
            f'<text x="50" y="{y}" fill="{text}">{label}</text>'
            + count_up(376, y, value, f'fill="{text}" text-anchor="end" font-weight="700"', begin) +
            f'<rect x="24" y="{y + 10}" width="352" height="3" rx="1.5" fill="{track}" opacity=".15"/>'
            f'<rect x="24" y="{y + 10}" width="{bar + 12:.1f}" height="3" rx="1.5" fill="{icon}">'
            f'<animate attributeName="width" from="0" to="{bar + 12:.1f}" begin="{begin}s" dur="1.4s" '
            f'calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .3 1"/></rect>')
    out.append("</svg>")
    return "\n".join(out)


def publish(svg: str) -> Path:
    """Save the card as assets/stats-<hash>.svg and point the README at it.
    GitHub's image cache ignores ?v=, so only a new file name shows up right away."""
    name = f"stats-{hashlib.sha1(svg.encode()).hexdigest()[:8]}.svg"
    assets = ROOT.parent / "assets"
    for old in assets.glob("stats*.svg"):
        old.unlink()
    (assets / name).write_text(svg, encoding="utf-8", newline="\n")
    readme = ROOT.parent / "README.md"
    url = f"https://raw.githubusercontent.com/{USER}/{USER}/main/assets/{name}"
    text, n = re.subn(r'src="[^"]*assets/stats[^"]*"', f'src="{url}"', readme.read_text(encoding="utf-8"))
    if n != 1:
        raise SystemExit(f"expected one stats image in README.md, found {n}")
    readme.write_text(text, encoding="utf-8", newline="\n")
    return assets / name


if __name__ == "__main__":
    print(f"wrote {publish(render(fetch()))}")
