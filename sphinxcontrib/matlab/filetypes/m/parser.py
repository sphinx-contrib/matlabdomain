"""``filetypes.m.parser``: MATLAB text in, a model object and warnings out.

It reads the text of one ``.m`` file with tree-sitter and returns what the
file defines: a function, a class with its members, or a script, each with
its help text and its lines, what the code reads as, whether it has a syntax
error and where, and the warnings that only the code can give. It is the only
module that imports tree-sitter, and no tree-sitter object leaves it. It reads
no file and gives no classification.
"""

import re
from bisect import bisect_right
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from typing import Any

import tree_sitter_matlab
from tree_sitter import Language, Node, Parser, Query, QueryCursor

from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    EVENT,
    FUNCTION,
    METHOD,
    SCRIPT,
    STATIC_METHOD,
    Argument,
    Attributes,
    AttributeValue,
    ClassObject,
    EnumerationMember,
    Event,
    FunctionObject,
    Method,
    MethodDeclaration,
    Object,
    ObjectType,
    ProjectWarning,
    Property,
    ScriptObject,
    Signature,
)
from sphinxcontrib.matlab.naming import PathReference, is_member_key

# --- The result -------------------------------------------------------------


@dataclass(frozen=True)
class Parsed:
    """What `parse` reads from the text of one ``.m`` file.

    Attributes
    ----------
    object : FunctionObject or ClassObject or ScriptObject
        The object, of the object type `parse` was given, whatever the code
        is.
    syntax_error : bool
        Whether the tree holds an error node or a missing node.
    error_line : int or None
        The line, from 1, where the first break starts; `None` when there is
        none or its place is not known.
    warnings : tuple of ProjectWarning
        The warnings that only the code can give.
    """

    object: FunctionObject | ClassObject | ScriptObject
    syntax_error: bool = False
    error_line: int | None = None
    warnings: tuple[ProjectWarning, ...] = ()


# --- The grammar and the queries --------------------------------------------

_CUT_QUERY = "[(comment) (line_continuation)] @cut"
"""The parts of a default value that are not its source text."""


@dataclass(frozen=True)
class _Grammar:
    """The grammar and the compiled queries, made once in a process."""

    language: Language
    cut: Query


@cache
def _grammar() -> _Grammar:
    """Return the grammar and the queries, made on the first call."""
    language = Language(tree_sitter_matlab.language())
    return _Grammar(language, Query(language, _CUT_QUERY))


# --- Comment lines and blocks -----------------------------------------------

_LINE_ENDS_IN_CODE = str.maketrans("\f\v", "\n\n")
"""A form feed and a vertical tab end a line of code in MATLAB, as LF does.

They do not count as a line: MATLAB numbers the lines by LF alone, and so does
every line that `parse` returns. The grammar takes them for blanks.
"""

_BLOCK_MARK = re.compile(r"^(?P<alone>[ \t]*%[{}][ \t]*)$|%[{}]", flags=re.MULTILINE)
"""A ``%{`` or ``%}``; ``alone`` is set when it is on a line by itself.

Only such a mark opens or closes a block comment in MATLAB, where only spaces
and tabs are blanks. The grammar also takes a mark that follows another ``%``
inside a block comment (``% %}``), and other white space around a mark, which
differs between systems.
"""

_MARK = re.compile(r"^[ \t]*%%? ?")
"""What a line of help text loses: leading blanks, ``%%`` or ``%``, a space."""

_BLANK = " \t\f\v\n"
"""ASCII white space and the line break: help text of only these is none."""


@dataclass(frozen=True)
class _Line:
    """One line of a comment.

    Attributes
    ----------
    row : int
        The line of the text, from 0.
    text : str
        The line, from its ``%`` or, inside a block comment, as written.
    after_code : bool
        The comment follows code on its line.
    opens : bool
        It is the ``%{`` line of a block comment, so it starts a block.
    closes : bool
        It is the ``%}`` line of a block comment, so it ends a block.
    """

    row: int
    text: str
    after_code: bool = False
    opens: bool = False
    closes: bool = False


def _blocks(lines: list[_Line]) -> list[list[_Line]]:
    """Group comment lines, in text order, into comment blocks.

    A block is a run of comment lines on consecutive lines. A comment after
    code starts a block, and a ``%{ ... %}`` block comment is a block of its
    own.
    """
    blocks: list[list[_Line]] = []
    for line in lines:
        if (
            blocks
            and not (line.after_code or line.opens or blocks[-1][-1].closes)
            and line.row == blocks[-1][-1].row + 1
        ):
            blocks[-1].append(line)
        else:
            blocks.append([line])
    return blocks


