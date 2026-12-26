"""``class_documenters``: the documenters of a class and of its members.

A class page shows more than a file's help text: the attribute words, the line
of superclasses, the class signature, the members in summary sections, the
members a class inherits, and what stands after a property's name. This module
writes those, against `documenters` as a file type's page module is: each
documenter sets the class attributes and overrides `format_args`,
`format_outputs`, `flags`, `annotation`, `lead`, `help` and
`document_members`, and nothing else.

Who may use a member is `model.access`' rule and the filter is
`documenters.select_members`'; the access attributes are read here only
for a property's flag ``read-only``. The module keeps no
state, and names no file type and no extension.
"""

from collections.abc import Callable, Mapping
from typing import Any, cast

from docutils.parsers.rst import directives
from sphinx import addnodes
from sphinx.addnodes import desc_signature
from sphinx.application import Sphinx
from sphinx.config import Config
from sphinx.locale import _

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.documenters import (
    BASE_OPTIONS,
    MEMBER_OPTIONS,
    Auto,
    Callback,
    MatDocumenter,
    Pages,
    Subject,
    outputs_text,
    read_help_signature,
    run_inside,
    select_members,
)
from sphinxcontrib.matlab.domain import ObjectDirective
from sphinxcontrib.matlab.help_text import Help, link_role
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    METHOD,
    STATIC_METHOD,
    AttributeMember,
    Attributes,
    AttributeValue,
    ClassObject,
    EnumerationMember,
    Event,
    Method,
    Object,
    ProjectWarning,
    Property,
)
from sphinxcontrib.matlab.naming import PathReference
from sphinxcontrib.matlab.objects import Superclass
from sphinxcontrib.matlab.reporting import warn
from sphinxcontrib.matlab.resolution import Found

# --- The hand-written directives with their flags ---------------------------


class ClassDirective(ObjectDirective):
    """``mat:class``, with the flags ``abstract`` and ``sealed``.

    A class has an entry in the table of contents of its page, under the
    section it stands in, as Sphinx gives one to a Python class.
    """

    flags = ("abstract", "sealed")
    _by_path = False

    def handle_signature(
        self, sig: str, signode: desc_signature
    ) -> tuple[PathReference, str]:
        """Show the signature, and note whether the class is shown by its path."""
        reference, shown = super().handle_signature(sig, signode)
        self._by_path = self._found[reference].matlab_name is None
        return reference, shown

    def _object_hierarchy_parts(self, sig_node: desc_signature) -> tuple[str, ...]:
        """Return the parts of the shown name: ``("geom", "Circle")``.

        A class shown by its path reference has one part, the path, whose dots
        are not separators.
        """
        shown = "".join(
            node.astext()
            for node in sig_node.findall(
                lambda node: isinstance(
                    node, addnodes.desc_addname | addnodes.desc_name
                )
            )
        )
        if self._by_path:
            return (shown,)
        return tuple(part for part in shown.split(".") if part)

    def _toc_entry_name(self, sig_node: desc_signature) -> str:
        """Return the class's name, with its namespace when the config says ``all``."""
        parts = sig_node["_toc_parts"]
        if self.config.toc_object_entries_show_parents == "all":
            return ".".join(parts)
        return ".".join(parts[-1:])


class MethodDirective(ObjectDirective):
    """``mat:method`` and ``mat:staticmethod``, with ``abstract`` and ``sealed``."""

    flags = ("abstract", "sealed")


class AttributeDirective(ObjectDirective):
    """``mat:attribute``, with four flags.

    ``abstract``, ``constant``, ``dependent`` and ``read-only``.
    """

    flags = ("abstract", "constant", "dependent", "read-only")


# --- Shared by the documenters ----------------------------------------------

_SELF = ("obj", "self")
_STATIC_GROUP = 49


def _true(attributes: Attributes, *names: str) -> tuple[str, ...]:
    """Return the flag of each ``(flag, attribute)`` name pair that is true."""
    return tuple(
        flag
        for flag, name in zip(names[::2], names[1::2], strict=True)
        if attributes.get(name) is True
    )


