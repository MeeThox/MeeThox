"""Erzeugt header.svg, stats.svg, activity.svg und languages.svg fuer das Profil."""
import datetime as dt
import json
import os
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

USERNAME = "MeeThox"
OUTPUT_DIR = "profile"

W = 840
BG, PANEL, BORDER = "#16161e", "#1f2030", "#2c2e43"
TEXT, MUTED = "#d5daf5", "#8289b0"
PURPLE, BLUE, CYAN = "#bb9af7", "#7aa2f7", "#7dcfff"
LEVELS = ["#25273a", "#3d3466", "#5e4b9c", "#8b6fd1", "#c3a6ff"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LANG_COLORS = {
    "Kotlin": "#A97BFF", "Python": "#4B8BBE", "JavaScript": "#F1E05A",
    "HTML": "#E34C26", "CSS": "#8A63D2", "TypeScript": "#3178C6",
    "Java": "#D18A2C", "Shell": "#89E051", "C": "#9A9A9A",
    "C++": "#F34B7D", "PHP": "#777BB4", "C#": "#3FA34D", "Go": "#00ADD8", "Rust": "#DEA584",
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""
LEVEL_INDEX = {
    "NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4,
}


def request(url, payload=None):
    headers = {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "MeeThox-GitHub-Profile",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def fetch():
    result = request("https://api.github.com/graphql",
                     {"query": QUERY, "variables": {"login": USERNAME}})
    if result.get("errors") or not result.get("data", {}).get("user"):
        raise RuntimeError(f"GitHub GraphQL API error: {result.get('errors', 'no user data')}")
    collection = result["data"]["user"]["contributionsCollection"]

    repos, page = [], 1
    while True:
        batch = request(f"https://api.github.com/users/{USERNAME}/repos"
                        f"?type=owner&per_page=100&page={page}")
        repos.extend(r for r in batch if not r.get("fork") and not r.get("private"))
        if len(batch) < 100:
            break
        page += 1

    languages = Counter()
    for repo in repos:
        if repo.get("size", 0) > 0:
            languages.update(request(repo["languages_url"]))
    return collection, repos, languages


def text(x, y, value, size=13, fill=TEXT, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(str(value))}</text>')


def rect(x, y, w, h, fill, rx=10, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'


def svg(height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}" role="img" aria-label="{escape(label)}" '
            f'font-family="Segoe UI,Helvetica,Arial,sans-serif">\n'
            f'<defs><linearGradient id="accent" x1="0" x2="1" y1="0" y2="0">'
            f'<stop offset="0" stop-color="{PURPLE}"/><stop offset=".55" stop-color="{BLUE}"/>'
            f'<stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>\n'
            f'{rect(0.5, 0.5, W - 1, height - 1, BG, 16, f"stroke=\"{BORDER}\"")}\n'
            f'{body}\n</svg>\n')


def header():
    body = (
        f'<defs><radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="700" cy="40" r="240">'
        f'<stop offset="0" stop-color="{PURPLE}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient></defs>'
        + rect(1, 1, W - 2, 222, "url(#glow)", 15)
    )
    mono = 'font-family="Consolas,Menlo,monospace"'
    body += text(40, 56, "$ whoami", 14, MUTED, extra=mono)
    body += text(38, 112, "MeeThox", 52, "url(#accent)", 800)
    body += text(40, 146, "Main developer at McAffen. Always learning, always building.", 18, TEXT)
    x = 40
    for name in ["Kotlin", "Java", "TypeScript", "JavaScript", "Python", "C#", "PHP"]:
        width = len(name) * 8 + 40
        body += rect(x, 168, width, 30, PANEL, 15, f'stroke="{BORDER}"')
        body += f'<circle cx="{x + 17}" cy="183" r="4.5" fill="{LANG_COLORS[name]}"/>'
        body += text(x + 28, 188, name, 13)
        x += width + 10
    return svg(224, "MeeThox, main developer at McAffen", body)


def stats(collection, repos):
    total = collection["contributionCalendar"]["totalContributions"]
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    body = rect(20, 20, 260, 150, PANEL, 12)
    body += text(150, 100, f"{total:,}", 58, "url(#accent)", 800, "middle")
    body += text(150, 132, "contributions in the last year", 13, MUTED, anchor="middle")
    tiles = [
        ("Commits", collection["totalCommitContributions"]),
        ("Pull requests", collection["totalPullRequestContributions"]),
        ("Issues", collection["totalIssueContributions"]),
        ("Public repos", len(repos)),
        ("Stars earned", stars),
    ]
    positions = [(292, 20, 172), (470, 20, 172), (648, 20, 172), (292, 98, 261), (559, 98, 261)]
    private = collection.get("restrictedContributionsCount", 0)
    if private:
        tiles.append(("Private contributions", private))
        positions[3:] = [(292, 98, 172), (470, 98, 172), (648, 98, 172)]
    for (label, value), (x, y, width) in zip(tiles, positions):
        body += rect(x, y, width, 72, PANEL, 12)
        body += text(x + 18, y + 35, f"{value:,}", 24, TEXT, 700)
        body += text(x + 18, y + 57, label, 12, MUTED)
    return svg(190, f"{total} contributions in the last year", body)


def streaks(days):
    longest = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        longest = max(longest, run)
    # Ein noch leerer heutiger Tag beendet die laufende Serie nicht.
    recent = days[:-1] if days and not days[-1]["contributionCount"] else days
    current = 0
    for day in reversed(recent):
        if not day["contributionCount"]:
            break
        current += 1
    return current, longest


def activity(collection):
    calendar = collection["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    current, longest = streaks(days)
    active = sum(1 for d in days if d["contributionCount"])
    best = max((d["contributionCount"] for d in days), default=0)

    body = text(28, 40, "Contribution Activity", 18, TEXT, 700)
    body += text(812, 40, f"{calendar['totalContributions']:,} in the last year", 14, PURPLE, 600, "end")

    step, left, top = 14.3, 52, 78
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body += text(24, top + row * step + 9, name, 10, MUTED)
    last_month, last_x = None, -100
    for col, week in enumerate(weeks):
        x = round(left + col * step, 1)
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month:
            last_month = first.month
            if x - last_x > 30 and col < len(weeks) - 1:
                body += text(x, top - 10, MONTHS[first.month - 1], 10, MUTED)
                last_x = x
        for day in week["contributionDays"]:
            row = (dt.date.fromisoformat(day["date"]).weekday() + 1) % 7  # Sonntag oben
            body += (f'<rect x="{x}" y="{round(top + row * step, 1)}" width="11.3" height="11.3" rx="3" '
                     f'fill="{LEVELS[LEVEL_INDEX[day["contributionLevel"]]]}">'
                     f'<title>{day["date"]}: {day["contributionCount"]}</title></rect>')

    body += text(682, 193, "Less", 10, MUTED, anchor="end")
    for index, color in enumerate(LEVELS):
        body += rect(690 + index * 16, 184, 11, 11, color, 3)
    body += text(774, 193, "More", 10, MUTED)

    tiles = [("Current streak", f"{current} d"), ("Longest streak", f"{longest} d"),
             ("Active days", active), ("Best day", best)]
    for index, (label, value) in enumerate(tiles):
        x = 24 + index * 200
        body += rect(x, 212, 192, 66, PANEL, 12)
        body += text(x + 96, 244, value, 22, TEXT, 700, "middle")
        body += text(x + 96, 265, label, 11, MUTED, anchor="middle")
    return svg(298, "Contribution activity", body)


def language_card(languages):
    body = text(28, 40, "Most Used Languages", 18, TEXT, 700)
    body += text(812, 40, "public, non-fork repositories", 11, MUTED, anchor="end")
    total = sum(languages.values())
    if not total:
        return svg(100, "Languages", body + text(28, 74, "No public language data yet.", 13, MUTED))
    items = languages.most_common(5)
    rest = total - sum(size for _, size in items)
    if rest:
        items.append(("Other", rest))
    body += '<clipPath id="bar"><rect x="28" y="60" width="784" height="14" rx="7"/></clipPath><g clip-path="url(#bar)">'
    x = 28.0
    for name, size in items:
        width = 784 * size / total
        body += rect(round(x, 2), 60, round(width, 2), 14, LANG_COLORS.get(name, MUTED), 0)
        x += width
    body += "</g>"
    for index, (name, size) in enumerate(items):
        col, row = index % 3, index // 3
        cx, y = 34 + col * 268, 106 + row * 30
        body += f'<circle cx="{cx}" cy="{y - 4}" r="5" fill="{LANG_COLORS.get(name, MUTED)}"/>'
        body += text(cx + 14, y, name, 13)
        body += text(cx + 230, y, f"{size / total * 100:.1f}%", 13, MUTED, anchor="end")
    return svg(106 + (len(items) - 1) // 3 * 30 + 24, "Most used languages", body)


def write_all(collection, repos, languages):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for name, content in (
        ("header.svg", header()),
        ("stats.svg", stats(collection, repos)),
        ("activity.svg", activity(collection)),
        ("languages.svg", language_card(languages)),
    ):
        with open(os.path.join(OUTPUT_DIR, name), "w", encoding="utf-8") as f:
            f.write(content)


if __name__ == "__main__":
    data = fetch()
    write_all(*data)
    total = data[0]["contributionCalendar"]["totalContributions"]
    print(f"{USERNAME}: {total} contributions in the last year")
