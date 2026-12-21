# Before you push

A checklist for the author of a change. Each line is something a review once found that the tests and linters had let through, and that the author can check before pushing.

## Docs and their promises

- A change that removes or renames something a user types (a setting, a directive, a role) searches `README.rst`, the package's `project.readme`, for it, and says there what no longer holds.
- A change that makes possible what a page says comes later searches the docs, the configuration reference among them, for "later" and "yet", and rewrites what it now does.
- A sentence that sounds like a check ("may follow its namespace") is tried with an input that such a check would refuse.
- A sentence that rules something out ("not a file name alone") is tried at its edge (a file at the project root).
- A sentence that says a kind has no part (no signature) is tried with that part written by hand; it is refused, or the docs say that only the inferred part is missing.
- A sentence that says a kind is left out names each way a file reaches it (a member of a class file, a method file, a file that joins no class).
- A page that says what a second build reads again is tried with two builds into the same folders, the second with `-n -W`, and a file of the project changed in between.
- A sentence that says what a build does once a setting is set is tried as the only change between two builds into the same folders: a setting with the rebuild `""` reads no page again.
- A sentence about the exit status is tried with `-W` and each setting that changes what counts as a warning (`suppress_warnings`).
- A promise that a file is written whatever the build finds is tried with a warning that comes before the step that writes it (a page that does not read, Sphinx 8.0 with `-W`).
- Advice to share a folder between builders (the doctrees) is tried in each order with an error that only a read of the pages shows, and the strict gate after it.
- A table that lists what a build writes is tried with each builder it names (`html`, `dirhtml`, `singlehtml`), and says which of them writes each file.
- An option that the guide says follows "the order of the file" is tried with members stored outside that file (method files, a folder's files, a namespace over several folders), and the guide says where those go.
- A promise that a run can be repeated names each option that the saved answers do not hold (`-o`).
- A recipe of a skill or a guide is run in each setup it says it supports (a plain project and a uv project), up to its last step.
- A setting whose paths need `/` says so in the configuration reference, also for Windows.

## The changelog

- A change that registers a setting names it under "New settings" of `CHANGES.rst`, with the same qualifications as the configuration reference.
- A change to what a hand-written directive accepts is tried with the 0.x release on what it refuses now (nested parentheses, a `(` inside a quoted text, a transpose after a text); it is undone, or `CHANGES.rst` lists it.
- A change to `CHANGES.rst` is read rendered: a new paragraph does not move items of an existing list under it.

## Warnings and advice

- A warning that advises a directive, a role, an option or a setting names one that is registered, and names the setting that causes the case at hand; it is tested in each case that reaches it (a suffix not set, a file excluded by a pattern), and a test follows each advice and gets no warning.
- A warning that says what happens to a file ("documented without content", "left out of listings") is checked in each place the file reaches: a listing with and without `:undoc-members:`, and its own directive.
- A summary that advises an option (`-f overwrites`) counts apart what the option cannot change (a page behind a link); a test runs with the option and finds no such advice.
- Code that takes log records away from Sphinx is tried beside Sphinx's own handler on the same record: `exc_info`, `stack_info`, a `subtype` without a `type`.
- A reader of a log that groups records by type has a table row with a record over several lines.

## Directives and options

- A directive that refuses its argument leaves what it would have set (the current folder, the current class) as it was, and a test writes a name after it that the old state finds.
- An option or argument that a hand-written directive also takes is read as docutils reads it there, and a table gives both directives each bad input (a value on a flag, an unclosed `(`, `a//b`) and expects the same warning.
- A quoted value that does not close, or has text after its closing quote, is refused with a warning, never read in part.
- A listing that hands options on to the documenters of its files is tested with each `:no-<option>:` against a default of `autodoc_default_options`, beside the same pair at the directive of the file itself.
- A list joined into a signature is tested with no item for each kind that shows it: an empty list and no list read the same in code and differ on the page.

## reST and MyST

- Code that rewrites reST reads each construct as docutils does, and has a table of constructs that must parse the same before and after: titles (also of one character, with an overline), grid and simple tables, directive options, substitution definitions over lines, quoted literal blocks, emphasis that ends after escaped backslashes, a directive's argument on the next line, in a block quote or after a blank line, and the forms docutils does not accept (an option on the next line, a line that is not indented).
- A rewrite of one domain's markup is scoped by the domain that owns each directive and role, also after `.. default-domain::`; a table has a Python page with the same option names beside a MATLAB one.
- A place found by searching a text for a node's text is tested with that text twice, and once more inside a literal before it.
- A directive that reads its content in one markup is tried from a page of each markup the docs show (reST, MyST, MyST with `eval-rst`), and the spec names the host where it differs.
- A rule that rewrites the links of an embedded file is tested with each form of link its markup has (inline, a named target, fragment-only, to the same file), with a heading that another embedded file on the page shares.
- A thing that a page may render twice keeps the ids of the rendering that the page records choose; a test links into each rendering.
- A title taken from the text of a file is tested with an empty one (`# ` and nothing after it), which counts as no title.

## Names and lookups

- A rule that checks a result against reserved values checks the result as the last step leaves it. A test combines that last step (such as shortening a long name) with each reservation.
- A name that a setting adds to a page (an inherited member) is found by every way of naming it: the role, the auto-link of help text in each mode and `See also`; a table gives each way with the setting on and off.
- A part taken from a name by splitting it at its dots (an entry of the contents, a short name) is tested with a path reference (`private/Secret.m`) as well as with a MATLAB name.
- A lookup added beside the shared resolver cleans its input the way the resolver does (strip, unquote, a final `()`, NFC); its table gives each row every written form of one name (`q`, `q()`, `"q"`, `"q"()`) for each role that reaches it.
- Two rules of syntax that the guide gives apart (a prefix and quotes, `()` and quotes) are tried together, in each order.
- A lookup that does what a Sphinx extension does honours each setting that switches that extension off (`intersphinx_disabled_reftypes`): it leaves out items by their type, fallbacks included, and never narrows what a role accepts; a table names a type the role does not take, and checks that the same text links once the setting is gone.
- A rule that reads an address of another project reads it as `objects.inv` holds it, never from the URL that a mapping joins to it; a table gives target URIs under each address prefix (`mat/name/`, `mat/ref/`) and one without a trailing `/`.
- A label matched in any case is matched as written with a flag for case, never lowered first; a table has a label whose lower case is longer than it (`İnputs`).
- A path that comes from the user or a setting and is compared with paths of the index is spelled as the index spells it (the case on disk, NFC); a table gives another case and a decomposed name.

## Builds, pages and project files

- A rule that decides when a page is written again reads its fields from every spec that shows them (a link's title in `domain.md` shows a folder's synopsis, platform and deprecation), not only from the spec of its own module.
- A path that a build removes or reads as its own (`404.html`, a script of `_static/`) is tested as a folder of the project too, in every mode that cleans it: the setting off and each other builder.
- An address that must not change after the release is tried with a case twin added in a later build, on a system that folds case.
- A file that is read twice (by the index, then by the parse) is tested with the file removed between the two reads: a failure of the second read counts as a file that cannot be read, never as one that did not parse.
- A file that cannot be read is tested beside a valid file of the same name and another type: it keeps its path, and never makes the valid file's name ambiguous.

## Files, paths and shells

- A test of paths runs from a working folder that shares its first folder with the project (an autouse fixture that changes into the build's folder): docutils gives the source of an included file as a path from the working folder, and a temporary folder on another drive hides that.
- A command that prints paths of the project is tested with its output piped in an encoding without them (code page 1252 on Windows) and a folder outside ASCII (`api-資料`): what it writes is never followed by a traceback.
- A test that reads a child's output sets `PYTHONIOENCODING=cp1252` for the child and writes bytes, so it does not depend on the system's code page.
- A batch file that a test or a page runs from its own folder is called by a path (`.\make.bat`, `.\run.bat`), and the test's shell sets `NoDefaultCurrentDirectoryInExePath=1`, so that a bare name fails on every Windows system and not only where the policy is set.
- A command line or a shortcut that a report tells the reader to type is run as printed, or read against the file it runs (`make.bat` takes one target).
- A path printed in a command line for the reader to type is tried in each shell the docs name with a folder that the shell expands (`%NAME%` in `cmd.exe`, `$NAME` in `sh`).
- A command that a walkthrough gives after a `cd` is run from that folder; a line of shell syntax (`set`) names its shell, and each shell the docs name gets its own line.

## Other tools' files

- A reader of another tool's file (`.gitmodules`, installation metadata, `pyproject.toml`) is checked against that tool's own writer, and fed each wrong type of a value (a scalar where a table belongs) and a value its parser refuses (`file://[`).
- A reader of a git config file (`.gitmodules`) is tried with each form of a value that `git config --file <file> --get` reads back (quotes, `%`, `#` inside quotes, a backslash at the end of a line), and a test compares the two.
- A file name handed to git as a pathspec is matched as the file system matches it (`core.ignorecase`), and a command's output is tried with each git setting that changes it (`status.showUntrackedFiles`).
- A line compared with a line of `.gitignore` keeps its leading space, which git reads as part of the pattern. A helper shared by readers of two file formats (`.gitignore`, `.gitattributes`) follows each format's own rule, and a table runs each format with the same edge (a leading space).
- A path the user chooses and a command writes into a pattern file (`.gitignore`) escapes that file's glob characters; a table gives `[`, `*`, `?` and `!`.
- A template that reads a file the package also reads runs the same table of inputs as the package's reader.
- An environment variable that a generated script reads as its own (`UV`) is tried set to what the tool itself sets it to, and to its path.
- A guard that checks the files a tool will edit asks the tool where it looks: uv searches upward for `pyproject.toml`; a test has the file only in a folder above.

## MATLAB rules

- A rule whose reason is what MATLAB allows or refuses is tried in MATLAB before it is built, with each kind it covers side by side (a property, a method, an event, an enumeration member), and the spec gives the release it was tried in.
- A rule that says where a file can be called from (a private folder, a class folder) is tried in MATLAB with a real file, called from a function in the folder the rule names, not from the command window.

## Commands and errors

- A promise of one error line holds for every way the command can fail: an error whose message holds a line break, and each way argparse can fail, also an unknown argument with a line break.
- An error that a library raises (`shutil.Error`) is printed as the command's own errors are: one line, `/` in paths, tested with a real failure, not a stub.
- Text a user supplies and the package renders (a Jinja template) refuses what it cannot fill: `{{ absent }}` is an error with file and line, never an empty page written over a good one.
- A dry run that promises the result of a real run is compared with it, paths and not only counts, in each case that changes a path (a rename that changes only case).
- A promise about what output holds (no colour) is tested with each setting that changes it (`PYTHON_COLORS=1` on Python 3.14, `FORCE_COLOR`), not only `NO_COLOR`.
- A name read from `argv[0]` tests the base name, never a part of the whole path; a test puts the other name in a folder above.
- Advice to undo a command (`git restore`) is tried on a file the command created, not only on one it changed.
- Each part of an "or" of an exit rule has a row of its table where it is the only cause.

## Test design

- Run `uv run pyright --pythonplatform Windows` as well as `uv run pyright`: a `skipif(not hasattr(os, ...))` does not narrow `os` for pyright; `sys.platform` does.
- A test that a change leaves a page alone changes the very thing the rule compares (the chosen description), so that it would fail if the rule ignored a field; adding a second description beside the first changes nothing the rule reads.
- A rule of several steps (collect the defaults, replace them, convert) is tested with an input that only the spec's order accepts: a bad default that a written value replaces, a converter that refuses the raw `+` form.

## The wheel and installation

- A claim about what the wheel ships is tried by building the wheel with names that a glob may skip (a leading dot).
- A guide that a command writes for others names the requirement it needs (`>=` the running version), and a test installs that list in a fresh environment from the index: 0.x must not satisfy it.
