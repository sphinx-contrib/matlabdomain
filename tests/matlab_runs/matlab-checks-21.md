# MATLAB checks 21 (R2024b and R2026b): the export of the search path

Run on 2026-12-25 on Linux (`glnxa64`) with [search_path_export.m](search_path_export.m), which writes the files and runs the code below:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed the same.

## The code

It is the code that the documentation gives for `matlab_src_search_path`. A test compares the two.

```matlab
root = "<the project root>";
here = cd(root); root = string(pwd); cd(here);
folders = split(string(path), pathsep);
inside = startsWith(folders + filesep, root + filesep, IgnoreCase=ispc);
below = extractAfter(folders(inside), strlength(root));
for folder = below(~contains(below, filesep + "."))' + filesep
    names = string({dir(root + folder).name});
    if any(endsWith(names, [".m" ".mlapp"]) | startsWith(names, ["+" "@"]) ...
            | names == "private")
        fprintf('    "%s",\n', strrep(folder, filesep, "/"))
    end
end
```

## The project

- `real/` is the project root. `proj` is a link to it.
- `real/linked` is a link to `out/`, a folder outside the root. `real/again` is a link to `real/zeta/`.
- `real/.venv/` has a name that starts with `.`. `real-too/` starts with the text of the root.
- `real/empty/` and `real/tools/data/` have no MATLAB code. `real/apps/` has only an app, `real/priv/` only a private folder, `real/shapes/` only a class folder, and `real/v1/` only a namespace folder.
- `real/tools/private/x/` is a plain folder below a private folder, put on the path by itself.

The path is `genpath` of `real`, then more calls of `addpath`: `real/zeta` first, and `proj/v1`, through the link, last. MATLAB keeps resolved folders:

```
real/zeta
real/.venv/lib
out/ext
real-too
real/tools/private/x
real
real/.venv
real/a b
real/apps
real/empty
out
real/priv
real/shapes
real/tools
real/tools/data
real/v1
```

## What the code printed

With the root given as a full path, through the link `proj`, as a relative path and with a separator at its end, the same each time:

```
    "/zeta/",
    "/tools/private/x/",
    "/",
    "/a b/",
    "/apps/",
    "/priv/",
    "/shapes/",
    "/tools/",
    "/v1/",
```

With only `real` on the path, for the root `real`:

```
    "/",
```

For a root with nothing on the path it printed nothing. The current folder was afterwards as before.

Result: the entries are in the order of the path and start at the root. Left out are `out` and `real-too` (outside the root), `.venv` and what is below it, and the folders without MATLAB code.

Not run: macOS and Windows. For Windows, [the Windows record](windows-R2026b.md) shows that `genpath` has the same order there (section 2), and that the path holds a folder in the letter case of the disk, whatever case `addpath` was given (section 3). So the entries match the folders in letter case there too, though the export itself was not run.
