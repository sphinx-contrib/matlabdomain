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

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import suppress
from html import escape
from typing import Any, ClassVar, NamedTuple, Self, TypeVar, cast

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx import addnodes
from sphinx.addnodes import desc_signature
from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.errors import NoUri
from sphinx.locale import _
from sphinx.transforms.post_transforms import SphinxPostTransform
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import make_refnode

from sphinxcontrib.matlab import domain
from sphinxcontrib.matlab.documenters import (
    BASE_OPTIONS,
    MEMBER_OPTIONS,
    Auto,
    MatDocumenter,
    Pages,
    Subject,
    outputs_text,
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
    Property,
)
from sphinxcontrib.matlab.naming import PathReference
from sphinxcontrib.matlab.objects import Superclass
from sphinxcontrib.matlab.page_records import Described
from sphinxcontrib.matlab.resolution import Found

_T = TypeVar("_T")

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


# --- The inherited list -----------------------------------------------------

INHERITED_LIST = "inheritedlist"
"""The directive that a class documenter writes for the list; not for a page."""
_INHERITED_SECTION = "Inherited Members"
_LISTS = "mat:inherited_lists"


class _Line(NamedTuple):
    """The line of one superclass: what every class with the same line shares."""

    owner: str
    """The path of the superclass."""
    name: str
    members: tuple[tuple[str, str], ...]
    """The text of each member and its path in the superclass."""


class _ShownList(NamedTuple):
    """The inherited list of one class."""

    heir: str
    """How the path of a member of the class starts: ``/Boiler.m.``."""
    lines: tuple[_Line, ...]
    beside: frozenset[str]
    """The paths of the members whose path under the class is another's."""


class inherited_line(nodes.General, nodes.Element):
    """One line of an inherited list, until a page is written.

    A class with many superclasses inherits hundreds of members, so a line is one
    node that holds what it shows, and no name in it is looked up by its text.
    """


class InheritedList(SphinxDirective):
    """The lines that a class documenter left for this place of the page."""

    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        """Return one node for each line."""
        lists: list[_ShownList | None] = self.env.temp_data.get(_LISTS) or []
        number = self.arguments[0]
        known = number.isdecimal() and int(number) < len(lists)
        shown = lists[int(number)] if known else None
        # Only a class documenter writes the directive, once for each list.
        if shown is None:
            raise self.error(f"{self.name} is not for a page.")
        lists[int(number)] = None
        return [
            inherited_line("", line=line, heir=shown.heir, beside=shown.beside)
            for line in shown.lines
        ]


class _Name(NamedTuple):
    """One name of a line, with the description it links to."""

    text: str
    described: Described | None


class _Links:
    """What the names of the inherited lists link to, for one state of the pages."""

    def __init__(self, descriptions: Mapping[str, Described]) -> None:
        self.descriptions = descriptions
        self._made: dict[_Line, tuple[_Name, ...]] = {}
        self._html: dict[_Line, _Html] = {}

    def names(self, node: inherited_line) -> tuple[tuple[_Name, ...], bool]:
        """Return the names of a line, and whether other classes share them.

        A name links to the member under the class when a page describes it there,
        else to that in the superclass, else it is text.
        """
        line: _Line = node["line"]
        names = self._made.get(line)
        if names is None:
            find = self.descriptions.get
            names = self._made[line] = (
                _Name(line.name, find(line.owner)),
                *(_Name(text, find(path)) for text, path in line.members),
            )
        heir, beside = node["heir"], node["beside"]
        own = {
            number: described
            for number, (text, path) in enumerate(line.members, 1)
            if (described := self.descriptions.get(heir + text.removesuffix("()")))
            and path not in beside
        }
        if not own:
            return names, True
        return tuple(
            _Name(name.text, own.get(number, name.described))
            for number, name in enumerate(names)
        ), False

    def html(self, node: inherited_line, uri: Callable[[str], str]) -> str:
        """Return the HTML of a line; ``uri`` gives the address of a page."""
        names, shared = self.names(node)
        line: _Line = node["line"]
        made = self._html.get(line) if shared else None
        if made is None:
            made = _Html.of(names)
            if shared:
                self._html[line] = made
        return made.text(uri)


