---
name: repo-garden
description: >-
  Audit and prune a repository to make it fast, clean, and agent-friendly
  (feedback loops, oversized files, living docs + anti-drift guards, dead code,
  and asset inventories). Always runs read-only Phase 0 first before changing
  anything. Trigger when the user says "repo garden", "garden audit", "prune
  the repo", or asks to prepare a codebase for future agent work.
---

# Repo Garden

Prune a repository like a well-kept garden so future agent sessions run faster,
consume less context, avoid merge conflicts in parallel waves, and stay
grounded in live truth — **without changing product behavior**.

## Guardrails

- **Always start read-only (Phase 0).** Never delete files, split modules, or
  rewrite docs until you present the ranked garden plan and the user approves
  what to execute.
- **Behavior-preserving by default.** Structural splits, audit speedups, and
  doc cleanups must not alter runtime business logic, schemas, or user-facing
  behavior unless the user explicitly approves retiring a dormant feature.
- **Zero unapproved asset deletion.** Heavy binary/artifact directories are
  inventoried and bucketed read-only; never remove them without explicit
  per-bucket user sign-off.
- **Load local routing first:** read repo `AGENTS.md` / `CLAUDE.md` and
  `~/.config/fgstack/routing.md` (resolving profile via canonical
  `git rev-parse --git-common-dir`). Prefer free/low-cost `Scout` models for
  Phase 0 audits.

## 1. Phase 0 — Read-Only Garden Audit

Dispatch 1–2 parallel read-only `Scout` delegates (or inspect directly for
small repos) to measure the **five garden beds**:

### Bed 1: Fast feedback loops
- Measure wall-clock time of existing static checks, linters, typechecks, and
  unit/fast test suites.
- Identify single slow checks or missing fast test tiers that turn routine
  validation into multi-minute waits.

### Bed 2: Oversized / monolithic source files
- List the largest production and test files (typically `>= 1,000 LOC` or files
  frequently edited across features).
- Group candidates into disjoint, cohesive split slices (e.g., extensions or
  focused sub-modules) that preserve exact logic, visibility, imports, and any
  warning/lint baselines.

### Bed 3: Living docs & anti-drift guard
- Measure total doc volume (`docs/`, root `.md` files) and map which files are
  actually consumed by scripts/CI vs. stale session reports, completed plans,
  and broken links.
- Identify live invariants, ADRs, and runbooks that MUST be preserved before
  pruning stale snapshots.
- Propose a lightweight automated contract check (and `pre-push` / CI hook)
  that catches broken doc paths, dead links, or stale references automatically.

### Bed 4: Dead code, dormant engines & low-value tests
- Spot unreferenced scripts, obsolete spikes/probes, dormant feature engines,
  silent/skipped tests, and redundant test suites.
- Clearly separate safe mechanical cleanups from product/architecture
  retirements that require explicit confirmation.

### Bed 5: Heavy tracked assets & binary bloat (read-only inventory)
- Measure largest directories/files in `HEAD` (e.g., screenshots, media,
  generated outputs, archives, vendor dumps).
- Classify into clear buckets with exact sizes and script dependencies:
  - **Keep:** live inputs validated or consumed by active builds/releases.
  - **Legacy:** old snapshots with zero active readers.
  - **Regenerable:** derived outputs rebuildable from source scripts.
  - **Raw source:** master assets needed to regenerate outputs (candidates for
    external storage or Git LFS if large).

## 2. Present the Ranked Garden Plan

Present a concise, impact-vs-risk table with concrete numbers (measured file
counts, LOC, MB, and test runtimes — never estimates presented as measurements):
- Rank the beds by highest agent-productivity ROI with lowest risk.
- Highlight any decisions requiring user approval (deletions, dormant feature
  retirements, asset buckets).
- Recommend an execution plan: Linear Epic + sub-issues (when Linear is active)
  and wave breakdown.

Stop and wait for user approval before modifying any file.

## 3. Execute via `wave-orchestrator`

Once the user approves the selected beds:
1. Hand off execution to `wave-orchestrator`:
   - Create/update the Linear Epic and nested sub-issues (1 per bed or major
     slice) via `Clerk` if needed.
   - Run disjoint slices in parallel worktrees (`isolation: "worktree"`) using
     cost-safe `Builder` models from `~/.config/fgstack/routing.md`.
   - Enforce **max 1 heavy local build/test suite at a time** in the
     coordinator.
2. **Extra verification bar for structural splits (Bed 2):**
   - Require line-by-line / symbol fidelity checks in `review-loop` (confirming
     zero unintended logic drift, minimal visibility widening, and remapped
     lint/compiler-warning baselines if file paths are indexed).
3. **Extra verification bar for doc pruning (Bed 3):**
   - Extract live runbooks/invariants BEFORE removing archival files.
   - Ship the automated anti-drift verifier + unit tests in the final slice so
     documentation rot cannot silently return.
4. Integrate each verified slice cleanly (`file-pr`, `review-loop`, `babysit-pr`)
   and close with a before-vs-after metrics table (largest file LOC, files over
   threshold, doc size, audit/test runtime, and Linear statuses).
