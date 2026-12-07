---
name: catch-up
description: >-
  Re-enter an old thread with minimal cognitive load: drop and clean up
  obsolete work, or modernize it and give a 15-second ELI5. Trigger when the
  user says "catch up" or "catch me up".
---

# Catch Up

Get the user back into flow on an aging thread, or clear it cleanly if the work
is obsolete.

A "catch up" request authorizes closing this thread's own obsolete PRs/issues,
posting a teammate handoff comment if superseded, rebasing with
`--force-with-lease`, cleaning up task-started resources, and settling the
thread on `DROP`. Never merge or close someone else's PR. Use
`leaving-pr-comments` for every GitHub comment.

## 1. Check whether the work is still needed

Fetch latest `origin` and verify against live GitHub, Linear (if linked), and
the current default branch:
- Was our PR already merged or closed?
- Does the problem still exist on the default branch?
- Did another merged or further-along PR already solve it?
- Is it still worth the user's attention?

Pick **`DROP`** only when evidence is clear. Pick **`CONTINUE`** when still
needed or borderline.

## 2A. DROP — close, clean up, settle

1. **Close:** close this thread's open PR(s) and obsolete issues we opened with
   a one-line reason. If closing in favor of a teammate's *open* PR, leave the
   shared issue open for their PR to close. Update Linear if linked.
2. **Notify:** if superseded by a teammate's open PR, leave a short note on
   their PR linking ours and asking them to flag if theirs will not merge.
3. **Clean up:** stop task-started processes/resources strictly by recorded
   handle (task ID, verified PID, temp branch/worktree). Never kill by port or
   broad process name. Leave user-owned dirty worktree edits untouched and note
   them. In T3 Code, call `unwatch_pull_request` if watching.
4. **Settle:** once closes and comments succeed, call `t3_thread_organize`
   with `settle` as the final tool call in T3 Code and post a brief receipt.

## 2B. CONTINUE — modernize and ELI5

1. **Modernize:**
   - Check base-branch changes since divergence for conceptual conflicts.
   - If the goal still holds but the implementation no longer fits, stop before
     pushing and describe the smallest credible rewrite in the ELI5.
   - Otherwise rebase onto freshly fetched base (using a disposable worktree if
     the active one has uncommitted user edits), verify with `git range-diff`,
     run focused checks (max 1 heavy local build at a time), and push with
     `--force-with-lease`.
2. **ELI5 (15-second scan):** leave the thread unsettled and summarize concisely:
   - **What this is:** one sentence on the problem and why it still matters.
   - **Where it's at:** PR/Linear link, what's built, rebase/rework status, and
     live CI/review state.
   - **What's left:** 1–3 concrete blockers or remaining tasks.
   - **Next step:** one concrete action or single decision, recommendation first.