def _help(lines: list[_Line], *, percent_only: bool) -> tuple[str, int | None]:
    """Return the help text of comment lines and the line of its first line.

    With ``percent_only`` the lines stop at the first one that does not start
    with ``%``; otherwise all lines are kept.
    """
    kept = []
    for line in lines:
        if percent_only and not line.text.lstrip(" \t").startswith("%"):
            break
        kept.append(_MARK.sub("", line.text, count=1))
    text = "\n".join(kept)
    if not text.strip(_BLANK):
        return "", None
    return text, lines[0].row + 1


def _without_code_line(block: list[_Line]) -> list[_Line]:
    """Return a block without its first line when that line follows code."""
    return block[1:] if block[0].after_code else block


# --- Attributes -------------------------------------------------------------

_LOGICAL = frozenset(
    {
        "AbortSet",
        "Abstract",
        "ClassSetupParameter",
        "Constant",
        "ConstructOnLoad",
        "Dependent",
        "DiscreteState",
        "GetObservable",
        "HandleCompatible",
        "Hidden",
        "MethodSetupParameter",
        "NonCopyable",
        "Nontunable",
        "PartialMatchPriority",
        "Sealed",
        "SetObservable",
        "Static",
        "Transient",
        "Input",
        "Output",
        "Repeating",
    }
)
"""The attributes whose name alone means true."""

_DECIMAL = re.compile(r"(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")

_SKIPPED = frozenset({"comment", "line_continuation"})
"""Named nodes that are neither code nor a value."""

_SEPARATORS = frozenset({"\n", ";", ","})
"""The nodes between two statements."""

_SIZE_WORDS = {"scalar": ("1", "1"), "vector": (":", "1"), "matrix": (":", ":")}
"""The old size words after a property's class."""

_DEFINITIONS = {"class_definition": CLASS, "function_definition": FUNCTION}

_TYPES = (FUNCTION, CLASS, SCRIPT)

# The start of a broken declaration: the keyword, and the start of what it
# declares, which ``function = 1;`` and ``classdef(1) = 3;`` do not have.
_GAP = r"(?:[ \t\f\v]|\.\.\.[^\n]*\n)*"
_KEYWORD = re.compile(r"(function|classdef)\b")
_DECLARES = {
    "function": (FUNCTION, re.compile(rf"function{_GAP}[\[A-Za-z]")),
    "classdef": (
        CLASS,
        re.compile(rf"classdef{_GAP}(?:\([^()]*\){_GAP})?[A-Za-z]"),
    ),
}

_HELP_ONLY: dict[str, type[FunctionObject | ClassObject | ScriptObject]] = {
    FUNCTION.name: FunctionObject,
    CLASS.name: ClassObject,
    SCRIPT.name: ScriptObject,
}
"""The object class of each object type that `parse` reads."""


def _children(node: Node) -> list[Node]:
    """Return the children of a node, each error node replaced by its children.

    So a part that parsed is read wherever it stands.
    """
    children = []
    stack = list(reversed(node.children))
    while stack:
        child = stack.pop()
        if child.is_error:
            stack.extend(reversed(child.children))
        else:
            children.append(child)
    return children


def _named(node: Node) -> list[Node]:
    """Return the named children of a node that are neither comments nor ``...``."""
    return [child for child in node.named_children if child.type not in _SKIPPED]


# --- The reader -------------------------------------------------------------


@dataclass(frozen=True)
class _Declared:
    """What a property or an argument declares besides its name."""

    size: tuple[str, ...] = ()
    type: str = ""
    validators: tuple[str, ...] = ()
    default: str = ""


@dataclass(frozen=True)
class _Function:
    """What is read from a function or a method."""

    name: str
    name_line: int | None
    line: int | None
    signature: Signature
    help_text: str
    help_line: int | None


class _Header:
    """The parts of a function's declaration line, read child by child."""

    def __init__(self) -> None:
        self.keyword: Node | None = None
        self.prefix = ""
        self.name: Node | None = None
        self.output: Node | None = None
        self.inputs: Node | None = None

    def take(self, child: Node) -> bool:
        """Take one child of the function; `False` when its body starts there."""
        kind = child.type
        if self.name is not None:
            if kind == "function_arguments" and self.inputs is None:
                self.inputs = child
                return True
            return not child.is_named or kind == "line_continuation"
        if kind == "function" and self.keyword is None:
            self.keyword = child
        elif kind == "function_output":
            self.output = child
        elif kind in ("get.", "set."):
            self.prefix = kind
        elif kind in ("identifier", "property_name"):
            self.name = child
        return True


