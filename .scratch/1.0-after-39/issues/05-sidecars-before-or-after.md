# 05: Sidecars 01 and 02: before or after 1.0.0

Type: grilling
Status: resolved

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

Do [sidecars 01](../../sidecars/issues/01-warn-on-dead-fragment-links.md) (warn on a dead link in a sidecar doc) and [sidecars 02](../../sidecars/issues/02-which-page-a-link-goes-to.md) (which page a link to a sidecar doc goes to) land before 1.0.0 or after? Both were decided "after" on 2026-12-22 and 2026-12-23; the question is whether that still holds. For one that joins: what it builds, and where it goes in the draft order.

## Sources

- Triage rows B5 and D1 of [1.0-open-issues](../../1.0-open-issues/triage.md); tickets 04 and 06 there.

## Answer

Decided by the maintainer on 2026-12-31: both stay **after 1.0.0**, as decided on 2026-12-22 and 2026-12-23.

- **Sidecars 01 (warn on a dead link in a sidecar doc): after.** No project has sidecar docs yet, as they are new in 1.0; `known-issue-sidecars-01` gives the way round (a role, or a relative link to the file). A warning added in 1.x can fail a `-W` build that passed, as Sphinx's own new warnings do; the link it finds is dead either way.
- **Sidecars 02 (which page a link to a sidecar doc goes to): after.** A sidecar doc has no entry in `objects.inv`, so a later rule breaks no other project; the rule or `:no-index:` is still open. Until then a link goes to the first page by name, often the API page.
- **The `mat.duplicate` advice becomes a known issue for 1.0.0.** `scmd apidoc` renders every sidecar doc on an API page, so a sidecar doc a person also renders on a page of their own gives `mat.duplicate` for each object it describes by hand, with advice that cannot be followed: the common case of 02, not a rare one. [The README and the docs site for four readers](../../1.0-stack/issues/30-pr-52-docs-for-four-readers.md) writes the entry `known-issue-sidecars-02` (what the user sees; render the sidecar doc only on its API page, or put `:no-index:` on the description and describe the object elsewhere) and sets `Known issue: yes` on sidecars 02 in the same commit, as `tests/test_documentation.py` checks the two together. The warning's text is fixed with 02, after.
- **Both stay `needs-triage`** in `.scratch/sidecars/`: 01 has its question of a relative URL to a file served beside the HTML, 02 its rule or `:no-index:`. The "Out of scope" line of [the spec](../../1.0-stack/spec.md) keeps them.
- **The one way back in** before 1.0.0: [the grilling of the first round on real projects](13-testing-on-real-projects-first-round.md), if a site shows either problem.

No new term and no ADR: an "after" that can be undone is not hard to reverse.
