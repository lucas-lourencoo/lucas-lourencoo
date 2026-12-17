"""Generate the activity assets from the GitHub GraphQL API.

Usage: GH_TOKEN=... GH_USER=... python profile/gen_stats.py

The workflow's default GITHUB_TOKEN is enough. Contribution counts include the
private activity the profile already shows as a number. Languages cover public,
non-fork repositories only. Any API error aborts before a file is written, so
the last good version stays in place.
"""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone

from theme import GUTTER, mix, motion, panel, save, text

LANGUAGE_LIMIT = 5
LANGUAGE_PIGMENTS = ("slate", "sage", "plum", "teal", "clay")

PROFILE_QUERY = """query($login: String!) {
  user(login: $login) {
    createdAt
    publicRepositories: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}"""

YEAR_QUERY = """query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { totalContributions }
    }
  }
}"""

LANGUAGES_QUERY = """query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes { languages(first: 20) { edges { size node { name } } } }
    }
  }
}"""

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def query(token, document, **variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": document, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def collect(token, login):
    profile = query(token, PROFILE_QUERY, login=login)
    calendar = profile["contributionsCollection"]["contributionCalendar"]
    since = int(profile["createdAt"][:4])

    total = 0
    for year in range(since, datetime.now(timezone.utc).year + 1):
        result = query(token, YEAR_QUERY, login=login,
                       **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"})
        total += result["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    # Average the share per repository, so one large codebase does not dominate.
    shares, counted, cursor = {}, 0, None
    while True:
        page = query(token, LANGUAGES_QUERY, login=login, cursor=cursor)["repositories"]
        for repository in page["nodes"]:
            edges = repository["languages"]["edges"]
            if not edges:
                continue
            counted += 1
            size = sum(edge["size"] for edge in edges)
            for edge in edges:
                name = edge["node"]["name"]
                shares[name] = shares.get(name, 0) + edge["size"] / size
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    ranked = sorted(shares.items(), key=lambda item: -item[1])[:LANGUAGE_LIMIT]
    return {
        "since": since,
        "total": total,
        "last_year": calendar["totalContributions"],
        "public_repositories": profile["publicRepositories"]["totalCount"],
        "weeks": calendar["weeks"],
        "languages": [(name, share / counted) for name, share in ranked],
    }


def longest_streak(days):
    best = current = 0
    for day in days:
        current = current + 1 if day["contributionCount"] else 0
        best = max(best, current)
    return best


def totals_card(data):
    width, height = 412, 232
    days = [day for week in data["weeks"] for day in week["contributionDays"]]
    rows = [
        ("Contributions, last 12 months", f'{data["last_year"]:,}'),
        (f'Contributions since {data["since"]}', f'{data["total"]:,}'),
        ("Active days, last 12 months", f'{sum(1 for day in days if day["contributionCount"]):,}'),
        ("Longest streak, last 12 months", f"{longest_streak(days)} days"),
        ("Public repositories", f'{data["public_repositories"]:,}'),
    ]

    def draw(t):
        body = [panel(width, height, t), text(24, 40, "Totals", 16, t["text"], weight=600)]
        for i, (label, value) in enumerate(rows):
            y = 76 + i * 32
            body.append(text(24, y, label, 15, t["muted"]))
            body.append(text(width - 24, y, value, 15, t["text"], weight=600, anchor="end"))
        return "\n".join(body)

    title = "Totals. " + ". ".join(f"{label}: {value}" for label, value in rows)
    save("stats-totals", width, height + GUTTER, title, draw)


def languages_card(data):
    width, height = 412, 232
    bar_x, bar_width = 136, 188
    top_share = data["languages"][0][1]

    def draw(t):
        body = [
            panel(width, height, t),
            text(24, 40, "Languages", 16, t["text"], weight=600),
            text(width - 24, 40, "average per public repo", 14, t["muted"], anchor="end"),
        ]
        for i, (name, share) in enumerate(data["languages"]):
            y = 76 + i * 32
            body.append(text(24, y, name, 15, t["muted"]))
            body.append(f'<rect x="{bar_x}" y="{y - 8}" width="{bar_width}" height="6" rx="3" fill="{t["track"]}"/>')
            body.append(f'<rect x="{bar_x}" y="{y - 8}" width="{max(6, bar_width * share / top_share):.1f}" '
                        f'height="6" rx="3" fill="{t[LANGUAGE_PIGMENTS[i]][0]}"/>')
            body.append(text(width - 24, y, f"{share:.1%}", 15, t["text"], weight=600, anchor="end"))
        return "\n".join(body)

    title = "Languages in public repositories. " + ", ".join(f"{n} {s:.1%}" for n, s in data["languages"])
    save("stats-languages", width, height + GUTTER, title, draw)


def heatmap(data):
    weeks = data["weeks"][-52:]  # 52 columns align with the cards below
    cell, pitch = 12, 15
    left, top = 24, 84
    width, height = 828, 208

    def draw(t):
        shades = [t["track"], *(mix(t["track"], t["sage"][0], amount) for amount in (.35, .58, .8, 1))]
        # A slow breeze crosses the year from left to right.
        delays = "".join(f".w{i}{{animation-delay:{i * .045:.3f}s}}" for i in range(len(weeks)))
        body = [
            motion(".w{animation:breeze 8s ease-in-out infinite}" + delays,
                   "@keyframes breeze{0%,14%,100%{opacity:1;transform:none}7%{opacity:.55;transform:translateY(-3px)}}"),
            panel(width, height, t),
            text(24, 40, f'{data["last_year"]:,} contributions in the last 12 months', 16, t["text"], weight=600),
        ]
        month, label_x = None, -100
        for index, week in enumerate(weeks):
            x = left + index * pitch
            first = date.fromisoformat(week["contributionDays"][0]["date"])
            if first.month != month:
                # Skip a label that would collide with the previous one or the edge.
                if x - label_x >= 2 * pitch and index < len(weeks) - 2:
                    body.append(text(x, top - 12, first.strftime("%b"), 14, t["muted"]))
                    label_x = x
                month = first.month
            body.append(f'<g class="w w{index}">')
            for day in week["contributionDays"]:
                shade = shades[LEVELS.index(day["contributionLevel"])]
                body.append(f'<rect x="{x}" y="{top + day["weekday"] * pitch}" width="{cell}" height="{cell}" '
                            f'rx="2.5" fill="{shade}"/>')
            body.append("</g>")
        return "\n".join(body)

    save("stats-heatmap", width, height + GUTTER,
         f'{data["last_year"]:,} contributions in the last 12 months', draw)


if __name__ == "__main__":
    token, login = os.environ.get("GH_TOKEN"), os.environ.get("GH_USER")
    if not token or not login:
        sys.exit("GH_TOKEN and GH_USER are required")
    stats = collect(token, login)
    totals_card(stats)
    languages_card(stats)
    heatmap(stats)
    print({key: value for key, value in stats.items() if key != "weeks"})
