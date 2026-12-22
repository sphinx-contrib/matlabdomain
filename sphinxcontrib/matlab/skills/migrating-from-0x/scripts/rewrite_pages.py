"""Rewrite the pages of a 0.x matlabdomain project to 1.0, or list hand fixes.

Usage: python rewrite_pages.py --root ROOT [--write | --summary] PATH...

ROOT is the MATLAB project root, the folder ``matlab_src_dir`` named in 0.x.
PATH is a page (``.rst``, ``.md``) or a folder searched for them, outside
``_build``. Without ``--write`` it prints a diff and changes nothing;
``--summary`` prints only the pages that would change and the notes.

It turns ``module``, ``automodule`` and ``currentmodule`` into
``mat:namespace``, ``mat:autonamespace`` (a ``+`` folder, by its MATLAB name)
or ``mat:folder``, ``mat:autofolder`` and ``mat:currentfolder`` (any other
folder, by path reference), and ``:mat:mod:`` into ``:mat:namespace:`` or
``:mat:folder:``. A 0.x dotted name in an auto directive or a role that names
a file below ROOT becomes its path reference (``target/+pkg/Cls.m.area``).
``exception`` and ``:mat:exc:`` become ``class`` and ``:mat:class:``,
``:ref:`` links to ``modindex`` and ``mat-modindex``, and links to
``mat-modindex.html``, lead to ``mat-folderindex``,
``:friend-members:`` becomes ``:access-list-members:``, and
``:special-members:`` is removed from a MATLAB directive. A directive or a
role without ``mat:`` is read as one of the MATLAB domain, until a
``default-domain`` of the page names another; ``:py:class:`` and the like,
and the options of another domain's directive, are left alone. Names of
directives, roles, options and domains are read in any case, a directive
may start a list item, and have more than one space after its ``..`` or one
before its ``::``, as for docutils; a tab before the ``::`` goes to the
next 8 columns, as there; in an ``eval-rst`` fence of Markdown, the
columns start where MyST starts the fence's body, after its block quotes,
list item and indent, and so does each indent, also when one line has
blanks before its ``>`` and the next none; a line with a tab among those is
listed. A name
on the line after a directive's ``::`` is its argument, also of
``default-domain``, as for docutils. A name
that is already a path reference from ROOT (``demo.mlapp``) is found there
first, as 1.0 finds it, also after a module directive. A code block
(``code-block``, a paragraph that ends in ``::``, a Markdown code fence) is
an example and stays as it is. Everything it cannot rewrite is
listed under "Check by hand", also a page that cannot be read or written,
which makes the exit status 1. Help text in ``.m`` files is not changed.

Standard library only; it imports nothing of sphinxcontrib-matlabdomain.
"""

import argparse
import difflib
import re
import sys
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

