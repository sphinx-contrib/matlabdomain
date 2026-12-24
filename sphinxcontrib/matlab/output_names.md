# `output_names`

## Purpose

`output_names` names what the package writes: the **API pages**, and the **stable addresses** `mat/ref/...` and `mat/name/...` below the HTML output. Both are file names made from **path references** and **MATLAB names**, which may hold any character. So both use one set of rules: an escape for every character a file name cannot hold, rules for names that would collide in one folder, and a cut for names too long for a file system.

Four modules call it. Each gets the same name for the same thing here, so they need not know each other:

- `apidoc.pages` names the API pages it generates, and reports each name collision as a warning.
- `html_output` writes the address files.
- `domain` links to the **chooser page** of a MATLAB name, the page that lists every object that has the name.
- `external` tells another project's chooser items from its objects, with `is_name_address` alone.

The module hides the rules. It is pure: it reads no file, keeps nothing between calls and gives the same names on every system. The one thing a file system decides, whether an output folder takes two names that differ only in case as one file, a caller of the address functions answers through `folds_case`. The rules that make a stable address cannot change after 1.0.0, because published links point at the addresses.

## Layer and imports

Layer 2.

- Imports: `naming`; also the standard library (`hashlib`, `urllib.parse`, `collections.abc`, `dataclasses`, `typing`).
- Imports no Sphinx and no docutils.
- Called by: `domain`, `external`, `html_output`, `apidoc.pages`.
- Calls at run time: the `folds_case` that a caller of `ref_addresses` or `name_addresses` passes; `domain` and `html_output` pass `owned_files.folds_case` for the output folder.

It takes a parsed `naming.PathReference` and splits no text. It reads the fields `folders`, `file`, `member`, `separator` and `namespace` of one, and `stem` and `extension` of a **sidecar doc**'s, a Markdown or reST file kept next to the code, which gets an API page of its own (see API pages).

## Public interface

`api_page_names`, `namespace_page_names`, `ref_addresses` and `name_addresses` take the whole set of one call at once, because a name's escaping depends on its siblings. Each gives every input a name, `api_page_names` in `PageNames.names` and the others as a dict: a path with `/` between parts and no suffix, whatever the order of the inputs. `ranged_page_name`, `address_uri` and `is_name_address` work on one name or address. The module raises no exception of its own and gives no warning. A collision comes back as data, a `Collision`, and `apidoc.pages` reports it.

### The rules

The rules escape **segments**: a folder name, the last segment of a reference, or a MATLAB name.

The **last segment** of a reference is the part after its folders:

- a file: its file name, `Cls.m`;
- a **member**: the file, the separator and the member key, `Circle.m.area`;
- a namespace reference, `/+a/+b`: its last folder, `+b`, with the folders before it as its folders;
- the root or a folder: none. Its page is the own page of the output folder it becomes, `<folders>/index`. The root of the API pages is the one exception: its page is `root` (see API pages).

So the folders and the last segment are the reference's text, and two references with one text get one name.

**Escaping.** A segment is escaped in three steps.

1. The characters `A-Z a-z 0-9 _ . + @ -` stay. Every other character, `~` included, becomes `~XX` for each byte of its UTF-8 form, with upper-case hex digits. `/` in a member key or a name is such a character. A lone surrogate, which a file name that is not UTF-8 gives on Linux, takes the bytes of Python's `surrogatepass`, so escaping never fails.
2. If the result up to its first `.` is a Windows device name in any letter case (`CON`, `PRN`, `AUX`, `NUL`, `COM0` to `COM9`, `LPT0` to `LPT9`), its first character is escaped. A folder's segment is tested once, alone. A page's segment is tested twice, and its first character is escaped when either test finds a device:
   - the segment alone: `NUL` is `~4EUL` with every suffix, `_x` included;
   - the page's file name, the segment with the suffix after it, because a suffix without a `.` joins the segment: with the suffix `l`, the name `nu` is `~6Eu`, since `nul` is a device; with `.html` it stays `nu`.

   So neither a stable address (the name, without a suffix) nor its file (with the suffix) is a device name. An API page's suffix, `.rst`, starts with a `.`, so for it the second test changes nothing.

3. A `.` at the end is escaped.

