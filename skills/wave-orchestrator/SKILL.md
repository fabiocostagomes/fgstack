---
name: wave-orchestrator
description: >-
  Orchestrate multi-slice epics, audits, or refactors in parallel worktree waves
  with budget-aware routing, RAM-safe serialized local builds, independent
  review-loop gates, and Linear tracking. Trigger when the user says "wave",
  "wave orchestrator", "orchestrate waves", or asks to coordinate parallel
  agents across an epic.
---

# Wave Orchestrator

Coordinate complex, multi-slice engineering work cleanly without burning RAM,
blowing subscription quotas, or merging conflicting branches.

You are the **Orchestrator**: you plan, supervise, serialize heavy local builds,
run final verification, and integrate cleanly. Parallel `Builder`, `Scout`,
`Reviewer`, and `Clerk` delegates do the isolated heavy lifting.

## 1. Load routing & guardrails

Before delegating anything:
1. Check repo `AGENTS.md` / `CLAUDE.md` and `~/.config/fgstack/routing.md`
   (resolving the profile via canonical `git rev-parse --git-common-dir`).
2. Call `orchestrator_capabilities` once per thread in T3 Code.
3. Apply the active profile's provider boundaries, cost-safe `target.options`
   (e.g., `fastMode: false`, smallest sufficient context window), and fallback
   chains.

## 2. Phase 0 — Read-only audit & plan lock

For any non-trivial refactor, audit, cleanup, or multi-PR epic:
1. Dispatch 1–2 **read-only `Scout` delegates** (preferring free or low-cost
   models from the active profile) to map files, dependencies, invariants, and
   risks. Zero file edits in Phase 0.
2. Partition the work into **disjoint slices** that touch non-overlapping files
   so parallel worktrees merge cleanly with minimal rebase friction.
3. Present the proposed wave plan (slices, order, risks, and any destructive
   deletions) and obtain explicit approval before deleting files or starting
   large unapproved rewrites.

## 3. Linear tracking (first-class when active)

When the repository/project uses Linear (or the user asks for tracked issues):
- Create or update the parent **Epic** and nested **sub-issues** mapped 1:1 to
  slices/phases.
- Move issues through `Todo` → `In Progress` → `Done` as waves advance, adding
  the PR link, merge commit SHA, and concise verification evidence on completion.
- If the active orchestrator lacks full Linear write tools (e.g., cannot edit
  descriptions or link parent/child issues), delegate Linear housekeeping to a
  **`Clerk` delegate** (fast, low-cost model with Linear MCP access).

## 4. Parallel waves in isolated worktrees

- Launch **2–3 disjoint `Builder` delegates** per wave using `delegate_task`
  with `isolation: "worktree"` (never create child worktrees manually in shell).
- Every `Builder` brief MUST include:
  - exact slice scope and explicit **out-of-scope** boundaries,
  - base commit (`origin/<default-branch>`),
  - **no concurrent heavy builds rule:** child MUST NOT run heavy builds/runners
    (e.g., `xcodebuild`, iOS/Android simulators, full browser E2E suites) while
    other builders run; child runs only fast static checks, linters, typechecks,
    unit/script checks, project generators, and `git diff --check`, then commits
    cleanly on its branch,
  - requirement to report changed files, commit SHA, checks run, and any
    discovered risks.
- **Quota resilience:** if any delegate hits a provider rate/quota limit, cancel
  it with `task_cancel` and re-dispatch the slice on the next fallback model in
  the active profile. Never stall the whole wave.

## 5. RAM-safe serialized validation & independent review

As each slice finishes (do not wait idle for the whole wave before starting
validation on a completed slice):

1. **Rebase & inspect:** rebase the slice branch onto the latest
   `origin/<default-branch>` (regenerating project/lock files if required).
2. **Independent review (`review-loop`):** launch a read-only cross-family
   `Reviewer` delegate on the slice commit while local tests run (or immediately
   after fast checks pass). Fix small review findings yourself — never spin up
   a new builder for 1–3 line fixes.
3. **Serialized heavy build rule:** run **at most 1 heavy local build or
   simulator/test suite at a time** in the coordinator (`max_heavy_builds = 1`).
   Verify the slice with targeted suites plus any required repo gates. Clean up
   temporary build artifacts/DerivedData when done.

## 6. Integrate & clean up per slice

Once a slice passes both local verification and `review-loop`:
1. File the PR using `file-pr` (including Verification proof and Linear issue
   reference).
2. If autonomous merging was authorized (e.g. `"full send"` or explicit epic
   merge approval), verify CI via `babysit-pr`, merge cleanly, delete the remote
   and local slice branch, prune finished worktrees, and move the Linear
   sub-issue to `Done`.
3. If merging was NOT authorized, leave the PR ready via `full-stop` behavior,
   report status, and move the Linear issue to `In Review` (or add a status note).
4. Start the next wave from the updated `origin/<default-branch>`.

## 7. Final wave report

Conclude with a compact table covering every slice:
- Linear issue & final status,
- PR link & commit SHA,
- Models used (builder + reviewer, noting any quota fallbacks),
- Verification proof (exact test/build counts),
- Remaining open decisions or clean-up items.
