# Inline comments

Findings tied to specific lines — the failing call site, a sibling call site the PR left broken — go inline; the verdict stays in the top-level body. Batch all comments into one pending review, then submit once:

```bash
gh pr view <n> --json commits --jq '.commits[-1].oid'   # head commit SHA

gh api repos/:owner/:repo/pulls/<n>/reviews -X POST \
  -f commit_id="<sha>" \
  -f 'comments[][path]=<file>' -F 'comments[][line]=<line>' -f 'comments[][side]=RIGHT' \
  -f 'comments[][body]=<finding>' \
  --jq '{id, state}'    # one comments[][path/line/body] triple per finding; state comes back PENDING

gh api repos/:owner/:repo/pulls/<n>/reviews/<id>/events -X POST \
  -f event="<verdict event: COMMENT|APPROVE|REQUEST_CHANGES>" -f body="<top-level body>"
```

A fenced `suggestion` block in a comment body replaces the cited lines — write it complete and compilable. `-f` takes strings, `-F` takes line numbers.
