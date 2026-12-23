# Checks 7: rows D and E, in MATLAB and in Sphinx (ticket 06)

Run on 2026-12-23 for [ticket 06](../issues/06-rows-d-and-e.md), on Linux. MATLAB: the `matlab` MCP server, R2026b Update 4. Sphinx: 9.2.0 with this branch at `6162a736`, on small projects in a scratch folder. Output is trimmed.

## 1. The order of methods (D4, MATLAB)

`@Ordered/Ordered.m` has the properties `zed`, `alf`; an inline method `zeta`; the declarations `beta(obj)` and `alpha(obj)`, whose code is in `beta.m` and `alpha.m`; and, in a second block, an inline method `aaa`. `gamma.m` is in the folder and not declared.

```
methods('Ordered')         -> Ordered aaa alpha beta gamma zeta
?Ordered, MethodList       -> alpha beta zeta aaa Ordered gamma empty
properties('Ordered')      -> zed alf
```

Result: no list of MATLAB gives the methods in the order the class file declares them. `methods` sorts by name; the metaclass puts the declared methods with a file of their own first, by name.

## 2. A signature line for another namespace (D2, MATLAB)

The help text of `+pkg/f.m` starts with `other.f(x) -> z`.

```
help pkg.f -> other.f(x) -> z
```

Result: `help` prints the line as it is and reads no signature from it.

## 3. A comma in a default value (D3, Sphinx)

```
written: .. mat:function:: f(delimiter=",", x={1,2}, y='a[1]')
shown:   f(delimiter=", ", x={1, 2}, y='a, [1, ]')
```

Result: the page shows other code than was written. A comma in a text gets a space, and a `[` in a text is read as the mark of an optional argument.

## 4. Incremental builds (E2, E3, E4, Sphinx)

- **E2.** `.. mat:namespace:: missing` gives `mat.not_found` in the first build, nothing in the second build without an edit, and `mat.not_found` again with `-E`.
- **E3.** A page describes `Cls` and its method `area` by hand. After `area` is renamed `region` in `Cls.m`, the build reads no page. Today nothing is lost: a build with `-E` gives no warning for `area` either. Under Q52 and Q59 of [the lookup rules](../lookup-rules.md) it would.
- **E4.** Two API pages; a build without `matlab_apidoc_output_dir`; then the setting is added and the project built (0 pages read); then `api/p0.rst` is deleted and the project built: `api/p0.html` stays.

The cause of E4: `Builder.build` pickles the environment only when a page was read or an `env-get-updated` callback returned one. The build that adds the setting does neither, so the list of API pages it made (`PageRecords.output_pages`) is lost.

A fix tried on a scratch copy: `html_output`'s `updated` also returns the root document when `output_pages` changed. That build writes one page, the build after it writes none, and `api/p0.html` is removed with its source.

## 5. A sidecar doc on two pages (D1, Sphinx)

- On `a-guide` and `z-api`: `` :mat:sidecar:`notes.rst` `` links to `a-guide`, without a warning about the sidecar doc.
- On `guide/start` and on `api/global`, which `scmd apidoc` wrote: it links to `api/global`.
- A label in the sidecar doc gives `duplicate label`, and an object it describes by hand gives `mat.duplicate`, whose two places are the same line of the same file.

## 6. The line of a missing reference (D5, Sphinx)

```matlab
11  % Plain paragraph with
12  % :mat:func:`missing_two` on its second line.
```

```
f.m:docstring of f.m:11: WARNING: mat:func reference target not found: missing_two [ref.func]
```

Result: Sphinx reports the line where the paragraph starts, in any help text. It has nothing to do with NumPy: the review met it in a NumPy-style section that `sphinx.ext.napoleon` rewrote, where the line is that of the entry.
