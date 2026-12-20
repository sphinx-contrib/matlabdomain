"""``documenters``: what an auto directive does, once, for every object type.

A documenter reads the options, finds the object, writes the description
directive with the signature and the help text, writes the members, and
leaves the parse to the auto directive a person wrote. This module defines the
page part of the file-type contract (`Pages`, `Callback`), the base documenter
`MatDocumenter` that every documenter derives from, and the three documenters
of files without members: of a function, of a script, and of a plain file.

It keeps no state and no registry. It uses Sphinx's class-based `Documenter`
for its event plumbing only: no documenter of the package is in Sphinx's
registry, and nothing is imported the way autodoc imports Python objects.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, ClassVar, NamedTuple, cast

from docutils.nodes import Node
from docutils.parsers.rst import directives
from docutils.statemachine import StringList
from sphinx.config import Config
from sphinx.environment import BuildEnvironment
from sphinx.ext.autodoc import (
    ALL,
    Documenter,
    Options,
    exclude_members_option,
    member_order_option,
    members_option,
)
from sphinx.ext.autodoc.directive import DocumenterBridge, DummyOptionSpec
from sphinx.util.docutils import SphinxDirective

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.domain import ObjectDirective, Project
from sphinxcontrib.matlab.embedded import Origin, parse_into
from sphinxcontrib.matlab.help_text import Help, HelpContext, follow, render
from sphinxcontrib.matlab.help_text import Options as HelpOptions
from sphinxcontrib.matlab.index import FileRecord
from sphinxcontrib.matlab.model import (
    DATA,
    SCRIPT,
    FileObject,
    FunctionObject,
    Method,
    Object,
    ObjectType,
    ScriptObject,
    access,
)
from sphinxcontrib.matlab.naming import (
    QUOTE,
    ROOT,
    PathReference,
    is_member_key,
    member_name,
    quote,
    written_reference,
)
from sphinxcontrib.matlab.naming import read_quoted as _read_quoted
from sphinxcontrib.matlab.objects import Loaded
from sphinxcontrib.matlab.reporting import warn, warn_all
from sphinxcontrib.matlab.resolution import (
    Ambiguous,
    Found,
    NameTable,
    NotFound,
    advice,
    resolve,
)

# --- What a documenter declares ---------------------------------------------


@dataclass(frozen=True)
class Auto:
    """One auto directive of a documenter.

    Attributes
    ----------
    name : str
        The directive's name without ``mat:``, such as ``automethod``.
    accepts : tuple of ObjectType
        The object types whose objects it documents.
    writes : ObjectType or None
        The object type of the directive it writes; `None` writes the
        object's own type.
    """

    name: str
    accepts: tuple[ObjectType, ...]
    writes: ObjectType | None = None


def _inherited_members_option(argument: Any) -> set[str]:
    """Convert ``:inherited-members:``: the class names to stop at."""
    if argument in {None, True}:
        return set()
    return {name.strip() for name in str(argument).split(",") if name.strip()}


def _flag(argument: Any) -> bool:
    """Convert a flag: no value, as docutils' ``flag`` of a description."""
    directives.flag(argument)
    return True


BASE_OPTIONS: Mapping[str, Callable[[Any], Any]] = {
    "no-index": _flag,
    "noindex": _flag,
}
"""The options of every documenter."""

MEMBER_OPTIONS: Mapping[str, Callable[[Any], Any]] = {
    **BASE_OPTIONS,
    "members": members_option,
    "private-members": members_option,
    "protected-members": members_option,
    "hidden-members": members_option,
    "access-list-members": members_option,
    "friend-members": members_option,
    "exclude-members": exclude_members_option,
    "member-order": member_order_option,
    "inherited-members": _inherited_members_option,
    "undoc-members": _flag,
    "show-inheritance": _flag,
}
"""The options of an object with members and of a listing."""

# --- The page part ----------------------------------------------------------


class Callback(NamedTuple):
    """One callback that a page part connects.

    Attributes
    ----------
    event : str
        The name of an event of Sphinx or of an extension that is set up.
    function : callable
        Takes what the event gives, the application first.
    priority : int
        Sphinx's priority; 500 is Sphinx's own default.
    """

    event: str
    function: Callable[..., Any]
    priority: int = 500


@dataclass(frozen=True)
class Pages:
    """What a page part brings.

    Attributes
    ----------
    documenters : tuple of type
        The documenters of its object classes, each once.
    callbacks : tuple of Callback
        Connected in order, after the core's own.
    """

    documenters: tuple[type["MatDocumenter"], ...]
    callbacks: tuple[Callback, ...] = ()


# --- The object -------------------------------------------------------------