| Segment                                 | Escaped                                      |
| --------------------------------------- | -------------------------------------------- |
| `+pkg`, `@Cls`, `Cls.m.area`, `a_b-c.d` | unchanged                                    |
| `my folder`                             | `my~20folder`                                |
| `données`                               | `donn~C3~A9es`                               |
| `~x`                                    | `~7Ex`                                       |
| `50%#`                                  | `50~25~23`                                   |
| `lib.slx/Group/Gain`                    | `lib.slx~2FGroup~2FGain`                     |
| `aux`, `AUX.m`, `com1.m.rst`, `Lpt9`    | `~61ux`, `~41UX.m`, `~63om1.m.rst`, `~4Cpt9` |
| `COM10`, `auxiliary`                    | unchanged                                    |
| `x.`, `nul.`                            | `x~2E`, `~6Eul~2E`                           |

**Siblings.** The names form a tree of output folders: each folder name is a folder in the output, and each last segment is a page in its folder. Every output folder also has a page of its own, named below. A page's file is its name with the suffix of the output:

- `.rst` for API pages;
- for addresses, the `suffix` the caller gives: the builder's `out_suffix`, `.html` unless `html_file_suffix` says otherwise. It may be empty or have no `.`.

A sibling's **file-system name** is a folder's name or a page's file. In each output folder, after the segments are escaped, these rules run in this order:

4. A folder whose name starts with `_` gets that `_` escaped: `_util/` is `~5Futil/`. A page keeps it.
5. For API pages only: siblings whose file-system names are equal in lower case (`str.lower`), to each other or to the file of the folder's own page, each get every upper-case ASCII letter escaped: `Utils/` and `utils/` are `~55tils/` and `utils/`. The hex digits of an escape that is there already stay: `Données/` is `~44onn~C3~A9es/`. Stable addresses skip this rule: their **case twins**, siblings whose file-system names are equal in lower case, keep their exact names (see Stable addresses).
6. A folder named like the file of a sibling page, compared in lower case, gets one character escaped:
   - a name with a `.`: its last `.`. Beside the page `guide-md`, the folder `guide-md.rst/` is `guide-md~2Erst/`.
   - a name without a `.`, which a suffix without one makes possible: its first character outside an escape `~XX`. With the suffix `""`, the folder `+geom/` beside the page `+geom` is `~2Bgeom/`, and the folder `nul/` beside the page `nul` (both `~6Eul` by rule 2) is `~6E~75l/`. The `~` of `~6E` stays, because escaping it would give `~7E6Eul/`, which rule 1 makes of a folder named `~6Eul/`.
   - a name made only of escapes: the `~` of the first one (see the invariants).

   For API pages rule 5 runs first, so the folder and the page have no upper-case letter left, and comparing in lower case is comparing them as they are. For addresses the folder keeps its letters: with the suffix `""`, the folder `Ab/` beside the page `Ab` is `~41b/`, and the folder `aB/` is `~61B/`. Rule 6 escapes a character that no other rule escapes at that place, so a folder never shares its name with a page's file, in any case.

7. A sibling whose file, as rule 8 leaves it, still equals, in lower case, the file of the folder's own page or of a split page of it gets its first character outside an escape escaped, as in rule 6, and rule 8 then shortens the result. The test looks at the name rule 8 leaves because that is the file that is written: a long name is never `tocfile`, but its shortened form can be. A split page's name is the own page's name, `-` and a number of 2 or more without a leading zero, as `ranged_page_name` makes it: `index-2`, not `index-1` or `index-02`. So a page `index` is `~69ndex`, and a folder `index-2.rst/` is `~69ndex-2.rst/`, because the file of the second page of its folder's own page is `index-2.rst`. At the top, the own page is `tocfile` (see API pages). With the `tocfile` `~7Ex.m`, the page of the file `~x.m` is `~7Ex.m` by rule 1, the same as `tocfile`, so rule 7 makes it `~7E~78.m`. The `~` of `~7E` stays, because escaping it would give `~7E7Ex.m`, which rule 1 makes of a file named `~7Ex.m`.

For example, in one output folder of API pages, with the suffix `.rst` and the own page `index`:

