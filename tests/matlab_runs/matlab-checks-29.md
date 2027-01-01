# MATLAB checks 29 (R2026b): the Editor's default line width

Run on 2026-12-31 on Linux (`glnxa64`) in R2026b, 26.2.0.3491903, Update 4. No files: the run reads the Editor's settings with `settings`. It settles the default width of the template that `scmd argument-sections` writes argument entries with ([the `arguments` blocks ticket](../../.scratch/1.0-stack/issues/27-pr-49-arguments-blocks.md)).

## The run

```matlab
s = settings;
ll = s.matlab.editor.displaysettings.linelimit;
c = s.matlab.editor.language.matlab.comments;
% for each setting: its FactoryValue, and hasPersonalValue
```

| Setting                                      | Factory value | What it is                                           |
| -------------------------------------------- | ------------- | ---------------------------------------------------- |
| `displaysettings.linelimit.ShowLine`         | `true`        | the Editor shows the right-hand text limit           |
| `displaysettings.linelimit.LineColumn`       | `75`          | the column of the right-hand text limit              |
| `language.matlab.comments.WrapAutomatically` | `true`        | the Editor wraps comments as they are typed          |
| `language.matlab.comments.MaxWidth`          | `75`          | the width comments are wrapped to                    |
| `language.matlab.comments.FromCommentStart`  | `false`       | the width is counted from column 1, not from the `%` |

The machine of the run has personal values for `LineColumn` (160), `MaxWidth` (180) and `FromCommentStart`; the factory values above are MATLAB's defaults, not the user's.

## Result

- MATLAB's default width for code and for comments is 75 columns, counted from the start of the line, so the `%` and the indentation count.
- The default template of `scmd argument-sections` uses a width of 75, counted from column 1.
