# repo-sweep

Audit every git repository under a folder: which ones hold uncommitted
changes, which ones are ahead of their upstream and were never pushed,
and what actually got committed today.

Built for people who keep dozens of small repositories on one machine
(generated entry repos, data snapshot repos, side projects) and want one
honest answer to the question: is all my real work pushed?

## Install

No dependencies beyond Python 3.10+ and git.

```bash
git clone https://github.com/Avapage/repo-sweep
cd repo-sweep
python -m reposweep report ~/workspace
```

## Commands

```bash
# List only the repositories that need attention
python -m reposweep report ~/workspace

# Push every repository that is ahead of its upstream
# (push only: this tool never creates commits for you)
python -m reposweep push ~/workspace

# Write a markdown devlog of one day's real commits
python -m reposweep devlog ~/workspace --date 2026-12-04 --out devlog.md
```

## Design rules

- Read-only by default. `report` and `devlog` change nothing.
- `push` pushes existing commits only. It never stages, commits,
  amends, rebases, or backdates anything.
- No repository is too small: discovery walks up to 4 levels deep and
  finds nested checkouts, including ones inside other projects.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