@dataclass(frozen=True)
class Subject:
    """What one documenter documents.

    Attributes
    ----------
    reference : PathReference
        The object's path reference where it is defined: a file's or a
        member's.
    object : Object
        The parsed object.
    record : FileRecord
        The index record of the file its lines are in.
    owner : PathReference or None
        The reference of the object it is a member of; `None` for what a file
        defines.
    described : PathReference or None
        The reference it is described under, when that is not `reference`.
    """

    reference: PathReference
    object: Object
    record: FileRecord
    owner: PathReference | None = None
    described: PathReference | None = None

    @property
    def names(self) -> tuple[str, ...]:
        """The texts that name it in the member options; the first sorts it."""
        if self.reference.member is not None:
            return (self.reference.member,)
        file = self.reference.file or ""
        stem = self.reference.stem or file
        return (stem, file)


def _record(project: Project, reference: PathReference) -> FileRecord:
    """Return the index record of the file of ``reference``."""
    return project.index.files[reference]


def load(env: BuildEnvironment, reference: PathReference) -> Loaded:
    """Return the object of a file, and note each file it was made from.

    Parameters
    ----------
    env : BuildEnvironment
        The environment, while a page is read.
    reference : PathReference
        A file of the index.

    Returns
    -------
    Loaded
        What `objects.ObjectStore.get` gives. Each of its files is noted with
        `page_records.PageRecords.note_rendered`, with the warnings of that
        file; the warnings are not reported here.
    """
    project = domain.of(env)
    loaded = project.objects.get(reference)
    for file in loaded.files:
        stamp = project.index.stamp(file)
        if stamp is None:  # pragma: no cover - every file of Loaded is indexed
            continue
        path = _record(project, file).path
        warnings = [warning for warning in loaded.warnings if warning.path == path]
        project.records.note_rendered(env.docname, file, stamp, warnings)
    return loaded


_NOT_FOUND = "don't know which object to document for {argument!r} ({advice})"
_ADVICE = 'use a path reference, a MATLAB name, or a "mat:currentfolder" directive'
_NOT_FOUND_NO_ROOT = (
    "don't know which object to document for {argument!r}: "
    "matlab_src_code_project_root is not set, so the project has no files"
)


def _warn_at(directive: SphinxDirective, subtype: str, message: str) -> None:
    warn(domain.warning_at(subtype, message, *directive.get_source_info()))


def not_found(directive: SphinxDirective, name: str, advice: str = _ADVICE) -> None:
    """Warn ``mat.not_found`` at an auto directive whose argument names nothing.

    Parameters
    ----------
    directive : SphinxDirective
        The auto directive a person wrote.
    name : str
        Its argument without a signature.
    advice : str
        What to write instead, in the parentheses of the text.
    """
    root = domain.of(directive.env).settings.root
    text = _NOT_FOUND if root is not None else _NOT_FOUND_NO_ROOT
    _warn_at(directive, "not_found", text.format(argument=name, advice=advice))


def _no_path(name: str, folder: PathReference) -> bool:
    """Whether a name that finds nothing cannot be the path of an object either.

    As for a directive written by hand: a name that is no name and signature
    (an unclosed ``(``), and a path such as ``a//b``.
    """
    split = domain.split_signature(name)
    if split is None:
        return True
    text = split[0]
    if text.startswith(QUOTE):
        text = cast(tuple[str, str], _read_quoted(text))[0]
    return written_reference(unicodedata.normalize("NFC", text), folder) is None


def _cannot_document(
    directive: SphinxDirective, auto: Auto, reference: PathReference, label: str
) -> None:
    labels = " or ".join(object_type.label for object_type in auto.accepts)
    message = (
        f"mat:{auto.name} cannot document {reference}, whose object type is "
        f"{label}, not {labels}"
    )
    _warn_at(directive, "directive", message)


def _member_subject(
    directive: SphinxDirective, name: str, auto: Auto, found: Found
) -> Subject | None:
    """Return the member that ``found`` names, or warn and give `None`."""
    env = directive.env
    project = domain.of(env)
    file = found.entry.reference
    load(env, file)
    reference = found.reference
    member = project.objects.member(reference)
    if member is None:
        not_found(directive, name)
        return None
    if member.object_type not in auto.accepts:
        label = member.object_type.label if member.object_type else "unknown"
        _cannot_document(directive, auto, reference, label)
        return None
    lines_in = member.file if isinstance(member, Method) and member.file else file
    record = _record(project, lines_in)
    return Subject(reference, member, record, owner=file)


def _unclassified(
    directive: SphinxDirective, name: str, auto: Auto, other: Found
) -> Subject | None:
    """Return the subject of ``other`` when it is a file without a classification."""
    env = directive.env
    project = domain.of(env)
    entry = other.entry
    written = auto.writes or auto.accepts[0]
    if entry.object_type is None and other.member is None:
        if written.member:
            not_found(directive, name)
            return None
        load(env, entry.reference)
        record = _record(project, entry.reference)
        return Subject(entry.reference, written.empty(), record)
    if other.member is not None:
        return _member_subject(directive, name, auto, other)
    object_type = cast(ObjectType, entry.object_type)
    _cannot_document(directive, auto, entry.reference, object_type.label)
    return None


