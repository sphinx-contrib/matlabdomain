# Non-ASCII folder names are encoded three different ways

Status: needs-triage
Scenarios: CH-ANCHORS-02, CH-ANCHORS-03, CH-ANCHORS-07

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`données/` is `~C3~A9` in stable-address file names and `objects.inv`, `%C3%A9` in the redirect target, and the raw `é` in `objects.inv` when stable addresses are off; the anchor id is the raw name.

## Why it may be wrong

Possibly consistent by design; recorded so the spec can state one rule.

## Comments
