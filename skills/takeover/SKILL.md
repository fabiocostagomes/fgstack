---
name: takeover
description: >-
  Take over an existing PR, branch, or agent thread and finish the original
  goal while preserving contributor credit. Trigger when the user asks to take
  over a PR, branch, or thread.
---

# Takeover

Take ownership of finishing the original goal while preserving original
contributors' credit. Do not defend an implementation merely because a previous
agent wrote it.

## 1. Ground truth from source

Read the source PR, branch, or thread (including review findings and later user
corrections). Resolve the handoff to the live code, current head SHA, and any
uncommitted edits. Treat handoff summaries as context, not proof.

## 2. Preserve authorship & credit

- For a replacement PR, import the original commits onto a new branch and layer
  your fixes on top. Honor an explicitly requested in-place or stacked
  continuation instead.
- Preserve Git authorship and existing `Co-authored-by:` trailers using
  verified identities (never guessed emails). Credit original contributors and
  link the source PR in the description. Model attribution never replaces human
  contributor credit.
- Do not overwrite unrelated work or close/modify the original PR without
  permission.

## 3. Modernize, verify, and ship

1. Use `modernize` to update the continuation against the current base branch
   and architecture.
2. Simplify or rework what is needed to finish the original goal without
   expanding scope. Recheck the source PR in case it progressed.
3. Independently verify the original failure and real user workflows (max 1
   heavy local build at a time). State anything that could not be verified.
4. Run `review-loop` before opening or updating the PR.
5. Use `file-pr` to open/update the PR (linking Linear if applicable), then
   `babysit-pr` through CI. Use `leaving-pr-comments` for any GitHub replies.

Report what you inherited, what you changed, how you proved it, how credit was
preserved, and any remaining decision.
