# 22: PR 44: myst-parser 5.2 is the oldest supported release

**What to build:** the `markdown` extra and every other place that names it require `myst-parser>=5.2,<6`, and the code, tests and docs that exist only for myst-parser 4.0 to 5.1 go. Two MyST defects that matlabdomain works around or documents are fixed in 5.2: [MyST-Parser #1249](https://github.com/executablebooks/MyST-Parser/issues/1249) (`{eval-rst}` with `.. include::` gives later warnings the wrong file and line; LOC-2) and [MyST-Parser #1165](https://github.com/executablebooks/MyST-Parser/issues/1165) (a line in a file read by `{include}` is one too high; LOC-3). Added by the maintainer on 2026-12-31; the floor is `>=5.2`, not `>=5.2.1`, by his choice.

Blocked by: nothing. It comes after [the two folders](21-pr-43-two-folders.md), which also change `quickstart/write.md`, `docs/user-guide/sidecars.rst` and the CH-QSTART-01 snapshot.

In the stack it follows PR 43, as every PR is stacked on the one before; the ticket named is the one that really gates it.

Status: ready-for-agent

**Branch:** `1.0-pr-44-myst-parser-5-2-floor`. The order of the stack and what holds for all of it are in [the spec](../spec.md).

**Modules and their specs:** [`sidecars`](../../../sphinxcontrib/matlab/sidecars.md), [`quickstart.write`](../../../sphinxcontrib/matlab/quickstart/write.md).

## What 5.2 supports

Checked on 2026-12-31 against PyPI and MyST-Parser's repository at the tags `v5.2.0` and `v5.2.1`:

- **Declared** by 5.2.0 (2026-11-10) and 5.2.1 (2026-12-17): Python `>=3.11`, `sphinx>=8,<10`, `docutils>=0.20,<0.24`. 5.0 and 5.1 declared the same Python and Sphinx, so the new floor drops no Python and no Sphinx that matlabdomain supports. 5.2.1 raises markdown-it-py to `~=4.4` and mdit-py-plugins to `~=0.8`, a security fix; 5.2.0 has `~=4.2` and `~=0.7`. Sources: `https://pypi.org/pypi/myst-parser/5.2.0/json`, `.../5.2.1/json`, and `CHANGELOG.md` at `v5.2.1`.
- **Tested by MyST's CI:** Python 3.11 to 3.14 (3.15 from 5.2.1) with Sphinx 8.2 and 9 on Ubuntu, two jobs on Windows, none on macOS; Sphinx master weekly. Sphinx 8.0 and 8.1 and Python 3.16 are declared but never tested there, so this repository's min job (Python 3.11, Sphinx 8.0) is the only test of that pairing.
- **Resolved** with this repository's dependencies, with `uv pip compile`, on every combination of `tests.yml`: the min job (lowest-direct) gets Sphinx 8.0.0, myst-parser 5.2.0, docutils 0.21.2; the others get Sphinx 8.2.3 to 9.2.0 with myst-parser 5.2.1.
- **Known, not new:** every 5.x caps Sphinx at `<10`, while matlabdomain has no upper bound. With the `markdown` extra, Sphinx stays at 9.x until a MyST release allows 10.

## What changes

- **The requirement,** `myst-parser>=4,<6` to `myst-parser>=5.2,<6`, in: `pyproject.toml` (the `markdown` extra and the `docs` group), `uv.lock`, `.pre-commit-config.yaml` (the pyright dependencies), `quickstart/write.py` and its spec `quickstart/write.md` (`requirements`), the test row in `tests/test_quickstart_write.py`, and the snapshots of CH-QSTART-01, 02, 03, 04 and 06 that print it.
- **`sidecars.SidecarRenderer.render_restructuredtext` goes:** myst-parser 5.2 binds the `{eval-rst}` block's own line lookup itself (#1249). The LOC-2 scenario (CH-SIDECAR-04) must still pass on the min job, which runs 5.2.0; if it does not, the method stays and its docstring names #1249.
- **The tests:** CH-SIDECAR-05 is no longer skipped, and its note goes from `test_ch_sidecar.py` and `tests/characterization/README.md`; the replacement of `refid` by `refuri` in CH-SIDECAR-07, for myst-parser before 5, goes.
- **The texts:** `sidecars.md` (the exception "before myst-parser 5.2" in its list, the paragraph of LOC-2 and LOC-3, the CH-SIDECAR-05 row), `docs/user-guide/sidecars.rst` (the sentence "Before myst-parser 5.2, …"), `docs/getting-started/installation.rst` ("myst-parser 4 or 5" becomes 5.2 or later 5.x), and `docs/CHANGES.rst`: the `markdown` extra needs myst-parser 5.2.

## Acceptance criteria

- [ ] No file outside `.scratch/` names `myst-parser>=4` or a release before 5.2 as supported.
- [ ] `render_restructuredtext` is gone, or kept with the reason it is still needed on 5.2.0.
- [ ] CH-SIDECAR-04, 05 and 07 pass, unskipped, on the min job (myst-parser 5.2.0) and on the latest.
- [ ] The CH-QSTART snapshots and the `requirements` test print `myst-parser>=5.2,<6`.

For every PR of the stack:

- [ ] After the merge `1.0-rc` is consistent: the code, the specs, the docs, the snapshots, the skills, the import contracts, the architecture page and the release notes say the same, and no text advises a setting that is gone.

## Comments

- 2027-01-01: branch `1.0-pr-44-myst-parser-5-2-floor`, from PR 43 (#447), whose first round is running. No PR of the stack merged since PR 43 started, so no ticket changes its status.
- 2027-01-01: draft PR [#448](https://github.com/sphinx-contrib/matlabdomain/pull/448). MyST #1249 is fixed in myst-parser 5.2.1, not in 5.2.0: tried with each of Sphinx 8.0.0, 8.2.3 and 9.2.0 and docutils 0.21.2 and 0.23.2, CH-SIDECAR-04 fails on 5.2.0 without `render_restructuredtext`, so the method stays and its docstring names #1249 and 5.2.1. The `refid` of CH-SIDECAR-07 is also of 5.2.0 (5.2.1 keeps a path as `refuri`), not of the releases before 5, so its replacement stays with the comment corrected. MyST #1165 is fixed in 5.2.0: CH-SIDECAR-05 runs unskipped on every job. A floor of `>=5.2.1` would let both go.