def _in_current_class(
    directive: SphinxDirective, table: NameTable, name: str
) -> tuple[Found, Object] | None:
    """Return the member of the current class whose key is ``name``, or `None`.

    The project's table has no rows of members, so `resolve` does not find a
    key alone; in the content of a class it names that class's member.
    """
    current_class = domain.context(directive.env).current_class
    if current_class is None or not is_member_key(name):
        return None
    entry = table.by_reference(current_class)
    if entry is None or not entry.member_separator:
        return None
    found = Found(entry, name)
    load(directive.env, current_class)
    member = domain.of(directive.env).objects.member(found.reference)
    return None if member is None else (found, member)


def find_object(directive: SphinxDirective, name: str, auto: Auto) -> Subject | None:
    """Return the object an auto directive's argument names, or warn.

    Parameters
    ----------
    directive : SphinxDirective
        The auto directive a person wrote.
    name : str
        The argument without a signature; a quoted reference keeps its
        quotes.
    auto : Auto
        The auto directive: the object types it accepts.

    Returns
    -------
    Subject or None
        The object; `None` after a warning, when nothing is documented.
    """
    env = directive.env
    project = domain.of(env)
    project.records.note_lookup(env.docname)
    context = replace(domain.context(env), accepts=frozenset(auto.accepts))
    table = project.index.names(project.file_types)
    in_class = _in_current_class(directive, table, name)
    if in_class is not None and in_class[1].object_type in auto.accepts:
        return _member_subject(directive, name, auto, in_class[0])
    result = resolve(table, name, context)
    if in_class is not None and isinstance(result, NotFound) and result.other is None:
        # A member of another type, and nothing else of the name.
        return _member_subject(directive, name, auto, in_class[0])
    if isinstance(result, Ambiguous):
        _warn_at(directive, "ambiguous", advice(result))
        return None
    if isinstance(result, NotFound):
        other = result.other
        if isinstance(other, Found):
            return _unclassified(directive, name, auto, other)
        if _no_path(name, context.current_folder or ROOT):
            _warn_at(directive, "directive", domain.NO_PATH.format(name=name))
        else:
            not_found(directive, name)
        return None
    if result.member is not None:
        return _member_subject(directive, name, auto, result)
    reference = result.entry.reference
    loaded = load(env, reference)
    found = loaded.object or (auto.writes or auto.accepts[0]).empty()
    return Subject(reference, found, _record(project, reference))


# --- Options ----------------------------------------------------------------

_NEGATION = "no-"


def _names(value: Any) -> bool:
    """Whether a converted value is a list or set of names."""
    return isinstance(value, list | set)


def _added(default: Any, extra: Any) -> Any:
    """Return the names of ``default`` with those of ``extra`` added."""
    if isinstance(default, set):
        return default | set(extra)
    return [*default, *(name for name in extra if name not in default)]


def _plus_names(converter: Callable[[Any], Any], value: Any) -> Any:
    """Return the names a ``+`` value adds; `None` when it adds none.

    The converter reads the value without its ``+``. Names it refuses, and a
    value that is no list or set of names, add none: the value is then
    converted as written.
    """
    if not (isinstance(value, str) and value.startswith("+")):
        return None
    try:
        names = converter(value[1:])
    except ValueError:
        return None
    return names if _names(names) else None


def _convert(spec: Mapping[str, Callable[[Any], Any]], name: str, value: Any) -> Any:
    try:
        return spec[name](value)
    except ValueError as error:
        raise ValueError(str(error)) from None


def read_options(
    documenter: type["MatDocumenter"],
    config: Config,
    written: Mapping[str, str | None],
    handed_on: Mapping[str, Any] | None = None,
) -> Options:
    """Return the options of one documenter.

    Parameters
    ----------
    documenter : type of MatDocumenter
        The documenter; its `option_spec` names its options.
    config : Config
        Sphinx's config: ``autodoc_default_options`` and
        ``matlab_inherited_members``.
    written : mapping of str to str or None
        The options as a directive has them, unconverted.
    handed_on : mapping or None
        Converted values an outer documenter gives.

    Returns
    -------
    Options
        The converted options.

    Raises
    ------
    ValueError
        For an unknown option and a value its converter refuses, with the
        reason.
    """
    spec = documenter.option_spec
    negated = set()
    for name in written:
        if name not in spec:
            if not (name.startswith(_NEGATION) and name[len(_NEGATION) :] in spec):
                raise ValueError(f"unknown option {name!r}")
            negated.add(name[len(_NEGATION) :])
    replaced = {*negated, *(handed_on or {})}
    defaults = {
        name: None if value is True else value
        for name, value in dict(config.autodoc_default_options).items()
        if name in spec and value is not False and name not in replaced
    }
    used = dict(defaults)
    added: dict[str, Any] = {}
    for name, value in written.items():
        if name not in spec:
            continue
        names = _plus_names(spec[name], value)
        if names is None:
            used[name] = value
        else:
            added[name] = names
    options = Options()
    for name, value in used.items():
        options[name] = _convert(spec, name, value)
    for name, names in added.items():
        default = options.get(name)
        options[name] = _added(default, names) if _names(default) else names
    if "friend-members" in options:
        friends = options.pop("friend-members")
        if "access-list-members" not in written:
            options["access-list-members"] = friends
    if not config.matlab_inherited_members:
        options.pop("inherited-members", None)
    for name, value in (handed_on or {}).items():
        if name in spec:
            options[name] = value
    return options


