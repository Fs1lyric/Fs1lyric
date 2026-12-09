"""Render the profile stats card.

GitHub's own contribution graph counts private work; the shared
github-readme-stats instances cannot, because their token cannot see private
repositories. This queries the API with a token that can, so the card and the
green graph agree.
"""

import json
import os
import sys
import urllib.request
from html import escape

API = "https://api.github.com/graphql"

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      contributionCalendar { totalContributions }
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoriesWithContributedCommits
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes { stargazerCount }
    }
  }
}
"""


def fetch(login, token):
    request = urllib.request.Request(
        API,
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "profile-stats-card"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if "errors" in payload:
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    return payload["data"]["user"]


def rows(user):
    contributions = user["contributionsCollection"]
    stars = sum(repo["stargazerCount"] for repo in user["repositories"]["nodes"])
    return [
        ("Total Stars Earned", stars),
        ("Total Contributions (last year)",
         contributions["contributionCalendar"]["totalContributions"]),
        # restrictedContributionsCount covers every private contribution type,
        # not commits alone, so the two are reported separately.
        ("Public commits", contributions["totalCommitContributions"]),
        ("Private contributions", contributions["restrictedContributionsCount"]),
        ("Total PRs", user["pullRequests"]["totalCount"]),
        ("Total Issues", user["issues"]["totalCount"]),
        ("Repositories", user["repositories"]["totalCount"]),
    ]


# nightowl, to match the card this replaces
BACKGROUND, BORDER = "#011627", "#1b2b3a"
TITLE, LABEL, VALUE = "#7e57c2", "#c5e4fd", "#7fdbca"

WIDTH, TOP, STEP = 480, 78, 30


def render(user, data):
    height = TOP + STEP * len(data) + 8
    name = escape(user["name"] or user["login"])
    lines = [
        f'<svg width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}"'
        ' xmlns="http://www.w3.org/2000/svg" role="img"'
        f' aria-label="{name} GitHub statistics">',
        f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="6"'
        f' fill="{BACKGROUND}" stroke="{BORDER}"/>',
        '<g font-family="ui-monospace,SFMono-Regular,Consolas,monospace">',
        f'<text x="26" y="42" font-size="17" font-weight="600" fill="{TITLE}">'
        f"{name}&#39;s GitHub Stats</text>",
    ]
    for index, (label, value) in enumerate(data):
        y = TOP + STEP * index
        lines.append(f'<text x="26" y="{y}" font-size="13" fill="{LABEL}">{escape(label)}:</text>')
        lines.append(f'<text x="{WIDTH - 26}" y="{y}" font-size="13" font-weight="600"'
                     f' text-anchor="end" fill="{VALUE}">{value:,}</text>')
    lines += ["</g>", "</svg>"]
    return "\n".join(lines) + "\n"


def main():
    token = os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set STATS_TOKEN to a token that can read your private repositories.")
    login = os.environ.get("STATS_LOGIN") or "Fs1lyric"
    destination = sys.argv[1] if len(sys.argv) > 1 else "dist/stats.svg"
    user = fetch(login, token)
    data = rows(user)
    os.makedirs(os.path.dirname(destination) or ".", exist_ok=True)
    with open(destination, "w") as handle:
        handle.write(render(user, data))
    for label, value in data:
        print(f"{label:34} {value:,}")
    print(f"\nwrote {destination}")


if __name__ == "__main__":
    main()
