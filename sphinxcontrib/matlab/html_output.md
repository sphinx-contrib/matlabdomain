# `html_output`

## Purpose

`html_output` is everything an HTML build writes or removes besides Sphinx's own pages. A page of the site can move an object to another page, so the module gives every **described object** a **stable address**: a small file below `mat/` that leads to the page the object is on now. A **MATLAB name** has such an address too, which leads to the object that the name finds. Where **case twins** share one address, because the output folder ignores case, the file is a **chooser page** that lists them. The module points the inventory and the "¶" links to these addresses. A small script serves a page address that was kept from an earlier build.

It also names the pages that must be written again because what they link to moved, in every build, and in an HTML run it removes the HTML of an **API page** whose source is gone.

It hides the formats of these files, what is kept in the output folder between builds, and the rule of ownership: the build writes over and removes only files that carry its marker.

## Layer and imports

Layer 13.

- Imports: `domain`, `page_records`, `config`, `output_names`, `owned_files`, `reporting`, `naming`, `package_version`, `model`; also Sphinx's HTML builder.
- Of the builder it reads `name`, `outdir`, `out_suffix`, `link_suffix`, `get_target_uri` and `get_outfilename`. Of Sphinx it also uses `relative_uri` (`sphinx.util.osutil`), `getLogger` (`sphinx.util.logging`) for one verbose message, and `sphinx.__display_version__`.
- It imports no tool. The marker of API pages is `owned_files.API_PAGE_MARKER`, and every address is `output_names`'.
- Called by: `extension.setup_with`, which calls `callbacks()` once and connects the six callbacks: `builder_inited` after those of `config` and `domain`, `outdated` after `domain`'s, and the other four alone on their events as far as this extension goes. `domain` does not call this module.
- Calls at run time what it does not import: the `PageRecords`, the project settings and the file types, through `domain.of(env)`; the domain's `get_objects()`; the builder.

## Public interface

```python
MARKER = owned_files.Marker("sphinxcontrib-matlabdomain stable address", anywhere=True)


@dataclass(frozen=True)
class Callbacks:
    builder_inited: Callable[[Sphinx], None]
    outdated: Callable[
        [Sphinx, BuildEnvironment, set[str], set[str], set[str]], list[str]
    ]
    updated: Callable[[Sphinx, BuildEnvironment], list[str]]
    page_context: Callable[
        [Sphinx, str, str, dict[str, Any], nodes.document | None], None
    ]
    collect_pages: Callable[[Sphinx], list[tuple[str, dict[str, Any], str]]]
    finished: Callable[[Sphinx, Exception | None], None]


def callbacks() -> Callbacks: ...
```

`callbacks` returns the six functions for one `setup()` call. They share what one build must remember from one event to the next: the described objects before reading, the read times of the pages before reading, the addresses of the "¶" links before reading, the answers of `owned_files.folds_case`, whether a page of a document was written, and the chooser pages that were given to Sphinx. `outdated` sets all of it anew. It is kept by this one result and not by the module, so two `setup()` calls share nothing.

| Callback         | Event                | What it does                                                                                                                                    |
| ---------------- | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `builder_inited` | `builder-inited`     | With stable addresses: checks the paths it writes first, and writes the script.                                                                 |
| `outdated`       | `env-get-outdated`   | Remembers the described objects, the read times and the "¶" links; returns an empty list.                                                       |
| `updated`        | `env-get-updated`    | In an HTML run, removes the HTML of API pages that are gone; with stable addresses, checks and clears `mat/`; returns the pages to write again. |
| `page_context`   | `html-page-context`  | Points the "¶" links of a page to stable addresses.                                                                                             |
| `collect_pages`  | `html-collect-pages` | Gives Sphinx the themed chooser pages, unless they are current.                                                                                 |
| `finished`       | `build-finished`     | In an HTML run: writes the address files and points the inventory to them, or without stable addresses removes the old files.                   |

`MARKER` is in every file this module writes: as `<!-- sphinxcontrib-matlabdomain stable address -->` in an HTML file and in `mat/choosers.json`, and as `/* sphinxcontrib-matlabdomain stable address */` in a script. A file is **this module's** when `owned_files.is_owned(path, MARKER)`.

### Which build does what

Everything is written below `builder.outdir`. The module writes nowhere else.