def split_argument(argument: str) -> tuple[str, str | None, str | None]:
    """Split an auto directive's argument into a name and a signature.

    Parameters
    ----------
    argument : str
        A name or a quoted reference, then optionally ``(arguments)``, whose
        parentheses pair up, then optionally ``->`` and a text.

    Returns
    -------
    tuple
        The name, a quoted reference with its quotes; the arguments, or
        `None`; the text after ``->``, or `None`. An argument that does not
        have that form is all name.
    """
    return domain.split_signature(argument) or (argument.strip(), None, None)


_OPTION_ERROR = "An option to {directive} is either unknown or has an invalid value: "
_INHERITED_OFF = (
    ":inherited-members: needs matlab_inherited_members = True in conf.py; the "
    "inherited members are left out"
)


def directive_options(
    directive: SphinxDirective, documenter: type["MatDocumenter"]
) -> Options | None:
    """Return the options of an auto directive, or report why there are none.

    Parameters
    ----------
    directive : SphinxDirective
        The auto directive a person wrote.
    documenter : type of MatDocumenter
        Its documenter.

    Returns
    -------
    Options or None
        `None` after an error for an unknown option or a refused value.
    """
    written = cast(Mapping[str, str | None], directive.options)
    try:
        options = read_options(documenter, directive.config, written)
    except ValueError as error:
        message = _OPTION_ERROR.format(directive=directive.name) + str(error)
        source, line = directive.get_source_info()
        warn(domain.warning_at("directive", message, source, line), error=True)
        return None
    if "inherited-members" in written and not directive.config.matlab_inherited_members:
        _warn_at(directive, "directive", _INHERITED_OFF)
    return options


# --- The documenter ---------------------------------------------------------

_HELP_SIGNATURE = re.compile(
    r"(?:[+@\w.]+\.)?(?P<name>[+@]?\w+)\s*"
    r"(?:\((?P<arguments>[^()]*)\)(?:\s*->\s*(?P<returns>.*?))?)?\s*"
)


def read_help_signature(
    help: Help, name: str
) -> tuple[str | None, str | None, Help] | None:
    """Read a signature from the first line of a help text.

    The rule is that of "The signature" in the spec: the name, optionally
    after names that end in ``.``, then optionally ``(arguments)`` and after
    them ``->`` and a text. `class_documenters` reads a constructor's with it.

    Parameters
    ----------
    help : Help
        The help text.
    name : str
        The object's name, compared in the same letter case.

    Returns
    -------
    tuple or None
        The arguments (`None` for a line with the name alone), the text after
        ``->`` and the help text without that line and the blank lines after
        it; `None` when the first line is no signature of ``name``.
    """
    lines = help.text.split("\n")
    matched = _HELP_SIGNATURE.fullmatch(lines[0].strip())
    if matched is None or matched["name"] != name:
        return None
    skip = 1
    while skip < len(lines) and not lines[skip].strip():
        skip += 1
    line = None if help.line is None else help.line + skip
    rest = Help("\n".join(lines[skip:]), line if skip < len(lines) else None)
    return matched["arguments"], matched["returns"], rest