class _Comments:
    """The comment blocks of one block of members, for the member rule.

    ``lines`` holds the comments between the members, and ``every`` those
    inside a member too, both in text order.
    """

    def __init__(self, lines: list[_Line], every: list[_Line]) -> None:
        self._by_last_row = {block[-1].row: block for block in _blocks(lines)}
        self._after_code: dict[int, _Line] = {}
        for line in every:
            if line.after_code:
                self._after_code.setdefault(line.row, line)

    def help(self, first: int) -> tuple[str, int | None]:
        """Return the help text of a member and its line, by the member rule.

        ``first`` is the member's first line, from 0, on which nothing stands
        before the member.
        """
        block = self._by_last_row.get(first - 1)
        if block is not None:
            text, line = _help(_without_code_line(block), percent_only=False)
            if text:
                return text, line
        own = self._after_code.get(first)
        return ("", None) if own is None else _help([own], percent_only=False)


class _Reader:
    """Reads the tree of one text."""

    def __init__(
        self, data: bytes, grammar: _Grammar, reference: PathReference, path: Path
    ) -> None:
        self._data = data
        self._grammar = grammar
        self._reference = reference
        self._path = path
        self._starts = [0, *(match.end() for match in re.finditer(b"\n", data))]
        self._error_starts: dict[int, list[int]] = {}
        self._error_ends: dict[int, list[int]] = {}
        self.warnings: list[ProjectWarning] = []

    # --- Text ---------------------------------------------------------------

    def _row(self, offset: int) -> int:
        """Return the line, from 0, of a place in the text.

        The rows of the tree are not used: they count a form feed as a line.
        """
        return bisect_right(self._starts, offset) - 1

    def _line(self, node: Node | None) -> int | None:
        """Return the line, from 1, where a node starts; `None` without a node."""
        return self._row(node.start_byte) + 1 if node is not None else None

    def _text(self, node: Node) -> str:
        """Return the source text of a node."""
        return self._data[node.start_byte : node.end_byte].decode("utf-8", "replace")

    def _key(self, node: Node) -> str:
        """Return the name in a node as a member key; ``""`` when it is none."""
        text = self._text(node)
        return text if is_member_key(text) and "." not in text else ""

    def _warn(self, message: str, line: int | None) -> None:
        """Add a ``mat.invalid_matlab`` warning about the file."""
        self.warnings.append(
            ProjectWarning(
                "invalid_matlab", f"{self._reference} {message}", self._path, line
            )
        )

    def _rest(self, offset: int) -> str:
        """Return the text from a place to the LF, without white space at its end."""
        stop = self._data.find(b"\n", offset) + 1 or None
        return self._data[offset:stop].rstrip().decode("utf-8", "replace")

    def _cuts(self, node: Node) -> list[Node]:
        """Return the comments and the ``...`` inside a node, in text order."""
        return QueryCursor(self._grammar.cut).captures(node).get("cut", [])

    def _lines(self, nodes: list[Node]) -> list[_Line]:
        """Return the lines of comment nodes, in text order.

        A comment is after code when code stands before it between two LFs: a
        form feed ends a line of code, but not a line of help text. A comment
        before it on the line is no code. A ``%{`` right after a form feed
        opens a block comment, also when it is after code.

        The text of a comment goes on to the LF, as MATLAB's help reads it,
        with the code and the comments that a form feed puts there; such a
        comment is no line of its own. Only the ``%}`` that closes a block
        comment ends its line.
        """
        lines: list[_Line] = []
        end = 0
        for node in nodes:
            if node.type != "comment":
                continue
            row = self._row(node.start_byte)
            before = self._data[max(self._starts[row], end) : node.start_byte]
            after_code = bool(before.strip()) or (
                bool(lines) and lines[-1].row == row and lines[-1].after_code
            )
            beside_code = bool(re.split(rb"[\f\v]", before)[-1].strip())
            # The line of the comment before holds this one's first line too.
            held = bool(lines) and lines[-1].row == row and not lines[-1].closes
            end = node.end_byte
            texts = self._text(node).split("\n")
            depth = 0
            for index, text in enumerate(texts):
                code_line = after_code and index == 0
                opens = closes = False
                for place, part in enumerate(re.split(r"[\f\v]", text)):
                    word = part.strip(" \t")
                    if word == "%{" and not (beside_code and index == place == 0):
                        depth += 1
                        opens = opens or depth == 1
                    elif word == "%}" and depth > 0:
                        depth -= 1
                        closes = depth == 0
                if held and index == 0:
                    continue
                if index == len(texts) - 1 and not closes:
                    text += self._rest(end)
                lines.append(_Line(row + index, text, code_line, opens, closes))
        return lines

    def _comments(self, children: list[Node]) -> _Comments:
        """Return the comments of a block of members, from its children."""
        every: list[Node] = []
        for child in children:
            if child.type == "comment":
                every.append(child)
            elif child.type != "function_definition":
                every.extend(self._cuts(child))
        return _Comments(self._lines(children), self._lines(every))

    def _member_help(self, comments: _Comments, node: Node) -> tuple[str, int | None]:
        """Return the help text of a member and its line, by the member rule.

        MATLAB's help goes by the lines between LFs: a member with anything
        before it on its line has no help text.
        """
        row = self._row(node.start_byte)
        if self._data[self._starts[row] : node.start_byte].strip():
            return "", None
        return comments.help(row)

    def _block_after(self, nodes: list[Node]) -> tuple[str, int | None]:
        """Return the help text of the block after a declaration.

        A block that starts on a line of code gives its lines without the
        first; when nothing is left, the next block is the block after.
        """
        for block in _blocks(self._lines(nodes)):
            lines = _without_code_line(block)
            if lines:
                return _help(lines, percent_only=True)
        return "", None

    # --- Attributes ---------------------------------------------------------

    def _attributes(self, node: Node | None) -> Attributes:
        """Return the attributes in an ``attributes`` node."""
        items: dict[str, AttributeValue] = {}
        children = _named(node) if node is not None else []
        for child in children:
            if child.type == "identifier":
                name = self._text(child)
                value: AttributeValue = True if name in _LOGICAL else None
            elif child.type == "attribute":
                name, value = self._attribute(child)
            else:
                continue
            if name:
                items.pop(name, None)
                items[name] = value
        return Attributes(tuple(items.items()))

    def _attribute(self, node: Node) -> tuple[str, AttributeValue]:
        """Return the name and the value of one ``attribute`` node."""
        first, *rest = _named(node)
        if first.type == "not_operator":
            inner = _named(first)[-1]
            name = self._text(inner) if inner.type == "identifier" else ""
            return name, False
        name = self._text(first)
        if not rest:
            return name, True if name in _LOGICAL else None
        return name, self._value(rest[0])

    def _value(self, node: Node) -> AttributeValue:
        """Return the value written after ``=`` in an attribute."""
        if node.type == "cell":
            return tuple(
                self._text(element) for row in _named(node) for element in _named(row)
            )
        inner, negations = node, 0
        while inner.type == "not_operator" and _named(inner):
            inner, negations = _named(inner)[-1], negations + 1
        text = self._text(inner)
        if inner.type == "identifier" and text in ("true", "false"):
            truth = text == "true"
        elif inner.type == "number" and _DECIMAL.fullmatch(text):
            truth = float(text) != 0
        else:
            return self._text(node)
        return truth != bool(negations % 2)

    # --- Properties and arguments --------------------------------------------

    def _declared(self, node: Node) -> _Declared:
        """Return what a ``property`` node declares besides its name."""
        size: tuple[str, ...] = ()
        words: list[str] = []
        validators: tuple[str, ...] = ()
        default = ""
        for child in _named(node)[1:]:
            if child.type == "dimensions":
                size = tuple(self._text(dimension) for dimension in _named(child))
            elif child.type in ("identifier", "property_name"):
                words.append(self._text(child))
            elif child.type == "validation_functions":
                validators = tuple(self._text(check) for check in _named(child))
            elif child.type == "default_value":
                default = self._default(child)
        if not size and len(words) > 1:
            size = _SIZE_WORDS.get(words[1], ())
        return _Declared(size, words[0] if words else "", validators, default)

    def _default(self, node: Node) -> str:
        """Return the source text after ``=``, one value line per line."""
        start = next(
            (child.end_byte for child in node.children if child.type == "="),
            node.start_byte,
        )
        cuts = self._cuts(node)
        pieces = []
        for cut in cuts:
            pieces.append(self._data[start : cut.start_byte])
            if cut.type == "line_continuation":
                pieces.append(b"\n")
            start = max(start, cut.end_byte)
        pieces.append(self._data[start : node.end_byte])
        text = b"".join(pieces).decode("utf-8", "replace")
        return "\n".join(line.strip() for line in text.split("\n")).strip()

    def _arguments_block(
        self,
        node: Node,
        inputs: dict[str, Argument],
        outputs: dict[str, Argument],
    ) -> None:
        """Read one ``arguments`` block into the arguments by name."""
        children = _children(node)
        attributes = self._attributes(
            next((child for child in children if child.type == "attributes"), None)
        )
        arguments = outputs if attributes.get("Output") is True else inputs
        comments = self._comments(children)
        for line in children:
            name = line.child_by_field_name("name") if line.type == "property" else None
            if (
                name is None
                or name.type not in ("identifier", "property_name")
                or self._fragment(line)
            ):
                continue
            parts = [self._text(part) for part in name.named_children] or [
                self._text(name)
            ]
            declared = self._declared(line)
            help_text, help_line = self._member_help(comments, line)
            argument = Argument(
                ".".join(parts),
                help_text,
                help_line,
                declared.size,
                declared.type,
                declared.validators,
                declared.default,
                attributes,
            )
            owner = arguments.get(parts[0], Argument(parts[0]))
            if len(parts) == 1:
                arguments[parts[0]] = replace(argument, fields=owner.fields)
            else:
                fields = {field.name: field for field in owner.fields}
                fields.pop(argument.name, None)
                fields[argument.name] = argument
                arguments[parts[0]] = replace(owner, fields=tuple(fields.values()))

    # --- Functions ----------------------------------------------------------

    @staticmethod
    def _brackets(outputs: Node | None) -> bool:
        """Whether the outputs of a declaration line stand in brackets."""
        children = _named(outputs) if outputs is not None else []
        return any(child.type == "multioutput_variable" for child in children)

    def _names(self, node: Node | None) -> list[str]:
        """Return the names of a list of inputs or outputs, ``~`` as written."""
        names = []
        for child in _named(node) if node is not None else []:
            listed = _named(child) if child.type == "multioutput_variable" else [child]
            names.extend(
                self._text(name)
                for name in listed
                if name.type in ("identifier", "ignored_argument")
            )
        return names

    def _function(self, node: Node, lead: list[_Line] | None) -> _Function:
        """Read a function definition, or an error node in its place.

        ``lead`` is the lead block of the file, which wins over the block
        after; `None` for a method or a file without one.
        """
        header = _Header()
        children = _children(node)
        for index, child in enumerate(children):
            if not header.take(child):
                body = children[index:]
                break
        else:
            body = []
        inputs = [Argument(name) for name in self._names(header.inputs)]
        outputs = [Argument(name) for name in self._names(header.output)]
        filled_inputs = {argument.name: argument for argument in inputs}
        filled_outputs = {argument.name: argument for argument in outputs}
        comments: list[Node] = []
        for child in body:
            if child.type == "comment":
                comments.append(child)
            elif child.type == "arguments_statement":
                self._arguments_block(child, filled_inputs, filled_outputs)
            elif child.is_named and child.type != "line_continuation":
                break
        if lead is not None:
            help_text, help_line = _help(lead, percent_only=True)
        else:
            help_text, help_line = self._block_after(comments)
        name = header.name
        return _Function(
            header.prefix + (self._text(name) if name is not None else ""),
            self._line(name),
            self._line(header.keyword),
            Signature(
                _merged(inputs, filled_inputs),
                _merged(outputs, filled_outputs),
                self._brackets(header.output),
            ),
            help_text,
            help_line,
        )

    # --- Classes ------------------------------------------------------------

    def _class(
        self, node: Node, lead: list[_Line] | None
    ) -> tuple[ClassObject, str | None]:
        """Read a ``classdef``, or an error node in its place.

        Returns the class and its declared name, `None` when it has none.
        """
        keyword = name = None
        attributes = Attributes()
        superclasses: tuple[str, ...] = ()
        comments: list[Node] = []
        members: list[Object] = []
        declarations: dict[str, MethodDeclaration] = {}
        in_members = False
        for child in _children(node):
            kind = child.type
            if kind == "classdef" and keyword is None:
                keyword = child
            elif kind == "attributes" and name is None:
                attributes = self._attributes(child)
            elif kind == "identifier" and name is None and not in_members:
                name = self._text(child)
            elif kind == "superclasses":
                superclasses = tuple(
                    ".".join(self._text(part) for part in _named(superclass))
                    if superclass.type == "property_name"
                    else self._text(superclass)
                    for superclass in _named(child)
                )
            elif kind == "comment" and not in_members:
                comments.append(child)
            elif kind in ("properties", "methods", "events", "enumeration"):
                in_members = True
                members.extend(self._member_block(child, declarations))
        if lead is not None:
            help_text, help_line = _help(lead, percent_only=True)
        else:
            help_text, help_line = self._block_after(comments)
        return (
            ClassObject(
                object_type=CLASS,
                help_text=help_text,
                help_line=help_line,
                line=self._line(keyword),
                members=self._once(members, declarations),
                attributes=attributes,
                superclasses=superclasses,
                declarations=tuple(declarations.values()),
            ),
            name or None,
        )

    def _member_block(
        self, node: Node, declarations: dict[str, MethodDeclaration]
    ) -> list[Object]:
        """Read one block of members, in the order it declares them."""
        children = _children(node)
        attributes = self._attributes(
            next((child for child in children if child.type == "attributes"), None)
        )
        comments = self._comments(children)
        members: list[Object] = []
        for child in children:
            kind = child.type
            if self._fragment(child):
                continue
            if node.type == "properties" and kind == "property":
                declared = self._declared(child)
                members.extend(
                    self._member(
                        Property,
                        child.child_by_field_name("name"),
                        child,
                        comments,
                        object_type=ATTRIBUTE,
                        attributes=attributes,
                        size=declared.size,
                        type=declared.type,
                        validators=declared.validators,
                        default=declared.default,
                    )
                )
            elif node.type == "events" and kind == "identifier":
                members.extend(
                    self._member(
                        Event,
                        child,
                        child,
                        comments,
                        object_type=EVENT,
                        attributes=attributes,
                    )
                )
            elif node.type == "enumeration" and kind == "enum":
                parts = _named(child)
                members.extend(
                    self._member(
                        EnumerationMember,
                        parts[0],
                        child,
                        comments,
                        object_type=ATTRIBUTE,
                        arguments=tuple(self._text(part) for part in parts[1:]),
                    )
                )
            elif node.type == "methods" and kind == "function_definition":
                members.extend(self._method(child, attributes))
            elif node.type == "methods" and kind == "function_signature":
                members.extend(
                    self._signature(child, attributes, comments, declarations)
                )
        return members

    def _member(
        self,
        object_class: type[Object],
        name: Node | None,
        node: Node,
        comments: _Comments,
        **values: Any,
    ) -> list[Object]:
        """Return a member whose help follows the member rule.

        A member whose name is not a member key is left out: the list is
        empty.
        """
        key = self._key(name) if name is not None else ""
        if not key:
            return []
        help_text, help_line = self._member_help(comments, node)
        return [
            object_class(
                key=key,
                help_text=help_text,
                help_line=help_line,
                line=self._line(node),
                **values,
            )
        ]

    def _method(self, node: Node, attributes: Attributes) -> list[Object]:
        """Read a function of a ``methods`` block; a dotted name is no member."""
        function = self._function(node, None)
        if not is_member_key(function.name) or "." in function.name:
            return []
        return [
            Method(
                object_type=_method_type(attributes),
                key=function.name,
                help_text=function.help_text,
                help_line=function.help_line,
                line=function.line,
                signature=function.signature,
                attributes=attributes,
            )
        ]

    def _signature(
        self,
        node: Node,
        attributes: Attributes,
        comments: _Comments,
        declarations: dict[str, MethodDeclaration],
    ) -> list[Object]:
        """Read a signature without a body: a declaration; when abstract, a method."""
        header = _Header()
        for child in node.children:
            header.take(child)
        name = header.prefix + (self._text(header.name) if header.name else "")
        declarations.pop(name, None)
        declarations[name] = MethodDeclaration(name, attributes)
        if attributes.get("Abstract") is not True or header.prefix:
            return []
        return self._member(
            Method,
            header.name,
            node,
            comments,
            object_type=_method_type(attributes),
            signature=Signature(
                tuple(Argument(argument) for argument in self._names(header.inputs)),
                tuple(Argument(argument) for argument in self._names(header.output)),
                self._brackets(header.output),
            ),
            attributes=attributes,
        )

    def _once(
        self, members: list[Object], declarations: dict[str, MethodDeclaration]
    ) -> tuple[Object, ...]:
        """Keep the last declaration of each key, and warn about the others.

        A method that gives way to a property stays among ``declarations``: the
        class declares it.
        """
        last = {member.key: member for member in members}
        for member in members:
            kept = last[member.key]
            if member is not kept:
                self._warn(
                    f"declares '{member.key}' more than once (lines {member.line} "
                    f"and {kept.line}); the declaration at line {kept.line} is "
                    "documented.",
                    member.line,
                )
                if isinstance(member, Method) and isinstance(kept, Property):
                    declarations.setdefault(
                        member.key, MethodDeclaration(member.key, member.attributes)
                    )
        return tuple(member for member in members if last[member.key] is member)

    # --- The file -----------------------------------------------------------

    def _breaks(self, root: Node, first_code: int) -> int | None:
        """Note where each error node starts and ends; return the first line.

        The line is the earliest of an error node or a missing node, not
        counting an error node that wraps the file from its first code to
        its end; `None` when there is no other.
        """
        rows = []
        stack = [root]
        while stack:
            node = stack.pop()
            if node.is_error:
                start, end = self._row(node.start_byte), self._row(node.end_byte)
                self._error_starts.setdefault(start, []).append(node.start_byte)
                self._error_ends.setdefault(end, []).append(node.end_byte)
                if node.start_byte > first_code or self._data[node.end_byte :].strip():
                    rows.append(start)
            elif node.is_missing:
                rows.append(self._row(node.start_byte))
            stack.extend(child for child in node.children if child.has_error)
        return min(rows) + 1 if rows else None

    def _fragment(self, node: Node) -> bool:
        """Return whether a node shares a line with an error node outside it.

        Such a node is a fragment of the break, which recovery does not read.
        """
        before = self._error_ends.get(self._row(node.start_byte), [])
        after = self._error_starts.get(self._row(node.end_byte), [])
        return any(end <= node.start_byte for end in before) or any(
            start >= node.end_byte for start in after
        )

    def read(self, root: Node, object_type: ObjectType) -> Parsed:
        """Read the tree of the text as an object of ``object_type``."""
        code = [child for child in root.named_children if child.type not in _SKIPPED]
        declaration = code[0] if code else None
        first_code = len(self._data) if declaration is None else declaration.start_byte
        lead_blocks = _blocks(
            self._lines(
                [child for child in root.children if child.end_byte <= first_code]
            )
        )
        lead = lead_blocks[0] if lead_blocks else None
        error_line = self._breaks(root, first_code)
        readable = declaration is not None and declaration.type in (
            "ERROR",
            "function_definition" if object_type == FUNCTION else "class_definition",
        )
        result: FunctionObject | ClassObject | ScriptObject
        if object_type == SCRIPT or declaration is None or not readable:
            help_text, help_line = _help(lead or [], percent_only=True)
            result = _HELP_ONLY[object_type.name](
                object_type=object_type, help_text=help_text, help_line=help_line
            )
        elif object_type == FUNCTION:
            function = self._function(declaration, lead)
            if declaration.type != "ERROR" and "." in function.name:
                self._warn(
                    f"declares the dotted function name {function.name}; MATLAB "
                    "allows dotted names only in a classdef file. It is documented "
                    "under its file name.",
                    function.name_line,
                )
            result = FunctionObject(
                object_type=object_type,
                help_text=function.help_text,
                help_line=function.help_line,
                line=function.line,
                signature=function.signature,
            )
        else:
            result, name = self._class(declaration, lead)
            if name is not None and name != self._reference.stem:
                self._warn(
                    f"declares the class {name}, but its file is {self._path.name}; "
                    "MATLAB requires a classdef file to be named after its class. "
                    "It is documented under its file name.",
                    result.line,
                )
        return Parsed(result, root.has_error, error_line, tuple(self.warnings))


