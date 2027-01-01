# 01: Warn on a dead link in a sidecar doc

Status: needs-triage
Known issue: yes

## What

In a Markdown **sidecar doc**, a link that is only a fragment (`[x](#/tools/f.m)`, or MyST's usual `[y](#geom.scale)`) points at the sidecar doc's own headings. When no heading has that id, the link is dead, and nothing warns.

Proposed: warn when a fragment-only link in a sidecar doc matches no heading of the doc, with the hint to write a role or a relative link (`[scale](scale.m)`).

Widened on 2026-12-22 by [ticket 04 of 1.0-open-issues](../../1.0-open-issues/issues/04-rows-a-and-b.md) (triage row B5, CHF-35): in a reST sidecar doc, a link to a file that does not exist (`` `gone <gone.rst>`_ ``) stays `refuri="gone.rst"`, a broken link, and nothing warns, even under `-n`; MyST warns `myst.xref_missing` for the same link in Markdown. matlabdomain already looks at each link of a sidecar doc (a code file links to its description, another file that exists is a download), so it can warn here too. Decide when the work starts whether a relative URL to something served beside the HTML must stay silent.

Until then, [the lookup rules](../../1.0-open-issues/lookup-rules.md) list it in section 11 as a known issue. PR 27 added its entry to `docs/reference/known-issues.rst`, `known-issue-sidecars-01`.

## Source

Decided "after" in the grilling of the lookup rules on 2026-12-22 (Q57), from [the fourth review](../../1.0-open-issues/sources/lookup-rules-review-4.md), finding R2. Widened by ticket 04 (B5).
Kept "after" on 2026-12-31 by [ticket 05 of the map after PR 39](../../1.0-after-39/issues/05-sidecars-before-or-after.md); only a finding of [the site to look at, first round](../../1.0-stack/issues/18-pr-40-look-site-first-round.md) can bring it before 1.0.0 (until 2027-01-01, the grilling of the first round on real projects).
