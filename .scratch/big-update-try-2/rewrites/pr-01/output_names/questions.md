# Reader questions for sphinxcontrib/matlab/output_names.md

Reader: a maintainer who knows Sphinx and Python but not this module.
Key points come from `sphinxcontrib/matlab/output_names.py`, `tests/test_output_names.py`, `pyproject.toml`, the ticket `.scratch/big-update-try-2/issues/02-pr-01-foundation.md`, `.scratch/big-update-try-2/decisions.md`, `GLOSSARY.md` and the specs of the calling modules, not from the page.
An answer is **right** when it has every key point, **partial** when it has some, **wrong** when it has none or contradicts one.

## Q1. What does this module name, who calls it, and what is it allowed to depend on?

Key points:

- (a) It names two things from one set of rules: API pages (Sphinx document names, `/` between parts, no suffix: `api_page_names`, `namespace_page_names`, `ranged_page_name`) and stable addresses below the HTML output, `mat/ref/...` and `mat/name/...` (`ref_addresses`, `name_addresses`, with `address_uri` and `is_name_address`).
- (b) It sits in layer 2 and imports only `naming` and the standard library; it imports no Sphinx and no docutils, and it reads no file, so it gives the same names on every system.
- (c) Its callers are `html_output` (writes the address files), `domain` (links to a name's chooser page), `apidoc.pages` (names the generated pages) and `external` (uses `is_name_address` alone to recognize another project's chooser items).

Source: (a) `output_names.py` lines 1-8 and the functions at lines 353, 390, 438, 459, 488, 513, 533; (b) `output_names.py` lines 10-15, `pyproject.toml` lines 119-137 (layer `output_names | owned_files | file_text | container`) and 166-184 (no Sphinx or docutils), decisions.md item 12; (c) `html_output.md` lines 13 and 61-64, `domain.md` line 169, `apidoc/pages.md` lines 13, 119-135, `external.md` lines 66 and 123.

## Q2. How is one segment (a folder name, a file name, a member, a MATLAB name) escaped, and what is the "last segment" of a reference?

Key points:

- (a) The characters `A-Z a-z 0-9 _ . + @ -` stay; every other character, `~` and `/` included, becomes `~XX` for each byte of its UTF-8 form, upper-case hex (`my folder` is `my~20folder`, `~x` is `~7Ex`); a lone surrogate takes the bytes of `surrogatepass`, so escaping never fails.
- (b) A Windows device name (`CON`, `PRN`, `AUX`, `NUL`, `COM0`-`COM9`, `LPT0`-`LPT9`), tested up to the first `.` in any case, gets its first character escaped (`aux` is `~61ux`); a page's segment is tested alone and with its file suffix appended, so `nu` with the suffix `l` is `~6Eu`. A `.` at the end is escaped (`x.` is `x~2E`).
- (c) The last segment is the file name; for a member it is the file, the separator and the member key (`Circle.m.area`); for a namespace reference (`+a/+b`) it is the last folder; a folder or the root has none and gets its folder's own page `index`.

Source: (a) `output_names.py` lines 20 and 40-46, `tests/test_output_names.py` lines 65-96; (b) `output_names.py` lines 21-24 and 64-80, tests lines 99-116; (c) `output_names.py` lines 198-208 and 317-322, tests lines 553-575.

## Q3. What happens when two names would clash in one output folder, in what order, and what gets reported?

Key points:

