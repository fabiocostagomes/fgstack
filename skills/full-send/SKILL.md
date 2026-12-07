---
name: full-send
description: >-
  Complete a change end-to-end autonomously through proof, review-loop, PR
  filing, CI babysitting, Linear update, and merge. Trigger only when the user
  explicitly says "full send".
---

# Full Send

The user triggered this because they are stepping away and want you to own the
work from its current state to a merged PR. Your updates go unread until after
you finish.

Do NOT assume full autonomy unless the user explicitly requested "full send".

This request grants permission to:
- Merge the PR once the merge gate passes.
- Force-push this task's own PR branch with `--force-with-lease` after a rebase.
- Run the test methods Proof requires without asking first.

## Testing & RAM guardrails

A "full send" request replaces ask-first rules for direct proof methods
(simulators/devices via T3 device tools, browser automation, dev servers,
screenshots, visual checks). Repository rules about *how* to test still apply,
and this grant never covers destructive production actions or data deletion.

**RAM safety:** run at most **1 heavy local build or simulator/E2E suite at a
time** (check `~/.config/fgstack/routing.md` for local hardware guardrails).

## Steps

1. **Finish the change.** Implement the smallest change that achieves the user's
   goal. Create a feature branch first if on the default branch. If a Linear
   issue is linked, move it to `In Progress`.
2. **Prove it.** Gather direct proof for every change (see "Proof").
3. **Review it.** Run `review-loop` (independent cross-model local review using
   the active routing profile). Fix real findings and prove every fix.
4. **File the PR** with `file-pr`. Rebase onto the latest default branch first.
   Include the Verification proof and any Linear issue reference.
5. **Babysit the PR** with `babysit-pr`. Fix CI failures and real review
   comments; prove each fix before pushing.
6. **Merge** once the merge gate passes.
7. **Update Linear & clean up.** If linked to a Linear issue, move it to `Done`
   with the PR link, merge commit SHA, and proof summary (delegate to `Clerk`
   if your harness lacks Linear write tools). Clean up merged branches.
8. **Report** in your final message: PR link, merge commit, proof, review-loop
   outcome, Linear status, and every decision made on the user's behalf.

Stay active from step 1 to step 8. Do not end your turn while checks are pending
without registering the watcher from `babysit-pr` (`watch_pull_request` in T3
Code, `pr-wait` elsewhere). If you stop before merging, call
`unwatch_pull_request` first.

## Proof

Proof is direct evidence observed in this session:
- Reproduce the original bug, apply the fix, and verify the reproduction passes.
- Run the repository's relevant checks (lint, typecheck, focused/required tests).
- Proof does not require committing low-value permanent tests: a throwaway repro
  test that fails before and passes after is valid proof; delete it before
  committing unless it clears the repo's testing bar. Record ephemeral proof in
  the PR Verification note (`Tests kept: none` is fine).
- For UI/runtime changes, run the app and verify the real surface; mocked unit
  tests alone do not prove user-facing behavior.

If you cannot prove the change, you do not have full confidence — ask the user.

## Merge gate

All of these must hold on the latest commit before merging:
- Direct proof covers every change in the diff.
- `review-loop` reached approval on the current behavior diff.
- Required CI checks (if configured) are green; if the repo has no remote CI,
  local checks cover the diff.
- No unresolved human review requests changes, and any active bot's real
  findings are fixed or dismissed with a written reason.
- Branch is up to date with the default branch and GitHub reports it mergeable.

Merge using the repository's standard method (never use `--admin` or bypass
branch protection).

## Asking the user

Only stop to ask when truly blocked:
- You cannot prove the change.
- The merge gate cannot pass and you cannot fix the blocker.
- Next step is outside this grant (production mutations, data deletion, closing
  another PR, force-pushing another branch, or ambiguous product intent).
- Another PR makes this one obsolete.

Use the harness's question tool if available; otherwise leave the PR open and
unmerged, unwatch it, and lead your final message with the question and your
recommended option.
