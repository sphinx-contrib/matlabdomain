# 02: Which page a link to a sidecar doc goes to

Status: needs-triage

## What

A **sidecar doc** may be rendered on several pages. Its **chosen description** is the one on the first page, in the order of the page names, and the author cannot choose another.

The common case: `scmd apidoc` renders every sidecar doc on an **API page**, and a person renders one on a page of their own. With `notes.rst` on `api/global` and on `guide/start`, `` :mat:sidecar:`notes.rst` `` links to `api/global`, only because `a` comes before `g`.

Proposed: a page that a person wrote wins over an API page; among pages of one kind, the first by name, as today. There is no option to learn.

The alternative, triage row D1: `:no-index:` on `mat:autosidecar`. It solves less. On the person's page it only confirms that the API page wins, and on the API page it would have to be written by `scmd apidoc`. If it is wanted beside the rule, decide what it covers: only the target of links to the sidecar doc, or also the labels and described objects inside it, which give duplicate warnings of their own when the sidecar doc is rendered twice.

Either can come after 1.0.0 without a break for other projects: a sidecar doc has no entry in `objects.inv`.

## Also here: advice that cannot be followed

A sidecar doc that describes an object by hand (`.. mat:function:: handmade(a)`) and is rendered twice, on one page or on two, gives `mat.duplicate` for that object:

```text
src/notes.rst:11: WARNING: duplicate object description of handmade, other instance in src/notes.rst:11, use :no-index: for one of them [mat.duplicate]
```

Both places are the same line of the same file, so "one of them" does not exist, and `:no-index:` there removes both. The advice should be to render the sidecar doc once, or to put `:no-index:` on the description and describe the object elsewhere.

## Source

Triage row D1, decided "after" by [ticket 06 of 1.0-open-issues](../../1.0-open-issues/issues/06-rows-d-and-e.md) on 2026-12-23. The runs are in [checks 7](../../1.0-open-issues/sources/matlab-checks-7.md), section 5. The first question came from the review of sphinx-contrib/matlabdomain#393.
Kept "after" on 2026-12-31 by [ticket 05 of the map after PR 39](../../1.0-after-39/issues/05-sidecars-before-or-after.md); only a finding of [the site to look at, first round](../../1.0-stack/issues/18-pr-40-look-site-first-round.md) can bring it before 1.0.0 (until 2027-01-01, the grilling of the first round on real projects). The advice that cannot be followed becomes a known issue for 1.0.0: [the docs ticket](../../1.0-stack/issues/30-pr-52-docs-for-four-readers.md) writes `known-issue-sidecars-02` and sets `Known issue: yes` here, in one commit.