class MatDocumenter(Documenter):
    """The base of every documenter of the package and of a file type.

    A documenter of a file type sets the class attributes and overrides
    `format_args`, `flags`, `annotation`, `lead`, `help` and
    `document_members` as it needs, and nothing else.

    Parameters
    ----------
    directive : DocumenterBridge
        The bridge whose ``result`` it writes into.
    subject : Subject or None
        What it documents; `None` only in a documenter that overrides
        `generate`.
    auto : Auto or None
        The auto directive it runs for.
    indent : str
        The indent of the lines it writes.
    place : tuple
        The source and line of the auto directive a person wrote.
    args, retann : str or None
        The signature given in the directive.
    """

    domain: ClassVar[str] = "mat"
    object_class: ClassVar[type[Object] | None] = None
    described_by: ClassVar[type[ObjectDirective]] = ObjectDirective
    autos: ClassVar[tuple[Auto, ...]] = ()
    option_spec: ClassVar[Mapping[str, Callable[[Any], Any]]] = BASE_OPTIONS  # pyright: ignore[reportIncompatibleVariableOverride] - docutils' option spec, read only
    member_order: ClassVar[int] = 0
    help_signature: ClassVar[bool] = False

    def __init__(
        self,
        directive: DocumenterBridge,
        subject: Subject | None,
        auto: Auto | None,
        indent: str = "",
        *,
        place: tuple[str | None, int | None],
        args: str | None = None,
        retann: str | None = None,
    ) -> None:
        name = "" if subject is None else str(subject.reference)
        super().__init__(directive, name, indent)
        self.subject = subject
        self.auto = auto
        self.place = place
        self.project = domain.of(self.env)
        self.args = args
        self.retann = retann  # pyright: ignore[reportAttributeAccessIssue] - None is no text
        self.fullname = name
        self.object = None if subject is None else subject.object
        written = self._written_type()
        if written is not None:
            self.objtype = written.name

    @classmethod
    def auto_for(cls, object_type: ObjectType) -> Auto | None:
        """Return the first auto directive that accepts ``object_type``.

        Parameters
        ----------
        object_type : ObjectType
            The type of an object.

        Returns
        -------
        Auto or None
            The default ``auto<name>`` when `autos` is empty and the type has
            the documenter's object class; `None` when none accepts it.
        """
        if not cls.autos:
            if (
                cls.object_class is None
                or object_type.object_class is not cls.object_class
            ):
                return None
            return Auto(f"auto{object_type.name}", (object_type,))
        return next((auto for auto in cls.autos if object_type in auto.accepts), None)

    # --- What a documenter of a file type overrides -------------------------

    def format_args(self, **kwargs: Any) -> str | None:  # noqa: ARG002  # pyright: ignore[reportIncompatibleMethodOverride] - None: no arguments, as the event gives it
        """Return the arguments read from the object, as ``(a, b)``; `None` for none."""
        return None

    def flags(self) -> tuple[str, ...]:
        """Return the flag options of `described_by` to write."""
        return ()

    def annotation(self) -> str | None:
        """Return the text of ``:annotation:``; `None` writes no such option."""
        return None

    def lead(self) -> tuple[str, ...]:
        """Return reST lines written before the help text."""
        return ()

    def help(self) -> tuple[Help, ...]:
        """Return the help texts to render, in order."""
        subject = self._subject()
        return (Help(subject.object.help_text, subject.object.help_line),)

    def document_members(self, all_members: bool = False) -> None:
        """Write the members; the base writes nothing."""

    # --- What every documenter calls ----------------------------------------

    def write(self, line: str) -> None:
        """Add one line the documenter makes itself, at the current indent.

        Parameters
        ----------
        line : str
            The line.
        """
        source, line_number = self._made_place()
        self.add_line(line, source, line_number - 1)

    def warn(self, subtype: str, message: str) -> None:
        """Report one page warning at the auto directive a person wrote.

        Parameters
        ----------
        subtype : str
            The part after ``mat.``.
        message : str
            The whole text.
        """
        warn(domain.warning_at(subtype, message, *self.place))

    # --- Sphinx's Documenter, overridden ------------------------------------

    def generate(
        self,
        more_content: StringList | None = None,
        *args: Any,  # noqa: ARG002 - Sphinx's
        **kwargs: Any,  # noqa: ARG002 - Sphinx's
    ) -> None:
        """Write the object into the bridge's result.

        Parameters
        ----------
        more_content : StringList or None
            The content of the auto directive.
        *args, **kwargs
            Sphinx's other parameters, taken and not read.
        """
        helps = list(self.help())
        if (
            self.help_signature
            and self.args is None
            and self.retann is None
            and helps
            and self.config.autodoc_docstring_signature
        ):
            read = read_help_signature(helps[0], self._subject().names[0])
            if read is not None:
                self.args, self.retann, helps[0] = read  # pyright: ignore[reportAttributeAccessIssue] - None is no text
        signature = self.format_signature()
        self.add_directive_header(signature)
        self.add_line("", self.get_sourcename())
        outer = self.indent
        self.indent += self.content_indent
        try:
            for line in self.lead():
                self.write(line)
            for help in helps:
                self._add_help(help)
            self.add_content(more_content)
            self.document_members()
        finally:
            self.indent = outer

    def format_name(self) -> str:
        """Return the name the description directive is written with."""
        subject = self._subject()
        record = subject.record
        reference = subject.reference
        under = subject.described or reference
        if reference.member is None:
            name = record.matlab_name
        else:
            file = under.parent
            entry = None if file is None else self.project.index.files.get(file)
            owner = None if entry is None else entry.matlab_name
            separator = under.separator
            name = (
                None
                if owner is None
                else member_name(owner, reference.member, separator)
            )
        return name if name is not None else quote(str(reference))

    def format_signature(self, **kwargs: Any) -> str:  # noqa: ARG002 - Sphinx's
        """Return the signature, after ``autodoc-process-signature``.

        The arguments are those given, in parentheses, else `format_args`'s;
        a text after ``->`` is kept with either.
        """
        args = f"({self.args})" if self.args is not None else self.format_args()
        retann = self.retann or None
        result = self.env.events.emit_firstresult(
            "autodoc-process-signature",
            self.objtype,
            self.fullname,
            self.object,
            self.options,
            args,
            retann,
        )
        if result:
            args, retann = result
        return (args or "") + (f" -> {retann}" if retann else "")

    def add_directive_header(self, sig: str) -> None:
        """Write the description directive and its options."""
        subject = self._subject()
        source = self.get_sourcename()
        self.add_line("", source)
        self.add_line(f".. mat:{self.objtype}:: {self.format_name()}{sig}", source)
        if self.options.get("no-index") or self.options.get("noindex"):
            self.add_line("   :no-index:", source)
        described = subject.described or subject.reference
        self.add_line(f"   :reference: {quote(str(described))}", source)
        for flag in self.flags():
            self.add_line(f"   :{flag}:", source)
        annotation = self.annotation()
        if annotation is not None:
            self.add_line(f"   :annotation: {annotation}", source)

    def get_sourcename(self) -> str:
        """Return the source of the lines the documenter makes."""
        return self._made_place()[0]

    def add_content(self, more_content: StringList | None) -> None:
        """Add the content of the auto directive, each line with its own place."""
        if more_content is None:
            return
        for line, (source, offset) in zip(
            more_content.data, more_content.items, strict=True
        ):
            self.add_line(line, source, offset)

    # --- Helpers ------------------------------------------------------------

    def _subject(self) -> Subject:
        if (
            self.subject is None
        ):  # pragma: no cover - only folder documenters, which override
            raise RuntimeError(f"{type(self).__name__} has no subject.")
        return self.subject

    def _written_type(self) -> ObjectType | None:
        if self.auto is not None and self.auto.writes is not None:
            return self.auto.writes
        return None if self.subject is None else self.subject.object.object_type

    def _origin(self, line_of: Sequence[int | None] | None = None) -> Origin:
        subject = self._subject()
        return Origin(subject.record.path, line_of, help_of=subject.reference)

    def _made_place(self) -> tuple[str, int]:
        if self.subject is None:
            source, line = self.place
            return source or "", line or 1
        return self._origin().source, self.subject.object.line or 1

    def _add_help(self, help: Help) -> None:
        config = self.config
        options = HelpOptions(
            auto_link=config.matlab_auto_link,
            parentheses=config.add_function_parentheses,
            link_ambiguous=config.matlab_link_shadowed_files_to_chooser_pages,
            tab_width=self.directive.state.document.settings.tab_width,
        )
        project = self.project
        rendered = render(
            help, options, project.index.names(project.file_types), self._context()
        )
        warn_all(rendered.warnings)
        if rendered.looked_up:
            project.records.note_lookup(self.env.docname)
        before = list(rendered.lines)
        after = list(self.process_doc([list(before)]))
        origin = self._origin(follow(before, rendered.line_of, after))
        source = origin.source
        for index, line in enumerate(after):
            self.add_line(line, source, origin.line(index) - 1)

    def _context(self) -> HelpContext:
        subject = self._subject()
        project = self.project
        reference = subject.reference
        object_type = subject.object.object_type
        if subject.owner is not None:
            current_class: PathReference | None = subject.owner
        elif object_type is not None and object_type.has_members:
            current_class = reference
        else:
            current_class = None
        lookup = domain.context(self.env)
        lookup = replace(
            lookup,
            current_folder=subject.record.reference.folder,
            namespace=None,
            current_class=current_class,
            role=None,
            accepts=frozenset(project.file_types.object_types()),
        )

        def member(member_reference: PathReference) -> Object | None:
            # help_text asks only for members of the current class, a file.
            class_file = cast(PathReference, member_reference.parent)
            load(self.env, class_file)
            found = project.objects.member(member_reference)
            if found is not None or not self.config.matlab_inherited_members:
                return found
            # A member the class inherits is described under it, as a role finds.
            inheritance = project.objects.inherited(class_file)
            for base in inheritance.classes:
                load(self.env, base)
            key = member_reference.member
            return next(
                (each.member for each in inheritance.members if each.member.key == key),
                None,
            )

        return HelpContext(
            reference=reference,
            lookup=lookup,
            member=member,
            path=subject.record.path,
        )