#: The auto directives of 0.x for one object, which 1.0 has too.
AUTO = r"auto(?:class|function|method|script|attribute|enum|data|application)"
MODULE = r"(?:auto|current)?module"
EXCEPTION = r"(?:auto)?exception"
#: What comes before a directive: an indent, Markdown block quotes ("> ")
#: around an eval-rst block, and the markers of list items (``*``, ``1.``,
#: ``(a)``), whose width is the indent of their body.
BULLET = r"(?:[-*+\u2022\u2023\u2043]|\(?(?:\d+|#|[a-z]|[ivxlcdm]+)[.)])[ \t]"
START = rf"(?:[ \t>]|{BULLET})*"
#: The start of a directive of reST, and the end of its name, as docutils
#: reads them: ``..  note ::`` is a directive too.
DOTS = r"\.\.[ \t]+"
COLONS = r" ?::"
# docutils and Sphinx read the names of directives, roles, options and
# domains in any case (``.. Default-Domain:: PY``): so does every pattern.
ANY_CASE = re.IGNORECASE
RST_DIRECTIVE = re.compile(
    rf"^(?P<lead>{START}){DOTS}(?P<mat>mat:)?(?P<kind>{AUTO}|{MODULE}|{EXCEPTION}){COLONS}"
    r"[ \t]*(?P<name>\S*)(?P<rest>.*)$",
    ANY_CASE,
)
MD_DIRECTIVE = re.compile(
    rf"^(?P<lead>{START})(?P<fence>`{{3,}}|~{{3,}})\{{(?P<mat>mat:)?"
    rf"(?P<kind>{AUTO}|{MODULE}|{EXCEPTION})\}}[ \t]*(?P<name>\S*)(?P<rest>.*)$",
    ANY_CASE,
)
REMOVED_OPTION = re.compile(r"^[ \t>]*:special-members:", ANY_CASE)
FRIEND_OPTION = re.compile(r"^([ \t>]*):friend-members:", ANY_CASE)
MODINDEX = re.compile(r"(:ref:`(?:[^`<]*<)?)(?:mat-)?modindex(>?`)", ANY_CASE)
MODINDEX_PAGE = re.compile(r"\bmat-modindex\.html\b")
REMOVED_DIRECTIVE = re.compile(
    rf"^{START}(?:{DOTS}|(?:`{{3,}}|~{{3,}})\{{)(?P<mat>mat:)?"
    rf"(?:decorator|decoratormethod|classmethod)(?:{COLONS}|\}})",
    ANY_CASE,
)
#: Any directive, and the one that names the page's default domain.
ANY_DIRECTIVE = re.compile(
    rf"^{START}(?:{DOTS}|(?:`{{3,}}|~{{3,}})\{{)(?P<name>[\w:.+-]+?)(?:{COLONS}|\}})",
    ANY_CASE,
)
DEFAULT_DOMAIN = re.compile(
    rf"^(?P<lead>{START})(?:(?P<rst>{DOTS}default-domain{COLONS})"
    rf"|(?:`{{3,}}|~{{3,}})\{{default-domain\}})[ \t]*(?P<domain>\S*)",
    ANY_CASE,
)
#: A line that goes on with a directive's argument: indented below it, no option.
CONTINUED = re.compile(r"^(?P<lead>[ \t>]*)(?P<text>[^\s:].*)$")
#: A Markdown fence, and the directives whose body is code.
FENCE = re.compile(rf"^{START}(?P<fence>`{{3,}}|~{{3,}})[ \t]*(?P<info>.*)$", ANY_CASE)
CODE = {"code", "code-block", "sourcecode", "doctest", "testcode", "testoutput"}
CODE_DIRECTIVE = re.compile(
    rf"^{START}{DOTS}(?:{'|'.join(sorted(CODE))}){COLONS}", ANY_CASE
)
#: The start of explicit markup of reST: no paragraph, also when it ends in ``::``.
EXPLICIT = re.compile(r"\.\.(?:[ \t]|$)")
LEAD = re.compile(r"[ \t>]*")
OPENER = re.compile(START, ANY_CASE)
#: The roles of 0.x.
KINDS = r"class|func|meth|attr|mod|obj|scpt|app|exc|data|const|enum"
# A role of another domain (``:py:class:``) is no role of 0.x.
ROLE = re.compile(
    rf"(?<![\w:.-]):(?P<mat>mat:)?(?P<kind>{KINDS}):`(?P<target>[^`]+)`", ANY_CASE
)
MD_ROLE = re.compile(
    rf"\{{(?P<mat>mat:)?(?P<kind>{KINDS})\}}`(?P<target>[^`]+)`", ANY_CASE
)
EXTENSIONS = (".m", ".mlapp")


