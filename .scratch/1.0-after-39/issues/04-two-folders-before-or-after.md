# 04: The two folders of `scmd apidoc` and `scmd unlisted-folders`: before or after 1.0.0, and the names

Type: grilling
Status: resolved

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

[scmd-two-folders 01](../../1.0-stack/issues/21-pr-43-two-folders.md) (then in `.scratch/scmd-two-folders/`) has both commands take the Sphinx source folder and the configuration folder apart, as `sphinx-build` does. Its two open points: does it land before 1.0.0, where the interface freezes, or after, with the docs saying meanwhile that the two folders must be the same? And are the names `SPHINX_SOURCE_FOLDER` and `--configuration-folder`, or shorter ones that `GLOSSARY.md` also allows? If before, it becomes a stack ticket and gets its place in the draft order.

## Sources

- The ticket's "Open" list; `GLOSSARY.md` (Sphinx source folder, configuration folder, and their _Avoid_ lines).

## Answer

Decided by the maintainer on 2026-12-31. The decisions are written into [the stack ticket](../../1.0-stack/issues/21-pr-43-two-folders.md), moved from `.scratch/scmd-two-folders/`; this is their gist.

- **Before 1.0.0.** `scmd` has never been released and the interface freezes at 1.0.0; after it the change would break the `Makefile` and `make.bat` of every project that `scmd quickstart` set up. The ticket is `ready-for-agent`, 4th in [the draft order](../../1.0-stack/spec.md), after the loose ends of `scmd apidoc`, which change the same files.
- **A naming rule in `GLOSSARY.md`:** a MATLAB thing, such as a `.m` or `.slx` file, has MATLAB's word; a Sphinx thing has Sphinx's word. So the two folders are now the **configuration directory** (_Avoid_: configuration folder, conf directory, config directory, config folder) and the **Sphinx source directory** (_Avoid_: source directory, source dir, Sphinx source folder; "Sphinx" in front because "source" alone is the MATLAB code here). Both glossaries, their `:term:` links and the test of the shared words changed in this commit; every other use changes in the stack ticket.
- **The interface:** `scmd apidoc SPHINX_SOURCE_DIRECTORY [--conf-dir CONFIGURATION_DIRECTORY]`, and the same for `scmd unlisted-folders`. The positional is required, as `SOURCE_DIR` is in `sphinx-build`, so an old line such as `scmd apidoc --conf-dir docs` gets argparse's usage error and never writes pages from another folder; no guard of its own. The option keeps Sphinx's name `-c/--conf-dir`: the folder of `conf.py` reads well to a user new to Sphinx, and few type it, since it defaults to the Sphinx source directory. The metavars and help lines use the glossary words, not `sphinx-build`'s `SOURCE_DIR` and `PATH`.
- **Long forms in text for others:** every option of `scmd` and `sphinx-build` is written in its long form in the docs, the README, the files `scmd quickstart` writes, the skills, help and error texts; a short form only in an option reference table beside its long form, and `sphinx-build -M`, which has none. The rule is in `AGENTS.md`; no automated check now. The stack ticket applies it to the lines it touches, the docs ticket to the site.
- **No ADR:** the naming rule is in the opening paragraph of `GLOSSARY.md`.
