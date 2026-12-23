# 01: Warn on a dead fragment link in a Markdown sidecar doc

Status: needs-triage

## What

In a Markdown **sidecar doc**, a link that is only a fragment (`[x](#/tools/f.m)`, or MyST's usual `[y](#geom.scale)`) points at the sidecar doc's own headings. When no heading has that id, the link is dead, and nothing warns.

Proposed: warn when a fragment-only link in a sidecar doc matches no heading of the doc, with the hint to write a role or a relative link (`[scale](scale.m)`).

Until then, [the lookup rules](../../1.0-open-issues/lookup-rules.md) list it in section 11 as a known issue to document. Add `Known issue: yes` here when the PR that brings the rules adds its entry to `docs/reference/known-issues.rst`.

## Source

Decided "after" in the grilling of the lookup rules on 2026-12-22 (Q57), from [the fourth review](../../1.0-open-issues/sources/lookup-rules-review-4.md), finding R2.