| Siblings in the project                        | Names                             | By the rules |
| ---------------------------------------------- | --------------------------------- | ------------ |
| the folder `_util/` and the page `_x.m`        | `~5Futil/`, `_x.m`                | 4            |
| the folders `Utils/` and `utils/`              | `~55tils/`, `utils/`              | 5            |
| the folder `guide-md.rst/`, sidecar `guide.md` | `guide-md~2Erst/`, `guide-md`     | 6            |
| the folder `Guide-md.rst/`, sidecar `guide.md` | `~47uide-md.rst/`, `guide-md`     | 5            |
| the folder `Guide-md.rst/`, sidecar `Guide.md` | `~47uide-md~2Erst/`, `~47uide-md` | 5, then 6    |
| the folder `index.rst/`                        | `~69ndex.rst/`                    | 5, then 7    |
| the folder `index-2.rst/`                      | `~69ndex-2.rst/`                  | 7            |

Rules 5 and 6 report what they find: every row but the first and the last gives a `Collision`.

The `.rst` folders in rules 6 and 7 and in this table show how the rules work, but `walk` leaves such folders out of a project (see the invariants). So for API pages rule 6 never runs, and rule 7 changes only a page at the top that clashes with `tocfile` or a split page of it. The folder cases matter for addresses, whose suffix is not one that `walk` refuses: `x.htm/` beside the page `x` with the suffix `.htm`, `+shapes/` beside the page `+shapes` with `""`.

**Long names.** Escaping can make a name three to nine times longer: `é` is `~C3~A9`, and rule 5 makes each upper-case letter of an API page three characters. A file system holds at most 255 bytes in one name, on Linux, macOS and Windows alike, and MATLAB allows names of 2048 characters. So, as the last step, after rules 4 to 7 (rule 7 tests the names as this rule leaves them):

8. A segment longer than 180 characters keeps its first 160 characters, or 159 or 158 where the 160th would end inside an escape `~XX`, and gets `~~` and the first 16 hex digits, upper case, of the SHA-256 of the whole segment as rules 1 to 7 left it, in UTF-8. Siblings whose results are still equal in lower case get all 64 hex digits instead. A shortened segment is at most 178 characters (160, `~~` and 16 digits), or 226 with 64 digits, all ASCII. So a file name stays within 255 bytes for a suffix of up to 20 bytes: 226 and 20 leave 9 bytes for a split page's `-<number>`.

`~~` never comes from rules 1 to 7, which write `~` only before two hex digits, so a shortened segment is told from any other. Rule 8 shortens every segment alike: a folder name, the whole last segment of a page (a file, a member with its file and separator, a namespace reference's last folder, a sidecar doc's page), a MATLAB name and the name of a namespace page. A split page's `-<number>` is added to the shortened name. The rule bounds one name; a deep folder tree can still make a whole path longer than a system allows.

| Segment                                                           | After rule 8                                                        |
| ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| at most 180 characters                                            | unchanged                                                           |
| `é` 50 times and `.m`: `~C3~A9` 50 times and `.m`, 302 characters | `~C3~A9` 26 times, `~C3`, then `~~B75E63AE74B069C2`: 177 characters |

### API pages

```python
@dataclass(frozen=True)
class Collision:
    folder: str
    names: tuple[str, ...]


@dataclass(frozen=True)
class PageNames:
    names: dict[PathReference, str]
    collisions: tuple[Collision, ...]


def api_page_names(
    references: Iterable[PathReference],
    sidecars: Iterable[PathReference] = (),
    *,
    tocfile: str = "index",
) -> PageNames: ...
```

The names of pages that mirror the folder tree, for folder grouping and for one page per file. A name is a Sphinx document name relative to the output folder: `/` between parts, no suffix.

- A folder `a/+p/` is `a/+p/index`. A file `a/+p/Cls.m` is `a/+p/Cls.m`.
- A sidecar doc `a/guide.md` is the page `a/guide-md`: its `stem`, `-`, and its `extension` without the dot, so the name keeps no suffix that a toctree would drop. That name is its last segment.
- An output folder's own page is `index`; at the top it is `tocfile`, the name the user sets in `matlab_apidoc_tocfile`.
- The root folder `/` is `root`, and when it is split, `root-2`, `root-3` and on. These clash with `tocfile` when `tocfile`, in lower case, is `root`, or `root`, `-` and a number of 2 or more without a leading zero. Then the root folder is `~72oot`, and the `tocfile` page keeps the name the user chose. The root folder takes no part in the sibling rules.
- `collisions`: one entry for each group that rule 5 or 6 finds, sorted. A group of rule 5 may be one name that equals the file of its folder's own page, such as a page at the top that clashes with `tocfile` (the page of `~x.m` in rule 7); rule 7 then changes it. `folder` is the output folder, `""` at the top. `names` are the group's names as they are in the project, sorted, a folder's with `/` at its end.