# --- Members and documenters inside one another -----------------------------


@dataclass(frozen=True)
class Selected:
    """The members an outer documenter writes, in order.

    Attributes
    ----------
    members : tuple of Subject
        The members.
    missing : tuple of str
        The names ``:members:`` gives that no candidate has.
    """

    members: tuple[Subject, ...]
    missing: tuple[str, ...] = ()


def _allowed(value: Any, names: Iterable[str]) -> bool:
    """Whether an access option allows a candidate of these names."""
    if value is ALL:
        return True
    return bool(value) and any(name in value for name in names)


def _access_passes(options: Options, candidate: Subject) -> bool:
    found = access(candidate.object)
    if found.level == "private":
        return _allowed(options.get("private-members"), candidate.names)
    if found.level == "protected":
        return _allowed(options.get("protected-members"), candidate.names)
    if found.hidden:
        return _allowed(options.get("hidden-members"), candidate.names)
    if found.level == "list":
        value = options.get("access-list-members")
        if value is ALL:
            return True
        written = {name.removeprefix("?") for name in value or ()}
        return any(name in written for name in found.classes)
    return True


def _sorted(
    members: list[Subject], order: str, group: Callable[[Subject], int] | None
) -> list[Subject]:
    def alphabetical(subject: Subject) -> tuple[str, str]:
        return subject.names[0], str(subject.reference)

    if order == "alphabetical":
        return sorted(members, key=alphabetical)
    if order == "groupwise":
        place = group or (lambda _: 0)
        return sorted(
            members, key=lambda subject: (place(subject), alphabetical(subject))
        )
    return members


