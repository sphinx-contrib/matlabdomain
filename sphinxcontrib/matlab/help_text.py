"""``help_text``: help text as reST lines.

It takes the help text a parser gave an object and returns the lines a
documenter writes, each with the line of the file it came from, so that a
problem docutils finds names the file and its line. On the way it removes
control characters and the shared indentation, and with ``matlab_auto_link``
it links names: those of a "See also" line, the members in the lists of a
class's help, and with ``"all"`` names anywhere. It also gives an object's
summary and finds section headings for the API check.

It is pure: no Sphinx, no docutils, no file access. Its warnings and the names
it looked up are returned as data.
"""

import difflib
import re
import unicodedata
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from sphinxcontrib.matlab.model import Object, ObjectType, ProjectWarning
from sphinxcontrib.matlab.naming import PathReference, is_path
from sphinxcontrib.matlab.resolution import (
    ANY_ROLE,
    Ambiguous,
    Context,
    Found,
    NameTable,
    resolve,
)

AUTO_LINK: tuple[str, ...] = ("basic", "all")
"""The values of ``matlab_auto_link`` other than `None`."""

# --- What render is given ---------------------------------------------------


@dataclass(frozen=True)
class Help:
    r"""A help text and the line of the file of its first line.

    Attributes
    ----------
    text : str
        The help text, its lines joined by ``\n``.
    line : int or None
        The line of the file, from 1, of the first line; `None` when the text
        is on no line of a file.
    """

    text: str
    line: int | None = None


@dataclass(frozen=True)
class Options:
    """The settings `render` follows.

    Attributes
    ----------
    auto_link : str or None
        ``matlab_auto_link``: `None` or one of `AUTO_LINK`.
    parentheses : bool
        Sphinx's ``add_function_parentheses``.
    link_ambiguous : bool
        ``matlab_link_shadowed_files_to_chooser_pages``.
    tab_width : int
        The columns of a tab, docutils' ``tab_width``.
    """

    auto_link: str | None = None
    parentheses: bool = True
    link_ambiguous: bool = False
    tab_width: int = 8


@dataclass(frozen=True, kw_only=True)
class HelpContext:
    """Whose help text it is, and where its names are looked up.

    Attributes
    ----------
    reference : PathReference
        The object whose help text it is; a name that finds it is not linked.
    lookup : Context
        The context every name is looked up with.
    member : callable or None
        Gives the parsed member with a member reference, or `None`. Without
        it no member is linked.
    path : Path or None
        The file the help text is in: the path of the warnings.
    """

    reference: PathReference
    lookup: Context
    member: Callable[[PathReference], Object | None] | None = None
    path: Path | None = None


@dataclass(frozen=True)
class Rendered:
    """The reST lines of a help text.

    Attributes
    ----------
    lines : tuple of str
        The lines.
    line_of : tuple of int or None
        For each line, the line of the file it came from.
    looked_up : tuple of str
        Every text given to `resolution.resolve`, once each, in the order of
        first use.
    warnings : tuple of ProjectWarning
        The ``mat.ambiguous`` warnings, one for each name.
    """

    lines: tuple[str, ...]
    line_of: tuple[int | None, ...]
    looked_up: tuple[str, ...] = ()
    warnings: tuple[ProjectWarning, ...] = ()


# --- Steps 1 and 2: lines and indentation -----------------------------------

# The characters of the Unicode category Cc, without the tab.
_CONTROL = re.compile("[\x00-\x08\x0a-\x1f\x7f-\x9f]")


def _clean(line: str) -> str:
    return _CONTROL.sub("", line)


def _prepared(help: Help, tab_width: int) -> tuple[list[str], list[int | None]]:
    """Return the lines without control characters and shared indentation."""
    raw = [_clean(line).expandtabs(tab_width) for line in help.text.split("\n")]
    kept = [index for index, line in enumerate(raw) if line.strip()]
    if not kept:
        return [], []
    margin = min(
        (len(line) - len(line.lstrip()) for line in raw[1:] if line.strip()),
        default=0,
    )
    lines = [raw[0].lstrip()] + [
        line[margin:] if line.strip() else "" for line in raw[1:]
    ]
    first, last = kept[0], kept[-1]
    numbers = [*range(first, last + 1), last]
    line_of = [None if help.line is None else help.line + index for index in numbers]
    return [*lines[first : last + 1], ""], line_of