def walk(root: Path, base: Sequence[str], parts: Sequence[str]) -> str | None:
    """Return the path reference of the dotted ``parts`` below ``root/base``.

    Each part is a file (``f`` for ``f.m`` or ``f.mlapp``), or a folder
    (``f``, ``+f`` or ``@f``): the rest of the name after a file is a member
    (``Cls.m.area``). A file part already followed by its extension
    (``f.m``, ``f.mlapp``) is a path reference of 1.0, and stays one, also
    beside a file of the same name and another extension. A class folder
    ``@C`` with a ``C.m``, also one that ``base`` ends in, is that class
    (see `_in_class`). A name that ends at another folder gives the folder
    (``target/+pkg/``). ``None`` when a part is not found.
    """
    folder = root.joinpath(*base)
    found = list(base)
    if found and found[-1].startswith("@"):
        member = _in_class(folder, found, list(parts))
        if member is not None:
            return member
    for index, part in enumerate(parts):
        rest = list(parts[index + 1 :])
        # The extension the name gives (``demo.mlapp``) before the others.
        named = [extension for extension in EXTENSIONS if rest[:1] == [extension[1:]]]
        for extension in [*named, *EXTENSIONS]:
            if (folder / f"{part}{extension}").is_file():
                if rest[:1] == [extension[1:]]:
                    # Already a path reference of 1.0 (``f.m``, ``f.m.x``).
                    rest = rest[1:]
                return ".".join(["/".join([*found, f"{part}{extension}"]), *rest])
        for name in (part, f"+{part}", f"@{part}"):
            if (folder / name).is_dir():
                folder, found = folder / name, [*found, name]
                break
        else:
            return None
        member = _in_class(folder, found, rest) if name.startswith("@") else None
        if member is not None:
            return member
    return "/".join(found) + "/" if found else "./"


def _in_class(folder: Path, found: Sequence[str], rest: list[str]) -> str | None:
    """Return the reference of ``rest`` in the class of the class folder ``folder``.

    ``found`` are the folders down to it, the last ``@C``. ``None`` when it
    holds no ``C.m``. 0.x names the class ``@C.C`` as well as ``@C``, so a
    first ``C`` of ``rest`` is the class itself. The rest is a member, also
    one in a method file of the folder (``@C/C.m.open``).
    """
    name = found[-1][1:]
    if not (folder / f"{name}.m").is_file():
        return None
    if rest[:1] == [name]:
        rest = rest[1:]
        if rest[:1] == ["m"]:  # already the path reference ``@C/C.m``
            rest = rest[1:]
    return ".".join(["/".join([*found, f"{name}.m"]), *rest])


def walk_folder(root: Path, name: str) -> str | None:
    """Return the path reference of the folder of the 0.x module ``name``.

    ``.`` is the root, ``./``. ``None`` when it names no folder below ``root``.
    """
    if name in {".", ""}:
        return "./"
    folder, found = root, []
    for part in name.split("."):
        for candidate in (part, f"+{part}", f"@{part}"):
            if (folder / candidate).is_dir():
                folder, found = folder / candidate, [*found, candidate]
                break
        else:
            return None
    return "/".join(found) + "/"


def resolve(root: Path, current: Sequence[str], name: str) -> str | None:
    """Return the path reference of the 0.x ``name``, or ``None``.

    It looks below the folder of the current module first, then below the root.
    A name that is already a path reference from the root (``demo.mlapp``,
    ``ping.m.x``) is found there first, as 1.0 finds it.
    """
    parts = name.removesuffix("()").split(".")
    from_root = walk(root, [], parts)
    if current and from_root != ".".join(parts):
        found = walk(root, current, parts)
        if found is not None:
            return found
    return from_root


def folder_parts(reference: str) -> list[str]:
    """Return the folder names of a folder reference: ``a/+p/`` gives ``a``, ``+p``."""
    return [part for part in reference.rstrip("/").split("/") if part not in {"", "."}]


def namespace_of(reference: str) -> str | None:
    """Return the MATLAB name of a folder reference's namespace, or ``None``.

    ``a/+p/+q/`` gives ``p.q``. ``None`` when it is no ``+`` folder, or is
    below a class folder.
    """
    parts = folder_parts(reference)
    if not parts or not parts[-1].startswith("+"):
        return None
    if any(part.startswith("@") for part in parts):
        return None
    names: list[str] = []
    for part in reversed(parts):
        if not part.startswith("+"):
            break
        names.append(part[1:])
    return ".".join(reversed(names))


