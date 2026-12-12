# A property default with ... continuations is not shortened

Status: needs-triage
Scenarios: CH-CLASS-02

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

A default written over lines with `...` keeps every line, joined by long runs of spaces (`= {             'a', 1;             'b', 2}`); one over three lines without `...` is cut to `[1 2 ... 5 6]`.

## Why it may be wrong

`docs/reference/configuration.rst` describes the shortening for every long default.

## Comments
