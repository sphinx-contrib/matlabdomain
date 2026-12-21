# 01: Quoted paths in MyST directive options

Type: research
Status: open

## Question

A page writes a path reference in double quotes and a MATLAB name bare (triage P3). In reST a directive option keeps its text as written. MyST reads the options of a directive with a cut-down YAML parser (`myst_parser/parsers/options.py`), so `:members: "f.m"` loses its quotes and `:members: "f.m", g` is refused as YAML.

What ways exist to write a quoted path in a MyST directive option so that the text matlabdomain receives is the same as from reST? For each: what the author types in MyST, what reaches the directive, which myst-parser versions it holds for (matlabdomain supports what `pyproject.toml` allows), and what MyST's own docs and code say about it (the option parser, `myst_parser` config such as a directive's `option_spec`, the YAML block form `---`, anything that lets an extension receive the raw text). Also: do the same quotes survive in a MyST role's content and in MyST's `{eval-rst}`? Which matlabdomain options take a reference: `:members:`, `:exclude-members:`, `:reference:`, others (grep `option_spec` in `sphinxcontrib/matlab/`).

## Sources

- [triage P3 and its details](../triage.md#p-following-matlab)
- [the review of the quoting rule](../sources/quoted-paths-review.md), gap 3
