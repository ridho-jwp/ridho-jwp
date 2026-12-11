import json
import os
import re
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

TOKEN = os.environ.get("GH_TOKEN", "")
USERNAME = os.environ.get("GH_USER", "")
README_PATH = Path(__file__).resolve().parent.parent / "README.md"

GRAPHQL_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: [OWNER, COLLABORATOR, ORGANIZATION_MEMBER], isFork: false) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
  }
}
"""

IGNORE_LANGS = {"HTML", "CSS", "Makefile", "Dockerfile", "Batchfile", "PowerShell"}

def graphql_request(cursor=None):
    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {"login": USERNAME, "cursor": cursor}
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Sanitized-Profile-Metrics"
        }
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            raise RuntimeError(f"GraphQL Error: {data['errors']}")
        return data["data"]["user"]

def make_bar(pct: float, width: int = 20) -> str:
    filled = round((pct / 100.0) * width)
    return "█" * filled + "░" * (width - filled)

def main():
    if not TOKEN or not USERNAME:
        raise RuntimeError("GH_TOKEN dan GH_USER wajib tersedia.")

    lang_sizes = defaultdict(int)
    private_count = 0
    public_count = 0
    total_commits = 0
    cursor = None

    while True:
        user_data = graphql_request(cursor)
        contrib = user_data["contributionsCollection"]
        total_commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]

        repos = user_data["repositories"]
        for repo in repos["nodes"]:
            if repo["isPrivate"]:
                private_count += 1
            else:
                public_count += 1
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                if name not in IGNORE_LANGS:
                    lang_sizes[name] += edge["size"]

        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]

    total_bytes = sum(lang_sizes.values()) or 1
    top_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:7]

    wib = timezone(timedelta(hours=7))
    now_str = datetime.now(wib).strftime("%d %b %Y %H:%M WIB")

    lines = [
        '<div align="center">',
        "",
        "| Bahasa Pemrograman | Porsi (Public + Private) | Visual Bar | Cakupan |",
        "| :--- | :---: | :--- | :---: |",
    ]
    for lang, size in top_langs:
        pct = (size / total_bytes) * 100.0
        bar = make_bar(pct)
        lines.append(f"| **{lang}** | `{pct:.1f}%` | `{bar}` | Public + Private |")

    lines.extend([
        "",
        f"**Total Repository Dianalisis:** `{public_count + private_count} repos` (`{private_count} Private` + `{public_count} Public` — *nama repo private disembunyikan*) • **Kontribusi Tahunan:** `{total_commits:,} commits` • **Update:** `{now_str}`",
        "",
        "</div>",
    ])

    block = "\n".join(lines)
    readme = README_PATH.read_text(encoding="utf-8")
    pattern = r"(<!-- AUTO_GITHUB_STATS:START -->\n).*?(\n<!-- AUTO_GITHUB_STATS:END -->)"
    updated, count = re.subn(pattern, f"\\1{block}\\2", readme, flags=re.DOTALL)
    if count == 0:
        raise RuntimeError("Marker AUTO_GITHUB_STATS tidak ditemukan di README.md")

    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Sukses memperbarui README.md ({private_count} private, {public_count} public, tanpa nama repo).")

if __name__ == "__main__":
    main()