# Explicit markup: a directive, a comment, a target, a footnote, a
# substitution. The content of a comment and of these directives is no reST.
_EXPLICIT = re.compile(r"[ \t]*\.\.(?:[ \t]|$)")
_DIRECTIVE = re.compile(r"[ \t]*\.\.[ \t]+(?:\|[^|]+\|[ \t]+)?(?P<name>[\w:.+-]+?)::")
_NOT_COMMENT = re.compile(r"[ \t]*\.\.[ \t]+[_\[|]")
# A substitution definition, whose text may go on over the lines after it.
_SUBSTITUTION = re.compile(r"[ \t]*\.\.[ \t]+\|(?! )")
_VERBATIM = frozenset({"code", "code-block", "sourcecode", "math", "raw", "csv-table"})
# docutils' field marker, which starts the options of a directive.
_FIELD_MARKER = re.compile(r"[ \t]*:(?![: ])(?:[^:\\]|\\.|:(?![ `]|$))*(?<! ):(?: +|$)")
# A character that starts each line of a quoted literal block.
_QUOTE = re.compile(r"[!-/:-@\[-`{-~]")
# The underline or overline of a section title, and the borders of tables.
_ADORNMENT = re.compile(r"[ \t]*([!-/:-@\[-`{-~])\1*[ \t]*$")
_GRID_TOP = re.compile(r"[ \t]*\+-[-+]*\+[ \t]*$")
_SIMPLE_TOP = re.compile(r"[ \t]*=+(?: +=+)+[ \t]*$")
_SIMPLE_BORDER = re.compile(r"[ \t]*=+[ =]*$")
# docutils takes a shorter underline than its title for one from this length.
_SHORTEST_UNDERLINE = 4
# A simple table has at most three borders: the top and two after it.
_BORDERS_AFTER_TOP = 2


def _hides_content(line: str) -> bool:
    """Whether the content of an explicit markup line is left as written."""
    directive = _DIRECTIVE.match(line)
    if directive is not None:
        return directive["name"] in _VERBATIM
    return _NOT_COMMENT.match(line) is None


def _explicit_start(lines: Sequence[str], index: int) -> tuple[str, int]:
    """Return the start of the explicit markup at ``index``, and its last line.

    It is the line, but the text of a substitution definition, and the
    directive after it, may go on over the lines after it that are indented
    more: those are joined to it, as docutils joins them, up to the line that
    names the directive. Where none does, it is the line alone.
    """
    line = lines[index]
    if _SUBSTITUTION.match(line) is None:
        return line, index
    indent = len(line) - len(line.lstrip())
    start, last = line.rstrip(), index
    while _DIRECTIVE.match(start) is None:
        last += 1
        following = lines[last] if last < len(lines) else ""
        if not following.strip() or len(following) - len(following.lstrip()) <= indent:
            return line, index
        start += " " + following.strip()
    return start, last


def _verbatim_lines(lines: Sequence[str]) -> list[bool]:
    """Return, for each line, whether it is left as written.

    These are the lines of a block whose text is no reST or whose layout a
    longer text would break: a literal block, the content of a comment or of
    a directive of `_VERBATIM`, the options of a directive, a section title
    and a table.
    """
    verbatim = [False] * len(lines)
    _hide_blocks(lines, verbatim)
    _hide_titles_and_tables(lines, verbatim)
    return verbatim


