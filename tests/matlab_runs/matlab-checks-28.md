# MATLAB checks 28 (R2024b and R2026b): which namespaces and folders "See also" links

Run on 2026-12-30 on Linux (`glnxa64`) with [see_also_namespaces.m](see_also_namespaces.m), which writes the files:

- R2026b: 26.2.0.3491903, Update 4.
- R2024b: 24.2.0.3361896, Update 10.

Both printed the same, apart from the version. This adds to [checks 20](matlab-checks-20.md), section 5, where `help ZqT.sub` shows the contents of a nested namespace.

## The files

`src/` and `zqtools/` are on the search path, `extras/` is not.

| Folder                                  | Holds                                            |
| --------------------------------------- | ------------------------------------------------ |
| `src/+plot/`                            | a function `line2`; MATLAB has a function `plot` |
| `src/+geom/+util/`                      | a function; `+geom/` holds only `+util/`         |
| `src/+pkg/`                             | a function `K`                                   |
| `src/+outer/+inner/`                    | a function; `+outer/` holds only `+inner/`       |
| `extras/+offns/`, `extras/+offns/+sub/` | a function each, off the search path             |
| `zqtools/`                              | a function: a plain folder                       |

The help of `src/draw.m` ends in:

```
See also PLOT, plot, geom, Geom, geom.util, GEOM.UTIL, pkg, pkg.K, outer, outer.inner, offns, offns.sub, offns.f, zqtools, zqtools/
```

## 1. what "See also" links

With hot links on, each link written as `[target text]`:

```
See also [plot plot], [plot plot], geom, Geom, [geom.util geom.util], [geom.util geom.util], pkg, [pkg.K pkg.K], outer, [outer.inner outer.inner], offns, offns.sub, offns.f, [zqtools zqtools], [zqtools zqtools]
```

- A namespace is linked only by a name with a dot: `geom.util` and `outer.inner`, in any letter case. A name without a dot is text, also when `help` of that name shows the contents of the namespace (section 2), and `PLOT` and `plot` are MATLAB's function, not the namespace `plot`.
- A namespace off the search path is text, with or without a dot, and so is a function in it.
- A plain folder on the search path is linked, written `zqtools` or `zqtools/`.

## 2. `help` of a name

```
help geom      -> Contents of geom namespace: ...
help outer     -> Contents of outer namespace: ...
help pkg       -> Contents of pkg namespace: ...
help offns.sub -> offns.sub not found.
help zqtools   -> Contents of folder zqtools: ...      (R2024b: Contents of zqtools: ...)
```

## Not run

- Windows and macOS.
- A namespace in two folders of the search path.