class Page:
    """The rewrite of one page: its notes, the current module's folder and domain.

    ``owner`` is the domain of the directive whose options follow: ``mat``,
    ``other``, or ``None`` after a blank line. ``literal`` is the indent of
    the line above a literal block of reST that is open, and ``fences`` the
    Markdown fences that are open: the fence, its directive, whether its
    body is code, and what Markdown takes off the lines of its body: its
    block quotes and its indent.
    """

    def __init__(self, root: Path, where: str) -> None:
        self.root = root
        self.where = where
        self.notes: list[str] = []
        self.current: list[str] = []
        self.domain = "mat"
        self.owner: str | None = None
        self.literal: int | None = None
        self.fences: list[tuple[str, str | None, bool, tuple[int, int, bool]]] = []
        self.markdown = where.endswith(".md")

    def matlab(self, match: re.Match[str]) -> bool:
        """Return whether the directive or role of ``match`` is of the MATLAB domain."""
        return bool(match["mat"]) or self.domain == "mat"

    def note(self, line: int, text: str) -> None:
        """Note what the line ``line`` needs, located as ``page:line``."""
        self.notes.append(f"{self.where}:{line}: {text}")

    def rewrite(self, text: str) -> str:
        """Return ``text`` rewritten; what needs a hand fix goes to the notes."""
        out = []
        lines = text.splitlines(keepends=True)
        index = 0
        while index < len(lines):
            number, line = index + 1, lines[index]
            index += 1
            original = line.rstrip("\r\n")
            end = line[len(original) :]
            seen = self.as_docutils(original, number)
            body = seen
            if self.in_literal(body):
                if _forms(body):
                    self.note(
                        number, f"check by hand (in a code block): {body.strip()}"
                    )
                out.append(line)
                continue
            self.opens_literal(body)
            if not body.strip(" \t>"):
                self.owner = None
            if domain := DEFAULT_DOMAIN.match(body):
                # Without an argument Sphinx reports it and keeps the domain.
                after = lines[index : index + 1]
                self.domain = _domain(domain, after, self.cut()) or self.domain
            if self.owner != "other":
                if REMOVED_OPTION.match(body):
                    self.note(number, "removed :special-members:")
                    continue
                body = FRIEND_OPTION.sub(r"\1:access-list-members:", body)
            removed = REMOVED_DIRECTIVE.match(body)
            if removed and self.matlab(removed):
                self.note(number, f"check by hand (no such directive): {body.strip()}")
            body = MODINDEX.sub(r"\1mat-folderindex\2", body)
            body = MODINDEX_PAGE.sub("mat-folderindex.html", body)
            match = RST_DIRECTIVE.match(body) or MD_DIRECTIVE.match(body)
            if match and not self.matlab(match):
                match = None
            if directive := ANY_DIRECTIVE.match(body):
                mat = match or directive["name"].lower().startswith("mat:")
                self.owner = "mat" if mat else "other"
            if match and match.re is RST_DIRECTIVE and not match["name"]:
                joined = _continued(match, lines[index : index + 1], self.cut())
                if joined is not None:
                    body, end = joined
                    index += 1
                    match = RST_DIRECTIVE.match(body)
            if match and match["kind"].lower().endswith("module"):
                body = self.module(match, number)
            elif match:
                body = self.directive(match, number)
            body = self.roles(body, number)
            # A line that does not change keeps its tabs.
            out.append((original if body == seen else body) + end)
        return "".join(out)

    def rst(self) -> bool:
        """Return whether the next line is reST.

        reST is a page that is no Markdown, or the body of an ``eval-rst``
        fence.
        """
        return not self.markdown or any(
            name == "eval-rst" for _, name, _, _ in self.fences
        )

    def as_docutils(self, line: str, number: int) -> str:
        """Return the line ``line`` as docutils reads it, in reST; else as it is.

        A line of an ``eval-rst`` fence whose columns MyST may count
        otherwise is noted.
        """
        if not self.rst():
            return line
        seen = _as_docutils(line, self.cut())
        if "::" in seen and not _sure(line, self.cut()):
            self.note(
                number,
                "check by hand (a tab before the text of a line of an eval-rst "
                f"fence, which MyST may read otherwise): {line.strip()}",
            )
        return seen

    def cut(self) -> tuple[int, int, bool]:
        """Return what Markdown takes off a line of reST before docutils reads it.

        In an ``eval-rst`` fence: its block quotes (``> ``) and the indent of
        the fence, see ``_md_cut``. Nothing in a reST page.
        """
        found = [cut for _, name, _, cut in self.fences if name == "eval-rst"]
        return found[-1] if found else (0, 0, False)

    def inner(self, body: str) -> str:
        """Return the line ``body`` of reST as docutils gets it: past the ``cut``.

        Its indent is measured there: MyST takes the block quotes off before
        docutils reads it, also ``   > `` that is wider than ``> ``.
        """
        return _unfence(body, *self.cut()[:2])[1]

    def in_literal(self, body: str) -> bool:
        """Return whether the line ``body`` is code: in a literal block or fence.

        It opens and closes the Markdown fences. The examples of a code
        block are left as they are, and the current folder too.
        """
        fence = FENCE.match(body)
        if fence and self.fences and not fence["info"]:
            mark, _, code, _ = self.fences[-1]
            if fence["fence"].startswith(mark):
                self.fences.pop()
                return code
        if self.fences and self.fences[-1][2]:
            return True
        if fence:
            info = fence["info"]
            name = info[1 : info.find("}")].lower() if info.startswith("{") else None
            code = name is None or name in CODE
            cut = _md_cut(body[: fence.start("fence")])
            self.fences.append((fence["fence"], name, code, cut))
            return code
        if self.literal is not None:
            inner = self.inner(body)
            lead = LEAD.match(inner)
            assert lead is not None  # it matches any line
            if not body.strip(" \t>") or _indent(lead[0]) > self.literal:
                return True
            self.literal = None
        return False

    def opens_literal(self, body: str) -> None:
        """Note a literal block of reST that starts below the line ``body``.

        It follows a code directive, or a paragraph that ends in ``::``,
        in reST.
        """
        inner = self.inner(body)
        lead = OPENER.match(inner)
        assert lead is not None  # it matches any line
        # After the marker of a list item: ``* .. note::`` is no paragraph.
        text = inner[lead.end() :].rstrip()
        paragraph = text.endswith("::") and not EXPLICIT.match(text)
        if self.rst() and (CODE_DIRECTIVE.match(body) or paragraph):
            self.literal = _indent(lead[0])

    def module(self, match: re.Match[str], number: int) -> str:
        """Return a module directive in its folder or namespace form.

        Its folder becomes the current one.
        """
        kind, name, rest = match["kind"].lower(), match["name"], match["rest"]
        if not name:
            self.note(number, f"check by hand (no folder named): {match[0].strip()}")
            return match[0]
        # A 0.x module name starts at the root.
        reference = walk_folder(self.root, name)
        if reference is None:
            self.note(number, f"check by hand (no such folder): {match[0].strip()}")
            return match[0]
        self.current = folder_parts(reference)
        class_folder = bool(self.current) and self.current[-1].startswith("@")
        namespace = namespace_of(reference)
        if reference == "./" or class_folder or kind == "currentmodule":
            new = "mat:currentfolder"
            if kind == "automodule":
                self.note(
                    number,
                    "check by hand (an automodule of a class folder or the root "
                    "documents nothing now; document its class or its files): "
                    + match[0].strip(),
                )
        elif namespace is not None:
            new = "mat:autonamespace" if kind == "automodule" else "mat:namespace"
            return _line(match, new, f"{namespace}{rest}")
        else:
            new = "mat:autofolder" if kind == "automodule" else "mat:folder"
        target = "." if reference == "./" else reference
        return _line(match, new, f"{target}{rest}")

    def directive(self, match: re.Match[str], number: int) -> str:
        """Return an auto directive, or ``exception``, in its 1.0 form.

        Its 0.x name becomes a path reference; a name not found is noted and
        kept.
        """
        kind, name, rest = match["kind"], match["name"], match["rest"]
        if kind.lower().endswith("exception"):
            kind = kind.lower().replace("exception", "class")
            self.note(number, f"{match['kind']} is now {kind}")
        if (
            not kind.lower().startswith("auto")
            or not name
            or "/" in name
            or name[0] == "."
        ):
            # A description written by hand, no name, or a path that 1.0 reads.
            return _line(match, f"{match['mat'] or ''}{kind}", f"{name}{rest}")
        reference = resolve(self.root, self.current, name)
        if reference is not None and not reference.endswith("/"):
            return _line(match, f"{match['mat'] or ''}{kind}", f"{reference}{rest}")
        if reference is None and "." in name:
            self.note(number, f"check by hand (not found below the root): {name}")
        elif reference is None:
            self.note(number, f"check by hand (kept as a MATLAB name): {name}")
        else:
            self.note(number, f"check by hand (a folder, not a file): {name}")
        return _line(match, f"{match['mat'] or ''}{kind}", f"{name}{rest}")

    def roles(self, body: str, number: int) -> str:
        """Return the line ``body`` with the 0.x targets of its roles rewritten."""
        body = ROLE.sub(lambda found: self.role(found, number, markdown=False), body)
        return MD_ROLE.sub(lambda found: self.role(found, number, markdown=True), body)

    def role(self, match: re.Match[str], number: int, *, markdown: bool) -> str:
        """Return the role of ``match`` rewritten; what it cannot do is noted."""
        prefix, kind, target = match["mat"] or "", match["kind"], match["target"]
        if not self.matlab(match):
            return match[0]
        if kind.lower() == "mod":
            title, name = _split_target(target)
            tilde = "~" if name.startswith("~") else ""
            reference = walk_folder(self.root, name.lstrip("~"))
            namespace = namespace_of(reference) if reference else None
            if namespace is not None:
                new = f"{title}{tilde}{namespace}{'>' if title else ''}"
                return _role("mat:", "namespace", new, markdown)
            parts = folder_parts(reference) if reference else []
            if parts and parts[-1].startswith("@"):
                # 1.0 describes a class folder by its class, not as a folder.
                found = _in_class(self.root.joinpath(*parts), parts, [])
                if found is None:
                    self.note(number, f"check by hand (a class folder): {match[0]}")
                    return match[0]
                new = f"{title}{tilde}{found}{'>' if title else ''}"
                return _role("mat:", "class", new, markdown)
            if reference is not None:
                new = f"{title}{reference}{'>' if title else ''}"
                return _role("mat:", "folder", new, markdown)
            self.note(number, f"check by hand (a module role): {match[0]}")
            return match[0]
        if kind.lower() == "exc":
            kind = "class"
            self.note(number, ":exc: is now :class:")
        new = self.target(target)
        return _role(prefix, kind, target if new is None else new, markdown)

    def target(self, text: str) -> str | None:
        """Return a role's text with its name as a path reference, or ``None``.

        The text may be ``~x`` or ``title <x>``. ``None`` when it stays as it is.
        """
        title, name = _split_target(text)
        tilde = "~" if name.startswith("~") else ""
        name = name.lstrip("~")
        if name.startswith(".") or "/" in name:
            return None
        reference = resolve(self.root, self.current, name)
        # A folder is no object of these roles: 1.0 reads the name as it is.
        if reference is None or reference == name or reference.endswith("/"):
            return None
        return f"{title}{tilde}{reference}{'>' if title else ''}"


