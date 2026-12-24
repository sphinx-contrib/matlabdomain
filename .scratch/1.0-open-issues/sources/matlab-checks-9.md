# MATLAB checks 9: the naming rules of `.mlapp` (ticket 14)

Run on 2026-12-23 for [ticket 14](../issues/14-naming-rules-of-mlapp.md), on Linux, with `matlab -batch` in R2026b Update 4 and R2024b Update 10. The script is [mlapp_naming_rules.m](mlapp_naming_rules.m). To run it on a new release, then compare its output with section 4:

```bash
matlab -batch "cd <this folder>; mlapp_naming_rules('<workspace>/reference/GUI.mlapp', '<a new folder>', '<out.md>')"
```

It takes about a minute. Each case is built twice: an app packed from the container of `GUI.mlapp` with a small class in place of its code, and a `.m` file with the same class. So a row that differs from the one below it is a difference of the file type. "Call in code" is a call in a function file of its own; "ran" names the file whose constructor ran.

## 1. Result: an app is named as a class file is

No app ran where the `.m` class did not, or the other way round, in 35 cases and both releases. For `.mlapp`:

- **Characters**: `zq-app`, `zq app`, `9zq` and `_zq` cannot be called, whatever the class inside is named.
- **Length**: 64 and 200 characters run in R2026b (`namelengthmax` 2048) and not in R2024b (63). The same for a namespace folder of 64 characters.
- **Keywords**: no app with a keyword name runs, `end` included, at the top level or in a namespace: it is a class, and neither exception for `.m` (a script, a function named `end`) can be an app. As the first namespace (`+for/`) a keyword stops the call in code; later (`+zql/+for/`, `+zqm/+end/`) it does not.
- **Folders**: an app runs in a plain folder, a namespace folder and the class folder of its own name. It does not in another class folder, in a subfolder of a class folder, or in a namespace folder inside a class folder.
- **Private folders**: it does not run from the parent folder either: `MATLAB:m_mcos_private`, "Class definition files cannot be contained in a private directory." See section 3.
- **The class inside** must have the file's name, letter case included: else `MATLAB:m_class_filename`. A copied `GUI.mlapp` does not run until its class is renamed.

`exist`, `which` and `help` find most of the files that cannot be called; they are no test of it. `what` leaves out the names with bad characters and lists the keyword names.

An `end.mlapp` or `end.m` that defines a class, on the path, breaks MATLAB's own functions: `fullfile('a', 'b')` fails. The script probes it with built-in functions only.

**Order**, with real apps: `.mlapp` before `.m` before `@f/`, as `which -all` on placeholders said, in a namespace too; inside `@f/`, `f.mlapp` before `f.m`. The first folder on the path wins, whatever the file type. An app in another class folder or in a class subfolder shadows nothing. **An app or class file whose class has another name does shadow** the callable file after it: the call fails and MATLAB does not go on.

## 2. What differs

Between `.mlapp` and `.m`, only the text or the error where neither can be called, for a file in another class folder, and only in R2026b:

|                         | `.mlapp`                   | `.m`                            |
| ----------------------- | -------------------------- | ------------------------------- |
| `help ZqH1`             | the app's own help         | the heading `help for ZqHost/…` |
| `ZqH2(ZqHost)`, in code | `MATLAB:UndefinedFunction` | `MATLAB:m_class_filename`       |

R2024b gives the right-hand column for both. So the two errors of [checks 8](../../../tests/matlab_runs/matlab-checks-8.md), section 3, are the releases', not the copy's.

Between R2024b and R2026b, besides that: the rows of 64 and 200 characters, and `feval('while')` with a private `while` file, which gives no error in R2024b.

## 3. A class in a private folder, as a `.m` file

By hand, in both releases, with the same result. `t/private/` has the function `zqpf.m` and the class `ZqPc.m`; `t/@ZqH/private/` has a copy of `ZqPc.m`.

```
t/zqpar.m calls zqpf()          -> runs
t/zqpar.m calls ZqPc()          -> [MATLAB:m_mcos_private] Class definition files cannot be contained in a private directory.
a method of @ZqH calls ZqPc()   -> [MATLAB:m_class_filename] Class name and filename must match.
```

Result: no code can call a class in a private folder, app or `.m`; the function beside it runs.