def _sentence(names: Sequence[_T]) -> Iterator[_T | str]:
    """Yield the parts of a line: ``From Tank: Volume, drain()``."""
    before, _name, after = str(_("From %s:")).partition("%s")
    yield before
    yield names[0]
    yield after
    for number, name in enumerate(names[1:]):
        yield ", " if number else " "
        yield name


class _Html(NamedTuple):
    """The HTML of a line, but for the addresses of the pages it links to."""

    pieces: tuple[str, ...]
    pages: tuple[str, ...]
    """The page whose address stands after each piece but the last."""

    @classmethod
    def of(cls, names: tuple[_Name, ...]) -> Self:
        pieces, pages = ['<p class="mat-inherited">'], []
        for part in _sentence(names):
            if isinstance(part, str):
                pieces[-1] += escape(part)
                continue
            code = f"<code>{escape(part.text)}</code>"
            if part.described is None:
                pieces[-1] += code
                continue
            pieces[-1] += '<a href="'
            pages.append(part.described.page)
            pieces.append(f'#{escape(part.described.anchor)}">{code}</a>')
        pieces[-1] += "</p>\n"
        return cls(tuple(pieces), tuple(pages))

    def text(self, uri: Callable[[str], str]) -> str:
        first, *others = self.pieces
        addresses = {page: escape(uri(page)) for page in set(self.pages)}
        return first + "".join(
            addresses[page] + piece
            for page, piece in zip(self.pages, others, strict=True)
        )


def _paragraph(
    names: tuple[_Name, ...], builder: Builder, docname: str
) -> nodes.paragraph:
    """Return a line for a builder that writes no HTML pages, with Sphinx's links."""
    paragraph = nodes.paragraph(classes=["mat-inherited"])
    for part in _sentence(names):
        if isinstance(part, str):
            paragraph += nodes.Text(part)
            continue
        code: nodes.Element = nodes.literal(part.text, part.text)
        if (described := part.described) is not None:
            # A page that is not in the document that is written has no address.
            with suppress(NoUri):
                code = make_refnode(
                    builder, docname, described.page, described.anchor, code
                )
        paragraph += code
    return paragraph


def inherited_links(app: Sphinx) -> type[SphinxPostTransform]:
    """Return the transform that writes the lines of the inherited lists.

    Parameters
    ----------
    app : Sphinx
        The application, whose builder says how a line is written.

    Returns
    -------
    type of SphinxPostTransform
        A new class for each setup, since it keeps finished lines: most classes
        share theirs with others.
    """

    class _InheritedLinks(SphinxPostTransform):
        default_priority = 5
        links: ClassVar[_Links] = _Links({})

        def run(self, **kwargs: Any) -> None:  # noqa: ARG002 - Sphinx's
            """Replace each line of the page."""
            lines = list(self.document.findall(inherited_line))
            if not lines:
                return
            descriptions = domain.descriptions(self.env)
            if type(self).links.descriptions is not descriptions:
                type(self).links = _Links(descriptions)
            links, builder = type(self).links, app.builder
            docname = self.env.docname

            def uri(page: str) -> str:
                if page == docname:
                    return ""
                return builder.get_relative_uri(docname, page)

            for node in lines:
                if builder.name in _HTML_PAGES:
                    made = nodes.raw("", links.html(node, uri), format="html")
                else:
                    made = _paragraph(links.names(node)[0], builder, docname)
                node.replace_self(made)

    return _InheritedLinks


_HTML_PAGES = frozenset({"html", "dirhtml"})
"""The builders whose pages get finished HTML. Others change links afterwards."""