def _continued(
    match: re.Match[str], after: list[str], cut: tuple[int, int, bool]
) -> tuple[str, str] | None:
    """Return the line of ``match`` with its argument from the line ``after`` it.

    ``after`` is the next line, or none. docutils reads an argument that
    starts on that line when it is indented below the directive and is no
    option; a tab goes to the next 8, as there. In an ``eval-rst`` fence
    both indents are measured past what ``cut`` takes off, and the next
    line needs the fence's block quotes. Returns the joined line and the
    next line's end, or ``None``.
    """
    quotes, indent, _ = cut
    outer, lead = _unfence(match["lead"], quotes, indent)
    body = after[0].rstrip("\r\n") if after else ""
    next_outer, rest = _unfence(body, quotes, indent)
    found = CONTINUED.match(rest)
    if (
        found is None
        or next_outer.count(">") != outer.count(">")
        or _indent(found["lead"]) <= _indent(lead)
        or found["lead"].count(">") != lead.count(">")
    ):
        return None
    return f"{match[0].rstrip()} {found['text']}", after[0][len(body) :]


def _domain(match: re.Match[str], after: list[str], cut: tuple[int, int, bool]) -> str:
    """Return the domain that the ``default-domain`` of ``match`` names, lowered.

    In reST it may stand on the line ``after`` it, as any argument, see
    ``_continued``. Empty when it names none.
    """
    if match["rst"] and not match["domain"]:
        joined = _continued(match, after, cut)
        if joined is not None:
            found = DEFAULT_DOMAIN.match(joined[0])
            assert found is not None  # the line it was, with its argument
            match = found
    return match["domain"].lower()


