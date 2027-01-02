# Lessons of the agent reviews

One line for each thing that a finding of an agent review showed, and that the author's side can catch before the push. The session that starts a PR adds the lessons of the PR below, and reads the whole file. Keep a line only while it still changes what a session does.

## From PR 1 (#381)

- A PR that removes or renames something a user types (a setting, a directive, a role) searches `README.rst`, the package's `project.readme`, for it, and says there what no longer holds.
- A rule that checks a result against reserved values checks the result as the last step leaves it. A test combines that last step (such as shortening a long name) with each reservation.
- Run `uv run pyright --pythonplatform Windows` as well as `uv run pyright`: a `skipif(not hasattr(os, ...))` does not narrow `os` for pyright; `sys.platform` does.

## From PR 2 (#384)

- A rule whose reason is what MATLAB allows or refuses is tried in MATLAB before it is built, with each kind it covers side by side (a property, a method, an event, an enumeration member), and the spec gives the release it was tried in.

## From PR 3 (#385)

- A rule that decides when a page is written again reads its fields from every spec that shows them (a link's title in `domain.md` shows a folder's synopsis, platform and deprecation), not only from the spec of its own module.
- A test that a change leaves a page alone changes the very thing the rule compares (the chosen description), so that it would fail if the rule ignored a field; adding a second description beside the first changes nothing the rule reads.

## From PR 4 (#386), first round