def _hide_blocks(lines: Sequence[str], verbatim: list[bool]) -> None:
    """Mark the literal blocks, the hidden content and the options of directives.

    A literal block is the lines after a line that ends in ``::``, which is no
    explicit markup, and a blank line: the lines indented more than it, or
    the lines at its indentation that start with the same punctuation
    character (a quoted literal block). The content of a comment or of a
    directive of `_VERBATIM` is the lines after it indented more than it.
    Blank lines between them belong to them. The options of any other
    directive are its lines before the first blank line, from the first that
    starts with a field marker. The lines that the start of a substitution
    definition goes on over (`_explicit_start`) are marked too.
    """
    opener: int | None = None  # the indentation of the line that opens
    needs_blank = blank = inside = False
    quote = ""  # the character of a quoted literal block
    quote_indent = 0
    options: int | None = None  # the indentation of a directive
    in_options = False
    joined = -1  # the last line joined to the start of explicit markup
    for index, line in enumerate(lines):
        if index <= joined:
            continue
        if not line.strip():
            blank = opener is not None
            quote, options = "", None
            continue
        indent = len(line) - len(line.lstrip())
        if quote and indent == quote_indent and line[indent] == quote:
            verbatim[index] = True
            continue
        quote = ""
        if (
            opener is not None
            and (inside or blank or not needs_blank)
            and indent > opener
        ):
            verbatim[index] = inside = True
            continue
        if options is not None and indent > options:
            in_options = in_options or _FIELD_MARKER.match(line) is not None
            verbatim[index] = in_options
            continue
        if (
            opener is not None
            and needs_blank
            and blank
            and not inside
            and indent == opener
            and _QUOTE.match(line[indent])
        ):
            quote, quote_indent = line[indent], indent
            verbatim[index] = True
            opener, blank = None, False
            continue
        opener, inside, blank, options = None, False, False, None
        if _EXPLICIT.match(line):
            start, joined = _explicit_start(lines, index)
            verbatim[index + 1 : joined + 1] = [True] * (joined - index)
            if _hides_content(start):
                opener, needs_blank = indent, False
            elif _DIRECTIVE.match(start):
                options, in_options = indent, False
        elif line.rstrip().endswith("::"):
            opener, needs_blank = indent, True


def _hide_titles_and_tables(lines: Sequence[str], verbatim: list[bool]) -> None:
    """Mark the section titles and the tables, whose layout is in their text.

    A title is a line followed by an underline that docutils takes for one:
    one punctuation character, written at least four times or as many times
    as the title is long, so once under a title of one character. A grid
    table runs from its top border to the next blank line; a simple table
    from its top border to the border that ends it.
    """
    index = 0
    while index < len(lines):
        line = lines[index]
        if verbatim[index]:
            index += 1
        elif _GRID_TOP.match(line):
            while index < len(lines) and lines[index].strip():
                verbatim[index] = True
                index += 1
        elif _SIMPLE_TOP.match(line):
            end = _simple_table_end(lines, index)
            verbatim[index : end + 1] = [True] * (end + 1 - index)
            index = end + 1
        else:
            after = lines[index + 1] if index + 1 < len(lines) else ""
            title = line.strip()
            if title and _ADORNMENT.match(after):
                length = len(after.strip())
                verbatim[index] = length >= _SHORTEST_UNDERLINE or length >= len(title)
            index += 1


def _simple_table_end(lines: Sequence[str], top: int) -> int:
    """Return the last line of a simple table, as docutils finds it."""
    found = 0
    for index in range(top + 1, len(lines)):
        if _SIMPLE_BORDER.match(lines[index]):
            found += 1
            if (
                found == _BORDERS_AFTER_TOP
                or index + 1 == len(lines)
                or not lines[index + 1].strip()
            ):
                return index
    return len(lines) - 1


# --- Pieces of a line -------------------------------------------------------


class _Kind(Enum):
    TEXT = "text"  # searched by step 5
    MARKUP = "markup"  # written in the help text; left alone
    MADE = "made"  # written here: a link or a literal


@dataclass(frozen=True)
class _Piece:
    text: str
    kind: _Kind


