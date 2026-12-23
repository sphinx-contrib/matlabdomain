# 14: Naming rules of `.mlapp`

Type: task
Status: open

## Question

[The lookup rules](../lookup-rules.md) give `.mlapp` the callable rules of `.m` until its own MATLAB run says otherwise (section 5, section 10; Q11). Record that run. Work alone (AFK); no person is needed.

- Start from `reference/GUI.mlapp` in the workspace. Copy it under names that test each rule of section 5: a bad character (`my-app.mlapp`), a leading digit, a name longer than 63 characters, a keyword name (`for.mlapp`), in a namespace (`+a/App.mlapp`, `+a/for.mlapp`), in a class folder and in a `private/` folder.
- The class inside a copy keeps the name `GUI`, and MATLAB refuses a file whose class has another name (`MATLAB:m_class_filename`), so change the name inside each copy too. A first try without that, in a class folder, gave different errors in R2026b and R2024b ([checks 8](../sources/matlab-checks-8.md), section 3).
- For each, record what `what`, `exist`, `which`, `help`, a call in code and `feval` do, in R2026b and R2024b.
- Keep it as a MATLAB script in `sources/`, written so it can be run again on a new release to see what changed, and record its output in a `sources/matlab-checks-N.md` file as the other runs are.

## Answer when done

The facts: where `.mlapp` follows the `.m` rules and where it does not. A difference becomes a rule of the `.mlapp` file type, through the file-type contract, and a line in the lookup rules.

## Sources

- [the lookup rules](../lookup-rules.md), sections 5 and 10
- [MATLAB checks 3](../sources/matlab-checks-3.md), for the form of a recorded run
