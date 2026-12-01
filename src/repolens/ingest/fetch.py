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