# Markup in the help text that is left as written. Inline markup may go on
# over the lines of a paragraph: a literal, interpreted text or a role, a
# hyperlink reference, emphasis, a substitution reference.
_INLINE = re.compile(
    r"``(?:[^`\n]|`(?!`)|\n(?![ \t]*\n))+?``"
    r"|(?::[\w.+:-]+:)?`(?:[^`\n]|\n(?![ \t]*\n))+`(?::[\w.+:-]+:)?_{0,2}"
    # Strong emphasis, emphasis and a substitution reference, which hold no
    # other inline markup, so no link either.
    r"|(?<![\w*\\])\*\*(?=\S)(?:[^\n]|\n(?![ \t]*\n))+?(?<![\s\\])\*\*(?![\w*])"
    r"|(?<![\w*\\])\*(?=[^\s*])(?:[^\n]|\n(?![ \t]*\n))+?(?<![\s\\*])\*(?![\w*])"
    r"|(?<![\w|\\])\|(?=[^\s|])(?:[^|\n]|\n(?![ \t]*\n))+?(?<![\s\\])\|_{0,2}(?![\w|])"
)
# Markup of one line: an explicit markup line, a field name, an option, a URL.
_LINE_MARKUP = re.compile(
    r"^[ \t]*\.\.(?:[ \t].*)?$"
    r"|^[ \t]*:(?![\w.+-]+:`)[^:\n`]+:(?=[ \t]|$)"
    r"|^[ \t]*--?\w[\w-]*"
    r"|[A-Za-z][\w+.-]*://\S+|mailto:\S+",
    re.MULTILINE,
)

# An escaped backslash, which docutils reads as a backslash that escapes
# nothing: it ends inline markup, as any character but a space does, and
# starts none. In the text searched for markup it is two letters, which do
# the same, so the backslash before it escapes no end of markup.
_ESCAPED_BACKSLASH = re.compile(r"\\\\")
_IN_PLACE_OF_ESCAPED_BACKSLASH = "aa"

_Ranges = list[tuple[int, int]]


def _markup(lines: Sequence[str], verbatim: Sequence[bool]) -> list[_Ranges]:
    """Return, for each line, the parts of it that are markup of the help text."""
    shown = ["" if verbatim[i] else line for i, line in enumerate(lines)]
    text = _ESCAPED_BACKSLASH.sub(_IN_PLACE_OF_ESCAPED_BACKSLASH, "\n".join(shown))
    spans = [
        match.span()
        for pattern in (_INLINE, _LINE_MARKUP)
        for match in pattern.finditer(text)
    ]
    ranges: list[_Ranges] = []
    start = 0
    for line in shown:
        end = start + len(line)
        ranges.append(
            [
                (max(first, start) - start, min(last, end) - start)
                for first, last in spans
                if first < end and last > start
            ]
        )
        start = end + 1
    return ranges


def _split(text: str, ranges: _Ranges) -> list[_Piece]:
    """Return a line as text and the markup of the help text in it."""
    pieces: list[_Piece] = []
    end = 0
    for start, stop in sorted(ranges):
        if stop <= end:
            continue
        start = max(start, end)
        pieces.append(_Piece(text[end:start], _Kind.TEXT))
        pieces.append(_Piece(text[start:stop], _Kind.MARKUP))
        end = stop
    pieces.append(_Piece(text[end:], _Kind.TEXT))
    return [piece for piece in pieces if piece.text]


# docutils: inline markup starts after white space, one of these or a
# character of these Unicode categories, and ends before white space or one
# of the others. Elsewhere "\ " separates it.
_MARKUP_BEFORE = frozenset("-:/'\"<([{")
_MARKUP_AFTER = frozenset("-.,:;!?\\/'\")]}>")
_CATEGORIES_BEFORE = frozenset({"Ps", "Pi", "Pf", "Pd", "Po"})
_CATEGORIES_AFTER = frozenset({"Pe", "Pi", "Pf", "Pd", "Po"})


def _may_touch(
    character: str, allowed: frozenset[str], categories: frozenset[str]
) -> bool:
    r"""Whether inline markup may stand beside ``character`` without ``\\ ``."""
    return (
        not character
        or character.isspace()
        or character in allowed
        or unicodedata.category(character) in categories
    )


def _joined(pieces: Sequence[_Piece]) -> str:
    r"""Return the line, with ``\\ `` where a made piece touches other text."""
    text = ""
    for index, piece in enumerate(pieces):
        if piece.kind is _Kind.MADE:
            if not _may_touch(text[-1:], _MARKUP_BEFORE, _CATEGORIES_BEFORE):
                text += "\\ "
            text += piece.text
            after = pieces[index + 1].text[:1] if index + 1 < len(pieces) else ""
            if not _may_touch(after, _MARKUP_AFTER, _CATEGORIES_AFTER):
                text += "\\ "
        else:
            text += piece.text
    return text


# --- What a name links to ---------------------------------------------------


