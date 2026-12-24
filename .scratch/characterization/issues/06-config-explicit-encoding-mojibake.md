# An explicit matlab_src_encoding decodes a UTF-8 file silently as mojibake

Status: done
Scenarios: CH-CONFIG-11

A suspected defect, found while building the characterization suite of `big-update` (branch `big-update-characterize`, `tests/characterization/`); the scenarios above snapshot it as it is.

## What happens

With `matlab_src_encoding = "latin-1"` a valid UTF-8 file shows "CafÃ©" and nothing warns.

## Why it may be wrong

Probably by design (the codec decodes without error); recorded for a decision.

## Comments

Triage 2026-12-12 (planning session; the maintainer may revise): intended. The user chose the codec, and latin-1 cannot fail to decode; the docs say so.

2026-12-24: done with PR 25 of the stack. `matlab_src_fallback_encoding` replaces the setting, and a file that is valid UTF-8 is read as UTF-8 whatever it says. CH-CONFIG-11 shows "Café" with `latin-1`.
