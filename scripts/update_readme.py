import json
import os
import urllib.request
from datetime import datetime, timezone

USER = "partofcosmos-site"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "partofcosmos-profile-updater"}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"

def gh_get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def fetch_data():
    repos = gh_get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
    repos = [r for r in repos if not r.get("fork") and not r.get("private")]
    pushed = []
    for r in repos:
        if r["name"] in (USER, ".github"):
            continue
        dt = (r.get("pushed_at") or "")[:10]
        pushed.append((r["name"], r.get("language") or "Text", dt))
        if len(pushed) >= 4:
            break

    releases = []
    for r in repos[:25]:
        name = r["name"]
        try:
            rel = gh_get(f"https://api.github.com/repos/{USER}/{name}/releases/latest")
            tag = rel.get("tag_name") or ""
            pub = (rel.get("published_at") or "")[:10]
            if tag:
                releases.append((pub, name, tag))
        except Exception:
            pass
    releases.sort(key=lambda x: x[0], reverse=True)
    releases = [(n, t, d) for d, n, t in releases[:4]]
    return releases, pushed

def build_svg(releases, pushed, dark=True):
    bg = "#0d1117" if dark else "#f4f3ef"
    panel = "#131820" if dark else "#faf9f6"
    border = "#263040" if dark else "#d8d5cc"
    ink = "#e6edf3" if dark else "#141413"
    muted = "#8b949e" if dark else "#5c5b57"
    dim = "#6e7681" if dark else "#787670"
    accent = "#ea580c"
    mono = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    sans = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 186" width="900" height="186" role="img" aria-label="Latest releases and recently pushed repositories">',
        f'  <rect x="0.5" y="0.5" width="899" height="185" rx="10" fill="{bg}" stroke="{border}"/>',
        f'  <rect x="16" y="14" width="426" height="158" rx="6" fill="{panel}" stroke="{border}" stroke-width="0.75"/>',
        f'  <rect x="458" y="14" width="426" height="158" rx="6" fill="{panel}" stroke="{border}" stroke-width="0.75"/>',
        f'  <circle cx="32" cy="34" r="3.5" fill="{accent}"/>',
        f'  <text x="44" y="38" fill="{muted}" font-family="{mono}" font-size="11" letter-spacing="1.2">LATEST RELEASES</text>',
        f'  <line x1="28" y1="48" x2="430" y2="48" stroke="{border}" stroke-width="0.75"/>',
        f'  <circle cx="474" cy="34" r="3.5" fill="{accent}"/>',
        f'  <text x="486" y="38" fill="{muted}" font-family="{mono}" font-size="11" letter-spacing="1.2">RECENTLY PUSHED</text>',
        f'  <line x1="470" y1="48" x2="872" y2="48" stroke="{border}" stroke-width="0.75"/>',
    ]

    for i, (repo, tag, dt) in enumerate(releases[:4]):
        y = 74 + i * 28
        lines.append(f'  <text x="30" y="{y}" fill="{ink}" font-family="{sans}" font-size="13" font-weight="600">{esc(repo)}</text>')
        lines.append(f'  <text x="278" y="{y}" fill="{accent}" font-family="{mono}" font-size="12" text-anchor="end">{esc(tag)}</text>')
        lines.append(f'  <text x="426" y="{y}" fill="{dim}" font-family="{mono}" font-size="11" text-anchor="end">{esc(dt)}</text>')

    for i, (repo, lang, dt) in enumerate(pushed[:4]):
        y = 74 + i * 28
        lines.append(f'  <text x="472" y="{y}" fill="{ink}" font-family="{sans}" font-size="13" font-weight="600">{esc(repo)}</text>')
        lines.append(f'  <text x="720" y="{y}" fill="{muted}" font-family="{mono}" font-size="11" text-anchor="end">{esc(lang)}</text>')
        lines.append(f'  <text x="868" y="{y}" fill="{dim}" font-family="{mono}" font-size="11" text-anchor="end">{esc(dt)}</text>')

    lines.append("</svg>")
    return "\n".join(lines) + "\n"

def main():
    releases, pushed = fetch_data()
    os.makedirs("assets", exist_ok=True)
    with open("assets/activity-dark.svg", "w", encoding="utf-8") as f:
        f.write(build_svg(releases, pushed, dark=True))
    with open("assets/activity-light.svg", "w", encoding="utf-8") as f:
        f.write(build_svg(releases, pushed, dark=False))
    print(f"Updated activity SVGs: {len(releases)} releases, {len(pushed)} pushed")

if __name__ == "__main__":
    main()