| Part                                                                              | Runs in                                                                                                                                      |
| --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| the pages to write again                                                          | every build, with every builder                                                                                                              |
| removing the HTML of API pages that are gone                                      | an HTML run: `config.Run.HTML in config.runs_of(builder)`                                                                                    |
| the stable addresses: every file of the table below, the inventory, the "¶" links | a build with `domain.writes_stable_addresses(builder)`: an HTML run with `matlab_stable_urls` true, by the builder named `html` or `dirhtml` |
| removing the stable address files of an earlier build                             | an HTML run without stable addresses                                                                                                         |

So `singlehtml`, and `html` with `matlab_stable_urls = False`, remove the files of an earlier build (CHF-32); `text`, EPUB and LaTeX touch none of them.

### The addresses

The **addressed objects** are the described objects that the domain's `get_objects()` lists: the **chosen description** of every object that is no **sidecar doc**. `get_objects()` gives the shown name of each, and `records.described_objects()` the description with the same reference text. So the module names no object type: which objects have an address is `domain`'s rule.

- **The address of an object:** `output_names.ref_addresses(references, suffix=...)[reference]`, with the path references of all addressed objects: `mat/ref/util/scale.m`, in the file `mat/ref/util/scale.m.html`, and `mat/ref/util/index` for a folder. An **object without a file** has no path reference; its address is that of its MATLAB name, when that name finds it. When the name finds something else, it has no address and keeps the anchor on its page.
- **The address of a MATLAB name:** `output_names.name_addresses(names, suffix=...)[name]`, with `names` the keys of `domain.name_objects(env)`: `mat/name/geom.Circle`, in the file `mat/name/geom.Circle.html`. `name_objects` gives each name the one described object that it finds outside every file, class, namespace and folder, so a name address leads to one object. The file that the **search path** chooses has the address when a page describes it. When no page does, the name has no address, also when a page describes another file of the name. A **shadowed file**, an **off-path file**, a file in a **private folder** and a file MATLAB cannot call have their address under `mat/ref/` only.
- Both functions get the whole set and never a part of it, because one name's escaping depends on the others. Rule 8 of `output_names` keeps every name of an address within the 255 bytes a system allows, however long the reference or the MATLAB name.
- **Case twins** keep their exact names: `mat/name/CaseDemo` and `mat/name/casedemo`, `mat/ref/geom/Circle.m.area` and `mat/ref/geom/Circle.m.Area` (ADR 0005). Both functions get a `folds_case` that asks `owned_files.folds_case(outdir, folder, MARKER)` once a build for each folder and keeps the answer: `outdated` forgets the answers, and every later callback of the build uses them. Where the output folder of twins takes names that differ only in case as one, as on Windows and on macOS by default, the twins share the first spelling in sorted order, and that address is a chooser page that lists the objects of every twin: the object of each name, in sorted order of the names, or the objects of the references. No other address is a chooser page. The file system of the folder decides, through a probe file that `owned_files.folds_case` makes and removes at once, not the name of the system. A `-j` build works the addresses out in the main process, before the workers start, and the workers use the plan they inherit, so they probe nothing.
- **The suffixes:** an address from `output_names` has no suffix. Its file is the address and the builder's `out_suffix`, which `html_file_suffix` sets, and its URL is `output_names.address_uri(address, link_suffix=builder.link_suffix)`, which `html_link_suffix` sets. Both are `.html` by default, and the examples of this spec use it. Every call above passes `suffix=builder.out_suffix`. `404.html` keeps its name with any suffix, because a host looks for that name.
- **The target** of an object, as seen from an address `a`: the relative address from the URL of `a`, `output_names.address_uri(a, link_suffix=...)`, to `builder.get_target_uri(page)`, then `#` and the anchor with every character quoted but letters, digits and `/+-._~:@!$()*,=`. It is related as Sphinx relates its own pages, since a browser resolves a link from the URL and not from the file. With `html_link_suffix = "/"`, the redirect file `mat/ref/util/scale.m.html` is served at `mat/ref/util/scale.m/`, one folder deeper, and Sphinx's own page `sub/page.html` links `../../other/` (Sphinx 8.0 to 9.1 alike).

The addresses are worked out from the page records when they are needed and are equal in every process of a `-j` build.

### What is written

