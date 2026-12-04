"""Command line interface for repo-sweep.

Commands:
  report   list repositories that hold real unpushed or uncommitted work
  push     push repositories that are ahead of their upstream (never commits)
  devlog   write a markdown log of one day's commits across all repositories
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import date

from .core import scan, _git
from . import __version__


def cmd_report(args: argparse.Namespace) -> int:
    rows = [s for s in scan(args.root, args.depth) if s.needs_attention]
    if args.json:
        import json
        print(json.dumps([
            {"path": s.path, "branch": s.branch, "dirty_files": s.dirty_files,
             "ahead": s.ahead, "behind": s.behind, "has_upstream": s.has_upstream}
            for s in rows
        ], indent=2))
        return 0
    for s in rows:
        upstream = "" if s.has_upstream else " (no upstream)"
        print(f"{s.path} branch:{s.branch} dirty:{s.dirty_files} ahead:{s.ahead} behind:{s.behind}{upstream}")
    print(f"{len(rows)} repositories need attention")
    return 0


def cmd_push(args: argparse.Namespace) -> int:
    pushed = 0
    for s in scan(args.root, args.depth):
        if s.ahead > 0 and s.has_upstream:
            out = subprocess.run(["git", "-C", s.path, "push"], capture_output=True, text=True, timeout=120)
            if out.returncode == 0:
                pushed += 1
                print(f"pushed {s.path} ({s.ahead} commits)")
            else:
                print(f"FAILED {s.path}: {out.stderr.strip()[:200]}", file=sys.stderr)
    print(f"{pushed} repositories pushed")
    return 0


def cmd_devlog(args: argparse.Namespace) -> int:
    day = args.date or date.today().isoformat()
    lines = [f"# Devlog {day}", ""]
    total = 0
    for s in scan(args.root, args.depth):
        log = _git(s.path, "log", f"--since={day} 00:00", f"--until={day} 23:59:59",
                   "--format=%h %s")
        if log:
            total += len(log.splitlines())
            lines.append(f"## {os.path.basename(s.path)}")
            lines.extend(f"- {ln}" for ln in log.splitlines())
            lines.append("")
    lines.append(f"Total commits: {total}")
    text = "\n".join(lines) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {args.out}")
    else:
        print(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="repo-sweep", description=__doc__)
    parser.add_argument("command", choices=["report", "push", "devlog"])
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("root", nargs="?", default=os.path.expanduser("~/workspace"))
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--date", default="", help="devlog date, YYYY-MM-DD")
    parser.add_argument("--out", default="", help="devlog output file")
    parser.add_argument("--json", action="store_true", help="report as JSON")
    args = parser.parse_args(argv)
    return {"report": cmd_report, "push": cmd_push, "devlog": cmd_devlog}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