def _escaped(text: str, characters: str) -> str:
    for character in ("\\", *characters):
        text = text.replace(character, f"\\{character}")
    return text


def link_role(role: str, text: str, target: str) -> str:
    """Return a role with an explicit text that reads back as written.

    Parameters
    ----------
    role : str
        The name of a ``mat`` role, without ``mat:``.
    text : str
        The text it shows.
    target : str
        What it links to: a path reference or a MATLAB name.

    Returns
    -------
    str
        The reST, with what reST would read otherwise escaped.
    """
    return f":mat:{role}:`{_escaped(text, '`<')} <{_escaped(target, '`')}>`"


def _readings(text: str) -> tuple[str, ...]:
    """Return what a page would write for a name of a help text, in order.

    A help text is no page: like MATLAB's ``help``, it names a file or folder
    without a leading ``/``, from the project root or the current folder, and
    a folder also without its final ``/``.
    """
    if is_path(text):
        return (text,)
    return (f"/{text}", f"./{text}", text, f"/{text}/", f"./{text}/")


@dataclass(frozen=True)
class _Target:
    """An object a name found."""

    reference: PathReference
    object_type: ObjectType


class _Linker:
    """Steps 3 to 5 of one call of `render`."""

    def __init__(
        self,
        options: Options,
        names: NameTable,
        context: HelpContext,
        markup: Sequence[_Ranges],
    ) -> None:
        self.options = options
        self.names = names
        self.context = context
        self.markup = markup
        self.looked_up: dict[str, None] = {}
        self.ambiguous: dict[str, tuple[int, Ambiguous]] = {}
        self._resolved: dict[str, Found | Ambiguous | None] = {}

    # The three parts of "what a name links to".

    def _resolve(self, text: str) -> Found | Ambiguous | None:
        if text not in self._resolved:
            self.looked_up.setdefault(text)
            self._resolved[text] = None
            for written in _readings(text):
                found = resolve(self.names, written, self.context.lookup)
                if isinstance(found, Found | Ambiguous):
                    self._resolved[text] = found
                    break
        return self._resolved[text]

    def _object(self, text: str) -> _Target | None:
        """Part 1: an object of a row."""
        found = self._resolve(text)
        if isinstance(found, Found) and found.member is None:
            object_type = found.entry.object_type
            if object_type is not None:
                return _Target(found.reference, object_type)
        return None

    def _member(self, reference: PathReference) -> _Target | None:
        member = self.context.member
        if member is None:
            return None
        parsed = member(reference)
        if parsed is None or parsed.object_type is None:
            return None
        return _Target(reference, parsed.object_type)

    def _own_member(self, key: str) -> _Target | None:
        """Part 2: a member of the current class."""
        current_class = self.context.lookup.current_class
        if current_class is None:
            return None
        row = self.names.by_reference(current_class)
        if row is None or not row.member_separator:
            return None
        return self._member(current_class.with_member(key, row.member_separator))

    def _other_member(self, text: str) -> _Target | None:
        """Part 3: a member of another class."""
        found = self._resolve(text)
        if isinstance(found, Found) and found.member is not None:
            return self._member(found.reference)
        return None

    def _parentheses(self, target: _Target) -> bool:
        return target.object_type.parentheses and self.options.parentheses

    def _link(self, target: _Target, name: str) -> str | None:
        """Return the role for an object, or `None` for the object itself."""
        if target.reference == self.context.reference:
            return None
        text = f"{name}()" if self._parentheses(target) else name
        return link_role(target.object_type.role, text, str(target.reference))

    def _ambiguous(self, text: str, index: int) -> str | None:
        """Note an ambiguous name; return its link to the chooser page or `None`."""
        found = self._resolved.get(text)
        if not isinstance(found, Ambiguous):
            return None
        if self.options.link_ambiguous:
            return link_role(ANY_ROLE, text, text)
        first = self.ambiguous.get(text, (index, found))[0]
        self.ambiguous[text] = (min(first, index), found)
        return None

    # Step 3: "See also".

    def see_also(self, lines: list[list[_Piece]], plain: Sequence[str]) -> None:
        going = False
        for index, line in enumerate(plain):
            if not lines[index]:  # a literal block
                going = False
                continue
            match = _SEE_ALSO.match(line)
            start = len(line) - len(line.lstrip())
            if match is not None and not self._in_markup(index, start, start + 1):
                going = True
                lines[index] = [
                    _Piece(match[1], _Kind.TEXT),
                    *self._entries(match[2], index, match.start(2)),
                ]
            elif going and _WORD.search(line) and not _BLOCK_START.match(line):
                lines[index] = self._entries(line, index, 0)
            else:
                going = False

    def _in_markup(self, index: int, start: int, end: int) -> bool:
        """Whether markup of the help text covers part of a span of a line."""
        return any(first < end and last > start for first, last in self.markup[index])

    def _entries(self, text: str, index: int, offset: int) -> list[_Piece]:
        """Return the pieces of ``text``, which stands at ``offset`` in its line."""
        body = _BODY.search(text)
        if body is None:
            return [_Piece(text, _Kind.TEXT)]
        pieces = [_Piece(text[: body.start()], _Kind.TEXT)]
        at = offset + body.start()
        for part in _entry_parts(body[0]):
            entry = part.strip()
            if not entry or entry == ",":
                pieces.append(_Piece(part, _Kind.TEXT))
            else:
                lead = part[: len(part) - len(part.lstrip())]
                start = at + len(lead)
                markup = self._in_markup(index, start, start + len(entry))
                pieces.append(_Piece(lead, _Kind.TEXT))
                pieces.append(self._entry(entry, index, markup=markup))
                pieces.append(_Piece(part[len(lead) + len(entry) :], _Kind.TEXT))
            at += len(part)
        pieces.append(_Piece(text[body.end() :], _Kind.TEXT))
        return [piece for piece in pieces if piece.text]

    def _entry(self, entry: str, index: int, *, markup: bool) -> _Piece:
        if markup or "`" in entry or _URL.search(entry):
            return _Piece(entry, _Kind.MARKUP)
        name = entry.removesuffix("()")
        target = (
            self._object(name) or self._own_member(name) or self._other_member(name)
        )
        link = None
        if target is not None:
            link = self._link(target, name)
        else:
            link = self._ambiguous(name, index)
        return _Piece(link or f"``{entry}``", _Kind.MADE)

    # Step 4: the member lists of a class.

    def member_lists(self, lines: list[list[_Piece]], plain: Sequence[str]) -> None:
        going = False
        for index, line in enumerate(plain):
            if not line.strip() or not lines[index]:
                going = False
            elif line.rstrip().lower().endswith(_LIST_HEADINGS):
                going = True
            elif going and (item := _LIST_ITEM.match(line)):
                word = item["word"]
                target = self._own_member(word)
                link = None if target is None else self._link(target, word)
                end = item.end()
                rest = [(a - end, b - end) for a, b in self.markup[index] if b > end]
                lines[index] = [
                    _Piece(f"{item['indent']}* ", _Kind.TEXT),
                    _Piece(link, _Kind.MADE) if link else _Piece(word, _Kind.TEXT),
                    *_split(line[end:], rest),
                ]

    # Step 5: names anywhere.

    def anywhere(self, lines: list[list[_Piece]]) -> None:
        for index, pieces in enumerate(lines):
            if pieces:
                lines[index] = list(self._linked_line(pieces, index))

    def _linked_line(self, pieces: Sequence[_Piece], index: int) -> Iterator[_Piece]:
        line = "".join(piece.text for piece in pieces)
        start = 0
        for piece in pieces:
            end = start + len(piece.text)
            if piece.kind is _Kind.TEXT:
                yield from self._linked_text(line, start, end, index)
            else:
                yield piece
            start = end

    def _linked_text(
        self, line: str, start: int, end: int, index: int
    ) -> Iterator[_Piece]:
        done = start
        for match in _RUN.finditer(line, start, end):
            if not _stands_alone(line, match.start(), match.end()):
                continue
            called = line.startswith("()", match.end())
            link, takes_call = self._run_link(match[0], called, index)
            if link is None:
                continue
            yield _Piece(line[done : match.start()], _Kind.TEXT)
            yield _Piece(link, _Kind.MADE)
            done = match.end() + (2 if called and takes_call else 0)
        yield _Piece(line[done:end], _Kind.TEXT)

    def _run_link(self, run: str, called: bool, index: int) -> tuple[str | None, bool]:
        """Return the link of a run, and whether its text ends in ``()``."""
        named = bool(self.names.named(run)) or (
            "." in run and bool(self.names.named(run.rpartition(".")[0]))
        )
        target = self._object(run) if named else None
        if target is None and called:
            own = self._own_member(run)
            if own is not None and own.object_type.parentheses:
                target = own
        if target is None and named:
            target = self._other_member(run)
        if target is not None:
            return self._link(target, run), self._parentheses(target)
        return (self._ambiguous(run, index) if named else None), False