| File below the output folder   | Written at                                                       | What it is                                                             |
| ------------------------------ | ---------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `_static/mat_urls.js`          | `builder-inited`                                                 | the script, loaded on every page with `app.add_js_file("mat_urls.js")` |
| `mat/ref/<reference>.html`     | `build-finished`                                                 | the redirect file of one addressed object                              |
| `mat/name/<name>.html`         | `build-finished`                                                 | the redirect file of the name, to the object it finds                  |
| a shared address of case twins | `html-collect-pages`, in the site's theme; else `build-finished` | the chooser page of the twins, below `mat/name/` or `mat/ref/`         |
| `mat/refs.js`                  | `build-finished`                                                 | every address by anchor, for the script                                |
| `mat/choosers.json`            | `build-finished`                                                 | what the themed chooser pages on disk were made from                   |
| `404.html`                     | `build-finished`                                                 | the page a host shows for a missing page                               |
| `objects.inv`                  | `build-finished`                                                 | Sphinx's inventory, with stable addresses                              |

The script is written before any page, so the pages of a clean build load it with the same checksum as those of a later build.

**A redirect file.** `<shown name>` is the object's shown name, or the MATLAB name for a name address. `<target>` is the target as seen from this file. Both are escaped for HTML; in the script the target is a JSON string, with `</` written `<\/`.

```html
<!DOCTYPE html>
<!-- sphinxcontrib-matlabdomain stable address -->
<html><head><meta charset="utf-8">
<title><shown name></title>
<meta http-equiv="refresh" content="0; url=<target>">
<script>location.replace("<target>")</script>
</head><body><p><a href="<target>"><shown name></a></p></body></html>
```

**`mat/refs.js`.** One object in JSON with sorted keys and ASCII escapes. A key is an anchor without `mat-`, which is the text of the reference. A value is the object's address after `mat/ref`, or, for an object without a file, whose key has no leading `/`, after `mat/name/`; or the empty text when that equals the key. An object without an address is not in the list.

```text
/* sphinxcontrib-matlabdomain stable address */
window.matStableRefs = {"/donn\u00e9es/fonction.m": "/donn~C3~A9es/fonction.m", "/tools/": "/tools/index", "/util/scale.m": ""};
```

**A chooser page.** Its body lists the objects of the case twins, each with its target, its reference and the name of its object type. `<title>` is the names, or the references, joined by `, `. The sentence has each in its own `<code>` element, `<twins>` below, the last joined by `or`: `Several objects are named CaseDemo or casedemo:`. For references the sentence reads `Several objects have the reference ...`.

```html
<!-- sphinxcontrib-matlabdomain stable address -->
<section id="objects">
<h1><title></h1>
<p>Several objects are named <twins>:</p>
<ul class="simple">
<li><p><a class="reference internal" href="<target>"><code class="xref mat docutils literal notranslate"><span class="pre"><reference></span></code></a> (<object type>)</p></li>
</ul>
</section>
```

The page is **themed** when the builder writes the page `mat/name/x` to `<outdir>/mat/name/x<out_suffix>` at the address `mat/name/x<link_suffix>`, as the `html` builder does with any suffix. `collect_pages` then gives Sphinx `(<address>, {"title": <title>, "body": body}, "page.html")`. For another builder (`dirhtml`), `finished` writes a plain file: the doctype, the marker line, a head with the character set, the viewport, the same title and a small style of its own, and this body.

**`mat/choosers.json`.** It says what the themed chooser pages on disk were made from, so that a build can leave them alone. It is written when the chooser pages are themed, also when there are none, as JSON with an indent of 1, sorted keys and a line end:

| Key            | Value                                                                                                                                                                          |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `builder`      | the builder's name                                                                                                                                                             |
| `marker`       | the HTML marker line                                                                                                                                                           |
| `matlabdomain` | `package_version.version()`                                                                                                                                                    |
| `pages`        | the number of chooser pages                                                                                                                                                    |
| `sha256`       | of the chooser data: for each chooser page its title, its address and its objects, each with reference, object type and target, as compact JSON in UTF-8 without ASCII escapes |
| `sphinx`       | `sphinx.__display_version__`                                                                                                                                                   |

It holds nothing that differs between an incremental and a clean build. The themed chooser pages on disk are **current** when the file equals what this build would write and every chooser page's file exists. Then:

- `collect_pages` returns no page when the chooser pages are current and no page of a document was written in this build; otherwise it returns them all, so their navigation follows the theme and the toctree.
- The file is removed when the first page of a document is written and before chooser pages are returned, and written again at `build-finished`, so a build that is interrupted leaves no file that calls old pages current.
- Sphinx before 8.2 does not collect pages in a build that writes none. So `updated` adds the root document to the pages to write when the chooser pages are themed and not current.
- When `collect_pages` did not run in a build, `finished` keeps the themed pages if they are current and writes plain ones if not; it then writes no `mat/choosers.json`, so the next build finds the themed pages not current and writes them.

