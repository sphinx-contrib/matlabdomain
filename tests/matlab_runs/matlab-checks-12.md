# Checks 12: which white space may stand beside `%{` and `%}` (PR 24)

Run on 2026-12-23 for the agent review of PR 24, on Linux, with [block_comment_blanks.m](block_comment_blanks.m), which holds the examples: each control character and each Unicode blank, in UTF-8 files. A character is listed where the script ran and gave `x = 2`. R2026b Update 4 and R2024b Update 10 print the same:

```
before %{: U+0009, U+000B, U+000C, U+0020
after %{: U+0009, U+000B, U+000C, U+0020
before %}: U+0009, U+000B, U+000C, U+0020
after %}: U+0009, U+000B, U+000C, U+0020
after an inline %{: all
ends a line: U+000B, U+000C
```

Result: a vertical tab (U+000B) and a form feed (U+000C) end a line, as a line feed does. So a mark is on a line by itself when only spaces and tabs stand between it and the line ends. Any other character there, a no-break space included, makes the `%{` or `%}` an ordinary comment. After an inline `%{` the character does not matter: the comment ends with the line.

tree-sitter-matlab takes what the C function `iswspace` takes, which differs between systems: a no-break space is white space on Windows and not on Linux. `filetypes.m.parser` keeps from the grammar each mark that MATLAB does not take.