_SEE_ALSO = re.compile(r"(\s*see also\b:?)(.*)", re.IGNORECASE)
_WORD = re.compile(r"\w")
# The entries of a "See also" line: from the first character that is not
# white space to the last word character, ``)``, ``"`` or backquote.
_BODY = re.compile(r"\S(?:.*[\w)\"`])?")
_URL = re.compile(r"[A-Za-z][\w+.-]*://\S+|mailto:\S+")
# A line that starts explicit markup, a field or an option ends "See also".
_BLOCK_START = re.compile(
    r"[ \t]*(?:\.\.(?:[ \t]|$)|:(?![\w.+-]+:`)[^:`\n]+:(?:[ \t]|$)|--?\w)"
)
_LIST_HEADINGS = (" properties:", " methods:")
_LIST_ITEM = re.compile(r"(?P<indent>\s*)(?:\*\s+)?(?P<word>\w+)(?= +-)")
_RUN = re.compile(r"\w+(?:\.\w+)*")
_NOT_BEFORE = frozenset("`.+<@*/|\N{NO-BREAK SPACE}")
_NOT_AFTER = frozenset("`*/|\N{NO-BREAK SPACE}")
_LIST_AFTER = re.compile(r" (?:properties|methods):", re.IGNORECASE)


def _entry_parts(body: str) -> list[str]:
    """Return the entries of a "See also" line and the commas between them.

    A comma between backquotes is part of its entry.
    """
    parts: list[str] = []
    start = 0
    quoted = False
    for index, character in enumerate(body):
        if character == "`":
            quoted = not quoted
        elif character == "," and not quoted:
            parts += [body[start:index], ","]
            start = index + 1
    return [*parts, body[start:]]


