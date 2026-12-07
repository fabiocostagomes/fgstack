---
name: review-loop
description: >-
  Run an iterative local cross-model code review before or after opening a PR.
  Trigger when the user says "review loop", "sol loop", or asks for a local
  code review loop.
---

# Review Loop

Make code changes more correct before (or after) filing a pull request using an
independent, read-only cross-model reviewer in a tight loop.

Make the smallest possible changes to resolve real findings. Fight scope creep
and push back with evidence when a finding is out of scope or wrong.

## 1. Resolve routing & reviewer

Resolve routing in this order:
1. Repository `AGENTS.md` or `CLAUDE.md` overrides (if present).
2. Local user routing file at `~/.config/fgstack/routing.md` (if present).
   Match workspace profile via `git rev-parse --git-common-dir` resolved to its
   canonical path (`pwd -P`) so detached worktrees resolve to the real repo root.
3. Fallback defaults via `orchestrator_capabilities` (in T3 Code) or the
   harness's subagent catalog.

Rules for selecting the `Reviewer`:
- Prefer the profile's primary `Reviewer` (typically the latest GPT Sol model
  on the profile's configured provider).
- **Cross-family rule:** do not pick the exact same model family that wrote the
  diff unless the user explicitly requested that model.
- **Cost-safe options:** always apply explicit `target.options` from the
  routing config (e.g., `fastMode: false`, smallest sufficient context window).
- **Risk-based effort:**
  - `medium`: routine UI, docs, mechanical splits/renames, simple scripts.
  - `high`: core business logic, concurrency, persistence, migrations, auth,
    security, or payment/data integrity paths.
- **Quota fallback:** if the chosen reviewer hits a quota or rate limit, cancel
  the failed run cleanly and immediately fall back to the next cross-family
  reviewer in the profile's fallback chain. Never silently block or substitute
  a weaker model without recording the switch in the ledger and final report.

## 2. Budget

- Default: **2–3 rounds** total. Round 1 is full; later rounds check only
  changed code and open findings.
- Extend up to **5 rounds** only for security, permissions, auth, data loss, or
  state/concurrency while a `blocker` or `should` remains open with evidence,
  or when the user asks.
- Stop early when a round returns only `nit`s. Declined nits, comment/doc/format
  tweaks, and deleting/trimming low-value tests need no extra round.
- One reviewer at a time. The reviewer must not start subagents or edit files.
- Keep a ledger: finding ID, severity, outcome, model used, and usage if exposed.

## 3. Scope & pre-check

Run `git status --short`. Do not stash, discard, or include unrelated changes.
Limit review to the change paths if they separate cleanly; otherwise stop and
ask.

Find the base after `git fetch origin`:
- **PR:** `gh pr view <n> --json baseRefName,headRefOid`. Base is
  `git merge-base HEAD origin/<baseRefName>`.
- **Local branch:** `git merge-base HEAD origin/<default-branch>` (or `HEAD`
  for uncommitted changes when there is no remote).

Use one diff command across all rounds. State intent and out-of-scope in 1–2
sentences. Run relevant local checks first (respecting max 1 heavy local build
at a time); do not send broken code to review. Note any pre-existing or skipped
checks in the brief.

## 4. Launch reviewer

In T3 Code, call `orchestrator_capabilities` once per thread before delegating,
then use `delegate_task` every round (`role: "review"`, `mode: "async"`). Every
re-check is a fresh `delegate_task` — never use `t3_thread_send`,
`create_threads`, or `t3_thread_launch` for review.

Do not edit scoped files while review runs. Wait for completion; do not poll.
Timeout, error, or empty reply is never approval.

Round 1 brief (T3 children receive no parent history):

```text
Review only. Do not edit, commit, push, comment on PRs, or start subagents.
Repo: <abs path> | Base: <sha> | Intent: <intent> | Out of scope: <scope>
Checks run: <results>
Inspect: git diff <base> [-- <paths>]; git status --short (read untracked files).
Read surrounding code. Find bugs, broken callers, and mismatches with intent.
Skip style unless it hides a bug. Hold to the smallest change. Flag unneeded
code, defensive guards, or low-value/redundant tests (name the fix: delete,
trim, or fold). Do not ask for permanent tests on rare cases, UI polish, or
nits; ask for a test only when you name the realistic regression and why
existing checks miss it. Other paths, rare edges, minor perf, extra compat: nit.
Severities: blocker = intended case wrong; should = real bug callers will hit; nit = rest.
Reply format:
VERDICT: APPROVE or CHANGES
R1 [blocker|should|nit] <file>:<line> <claim>. Fix: <suggestion>
```

## 5. Answer findings

Verify every finding and severity against the source code yourself:
- **Agree:** apply the smallest fix (prefer deleting/narrowing over adding a
  new lock, cache, helper, or option). Prove the fix (repro, throwaway test, or
  focused suite). Keep a permanent test only if it clears the repo's testing bar.
- **Disagree:** explain why with concrete evidence (`file:line`, test output).
- **Out of scope or nit:** decline in one line and note as optional follow-up.

Update the ledger, re-run covering checks, and check `git diff --shortstat <base>`.

## 6. Next round

Start a new round only if budget remains AND at least one of these holds:
- a `blocker` or `should` is still open or disputed, or
- production/behavior code changed since the last review.

Send a fresh `delegate_task` with the Round 1 brief, the full ledger
(`fixed:` / `disagree:` / `declined:` + evidence), the same base diff command,
and the delta since the previous round. Instruct the reviewer to inspect ONLY
open IDs and changed code, marking each prior ID `resolved` or `still open: <reason>`.

## 7. Stop & ship

- **Agreed:** `APPROVE` on the current behavior diff, zero open `blocker`/`should`,
  and no remaining concern of your own.
- **Stuck:** an item remains disputed after two replies or budget ends. Present
  both sides in 2–3 lines each and let the user decide. Budget end is not approval.

Do not push during the loop. Push after agreement only when asked to push, file,
or ship. When updating a PR description, include above the model/harness footer:

`Reviewed with review-loop: <N> round(s) with <model> (<effort>). Verdict: approved.`

Report: rounds, reviewer model(s) (noting any quota fallback), what changed,
diff size before/after, fixed vs. declined findings with reasons, and whether
changes were pushed.