```python
def namespace_page_names(
    namespaces: Iterable[str | None],
    *,
    tocfile: str = "index",
    taken: Collection[str] = (),
) -> dict[str | None, str]: ...
```

The names of the pages of namespace grouping, all at the top of the output folder.

- `None` is the **global namespace**. Its page is `global`, which no namespace can be called.
- A **namespace** `a.b` is that name escaped as one segment: `a.b`.

Then three steps run, in this order:

- Names that are equal in lower case each get every upper-case ASCII letter escaped, as in rule 5 of the sibling rules.
- A name gets its first character escaped when, in lower case, the name as rule 8 leaves it:
  - is `tocfile`, or `tocfile` is that name, `-` and a number of 2 or more without a leading zero; or
  - is in `taken`.

  The test runs again on the escaped name, until no name is reserved, since an escape can land on the other reservation: with `tocfile = "x.m"`, the page of the file `x.m` at the top is `~78.m`, so the namespace `x.m` is first `~78.m`, which is in `taken`, and then `~78~2Em`.

- Rule 8 shortens a name longer than 180 characters, the names being siblings.

`taken` holds the lower-case names of other pages at the top, the pages of single files, as `api_page_names` gives them: shortened where they are long. So the test looks at a name as rule 8 leaves it, too: the namespace `p…p.m` and the file `p…p.m` at the top, each of 182 characters, would otherwise get one page. With `tocfile = "global"`, the global namespace's page is `~67lobal`. With `tocfile = "global-2"` it is `~67lobal` too, so the pages of a split global namespace are `~67lobal` and `~67lobal-2`, and `global-2` is the `tocfile` page alone. The rule does not look at the page size, so a name stays the same when a namespace grows to a second page.

```python
def ranged_page_name(name: str, number: int) -> str: ...
```

The name of one page of a split page: `name` for `number` 1, `<name>-<number>` from 2 on (`global-2`, `a/index-3`).

### Stable addresses

```python
STABLE_FOLDER = "mat"


def ref_addresses(
    references: Iterable[PathReference],
    *,
    suffix: str,
    folds_case: Callable[[str], bool] | None = None,
) -> dict[PathReference, str]: ...


def name_addresses(
    names: Iterable[str],
    *,
    suffix: str,
    folds_case: Callable[[str], bool] | None = None,
) -> dict[str, str]: ...
```

The address of each reference and of each MATLAB name: a page name below the HTML output folder, with `/` and no suffix, as `api_page_names` gives one. Its file is the address and `suffix`, the builder's `out_suffix`; its URL is `address_uri`. The sibling rules compare file names, so the suffix is an input though it is not in the result: with `.htm`, a folder `x.htm/` beside a page `x` is escaped, and a folder `x.html/` is not.

- A reference is `mat/ref/<folders>/<last segment>`. A folder is `mat/ref/<folders>/index`, and the root folder `mat/ref/index`. The own page of every output folder is `index`.
- A name is `mat/name/<name>`, the name as one segment. The names are siblings in one folder whose own page is `index`.
- The sibling rules need all references, or all names, of the build at once. So these take the whole set, and every caller passes the same set: the **objects** the pages describe.

**Case twins.** Rule 5 does not run for addresses, so an address keeps the exact name: `CaseDemo` is `mat/name/CaseDemo` whether or not `casedemo` is documented too. Case twins are the siblings of one output folder whose file-system names are equal in lower case but differ: two names, two references (the members `Circle.m.area` and `Circle.m.Area`), or two folders (`Utils/` and `utils/`). Rules 6 and 7 compare in lower case, so a folder and a file, or a sibling and the folder's own page, are never twins: the name `Index` is `mat/name/~49ndex` by rule 7. A long twin is no twin after rule 8, whose hash of the exact name sets it apart.

