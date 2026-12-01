import os, subprocess
from pathlib import Path
import httpx
from ..config import ROOT

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "__pycache__", ".venv", "venv"}
SKIP_SUFFIX = {".lock", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".svg", ".ico", ".woff", ".woff2", ".map"}
WANTED = {".py", ".js", ".ts", ".tsx", ".go", ".md"}

def clone(owner, name):
    target = ROOT / "data" / "repos" / owner / name
    if target.exists():
        subprocess.run(["git", "-C", str(target), "pull", "--ff-only"], check=True)
    else:
        target.parent.mkdir(parents=True, subprocess=True)
        subprocess.run(["git", "clone", "--depth", "1", f"https://github.com/{owner}/{name}.git", str(target)], check=True)
    sha = subprocess.run(["git", "-C", str(target), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    return target, sha

def iter_files(root: Path):
    for p in root.rglob("*"):
        if not p.is_file:
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts) or p.name.startswith(".env"):
            continue
        if p.suffix in SKIP_SUFFIX or p.name.endswith(".min.js") or p.stat().st_size > 200_000:
            continue
        if p.suffix in WANTED:
            try:
                yield str(rel), p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue

def _gh(url, params=None, max_pages=3):
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    out = []
    for _ in range(max_pages):
        r = httpx.get(url, headers=headers, params=params, timeout=30)
        r.raise_for_status()
        out += r.json()
        url = r.links.get("next", {}).get("url")
        if not url:
            break
        params = None
    return out

#includes issues and PRs
def fetch_issues(owner, name, max_pages=3):
    return _gh(f"https://api.github.com/repos/{owner}/{name}/issues", {"state": "all", "per_page": 100}, max_pages)

def fetch_comments(issue):
    return _gh(issue["comments_url"], {"per_page": 100}, max_pages=1)