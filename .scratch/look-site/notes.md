# Notes of the look, first round

The look site of PR 40 (ticket 18 of `.scratch/1.0-stack/`): `test_slow/look-site/`, served with the command of its README. The agent writes what the maintainer says about each page here, and each problem becomes a `needs-triage` ticket, linked from here.

## Before the look

Written by the agent that built the site, on 2027-01-01, with Sphinx 9.2.0 and Python 3.15 on Linux. The maintainer has not looked yet.

### The warnings of the build

A build from scratch gives 19 warnings. Each is an example that warns on purpose, which its page says, or a finding:

| Page                                                                       | Warning                                                                               | Why                                                                                                      |
| -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `auto/function.rst` (through `src/tools/bad-name.m`)                       | `mat.not_callable`                                                                    | on purpose                                                                                               |
| `auto/function.rst`                                                        | `mat.directive`, a script to `mat:autofunction`                                       | on purpose                                                                                               |
| `auto/class.rst`                                                           | `mat.directive` error, `:noindex: false`                                              | on purpose                                                                                               |
| `auto/method.rst`                                                          | `mat.not_found`, `shapes.Canvas.paint`                                                | on purpose; its advice is [finding 01](issues/01-member-not-found-advice.md)                             |
| `auto/folder.rst`                                                          | `mat.not_found`, `nosuch` in `:members:`                                              | on purpose                                                                                               |
| `auto/folder.rst`                                                          | `mat.not_found`, `tools` without `/`                                                  | on purpose                                                                                               |
| `auto/sidecar.rst`                                                         | `mat.sidecar`, `/tools/missing.md`                                                    | on purpose                                                                                               |
| `roles.rst`                                                                | `ref.func`, `no_such_function`                                                        | on purpose                                                                                               |
| `roles.rst`, `fixes.rst`                                                   | `mat.not_found`, `.area`                                                              | on purpose                                                                                               |
| `features/search-path.rst`                                                 | `mat.not_found` five times: `demo_plot`, `helper`, `tools/scale.m`, `/tools`, `tools` | on purpose                                                                                               |
| `features/signatures.rst`                                                  | `mat.directive`, `->`                                                                 | on purpose                                                                                               |
| `features/hand-written.rst`                                                | `mat.directive`, `.. mat:class:: scale`                                               | on purpose; that the name is still shown is [finding 03](issues/03-refused-directive-shows-signature.md) |
| `features/property-and-method-file.rst` (through `src/plant/@Tank/Tank.m`) | `mat.property_and_method`                                                             | on purpose                                                                                               |
| `fixes.rst`                                                                | `mat.duplicate`, `spread`                                                             | on purpose (CHF-18)                                                                                      |

### What the agent saw on the pages

- [Finding 02](issues/02-shadowed-file-role-text.md): a role to the shadowed `/extra/scale.m` shows `scale()`, the text of the link to `/tools/scale.m`.
- The function `/tools/bad-name.m` shows `/tools/bad-name.m()`. `domain.md` says so ("the function `/bad-name.m` shows `/bad-name.m()`"); it may look odd to a reader.
- Help in plain MATLAB style (`Inputs:` and indented lines) renders as a definition list whose items run together. The parser of argument sections, PR 48 (ticket 26), is for this.
- After a `.m` file changed, `sphinx-autobuild` rebuilt both pages that show it (`features/help-text.rst` and `fixes.rst`). No page stayed stale.
- A namespace's `:synopsis:` is not shown as text on the page, as for Python's `py:module`; it is in the folder index.

## The look

Waits for the maintainer.