def select_members(
    documenter: MatDocumenter,
    candidates: Sequence[Subject],
    *,
    documented: Callable[[Subject], bool] | None = None,
    group: Callable[[Subject], int] | None = None,
) -> Selected:
    """Return the candidates the outer documenter writes, in order.

    Parameters
    ----------
    documenter : MatDocumenter
        The outer documenter; its options decide.
    candidates : sequence of Subject
        The members it may write.
    documented : callable or None
        Whether a candidate counts as having help; without it, a help text
        that is not blank.
    group : callable or None
        The place of a candidate for ``groupwise``.

    Returns
    -------
    Selected
        The members, and the names ``:members:`` gives that no candidate has.
    """
    options = documenter.options
    asked = options.get("members")
    if not asked:
        return Selected(())
    excluded = options.get("exclude-members") or set()
    if asked is ALL:
        chosen = list(candidates)
        missing: tuple[str, ...] = ()
    else:
        chosen = [c for c in candidates if any(name in asked for name in c.names)]
        known = {name for candidate in candidates for name in candidate.names}
        missing = tuple(name for name in asked if name not in known)
    chosen = [c for c in chosen if not any(name in excluded for name in c.names)]
    has_help = documented or (lambda subject: bool(subject.object.help_text.strip()))
    undoc = bool(options.get("undoc-members"))
    kept = []
    for candidate in chosen:
        passes = asked is not ALL or _access_passes(options, candidate)
        passes = passes and (undoc or has_help(candidate))
        skip = documenter.env.events.emit_firstresult(
            "autodoc-skip-member",
            documenter.objtype,
            candidate.names[0],
            candidate.object,
            not passes,
            documenter.options,
        )
        if skip is not None:
            passes = not skip
        if passes:
            kept.append(candidate)
    order = options.get("member-order") or documenter.config.autodoc_member_order
    return Selected(tuple(_sorted(kept, order, group)), missing)


def run_inside(
    outer: MatDocumenter,
    documenter: type[MatDocumenter],
    subject: Subject,
    handed_on: Mapping[str, Any] | None = None,
    turned_off: Iterable[str] = (),
) -> None:
    """Write one object into the result of ``outer``.

    Parameters
    ----------
    outer : MatDocumenter
        The documenter it is written inside.
    documenter : type of MatDocumenter
        The documenter of the object.
    subject : Subject
        The object.
    handed_on : mapping or None
        Converted options the outer documenter gives it by name.
    turned_off : iterable of str
        Options whose defaults it does not get, as if ``:no-<option>:`` were
        written at it; those not in its option spec are passed over.
    """
    object_type = subject.object.object_type
    auto = None if object_type is None else documenter.auto_for(object_type)
    spec = documenter.option_spec
    written = {f"{_NEGATION}{name}": None for name in turned_off if name in spec}
    try:
        options = read_options(documenter, outer.config, written, handed_on)
    except ValueError as error:
        # A default of autodoc_default_options that the documenter refuses.
        name = documenter.__name__ if auto is None else f"mat:{auto.name}"
        message = _OPTION_ERROR.format(directive=name) + str(error)
        warn(domain.warning_at("directive", message, *outer.place), error=True)
        return
    bridge = outer.directive
    reporter = bridge.state.document.reporter
    inner_bridge = DocumenterBridge(
        outer.env, reporter, options, bridge.lineno, bridge.state
    )
    inner_bridge.result = bridge.result
    inner = documenter(inner_bridge, subject, auto, outer.indent, place=outer.place)
    inner.generate()


