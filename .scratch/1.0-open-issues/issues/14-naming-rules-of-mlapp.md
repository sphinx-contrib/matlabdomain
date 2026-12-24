# 14: Naming rules of `.mlapp`

Type: task
Status: resolved

## Question

[The lookup rules](../lookup-rules.md) give `.mlapp` the callable rules of `.m` until its own MATLAB run says otherwise (section 5, section 10; Q11). Record that run. Work alone (AFK); no person is needed.

- Start from `reference/GUI.mlapp` in the workspace. Copy it under names that test each rule of section 5: a bad character (`my-app.mlapp`), a leading digit, a name longer than 63 characters, a keyword name (`for.mlapp`), in a namespace (`+a/App.mlapp`, `+a/for.mlapp`), in a class folder and in a `private/` folder.
- The class inside a copy keeps the name `GUI`, and MATLAB refuses a file whose class has another name (`MATLAB:m_class_filename`), so change the name inside each copy too. A first try without that, in a class folder, gave different errors in R2026b and R2024b ([checks 8](../../../tests/matlab_runs/matlab-checks-8.md), section 3).
- For each, record what `what`, `exist`, `which`, `help`, a call in code and `feval` do, in R2026b and R2024b.
- Keep it as a MATLAB script in `sources/`, written so it can be run again on a new release to see what changed, and record its output in a `sources/matlab-checks-N.md` file as the other runs are.

## Answer when done

The facts: where `.mlapp` follows the `.m` rules and where it does not. A difference becomes a rule of the `.mlapp` file type, through the file-type contract, and a line in the lookup rules.

## Sources

- [the lookup rules](../lookup-rules.md), sections 5 and 10
- [MATLAB checks 3](../../../tests/matlab_runs/matlab-checks-3.md), for the form of a recorded run

## Answer

Done on 2026-12-23, in R2026b and R2024b: [MATLAB checks 9](../../../tests/matlab_runs/matlab-checks-9.md), with the script [mlapp_naming_rules.m](../../../tests/matlab_runs/mlapp_naming_rules.m), which takes about a minute on a new release.

**`.mlapp` follows the rules of `.m` for a class file, everywhere.** Each of 35 names and places was built as an app and as a `.m` class, and MATLAB called both or neither. No rule of its own is needed in the `.mlapp` file type: characters, `namelengthmax`, keywords, folders and class folders are as [the lookup rules](../lookup-rules.md), section 5, say. An app is always a class, so the two exceptions for keyword names (a script in a namespace, a function named `end`) never apply to it.

**The order of files of one name**, which [the search path](../search-path.md) had from placeholders only, holds with real apps: `f.mlapp`, `f.m`, `@f/f.mlapp`, `@f/f.m`.

**Two gaps in the rules, for the maintainer** ([ticket 17](17-classes-matlab-refuses.md)): MATLAB calls no class in a `private/` folder, app or `.m`; and an app whose class has another name than the file is refused, still shadows, and gets no warning.

Changed: the lookup rules, sections 5, 7 and 10; the search path, sections 2 and 8.