def _class_link(documenter: MatDocumenter, name: str, reference: PathReference) -> str:
    """Return the role that links to a class of the project.

    The text is the class's MATLAB name, or the text of its reference when it
    has none.
    """
    record = documenter.project.index.files.get(reference)
    shown = record.matlab_name if record is not None else None
    return link_role("class", shown or name, str(reference))


def _constructor(class_object: Object, reference: PathReference) -> Method | None:
    """Return the method whose key is the stem of the class file, or `None`."""
    return next(
        (
            member
            for member in class_object.members
            if isinstance(member, Method) and member.key == reference.stem
        ),
        None,
    )


def _lines_in(member: Object, class_file: PathReference) -> PathReference:
    """Return the file a member's lines are in: its method file, or its class's."""
    if isinstance(member, Method) and member.file is not None:
        return member.file
    return class_file


def _arguments(method: Method, *, keep_self: bool) -> str | None:
    """Return the names of a method's inputs in parentheses; `None` for none.

    A first input named ``obj`` or ``self`` is left out unless ``keep_self``.
    """
    names = [argument.name for argument in method.signature.inputs]
    if names and names[0] in _SELF and not keep_self:
        names = names[1:]
    return f"({', '.join(names)})" if names else None


# --- The class --------------------------------------------------------------

_SECTIONS = (
    "Constructor Summary",
    "Property Summary",
    "Enumeration Values",
    "Method Summary",
    "Event Summary",
)
_NOT_A_MEMBER = "missing attribute {name} in object {reference}"


