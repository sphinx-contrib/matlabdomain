# Checks 13: where a form feed and a vertical tab end a line (PR 24)

Run on 2026-12-23 for the agent review of PR 24, on Linux, with [form_feed_line_ends.m](form_feed_line_ends.m), which holds the examples. `<c>` stands for the character and `<LF>` for a line feed. R2026b Update 4 and R2024b Update 10 print the same:

```
U+000B
  code after a closer: x = 2
  every line end of a block: x = 2
  nested blocks: x = 2
  code after a comment: x = 2
  inside a matrix: x = 2
  after three dots: x = 2
  inside a text: Character vector is not terminated properly.
  a function after a comment: nargout = 1
  an error on the line after one LF: line 2
  help:   One.<c><LF>  Two.<c>% Three.<LF>  Four.<LF>
U+000C
  code after a closer: x = 2
  every line end of a block: x = 2
  nested blocks: x = 2
  code after a comment: x = 2
  inside a matrix: x = 2
  after three dots: x = 2
  inside a text: Character vector is not terminated properly.
  a function after a comment: nargout = 1
  an error on the line after one LF: line 2
  help:   One.<c><LF>  Two.<c>% Three.<LF>  Four.<LF>
```

Result: both characters end a line of code wherever LF does: after the `%}` of a block comment, after a comment, in a matrix, after `...`, and inside a text, which is then not closed. They do not count in the number of a line: MATLAB numbers the lines by LF. `help` takes the lines between LFs too.
