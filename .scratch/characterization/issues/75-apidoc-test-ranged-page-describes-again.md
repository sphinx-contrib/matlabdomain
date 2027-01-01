# No test fails when a ranged page describes its namespace or folder again

Status: done

Found by the agent review of PR 423 (contract pass, round 1, under "Not from this PR"). The test was missing before that PR too.

## What happens

Only the group's own page describes the namespace or folder: `folder.rst.jinja` has `{%- if part is none %}` before `.. mat:autofolder::`, and `namespace.rst.jinja` has `{%- if namespace and part is none %}` before `.. mat:namespace::`. With `{%- if true %}` and `{%- if namespace %}` in their place, the fast suite passes.

## Why it matters

A build would not show the mistake either. A folder or a namespace may be described on several pages, so nothing warns, and the MATLAB Folder Index then links to the last ranged page and not to the overview page.

## What to do

Hold it in a test that already writes split groups in both groupings, such as `test_pages_that_another_page_size_leaves_are_removed` in `tests/test_apidoc_command.py`: over all pages of a split group, the directive that describes it stands once, on the overview page. Check that the test fails with each of the two changes above.

## Comments

- 2026-12-30: pulled into the stack by the maintainer: [the ticket of the loose ends of `scmd apidoc`](../../1.0-stack/issues/20-pr-42-apidoc-loose-ends.md).
- 2027-01-01: fixed in PR 42, [#446](https://github.com/sphinx-contrib/matlabdomain/pull/446): `test_pages_that_another_page_size_leaves_are_removed` checks, in both groupings, that the directive that describes the group stands once, on the overview page. It fails with each of the two template changes named above.
