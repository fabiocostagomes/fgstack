---
name: full-stop
description: >-
  Complete a change through proof, review-loop, PR filing, and CI babysitting,
  then stop with the PR ready for human merge. Trigger when the user says
  "full stop".
---

# Full Stop

Run the same end-to-end workflow as `full-send`, but **stop with the PR open and
ready for the user to merge**. Never merge it.

Read [full-send](../full-send/SKILL.md) and follow its implementation, RAM
safety, proof, `review-loop`, `file-pr`, Linear, and `babysit-pr` rules. An
explicit "full stop" grants the same testing/proof permissions as `full-send`,
but **zero merge permission**. The overrides below always win.

## No merging

You may commit, push, rebase, fix conflicts, and use `--force-with-lease` on
this task's branch. Never merge, enable auto-merge, enqueue in a merge queue,
push directly to the default branch, bypass branch protection, or delegate
merging.

If auto-merge or a merge queue is already enabled on the PR, disable/remove it
before working and verify again before pushing. Report that change.

## Stop at the gate

Use `full-send`'s merge gate as your readiness check, replacing merge with a
clean handoff:
- Fetch the base branch and verify live PR head, base, CI checks, reviews, and
  mergeability. Confirm it is open, not a draft, and not auto-merging.
- If linked to a Linear issue, update/comment with the PR link and proof summary
  (do NOT mark the issue `Done` since the PR is unmerged).
- In T3 Code, call `unwatch_pull_request` before handing off or asking a
  question.

Report the PR link, final head SHA, readiness verdict (`Ready to merge`,
`Waiting for required approval`, or `Blocked`), proof, `review-loop` outcome,
Linear status, and remaining risks. Explicitly confirm the PR remains open and
unmerged.
