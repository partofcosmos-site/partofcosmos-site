import json
import os
import re
import urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "partofcosmos-site")
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def gh_get(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "partofcosmos-profile-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def replace_block(text, marker, body):
    pattern = re.compile(
        rf"(<!-- {marker}_starts -->).*?(<!-- {marker}_ends -->)",
        re.DOTALL,
    )
    return pattern.sub(rf"\1\n{body}\n\2", text)


def main():
    repos = gh_get(f"/users/{USER}/repos?per_page=100&sort=pushed&type=owner")
    active = [
        r for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and r.get("name", "").lower() != USER.lower()
    ]

    recent_lines = [
        f"- [{r['name']}]({r['html_url']}) ({(r.get('pushed_at') or '')[:10]})"
        for r in active[:6]
    ]

    releases = []
    for r in active[:15]:
        try:
            rel = gh_get(f"/repos/{USER}/{r['name']}/releases/latest")
            tag = rel.get("tag_name")
            if tag:
                pub = (rel.get("published_at") or "")[:10]
                releases.append((pub, f"- [{r['name']} `{tag}`]({rel['html_url']}) ({pub})"))
        except Exception:
            continue

    releases.sort(key=lambda x: x[0], reverse=True)
    release_lines = [line for _, line in releases[:6]] or ["- No tagged releases yet"]

    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()

    updated = replace_block(readme, "releases", "\n".join(release_lines))
    updated = replace_block(updated, "recent_repos", "\n".join(recent_lines))

    if updated != readme:
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(updated)


if __name__ == "__main__":
    main()