class ClassDocumenter(MatDocumenter):
    """A class file: ``mat:autoclass``, with its members in sections."""

    object_class = ClassObject
    described_by = ClassDirective
    option_spec = MEMBER_OPTIONS  # pyright: ignore[reportAssignmentType] - a mapping, read only
    member_order = 20

    def _class(self) -> ClassObject:
        subject = self._subject()
        found = subject.object
        # find_object gives a class documenter only objects of a class type.
        assert isinstance(found, ClassObject)
        return found

    def _constructor(self) -> Method | None:
        return _constructor(self._class(), self._subject().reference)

    def _constructor_help(self) -> tuple[Help, tuple[str | None, str | None] | None]:
        """Return the constructor's help, and the signature its first line gives.

        With ``autodoc_docstring_signature`` a first line that is a signature
        is taken out of the help text.
        """
        constructor = self._constructor()
        if constructor is None:
            return Help(""), None
        help = Help(constructor.help_text, constructor.help_line)
        if not self.config.autodoc_docstring_signature:
            return help, None
        read = read_help_signature(help, constructor.key)
        if read is None:
            return help, None
        arguments, returns, rest = read
        return rest, (arguments, returns)

    def format_args(self, **kwargs: Any) -> str | None:  # noqa: ARG002  # pyright: ignore[reportIncompatibleMethodOverride] - None: no arguments, as the event gives it
        """Return the constructor's arguments with ``matlab_class_signature``."""
        constructor = self._constructor()
        if constructor is None or not self.config.matlab_class_signature:
            return None
        _, read = self._constructor_help()
        if read is not None and read[0] is not None:
            return f"({read[0]})"
        # A class's object type has no parentheses of its own: keep them here.
        return _arguments(constructor, keep_self=True) or "()"

    def flags(self) -> tuple[str, ...]:
        """Return ``abstract`` and ``sealed`` from the class's attributes."""
        return _true(
            self._class().attributes, "abstract", "Abstract", "sealed", "Sealed"
        )

    def lead(self) -> tuple[str, ...]:
        """Return the line of superclasses, with ``show-inheritance``.

        The page looks superclasses up with ``inherited-members`` too, so both
        give the warnings of their names.
        """
        shown = self.options.get("show-inheritance")
        if not shown and "inherited-members" not in self.options:
            return ()
        reference = self._subject().reference
        objects = self.project.objects
        links = [self._superclass(each) for each in objects.superclasses(reference)]
        if "inherited-members" in self.options:
            stop = self.options["inherited-members"]
            for above in objects.inherited(reference, stop).classes:
                for superclass in objects.superclasses(above):
                    self._warn_superclass(above, superclass)
        if not shown or not links:
            return ()
        return (f"{_('Bases:')} {', '.join(links)}", "")

    def _superclass(self, superclass: Superclass) -> str:
        """Return the link to a superclass, and warn for its name.

        A name that finds nothing may be a class of another project. One that
        finds a file that is no class is no link: MATLAB refuses it.
        """
        name = superclass.name
        warned = self._warn_superclass(self._subject().reference, superclass)
        if superclass.reference is not None:
            return _class_link(self, name, superclass.reference)
        project = superclass.found is not None or warned
        project = project or self._found_otherwise(name)
        return f":mat:class:`{'!' if project else ''}{name}`"

    def _warn_superclass(self, file: PathReference, superclass: Superclass) -> bool:
        """Warn for the name of a superclass in a class's file; whether it did."""
        name, found = superclass.name, superclass.found
        here = self.project.index.text_context(file)
        if found is None:
            subtype = "off_path"
            message = domain.off_path_message(
                self.env, name, here, file, superclass=True
            )
        else:
            subtype = "shadowed"
            message = domain.shadowed_message(self.env, name, found, here, file)
        if message is None:
            return False
        made = cast(Object, domain.load(self.env, file).object)  # it has superclasses
        domain.note_text_warning(self.env, subtype, message, file, made.line)
        return True

    def _found_otherwise(self, name: str) -> bool:
        """Whether a role would find a name that is no superclass.

        Such as a class of the same namespace, or a member of the class.
        """
        context = self._context().lookup
        result = domain.look_up(self.env, name, context)
        return isinstance(result, Found) or result.other is not None

    def help(self) -> tuple[Help, ...]:
        """Return the help texts by Sphinx's ``autoclass_content``."""
        found = self._class()
        own = Help(found.help_text, found.help_line)
        content = self.config.autoclass_content
        if content not in ("both", "init"):
            return (own,)
        constructor, _ = self._constructor_help()
        if content == "both":
            return (own, constructor)
        return (constructor,) if constructor.text.strip() else (own,)

    def _candidates(self) -> list[Subject]:
        """Return the class's own members, then those it inherits."""
        subject = self._subject()
        reference = subject.reference
        files, objects = self.project.index.files, self.project.objects
        candidates = [
            Subject(
                objects.reference_of(reference, member),
                member,
                files[_lines_in(member, reference)],
                owner=reference,
            )
            for member in self._class().members
        ]
        if "inherited-members" not in self.options:
            return candidates
        stop = self.options["inherited-members"]
        inheritance = objects.inherited(reference, stop)
        # The path of a member depends on the superclasses beyond ``stop`` too.
        for superclass in objects.inherited(reference).classes:
            domain.load(self.env, superclass)
        for warning in inheritance.warnings:
            domain.note_text_warning(
                self.env, warning.subtype, warning.message, reference, warning.line
            )
        for inherited in inheritance.members:
            member, owner = inherited.member, inherited.owner
            candidates.append(
                Subject(
                    objects.reference_of(owner, member),
                    member,
                    files[_lines_in(member, owner)],
                    owner=owner,
                    described=inherited.reference,
                )
            )
        return candidates

    def _section(self, candidate: Subject) -> int | None:
        """Return the index of a member's section; `None` for none."""
        member = candidate.object
        if isinstance(member, Method):
            constructor = (
                candidate.described is None
                and member.key == self._subject().reference.stem
            )
            if not constructor:
                return 3
            if self.config.autoclass_content in ("both", "init"):
                return None
            return 0
        if isinstance(member, Property):
            return 1
        if isinstance(member, EnumerationMember):
            return 2
        return 4 if isinstance(member, Event) else None

    def document_members(self, all_members: bool = False) -> None:  # noqa: ARG002 - Sphinx's
        """Write the selected members in their sections."""
        selected = select_members(
            self,
            self._candidates(),
            documented=lambda subject: (
                bool(subject.object.help_text.strip())
                or isinstance(subject.object, EnumerationMember)
            ),
            group=_group,
        )
        for name in selected.missing:
            reference = self._subject().reference
            self.warn("not_found", _NOT_A_MEMBER.format(name=name, reference=reference))
        sections: list[list[Subject]] = [[] for _ in _SECTIONS]
        for member in selected.members:
            place = self._section(member)
            if place is not None:
                sections[place].append(member)
        if not any(sections):
            return
        no_index = self.options.get("no-index") or self.options.get("noindex")
        handed_on = {"no-index": True} if no_index else None
        outer = self.indent
        try:
            self.write("")
            self.write(".. container:: members")
            self.write("")
            self.indent += self.content_indent
            for title, members in zip(_SECTIONS, sections, strict=True):
                if not members:
                    continue
                self.write(title)
                self.indent += self.content_indent
                # A comment, so that the definition is there before a member.
                self.write("..")
                for member in members:
                    run_inside(self, _documenter(member.object), member, handed_on)
                self.indent = self.indent[: -len(self.content_indent)]
        finally:
            self.indent = outer


