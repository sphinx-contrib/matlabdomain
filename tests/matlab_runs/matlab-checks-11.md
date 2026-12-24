# Checks 11: a `%{` that is not on a line by itself (PR 24)

Run on 2026-12-23 for the agent review of PR 24, on Linux, with [inline_block_comment.m](inline_block_comment.m), which holds the examples. R2026b Update 4 and R2024b Update 10 print the same:

```
after_semicolon: x = 2
after_value: x = 2
blanks_after: x = 2
closed_later: x = 2
in_a_matrix: x = [1;2]
after_keyword: x = 2
after_dots: x = [1 2]
then_a_block: x = 2
inside_a_block: x = 2
after_percent: x = 2
own_line: MATLAB:m_unterminated_block_comment
ZqInline: A, B
help ZqInline.A: A - {
```

Result: a `%{` opens a block comment only on a line by itself. After code it is a comment to the end of its line, and the lines below it are code, also when a `%}` follows. In a class, the property below such a line is a property, and the help of the property on the line is `{`.

tree-sitter-matlab 1.3.4 and 1.3.5 open a block comment there; 1.3.5 also reports a missing `%}`. `filetypes.m.parser` keeps such a `%{` from the grammar.
