# MATLAB checks 23 (R2024b and R2026b): valid code that tree-sitter-matlab 1.3.5 misread

Run on 2026-12-25 on Linux (`glnxa64`) with [once_misread_code.m](once_misread_code.m), which holds the examples and writes the files into a temporary folder:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed the same. Each example is a script; `x` is what it leaves in that variable. An error is given by its identifier.

## 1. a tab after the name of a command, and the transpose of `end`

```
tab_after_command: x = 2
end_transposed: x = 2
end_transposed_last: x = 2
end_transposed_range: x = [1 2]
```

Result: `edit<tab>f.m`, `format<tab>long`, `y(end')`, `y(1, end')` and `y(1:end')` are valid.

## 2. a statement after an `end`, on the same line

```
after_function_end: x = 2
after_if_end: MATLAB:m_missing_operator
```

Result: `end x = 2;` is valid after a function, and the file is a script that runs the statement. It is an error after an `if`.

## 3. a Ctrl-Z (`0x1A`)

```
ctrl_z: x = 2
ctrl_z_then_text: x = 2
ctrl_z_after_code: x = 2
ctrl_z_first: x = []
ctrl_z_in_a_comment: x = 2
ctrl_z_in_a_block: x = 2
ctrl_z_in_a_text: x = 3
ctrl_z_in_a_command: x = 3
help zqbelow: zqbelow is a function.
help zqbeside: ZQBESIDE Below the Ctrl-Z.
```

Result: a Ctrl-Z ends the code, on a line of its own or after code: nothing after it runs, and an error there is not reported. In a comment, a block comment, a text or the argument of a command (`disp a^Zb`) it is a character like the others. `help` does not find a comment below a line with a Ctrl-Z alone, and finds one below a declaration line that ends in a Ctrl-Z. `filetypes.m.parser` gives the same help text for both.

## 4. a `%{` or a `%}` after a `%`, inside a block comment

```
closer_after_percent: x = 2
closer_after_percents: x = 2
opener_after_percent: x = 2
opener_after_percents: x = 2
```

Result: the lines `% %}` and `%%}` do not close the block, and `% %{` and `%%{` do not open one inside it.

## The parser

tree-sitter-matlab 1.3.5 reads each example of section 1, `after_function_end`, and each Ctrl-Z that ends the code as a syntax error; 1.3.6 reads them right. Both versions take the marks of section 4 for marks. `filetypes.m.parser` keeps those from the grammar.

## Not run

Windows and macOS.