def _stands_alone(line: str, start: int, end: int) -> bool:
    """Whether a run is a whole name that may be linked where it stands."""
    if start and line[start - 1] in _NOT_BEFORE:
        return False
    if end < len(line) and line[end] in _NOT_AFTER:
        return False
    return _LIST_AFTER.match(line, end) is None


# --- render -----------------------------------------------------------------


def render(
    help: Help, options: Options, names: NameTable, context: HelpContext
) -> Rendered:
    """Return the reST lines of a help text, with the file line of each.

    Parameters
    ----------
    help : Help
        The help text and the file line of its first line.
    options : Options
        The settings.
    names : NameTable
        The name table of the project.
    context : HelpContext
        Whose help text it is, and where names are looked up.

    Returns
    -------
    Rendered
        The lines, their file lines, the texts looked up and the warnings.
    """
    lines, line_of = _prepared(help, options.tab_width)
    if options.auto_link is None or not lines:
        return Rendered(tuple(lines), tuple(line_of))
    literal = _verbatim_lines(lines)
    markup = _markup(lines, literal)
    pieces: list[list[_Piece]] = [
        [] if literal[i] else _split(line, markup[i]) for i, line in enumerate(lines)
    ]
    linker = _Linker(options, names, context, markup)
    linker.see_also(pieces, lines)
    lookup = context.lookup
    if lookup.current_class is not None and context.reference == lookup.current_class:
        linker.member_lists(pieces, lines)
    if options.auto_link == "all":
        linker.anywhere(pieces)
    out = tuple(
        line if literal[i] else _joined(pieces[i]) for i, line in enumerate(lines)
    )
    warnings = tuple(
        ProjectWarning(
            "ambiguous",
            f"{name!r} in the docstring of {context.reference} matches several "
            f"objects: {', '.join(str(f.reference) for f in found.candidates)}; "
            "use a path reference",
            context.path,
            line_of[index],
        )
        for name, (index, found) in linker.ambiguous.items()
    )
    return Rendered(out, tuple(line_of), tuple(linker.looked_up), warnings)


