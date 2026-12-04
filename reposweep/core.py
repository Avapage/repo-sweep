"""Core scanning logic for repo-sweep.

Finds git repositories under a root directory and reports, for each one,
whether it has uncommitted changes and whether it is ahead of or behind
its upstream. Read-only by default: nothing here commits, stages, or
rewrites history. Pushing is a separate, explicit step in the CLI.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass


@dataclass
class RepoStatus:
    path: str
    branch: str
    dirty_files: int
    ahead: int
    behind: int
    has_upstream: bool

    @property
    def needs_attention(self) -> bool:
        return self.dirty_files > 0 or self.ahead > 0 or self.behind > 0


def _git(repo: str, *args: str) -> str:
    out = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True, text=True, timeout=30,
    )
    return out.stdout.strip() if out.returncode == 0 else ""


SKIP_DIRS = {"node_modules", ".venv", "venv", "vendor", "__pycache__", ".tox", "dist", "build"}


def find_repos(root: str, max_depth: int = 4) -> list[str]:
    """Return every directory under root that contains a .git entry."""
    root = os.path.abspath(root)
    found: list[str] = []
    root_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, _filenames in os.walk(root):
        if dirpath.count(os.sep) - root_depth > max_depth:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if ".git" in dirnames:
            found.append(dirpath)
            dirnames.remove(".git")
    return sorted(found)


def repo_status(path: str) -> RepoStatus:
    branch = _git(path, "branch", "--show-current") or "(detached)"
    porcelain = _git(path, "status", "--porcelain")
    dirty = len([ln for ln in porcelain.splitlines() if ln.strip()]) if porcelain else 0
    upstream = _git(path, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    ahead = behind = 0
    if upstream:
        counts = _git(path, "rev-list", "--left-right", "--count", "@{u}...HEAD")
        parts = counts.split()
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            behind, ahead = int(parts[0]), int(parts[1])
    return RepoStatus(
        path=path, branch=branch, dirty_files=dirty,
        ahead=ahead, behind=behind, has_upstream=bool(upstream),
    )


def scan(root: str, max_depth: int = 4) -> list[RepoStatus]:
    return [repo_status(p) for p in find_repos(root, max_depth)]