On a file system that keeps case apart, twins are files or folders of their own. On one that ignores case (Windows, macOS by default), they would be one. `folds_case` says which it is. It is called with the address of the output folder that holds twins, such as `mat/name` or `mat/ref/geom`, at most once for each folder, and only for one that holds twins:

- `None`, or an answer of false: the twins keep their exact names.
- True: the twins share one name, the first of their spellings in Python's sorted order (`CaseDemo` before `casedemo`). Folders are merged first, from the top, so the files of twin folders are compared in the one folder they share: with `mat/ref` taking twins as one, `utils/a.m` is `mat/ref/Utils/a.m` beside `Utils/b.m`.

So a result with a `folds_case` that answers true has no two files and no two folders in one output folder that are equal in lower case, and each address is a spelling of the exact one. `html_output` writes one chooser page at a shared address.

| Reference or name                                           | Address, with the suffix `.html`                       |
| ----------------------------------------------------------- | ------------------------------------------------------ |
| `/tools/`                                                   | `mat/ref/tools/index`                                  |
| `/+shapes` (a namespace reference)                          | `mat/ref/+shapes`                                      |
| `/+shapes/Circle.m.area`                                    | `mat/ref/+shapes/Circle.m.area`                        |
| `/my folder/spaced.m`                                       | `mat/ref/my~20folder/spaced.m`                         |
| `Manual` beside `manual`                                    | `mat/ref/Manual`, `mat/ref/manual`                     |
| `Manual` beside `manual`, where `mat/ref` folds case        | `mat/ref/Manual` for both                              |
| the names `CaseDemo` and `casedemo`                         | `mat/name/CaseDemo`, `mat/name/casedemo`               |
| the name `shapes.Circle.area`                               | `mat/name/shapes.Circle.area`                          |
| the name `index`                                            | `mat/name/~69ndex`                                     |
| `/+shapes` beside `/+shapes/Circle.m`, with the suffix `""` | `mat/ref/+shapes`, and the folder `mat/ref/~2Bshapes/` |

```python
def address_uri(address: str, *, link_suffix: str) -> str: ...
```

The address as a relative URL, for an inventory and for links, built as Sphinx's `get_target_uri` builds a page's: `urllib.parse.quote(address) + link_suffix`. `link_suffix` is the builder's, which `html_link_suffix` sets and which is `out_suffix` by default. The suffix is not quoted. Of the characters an address can hold, only `+` and `@` change, to `%2B` and `%40`: `mat/ref/%2Bshapes/Circle.m.html` with `.html`, and `mat/name/helper` with `""`.

```python
def is_name_address(location: str) -> bool: ...
```

True when the path of `location` starts with `mat/name/`. `location` is an address as an `objects.inv` holds it, relative to the root of the other project's output: intersphinx joins it to the target URI of `intersphinx_mapping`, and `external` takes that URI off again, so where the other project is deployed changes nothing. An inventory entry at such an address stands for a MATLAB name that several objects have. `mat/name/helper.html` and `mat/name/helper.html#x` are; `mat/ref/a/helper.m.html`, `x.html?to=/mat/name/`, `api/mat/name/x.html` (a page of a project without stable URLs) and `mat/ref/mat/name/f.m.html`, the object of a file in a folder `mat/name/` of the project, are not.

## Invariants

- A name holds only `A-Z a-z 0-9 _ . + @ - ~` and `/`. Each is safe in a file name on every supported system, in a URL path and in an HTML id. No segment is longer than 226 characters, so a file name stays within the 255 bytes a system allows for one name, for a suffix of up to 20 bytes. The length of a whole path is not bounded.
- Inputs with different texts get different names: escaping keeps them apart, and a shortened segment differs from its siblings by its hash, all 64 digits of it where 16 are not enough. Case twins that `folds_case` merges are the one exception: they share a name on purpose. This holds when:
  - every file has the extension of a file type and every sidecar doc a suffix, as the project's files do. Otherwise, for API pages, a file named `root` at the top would share the root folder's `root`, and a file `a/guide-md` the page of the sidecar doc `a/guide.md`;
  - no folder is named like a file of a file type or a sidecar doc (`.md`, `.rst`), in any letter case, as `walk` ensures. Otherwise, for API pages, a folder `root.rst/` at the top would share the root folder's file `root.rst`;
  - `tocfile` holds a character outside the escapes `~XX`;
  - no name is made only of escapes after rules 1 to 5. Rules 6 and 7 escape the `~` of the first escape of such a name, and another name can already be the result. With the suffix `""`, take a file ` ` (a space) without an extension beside the folders ` /` and `~20/`: rule 1 makes the folder `~20/` into `~7E20/`, and the page ` ` and the folder ` /` both `~20`; then rule 6 makes that folder `~7E20/` too.

  Escaping a segment that rule 8 did not shorten can be undone, because `~` is escaped; a shortened one cannot. No caller undoes an escape: `mat/refs.js` and the inventory map an anchor or a name to its address.