def _as_docutils(body: str, cut: tuple[int, int, bool] = (0, 0, False)) -> str:
    r"""Return the line ``body`` of reST with its tabs before ``::`` as spaces.

    As docutils reads them: it puts each tab to the next 8 columns, so
    ``.. note\t::`` is a directive and ``.. notes\t::`` none. A tab after
    the ``::`` stays. In an ``eval-rst`` fence of Markdown, docutils counts
    from the start of the fence's body, after what ``cut`` (its block quotes
    and indent) takes off.
    """
    outer, body = _unfence(body, *cut[:2])
    head, colons, tail = body.partition("::")
    return outer + (head.expandtabs(8) + colons + tail if colons else body)


def _unfence(body: str, quotes: int, indent: int) -> tuple[str, str]:
    """Return the line ``body`` of a fence cut where the fence's body starts.

    As markdown-it, MyST's parser, cuts it: the marks of ``quotes`` block
    quotes, each with a space after it, then up to ``indent`` spaces. A tab
    there ends the cut: markdown-it counts its columns in ways of its own,
    and ``_sure`` lists such a line.
    """
    start = end = _unquote(body, quotes)
    while end < len(body) and end - start < indent and body[end] == " ":
        end += 1
    return body[:end], body[end:]


def _unquote(body: str, quotes: int) -> int:
    """Return the index where the body of ``quotes`` block quotes starts on ``body``."""
    index = 0
    for _ in range(quotes):
        while index < len(body) and body[index] in " \t\0":
            index += 1
        if body[index : index + 1] != ">":
            break
        index += 1
        if body[index : index + 1] == " ":
            index += 1
    return index


