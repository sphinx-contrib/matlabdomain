# A reST link to a missing file in a sidecar doc is silent, even under -n

Status: needs-triage
Scenarios: CH-SIDECAR-07

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

`` `gone <gone.rst>`_ `` stays `refuri="gone.rst"`, a broken link in HTML; the Markdown equivalent warns `myst.xref_missing`.

## Why it may be wrong

The user guide's "the document's parser decides" may cover this; recorded for a decision.

## Comments
