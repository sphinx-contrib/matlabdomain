# Adding a conf.py to a folder does not re-read a page with a hand-written mat:autosidecar

Status: ready-for-agent
Scenarios: CH-INCR-05

A known defect of `big-update`, recorded as E2E-F6 before the characterization suite was built (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

After a `conf.py` is added to the folder of a sidecar doc rendered by a hand-written `mat:autosidecar`, an incremental build re-reads no page: the page still renders the sidecar doc and roles to it still link. A clean build of the same project warns that it is not a sidecar doc and renders only the page title.

## Why it may be wrong

An incremental build's output should equal a clean build's.

## Comments