# --- The members ------------------------------------------------------------


class _MemberDocumenter(MatDocumenter):
    """What the documenters of members share: the line of an inherited one."""

    def lead(self) -> tuple[str, ...]:
        """Return ``Inherited from <link>.`` for an inherited member."""
        subject = self._subject()
        owner = subject.owner
        if subject.described is None or owner is None:
            return ()
        link = _class_link(self, str(owner), owner)
        return (_("Inherited from %s.") % link, "")


class MethodDocumenter(_MemberDocumenter):
    """A method or a static method: ``mat:automethod``."""

    object_class = Method
    described_by = MethodDirective
    autos = (Auto("automethod", (METHOD, STATIC_METHOD)),)
    member_order = 50
    help_signature = True

    def _method(self) -> Method:
        found = self._subject().object
        assert isinstance(found, Method)
        return found

    def format_args(self, **kwargs: Any) -> str | None:  # noqa: ARG002  # pyright: ignore[reportIncompatibleMethodOverride] - None: no arguments, as the event gives it
        """Return the inputs; ``obj`` or ``self`` first is left out of a method."""
        subject = self._subject()
        method = self._method()
        owner = subject.owner
        constructor = owner is not None and method.key == owner.stem
        static = method.object_type == STATIC_METHOD
        return _arguments(method, keep_self=constructor or static)

    def format_outputs(self) -> str | None:
        """Return the outputs, as the declaration line writes them."""
        return outputs_text(self._method().signature)

    def flags(self) -> tuple[str, ...]:
        """Return ``abstract`` and ``sealed`` from its ``methods`` block."""
        attributes = self._method().attributes
        return _true(attributes, "abstract", "Abstract", "sealed", "Sealed")


def _given(attributes: Attributes, name: str) -> AttributeValue:
    """Return the value of ``name``, else of ``Access``; texts as words.

    An empty list of classes is ``private``, as `model.access` reads it.
    """
    for given in (name, "Access"):
        if attributes.has(given):
            value = attributes.get(given)
            if value == ():
                return "private"
            return attributes.word(given) if isinstance(value, str) else value
    return None


def _read_only(attributes: Attributes) -> bool:
    """Return whether a property of these attributes is read-only.

    It is when it is not ``Constant``, its set access (``SetAccess``, else
    ``Access``) is given and is not ``public``, and differs from its get
    access (``GetAccess``, else ``Access``), which is ``public`` when it is
    not given.

    Parameters
    ----------
    attributes : Attributes
        Those of the property's ``properties`` block.

    Returns
    -------
    bool
        Whether it is read-only.
    """
    if attributes.get("Constant") is True:
        return False
    set_access = _given(attributes, "SetAccess")
    if set_access is None or set_access == "public":
        return False
    get_access = _given(attributes, "GetAccess")
    return set_access != ("public" if get_access is None else get_access)


