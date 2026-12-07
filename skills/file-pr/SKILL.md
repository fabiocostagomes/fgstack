---
name: file-pr
description: >-
  File a concise, problem-first pull request with verification proof and
  optional Linear issue link. Trigger when the user asks to file, open, or
  create a PR.
---

# File PR

Before filing, check whether an open PR for this branch already exists. Review
the diff locally against the base branch (usually `origin/main`) to confirm
its contents match the goal and contain no stray files.

## Title

PR titles often become squash-merge commit messages, so follow the repository's
conventions (check recent merged PRs and Git log). Prefer a concise,
human-readable title that states why the change matters:

- Bad: `perf(server): negotiate permessage-deflate on the websocket`
- Good: `perf(server): cut websocket frame size by 70%+ with gzipping`

## Description

Lead with a plain-language explanation of the **problem** from the user's
request, followed by a brief summary of the **solution**. Do not open with an
inventory of touched functions or files.

Include these concise sections:

1. **Problem & solution** (2–4 sentences max).
2. **Linear** (when an issue applies): `Linear: <ISSUE-KEY>` (or link).
3. **Verification**: state how you proved the change (exact test/build output,
   repro command, temporary test cleaned up, or visual check). If no permanent
   test cleared the repo's bar, write `Tests kept: none` alongside the proof.
4. **Review note** (if `review-loop` or `council` ran): include the review
   summary line or council table right above the footer.
5. **Footer**: end with the human-readable model name(s) and harness that made
   the changes, e.g. `Created with <model> in <harness>.` Include subagent
   models that wrote code. Use the human-readable name from runtime info or
   model catalog rather than a raw slug. Never substitute another model's name.

## Safety check before submitting

Inspect the title, body, quotes, and attachments to ensure zero secrets, API
keys, tokens, local absolute paths from private routing files, or private
workspace billing details leak into GitHub.

## Creating the PR

Open a real PR rather than a draft so CI runs immediately.
If `gh pr create` fails due to a GraphQL rate limit, fall back to REST:

```bash
gh api repos/<owner>/<repo>/pulls \
  -f title="..." -f head="<branch>" -f base="<base>" -F body=@<file>
```

If the user also asked to monitor or babysit the PR, continue with `babysit-pr`.
Do not post follow-up PR comments unless requested; when commenting, use
`leaving-pr-comments`.
