# 02: The docs of `big-update` and `1.0-rc`, page by page

Type: research
Status: resolved

Map: [the way to 1.0.0 after PR 39](../map.md)

## Question

How do `README.rst` and the docs site of the branch `big-update` compare with those of `1.0-rc`, page by page? Facts only; which is better is the maintainer's call in [ticket 08](08-docs-for-four-readers.md):

1. Each page on either branch: its title, its length, the reader it addresses, and whether the other branch has a page of the same kind.
2. For pages on both: what one has that the other lacks (sections, examples, the first screen a reader sees).
3. The two `README.rst` files: what each holds and where each sends the reader.
4. The navigation: the toctree of `index.rst` on each, and the path a brand-new user takes from the front page to a first build.

## Sources

- [The docs ticket](../../1.0-stack/issues/30-pr-52-docs-for-four-readers.md), with a first list of pages that only `big-update` has.
- [Ticket 15 of the stack](../../1.0-stack/issues/15-pr-37-docs-for-newcomers.md) (PR 37), which brought five pages from `big-update`.

## Answer

Resolved 2026-12-30 by a research subagent. The findings are on the branch `research/docs-of-big-update-and-1-0-rc` (`6585cced`, never merged), in `.scratch/1.0-after-39/research/02-docs-of-big-update-and-1-0-rc.md`: a table of every page on both branches, what each pair lacks, the two READMEs, and each branch's path to a first build. Facts only, compared as text against `sphinx-contrib/big-update` (`cddfbbb4`).

- **Pages:** `1.0-rc` has 27, `big-update` 35 (without the blog, the API pages, `snippets/` and `src/`). 22 of `big-update`'s have a page of the same kind on `1.0-rc`, four of them renamed and four merged into another page; 13 have none.
- **Only on `big-update`:** a tutorial quickstart with a path by hand, a migration guide, reference pages for the commands and the directives, a user-guide page on configuration, contributing, testing and debugging, and four spec and plan pages.
- **Only on `1.0-rc`:** search path, `scmd unlisted-folders`, stable addresses, large projects, publishing, `scmd skills`, differences from MATLAB, known issues.
- **Live examples:** `big-update` shows each example's source beside its rendered result, from a sample project in `docs/src/`; `1.0-rc`'s examples are code blocks only.
- **Front page:** 84 lines before the first toctree on `big-update` (primer pointer, agent skills, an example, requirements, "Start with Installation"); 18 on `1.0-rc`, with no link to a first page in its text.
- **`README.rst`:** 352 lines on `1.0-rc`, mostly still about 0.x below a pre-release note; 82 lines on `big-update`, all about 1.0.
- **Not established:** how the pages look rendered, whether `big-update`'s docs still build, and whether its commands still work with `1.0-rc`.
- **A word:** the glossary had none for the first page of a docs site; **front page** is added to `GLOSSARY.md` (_Avoid_: landing page, which it uses for an **overview page**).
