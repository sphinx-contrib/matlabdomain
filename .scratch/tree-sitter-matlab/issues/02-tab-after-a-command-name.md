# 02: A tab after a command's name is a syntax error

Status: done

A defect of the parser tree-sitter-matlab, 1.3.4 and 1.3.5, found by the gauntlet in `test/test_convert_event.m` of fieldtrip, one file of about 24,000. Number 01 of this folder is on PR 22's branch (the dotted method signature).

## What happens

A command written with a tab between its name and its argument is read as an error:

```matlab
if false
  edit<tab>artifact2boolvec.m
end
```

A file that an auto directive documents gets `mat.invalid_matlab` for it, though it is valid. With a space, or a space and a tab, the parser reads it right. MATLAB R2026b runs a script with `format<tab>long` ([checks 8](../../../tests/matlab_runs/matlab-checks-8.md), section 6).

## What to do, before 1.0.0

- [x] An entry in `docs/reference/known-issues.rst`, labelled `.. _known-issue-tree-sitter-matlab-02:`: what the user sees, and to write a space in place of the tab. In the same commit, the mark `Known issue: yes` goes below the `Status:` line of this file: `tests/test_documentation.py` compares the two.
- [x] The report upstream, below, is posted by the maintainer or with their word, and linked from the entry.
- [x] No workaround in matlabdomain.

It is done when a release of tree-sitter-matlab that reads the tab is pinned; the entry then goes.

## The report

Posted on 2026-12-24 as [acristoffers/tree-sitter-matlab#184](https://github.com/acristoffers/tree-sitter-matlab/issues/184). The fix is the commit `6920003` of [acristoffers/tree-sitter-matlab#183](https://github.com/acristoffers/tree-sitter-matlab/pull/183), which also has the fix for a `%{` after code ([acristoffers/tree-sitter-matlab#182](https://github.com/acristoffers/tree-sitter-matlab/issues/182)).

## Source

Decided "before" in the grilling of [ticket 08 of 1.0-open-issues](../../1.0-open-issues/issues/08-rows-h-i-and-j.md) on 2026-12-23 (triage row J10).

## Comments

2026-12-25, [#424](https://github.com/sphinx-contrib/matlabdomain/pull/424): done. tree-sitter-matlab 1.3.6 (2026-12-25) has the fix, and the pin is raised to it. `edit<tab>f.m` gives no warning, and the entry in the known issues is gone.
