# Checks 16: how far the text of a comment goes when a line holds several comments or code (PR 24)

Run on 2026-12-24 for the agent review of PR 24, on Linux, with [form_feed_runs.m](form_feed_runs.m), which holds the examples. `<c>` stands for the character and `<LF>` for a line feed. `none` means that `help` found no help text. "Above" is a block above the member `A`, "own" a comment after it on its line. "One apart" and "two apart" say how many of the characters stand between two comments. R2026b Update 4 and R2024b Update 10 print the same:

```
U+000B
  above: two on the last line, one apart: One.<LF>  Two.<c>% Three.
  above: two on the last line, two apart: One.<LF>  Two.<c><c>% Three.
  above: two on the first line, two apart: One.<c><c>% Two.<LF>  Three.
  above: three on a line, two apart: One.<c><c>% Two.<c><c>% Three.
  above: blanks between: One.<LF>  Two.<c>  <c>  % Three.
  above: starts with the character: none
  above: ends with the character: One.<LF>  Two.
  own: one apart: A -  One.<c>% Two.
  own: two apart: A -  One.<c><c>% Two.
  own: two apart, a line below: A -  One.<c><c>% Two.
  own: code between: A -  One.<c>2]; % Two.
  above: starts with the character, a line below: Three.
  above: a member on its line: One.<c>B = 1 % Two.
  above: after a block comment, two apart: }<c>% One.<c><c>% Two.
  own: ends with the character: A -  One.
  function, lead: One.<c><c>% Two.<LF>  Three.
  function, lead, one apart: One.<c>% Two.<LF>  Three.
  function, lead, then the function on its line: One.<c>function zqfile_11_3
  function, after: One.<c><c>% Two.<LF>  Three.
  function, after, then code on its line: One.<LF>  Two.<c>x = 1;
  function, after, code between two comments: One.<c>x = 1; % Two.<LF>  Three.
  classdef, after: One.<c><c>% Two.<LF>  Three.
  script: One.<c><c>% Two.<LF>  Three.
  script, then code on its line: One.<LF>  Two.<c>x = 1;
U+000C
  above: two on the last line, one apart: One.<LF>  Two.<c>% Three.
  above: two on the last line, two apart: One.<LF>  Two.<c><c>% Three.
  above: two on the first line, two apart: One.<c><c>% Two.<LF>  Three.
  above: three on a line, two apart: One.<c><c>% Two.<c><c>% Three.
  above: blanks between: One.<LF>  Two.<c>  <c>  % Three.
  above: starts with the character: none
  above: ends with the character: One.<LF>  Two.
  own: one apart: A -  One.<c>% Two.
  own: two apart: A -  One.<c><c>% Two.
  own: two apart, a line below: A -  One.<c><c>% Two.
  own: code between: A -  One.<c>2]; % Two.
  above: starts with the character, a line below: Three.
  above: a member on its line: One.<c>B = 1 % Two.
  above: after a block comment, two apart: }<c>% One.<c><c>% Two.
  own: ends with the character: A -  One.
  function, lead: One.<c><c>% Two.<LF>  Three.
  function, lead, one apart: One.<c>% Two.<LF>  Three.
  function, lead, then the function on its line: One.<c>function zqfile_12_3
  function, after: One.<c><c>% Two.<LF>  Three.
  function, after, then code on its line: One.<LF>  Two.<c>x = 1;
  function, after, code between two comments: One.<c>x = 1; % Two.<LF>  Three.
  classdef, after: One.<c><c>% Two.<LF>  Three.
  script: One.<c><c>% Two.<LF>  Three.
  script, then code on its line: One.<LF>  Two.<c>x = 1;
```

Result: the text of a comment goes on to the LF, with every comment and all code that a form feed or a vertical tab puts on the line. The lines above and below it stay in the block. `parse` follows this.

It differs in three details:

- A comment line that starts with one of the characters is a line of its block, where `help` stops at it.
- After the `%}` of a block comment, `parse` gives `A` the comment without the `}<c>%` before it, as in [matlab-checks-14.md](matlab-checks-14.md).
- In a function, the block after ends at the first statement, so `% One.<c>x = 1; % Two.` is its last line. `help` goes on with the comment lines below it, and below a declaration on the line of the lead block.