- Among the names that the sibling rules give in one result, no output folder is equal in lower case to a file. Of API pages, no two files are equal in lower case either. Of addresses, two files or two folders may be, as case twins; with a `folds_case` that answers true for their folder, they are not, because the twins share one name.
- A result has exactly the inputs as keys and does not depend on their order.
- A name depends on the text of its reference, on the references it collides with, for a stable address on its suffix (rules 2 and 6), and on the answers of `folds_case`, and on nothing else. A reference keeps its name when others are added, unless it or one of its folders collides with one of them; for a stable address, a case twin is no collision unless its folder folds case.
- Two references with one text get one name: the method `m` of `Odd.m` and the file `Odd.m.m` (CHF-19).
- No segment of a name is a Windows device name, ends in `.` or, for a folder, starts with `_`.
- The same on every operating system for the same answers of `folds_case`. Nothing is read from disk and nothing is kept between calls.
- The rules that make a stable address, from `ref_addresses` and `name_addresses`, cannot change after 1.0.0: the escapes, the sibling rules, rule 8's shortening and the layout of `mat/`. Published links and bookmarks point at the addresses, and a changed rule would break them without a warning, so a change needs a major release. The names of API pages, from `api_page_names` and `namespace_page_names`, are no stable addresses and are not bound by this. Why addresses keep the exact names of case twins, and what a later change would break, is in `.agents/adr/0005-exact-names-in-stable-addresses.md`.

## Errors and warnings

This module raises no exception of its own and gives no warning. `ranged_page_name` expects a `number` of 1 or more.

`apidoc.pages` reports each `Collision` as one `mat.apidoc` warning; its spec holds the texts, one for a group of names and one for a single name that equals its folder's own page. For stable addresses the same rules run, but rule 5, and nothing is reported: case twins are valid MATLAB and no fault of the project.

The text of a reference has one form in each place, and the forms are meant to differ (CHF-21). For `/données/my f(2).m`:

| Where                               | Rule                                                                                                                  | The leading `/`    | Example                                     |
| ----------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------ | ------------------------------------------- |
| the name of an API page             | "Escaping" above: all but `A-Z a-z 0-9 _ . + @ -` as `~XX` for each byte of UTF-8                                     | left out           | `donn~C3~A9es/my~20f~282~29.m`              |
| an address, the file                | the same                                                                                                              | follows `mat/ref`  | `mat/ref/donn~C3~A9es/my~20f~282~29.m`      |
| an address in a URL (`address_uri`) | the same, then `+` as `%2B` and `@` as `%40`                                                                          | follows `mat/ref`  | `mat/ref/donn~C3~A9es/my~20f~282~29.m.html` |
| an **anchor** (`naming.anchor`)     | ASCII but letters, digits and `- . _ ! $ & ' ( ) * + , ; = : @ /` as `~XX`; every character that is not ASCII is kept | kept, after `mat-` | `mat-/données/my~20f(2).m`                  |

## Scenarios

