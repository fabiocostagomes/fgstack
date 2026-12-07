# Global Harness Instructions

Before delegating work (`delegate_task` or other subagents) or starting a
heavy local build, read `~/.config/fgstack/routing.md` when that file is
present and follow it.

- Resolve the workspace profile from the canonical repository path. Run
  `git rev-parse --git-common-dir`, then `pwd -P`. Detached worktrees must
  use that path, not the worktree checkout.
- Stay inside the billing boundary for the resolved profile.
- Pass explicit cost-safe `target.options`: set `fastMode: false` and choose
  the smallest context window that still fits the task.
- Honor `max_heavy_builds`. Never run more heavy local builds at once than
  the routing file allows.

Copy to `local/global-instructions.md` and run `./scripts/install.sh` to link it.
