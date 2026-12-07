# fgstack

Agent skills designed for **multi-provider, budget-aware engineering workflows**.
Built for [T3 Code](https://github.com/pingdotgg/t3code), Claude Code, Codex,
and any harness supporting the `SKILL.md` standard.

Inspired by and adapted from [t3dotgg/tstack](https://github.com/t3dotgg/tstack)
(MIT), redesigned around four practical constraints:

1. **Mixed subscription budgets:** keep skills public and provider-agnostic while
   storing personal model routing, workspace profiles, and cost-safe defaults in
   a gitignored local file (`local/routing.local.md` → `~/.config/fgstack/routing.md`).
2. **Quota resilience:** cross-model code review (`review-loop`) and tiered
   multi-provider councils (`council` = 2 providers, `council --full` = 3
   providers) with automatic cross-family fallback instead of blocking when a
   subscription window resets.
3. **Local-first quality gates & Linear:** rely on local cross-model review and
   real CI checks rather than mandatory paid third-party review bots, with
   first-class Linear tracking when issues exist.
4. **RAM-safe parallel wave orchestration:** `wave-orchestrator` runs parallel
   isolated worktree builders while serializing heavy local builds (e.g. Xcode,
   simulators, full E2E suites) to one at a time.

## Skills

| Skill | Trigger | What it does |
|---|---|---|
| `review-loop` | `"review loop"` / `"sol loop"` | Iterative cross-model local code review with risk-adjusted effort and quota fallback. |
| `council` | `"council"` / `"council --full"` | Tiered multi-provider review: 2 providers (default) or 3 providers across 3 model families (`--full`), with targeted re-checks. |
| `wave-orchestrator` | `"wave"` / `"orchestrate waves"` | Runs multi-slice epics: Phase 0 read-only audit → Linear plan → parallel worktree waves → serialized heavy local builds → `review-loop` → clean merge. |
| `repo-garden` | `"repo garden"` / `"garden audit"` | Read-only 5-bed audit (fast feedback loops, giant files, living docs + anti-drift guard, dead code, heavy assets) that hands approved pruning to `wave-orchestrator`. |
| `full-send` | `"full send"` | Autonomous end-to-end delivery from implementation to merged PR (proof, `review-loop`, Linear, `file-pr`, `babysit-pr`, merge). |
| `full-stop` | `"full stop"` | Same workflow as `full-send`, but stops with the PR verified, reviewed, and ready for you to merge. |
| `file-pr` | `"file a PR"` | Concise, problem-first PR with verification proof, optional Linear link, and model attribution. |
| `babysit-pr` | `"babysit"` | Watches a PR through CI, merge state, and real review comments via `watch_pull_request` or `pr-wait` (no mandatory external review bots). |
| `modernize` | `"modernize"` | Rebases an aging PR and judges honestly whether to `MODERNIZE`, `REWORK`, or `CLOSE`. |
| `takeover` | `"take over"` | Finishes an existing PR, branch, or agent thread while preserving original contributor credit. |
| `catch-up` | `"catch up"` | Re-enters an old thread: either `DROP` (close, clean up, settle) or `CONTINUE` (modernize + 15-second ELI5). |
| `leaving-pr-comments` | *(automatic)* | Formats agent-authored GitHub PR comments with transparent attribution. |

### Skill dependencies

- `full-send` uses `review-loop`, `file-pr`, `babysit-pr`, and `leaving-pr-comments`.
- `full-stop` uses `full-send`.
- `wave-orchestrator` uses `review-loop`, `file-pr`, and `babysit-pr`.
- `repo-garden` uses `wave-orchestrator`, `review-loop`, `file-pr`, and `babysit-pr`.
- `takeover` uses `modernize`, `review-loop`, `file-pr`, `babysit-pr`, and `leaving-pr-comments`.
- `file-pr`, `babysit-pr`, `modernize`, and `catch-up` use `leaving-pr-comments`.

## Install

Clone the repository and link the skills into your harnesses via symlinks so
every edit stays version-controlled in one place:

```bash
git clone https://github.com/fabiocostagomes/fgstack.git
cd fgstack

# Optional: configure your local model routing and workspace profiles (gitignored)
cp routing.example.md local/routing.local.md
# Edit local/routing.local.md to match your subscriptions and workspace paths

# Optional: always-on harness instructions (gitignored)
cp global-instructions.example.md local/global-instructions.md

# Symlink skills into ~/.agents/skills, ~/.claude/skills, and ~/.codex/skills.
# Link local/routing.local.md -> ~/.config/fgstack/routing.md.
# When local/global-instructions.md exists, link it into Claude, Codex, Gemini,
# and OpenCode, and install a Cursor rule from local/fgstack-routing.mdc.
./scripts/install.sh
```

Useful installer flags:

```bash
./scripts/install.sh --dry-run    # Preview symlinks without changing anything
./scripts/install.sh --check      # Verify symlinks, routing, and global instructions
./scripts/install.sh --uninstall  # Remove only symlinks managed by this repo
```

## Public skills vs. local routing

Public skills in `skills/` speak in abstract roles (`Orchestrator`, `Builder`,
`Reviewer`, `Clerk`, `Scout`) and never hardcode private workspace paths,
billing tiers, or personal accounts.

At runtime, skills resolve model routing in this order:

1. Repository-level overrides in `AGENTS.md` or `CLAUDE.md`.
2. Local user routing in `~/.config/fgstack/routing.md` (symlinked from the
   gitignored `local/routing.local.md`).
3. Live provider discovery via `orchestrator_capabilities` (in T3 Code) or the
   harness's native subagent capabilities.

See [`routing.example.md`](routing.example.md) for a complete template covering
worktree-safe profile detection (`git rev-parse --git-common-dir`), cost-safe
model options, fallback chains, and build concurrency limits. Copy
[`global-instructions.example.md`](global-instructions.example.md) to
`local/global-instructions.md` when every harness should load that routing
file before delegation or heavy local builds.

## Requirements

- An authenticated [GitHub CLI](https://cli.github.com) (`gh`).
- `python3` (3.9+) for `babysit-pr`'s `scripts/pr-wait`.
- Multi-provider delegation (`delegate_task` in T3 Code, or equivalent native
  subagent setup) for `review-loop`, `council`, and `wave-orchestrator`.
- Optional: a Linear MCP server for automatic issue/epic updates.

## Tests

```bash
python3 scripts/validate_stack.py
python3 -m unittest discover -s tests -v
./scripts/install.sh --check
```

`scripts/validate_stack.py` checks skill frontmatter, `agents/openai.yaml`,
the Skills table in this README, executable script syntax, and that `local/`
stays untracked. GitHub Actions runs the same checks on `main` and pull requests.

## Attribution & License

Released under the [MIT License](LICENSE). Original skill patterns and
`pr-wait` architecture inspired by [t3dotgg/tstack](https://github.com/t3dotgg/tstack)
by Theo Browne.