def _merged(
    declared: list[Argument], by_name: dict[str, Argument]
) -> tuple[Argument, ...]:
    """Return the arguments of a declaration line, as the blocks filled them.

    A name that only an ``arguments`` block has follows the others.
    """
    names = {argument.name for argument in declared}
    filled = [by_name.get(argument.name, argument) for argument in declared]
    filled.extend(argument for name, argument in by_name.items() if name not in names)
    return tuple(filled)


def _method_type(attributes: Attributes) -> ObjectType:
    """Return the object type of a method of a block with these attributes."""
    return STATIC_METHOD if attributes.get("Static") is True else METHOD


# --- The interface ----------------------------------------------------------


def _tree(text: str) -> tuple[bytes, Node]:
    """Return the text with LF line ends, as bytes, and the root of its tree."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n")
    # Of the same length as the data, so each node gives its place in it.
    code = _BLOCK_MARK.sub(
        lambda mark: mark["alone"] or "% ", lines.translate(_LINE_ENDS_IN_CODE)
    )
    tree = Parser(_grammar().language).parse(code.encode("utf-8", "replace"))
    return lines.encode("utf-8", "replace"), tree.root_node


def reads_as(text: str) -> ObjectType | None:
    """Return what the whole text of a ``.m`` file reads as.

    Parameters
    ----------
    text : str
        The decoded content of the file, as `parse` takes it.

    Returns
    -------
    ObjectType or None
        `CLASS` or `FUNCTION` when the first statement declares one, also
        when the declaration or what follows is broken. `SCRIPT` when the
        first statement is another one, or a function with other code after
        it at the top level, in a text without a syntax error. `None` when
        the text holds no statement, or starts with ``function`` or
        ``classdef`` and declares neither (``function = 1;``).
    """
    data, root = _tree(text)
    code = [child for child in root.named_children if child.type not in _SKIPPED]
    first = _DEFINITIONS.get(code[0].type) if code else None
    if not root.has_error:
        if not code:
            return None
        # MATLAB: tests/matlab_runs/matlab-checks-17.md, section 2.
        scripted = any(node.type not in _DEFINITIONS for node in code)
        return CLASS if first is CLASS else SCRIPT if scripted else FUNCTION
    if first is not None:
        return first
    # An error node holds the start of the file, or the root is one, and then
    # its first child is the keyword, which has no name in the grammar.
    starts = [
        node.start_byte
        for node in root.children
        if node.type not in _SKIPPED | _SEPARATORS and not node.is_missing
    ]
    if not starts:
        return None
    # An error node may start with the separators above the statement.
    statement = data[starts[0] :].decode().lstrip(" \t\n\f\v;,")
    keyword = _KEYWORD.match(statement)
    if keyword is None:
        return SCRIPT
    object_type, declaration = _DECLARES[keyword[1]]
    return object_type if declaration.match(statement) else None


def code_beside_function(text: str, name: str) -> int | None:
    """Return where code stands beside a function of the given name.

    Parameters
    ----------
    text : str
        The decoded content of a file that `reads_as` a script.
    name : str
        The name of the function, compared exactly.

    Returns
    -------
    int or None
        The line of the first top-level code outside a definition, when a
        function at the top level has the name; else `None`.
    """
    data, root = _tree(text)
    line = None
    named = False
    for node in root.named_children:
        if node.type == "function_definition":
            called = node.child_by_field_name("name")
            named = named or (
                called is not None
                and data[called.start_byte : called.end_byte] == name.encode()
            )
        elif line is None and node.type not in _SKIPPED:
            # Not the row of the tree, which counts a form feed as a line.
            line = data.count(b"\n", 0, node.start_byte) + 1
    return line if named else None


def parse(
    text: str, object_type: ObjectType, reference: PathReference, path: Path
) -> Parsed:
    """Read the text of one ``.m`` file as an object of ``object_type``.

    Parameters
    ----------
    text : str
        The decoded content of the file. LF, CRLF and a lone CR all end a
        line; a form feed and a vertical tab end one for the code alone.
    object_type : ObjectType
        `FUNCTION`, `CLASS` or `SCRIPT`: what the file is read as.
    reference : PathReference
        The file's path reference. Each warning starts with it, and a class's
        name is compared with its stem.
    path : Path
        The file's absolute path, the path of each warning.

    Returns
    -------
    Parsed
        The object, the syntax error and the warnings.

    Raises
    ------
    ValueError
        When ``object_type`` is not `FUNCTION`, `CLASS` or `SCRIPT`.
    """
    if object_type not in _TYPES:
        raise ValueError(
            "The .m parser reads a function, a class or a script, not the object "
            f"type '{object_type.name}'."
        )
    data, root = _tree(text)
    return _Reader(data, _grammar(), reference, path).read(root, object_type)