**`404.html`.** Written unless a `404.html` is there that is not this module's, a folder included; then the project's own page stays, without an error. A `404.html` that is a link (`owned_files.is_link` of its `os.lstat`) counts as the project's own: it stays, is not read and gives no error, so its target, which may be outside the output folder, is never opened. It has the doctype, the marker line, the title "Page not found", a small style, the script in the page itself, and this body, where `<root page>` is `builder.get_target_uri(root_doc)`:

```html
<h1>Page not found</h1>
<p>This page does not exist. <a id="sphinxcontrib-matlabdomain-home" data-page="<root page>" href="/">Start page</a></p>
```

**The script.** It serves a link to a page address that was kept from an earlier build, such as `api/global.html#mat-/util/scale.m`.

1. It acts when the page has the element `sphinxcontrib-matlabdomain-home`, or when the fragment starts with `mat-` and the page has no element with that id.
2. It looks for the site's root: the `data-content_root` of the page, then the page's folder and each folder above it. The root is the first of them where `mat/refs.js` loads and defines `window.matStableRefs`.
3. It points the start link of the 404 page to the root and its `data-page`.
4. When the list has the fragment without `mat-`, it opens `mat/ref<value or key><link suffix>` below the root, or `mat/name/<value or key><link suffix>` for a key without a leading `/`, with `location.replace`; the build writes its `link_suffix` into the script. It does not do so twice within 10 seconds for one fragment (kept in `sessionStorage`), so a stale address cannot make a loop.

**The inventory.** `finished` reads `objects.inv`, which Sphinx has written by then, and writes it back when it changed, with the same header and compression.

- The address of each `mat` item whose name is the reference of an addressed object becomes `output_names.address_uri` of the object's address. The item of an object without a file, `Manual`, leads to `mat/name/Manual.html`; when its name finds something else, the item keeps the page and the anchor.
- It adds no item and removes none. The shown name of an item is the one that `get_objects()` gives: the MATLAB name only for an object that the name finds in some role, else the reference, which Sphinx writes as `-`. So another project finds by a MATLAB name the object that this project does. A property and a method of one name both have it.
- An address whose file could not be written is left out, and the item keeps the page's address.

**The "¶" links.** `page_context` changes the `body` of every page. Each `<a class="headerlink" href="#mat-...">` whose anchor is an addressed object's gets the relative address, quoted and escaped for HTML, of the object's name address when `name_objects` gives this object for its MATLAB name, and of its own address otherwise. The link of an object without an address stays. Either address is the shared one where case twins share one, as in `mat/refs.js` and the inventory. Other links stay. For the first page of a document that is written, which Sphinx writes in the main process also with `-j`, it also notes that a page was written and removes `mat/choosers.json`.

### Ownership

Apart from the exceptions in Invariants (`objects.inv`, and the HTML of an API page that is gone), the build writes over, renames and removes only files that carry `MARKER`. A path that it is about to write is **in the way** when it is a symbolic link, or a file that is not this module's. A path is in the way too when it, or a folder between `<outdir>` and it, is a link as `owned_files.is_link` tells, a symbolic link or a junction, since the file would be written through it; the link's path is the one reported. So is a file that is not this module's where a folder between `<outdir>` and the path must be, such as a file `mat/ref`. `<outdir>` itself may be a link: where the output goes is the user's choice. So a `_static/` that is a link is in the way at `builder-inited`, since `_static/mat_urls.js` would be written through it.

A path in the way is an error, and nothing is written over. It is checked four times:

1. At `builder-inited`, for `<outdir>/mat` itself, `_static/mat_urls.js`, `mat/refs.js` and `mat/choosers.json`, so the build stops before it reads a source or walks `mat/`.
2. At `updated`, before the clearing, for each path below `mat/` that this build writes and the folders between `<outdir>` and it, found with `os.lstat` alone. So a link deeper than `mat/`, such as a junction at `mat/ref/util` or one named `mat/ref/util/scale.m.html`, stops the build before any page is written, before the clearing and before any path through the link is stat'ed or read.
3. At `html-collect-pages`, for the output file of each chooser page, after the stale files were cleared (below).
4. At `build-finished`, for every file and the folders between `<outdir>` and it, before the first is written: the last guard. `_static/mat_urls.js` is checked again there, though it is not written again: `html_static_path` may have copied a file of that name over the script after the pages, and the build then stops, as the next build would at `builder-inited`.