def _md_cut(lead: str) -> tuple[int, int, bool]:
    """Return what Markdown takes off the lines of a fence that ``lead`` starts.

    ``lead`` is what comes before the fence: block quotes, list items and
    blanks. Returns the number of block quotes, the indent after them, and
    whether ``lead`` holds a tab.
    """
    # A list item's marker takes its columns, but is no space after a mark.
    blanks = re.sub(
        BULLET, lambda found: "\0" * len(found[0][:-1]) + found[0][-1], lead
    )
    quotes = blanks.count(">")
    return quotes, len(blanks) - _unquote(blanks, quotes), "\t" in lead


def _sure(body: str, cut: tuple[int, int, bool]) -> bool:
    """Return whether ``_unfence`` cuts the line ``body`` as markdown-it does.

    It does when nothing is cut, or no tab comes before the fence or the text
    of the line: markdown-it counts the columns of a tab in a block quote or
    a list item in ways of its own.
    """
    quotes, indent, tab = cut
    lead = LEAD.match(body)
    assert lead is not None  # it matches any line
    return not (quotes or indent) or not (tab or "\t" in lead[0])


def _forms(body: str) -> bool:
    """Return whether the line ``body`` holds a directive or a role of 0.x."""
    return bool(
        RST_DIRECTIVE.match(body)
        or MD_DIRECTIVE.match(body)
        or ROLE.search(body)
        or MD_ROLE.search(body)
    )


def _indent(lead: str) -> int:
    """Return the width of the indent ``lead``; a tab goes to the next 8."""
    return len(lead.expandtabs(8))


def _split_target(text: str) -> tuple[str, str]:
    """Return ``(title <, name)`` of a role's text; ``("", text)`` untitled."""
    match = re.fullmatch(r"(.*<)([^<>]+)>", text, flags=re.DOTALL)
    return (match[1], match[2]) if match else ("", text)


