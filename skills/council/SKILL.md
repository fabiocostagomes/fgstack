---
name: council
description: >-
  Run a tiered multi-provider review or design audit. Trigger when the user says
  "council" (2 providers by default) or "council --full" / "full council" (3
  providers across 3 model families).
---

# Council

Before an audit, address known issues and run relevant checks so delegates see
the real candidate. If the user wants to discard the current implementation and
explore new directions, skip fixes to code being replaced.

## 1. Choose the tier

- **Default (`council`) — Lightweight tier (2 providers, 1 round by default):**
  For significant PRs, non-trivial design choices, and everyday technical audits
  without draining flat-rate subscriptions.
- **Full (`council --full` / `full council`) — Deep tier (3 providers across 3
  distinct model families):**
  For high-risk architecture, security, database/schema migrations, concurrency
  redesigns, or major refactors.

## 2. Resolve members & routing

Resolve routing in this order:
1. Explicit models named by the user in the current prompt.
2. Repository `AGENTS.md` or `CLAUDE.md` overrides.
3. Local user routing file at `~/.config/fgstack/routing.md` (matching profile
   via canonical `git rev-parse --git-common-dir`).
4. Live `orchestrator_capabilities` discovery (pick 2 or 3 strong models from
   distinct families/providers).

Enforce these selection rules:
- **Distinct families:** never put two models from the same family on the same
  council.
- **Exclude author family:** when reviewing code, exclude the model family that
  authored the diff whenever another configured family is available.
- **Cost-safe options:** always pass explicit `target.options` from the routing
  file (e.g., `fastMode: false`, smallest sufficient context window).
- **Billing boundary:** honor the active profile's provider boundary strictly
  (e.g., work profile routed through its work provider vs. personal profile
  using direct native subscriptions).
- **Quota resilience:** if a member hits a quota/rate limit, cancel it cleanly
  and substitute the next eligible cross-family fallback from the routing config;
  report any substitution transparently. If fewer than the requested tier's
  distinct families are reachable, report it clearly rather than silently
  duplicating a family.

## 3. Run delegates in parallel

In T3 Code, call `orchestrator_capabilities` once per thread, then start all
selected delegates in parallel with `delegate_task` (`role: "review"`,
`mode: "async"`). Elsewhere, use the harness's parallel subagent tools.

Give each delegate the full request, repo path, base diff command, checks run,
and out-of-scope boundaries. Keep review/feedback delegates strictly read-only
and forbid them from spawning subagents.

Do not edit scoped files while any delegate is still reviewing the checkout.
As each result arrives, verify its findings against the code immediately so you
are ready to act as soon as the last delegate finishes.

For code reviews, ask each delegate for:
- A verdict (`APPROVE` or `CHANGES`) and a score out of 10.
- Concrete findings tagged `[blocker|should|nit]` with `file:line`.
- Explicit instruction NOT to deduct points for missing permanent tests on
  narrow fixes, UI polish, or exotic edge cases when verification proof is
  provided, and to flag low-value or redundant new tests.

## 4. Targeted re-check (avoid burning extra rounds)

Synthesize findings, disagreements, and recommended actions across delegates.
- If you apply fixes for real `blocker`/`should` findings, start a **targeted
  re-check**: re-run ONLY the delegate(s) that requested changes (or whose
  flagged area was modified). Do NOT re-run delegates that already approved
  unless the new edits materially changed their area.
- In default 2-provider mode, aim to finish in **1 round** (or 1 targeted
  re-check if blockers were fixed).
- Fight scope creep ruthlessly. Never add speculative helpers or tests solely
  to chase a 10/10 once real bugs are resolved.

## 5. Report results

If the work ends in a pull request, place this table in the PR description
right above the model/harness footer (edit the description if open; do not post
a separate comment). If there is no PR, include it in your final reply.

```markdown
## Council review (default · 2 providers)

Rounds: 2 (targeted re-check on Round 2)

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| GPT-6.2 Sol | 8/10 | 9/10 |
| Claude Sonnet 5.5 | 9/10 | *(approved in R1)* |
```

If a delegate did not provide a numeric score, write `no score` — never invent
one. Note any quota fallback made during the council.
