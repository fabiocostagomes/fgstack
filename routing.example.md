# Routing & Budget Configuration (Example Template)

Copy this file to `local/routing.local.md` (which is gitignored) and run
`./scripts/install.sh` to link it to `~/.config/fgstack/routing.md`.

Public skills read `~/.config/fgstack/routing.md` before delegating tasks so
model choices, workspace billing boundaries, and hardware limits stay private
and easy to tune without editing skills.

---

## 1. Profile Resolution (Worktree-Safe)

Resolve the canonical repository path even when running inside a detached
worktree:

```bash
COMMON_DIR="$(git rev-parse --git-common-dir 2>/dev/null || pwd)"
CANONICAL_PATH="$(cd "$COMMON_DIR" 2>/dev/null && pwd -P || pwd -P)"
```

Match `CANONICAL_PATH` against your local rules (first match wins):

| Path prefix | Profile |
|---|---|
| `/path/to/work-repos/` | `work` |
| `/path/to/personal-repos/` (and fallback) | `personal` |

Manual overrides (in user prompt or repo `AGENTS.md`): `work`, `personal`, `eco`.

---

## 2. Abstract Roles

| Role | Purpose | Typical workload |
|---|---|---|
| `Orchestrator` | Plans, coordinates waves, validates locally, merges | Main thread |
| `Builder` | Implements code changes in isolated worktrees | Medium/high reasoning |
| `Reviewer` | Independent cross-family code review (`review-loop`) | Read-only, risk-based effort |
| `Clerk` | Issue tracker / Linear / MCP housekeeping | Fast, low-cost model |
| `Scout` | Read-only repo audits, inventories, codebase mapping | Free or low-cost model |

---

## 3. Cost-Safe Model Options

Always pass explicit options when provider defaults are expensive:

- Prefer standard speed (`fastMode: false`) over fast-mode multipliers unless
  the user explicitly asks for fast mode.
- Prefer the smallest sufficient context window (e.g. `256k` instead of `500k`
  or `1m`) unless the task genuinely needs huge context.
- Keep third-party models on their native subscriptions unless a specific
  profile intentionally routes them through a unified billing provider.

---

## 4. Example Profiles

### Profile `work` (unified work subscription / pooled budget)

- **Billing boundary:** route reviews and councils through the work provider so
  personal flat-rate quotas stay untouched.
- `Builder`: work provider flagship model (standard speed, base context window).
- `Reviewer`: cross-family strong reasoning model via work provider (`medium`
  for routine changes, `high` for core logic, auth, DB, concurrency).
- `Clerk` / `Scout`: lowest-cost model included in the work pool.
- `Council (default — 2 providers)`: 2 distinct model families via work
  provider, excluding the author's family.
- `Council (--full — 3 providers)`: 3 distinct model families via work provider.

### Profile `personal` (direct flat-rate subscriptions + free tier)

- **Billing boundary:** call third-party models only through their native
  subscriptions; never incur third-party API spend on a work aggregator.
- `Orchestrator`: high-context subscription model.
- `Builder`: highest-quota included model (standard speed, base context) or
  secondary direct subscription.
- `Scout`: free-tier models for read-only audits and inventories.
- `Clerk`: fast lightweight subscription model for Linear/MCP updates.
- `Reviewer`: primary direct review subscription (`medium` routine / `high`
  high-risk) with ordered cross-family fallback if quota resets.
- `Council (default — 2 providers)`: 2 direct subscriptions from distinct
  families, excluding the author's family.
- `Council (--full — 3 providers)`: 3 distinct families across direct
  subscriptions.

### Profile `eco` (tight quota mode)

- Maximize free-tier models for `Scout` and low-cost included models for
  `Builder`; run `Reviewer` at `medium` effort and `Council` at 2 providers.

---

## 5. Hardware & Workflow Guardrails

- **Max concurrent heavy local builds:** `1` (e.g. Xcode, simulators, full E2E
  or heavy bundler runs). Parallel worktree children run fast static/unit/lint
  checks only; the orchestrator serializes heavy builds locally.
- **External review bots:** optional, never gating. Local `review-loop` is the
  primary quality gate.
- **Issue tracker:** Linear (update Epic / sub-issues when present; delegate
  bulk Linear operations to `Clerk` if the orchestrator lacks write tools).