def _line(match: re.Match[str], directive: str, argument: str) -> str:
    """Return the line of ``match`` in its markup, with a new directive and argument."""
    lead = match["lead"]
    if "fence" in match.groupdict() and match["fence"]:
        return f"{lead}{match['fence']}{{{directive}}} {argument}".rstrip()
    return f"{lead}.. {directive}:: {argument}".rstrip()


def _role(prefix: str, kind: str, target: str, markdown: bool) -> str:
    """Return the role ``kind`` with ``target``, in MyST's form with ``markdown``."""
    if markdown:
        return f"{{{prefix}{kind}}}`{target}`"
    return f":{prefix}{kind}:`{target}`"


def pages(paths: Iterable[Path]) -> Iterator[Path]:
    """Yield each file of ``paths``, and the pages below each of its folders.

    A page is a ``.rst`` or ``.md`` file outside ``_build``; they come sorted.
    """
    for path in paths:
        if path.is_dir():
            yield from sorted(
                page
                for page in path.rglob("*")
                if page.suffix in {".rst", ".md"}
                and page.is_file()
                and "_build" not in page.relative_to(path).parts
            )
        else:
            yield path


def _say(text: str) -> None:
    """Print ``text``; escape what the encoding of stdout cannot hold."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    sys.stdout.write(text.encode(encoding, "backslashreplace").decode(encoding))


CANNOT = "check by hand (cannot be "


def _page(path: Path, root: Path, write: bool, summary: bool, notes: list[str]) -> bool:
    """Rewrite one page, or print its diff; return whether it changes.

    A page that cannot be read or written, or is not UTF-8, is noted and left
    as it is.
    """
    where = path.as_posix()
    try:
        raw = path.read_bytes()
    except OSError as error:
        notes.append(f"{where}: {CANNOT}read: {error.strerror or error})")
        return False
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    try:
        text = raw[len(bom) :].decode("utf-8")
    except UnicodeDecodeError:
        notes.append(f"{where}: check by hand (not UTF-8; left as it is)")
        return False
    page = Page(root, where)
    new = page.rewrite(text)
    notes.extend(page.notes)
    if new == text:
        return False
    if write:
        try:
            path.write_bytes(bom + new.encode("utf-8"))
        except OSError as error:
            notes.append(f"{where}: {CANNOT}written: {error.strerror or error})")
            return False
    elif not summary:
        # Without \r, so that a page with CRLF does not print double-spaced.
        old_lines = text.replace("\r\n", "\n").splitlines(keepends=True)
        new_lines = new.replace("\r\n", "\n").splitlines(keepends=True)
        _say("".join(difflib.unified_diff(old_lines, new_lines, where, where)))
    return True


def main(argv: Sequence[str] | None = None) -> int:
    """Rewrite the pages, or print the diff, then list what to check by hand."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    parser.add_argument(
        "--root", required=True, type=Path, help="the MATLAB project root"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--write", action="store_true", help="change the pages (default: print a diff)"
    )
    mode.add_argument(
        "--summary", action="store_true", help="no diff: only the pages and the notes"
    )
    parser.add_argument("paths", nargs="+", type=Path, metavar="PATH")
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        parser.error(f"--root {args.root.as_posix()} is no folder")
    missing = [path for path in args.paths if not path.exists()]
    if missing:
        parser.error(f"{missing[0].as_posix()} does not exist")
    root = args.root.resolve()
    notes: list[str] = []
    changed = [
        path.as_posix()
        for path in pages(args.paths)
        if _page(path, root, args.write, args.summary, notes)
    ]
    if args.summary:
        _say("".join(f"{where}\n" for where in changed))
    _say(f"\n{len(changed)} page(s) {'changed' if args.write else 'would change'}\n")
    counted = Counter(
        note.split(": ", 1)[1] for note in notes if ": check by" not in note
    )
    for text, count in sorted(counted.items()):
        _say(f"{count:6}  {text}\n")
    by_hand = [note for note in notes if ": check by" in note]
    if by_hand:
        _say("\nCheck by hand:\n" + "".join(f"{note}\n" for note in by_hand))
    return 1 if any(CANNOT in note for note in notes) else 0


if __name__ == "__main__":
    sys.exit(main())