# --- follow -----------------------------------------------------------------


def _words(line: str) -> str:
    return " ".join(line.split())


def _likeness(a: str, b: str) -> float:
    return difflib.SequenceMatcher(
        None, re.findall(r"\w+", a), re.findall(r"\w+", b), autojunk=False
    ).ratio()


def follow(
    before: Sequence[str], line_of: Sequence[int | None], after: Sequence[str]
) -> tuple[int | None, ...]:
    """Return the file line of each line of ``after``.

    Parameters
    ----------
    before : sequence of str
        The lines before another extension rewrote them.
    line_of : sequence of int or None
        The file line of each line of ``before``.
    after : sequence of str
        The lines after the rewrite.

    Returns
    -------
    tuple of int or None
        One number for each line of ``after``. A kept line keeps its number.
        A line of a rewritten block takes that of the old line most like it,
        never an earlier one than the line before it took; a line like none
        keeps the number of the old line at its place when the block keeps
        its length, and otherwise, like an added line, takes the number of the
        line before.
    """
    old = [_words(line) for line in before]
    new = [_words(line) for line in after]
    found: list[int | None] = []
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            found += line_of[i1:i2]
            continue
        if tag == "delete":
            continue
        floor = i1
        for offset, line in enumerate(new[j1:j2]):
            scores = [_likeness(old[i], line) for i in range(floor, i2)]
            best = max(scores, default=0.0)
            if best > 0:
                floor += scores.index(best)
                found.append(line_of[floor])
            elif i2 - i1 == j2 - j1 and i1 + offset >= floor:
                floor = i1 + offset
                found.append(line_of[floor])
            elif found:
                found.append(found[-1])
            else:
                found.append(_first(line_of, i1))
    return tuple(found)


def _first(line_of: Sequence[int | None], index: int) -> int | None:
    """Return the number of the old line at ``index``, or of the last one."""
    if index < len(line_of):
        return line_of[index]
    return line_of[-1] if line_of else None


# --- For listings and the API check -----------------------------------------


def summary(text: str) -> str:
    """Return the summary of an object: the first line of its help text.

    Parameters
    ----------
    text : str
        The help text.

    Returns
    -------
    str
        The first line without control characters and without white space at
        either end; ``""`` when it is blank.
    """
    return _clean(text.split("\n", 1)[0]).strip()


_UNDERLINE = re.compile(r"[ \t]*[-=~]{3,}[ \t]*$")
_QUALIFIER = r"(?:[ \t]*\([^)\n]*\)|[ \t]+[\w' /-]{1,40}?)[ \t]*::?[ \t]*$"


def has_section(text: str, labels: Sequence[str], names: Collection[str] = ()) -> bool:
    """Return whether a help text has a line that starts a section.

    Parameters
    ----------
    text : str
        The help text.
    labels : sequence of str
        The labels of the section, as regular expressions.
    names : collection of str
        The lower-case names of the object's arguments.

    Returns
    -------
    bool
        A line is a label, in any case, and a colon, with at most a short
        qualifier between them, or a label alone on its line. A label in lower
        case alone after a line of text is a word of that text unless the
        next line underlines it; a label that is one of ``names``, with text
        after its colon, is an entry of a list.
    """
    if not labels:
        return False
    alternatives = "|".join(label.replace(" ", r"\s+") for label in labels)
    start = rf"[ \t]*(?P<label>{alternatives})"
    colon = re.compile(rf"{start}(?:[ \t]*::?.*$|{_QUALIFIER})", re.IGNORECASE)
    alone = re.compile(rf"{start}[ \t]*$", re.IGNORECASE)
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if match := colon.match(line):
            label = " ".join(match["label"].lower().split())
            entry = line[match.end("label") :].partition(":")[2].strip(": \t")
            if not (entry and label in names):
                return True
        elif match := alone.match(line):
            after = lines[index + 1] if index + 1 < len(lines) else ""
            prose = index and lines[index - 1].strip() and match["label"].islower()
            if not prose or _UNDERLINE.match(after):
                return True
    return False
