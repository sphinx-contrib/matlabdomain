# Follow MATLAB

Where MATLAB defines a behaviour, matlabdomain does what MATLAB does: which file a name finds, what can be called, what `help` shows. A reader of the docs then gets the object they would get at MATLAB's command line, and a question about how the tool should behave has an answer that can be run instead of argued.

A **deviation** is allowed where following MATLAB would copy a MATLAB bug. The others were accepted one by one, most of them because the tool reads files and never runs MATLAB, or because a page is not code. Every deviation is listed with its reason on one docs page, "Where matlabdomain differs from MATLAB". A difference that is not on that page is a defect until it is decided and listed.

## What follows from it

**The user gives the search path.** Which of two files a name finds depends on MATLAB's search path, which the tool cannot see. So `matlab_src_search_path` is required: the project's folders in MATLAB's order, exported from MATLAB and checked in. Folders to document that are not on the path are in `matlab_src_off_path_folders`, and what a file's code does to the path is in `matlab_src_search_path_changes`. **Precedence** then chooses as MATLAB does, so no name of the project is ambiguous. A file that is shadowed or off the path is still documented, and is reached by its path reference.

**A file MATLAB cannot call stays in the index.** `run-analysis.m` is not **callable**: it gets one `mat.not_callable` warning, and a page can document it by its path reference. Only what no listed folder brings, what the exclude patterns match, a name that a page could not write and the contents of a folder named like a code file (`tools.m/`) are left out.

**A MATLAB name first.** A page uses a MATLAB name, and so do generated pages and advice texts. A path reference is for what a name does not reach: a shadowed or off-path file, a private file, a file that is not callable.

**A path starts with `/`, `./` or `../`.** In every directive and role, text that starts with `/` is a path from the project root (`/tools/f.m`), and text that starts with `./` or `../` is a path from the current folder. Any other text is a MATLAB name. The path reference itself has the leading `/`, so what a page writes, the object's identity and its entry in `objects.inv` are the same text.

**Help text is MATLAB's, not a page.** It is written for `help`, so a name in it is written as `help` reads it, without a leading `/`: "See also" links `scale.m`, `Cls.method`, `Class/method`, and a name in another letter case when no exact one is found.

## Which MATLAB

matlabdomain supports a fixed range of releases: R2024a to R2026b when this was decided. The newest **supported release** is the default of `matlab_version`, and a release outside the range is a config error.

- A new MATLAB release is assessed before it is supported, so the newest supported release can be older than the newest MATLAB. Until then it can be run to look ahead.
- Where a new release changes a behaviour, the change applies only when `matlab_version` names that release or a later one. An older configured release keeps its own behaviour.
- Where the tool models no difference between releases, it does what the newest supported release does.

## How a claim about MATLAB is settled

By running MATLAB on a small example, never from memory. Where only MathWorks' documentation was read, the text says so. The run is recorded: the example, the release and what MATLAB printed, kept beside the test that pins the behaviour. A recorded run can be repeated on a new release, and what differs is what that release changed.

## Consequences

- A project must export its search path before its docs build, and export it again when its folders change. The quickstart writes a first list, and an `scmd` command names the folders that are in no list.
- Changing the order of the search path can change which object a name links to and which file has the address `mat/name/<name>`. The address under `mat/ref/` does not depend on it.
- The form of a path reference, the anchors and the stable addresses freeze at 1.0.0, and what a name finds is hard to change after it. Adding a required setting later would break every project, so the search path is in 1.0.0.
- Supporting a new MATLAB release is work of its own, not a change of one constant.
- Part of ADR 0004 is replaced: the form of the path reference, the lookup order, and `matlab_src_include_patterns`. Its decision, that `matlab_src_dir` is removed, stands.

The rules in full (what is in the index, what is callable, the lookup order, the near misses and their hints) belong in the specs of the modules that apply them, not here. Until those specs hold them, they are in `.scratch/1.0-open-issues/lookup-rules.md` and `search-path.md`.

## Considered Options

- **No search path: a name that several files share gets a chooser page or an ambiguity warning.** This was the rule's one standing exception at first. Rejected: MATLAB always finds one file, so the docs would differ from it exactly where a reader needs help, and each such name needed a workaround of its own.
- **An optional search path.** Rejected: the rules for projects without one would all stay, beside the rules for projects with one.
- **Leave a file with an invalid name out of the index.** Rejected: real projects have such files (Psychtoolbox-3 has about 294), and one that is left out disappears from the docs. In the index it can be documented by its path reference, and the warning says why MATLAB cannot call it.
- **Paths in quotes** (`"tools/f.m"`). Rejected: MyST removes the quotes of an option value that starts with one, and drops every option of the directive when text follows the closing quote. The written text and the identity would also differ.
- **No mark on paths: the lookup order tells a path from a name.** Rejected: where a text could be both, the order picks one silently, and the page does not say which was meant.
- **Always follow the newest MATLAB.** Rejected: a release nobody has assessed would change the docs of projects that do not use it.