Whether such a class hides a callable file of the same name is in section 5.

## 4. Output of R2026b

The whole reference app starts: its error comes from its own startup function, which loads a `defaults.mat` that is not there.

MATLAB 26.2.0.3491903 (R2026b) Update 4, `namelengthmax` 2048, GLNXA64.

### Names and places

| Case                                | File                        | `what`  | `exist` | `which`                     | `help`                                                                                                         | Call in code                                      | `feval`                                   |
| ----------------------------------- | --------------------------- | ------- | ------- | --------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ----------------------------------------- |
| valid name                          | `ZqOk.mlapp`                | `mlapp` | 2       | `ZqOk.mlapp`                | its own                                                                                                        | ran `ZqOk.mlapp`                                  | ran `ZqOk.mlapp`                          |
| valid name                          | `ZqOk.m`                    | `m`     | 2       | `ZqOk.m`                    | its own                                                                                                        | ran `ZqOk.m`                                      | ran `ZqOk.m`                              |
| copy, the class not renamed         | `ZqCopy.mlapp`              | `mlapp` | 2       | `ZqCopy.mlapp`              | its own                                                                                                        | `MATLAB:m_class_filename`                         | `MATLAB:m_class_filename`                 |
| copy, the class not renamed         | `ZqCopy.m`                  | `m`     | 2       | `ZqCopy.m`                  | its own                                                                                                        | `MATLAB:m_class_filename`                         | `MATLAB:m_class_filename`                 |
| class differs in case only          | `zqcase.mlapp`              | `mlapp` | 2       | `zqcase.mlapp`              | its own                                                                                                        | `MATLAB:m_class_filename`                         | `MATLAB:m_class_filename`                 |
| class differs in case only          | `zqcase.m`                  | `m`     | 2       | `zqcase.m`                  | its own                                                                                                        | `MATLAB:m_class_filename`                         | `MATLAB:m_class_filename`                 |
| `-` in the name                     | `zq-app.mlapp`              | -       | 2       | `zq-app.mlapp`              | its own                                                                                                        | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| `-` in the name                     | `zq-app.m`                  | -       | 2       | `zq-app.m`                  | its own                                                                                                        | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| `-`, a valid class inside           | `zq-apq.mlapp`              | -       | 2       | `zq-apq.mlapp`              | its own                                                                                                        | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| `-`, a valid class inside           | `zq-apq.m`                  | -       | 2       | `zq-apq.m`                  | its own                                                                                                        | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| space, a valid class inside         | `zq app.mlapp`              | -       | 2       | `zq app.mlapp`              | its own                                                                                                        | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| space, a valid class inside         | `zq app.m`                  | -       | 2       | `zq app.m`                  | its own                                                                                                        | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| leading digit                       | `9zq.mlapp`                 | -       | 2       | `9zq.mlapp`                 | 9zq is a class.                                                                                                | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| leading digit                       | `9zq.m`                     | -       | 2       | `9zq.m`                     | 9zq is a class.                                                                                                | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| leading digit, a valid class        | `8zq.mlapp`                 | -       | 2       | `8zq.mlapp`                 | 8zq is a class.                                                                                                | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| leading digit, a valid class        | `8zq.m`                     | -       | 2       | `8zq.m`                     | 8zq is a class.                                                                                                | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| leading `_`                         | `_zq.mlapp`                 | -       | 2       | `_zq.mlapp`                 | _zq is a class.                                                                                                | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| leading `_`                         | `_zq.m`                     | -       | 2       | `_zq.m`                     | _zq is a class.                                                                                                | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| 63 characters                       | `Zqa…a.mlapp`               | `mlapp` | 2       | `Zqa…a.mlapp`               | its own                                                                                                        | ran `Zqa…a.mlapp`                                 | ran `Zqa…a.mlapp`                         |
| 63 characters                       | `Zqa…a.m`                   | `m`     | 2       | `Zqa…a.m`                   | its own                                                                                                        | ran `Zqa…a.m`                                     | ran `Zqa…a.m`                             |
| 64 characters                       | `Zqa…a.mlapp`               | `mlapp` | 2       | `Zqa…a.mlapp`               | its own                                                                                                        | ran `Zqa…a.mlapp`                                 | ran `Zqa…a.mlapp`                         |
| 64 characters                       | `Zqa…a.m`                   | `m`     | 2       | `Zqa…a.m`                   | its own                                                                                                        | ran `Zqa…a.m`                                     | ran `Zqa…a.m`                             |
| 200 characters                      | `Zqa…a.mlapp`               | `mlapp` | 2       | `Zqa…a.mlapp`               | its own                                                                                                        | ran `Zqa…a.mlapp`                                 | ran `Zqa…a.mlapp`                         |
| 200 characters                      | `Zqa…a.m`                   | `m`     | 2       | `Zqa…a.m`                   | its own                                                                                                        | ran `Zqa…a.m`                                     | ran `Zqa…a.m`                             |
| keyword                             | `while.mlapp`               | `mlapp` | 5       | `built-in while`            | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| keyword                             | `while.m`                   | `m`     | 5       | `built-in while`            | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| keyword, a valid class              | `if.mlapp`                  | `mlapp` | 5       | `built-in if`               | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_class_filename`                 |
| keyword, a valid class              | `if.m`                      | `m`     | 5       | `built-in if`               | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_class_filename`                 |
| `end`                               | `end.mlapp`                 | not run | 5       | `end.mlapp`                 | not run; `fullfile` gives: All inputs must be strings, character vectors, or cell arrays of character vectors. | `MATLAB:m_improper_grouping`                      | `MATLAB:m_illegal_reserved_keyword_usage` |
| `end`                               | `end.m`                     | not run | 5       | `end.m`                     | not run; `fullfile` gives: All inputs must be strings, character vectors, or cell arrays of character vectors. | `MATLAB:m_improper_grouping`                      | `MATLAB:m_illegal_reserved_keyword_usage` |
| in a namespace                      | `+zqn/ZqIn.mlapp`           | `mlapp` | 8       | `+zqn/ZqIn.mlapp`           | its own                                                                                                        | ran `+zqn/ZqIn.mlapp`                             | ran `+zqn/ZqIn.mlapp`                     |
| in a namespace                      | `+zqn/ZqIn.m`               | `m`     | 8       | `+zqn/ZqIn.m`               | its own                                                                                                        | ran `+zqn/ZqIn.m`                                 | ran `+zqn/ZqIn.m`                         |
| keyword in a namespace              | `+zqk/while.mlapp`          | `mlapp` | 8       | `+zqk/while.mlapp`          | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| keyword in a namespace              | `+zqk/while.m`              | `m`     | 8       | `+zqk/while.m`              | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| keyword in a namespace, valid class | `+zqv/while.mlapp`          | `mlapp` | 8       | `+zqv/while.mlapp`          | its own                                                                                                        | `MATLAB:m_class_filename`                         | `MATLAB:m_class_filename`                 |
| keyword in a namespace, valid class | `+zqv/while.m`              | `m`     | 8       | `+zqv/while.m`              | its own                                                                                                        | `MATLAB:m_class_filename`                         | `MATLAB:m_class_filename`                 |
| `end` in a namespace                | `+zqe/end.mlapp`            | `mlapp` | 8       | `+zqe/end.mlapp`            | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| `end` in a namespace                | `+zqe/end.m`                | `m`     | 8       | `+zqe/end.m`                | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| first namespace a keyword           | `+for/ZqF1.mlapp`           | `mlapp` | 8       | `+for/ZqF1.mlapp`           | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | ran `+for/ZqF1.mlapp`                     |
| first namespace a keyword           | `+for/ZqF1.m`               | `m`     | 8       | `+for/ZqF1.m`               | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | ran `+for/ZqF1.m`                         |
| later namespace a keyword           | `+zql/+for/ZqF2.mlapp`      | `mlapp` | 8       | `+zql/+for/ZqF2.mlapp`      | its own                                                                                                        | ran `+zql/+for/ZqF2.mlapp`                        | ran `+zql/+for/ZqF2.mlapp`                |
| later namespace a keyword           | `+zql/+for/ZqF2.m`          | `m`     | 8       | `+zql/+for/ZqF2.m`          | its own                                                                                                        | ran `+zql/+for/ZqF2.m`                            | ran `+zql/+for/ZqF2.m`                    |
| later namespace `end`               | `+zqm/+end/ZqF3.mlapp`      | `mlapp` | 8       | `+zqm/+end/ZqF3.mlapp`      | its own                                                                                                        | ran `+zqm/+end/ZqF3.mlapp`                        | ran `+zqm/+end/ZqF3.mlapp`                |
| later namespace `end`               | `+zqm/+end/ZqF3.m`          | `m`     | 8       | `+zqm/+end/ZqF3.m`          | its own                                                                                                        | ran `+zqm/+end/ZqF3.m`                            | ran `+zqm/+end/ZqF3.m`                    |
| namespace with a leading digit      | `+1zq/ZqF4.mlapp`           | `mlapp` | 0       | -                           | -                                                                                                              | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| namespace with a leading digit      | `+1zq/ZqF4.m`               | `m`     | 0       | -                           | -                                                                                                              | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| namespace with `-`                  | `+zq-n/ZqF5.mlapp`          | `mlapp` | 0       | -                           | -                                                                                                              | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| namespace with `-`                  | `+zq-n/ZqF5.m`              | `m`     | 0       | -                           | -                                                                                                              | `MATLAB:feval:invalidFunctionName`                | `MATLAB:feval:invalidFunctionName`        |
| namespace of 64 characters          | `+Zqa…a/ZqF6.mlapp`         | `mlapp` | 8       | `+Zqa…a/ZqF6.mlapp`         | its own                                                                                                        | ran `+Zqa…a/ZqF6.mlapp`                           | ran `+Zqa…a/ZqF6.mlapp`                   |
| namespace of 64 characters          | `+Zqa…a/ZqF6.m`             | `m`     | 8       | `+Zqa…a/ZqF6.m`             | its own                                                                                                        | ran `+Zqa…a/ZqF6.m`                               | ran `+Zqa…a/ZqF6.m`                       |
| class folder of its name            | `@ZqSelf/ZqSelf.mlapp`      | `mlapp` | 2       | `@ZqSelf/ZqSelf.mlapp`      | its own                                                                                                        | ran `@ZqSelf/ZqSelf.mlapp`                        | ran `@ZqSelf/ZqSelf.mlapp`                |
| class folder of its name            | `@ZqSelf/ZqSelf.m`          | `m`     | 2       | `@ZqSelf/ZqSelf.m`          | its own                                                                                                        | ran `@ZqSelf/ZqSelf.m`                            | ran `@ZqSelf/ZqSelf.m`                    |
| the same in a namespace             | `+zqs/@ZqSelf/ZqSelf.mlapp` | `mlapp` | 8       | `+zqs/@ZqSelf/ZqSelf.mlapp` | its own                                                                                                        | ran `+zqs/@ZqSelf/ZqSelf.mlapp`                   | ran `+zqs/@ZqSelf/ZqSelf.mlapp`           |
| the same in a namespace             | `+zqs/@ZqSelf/ZqSelf.m`     | `m`     | 8       | `+zqs/@ZqSelf/ZqSelf.m`     | its own                                                                                                        | ran `+zqs/@ZqSelf/ZqSelf.m`                       | ran `+zqs/@ZqSelf/ZqSelf.m`               |
| another class folder, bare call     | `@ZqHost/ZqH1.mlapp`        | `mlapp` | 0       | `@ZqHost/ZqH1.mlapp`        | its own                                                                                                        | `MATLAB:UndefinedFunction`                        | `MATLAB:UndefinedFunction`                |
| another class folder, bare call     | `@ZqHost/ZqH1.m`            | `m`     | 0       | `@ZqHost/ZqH1.m`            | --- help for ZqHost/ZqH1 ---                                                                                   | `MATLAB:UndefinedFunction`                        | `MATLAB:UndefinedFunction`                |
| another class folder, with object   | `@ZqHost/ZqH2.mlapp`        | `mlapp` | 0       | `@ZqHost/ZqH2.mlapp`        | its own                                                                                                        | ran `@ZqHost/ZqHost.m` `MATLAB:UndefinedFunction` | `MATLAB:UndefinedFunction`                |
| another class folder, with object   | `@ZqHost/ZqH2.m`            | `m`     | 0       | `@ZqHost/ZqH2.m`            | --- help for ZqHost/ZqH2 ---                                                                                   | ran `@ZqHost/ZqHost.m` `MATLAB:m_class_filename`  | `MATLAB:UndefinedFunction`                |
| class folder without a class        | `@ZqAlone/ZqH3.mlapp`       | `mlapp` | 0       | `@ZqAlone/ZqH3.mlapp`       | --- help for ZqAlone/ZqH3 ---                                                                                  | `MATLAB:UndefinedFunction`                        | `MATLAB:UndefinedFunction`                |
| class folder without a class        | `@ZqAlone/ZqH3.m`           | `m`     | 0       | `@ZqAlone/ZqH3.m`           | --- help for ZqAlone/ZqH3 ---                                                                                  | `MATLAB:UndefinedFunction`                        | `MATLAB:UndefinedFunction`                |
| class folder named by a keyword     | `@while/while.mlapp`        | `mlapp` | 5       | `built-in while`            | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| class folder named by a keyword     | `@while/while.m`            | `m`     | 5       | `built-in while`            | its own                                                                                                        | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:m_illegal_reserved_keyword_usage` |
| subfolder of a class folder         | `@ZqHost/sub/ZqH4.mlapp`    | `mlapp` | 0       | -                           | -                                                                                                              | `MATLAB:UndefinedFunction`                        | `MATLAB:UndefinedFunction`                |
| subfolder of a class folder         | `@ZqHost/sub/ZqH4.m`        | `m`     | 0       | -                           | -                                                                                                              | `MATLAB:UndefinedFunction`                        | `MATLAB:UndefinedFunction`                |
| namespace in a class folder         | `@ZqHost/+p/ZqH5.mlapp`     | `mlapp` | 0       | -                           | -                                                                                                              | `MATLAB:subscripting:classHasNoPropertyOrMethod`  | `MATLAB:UndefinedFunction`                |
| namespace in a class folder         | `@ZqHost/+p/ZqH5.m`         | `m`     | 0       | -                           | -                                                                                                              | `MATLAB:subscripting:classHasNoPropertyOrMethod`  | `MATLAB:UndefinedFunction`                |
| private, from the parent folder     | `private/ZqP1.mlapp`        | `mlapp` | 0       | -                           | -                                                                                                              | `MATLAB:m_mcos_private`                           | `MATLAB:UndefinedFunction`                |
| private, from the parent folder     | `private/ZqP1.m`            | `m`     | 0       | -                           | -                                                                                                              | `MATLAB:m_mcos_private`                           | `MATLAB:UndefinedFunction`                |
| private keyword, from the parent    | `private/while.mlapp`       | `mlapp` | 5       | `built-in while`            | --- help for MATLAB keyword while ---                                                                          | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:UndefinedFunction`                |
| private keyword, from the parent    | `private/while.m`           | `m`     | 5       | `built-in while`            | --- help for MATLAB keyword while ---                                                                          | `MATLAB:m_illegal_reserved_keyword_usage`         | `MATLAB:UndefinedFunction`                |