# --- The directive ----------------------------------------------------------


def parse_result(
    directive: SphinxDirective, result: StringList, origin: Origin
) -> list[Node]:
    """Parse what the documenters wrote, recorded at the directive.

    Parameters
    ----------
    directive : SphinxDirective
        The auto directive a person wrote.
    result : StringList
        The lines, each with its own source and line.
    origin : Origin
        The text that was asked for: the key of `embedded`'s refusal.

    Returns
    -------
    list of Node
        The nodes; none for an empty result.
    """
    if not result:
        return []
    source, line = directive.get_source_info()
    with domain.written_at(directive.env, source, line):
        return parse_into(directive.state, result, origin).nodes


class AutoDirective(SphinxDirective):
    """One auto directive of one documenter: ``mat:<Auto.name>``."""

    documenter: ClassVar[type[MatDocumenter]]
    auto: ClassVar[Auto]
    option_spec = DummyOptionSpec()  # pyright: ignore[reportAssignmentType] - every option, as written
    has_content = True
    required_arguments = 1
    final_argument_whitespace = True

    def run(self) -> list[Node]:
        """Find the object, write it and parse what was written."""
        name, args, retann = split_argument(self.arguments[0])
        options = directive_options(self, self.documenter)
        if options is None:
            return []
        subject = find_object(self, name, self.auto)
        if subject is None:
            return []
        reporter = self.state.document.reporter
        bridge = DocumenterBridge(self.env, reporter, options, self.lineno, self.state)
        documenter = self.documenter(
            bridge,
            subject,
            self.auto,
            place=self.get_source_info(),
            args=args,
            retann=retann,
        )
        documenter.generate(more_content=self.content)
        origin = Origin(subject.record.path, help_of=subject.reference)
        return parse_result(self, bridge.result, origin)


def auto_directives(
    documenter: type[MatDocumenter], object_types: Iterable[ObjectType]
) -> dict[str, type[AutoDirective]]:
    """Return one directive class for each auto directive of a documenter.

    Parameters
    ----------
    documenter : type of MatDocumenter
        The documenter.
    object_types : iterable of ObjectType
        The object types of the file types.

    Returns
    -------
    dict of str to type of AutoDirective
        By `Auto.name`.

    Raises
    ------
    ValueError
        For a documenter without an object class, one that does not declare
        ``auto<name>`` of an object type of its class that is no member type,
        and an auto directive that accepts an object type of another class.
    """
    name = documenter.__name__
    object_class = documenter.object_class
    if object_class is None:
        raise ValueError(f"{name} has no object class.")
    own = [t for t in object_types if t.object_class is object_class]
    autos = documenter.autos or tuple(Auto(f"auto{t.name}", (t,)) for t in own)
    declared = {auto.name for auto in autos}
    if len(declared) < len(autos):
        twice = next(
            a.name for i, a in enumerate(autos) if a.name in {b.name for b in autos[:i]}
        )
        raise ValueError(f"{name} declares the auto directive '{twice}' twice.")
    for object_type in own:
        wanted = f"auto{object_type.name}"
        if not object_type.member and wanted not in declared:
            raise ValueError(f"{name} must declare the auto directive '{wanted}'.")
    for auto in autos:
        for object_type in auto.accepts:
            if object_type.object_class is not object_class:
                raise ValueError(
                    f"{name}: '{auto.name}' accepts the object type "
                    f"'{object_type.name}', which has another object class."
                )
    return {
        auto.name: cast(
            type[AutoDirective],
            type(
                f"Auto_{auto.name}",
                (AutoDirective,),
                {"documenter": documenter, "auto": auto},
            ),
        )
        for auto in autos
    }


# --- The three documenters --------------------------------------------------


class FunctionDocumenter(MatDocumenter):
    """A function file: ``mat:autofunction``."""

    object_class = FunctionObject
    member_order = 30
    help_signature = True

    def format_args(self, **kwargs: Any) -> str | None:  # noqa: ARG002  # pyright: ignore[reportIncompatibleMethodOverride] - None: no arguments, as the event gives it
        """Return the names of the inputs in parentheses; `None` without inputs."""
        found = self._subject().object
        inputs = found.signature.inputs if isinstance(found, FunctionObject) else ()
        if not inputs:
            return None
        return f"({', '.join(argument.name for argument in inputs)})"


class ScriptDocumenter(MatDocumenter):
    """A script: ``mat:autoscript``, and ``mat:autodata`` as ``mat:data``."""

    object_class = ScriptObject
    autos = (Auto("autoscript", (SCRIPT,)), Auto("autodata", (SCRIPT,), DATA))


class FileDocumenter(MatDocumenter):
    """A file whose object class is `model.FileObject`."""

    object_class = FileObject


PAGES = Pages((FunctionDocumenter, ScriptDocumenter, FileDocumenter))
"""The page part of the core's documenters of files without members."""