def _default(text: str) -> str:
    """Return a default, over several lines shortened to its ends."""
    lines = text.split("\n")
    if len(lines) == 1:
        return text
    return f"{lines[0].strip()} ... {lines[-1].strip()}"


def _annotation_option(argument: str | None) -> str:
    """Convert ``:annotation:``: its text; ``""`` without a value."""
    return directives.unchanged(argument)


_ANNOTATION_OPTIONS: Mapping[str, Callable[[Any], Any]] = {
    **BASE_OPTIONS,
    "annotation": _annotation_option,
}


class AttributeDocumenter(_MemberDocumenter):
    """A property or an enumeration member: ``mat:autoattribute``, ``mat:autoenum``."""

    object_class = AttributeMember
    described_by = AttributeDirective
    autos = (Auto("autoattribute", (ATTRIBUTE,)), Auto("autoenum", (ATTRIBUTE,)))
    option_spec = _ANNOTATION_OPTIONS  # pyright: ignore[reportAssignmentType] - a mapping, read only
    member_order = 60

    def flags(self) -> tuple[str, ...]:
        """Return the flags of a property; an enumeration member has none."""
        found = self._subject().object
        if not isinstance(found, Property):
            return ()
        attributes = found.attributes
        flags = _true(
            attributes,
            "abstract",
            "Abstract",
            "constant",
            "Constant",
            "dependent",
            "Dependent",
        )
        return (*flags, "read-only") if _read_only(attributes) else flags

    def annotation(self) -> str | None:
        """Return the specification and default, or the option's text."""
        if "annotation" in self.options:
            written = self.options["annotation"]
            return f"= {written}" if written else None
        found = self._subject().object
        show_default = self.config.matlab_show_property_default_value
        if isinstance(found, EnumerationMember):
            if show_default and found.arguments:
                return f"({', '.join(found.arguments)})"
            return None
        if not isinstance(found, Property):  # pragma: no cover - two member classes
            return None
        parts = []
        if self.config.matlab_show_property_specs:
            if found.size:
                parts.append(f"({','.join(found.size)})")
            if found.type:
                parts.append(found.type)
            if found.validators:
                parts.append(f"{{{','.join(found.validators)}}}")
        if show_default and found.default:
            parts.append(f"= {_default(found.default)}")
        return " ".join(parts) or None


class EventDocumenter(_MemberDocumenter):
    """An event: ``mat:autoevent``."""

    object_class = Event
    member_order = 70


def _documenter(member: Object) -> type[MatDocumenter]:
    """Return the documenter of a member's object class."""
    if isinstance(member, Method):
        return MethodDocumenter
    if isinstance(member, AttributeMember):
        return AttributeDocumenter
    return EventDocumenter


def _group(subject: Subject) -> int:
    """Return the place of a member for ``groupwise``."""
    if subject.object.object_type == STATIC_METHOD:
        return _STATIC_GROUP
    return _documenter(subject.object).member_order


# --- The callback -----------------------------------------------------------

_INHERITED_DEFAULT = (
    "autodoc_default_options sets inherited-members, which needs "
    "matlab_inherited_members = True in conf.py; the inherited members are "
    "left out"
)


def check_inherited_members(app: Sphinx, config: Config) -> None:  # noqa: ARG001 - Sphinx's
    """Warn once when the defaults ask for inherited members the setting forbids.

    Parameters
    ----------
    app : Sphinx
        The application.
    config : Config
        Its config, after ``config-inited``.
    """
    defaults = dict(config.autodoc_default_options)
    if config.matlab_inherited_members:
        return
    if defaults.get("inherited-members", False) is not False:
        warn(ProjectWarning("directive", _INHERITED_DEFAULT))


PAGES = Pages(
    (ClassDocumenter, MethodDocumenter, AttributeDocumenter, EventDocumenter),
    (Callback("config-inited", check_inherited_members),),
)
"""The page part of the core's documenters of a class and its members."""