### Several files of one name

The path is `v1`, then `v2`.

| Case                                   | Files                                    | Call in code              | `which -all`                             |
| -------------------------------------- | ---------------------------------------- | ------------------------- | ---------------------------------------- |
| `.mlapp` and `.m` in one folder        | `v1/ZqO1.mlapp`, `v1/ZqO1.m`             | ran `v1/ZqO1.mlapp`       | `v1/ZqO1.mlapp`, `v1/ZqO1.m`             |
| `.mlapp` and `@f/f.m` in one folder    | `v1/ZqO2.mlapp`, `v1/@ZqO2/ZqO2.m`       | ran `v1/ZqO2.mlapp`       | `v1/ZqO2.mlapp`, `v1/@ZqO2/ZqO2.m`       |
| `.m` and `@f/f.mlapp` in one folder    | `v1/ZqO3.m`, `v1/@ZqO3/ZqO3.mlapp`       | ran `v1/ZqO3.m`           | `v1/ZqO3.m`, `v1/@ZqO3/ZqO3.mlapp`       |
| `@f/f.mlapp` and `@f/f.m`              | `v1/@ZqO4/ZqO4.mlapp`, `v1/@ZqO4/ZqO4.m` | ran `v1/@ZqO4/ZqO4.mlapp` | `v1/@ZqO4/ZqO4.mlapp`, `v1/@ZqO4/ZqO4.m` |
| `.mlapp` and `.m` in one namespace     | `v1/+zqo/ZqO5.mlapp`, `v1/+zqo/ZqO5.m`   | ran `v1/+zqo/ZqO5.mlapp`  | `v1/+zqo/ZqO5.mlapp`                     |
| `.m` first on the path, `.mlapp` later | `v1/ZqO6.m`, `v2/ZqO6.mlapp`             | ran `v1/ZqO6.m`           | `v1/ZqO6.m`, `v2/ZqO6.mlapp`             |
| `.mlapp` first on the path, `.m` later | `v1/ZqO7.mlapp`, `v2/ZqO7.m`             | ran `v1/ZqO7.mlapp`       | `v1/ZqO7.mlapp`, `v2/ZqO7.m`             |
| app in another class folder, then `.m` | `v1/@ZqHost/ZqO8.mlapp`, `v2/ZqO8.m`     | ran `v2/ZqO8.m`           | `v2/ZqO8.m`, `v1/@ZqHost/ZqO8.mlapp`     |
| app in a class subfolder, then `.m`    | `v1/@ZqHost/sub/ZqO9.mlapp`, `v2/ZqO9.m` | ran `v2/ZqO9.m`           | `v2/ZqO9.m`                              |
| copied app not renamed, then `.m`      | `v1/ZqOA.mlapp`, `v2/ZqOA.m`             | `MATLAB:m_class_filename` | `v1/ZqOA.mlapp`, `v2/ZqOA.m`             |
| copied class not renamed, then `.m`    | `v1/ZqOB.m`, `v2/ZqOB.m`                 | `MATLAB:m_class_filename` | `v1/ZqOB.m`, `v2/ZqOB.m`                 |

