#!/usr/bin/env python3
"""Rewrite the public repository list in README.md between the repos markers."""

import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

USER = "blsphmicwillow"
FEATURED = {"Synthra"}  # written out by hand above the list
HIDDEN = {  # owned repos kept off the profile list on purpose
    "ashesofmodernity.dev",
    "blsphmicwillow",
    "Forsteri",
    "FosteriOS",
    "wide-internet-watchlist",
}
START = "<!-- repos:start -->"
END = "<!-- repos:end -->"
README = Path("README.md")
TOKEN = os.environ.get("GH_TOKEN", "")


def api(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER + "-readme-updater",
    }
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def languages(url):
    try:
        by_bytes = api(url)
    except Exception:
        return []
    ordered = sorted(by_bytes.items(), key=lambda kv: -kv[1])
    return [name for name, _ in ordered[:6]]


def main():
    readme = README.read_text(encoding="utf-8")
    if START not in readme or END not in readme:
        raise SystemExit("Missing the repos markers in README.md")

    repos = api("https://api.github.com/users/%s/repos?per_page=100&type=owner&sort=pushed" % USER)
    repos = [
        r for r in repos
        if not r["fork"] and r["owner"]["login"].lower() == USER and r["name"] not in FEATURED and r["name"] not in HIDDEN
    ]
    repos.sort(key=lambda r: r["pushed_at"], reverse=True)

    lines = []
    for repo in repos:
        langs = languages(repo["languages_url"])
        when = datetime.strptime(repo["pushed_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%d %b %Y").lstrip("0")
        meta = []
        if langs:
            meta.append(" ".join("`%s`" % name for name in langs))
        meta.append("updated " + when)
        line = "- **[%s](%s)** · %s" % (repo["name"], repo["html_url"], " · ".join(meta))
        desc = (repo.get("description") or "").strip()
        if desc:
            line += "  \n  " + desc
        lines.append(line)

    block = START + "\n" + "\n".join(lines) + "\n" + END
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: block, readme, count=1, flags=re.S)
    if new != readme:
        README.write_text(new, encoding="utf-8")
        print("README.md updated with %d repositories" % len(repos))
    else:
        print("README.md already up to date (%d repositories)" % len(repos))


if __name__ == "__main__":
    main()