| Scenario                     | What it shows of this module                                                                                                                                           | Status                                                                                                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-ANCHORS-02                | The address files of a build: folders, files, members and a namespace object under `mat/ref/`, MATLAB names under `mat/name/`.                                         | As pinned.                                                                                                                                                                   |
| CH-ANCHORS-07                | `my folder/` and `données/` in addresses as `~20` and `~C3~A9`; `+shapes/` and `@Box/` in inventory URIs as `%2B` and `%40`.                                           | Stays (CHF-21, wontfix).                                                                                                                                                     |
| CH-NAMES-08                  | The addresses of folders: `mat/ref/donn~C3~A9es/index.html`.                                                                                                           | As pinned.                                                                                                                                                                   |
| CH-FAULT-08                  | A file name that is not ASCII: `mat/ref/caf~C3~A9.m.html`.                                                                                                             | As pinned.                                                                                                                                                                   |
| CH-CONFIG-08                 | Two references that differ only by case, `Manual` and `manual`: `mat/ref/Manual.html` and `mat/ref/manual.html`.                                                       | Changes (ADR 0005): the pinned snapshot has `mat/ref/~4Danual.html`, by rule 5, which no longer runs for addresses. The scenario comes over with PR 9, with the new address. |
| CH-ANCHORS-04, CH-ANCHORS-05 | The chooser page of the name `helper` is at `mat/name/helper.html`, in the link and in the inventory.                                                                  | As pinned.                                                                                                                                                                   |
| CH-ANCHORS-08                | A method and a file whose references read the same get one address, `mat/ref/Odd.m.m.html`.                                                                            | An accepted cost (CHF-19): `/Odd.m.m` reads as the member `m` of `/Odd.m`, so the file of that name cannot be written on a page. MATLAB cannot call it either.               |
| CH-REFS-08                   | `is_name_address`: an inventory entry at `mat/name/...` is another project's chooser page.                                                                             | As pinned.                                                                                                                                                                   |
| CH-APIDOC-01                 | Namespace grouping: the pages `global`, `a`, `a.b`, `nmpkg`.                                                                                                           | As pinned.                                                                                                                                                                   |
| CH-APIDOC-02                 | Folder grouping: pages that mirror the folder tree, `donn~C3~A9es/index`, `my~20folder/index`, the root folder's `root`; one page per file, `my~20folder/nm_spaced.m`. | As pinned.                                                                                                                                                                   |
| CH-APIDOC-05                 | Split pages `global-2` to `global-4`; with `tocfile = "global"` the global namespace's page is `~67lobal`.                                                             | As pinned.                                                                                                                                                                   |

No scenario covers device names, a leading `_`, a folder named like a page's file, a collision with a folder's own page or a split page of it, a `tocfile` that ends in `-` and a number, a member key with `/`, or `taken`. A unit-test table of names covers each rule, and a property test over random references checks the first four invariants. The table also has the rows that the agent review of #380 asked for:

- A `tocfile` that names a split page (Finding 3): `tocfile` `global-2` and `GLOBAL-2` give the global namespace `~67lobal`, `root-2` gives the root folder `~72oot`, `api-2` changes nothing, and a folder `index-2.rst/` is `~69ndex-2.rst/`.
- The suffix in the sibling rules and in URLs (Finding 2, third round): the addresses of one set with `.html`, `.htm`, `""` and `_x`; the folder `x.htm/` beside the page `x` with the first two; a namespace object beside its folder with the last two; and `address_uri` with `link_suffix` `".html"`, `""` and `"?v=2"`, which stays unquoted.
- The suffix in rule 2's device test (Finding 2, fifth and sixth rounds): the name `nu` with the suffixes `l` and `.html`, and `co` with the suffix `n`; `NUL` with the suffixes `_x`, `.html` and `""`, each `~4EUL`.
- Long names, rule 8 (Finding 4): a segment of 180 and of 181 characters, a cut that would split an escape at each of its two places, the example above, a MATLAB name and a member key of 2048 characters, a folder of 30 CJK characters, and two long names that differ only in case: as addresses they keep their letters and differ by their hashes, and as API pages rule 5 lengthens them before rule 8 shortens them. The property test draws long names too and checks that no segment passes 226 characters.
- Case twins (ADR 0005): the names `CaseDemo` and `casedemo` and the members `Circle.m.area` and `Circle.m.Area` with their exact names, and sharing the first spelling where their folder folds case; a folder that folds case beside one that does not; twin folders, whose files are compared in the folder they share; twins that rules 7 and 8 set apart, which are not merged; and that `folds_case` is asked once for a folder, and only for one with twins. The property tests check the addresses with no `folds_case` and with one that always answers true, against the invariants above.
- Long names and the reservations (Finding 1 of the contract pass of #381): a page at the top whose shortened name is `tocfile`, and a namespace whose shortened name is `tocfile` or in `taken`, the page of a file with the namespace's text. In its second round: a namespace that both reservations hit, where the escape for `tocfile` lands on the page in `taken`, with a short name and with a long one.