### The whole reference app

| File                 | Class inside   | Call in code                   |
| -------------------- | -------------- | ------------------------------ |
| `GUI.mlapp`          | `GUI`          | `MATLAB:load:couldNotReadFile` |
| `ZqGuiCopy.mlapp`    | `GUI`          | `MATLAB:m_class_filename`      |
| `ZqGuiRenamed.mlapp` | `ZqGuiRenamed` | `MATLAB:load:couldNotReadFile` |

## 5. What a refused class hides (ticket 17)

By hand on 2026-12-23, with `.m` files, in R2026b Update 4 and R2024b Update 10, with the same result. The search path is `t`, then `pub`. `t/zqpar.m` is a function that calls each name; for `ZqG` a method of `@ZqH` does. Every file in `pub` is callable.

| The refused file              | Its class | In `pub`        | The call                               |
| ----------------------------- | --------- | --------------- | -------------------------------------- |
| `t/private/ZqA.m`             | `ZqA`     | function `ZqA`  | `MATLAB:m_mcos_private`                |
| `t/private/ZqB.m`             | `ZqB`     | class `ZqB`     | `MATLAB:m_mcos_private`                |
| `t/private/ZqC.m`             | `ZqC`     | nothing         | `MATLAB:m_mcos_private`                |
| `t/private/@ZqAt/ZqAt.m`      | `ZqAt`    | function `ZqAt` | ran `pub/ZqAt.m`                       |
| `t/private/ZqD.m`             | `Other`   | function `ZqD`  | `MATLAB:m_class_filename`              |
| `t/@ZqH/private/ZqG.m`        | `ZqG`     | function `ZqG`  | `MATLAB:m_class_filename`              |
| `t/ZqF.m`                     | `Other2`  | function `ZqF`  | `MATLAB:m_class_filename`              |
| `t/private/ZqE.m`, a function | -         | function `ZqE`  | ran `t/private/ZqE.m` (for comparison) |

- A class directly in a private folder is refused and hides the callable file. A class folder in a private folder is passed over.
- `which -all ZqF` marks `pub/ZqF.m` as shadowed. `which ZqA in zqpar` gives `t/private/ZqA.m`, "Private to t". `help private/ZqC` shows the class's help.

In the 15 repositories of `test_slow/repos/`, bids-matlab, bidspm and spm_2_bids, no class or app is in a private folder. One `.m` class has another name than its file (`WEC-Sim_Applications/Multiple_Wave_Spectra/TestMultipleWaveSpectra.m`), and none of the 4 apps has.