def _kind(subject: Subject) -> int:
    """Return the place of an inherited member in its line, by its kind."""
    if isinstance(subject.object, Property):
        return 0
    return 1 if isinstance(subject.object, Method) else 2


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

    def format_args(self, **kwargs: Any) -> str | None:  # noqa: ARG002  # pyright: ignore[reportIncompatibleMethodOverride] - None: no arguments, as the event gives it
        """Return the constructor's arguments with ``matlab_class_signature``."""
        constructor = self._constructor()
        if constructor is None or not self.config.matlab_class_signature:
            return None
        # A class's object type has no parentheses of its own: keep them here.
        return _arguments(constructor, keep_self=True) or "()"

    def flags(self) -> tuple[str, ...]:
        """Return ``abstract`` and ``sealed`` from the class's attributes."""
        return _true(
            self._class().attributes, "abstract", "Abstract", "sealed", "Sealed"
        )

    def lead(self) -> tuple[str, ...]:
        """Return the line of superclasses, with ``show-inheritance``.

        The page looks superclasses up for the inherited members too, so both
        give the warnings of their names.
        """
        shown = self.options.get("show-inheritance")
        members = self.options.get("members")
        if not shown and not members:
            return ()
        reference = self._subject().reference
        objects = self.project.objects
        links = [self._superclass(each) for each in objects.superclasses(reference)]
        if members:
            for above in objects.inherited(reference).classes:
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
        made = self._constructor()
        constructor = Help("") if made is None else Help(made.help_text, made.help_line)
        if content == "both":
            return (own, constructor)
        return (constructor,) if constructor.text.strip() else (own,)

    def _candidates(self) -> list[Subject]:
        """Return the class's own members, then those it inherits.

        An inherited one that is described in full has the reference it is
        described under.
        """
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
        inheritance = domain.load_superclasses(self.env, reference)
        in_full = frozenset(inheritance.classes)
        if "inherited-members" not in self.options:
            in_full = frozenset()
        elif stop := self.options["inherited-members"]:
            in_full = objects.reached(reference, stop)
        separator = files[reference].member_separator
        beside = {id(each) for each in inheritance.beside}
        for each in inheritance.members:
            member, owner = each.member, each.owner
            described = (
                reference.with_member(member.key, separator)
                if owner in in_full
                else None
            )
            candidates.append(
                Subject(
                    each.reference,
                    member,
                    files[_lines_in(member, owner)],
                    owner=owner,
                    described=described,
                    addressed=id(each) not in beside,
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
        """Write the selected members in their sections, then the inherited list."""
        if not self.options.get("members"):
            return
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
        inherited: list[Subject] = []
        reference = self._subject().reference
        for member in selected.members:
            if member.owner != reference and member.described is None:
                inherited.append(member)
                continue
            place = self._section(member)
            if place is not None:
                sections[place].append(member)
        if not any(sections) and not inherited:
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
            if inherited:
                self._write_inherited(inherited)
        finally:
            self.indent = outer

    def _write_inherited(self, members: list[Subject]) -> None:
        """Write the inherited list: a directive that has its lines already."""
        reference = self._subject().reference
        separator = self.project.index.files[reference].member_separator
        by_owner: dict[PathReference | None, list[Subject]] = {}
        for member in sorted(members, key=_kind):
            by_owner.setdefault(member.owner, []).append(member)
        owners = self.project.objects.inherited(reference).classes
        lines = tuple(
            self._line(owner, by_owner[owner]) for owner in owners if owner in by_owner
        )
        shown = _ShownList(
            f"{reference}{separator}",
            lines,
            frozenset(str(each.reference) for each in members if not each.addressed),
        )
        kept = cast(list[_ShownList | None], self.env.temp_data.setdefault(_LISTS, []))
        kept.append(shown)
        # Its links change with the descriptions of other pages.
        self.project.records.note_link(self.env.docname)
        self.write(_INHERITED_SECTION)
        self.indent += self.content_indent
        self.write("..")
        self.write("")
        self.write(f".. mat:{INHERITED_LIST}:: {len(kept) - 1}")
        self.write("")

    def _line(self, owner: PathReference, members: list[Subject]) -> _Line:
        """Return the line of one superclass."""
        name = self.project.index.files[owner].matlab_name or str(owner)
        call = "()" if self.config.add_function_parentheses else ""
        return _Line(
            str(owner),
            name,
            tuple(
                (
                    f"{each.object.key}{call}"
                    if isinstance(each.object, Method)
                    else each.object.key,
                    str(each.reference),
                )
                for each in members
            ),
        )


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


PAGES = Pages((ClassDocumenter, MethodDocumenter, AttributeDocumenter, EventDocumenter))
"""The page part of the core's documenters of a class and its members."""