`404.html` is the exception stated above. `mat/choosers.json` also counts as this module's when it is no JSON, as an interrupted write leaves it. `objects.inv` is Sphinx's and has no marker.

**Clearing first.** In a build with stable addresses, `updated` (`env-get-updated`) first gives `owned_files.remove_owned` every file below `<outdir>/mat/` found with `os.walk`, with `MARKER`, `keep=<every path below mat/ that this build writes>` and `root=outdir`. `remove_owned` keeps a path that is the same file as one of `keep`, so a file whose name differs from a new path only in case stays on a file system that ignores case, for `rename_case`; it removes the rest and the folders they leave empty. Then `owned_files.remove_empty_folders(<outdir>/mat, root=outdir)` removes every folder below `mat/` that is empty, also one that was empty before: it holds nothing to keep, and an empty folder `SCALE.M.HTM/` would stand in the way of the file `scale.m.htm` as a full one does.

So a stale file or folder of an earlier build, such as the chooser page that an earlier version wrote for a name of two files, or a folder `SCALE.M.HTM/` where this build writes the file `scale.m.htm`, is gone before it can stand in the way. A folder that still holds a file without the marker stays, and is in the way.

- Every `os.walk` of `mat/` in this module prunes each folder for which `owned_files.is_link` is true, and none starts when `<outdir>/mat` is itself a link: in a build with stable addresses the build has then stopped at `builder-inited` with the error of a path in the way, and without them the files below it are left. `owned_files` removes nothing reached through a link either, and no path of `keep` has a link below `<outdir>`, since `updated` has checked them first. So nothing outside the output folder is touched, read or walked.
- The clearing is in `updated` because `updated` runs in every build of every supported Sphinx, in the main process, before any page, any themed chooser page and `finished`. `html-collect-pages` would not do, because Sphinx before 8.2 does not collect pages in a build that writes none, and `finished` would then rename and write before the sweep of its step 3. The set of addresses is final there, as `updated` already needs it to tell whether the chooser pages are current.
- `mat/refs.js` and `mat/choosers.json`, which the `builder-inited` check covers, are directly in `mat/`, where no address is, so the clearing cannot be what removes their blocker; `keep` holds them.

`finished` writes in this order:

1. One call `owned_files.rename_case(outdir, <all paths>, MARKER)`, so a file whose name changed only in case gets the new spelling on a file system that ignores case. A path in `failed` gives the warning below and is not written. A path in `kept` is not written either; the check before has stopped the build for it already.
2. `owned_files.write_if_changed(path, text, MARKER)` for each file; `objects.inv` alone is written without a marker. A file that holds the same bytes keeps its time stamp. An `OSError` gives the warning below, and the build goes on.
3. One `os.walk` of `<outdir>/mat/`, and `owned_files.remove_owned(<the files found>, MARKER, keep=<the files of this build, the themed chooser pages included>, root=outdir)`. After the clearing in `updated` it finds nothing in a whole build; it is the last guard. A file there without the marker stays.
4. The inventory.

**Without stable addresses** (`matlab_stable_urls = False`, CHF-32, ready). In an HTML run that writes none, `finished` gives `remove_owned` every file below `<outdir>/mat/`, and `<outdir>/404.html` and `<outdir>/_static/mat_urls.js` where they are no folder (`Path.is_dir`), with `MARKER` and `root=outdir`, after it removes a `mat/choosers.json` that is no JSON and that no link leads to. Then no file in the output folder carries `MARKER`, as after a clean build, except a file reached through a link below the output folder: the walk does not go into one, and a `mat/` that is itself a link is not walked at all. Sphinx's own files, such as the pages of an earlier builder, are Sphinx's and stay.

`finished` does nothing when the build ended with an exception.

### The pages to write again

