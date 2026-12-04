# Changelog

## 0.2.0, 2026-12-04

- Add --version flag.
- Add --json output to the report command.
- Skip node_modules, virtualenvs, and build directories while scanning.
- Flag repositories that are behind their upstream as needing attention.
- Stop tracking __pycache__ artifacts in git.

## 0.1.0, 2026-12-04

- Core scanning: repository discovery, dirty file counts, ahead and
  behind counts against the upstream branch.
- CLI commands: report, push (existing commits only), devlog.
- Unit tests covering discovery, dirty detection, and clean status.