PR 5 (#387) had no finding when PR 6 started; these come from the first round of PR 4, whose answers were still open.

- A docs page that says what a second build reads again is tried with two builds into the same folders, the second with `-n -W`, and a file of the project changed in between.
- A directive that refuses its argument leaves what it would have set (the current folder, the current class) as it was, and a test writes a name after it that the old state finds.
- A warning that advises a directive, a role or an option names one that is registered; a test follows the advice and gets no warning.
- A PR that makes a thing possible that a page says comes later searches the docs for "later", "yet" and "PR <n>" and rewrites what it now does; the configuration reference among them.
- A quoted value that does not close, or has text after its closing quote, is refused with a warning, never read in part.

## From PR 5 (#387)

- A test of paths runs from a working folder that shares its first folder with the project (an autouse fixture that changes into the build's folder): docutils gives the source of an included file as a path from the working folder, and a temporary folder on another drive hides that.
- A rule that rewrites reST text has a table of docutils' constructs that must parse the same before and after: titles (also of one character, with an overline), grid and simple tables, directive options, substitution definitions over lines, quoted literal blocks, emphasis that ends after escaped backslashes.
- A place found by searching a text for a node's text is tested with that text twice, and once more inside a literal before it.
- When a fix changes a rule, the frozen questions of the spec rewrite are read against it, and a key point that changed is corrected and graded again.

## From PR 6 (#388)

- An option or argument that a hand-written directive also takes is read as docutils reads it there, and a table gives both directives each bad input (a value on a flag, an unclosed `(`, `a//b`) and expects the same warning.
- A rule of several steps (collect the defaults, replace them, convert) is tested with an input that only the spec's order accepts: a bad default that a written value replaces, a converter that refuses the raw `+` form.
- A change to what a hand-written directive accepts is tried with the 0.x release on what it refuses now (nested parentheses, a `(` inside a quoted text, a transpose after a text); it is undone, or `CHANGES.rst` lists it.
- A sentence of the user docs that sounds like a check ("may follow its namespace") is tried with an input that such a check would refuse.

## From PR 7 (#389)

PR 7's threads came after PR 8 started; PR 8 did not take them in.

- A path that a build removes or reads as its own (`404.html`, a script of `_static/`) is tested as a folder of the project too, in every mode that cleans it: the setting off and each other builder.
- A table of the docs that lists what a build writes is tried with each builder it names (`html`, `dirhtml`, `singlehtml`), and says which of them writes each file.
- An address that must not change after the release is tried with a case twin added in a later build, on a system that folds case.

## From PR 8 (#390)

- A name that a setting adds to a page (an inherited member) is found by every way of naming it: the role, the auto-link of help text in each mode and `See also`; a table gives each way with the setting on and off.
- An option that the guide says follows "the order of the file" is tried with members stored outside that file (method files, a folder's files, a namespace over several folders), and the guide says where those go.
- A list joined into a signature is tested with no item for each kind that shows it: an empty list and no list read the same in code and differ on the page.

## From PR 9 (#391)

- A listing that hands options on to the documenters of its files is tested with each `:no-<option>:` against a default of `autodoc_default_options`, beside the same pair at the directive of the file itself.
- A part taken from a name by splitting it at its dots (an entry of the contents, a short name) is tested with a path reference (`private/Secret.m`) as well as with a MATLAB name.

## From PR 10 (#393), first round

PR 11 started before this round; its lessons come here.

- A rule that rewrites the links of an embedded file is tested with each form of link its markup has (inline, a named target, fragment-only, to the same file), with a heading that another embedded file on the page shares.
- A thing that a page may render twice keeps the ids of the rendering that the records choose; a test links into each rendering.
- A warning that names a cause and a setting is tested in each case that reaches it (a suffix not set, a file excluded by a pattern), and names the setting that causes that case; a test follows each advice and gets no warning.
- A title taken from the text of a file is tested with an empty one (`# ` and nothing after it), which counts as no title.
- A directive that reads its content in one markup is tried from a page of each markup the docs show (reST, MyST, MyST with `eval-rst`), and the spec names the host where it differs.
- A sentence of the docs that rules something out ("not a file name alone") is tried at its edge (a file at the project root).

## From PR 11 (#394), user pass of the first round

- A file that cannot be read is tested beside a valid file of the same name and another type: it keeps its path, and never makes the valid file's name ambiguous.
- A warning that says what happens to a file ("documented without content", "left out of listings") is checked in each place the file reaches: a listing with and without `:undoc-members:`, and its own directive.
- A sentence of the docs that says a kind has no part (no signature) is tried with that part written by hand; it is refused, or the docs say that only the inferred part is missing.

## From PR 11 (#394), contract pass of the first round

- A rule that says where a file can be called from (a private folder, a class folder) is tried in MATLAB with a real file, called from a function in the folder the rule names, not from the command window.

## From PR 12 (#395)

- A rule that reads an address of another project reads it as `objects.inv` holds it, never from the URL that a mapping joins to it; a table gives target URIs under each address prefix (`mat/name/`, `mat/ref/`) and one without a trailing `/`.
- A lookup that does what a Sphinx extension does honours each setting that switches that extension off (`intersphinx_disabled_reftypes`): it leaves out items by their type, fallbacks included, and never narrows what a role accepts; a table names a type the role does not take, and checks that the same text links once the setting is gone.
- Two rules of syntax that the guide gives apart (a prefix and quotes, `()` and quotes) are tried together, in each order.
- A new step of a lookup cleans its text as the shared resolver does; its table runs each row with the name plain, with `()`, quoted, and both.
- A number in a summary is computed by a command from the table it sums, and the command is kept beside it.

## From PR 12 (#395)

- A lookup added beside a shared resolver cleans its input the way the resolver does (strip, unquote, a final `()`, NFC); a table gives each row every written form of one name (`q`, `q()`, `"q"`, `"q"()`) for each role that reaches it.
- A number in a rewrite summary is recomputed from the displayed scores before the push, with the arithmetic written beside it; a key point corrected after grading says that the page was not graded again.

## From PR 13 (#396), first round

- A sentence that says what a build does once a setting is set is tried as the only change between two builds into the same folders: a setting with the rebuild `""` reads no page again.
- Code that takes log records away from Sphinx is tried beside Sphinx's own handler on the same record: `exc_info`, `stack_info`, a `subtype` without a `type`.
- A PR that registers a setting names it under "New settings" of `CHANGES.rst`, with the same qualifications as the configuration reference.

## From PR 14 (#397), first round

PR 15 (#398) had no finding when PR 16 started; these come from the two passes of the first round of PR 14, whose answers were still open.

- A command that prints paths of the project is tested with its output piped in an encoding without them (code page 1252 on Windows) and a folder outside ASCII (`api-資料`): what it writes is never followed by a traceback.
- Text a user supplies and the package renders (a Jinja template) refuses what it cannot fill: `{{ absent }}` is an error with file and line, never an empty page written over a good one.
- A summary that advises an option (`-f overwrites`) counts apart what the option cannot change (a page behind a link); a test runs with the option and finds no such advice.
- A promise of "one line" is tested with an error whose message holds a line break.
- A dry run that promises the result of a real run is compared with it, paths and not only counts, in each case that changes a path (a rename that changes only case).
- A name read from `argv[0]` tests the base name, never a part of the whole path; a test puts the other name in a folder above.
- A promise about what output holds (no colour) is tested with each setting that changes it (`PYTHON_COLORS=1` on Python 3.14, `FORCE_COLOR`), not only `NO_COLOR`.
- The key points of the frozen questions are read against each branch of the code they describe (the project's template, the package's, no file), and a list of all a module prints against every place that prints.

## From PR 15 (#398)

- A file that is read twice (by the index, then by the parse) is tested with the file removed between the two reads: a failure of the second read counts as a file that cannot be read, never as one that did not parse.
- A label matched in any case is matched as written with a flag for case, never lowered first; a table has a label whose lower case is longer than it (`İnputs`).
- Each part of an "or" of an exit rule has a row of its table where it is the only cause.
- A setting whose paths need `/` says so in the configuration reference, also for Windows.
- A key point that says a kind is left out names each way a file reaches it (a member of a class file, a method file, a file that joins no class).

## From PR 16 (#399), user pass of the first round

PR 17 started while the contract pass of this round ran; its lessons come later.

- A sentence of the guide about the exit status is tried with `-W` and each setting that changes what counts as a warning (`suppress_warnings`).
- A promise that a file is written whatever the build finds is tried with a warning that comes before the step that writes it (a page that does not read, Sphinx 8.0 with `-W`).
- Advice to share a folder between builders (the doctrees) is tried in each order with an error that only a read of the pages shows, and the strict gate after it.
- A change to `CHANGES.rst` is read rendered: a new paragraph does not move items of an existing list under it.

## From PR 16 (#399), contract pass of the first round

PR 17 (#400) had no finding in its user pass when PR 18 started; its contract pass was still running.

- A batch file that a test or a page runs from its own folder is called by a path (`.\make.bat`, `.\run.bat`), and the test's shell sets `NoDefaultCurrentDirectoryInExePath=1`, so that a bare name fails on every Windows system and not only where the policy is set.

## From PR 17 (#400), contract pass of the first round

- A reader of another tool's file (`.gitmodules`, installation metadata, `pyproject.toml`) is checked against that tool's own writer, and fed each wrong type of a value (a scalar where a table belongs) and a value its parser refuses (`file://[`).
- A path that comes from the user or a setting and is compared with paths of the index is spelled as the index spells it (the case on disk, NFC); a table gives another case and a decomposed name.

## From PR 18 (#401), first round

- A file name handed to git as a pathspec is matched as the file system matches it (`core.ignorecase`), and a command's output is tried with each git setting that changes it (`status.showUntrackedFiles`).
- A template that reads a file the package also reads runs the same table of inputs as the package's reader.
- A test that reads a child's output sets `PYTHONIOENCODING=cp1252` for the child and writes bytes, so it does not depend on the system's code page.
- A command line or a shortcut that a report tells the reader to type is run as printed, or read against the file it runs (`make.bat` takes one target).
- A line compared with a line of `.gitignore` keeps its leading space, which git reads as part of the pattern.
- A frozen key that names a command or a counting unit is read against the code before it is frozen.

## From PR 18 (#401), second round

PR 19 (#402) had no finding when PR 20 started; these come from the second round of PR 18.

- A reader of a git config file (`.gitmodules`) is tried with each form of a value that `git config --file <file> --get` reads back (quotes, `%`, `#` inside quotes, a backslash at the end of a line), and a test compares the two.
- A path printed in a command line for the reader to type is tried in each shell the docs name with a folder that the shell expands (`%NAME%` in `cmd.exe`, `$NAME` in `sh`).
- A helper shared by readers of two file formats (`.gitignore`, `.gitattributes`) follows each format's own rule, and a table runs each format with the same edge (a leading space).
- A key point corrected after grading names the words of each graded answer that still earn it, or the score is marked as not graded again.

## From PR 19 (#402)

PR 19's threads came after PR 20 started; PR 20 did not take them in.

- A guide that a command writes for others names the requirement it needs (`>=` the running version), and a test installs that list in a fresh environment from the index: 0.x must not satisfy it.
- An environment variable that a generated script reads as its own (`UV`) is tried set to what the tool itself sets it to, and to its path.
- A path the user chooses and a command writes into a pattern file (`.gitignore`) escapes that file's glob characters; a table gives `[`, `*`, `?` and `!`.
- Advice to undo a command (`git restore`) is tried on a file the command created, not only on one it changed.
- A guard that checks the files a tool will edit asks the tool where it looks: uv searches upward for `pyproject.toml`; a test has the file only in a folder above.
- A frozen key point that says a run can be repeated names each option the saved answers do not hold (`-o`).

## From PR 20 (#403)

- A reader of a log that groups records by type has a table row with a record over several lines.
- A recipe of a skill or a guide is run in each setup it says it supports (a plain project and a uv project), up to its last step.
- A command that a walkthrough gives after a `cd` is run from that folder; a line of shell syntax (`set`) names its shell, and each shell the docs name gets its own line.
- An error that a library raises (`shutil.Error`) is printed as the command's own errors are: one line, `/` in paths, tested with a real failure, not a stub.
- A promise of one error line holds for every way argparse can fail, also an unknown argument with a line break.
- A key point about what a wheel ships is tried by building the wheel with names that a glob may skip (a leading dot).

## From PR 23 (#411)

PR 23 had no finding when PR 24 started; this comes from a CI job of its own.

- A test that replaces a function of the standard library replaces it for the module under test only: coverage and pytest call the same function at any time, in an order that changes with the random seed.

## From PR 24 (#412), user pass of the first round

PR 25 was opened while the contract pass of this round was still to come; its lessons come later.

- A new release of the grammar is compared with the old one on each token it reads differently, in each place a line can hold it (`%{` alone on its line, and after code), and each new warning is checked against a run of that file in MATLAB.

## From PR 24 (#412), contract pass of the first round

PR 25 (#413) had no review when PR 26 was opened.

- A PR that makes a file warn that did not before, also through a new release of a dependency, has an entry in `CHANGES.rst` that names the warning and says that a build with `-W` fails for it.
- A rule on the white space beside a mark is tried in MATLAB with each control character and with a Unicode blank, not only with spaces and tabs: a form feed ends a line there.

## From PR 25 (#413), user pass of the first round

- A PR that follows a decided difference from MATLAB says so where a user meets it: on the docs page that promises MATLAB's behaviour (`help-text.rst`) and in `CHANGES.rst`, with what disappears from the pages. A table row alone reads as a mistake.

## From PR 26 (#414), first round

- A naming rule on a file's own name is run in MATLAB with files that declare another name than the file has. Runs of `+demo/switch.m` that declares `switch` missed that the same file, declaring another name, is callable.
- A spec sentence that says a function gives `None` for "a file that is not callable" is tried on each reason: a method file that only a folder above makes not callable keeps its class.

## From PR 27 (#417), before the first round

- When the form of a printed text changes, read the tests that are skipped on this system (`skipif` with `win32`) and change them by hand: the local suite cannot fail on them. The push then costs a whole CI run.
- A new test that compares Sphinx's own warnings is run with the oldest Sphinx before the push: the type at the end of a warning (`[toc.not_included]`) can be missing there.

## From PR 27 (#417), first round

- After a sweep that gives every path a new form, read each example whose point is that the text is _not_ such a path (rows with `None`, `NotFound()` or "finds nothing"): the sweep turns them into the opposite. Running the rows of the spec's tables against the code finds them at once.
- A number that a spec repeats from the code (`DATA_VERSION`) is held by a test, or it stays behind when the code's rises.

## From PR 28 (#419), before the first round

- A test that starts Python in a process of its own hands on no `COV_CORE*` or `COVERAGE*` variable, when the process runs outside the checkout: with the old pytest-cov of the oldest Sphinx its data lacks the branch setting, and the job fails after every test has passed.
- The suite on the oldest Sphinx is run with coverage before the push. With `--no-cov` it cannot show the point above.

## From PR 28 (#419), first round

- A check that refuses a name for not existing is tried with each thing that a setting or a file adds under that name: a member inherited from a class of the project, a method file, a member behind `:reference:`.
- A PR that refuses what the version before accepted prints the way out in the warning itself; a test follows it. The case is tried with a real project that uses it (a function that returns a struct with functions).
- Refusing a description also refuses what is nested in it: a table has the nested directive with each option that names an object by hand.
- A row of a table in the guide that covers several directives and roles is tried with each of them, not with one.
- A hint is found by the lookup it leads to, never by the form of the text or by a row's own path: a test pastes each hint (a folder that looks like a namespace and is none, a member and a method file with a final `/`).

## From PR 29 (#420), all five rounds

One finding took five rounds: each fix gave a warning advice that did not work in a case beside it.

- A warning that advises a setting is made by trying the advice: the code looks the name up with the advised setting and prints it only when the name then finds the object. Rules that predict the outcome missed a case in each round.
- The test of such advice follows it as printed: it changes the setting, builds again, and sees the link and no warning. It has a row for each thing that comes before the advised place (the current folder, a private folder, a setting that has a folder there already) and for each kind of file (class, function).
- The advice is tried with the lookup that the text itself uses. A superclass is found by another function than a name in help text.
- A match that is ambiguous is no "nothing found": the steps that follow a miss must not run for it. When one such place is fixed, look for every other caller of the same step in that round.
- A sentence of the docs that says what a setting does for the user ("makes it a link") is tried on a real project of the gauntlet: there the file was on no page.
- A lookup of several steps tells "two of them, so none" apart from "nothing": a table gives each step two candidates that differ only in case, beside a later step that would find something (a member, a file on the search path).

## From PR 30 (#421), all rounds

PR 31 (#423) had no finding when PR 33 started; these come from the review of PR 30, whose 35 threads were answered before its merge.

- A setting that changes what a name finds (inherited members) is tried with every role, split into those that take members and those that take none, each with a same-named object of another type in the class, a superclass, a namespace beside the class, and another project's inventory; one table runs them all with the setting on and off.
- An option that stops a walk (`:inherited-members: Base`) is followed into every helper that reads the walk: each one takes the stopped walk or the whole one on purpose, and a table has multiple inheritance with a same-named member in the stopped class and in another.
- A form that the shared splitter accepts (`[] =`, `x =` before a name) is tried in every directive that splits its argument, hand-written, auto and listing, and refused before anything is looked up.
- The interface block of a spec is compared with the dataclasses and signatures of the code before the push; a field the code reads and the block lacks is a finding.
- After a round of fixes to one function, every paragraph of every spec that names it (`external.md`, `domain.md`, the invariants included) is read again: most minor findings of the later rounds were such leftovers.

## From PR 33 (#427)

PR 33 had no review when PR 34 started: its label was `review:requested`. PR 31 (#423) and PR 32 (#425) had no thread either; nothing new is learned here.

## From PR 33 (#427), first round

PR 34 started before this round; its lessons come here.

- A command of the docs that sends its output to a file (`>`) is tried in Windows PowerShell 5.1, whose `>` writes UTF-16; the page gives a form that writes UTF-8, and the code that reads the file takes `utf-8-sig`.
- A sentence of the docs that says MATLAB calls none of the files below a folder is tried in MATLAB with each kind of folder there: a plain folder, a namespace folder, a class folder.
- A check that can fail with no finding logs one line for each cause, and a test has a row where that cause is the only one.
- A command that needs a setting checks it itself and prints the shortest way to set it, not the build's longer error.
- After a fix changes what an error prints or renames a test, the frozen key points and their sources are read against the new text.

## From PR 34 (#428)

PR 34 had no review when PR 35 started: round 1 waited for the reviewer. Nothing new is learned here.

## From PR 35 (#429)

PR 35 had no review when PR 36 started: round 1 waited for the reviewer, and PR 34 (#428) waits for the maintainer with no thread. Nothing new is learned here.

## From PR 34 (#428), all rounds

PR 35 started before these rounds; their lessons come here.

- A command line printed for one shell says that shell in its header and is tried in each other shell the docs name: PowerShell hands a batch file an argument without a space without its quotes, so `cmd.exe` reads its `>`.
- `cmd.exe` lines that run a batch file are tried in a batch file of their own: without `call`, it stops after the first `.\make.bat` with exit code 0.
- A file name the user gives (`--answers`) is tried as a folder of that name, and as a file that cannot be written.
- A line written into `.gitignore` or `.gitattributes` of a folder starts with `/` when it means that folder's own file; without it, git matches the name in every folder below.
- A rule that keeps an order (the files of one folder) has a test that changes only that order.
- After the fixes of a round, the PR description and the ticket's comments are read against the new behaviour.

## From PR 35 (#429), all rounds

- Lines that a page gives to add to `conf.py` are tried on top of what `scmd quickstart` writes for that case (the theme and its `html_theme_options`), with a strict build.
- Advice to change a generated file (an option on an API page) is tried with the command that writes it again and with its `--check`; the page says where the change lasts (a template of the project's own).
- A page about a service (Read the Docs) gives the setup for each kind of project that `scmd quickstart` supports, with uv and without, or says that it gives none.
- A depth or a limit that a page names is tried at its edge and one past it.
- A command of the docs that names a folder inside an environment (`bin/python`) is given in a form that works on Windows too (`Scripts`), or in one that names no such folder.
- A command that checks an installed package runs Python with `-I`, or outside the checkout: from the repository root, `python -c` imports the checkout.
- A sentence that says what MATLAB shows (`help`, `doc`) is tried in MATLAB.
- A test that finds commands in the docs is fed each form the docs write them in: a code block, an inline literal, a quoted string, a line that wraps, after a folder or `uvx`.

## From PR 36 (#430), first round

- A change of CI that adds a way to fail with nothing to fix (a job without a runner) says in `author.md` and `DEVELOPMENT.rst` who runs the job again, and how.
- A PR that changes a decision of a ticket or a decision record adds a dated note at that record, not only in the PR's own ticket.
- Each stop of the 20-minute path asks one question; read the stops against `review.md` before the push.

## From PR 37 (#434), first round

- A walkthrough of the docs is run to its end in a project folder whose name a tool refuses (`Übung données`, `My Toolbox (v2)`), and in a project that already has the folder it writes (`docs` in use); the page says what to type then.
- A command the docs write bare (`scmd`, `sphinx-build`) is run in the setup that the walkthrough leaves (a uv project, where it is not on `PATH`); the page says what goes in front of it.
- A page for newcomers is run on a real project of the gauntlet, and what the output shows that the page does not mention (hundreds of warnings, lines marked ERROR) gets a sentence.
- A recipe that copies or indexes a built site counts the files of the stable addresses (`mat/`) apart from the pages.
- A sentence about where a relative path starts names the settings it covers (`matlab_*` from the source folder, Sphinx's own from the configuration folder) and is tried with `-c`.
- A definition that lists kinds (an object) is read against the table of directives and roles.

## From PR 38 (#436), all rounds

- A new target of a link in help text (a namespace in "See also") is tried in MATLAB's `help` before it is built, with each letter case and depth (a top-level `plot` beside `geom.util`), with an object only off the search path, and with a name that a plain folder shares.
- A role that the package now writes for the user (a link in help text) is built with `-n -W` on a project with folder-grouped API pages, beside the base: a strict build that passed must still pass.
- A refusal of a hand-written directive is tried with each object that reaches it by another way (an old-style class folder, a class in a P-file), and the page a user reads names the way out.
- A release note or a page that promises what a warning says is tried with each form of the argument (a MATLAB name, a path, a bare name after `mat:namespace` or `mat:class`), and the row of the warning in `docs/reference/warnings.rst` is changed with it.
- Each branch of a new check is deleted alone in a copy of the code, and a test fails for each one.
- A sentence of a spec that says what a lookup finds ("the path `/tools` finds a plain folder") is a row of a test that runs it.
- New code, specs and docs are searched for the words that `GLOSSARY.md` lists under _Avoid_ before the push; a new term is added to `GLOSSARY.md` in the same PR.

## From PR 39 (#440), all rounds

- A definition of a folder (the configuration folder) is tried with each tool the docs name that places that folder (sphinx-multiversion, sphinx-multiproject), not only with `-c`.
- A definition that says what a thing is not ("not the project root") is tried with a build where it is; the docs allow what builds without a warning, or it warns.
- A sentence rewritten to pass a new check is read against the old one for what it lost ("or module"); the check is changed, not the meaning.
- Each part of a new regular expression is changed alone in a copy (`(?:e?s)?` to `s?`, `(?<![\w-])` to `(?<!\w)`), and a row of its table fails for each.

## From PR 40 (#444)

PR 40 had no review when PR 41 started: round 1 waits for the reviewer. Nothing new is learned here.

## From PR 40 (#444), user pass of the first round

PR 41 started before this pass; its lessons come here.

- A fixture that a page calls valid MATLAB is run in MATLAB file by file, a binary file (`.mlapp`) among them: the class it holds must have the file's name.
- An option shown to render (`:deprecated:`, `:platform:`) is shown where it renders: on a directive without `:no-index:`, with the folder index or the link that shows it.
- A sentence that counts ("all but the two") is checked by a command that counts, kept beside it.
- Text for others is searched for short options (`-n`, `-W`, `-b`) before the push.
- Help text of a fixture is built with `matlab_auto_link = "all"` and searched for links that nobody meant ("the tools").
- A page that promises to name each of its warnings is read against the build log, warning by warning.

## From PR 41 (#445)

PR 41 had no review when PR 42 started: round 1 waits for the reviewer. Nothing new is learned here.

## From PR 41 (#445), all rounds

PR 42 started before these rounds; their lessons come here.

- A change to the name a file gets is followed into every reader of that name (the page folder of `scmd apidoc`, the walk of `scmd unlisted-folders`), and a test puts a namespace folder and a class folder below the new place.
- A rule on a kind of folder (a class folder) is tried in MATLAB with each way a folder of that kind is made, an old-style class folder without a `classdef` among them.
- A check that counts a folder for what it holds is tried with each kind of file there: a class, a function, a sidecar doc whose stem is an identifier and one whose stem is not.
- A reason that a warning prints is read against the case beside it that the same PR makes work.
- A script that writes MATLAB fixtures never gives two files of one folder names that differ only by case: on Windows they are one file.

## From PR 42 (#446), first and second rounds

- A command line of the docs with `uv run` in front is tried in a fresh clone of the uv project that `scmd quickstart` sets up, where a bare `uv run` does not install the group `docs`.
- An error that should name a file is tried with an `OSError` that names none (a lock on Windows, a `PermissionError` without a file name) at every read and write that the command reaches, in helpers outside the diff too.
- A row of the guide that says what a field of a template holds is run with a template that prints the field, in both groupings and in each case the rule of its module tells apart; the row gives the rule of the code, not one case of it.
- A sentence rewritten after a finding is read against the old one for each case the old one got right.

## From PR 43 (#447)

PR 43 had no review when PR 44 started: round 1 is running. Nothing new is learned here.

## From PR 43 (#447), first round

PR 44 started before this round; its lessons come here.

- A sentence that says where the paths of a second `conf.py` start is tried with each Sphinx setting that holds a path (`html_static_path`, `templates_path`): Sphinx starts those at the configuration folder.
- An option that follows a Sphinx option (`--conf-dir`) is tried with each edge that Sphinx's own parser handles (an empty value), and does what Sphinx does there, or the help says where it differs.
- Once a command reads more than one `conf.py`, each error that names `conf.py` says which one, and a test reads the path in the message.
- A command line that a generated file gives another tool (a long option of `sphinx-autobuild`) is tried with the oldest release of that tool that the requirements allow; the requirement names the lowest release that takes the line.
- Each call that picks one of two folders for a relative path is swapped for the other folder alone in a copy of the code, and a test fails for each.

## From PR 44 (#448)

PR 44 had no review when PR 45 started: round 1 waits for the reviewer. Nothing new is learned here.

## From PR 44 (#448), user pass of the first round

PR 45 (#449) had no review when PR 46 started: round 1 waits for the reviewer. These come from the user pass of PR 44, whose contract pass was still running.

- A floor raised in an extra (`[markdown]`) is tried in a project that names the dependency itself, without the extra, at the old release: the build says what is missing, or the page keeps its sentence on what the older release gets wrong.
