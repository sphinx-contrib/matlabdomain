# Notes of the look, first round

The look site of PR 40 (ticket 18 of `.scratch/1.0-stack/`): `test_slow/look-site/`, served with the command of its README. The agent writes what the maintainer says about each page here, and each problem becomes a `needs-triage` ticket, linked from here.

## Before the look

Written by the agent that built the site, on 2027-01-01, with Sphinx 9.2.0 and Python 3.15 on Linux. The classes and functions of `src/` were run in MATLAB R2026b; each loads or runs, but where a page means it to fail (`bad-name.m`, `Secret.m`). The maintainer has not looked yet.

### The warnings of the build

A build from scratch gives 29 warnings. Each is an example that warns on purpose, which its page says, or a finding:

| Page                                                                       | Warning                                                                      | Why                                                                                                               |
| -------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `auto/function.rst` (through `src/tools/bad-name.m`)                       | `mat.not_callable`                                                           | on purpose                                                                                                        |
| `auto/function.rst`                                                        | `mat.directive`, a script to `mat:autofunction`                              | on purpose                                                                                                        |
| `auto/class.rst` (through `src/tools/private/Secret.m`)                    | `mat.not_callable`, a class in a private folder                              | on purpose                                                                                                        |
| `auto/class.rst`                                                           | `mat.directive` error, `:noindex: false`                                     | on purpose                                                                                                        |
| `auto/method.rst`                                                          | `mat.not_found`, `shapes.Canvas.paint`                                       | on purpose; its advice is [finding 01](issues/01-member-not-found-advice.md)                                      |
| `auto/folder.rst`                                                          | `mat.not_found`, `nosuch` in `:members:`                                     | on purpose                                                                                                        |
| `auto/folder.rst`                                                          | `mat.not_found`, `tools` without `/`                                         | on purpose                                                                                                        |
| `auto/sidecar.rst`                                                         | `mat.sidecar`, `/tools/missing.md`                                           | on purpose                                                                                                        |
| `roles.rst`                                                                | `ref.func`, `no_such_function`                                               | on purpose                                                                                                        |
| `roles.rst`, `fixes.rst`                                                   | `mat.not_found`, `.area`, twice                                              | on purpose                                                                                                        |
| `features/paths.rst`                                                       | `ref.func`, `./stats.m` after the content that set the current folder        | on purpose                                                                                                        |
| `features/search-path.rst`                                                 | `mat.not_found` four times: `demo_plot`, `helper`, `tools/scale.m`, `/tools` | on purpose                                                                                                        |
| `features/search-path.rst` and `src/extra/norm2.m`                         | `mat.undescribed`, `norm2`, twice                                            | on purpose                                                                                                        |
| `features/signatures.rst`                                                  | `mat.directive`, `->`                                                        | on purpose                                                                                                        |
| `features/help-text.rst` (through `src/help_styles/bad_markup.m`)          | docutils, emphasis not closed                                                | on purpose                                                                                                        |
| `features/auto-link.rst` (through `src/help_styles/auto_linked.m`)         | `mat.off_path`, `demo_plot`                                                  | on purpose                                                                                                        |
| `features/hand-written.rst`                                                | `mat.not_found`, `/tools/nothing.m`                                          | on purpose; that the path is still shown is [finding 03](issues/03-refused-directive-shows-signature.md)          |
| `features/hand-written.rst`                                                | `mat.directive`, `.. mat:class:: scale`                                      | on purpose; that the name is still shown is [finding 03](issues/03-refused-directive-shows-signature.md)          |
| `features/property-and-method-file.rst` (through `src/plant/@Tank/Tank.m`) | `mat.property_and_method`                                                    | on purpose                                                                                                        |
| `fixes.rst`                                                                | `ref.func` and `mat.not_found`, the `draft_idea` that is left out            | on purpose (Issue 271)                                                                                            |
| `fixes.rst`                                                                | `mat.duplicate`, `old_scale`                                                 | on purpose (CHF-18)                                                                                               |
| `fixes.rst`                                                                | `ref.func`, `../plant/nothing.m`                                             | on purpose (CHF-09)                                                                                               |
| `fixes.rst`                                                                | `mat.not_found`, `.. mat:folder:: shapes`                                    | on purpose (CHF-36); that the name is still shown is [finding 03](issues/03-refused-directive-shows-signature.md) |

### What the agent saw on the pages

- [Finding 02](issues/02-shadowed-file-role-text.md): a role to the shadowed `/extra/scale.m` shows `scale()`, the text of the link to `/tools/scale.m`. Roles to the off-path `/examples/demo_plot.m` and the private `/tools/private/helper.m` show `demo_plot` and `helper()`, names that the same build says find nothing.
- The function `/tools/bad-name.m` shows `/tools/bad-name.m()`. `domain.md` says so ("the function `/bad-name.m` shows `/bad-name.m()`"); it may look odd to a reader.
- Help in plain MATLAB style (`Inputs:` and indented lines) renders as a definition list whose items run together. The parser of argument sections, PR 48 (ticket 26), is for this.
- After a `.m` file changed, `sphinx-autobuild` rebuilt both pages that show it (`features/help-text.rst` and `fixes.rst`), tried with `src/help_styles/empty_after_decl.m`. No page stayed stale.
- The ticket asks each fix to say what 0.x did. `docs/CHANGES.rst` says it for a few; the CHF issues record what `big-update` did. `fixes.rst` says which is which, and no 0.x build was run.
- A namespace's `:synopsis:` is not shown as text on the page, as for Python's `py:module`; it is in the folder index.

## The look

Waits for the maintainer.
