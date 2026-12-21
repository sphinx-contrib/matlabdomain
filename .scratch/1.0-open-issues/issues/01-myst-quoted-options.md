# 01: Quoted paths in MyST directive options

Type: research
Status: resolved

## Question

A page writes a path reference in double quotes and a MATLAB name bare (triage P3). In reST a directive option keeps its text as written. MyST reads the options of a directive with a cut-down YAML parser (`myst_parser/parsers/options.py`), so `:members: "f.m"` loses its quotes and `:members: "f.m", g` is refused as YAML.

What ways exist to write a quoted path in a MyST directive option so that the text matlabdomain receives is the same as from reST? For each: what the author types in MyST, what reaches the directive, which myst-parser versions it holds for (matlabdomain supports what `pyproject.toml` allows), and what MyST's own docs and code say about it (the option parser, `myst_parser` config such as a directive's `option_spec`, the YAML block form `---`, anything that lets an extension receive the raw text). Also: do the same quotes survive in a MyST role's content and in MyST's `{eval-rst}`? Which matlabdomain options take a reference: `:members:`, `:exclude-members:`, `:reference:`, others (grep `option_spec` in `sphinxcontrib/matlab/`).

## Sources

- [triage P3 and its details](../triage.md#p-following-matlab)
- [the review of the quoting rule](../sources/quoted-paths-review.md), gap 3

## Answer

Researched on 2026-12-21 against myst-parser 4.0.0 to 5.2.1, every release `pyproject.toml` allows. The findings, with sources, are on the throwaway branch `research/myst-quoted-options` (commit `552a65c`, not pushed), file `.scratch/1.0-open-issues/research/myst-quoted-options.md`.

- MyST decides by the first character of an option value: a value that starts with `"` or `'` loses its quotes, and text after the closing quote makes MyST refuse the whole option block. A value that starts with anything else is kept as written, quotes included. A space and `#` cut the value silently.
- A refused option block does not stop the directive: it runs with every option dropped, and one `myst.directive_option` warning is the only sign. `mat:autofolder` with `:members: "f.m", g` describes the folder with no listing.
- What keeps reST's text on every release: the value in single quotes (`'"f.m", g'`), the double quotes escaped (`"\"f.m\", g"`), the `---` block with `|-` or `>-`, a quoted item that is not first, or `{eval-rst}`.
- A fix on the directive's side is not practical: an `option_spec` converter sees the value after the quotes are gone, and the raw text is available only from 5.2.0 or through MyST's private code.
- Quotes survive in MyST role content, in `{eval-rst}` and on a directive's argument line, white space included.
- Options that can hold a path: `:reference:`, and a folder listing's `:members:` and `:exclude-members:`. The other options take MATLAB names only.

The research recommends that no option depend on quotes: `:reference:` stays a path with quotes optional; a listing's `:members:` and `:exclude-members:` take the bare name; a quoted item means the same as the bare one; the docs name the MyST trap. Ticket 03 decides.
