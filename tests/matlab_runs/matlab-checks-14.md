# Checks 14: whose help a comment after a form feed or a vertical tab is (PR 24)

Run on 2026-12-23 for the agent review of PR 24, on Linux, with [form_feed_help.m](form_feed_help.m), which holds the examples. `<c>` stands for the character and `<LF>` for a line feed. `none` means that `help` found no help text. R2026b Update 4 and R2024b Update 10 print the same:

```
U+000B
  function, note, help: Public.
  function, note: none
  function, two notes, help: Public.
  function, block comment, help: none
  classdef, note, help: Public.
  comment after B, then A: A: none; B: B -  Text.
  two comments after B, then A: A: none; B: B -  Text.<c><c>% More.
  comment after the keyword, then A, B: A: none; B: none
  comment after a closer, then A, B: A: }<c>% More.; B: none
U+000C
  function, note, help: Public.
  function, note: none
  function, two notes, help: Public.
  function, block comment, help: none
  classdef, note, help: Public.
  comment after B, then A: A: none; B: B -  Text.
  two comments after B, then A: A: none; B: B -  Text.<c><c>% More.
  comment after the keyword, then A, B: A: none; B: none
  comment after a closer, then A, B: A: }<c>% More.; B: none
```

Result: both characters end a line of code ([matlab-checks-13.md](matlab-checks-13.md)), but `help` goes by the lines between LFs. A comment after `function f<c>` or `classdef demo<c>` is on the declaration line, so it is not help text. A comment after `B = 1;<c>` is the help of `B`, not of the member below it.

`parse` differs in two details. Of two comments on the line of `B`, it takes the first alone. After the `%}` of a block comment, it gives `A` the comment without the `}<c>%` before it.