`outdated` (`env-get-outdated`, after `domain`'s) remembers `records.described_objects()` and a copy of `env.all_docs`, and, in a build with stable addresses, the address of the "¶" link of every addressed object, worked out from the records before reading. When `domain.links_moved` says that the index moved the links, it remembers no address, because those of the last build cannot be worked out from the new index. It returns an empty list.

`updated` (`env-get-updated`, in the main process, after reading) returns, sorted:

- `records.pages_to_write(output, env.found_docs, before, changed, domain.links_moved(env))`. `output` is `page_records.Output(builder.name, folder)` with `folder` the absolute output folder after `os.path.normcase`, with `/`. `before` is what `outdated` remembered. `changed` is true when `env.all_docs` differs from the copy: a page was read or removed.
- the root document, for the chooser pages, as said above.
- the root document, in an HTML run whose API pages are others than those stored for this output ([API pages that are gone](#api-pages-that-are-gone)). Sphinx stores the environment only when a page is read or written, and `matlab_apidoc_output_dir` reads no page again. Without it, the list of a build that only finds the setting changed would be lost, and a page deleted next would stay online. No list and an empty one are the same.
- in a build with stable addresses, the page of each addressed object whose "¶" link leads to another address than before reading, and of every one where no address is remembered. Such a page may only describe objects, so no rule of `page_records` writes it again; but its "¶" link changes when its MATLAB name finds another object than before, as when a file that shadows it is added or removed, or when the escaping of a name changes.

It runs with every builder, because `in_step` must know every output that wrote what the environment holds (CH-INCR-07). Which pages come back is `page_records`' rule: every page for an output that is not in step, and the pages that link to MATLAB objects when the described objects changed (CH-INCR-02, CH-INCR-03).

### API pages that are gone

Sphinx never removes the HTML of a page it no longer builds. In an HTML run, `updated` first does this:

1. The API pages of this build: each page of `env.found_docs` whose source is below the folder that `matlab_apidoc_output_dir` names, from the Sphinx source directory, and carries `owned_files.API_PAGE_MARKER`. There are none when the setting is `None` or not registered, or the folder is not below the Sphinx source directory; the folder may be the Sphinx source directory itself. `config` registers the setting with the rows of `scmd apidoc`.
2. `records.replace_output_pages(output, <these pages>)` gives the pages this output had before that are not among them. When the two lists differ, the root document is written again, as said above, so that the new list is stored.
3. For each of those that is no longer in `env.found_docs`, in sorted order, it removes `builder.get_outfilename(page)` and, for each suffix of `source_suffix`, the copy of the source `_sources/<page><suffix><html_sourcelink_suffix>` (without the second suffix when the two are equal), and then the folders this left empty, up to the output folder.

- A page that lost its marker but is still a document keeps its HTML: a person took the page over.
- The pages are compared with those of this output's last build and not with the documents removed in this build, because another builder on the same doctree folder may have read the removal.
- Only the HTML of pages that this output's builds wrote from a marked source is removed, and only below the output folder. The source files are `scmd apidoc`'s to remove.
- `matlab_apidoc_remove_old` is not read: it says whether the tool removes a source. Once a source is gone, by the tool or by hand, its HTML is removed.

## Invariants

- The module writes, renames and removes only below the builder's output folder. The probe file of `owned_files.folds_case` is made there, carries `MARKER`, and is removed at once. One that a killed build left, or whose removal failed, is a marked file: below `mat/` the clearing of the next build with stable addresses removes it, or the removal of a build without them. A probe that is still held open when the clearing comes, as on Windows, stays without an error for a later build (`owned_files.remove_owned`). A probe goes above `mat/` only when `mat/` does not exist yet, so in the first build with stable addresses (or the first after they were turned off), and then at the output folder itself; a probe left there stays, a file `.Case-…` with the marker, until the user removes it.
- It writes over, renames and removes only a file that carries `MARKER`, with two exceptions that are stated above: `objects.inv`, and the HTML and source copy of an API page that is gone. It never writes through a link below the output folder, a symbolic link or a Windows junction as `owned_files.is_link` tells, and never walks into or removes one; the output folder itself may be a link, as the user's choice of place.
- Every file it writes carries `MARKER`, so a later build finds it.
- After a successful build with stable addresses, the files below `mat/` that carry the marker are exactly those of this build. After a successful HTML run without them, no file in the output folder carries the marker. In both, a file reached through a link below the output folder is the exception: it is not reached and stays, such as one below a link in `mat/` that no path of the build goes through, or below a `mat/` that is a link when the setting is off, which may be the user's own. A build that is no HTML run (EPUB, LaTeX, `json`) touches none of them, so the marked files of an earlier HTML build in the same output folder stay.
- The files this module writes or removes equal those of a clean build of the same sources, byte for byte, with the same builder and settings: the files of the table, and the HTML of an API page that is gone. Sphinx never removes the HTML of another page it no longer builds, so after `old.rst` is removed `old.html` stays in an incremental build and not in a clean one; that file is Sphinx's. After a successful HTML run whose builder or `html_file_suffix` differs from the build before it in the same output folder, only the files that carry `MARKER` are those of a clean build: the files of the table, and none when the build writes no stable addresses. Sphinx's own files from the earlier build, its pages and `objects.inv` among them, are Sphinx's to keep or remove.
- A chooser page exists exactly where case twins, names or references, share one address. So a build whose output folder keeps case apart has none.
- `ref_addresses` and `name_addresses` are called with the whole set, and with the same set in every callback of a build.
- A file that is not changed is not written, so its time stamp stays.
- `pages_to_write` is called once in every build, with every builder, in the main process.
- A build that ends with an exception writes nothing at `build-finished`.
- Nothing is kept in a module-level variable; two `setup()` calls share nothing. Between builds the module keeps nothing but `mat/choosers.json` in the output folder and what `page_records` stores (`in_step`, `output_pages`).
- The module names no file type and no extension of a project file.
- No function recurses: `mat/` is walked with `os.walk`.
- A path in a message has `/` on every system.

## Errors and warnings

| Condition                                        | Type          | Message                                                                                                                                                                                                                                                   |
| ------------------------------------------------ | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| a path the build is about to write is in the way | `ConfigError` | `matlab_stable_urls: '<path>' is in the way of a file of the stable addresses, and the build does not overwrite a file it did not write. Remove or rename it (html_extra_path or html_static_path may copy it there), or set matlab_stable_urls = False.` |

The error is raised through `config.bad_value(config.table(file_types), "matlab_stable_urls", message, config.runs_of(builder))`, so it leaves the build as every error of a setting does. `<path>` is the absolute path with `/`.

| Condition                                                                                                                                                                                  | Subtype          | Message                                                                                                             | Location |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------- | ------------------------------------------------------------------------------------------------------------------- | -------- |
| a file cannot be written or given its spelling (`OSError`)                                                                                                                                 | `mat.stable_url` | `cannot write <path>: <the system's message>`                                                                       | none     |
| at `builder-inited`, `matlab_stable_urls` is true and the build is an HTML run of `html` or `dirhtml`, but its `out_suffix` cannot name an address file (`domain.writes_stable_addresses`) | `mat.stable_url` | `no stable addresses: html_file_suffix <repr> must be at most 20 bytes of A-Z a-z 0-9 _ . + @ - ~ and not end in .` | none     |

The warning is made with `domain.warning_at` without a source and given to `reporting.warn`. It can come at `builder-inited`, for the script, and at `build-finished`. An `OSError` while a file is removed passes through.

Case twins give no warning: they are valid MATLAB, and a warning names something the user can fix. When case twins share an address, one message at Sphinx's verbose level, which `-v` shows, names the files, once a build, when the addresses are worked out in `env-get-updated`:

```text
[sphinxcontrib-matlabdomain] case twins share one stable address, as the output folder takes names that differ only in case as one: mat/name/CaseDemo.html (CaseDemo, casedemo); mat/ref/geom/Circle.m.Area.html (/geom/Circle.m.Area, /geom/Circle.m.area)
```

## Scenarios

| Scenario                                                         | What it shows of this module                                                                                                                                                                                                                   | Status                                                                                                                                                                              |
| ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CH-ANCHORS-02                                                    | The files of an HTML build: `mat/ref/`, `mat/name/`, `mat/refs.js`, `mat/choosers.json`, `404.html`; redirect files; the "¶" links; no address for the sidecar doc.                                                                            | As pinned.                                                                                                                                                                          |
| CH-ANCHORS-03                                                    | `matlab_stable_urls = False`: no `mat/`, no `404.html`, page addresses in the inventory, "¶" on the page.                                                                                                                                      | As pinned.                                                                                                                                                                          |
| CH-ANCHORS-04                                                    | A name of two files, with `matlab_warn_shadowed` on: `mat/name/helper.html` is a redirect file to `/a/helper.m`, which the search path chooses; `/b/helper.m` has `mat/ref/b/helper.m.html` alone, and `-` as its shown name in the inventory. | Changes with ADR 0006. Pinned: a themed chooser page and the item `mat:function helper -1 mat/name/helper.html -`.                                                                  |
| CH-ANCHORS-05                                                    | The same files with `matlab_warn_shadowed` off: the setting changes only the warnings.                                                                                                                                                         | Changes with ADR 0006, as CH-ANCHORS-04.                                                                                                                                            |
| CH-ANCHORS-06                                                    | Two private files `h` have no name address, and `mat/name/g.html` is a redirect file to the public `g`, not to the private one.                                                                                                                | The files are as pinned. Changes with ADR 0006: in the inventory a private file has `-` as its shown name.                                                                          |
| CH-ANCHORS-07                                                    | Addresses of `my folder/`, `données/`, `+shapes/` and `@Box/` in files, in `mat/refs.js` and in the inventory; "¶" links to `mat/name/`.                                                                                                       | Stays (CHF-21, wontfix).                                                                                                                                                            |
| CH-ANCHORS-01, CH-REFS-03, CH-NAMES-10, CH-FAULT-03, CH-FAULT-04 | The inventory with stable addresses.                                                                                                                                                                                                           | Changes with ADR 0006: no chooser item with the priority -1 for a name of two files (CH-REFS-03).                                                                                   |
| CH-INCR-02, CH-INCR-03                                           | A page that only has roles is written again when an object was added, removed or moved; the pages and the inventory equal a clean build's.                                                                                                     | As pinned here.                                                                                                                                                                     |
| CH-INCR-04                                                       | `matlab_stable_urls` turned off with `-D` in a second build.                                                                                                                                                                                   | Changes with CHF-32 (ready): `mat/ref/`, `mat/name/`, `mat/refs.js`, `404.html` and the script are removed by their marker, and the output equals the clean one. Pinned: they stay. |
| CH-INCR-06                                                       | A `-j 2` build gives the same HTML pages and inventory as a serial one.                                                                                                                                                                        | As pinned.                                                                                                                                                                          |
| CH-INCR-07                                                       | After the API check and a `text` build on one doctree folder, the HTML build reads nothing and writes every page.                                                                                                                              | As pinned.                                                                                                                                                                          |

No scenario has a file in the way, a file that cannot be written, a `dirhtml` build with a plain chooser page, a change in case only, a build after which the chooser pages are current, a `404.html` of the project's own, or an API page that is gone: the scenarios of `scmd apidoc` (CH-APIDOC-04) end before a build. The tests of `tests/test_html_output.py` build small projects in temporary folders and cover:

- the formats of the files and the inventory;
- each row of "Which build does what", a `singlehtml` build among them, which writes no file of the table and removes those of an earlier build; an EPUB build after an HTML build, which leaves the marked files;
- an `html` build with `html_file_suffix = ".htm"` and `html_link_suffix = ""`: address files that end in `.htm`, links and inventory items without a suffix, and the `.html` address files of an earlier build in the same output folder removed; two builds that differ only in `html_link_suffix`, after which the redirect files, the chooser pages, `mat/choosers.json` and the script follow the new link suffix; `html_link_suffix = "/"`, whose redirect files lead to the target from their URL; a suffix of 21 bytes, which gives the warning above and no address;
- the clearing: a stale folder where the build writes a file, which is cleared before the write, also in a second build that writes no page; an empty stale folder, which the clearing removes; a file of the module where the build needs a folder;
- links: a junction and a symbolic link below `mat/` to a folder outside the output folder, which the clearing leaves with the folder they point to and the marked file in it, also in a build without stable addresses (the junction on Windows only); `mat/` itself as such a link, which stops the build at `builder-inited` with stable addresses and is not walked without them; a link at `mat/ref/<folder>` to a folder outside, or named as a file of the build such as `mat/ref/util/scale.m.html`, which gives the error of a path in the way at `updated`, before any page is written and before any path through it is stat'ed; a symbolic link `404.html` to a marked file outside the output folder, which stays and whose target is not opened; `_static/` as a link, which stops the build at `builder-inited`;
- a `404.html` of the project's own, a file or a folder with a page in it, which stays without a warning in an `html` build, one without stable addresses and a `singlehtml` build;
- each place where a file is in the way, a file where a folder goes and a `mat_urls.js` of `html_static_path` among them; the removal of stale files in both cases; a page that only describes objects, written again when its "¶" link changes; and an API page removed between two builds, with a hand-written page beside it that stays;
- case twins (ADR 0005): the names `CaseDemo` and `casedemo`, `Helper` beside the name `helper` of two files, and the members `/Circle.m.Area` and `/Circle.m.area`. Where the folder keeps case apart, the address of `CaseDemo` is the same after `casedemo` is added in a second build in the same output folder, and no message is logged. Where it folds case, as `owned_files.folds_case` is replaced to say on Linux, each pair of twins shares one chooser page, the "¶" links and `mat/refs.js` lead to it, no name has an inventory item of its own, one verbose message names the files, and a clean `-j 2` build writes the same files. `tests/test_owned_files.py` asks the real file system.
