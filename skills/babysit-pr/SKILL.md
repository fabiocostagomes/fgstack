---
name: babysit-pr
description: >-
  Monitor a pull request through CI checks, merge state, and review comments.
  Trigger when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

Watch a PR until CI checks pass and the branch is clean and mergeable. Do not
require external paid review bots unless a repository's own branch protection
requires one; local `review-loop` is the primary code-review gate.

## 1. Waiting (never hand-roll polling loops)

Never write a custom polling loop or `sleep` loop. Use one watcher per PR:
- **In T3 Code:** `watch_pull_request`
- **Everywhere else:** `scripts/pr-wait` from this skill directory (use its
  absolute path)

Never run both watchers on the same PR — all watchers share one GitHub rate limit.

### In T3 Code: `watch_pull_request`

Handle existing checks and comments first. Then call `watch_pull_request` and
end your turn so T3 wakes you on real changes (check failure/pass, comments,
reviews, or branch conflicts).

- **Only the parent thread that owns the PR watches it.** Delegated child tasks
  must never call `watch_pull_request`.
- **A wake is news, not permission to merge.** Re-verify the merge gate yourself.
- **Unwatch before handoff.** Before stopping (ready, blocked, or asking the
  user), call `unwatch_pull_request`. Merging or closing ends the watch
  automatically.
- **Repos without remote CI:** if the PR has zero configured CI checks and zero
  pending check runs, do not wait indefinitely — confirm mergeability, clean
  comments, and local proof + `review-loop`, then proceed.
- **Rate-limit recovery:** if watching stops because GitHub could not be read,
  check `gh api rate_limit --jq .resources.graphql` before retrying. Never
  re-watch in a tight loop.

### Everywhere else: `scripts/pr-wait`

```bash
pr-wait <pr> [--repo owner/name] [--until ready|green|any-change] [--wait-bot <name>]
```

It prints one line per real event. Exit codes:
- `0`: target condition met or PR merged.
- `1`: action needed (required check failed, `DIRTY` conflict, unresolved
  threads, `BEHIND` branch, PR closed, or GitHub unreachable).
- `2`: invalid arguments or another watcher already holds the lock for this PR.

Modes:
- `ready` *(default)*: CI checks green (or confirmed no CI configured after the
  grace window), zero unresolved review threads, and merge state not `BEHIND`
  or `DIRTY`. Does **not** require Greptile, Macroscope, or any external review
  bot unless `--wait-bot <name>` is explicitly passed.
- `green`: CI checks green only (ignores unresolved threads and `BEHIND`).
- `any-change`: exit on the first new event.

With either watcher, stay quiet when nothing needs action. Never post filler
"still waiting" messages.

## 2. GitHub rate limits

`gh pr create`, `gh pr view`, and `gh pr checks` use GraphQL. When GraphQL is
exhausted, REST has a separate quota:
- PR metadata: `gh api repos/<owner>/<repo>/pulls/<n>`
- Check runs: `gh api repos/<owner>/<repo>/commits/<sha>/check-runs`

## 3. Handling reviews & CI failures

- Only act on checks and comments newer than the latest push.
- Verify every human or bot finding against the actual source code before
  editing. Distinguish real repo failures from infrastructure flakes.
- Fix real bugs in the intended case, prove each fix locally, and keep new
  permanent tests only if they clear the repo's testing bar.
- For false positives or out-of-scope nits, reply with a concise written reason
  (using `leaving-pr-comments`) and resolve the thread.
- Fight scope creep: prefer deleting or narrowing code over piling on defensive
  layers during review rounds.

## 4. Base branch & merging

Keep an eye on `main` (or the PR's base branch):
- `watch_pull_request` reports conflicts (`DIRTY`) but not `BEHIND` — check
  `mergeStateStatus` yourself before declaring a PR ready or merging.
- Rebase onto latest base and push with `--force-with-lease` when `DIRTY`,
  `BEHIND`, or when new base commits overlap this PR's files.
- If an overlapping PR makes this PR obsolete, stop watching and ask the user
  before closing (unless closure was explicitly authorized).
- Merge **only** when the user explicitly authorized merging (e.g., `full-send`);
  otherwise report that the PR is ready and unwatch it.
