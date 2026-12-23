# MATLAB checks 5: a base class named from a class folder or a namespace folder (C1)

Run on 2026-12-22 for [ticket 05](../issues/05-rows-c.md), with the `matlab` MCP server (R2026b Update 4). Files in a scratch folder `$D`; MATLAB's current folder is `tempdir` unless a line says otherwise. Output is trimmed to the text.

## 1. Which `Near` a class inherits

Files:

- `v1/Near.m`: `classdef Near` with the property `Where = 'v1'`.
- `v2/Near.m`: the same, with `Where = 'v2'`.
- `v1/@Fold/Fold.m`: `classdef Fold < Near`.
- `v1/Plain.m`: `classdef Plain < Near`.
- `v1/+pkg/Inner.m`: `classdef Inner < Near`.

```
v1 first on the path:           Fold v1, Plain v1, pkg.Inner v1
v2 first on the path:           Fold v2, Plain v2, pkg.Inner v2
v2 first, current folder v1:    Fold v1, Plain v1, pkg.Inner v1
```

Result: MATLAB finds a base class the same way for a class in a plain folder, in a class folder and in a namespace folder: by MATLAB's current folder, then by path order. The folder that holds the class's file plays no part.

## 2. Whether a class folder or a namespace folder sees the private folder above it

Files, added to those of check 1, with only `v1` on the path:

- `v1/private/helper.m`: a function returning `'v1/private'`.
- `v1/plainCall.m`: a function that calls `helper()`.
- `v1/@Fold/callHelper.m`: a method of `Fold` that calls `helper()`.
- `v1/+pkg/callHelper.m`: a function that calls `helper()`.

```
plainCall()           -> v1/private
callHelper(Fold())    -> MATLAB:UndefinedFunction
pkg.callHelper()      -> MATLAB:UndefinedFunction
```

Result: the files of `v1/private/` are seen only by the files directly in `v1/`. Code in `v1/@Fold/` or `v1/+pkg/` does not see them.

## 3. A superclass named from inside a namespace

Run on 2026-12-23. Only `v1` is on the path. `v1/Near.m`, `v1/+a/Near.m` and `v1/+a/+b/Near.m` each have a property `Where` with their own name.

```
v1/+a/@C/C.m        classdef C < Near        -> global v1
v1/+a/+b/@C/C.m     classdef C < Near        -> global v1
v1/+a/+b/@Q/Q.m     classdef Q < a.b.Near    -> a.b.Near
v1/+a/+b/Bare.m     classdef Bare < Only     -> MATLAB:class:InvalidSuperClass   (only +a/+b/Only.m exists)
```

Result: a superclass is named by its full MATLAB name. A bare name is a class outside every namespace, also when the class's own namespace has a class of that name.

`help` reads "See also Near" the other way: in `v1/+a/+b/SeeMe.m` and `v1/+a/+b/@S/S.m` it links `a.b.Near`, the class of the same namespace.

## 4. A superclass in a private folder

```
v1/UsesHidden.m            classdef UsesHidden < Hidden   -> MATLAB:class:InvalidSuperClass   (only v1/private/Hidden.m exists)
v1/+a/+b/@P/P.m            classdef P < PNear             -> MATLAB:class:InvalidSuperClass   (only @P/private/PNear.m exists)
v1/Plain2.m                classdef Plain2 < Near         -> the same message   (v1/Near.m and v1/private/Near.m exist)
```

Result: a class in a private folder is never a superclass.

## 5. What matlabdomain does today with an ambiguous superclass

Built on 2026-12-23 at `d26d7e5e`, with `v1/Near.m` and `v2/Near.m` both described, `:members:`, `:inherited-members:` and `matlab_inherited_members = True`. `Fold` (`v1/@Fold/Fold.m`), `a.b.C` (`v1/+a/+b/@C/C.m`) and `Other` (`lib/Other.m`) behave alike; `Plain` (`v1/Plain.m`) finds `v1/Near.m`.

| `:show-inheritance:` | `matlab_link_shadowed_files_to_chooser_pages` | "Bases:" line                  | Inherited members | Warning about the superclass |
| -------------------- | --------------------------------------------- | ------------------------------ | ----------------- | ---------------------------- |
| on                   | off (default)                                 | `Near` as text                 | none              | `mat.ambiguous`              |
| on                   | on                                            | `Near`, links the chooser page | none              | none                         |
| off                  | either                                        | no line                        | none              | none                         |
