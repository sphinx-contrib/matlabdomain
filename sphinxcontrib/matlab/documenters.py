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

import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, ClassVar, NamedTuple, cast

from docutils.nodes import Node
from docutils.parsers.rst import directives
from docutils.statemachine import StringList
from sphinx.config import Config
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
from sphinxcontrib.matlab.help_text import Help, HelpContext, Used, follow, render
from sphinxcontrib.matlab.help_text import Options as HelpOptions
from sphinxcontrib.matlab.index import FileRecord
from sphinxcontrib.matlab.model import (
    DATA,
    METHOD,
    SCRIPT,
    STATIC_METHOD,
    FileObject,
    FunctionObject,
    Method,
    Object,
    ObjectType,
    ScriptObject,
    Signature,
    access,
)
from sphinxcontrib.matlab.naming import (
    PathReference,
    ReferenceSyntax,
    is_path,
    member_name,
)
from sphinxcontrib.matlab.reporting import warn
from sphinxcontrib.matlab.resolution import (
    Found,
    InheritedMember,
    NotFound,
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
        The reference it is described under, when that is not `reference`: that of
        an inherited member under the class.
    addressed : bool
        Whether its description has an address. `False` for the inherited one of a
        property and a method of one name when the other has the path.
    """

    reference: PathReference
    object: Object
    record: FileRecord
    owner: PathReference | None = None
    described: PathReference | None = None
    addressed: bool = True

    @property
    def names(self) -> tuple[str, ...]:
        """The texts that name it in the member options; the first sorts it."""
        if self.owner is not None:
            return (self.object.key,)
        file = self.reference.file or ""
        stem = self.reference.stem or file
        return (stem, file)


def _record(project: Project, reference: PathReference) -> FileRecord:
    """Return the index record of the file of ``reference``."""
    return project.index.files[reference]


_NOT_FOUND = "don't know which object to document for {argument!r} ({advice})"
_ADVICE = 'use a MATLAB name, a path reference, or a "mat:currentfolder" directive'
_NOT_FOUND_NO_ROOT = (
    "don't know which object to document for {argument!r}: "
    "matlab_src_code_project_root is not set, so the project has no files"
)


def _warn_at(directive: SphinxDirective, subtype: str, message: str) -> None:
    warn(domain.warning_at(subtype, message, *directive.get_source_info()))


def not_found(directive: SphinxDirective, name: str, auto: Auto) -> None:
    """Warn ``mat.not_found`` at an auto directive whose argument names nothing.

    The warning has the hint of `domain.hint` when there is one.

    Parameters
    ----------
    directive : SphinxDirective
        The auto directive a person wrote.
    name : str
        Its argument without a signature.
    auto : Auto
        What the directive documents: the hint is for one that takes this.
    """
    env = directive.env
    text = unicodedata.normalize("NFC", name)
    here = replace(domain.context(env)[0], accepts=frozenset(auto.accepts))
    message = domain.hint(env, text, here, declared=True)
    if message is None:
        root = domain.of(env).settings.root
        message = _NOT_FOUND if root is not None else _NOT_FOUND_NO_ROOT
        message = message.format(argument=name, advice=_ADVICE)
    _warn_at(directive, "not_found", message)


def _cannot_document(
    directive: SphinxDirective, auto: Auto, reference: PathReference, label: str
) -> None:
    labels = " or ".join(object_type.label for object_type in auto.accepts)
    message = (
        f"mat:{auto.name} cannot document {reference}, whose object type is "
        f"{label}, not {labels}"
    )
    _warn_at(directive, "directive", message)


def _is_accepted(
    directive: SphinxDirective, auto: Auto, reference: PathReference, member: Object
) -> bool:
    """Whether an auto directive documents the type of a member; warn if not."""
    if member.object_type in auto.accepts:
        return True
    label = member.object_type.label if member.object_type else "unknown"
    _cannot_document(directive, auto, reference, label)
    return False


_INHERITED = (
    "{name!r} is a member that {file} inherits, and mat:{auto} documents a member "
    "by the class that declares it; write {write}"
)


def _inherited(directive: SphinxDirective, name: str, auto: Auto, found: Found) -> None:
    """Warn for a member that its class only inherits, and say what to write.

    That is the MATLAB name of the member in the class that declares it, or its
    path where the name does not find it.
    """
    env = directive.env
    declared = cast(InheritedMember, found.inherited).declared
    member = cast(Object, domain.of(env).objects.member(declared))
    if not _is_accepted(directive, auto, found.reference, member):
        return
    here = replace(domain.context(env)[0], accepts=frozenset(auto.accepts))
    write = domain.name_of_declared(env, found, here)
    file = found.entry.reference
    message = _INHERITED.format(name=name, file=file, auto=auto.name, write=write)
    _warn_at(directive, "directive", message)


def _member_subject(
    directive: SphinxDirective, name: str, auto: Auto, found: Found
) -> Subject | None:
    """Return the member that ``found`` names, or warn and give `None`."""
    env = directive.env
    project = domain.of(env)
    file = found.entry.reference
    domain.load(env, file)
    if found.inherited is not None:
        _inherited(directive, name, auto, found)
        return None
    reference = found.reference
    member = project.objects.member(reference)
    if member is None:
        not_found(directive, name, auto)
        return None
    if not _is_accepted(directive, auto, reference, member):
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
            not_found(directive, name, auto)
            return None
        domain.load(env, entry.reference)
        record = _record(project, entry.reference)
        return Subject(entry.reference, written.empty(), record)
    if other.member is not None:
        return _member_subject(directive, name, auto, other)
    object_type = cast(ObjectType, entry.object_type)
    _cannot_document(directive, auto, entry.reference, object_type.label)
    return None


def find_object(directive: SphinxDirective, name: str, auto: Auto) -> Subject | None:
    """Return the object an auto directive's argument names, or warn.

    Parameters
    ----------
    directive : SphinxDirective
        The auto directive a person wrote.
    name : str
        The argument without a signature.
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
    here, file = domain.context(env)
    context = replace(here, accepts=frozenset(auto.accepts))
    result = domain.look_up(env, name, context)
    found = result if isinstance(result, Found) else result.other
    if found is not None and (
        message := domain.shadowed_message(env, name, found, context, file)
    ):
        _warn_at(directive, "shadowed", message)
    if isinstance(result, NotFound):
        other = result.other
        if other is not None and not (
            # A class folder: its class is the hint.
            other.entry.is_folder and is_path(name) and domain.hint(env, name, context)
        ):
            return _unclassified(directive, name, auto, other)
        if not domain.is_readable(name, project.file_types.syntax()):
            _warn_at(directive, "directive", domain.no_path(name, auto.accepts))
        else:
            not_found(directive, name, auto)
        return None
    if result.member is not None:
        return _member_subject(directive, name, auto, result)
    reference = result.entry.reference
    loaded = domain.load(env, reference)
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
        Sphinx's config: ``autodoc_default_options``, and
        ``matlab_inherited_members``, which gives ``inherited-members`` to a
        documenter that has the option and is given neither it nor its negation.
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
    if (
        config.matlab_inherited_members
        and "inherited-members" in spec
        and "inherited-members" not in replaced
        and "inherited-members" not in config.autodoc_default_options
    ):
        defaults["inherited-members"] = None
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
    for name, value in (handed_on or {}).items():
        if name in spec:
            options[name] = value
    return options


def split_argument(argument: str, syntax: ReferenceSyntax) -> domain.SplitSignature:
    """Split an auto directive's argument into a name and a signature.

    Parameters
    ----------
    argument : str
        Optionally the outputs and ``=``, then a path or a MATLAB name, then
        optionally ``(arguments)``, whose parentheses pair up.
    syntax : ReferenceSyntax
        The reference syntax of the project's file types.

    Returns
    -------
    domain.SplitSignature
        The parts. An argument that does not have that form is all name.
    """
    split = domain.split_signature(argument, syntax)
    return split or domain.SplitSignature(argument.strip())


_OPTION_ERROR = "An option to {directive} is either unknown or has an invalid value: "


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
    return options


# --- The documenter ---------------------------------------------------------

_RETURNED = (
    "a handler of autodoc-process-signature returned {text!r} as the outputs of "
    "{reference}; only a function or a method has outputs, such as [a, b]. It is "
    "left out"
)


class MatDocumenter(Documenter):
    """The base of every documenter of the package and of a file type.

    A documenter of a file type sets the class attributes and overrides
    `format_args`, `format_outputs`, `flags`, `annotation`, `lead`, `help`
    and `document_members` as it needs, and nothing else.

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
    args, outputs : str or None
        The signature given in the directive.
    """

    domain: ClassVar[str] = "mat"
    object_class: ClassVar[type[Object] | None] = None
    described_by: ClassVar[type[ObjectDirective]] = ObjectDirective
    autos: ClassVar[tuple[Auto, ...]] = ()
    option_spec: ClassVar[Mapping[str, Callable[[Any], Any]]] = BASE_OPTIONS  # pyright: ignore[reportIncompatibleVariableOverride] - docutils' option spec, read only
    member_order: ClassVar[int] = 0

    def __init__(
        self,
        directive: DocumenterBridge,
        subject: Subject | None,
        auto: Auto | None,
        indent: str = "",
        *,
        place: tuple[str | None, int | None],
        args: str | None = None,
        outputs: str | None = None,
    ) -> None:
        name = "" if subject is None else str(subject.reference)
        super().__init__(directive, name, indent)
        self.subject = subject
        self.auto = auto
        self.place = place
        self.project = domain.of(self.env)
        self.args = args
        self.outputs = outputs
        self.fullname = name
        self.object = None if subject is None else subject.object
        written = self._written_type()
        if written is not None:
            # As Sphinx's autodoc, the events call a static method a "method".
            event_type = METHOD if written == STATIC_METHOD else written
            self.objtype = event_type.name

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

    def format_outputs(self) -> str | None:
        """Return the outputs read from the object, as ``[a, b]``; `None` for none."""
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
        signature = self.format_signature()
        self.add_directive_header(signature)
        self.add_line("", self.get_sourcename())
        outer = self.indent
        self.indent += self.content_indent
        try:
            for line in self.lead():
                self.write(line)
            for help in self.help():
                self._add_help(help)
            self.add_content(more_content)
            self.document_members()
        finally:
            self.indent = outer

    def format_name(self) -> str:
        """Return the name the description directive is written with."""
        subject = self._subject()
        # An inherited method of a method file is a member only as described.
        under = subject.described or subject.reference
        if under.member is None:
            name = subject.record.matlab_name
        else:
            file = under.parent
            entry = None if file is None else self.project.index.files.get(file)
            owner = None if entry is None else entry.matlab_name
            name = (
                None
                if owner is None
                else member_name(owner, under.member, under.separator)
            )
        return name if name is not None else str(under)

    def format_signature(self, **kwargs: Any) -> str:  # noqa: ARG002 - Sphinx's
        """Return the signature, after ``autodoc-process-signature``.

        It is ``[a, b] = name(x, y)``. The arguments are those given, in
        parentheses, else `format_args`'s. The outputs are those given, else
        `format_outputs`'s when no arguments are given: a signature written with
        them is shown as written.
        """
        outputs = self.outputs
        if self.args is not None:
            args = f"({self.args})"
        else:
            args = self.format_args()
            outputs = self.format_outputs() if outputs is None else outputs
        result = self.env.events.emit_firstresult(
            "autodoc-process-signature",
            self.objtype,
            self.fullname,
            self.object,
            self.options,
            args,
            outputs or None,
        )
        if result:
            args, returned = result
            outputs = self._returned(returned) if returned else None
        call = f"{self.format_name()}{args or ''}"
        return f"{outputs} = {call}" if outputs else call

    def _returned(self, text: str) -> str | None:
        """Return the outputs that an event handler gave, or warn."""
        written = self._written_type()
        outputs = domain.read_outputs(text)
        if outputs is None or written is None or not written.parentheses:
            self.warn("directive", _RETURNED.format(text=text, reference=self.fullname))
            return None
        return outputs

    def add_directive_header(self, sig: str) -> None:
        """Write the description directive and its options."""
        subject = self._subject()
        written = self._written_type()
        name = self.objtype if written is None else written.name
        source = self.get_sourcename()
        self.add_line("", source)
        self.add_line(f".. mat:{name}:: {sig}", source)
        no_index = self.options.get("no-index") or self.options.get("noindex")
        if no_index or not subject.addressed:
            self.add_line("   :no-index:", source)
        described = subject.described or subject.reference
        self.add_line(f"   :reference: {described}", source)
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
            tab_width=self.directive.state.document.settings.tab_width,
        )
        project = self.project
        context = self._context()
        rendered = render(
            help, options, project.index.names(project.file_types), context
        )
        self._warn_used(rendered.used, context)
        if rendered.looked_up:
            project.records.note_lookup(self.env.docname)
        before = list(rendered.lines)
        after = list(self.process_doc([list(before)]))
        origin = self._origin(follow(before, rendered.line_of, after))
        source = origin.source
        domain.note_quiet_roles(self.env, source, rendered.quiet)
        for index, line in enumerate(after):
            self.add_line(line, source, origin.line(index) - 1)

    def _warn_used(self, used: Iterable[Used], context: HelpContext) -> None:
        """Warn for the names that shadow a file, and for those off the path."""
        file, here = self._subject().record.reference, context.lookup
        for each in used:
            if each.found is None:
                subtype = "off_path"
                message = domain.off_path_message(
                    self.env, each.name, here, file, context.members, each.readings
                )
            else:
                subtype = "shadowed"
                message = domain.shadowed_message(
                    self.env, each.name, each.found, here, file
                )
            if message is not None:
                domain.note_text_warning(self.env, subtype, message, file, each.line)

    def _context(self) -> HelpContext:
        subject = self._subject()
        reference = subject.reference
        object_type = subject.object.object_type
        if subject.owner is not None:
            current_class: PathReference | None = subject.owner
        elif object_type is not None and object_type.has_members:
            current_class = reference
        else:
            current_class = None
        lookup = replace(
            self.project.index.text_context(subject.record.reference),
            current_class=current_class,
            accepts=frozenset(self.project.file_types.object_types()),
        )

        def member(member_reference: PathReference) -> Object | None:
            # A member the class inherits is described under it, as a role finds.
            return domain.find_member(self.env, member_reference)

        return HelpContext(
            reference=reference,
            lookup=lookup,
            member=member,
            members=domain.members_of(self.env),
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
        syntax = domain.of(self.env).file_types.syntax()
        split = split_argument(self.arguments[0], syntax)
        options = directive_options(self, self.documenter)
        if options is None:
            return []
        written = (self.auto.writes,) if self.auto.writes else self.auto.accepts
        if split.outputs is not None and not any(t.parentheses for t in written):
            # Such as ``level = 1`` for a property: what follows is no name.
            message = cast(str, domain.signature_problem(split, written[0]))
            _warn_at(self, "directive", message)
            return []
        subject = find_object(self, split.name, self.auto)
        if subject is None:
            return []
        object_type = cast(ObjectType, self.auto.writes or subject.object.object_type)
        if message := domain.signature_problem(split, object_type):
            _warn_at(self, "directive", message)
        reporter = self.state.document.reporter
        bridge = DocumenterBridge(self.env, reporter, options, self.lineno, self.state)
        documenter = self.documenter(
            bridge,
            subject,
            self.auto,
            place=self.get_source_info(),
            args=split.arguments,
            outputs=split.outputs if object_type.parentheses else None,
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


def outputs_text(signature: Signature) -> str | None:
    """Return the outputs as the declaration line writes them; `None` for none.

    Parameters
    ----------
    signature : Signature
        That of a function or a method.

    Returns
    -------
    str or None
        ``r``, or ``[r]`` when the line has it in brackets, or ``[a, b]``.
    """
    names = ", ".join(argument.name for argument in signature.outputs)
    if not names:
        return None
    brackets = signature.brackets or len(signature.outputs) > 1
    return f"[{names}]" if brackets else names


class FunctionDocumenter(MatDocumenter):
    """A function file: ``mat:autofunction``."""

    object_class = FunctionObject
    member_order = 30

    def format_args(self, **kwargs: Any) -> str | None:  # noqa: ARG002  # pyright: ignore[reportIncompatibleMethodOverride] - None: no arguments, as the event gives it
        """Return the names of the inputs in parentheses; `None` without inputs."""
        found = self._subject().object
        inputs = found.signature.inputs if isinstance(found, FunctionObject) else ()
        if not inputs:
            return None
        return f"({', '.join(argument.name for argument in inputs)})"

    def format_outputs(self) -> str | None:
        """Return the outputs, as the ``function`` line writes them."""
        found = self._subject().object
        return (
            outputs_text(found.signature) if isinstance(found, FunctionObject) else None
        )


class ScriptDocumenter(MatDocumenter):
    """A script: ``mat:autoscript``, and ``mat:autodata`` as ``mat:data``."""

    object_class = ScriptObject
    autos = (Auto("autoscript", (SCRIPT,)), Auto("autodata", (SCRIPT,), DATA))


class FileDocumenter(MatDocumenter):
    """A file whose object class is `model.FileObject`."""

    object_class = FileObject


PAGES = Pages((FunctionDocumenter, ScriptDocumenter, FileDocumenter))
"""The page part of the core's documenters of files without members."""