- (a) Rule 4: a folder whose name starts with `_` gets the `_` escaped (`_util/` is `~5Futil/`); a page keeps it.
- (b) Rule 5, for API pages only: siblings whose file-system names (a folder's name; a page's name plus the suffix) are equal under `str.lower`, to each other or to the file of the folder's own page, get every upper-case ASCII letter escaped, keeping the hex digits of escapes already there (`Utils/` is `~55tils/` beside `utils/`; `Données/` is `~44onn~C3~A9es/`). Stable addresses skip it: case twins keep their exact names (`mat/ref/Manual` beside `mat/ref/manual`), and share the first spelling only where `folds_case` says their output folder takes them as one (ADR 0005).
- (c) Rule 6, after rule 5: a folder named like a sibling page's file, compared in lower case, gets its last `.` escaped (`guide-md.rst/` is `guide-md~2Erst/`), or, with no `.`, its first character outside a leading escape (`+geom/` is `~2Bgeom/` with suffix `""`). Rule 7: a sibling equal in lower case to the own page's file or a split page of it (`index-2`, not `index-1` or `index-02`) gets its first character outside a leading escape escaped (`index-2.rst/` is `~69ndex-2.rst/`).
- (d) Only rules 5 and 6 produce a `Collision` (output folder, `""` at the top; the names as in the project, sorted, a folder's ending in `/`); the module raises and warns nothing itself, `apidoc.pages` turns each `Collision` into a `mat.apidoc` warning, and address collisions are not reported.

Source: (a) `output_names.py` line 236, tests lines 241-251; (b) `output_names.py` lines 83-98 and 241-250, tests lines 275-326; (c) `output_names.py` lines 101-109 and 252-266, tests lines 267-274, 327-408 and 642-674; (d) `output_names.py` lines 164-179 and 296-308, tests lines 420-455, `apidoc/pages.md` line 214, `ref_addresses` at lines 480-485 drops the collisions.

## Q4. A MATLAB name may be 2048 characters and escaping can grow it ninefold. How does a name stay within a file system's 255 bytes?

Key points:

- (a) Rule 8 runs last, after rules 4 to 7: a segment longer than 180 characters keeps its first 160 characters (158 or 159 where the 160th would fall inside an `~XX` escape) and gets `~~` and the first 16 upper-case hex digits of the SHA-256 of the whole segment as rules 1 to 7 left it, in UTF-8.
- (b) Long siblings whose shortened file names are still equal in lower case get all 64 hex digits instead, so a segment is at most 178 or 226 characters.
- (c) `~~` never comes from rules 1 to 7, so a shortened segment is told from any other, and the rule applies to folder names, member keys, MATLAB names and namespace page names alike.

Source: (a) `output_names.py` lines 26-29 and 112-123, tests lines 129-207 (rows `180`, `181`, `cut-at-158`, `cut-at-159`); (b) `output_names.py` lines 126-158, tests line 771; (c) `output_names.py` lines 116-118 and 434, tests lines 162-195 and 494-503, ticket line 108.

## Q5. What exactly is a stable address, what inputs decide it, and can it change after 1.0.0?

Key points:

- (a) A reference's address is `mat/ref/<folders>/<last segment>`, a folder's `mat/ref/<folders>/index`, the root's `mat/ref/index`; a MATLAB name's is `mat/name/<name escaped as one segment>`; `STABLE_FOLDER` is `mat`. The address has no suffix; its file is the address plus the builder's `out_suffix`.
- (b) `suffix` is still an input, because the sibling and device rules compare file names: with `.htm` the folder `x.htm/` beside the page `x` is escaped, with `.html` the folder `x.html/` is. Each function needs the whole set of the build at once, every caller passes the same set, and the result does not depend on input order.
- (c) `address_uri` is `urllib.parse.quote(address) + link_suffix` with the suffix unquoted, so only `+` and `@` change (`%2B`, `%40`); `is_name_address` is true when `/` plus the URL's path (not its query or fragment) holds `/mat/name/`.
- (d) The format is permanent after 1.0.0: published links point at these addresses, so a change to the escapes, the sibling rules, rule 8 or the `mat/` layout breaks them silently and needs a major release.

Source: (a) `output_names.py` lines 17 and 459-510, tests lines 553-575 and 677-694; (b) `output_names.py` lines 466-472 and 494-496, tests lines 588-639 and 798-825, `html_output.md` line 64; (c) `output_names.py` lines 513-548, tests lines 697-724; (d) ticket line 108 ("The format is permanent after 1.0.0"), `naming.md` line 322, `GLOSSARY.md` "Stable address".

## Q6. What names do the API pages get in folder grouping and in namespace grouping, and how does the `tocfile` setting interact with them?

Key points:

- (a) `api_page_names` mirrors the folder tree with the suffix `.rst`: a folder `a/+p/` is `a/+p/index`, a file `a/+p/Cls.m` is `a/+p/Cls.m`, a sidecar doc `a/guide.md` is `a/guide-md`; the own page at the top is `tocfile`, elsewhere `index`.
- (b) The root folder is `root`, or `~72oot` when `tocfile` in lower case is `root` or `root-<n>` with n of 2 or more and no leading zero (`root-1` and `root-02` leave it `root`); it takes no part in the sibling rules.
- (c) `namespace_page_names` gives the global namespace `global` and a namespace `a.b` the page `a.b`; names equal in lower case get rule 5; a name is escaped when `tocfile` in lower case is it or it, `-` and a number of 2 or more, or when it is in `taken`; rule 8 then shortens long ones.
- (d) `ranged_page_name` gives `name` for page 1 and `<name>-<n>` from page 2 on; it does not check `number`.

Source: (a) `output_names.py` lines 345-387, tests lines 213-261 and 431-444; (b) `output_names.py` lines 381-386, tests lines 362-386; (c) `output_names.py` lines 390-435, tests lines 466-535; (d) `output_names.py` lines 438-453, tests lines 538-548.
