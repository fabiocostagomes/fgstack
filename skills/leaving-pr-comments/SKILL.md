---
name: leaving-pr-comments
description: >-
  Format every agent-authored comment posted on GitHub on the user's behalf.
  Use automatically whenever posting PR comments, reviews, or thread replies.
---

# Leaving PR Comments

Prefix every agent-authored comment left on the user's behalf with this GitHub
note callout:

```md
> [!NOTE]
> 🤖 **<model> responding on behalf of <user>**

Actual comment starts here.
```

Use the human-readable name of the model that wrote the comment (from runtime
info or the model catalog) and the user's name or GitHub login. If the harness
does not expose a model name, use the harness name alone — never guess or
substitute another model's name.

Before posting, inspect the entire comment (including quotes and attachments)
for secrets, tokens, private paths, or personal routing/billing details.

## Formatting rules

- Keep the attribution inside the `> [!NOTE]` callout and the actual message
  outside it.
- The attribution line must start with the robot emoji (`🤖`).
- Do not add a horizontal rule, extra heading, signature footer, or second
  attribution.
- Apply to top-level PR comments, inline review comments, replies to bots or
  reviewers, and written reasons before resolving threads.
- Do NOT apply to PR descriptions, commit messages, or verbatim text the user
  explicitly asked to post unattributed.

## Style

- Lead with the conclusion.
- Cite concrete code (`file:line`), behavior, check output, or reproduction.
- Stay concise; skip filler, canned thanks, and status narration.
- Distinguish observed facts from judgment.

After posting, verify GitHub returned the comment URL. Only resolve a review
thread after its reply succeeded.
