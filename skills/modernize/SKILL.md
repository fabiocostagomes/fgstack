---
name: modernize
description: >-
  Rebase an aging PR onto its latest base branch and decide honestly whether to
  MODERNIZE, REWORK, or CLOSE. Trigger when asked to rebase an old PR or
  "modernize".
---

# Modernize

Modernize the idea, not just the branch. A conflict-free rebase does not prove
that the PR still belongs in the product.

## Guardrails

- Fetch latest `origin` for the PR branch, base branch, and any related branch
  before starting.
- Treat existing dirty worktree edits as user-owned; use a disposable worktree
  if the current checkout is dirty or active for other work.
- Authorizes rebasing and updating the PR branch with `--force-with-lease`
  tied to the pre-rebase head SHA. Does NOT authorize merging, closing,
  changing the base branch, or expanding scope.
- Do not post a PR comment unless asked; use `leaving-pr-comments` when posting.

## 1. Establish intent

Resolve the PR URL, state, base, head branch/SHA, author, checks, and review
threads. Read the title, description, linked issues, commits, and full diff.
State the smallest coherent goal the PR was trying to achieve before judging
the code.

## 2. Check what changed on base

Inspect commits added to the base branch since the merge base and search recent
merged/open PRs when paths or behavior overlap:
- Was the user-facing problem already solved?
- Did APIs, schemas, types, dependencies, or architectural invariants shift?
- Was the target code deleted, moved, or intentionally simplified?
- Would landing this restore obsolete behavior or introduce duplicate paths?

## 3. Choose a disposition before pushing

- **`MODERNIZE`**: goal still matters and implementation still fits. Rebase,
  resolve conflicts cleanly, verify, and push.
- **`REWORK`**: goal still matters, but a mechanical rebase preserves the wrong
  shape. Describe the smallest credible rewrite and stop before pushing unless
  rework was requested.
- **`CLOSE`**: superseded, obsolete, or no longer worth its maintenance cost.
  Cite concrete evidence and stop without rebasing or closing unasked.

## 4. Rebase without losing intent (`MODERNIZE` only)

1. Use a clean local branch or disposable worktree at the recorded PR head.
2. Rebase onto the freshly fetched base branch.
3. Resolve conflicts in line with both the PR's intent and the base's newer
   invariants (reconsider disposition if they conflict conceptually).
4. Inspect `git range-diff` and the final diff to confirm no intended behavior
   was dropped and no landed change was reverted.
5. Run focused checks (respecting max 1 heavy local build at a time).
6. Push with `--force-with-lease` against the observed pre-rebase head SHA.

## 5. Report

Lead with `MODERNIZE`, `REWORK`, or `CLOSE` and the reason, followed by:
- relevant base-branch changes,
- conceptual conflicts (or confirmation of none),
- rebase/push result (if performed),
- checks run and results,
- remaining decision or next step with the PR link.
