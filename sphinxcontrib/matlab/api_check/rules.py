"""``api_check.rules``: what the API check checks, says and counts.

It checks parsed objects by their object class, and sidecar docs by what the
builder found out about them. It hides the rule names and their severities, the
section labels, which objects count as public, the words and the order of the
two reports, and the exit rule. It reads no file and no config table, and gives
nothing to a logger.
"""

import json
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from types import MappingProxyType

from sphinxcontrib.matlab import help_text, model
from sphinxcontrib.matlab.model import (
    Argument,
    ClassObject,
    Event,
    FileObject,
    FunctionObject,
    Method,
    Object,
    ObjectType,
    ProjectWarning,
    Property,
    ScriptObject,
)
from sphinxcontrib.matlab.naming import PathReference, member_name
from sphinxcontrib.matlab.walk import MissingFolder

# --- Rules, severities and sections ------------------------------------------

_DESCRIPTION = "description"
_METHOD_DESCRIPTION = "method-description"
_PROPERTY_DESCRIPTION = "property-description"
_EVENT_DESCRIPTION = "event-description"
_INPUTS = "inputs"
_OUTPUTS = "outputs"
_NAME_VALUE = "name-value"
_EXAMPLE = "example"
_METHOD_EXAMPLE = "method-example"
_SIDECAR_DOCUMENTED = "sidecar-documented"
_SIDECAR_LINKS = "sidecar-links"

RULES: tuple[str, ...] = (
    _DESCRIPTION,
    _METHOD_DESCRIPTION,
    _PROPERTY_DESCRIPTION,
    _EVENT_DESCRIPTION,
    _INPUTS,
    _OUTPUTS,
    _NAME_VALUE,
    _EXAMPLE,
    _METHOD_EXAMPLE,
    _SIDECAR_DOCUMENTED,
    _SIDECAR_LINKS,
)
"""The rule names, in report order."""

_ERROR = "error"
_WARNING = "warning"
_IGNORE = "ignore"

SEVERITIES: tuple[str, ...] = (_ERROR, _WARNING, _IGNORE)
"""What a rule's severity can be."""

_WARN_BY_DEFAULT = (
    _PROPERTY_DESCRIPTION,
    _EVENT_DESCRIPTION,
    _EXAMPLE,
    _METHOD_EXAMPLE,
)

DEFAULT_SEVERITIES: Mapping[str, str] = MappingProxyType(
    {rule: _WARNING if rule in _WARN_BY_DEFAULT else _ERROR for rule in RULES}
)
"""The severity of each rule that the project does not set."""

SECTIONS: tuple[str, ...] = (_INPUTS, _OUTPUTS, _NAME_VALUE, _EXAMPLE)
"""The sections of a help text that a rule looks for."""

BUILTIN_LABELS = "<built-in>"
"""In ``matlab_api_check_section_labels``: the section's built-in labels."""

SUBTYPE = "api_check"
"""The part after ``mat.`` of the subtype of a finding's warning."""

_NV = r"name[-/\s]?value"
_NV_ARGUMENTS = rf"input arguments? \({_NV} arguments?\)"
_OPTIONAL = r"optional (?:inputs?|arguments?|parameters?)"

# The built-in labels, as regular expressions; a space stands for white space.
_BUILTIN: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        _INPUTS: (
            r"inputs?(?:\(s\))?",
            r"input (?:arguments?|parameters?)",
            r"arguments?",
            r"param(?:eter)?s?",
            r"required (?:inputs?|arguments?)",
            _OPTIONAL,
            _NV_ARGUMENTS,
        ),
        _OUTPUTS: (
            r"outputs?(?:\(s\))?",
            r"output (?:arguments?|parameters?)",
            r"returns?",
            r"return (?:values?|arguments?)",
        ),
        _NAME_VALUE: (
            r"options?",
            _OPTIONAL,
            rf"(?:optional )?{_NV} "
            r"(?:arguments?|pairs?|pair arguments?|parameters?|options?)",
            _NV_ARGUMENTS,
        ),
        _EXAMPLE: (
            r"examples?(?:\(s\))?(?: \d+)?",
            r"usage",
            r"example usage",
            r"usage examples?(?:\(s\))?",
        ),
    }
)

_HEADINGS: Mapping[str, str] = MappingProxyType(
    {
        _INPUTS: "Inputs:",
        _OUTPUTS: "Outputs:",
        _NAME_VALUE: "Name-Value Arguments:",
        _EXAMPLE: "Example:",
    }
)

_RUBRIC = re.compile(
    r"^[ \t]*\.\.[ \t]+rubric::[ \t]*(?:examples?|usage)\b",
    re.IGNORECASE | re.MULTILINE,
)

# --- The config --------------------------------------------------------------

_RULES_SETTING = "matlab_api_check_rules"
_LABELS_SETTING = "matlab_api_check_section_labels"


@dataclass(frozen=True)
class ConfigMessage:
    """What is wrong with one value.

    Attributes
    ----------
    setting : str
        The setting's name.
    message : str
        The whole text of the error, which names the setting.
    """

    setting: str
    message: str


def config_messages(config: object) -> tuple[ConfigMessage, ...]:
    """Return what is wrong with the two values, beyond the config table.

    Parameters
    ----------
    config : object
        Sphinx's ``Config``, or any object with the attributes
        ``matlab_api_check_rules`` and ``matlab_api_check_section_labels``.

    Returns
    -------
    tuple of ConfigMessage
        At most one for each setting, the first problem found,
        ``matlab_api_check_rules`` first. A value that is no `dict` gives
        none: the table has reported it.
    """
    rules, labels = _values(config)
    found = (
        (_RULES_SETTING, _rules_problem(rules)),
        (_LABELS_SETTING, _labels_problem(labels)),
    )
    return tuple(
        ConfigMessage(setting, message) for setting, message in found if message
    )


def _values(config: object) -> tuple[object, object]:
    """Return the two values of the config that this module reads."""
    # Sphinx's Config gives its values through __getattr__, which no protocol sees.
    return getattr(config, _RULES_SETTING), getattr(config, _LABELS_SETTING)


def _rules_problem(value: object) -> str | None:
    if not isinstance(value, dict):
        return None
    for rule, severity in value.items():
        if rule not in RULES:
            return (
                f"{_RULES_SETTING}: unknown rule {rule!r}; the rules are "
                f"{', '.join(RULES)}."
            )
        if severity not in SEVERITIES:
            return (
                f"{_RULES_SETTING}: the severity of {rule!r} must be "
                f"{', '.join(SEVERITIES)}, not {severity!r}."
            )
    return None


def _labels_problem(value: object) -> str | None:
    if not isinstance(value, dict):
        return None
    for section, labels in value.items():
        if section not in SECTIONS:
            return (
                f"{_LABELS_SETTING}: unknown section {section!r}; the sections are "
                f"{', '.join(SECTIONS)}."
            )
        where = f"{_LABELS_SETTING}[{section!r}]"
        if not isinstance(labels, list | tuple):
            return f"{where} must be a list of labels."
        for label in labels:
            if not isinstance(label, str) or not label.split() or ":" in label:
                return f"{where}: {label!r} is not a label (text without ':')."
    return None


@dataclass(frozen=True)
class Settings:
    """The rules as one check applies them.

    Attributes
    ----------
    severities : tuple of (str, str)
        Each rule of `RULES` and its severity, in that order.
    labels : tuple of (str, tuple of str)
        Each section of `SECTIONS` and the regular expressions of its labels
        in effect.
    headings : tuple of (str, str or None)
        Each section and the heading a finding suggests; `None` for a section
        without labels.
    """

    severities: tuple[tuple[str, str], ...]
    labels: tuple[tuple[str, tuple[str, ...]], ...]
    headings: tuple[tuple[str, str | None], ...]

    def severity(self, rule: str) -> str:
        """Return the severity of a rule in effect."""
        return dict(self.severities)[rule]

    def _has_section(self, section: str, text: str, names: set[str]) -> bool:
        return help_text.has_section(text, dict(self.labels)[section], names)

    def _heading(self, section: str) -> str | None:
        return dict(self.headings)[section]


def settings(config: object) -> Settings:
    """Return the rules as the config sets them.

    Parameters
    ----------
    config : object
        Sphinx's ``Config``, or any object with the attributes
        ``matlab_api_check_rules`` and ``matlab_api_check_section_labels``.

    Returns
    -------
    Settings
        The severities, the labels and the headings in effect.

    Raises
    ------
    ValueError
        When `config_messages` finds something.
    """
    messages = config_messages(config)
    if messages:
        raise ValueError(messages[0].message)
    rules, given = _values(config)
    severities = dict(DEFAULT_SEVERITIES)
    if isinstance(rules, dict):
        severities.update(rules)
    labels, headings = [], []
    for section in SECTIONS:
        patterns, heading = _section(
            section, given.get(section) if isinstance(given, dict) else None
        )
        labels.append((section, patterns))
        headings.append((section, heading))
    return Settings(tuple(severities.items()), tuple(labels), tuple(headings))


def _section(section: str, given: object) -> tuple[tuple[str, ...], str | None]:
    """Return the patterns and the heading of one section.

    ``given`` is what the config names for it: `None` when it does not.
    """
    if not isinstance(given, list | tuple):
        return _BUILTIN[section], _HEADINGS[section]
    written: dict[str, str] = {}
    for label in given:
        written.setdefault(" ".join(label.lower().split()), " ".join(label.split()))
    builtin = written.pop(BUILTIN_LABELS, None) is not None
    # The pattern is of the label as written: the lower case of "İ" is two code
    # points, which match no "İ".
    custom = tuple(
        " ".join(map(re.escape, label.split())) for _, label in sorted(written.items())
    )
    if builtin:
        return _BUILTIN[section] + custom, _HEADINGS[section]
    first = next(iter(written.values()), None)
    return custom, None if first is None else f"{first}:"


# --- What the builder gives --------------------------------------------------


@dataclass(frozen=True)
class Target:
    """One project file, from its record in the index.

    Attributes
    ----------
    reference : PathReference
        Its path reference.
    path : Path
        Its absolute path.
    object_type : ObjectType or None
        Its classification; `None` for none.
    matlab_name : str or None
        Its MATLAB name.
    member_separator : str
        The member separator of its file type.
    listed : bool
        The record's ``listed``.
    callable : bool
        The record's ``callable``.
    unreadable : bool
        The record's ``unreadable``.
    selected : bool
        False when a selection is set and no entry selects the file.
    """

    reference: PathReference
    path: Path
    object_type: ObjectType | None = None
    matlab_name: str | None = None
    member_separator: str = ""
    listed: bool = True
    callable: bool = True
    unreadable: bool = False
    selected: bool = True


@dataclass(frozen=True)
class SidecarPage:
    """A page on which a ``mat:autosidecar`` rendered a sidecar doc.

    Attributes
    ----------
    name : str
        The document's name.
    root : bool
        It is the root document.
    in_toctree : bool
        A toctree includes it.
    orphan : bool
        Its metadata says ``orphan``.
    """

    name: str
    root: bool = False
    in_toctree: bool = False
    orphan: bool = False


@dataclass(frozen=True)
class MissingTarget:
    """A relative link, download or image whose file does not exist.

    Attributes
    ----------
    image : bool
        It is an image, not a link.
    target : str
        The target as written.
    path : Path
        The file the target is written in: the sidecar doc or one it includes.
    line : int or None
        Its line there.
    """

    image: bool
    target: str
    path: Path
    line: int | None = None


@dataclass(frozen=True)
class Sidecar:
    """One sidecar doc.

    Attributes
    ----------
    reference : PathReference
        Its path reference.
    path : Path
        Its absolute path.
    pages : tuple of SidecarPage
        The pages on which it was rendered.
    missing : tuple of MissingTarget
        The targets in it that do not exist.
    selected : bool
        False when a selection is set and no entry selects it.
    """

    reference: PathReference
    path: Path
    pages: tuple[SidecarPage, ...] = ()
    missing: tuple[MissingTarget, ...] = ()
    selected: bool = True


class Why(Enum):
    """Why an entry of the selection selected no file, as the reports say it."""

    NO_ROOT = "matlab_src_code_project_root is not set"
    NO_MATCH = "no indexed file matches it"
    FOLDER = "it is a folder; end it with '/' to select the files below it"
    NOT_INDEXED = (
        "the project does not index it (excluded, not a MATLAB file or sidecar "
        "doc, or another letter case)"
    )
    MISSING = "no such file below the project root"


@dataclass(frozen=True)
class Unmatched:
    """An entry of the selection that selected no file or sidecar doc.

    Attributes
    ----------
    entry : str
        The normalized entry.
    why : Why
        The reason.
    """

    entry: str
    why: Why

    def message(self) -> str:
        """Return the text of the builder's log."""
        return (
            f"selection entry {self.entry!r} matches no indexed file or sidecar "
            f"doc: {self.why.value}"
        )


@dataclass(frozen=True)
class Selection:
    """The selection of files, when one is set.

    Attributes
    ----------
    entries : tuple of str
        The normalized entries without duplicates.
    unmatched : tuple of Unmatched
        Those that selected nothing.
    ignore_unmatched : bool
        The value of ``matlab_api_check_ignore_unmatched``.
    """

    entries: tuple[str, ...]
    unmatched: tuple[Unmatched, ...] = ()
    ignore_unmatched: bool = False


# --- The checks --------------------------------------------------------------

IGNORED = "ignored"
HIDDEN = "hidden"
UNREADABLE = "unreadable"
NOT_PARSED = "not_parsed"
NOT_SELECTED = "not_selected"

_REASONS = (IGNORED, HIDDEN, UNREADABLE, NOT_PARSED, NOT_SELECTED)

# The object classes of files that have rules.
_RULED = (FunctionObject, ClassObject, ScriptObject, FileObject)


@dataclass(frozen=True)
class Finding:
    """One thing a rule found.

    Attributes
    ----------
    reference : PathReference
        The file, member or sidecar doc.
    matlab_name : str or None
        Its MATLAB name.
    object_type : str
        The name of its object type.
    rule : str
        The rule.
    severity : str
        ``"error"`` or ``"warning"``.
    message : str
        What is wrong.
    path : Path
        The absolute path of the file to look at.
    line : int or None
        The line there; `None` for the whole file.
    """

    reference: PathReference
    matlab_name: str | None
    object_type: str
    rule: str
    severity: str
    message: str
    path: Path
    line: int | None = None

    def text(self) -> str:
        """Return ``<reference> (<MATLAB name>): <message> [<rule>]``."""
        who = str(self.reference)
        if self.matlab_name is not None:
            who = f"{who} ({self.matlab_name})"
        return f"{who}: {self.message} [{self.rule}]"

    def warning(self) -> ProjectWarning:
        """Return the finding as a warning that is not yet reported."""
        return ProjectWarning(SUBTYPE, self.text(), self.path, self.line)


@dataclass(frozen=True)
class Unchecked:
    """A file or folder that fails the check without a finding.

    Attributes
    ----------
    reference : PathReference
        Its path reference.
    path : Path
        Its absolute path.
    reason : str
        `UNREADABLE` or `NOT_PARSED`.
    """

    reference: PathReference
    path: Path
    reason: str

    def message(self) -> str:
        """Return ``<reference>: <what>, so it is not checked [<reason>]``."""
        what = "cannot be read" if self.reason == UNREADABLE else "is not parsed"
        return f"{self.reference}: {what}, so it is not checked [{self.reason}]"

    def text(self) -> str:
        """Return the line of the text report, without its line break."""
        return f"{self.path.as_posix()}: {_ERROR}: {self.message()}"

    def warning(self) -> ProjectWarning:
        """Return it as a warning that is not yet reported, at its path."""
        return ProjectWarning(SUBTYPE, self.message(), self.path)


@dataclass(frozen=True)
class Outcome:
    """What one file or sidecar doc adds to the report.

    Attributes
    ----------
    findings : tuple of Finding
        Its findings.
    checked : tuple of (str, int)
        The objects checked, by column.
    not_checked : tuple of (str, int)
        The objects not checked, by reason.
    without_rules : ObjectType or None
        The object type of a file whose object class has no rules.
    file : bool
        False for what is not a file of the ``Selected:`` line.
    unchecked : Unchecked or None
        A file or folder that fails the check without a finding.
    """

    findings: tuple[Finding, ...] = ()
    checked: tuple[tuple[str, int], ...] = ()
    not_checked: tuple[tuple[str, int], ...] = ()
    without_rules: ObjectType | None = None
    file: bool = True
    unchecked: Unchecked | None = None


def _left_out(reason: str) -> Outcome:
    return Outcome(not_checked=((reason, 1),))


def _not_checked(target: Target, reason: str) -> Outcome:
    """Return the outcome of a file that fails the check without a finding."""
    unchecked = Unchecked(target.reference, target.path, reason)
    return Outcome(not_checked=((reason, 1),), unchecked=unchecked)


def unreadable_folder(reference: PathReference, path: Path) -> Outcome:
    """Return the outcome of a folder that could not be read.

    Parameters
    ----------
    reference : PathReference
        The folder's path reference.
    path : Path
        Its absolute path.

    Returns
    -------
    Outcome
        One `UNREADABLE`, which fails the check; not a file of the
        ``Selected:`` line.
    """
    unchecked = Unchecked(reference, path, UNREADABLE)
    return Outcome(not_checked=((UNREADABLE, 1),), file=False, unchecked=unchecked)


def before_parse(target: Target, ignored: Callable[[str], bool]) -> Outcome | None:
    """Decide, without the parsed object, whether a file is checked.

    Parameters
    ----------
    target : Target
        The file.
    ignored : callable
        Tells whether an ignore pattern matches the text of a path reference.

    Returns
    -------
    Outcome or None
        The outcome of a file that is not checked; `None` when the builder is
        to parse it and call `check_file`.
    """
    if not target.selected:
        return _left_out(NOT_SELECTED)
    if ignored(str(target.reference)):
        return _left_out(IGNORED)
    if target.unreadable:
        return _not_checked(target, UNREADABLE)
    object_type = target.object_type
    if object_type is not None and not (target.listed and target.callable):
        return _left_out(HIDDEN)
    if object_type is None:
        return _not_checked(target, NOT_PARSED)
    object_class = object_type.object_class
    if object_class is None or not issubclass(object_class, _RULED):
        return Outcome(without_rules=object_type)
    return None


class _Collector:
    """The findings and counts of one file or sidecar doc."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.findings: list[Finding] = []
        self.checked: dict[str, int] = {}
        self.not_checked: dict[str, int] = {}

    def count(self, column: str) -> None:
        self.checked[column] = self.checked.get(column, 0) + 1

    def skip(self, reason: str) -> None:
        self.not_checked[reason] = self.not_checked.get(reason, 0) + 1

    def outcome(self) -> Outcome:
        return Outcome(
            tuple(self.findings),
            tuple(self.checked.items()),
            tuple(self.not_checked.items()),
        )


@dataclass(frozen=True)
class _Subject:
    """What the findings about one object have in common."""

    reference: PathReference
    matlab_name: str | None
    object_type: str
    path: Path
    line: int | None

    def report(self, found: _Collector, rule: str, message: str) -> None:
        severity = found.settings.severity(rule)
        if severity != _IGNORE:
            found.findings.append(
                Finding(
                    self.reference,
                    self.matlab_name,
                    self.object_type,
                    rule,
                    severity,
                    message,
                    self.path,
                    self.line,
                )
            )


def _describe(found: _Collector, subject: _Subject, rule: str, text: str) -> None:
    if not help_text.summary(text):
        subject.report(
            found,
            rule,
            "has no description: its help is empty or starts with a blank line",
        )


def _example(found: _Collector, subject: _Subject, rule: str, text: str) -> None:
    if found.settings._has_section(_EXAMPLE, text, set()) or _RUBRIC.search(text):
        return
    heading = found.settings._heading(_EXAMPLE) or ".. rubric:: Example"
    subject.report(
        found, rule, f'has no example section in its help (such as "{heading}")'
    )


def _arguments(
    found: _Collector,
    subject: _Subject,
    function: FunctionObject | Method,
    *,
    takes_object: bool = False,
    constructor: bool = False,
) -> None:
    """Apply the inputs, outputs and name-value rules."""
    signature = function.signature
    inputs = signature.inputs[1 if takes_object else 0 :]
    names = {a.name.lower() for a in (*signature.inputs, *signature.outputs)}
    groups: tuple[tuple[str, str, Sequence[Argument]], ...] = (
        (_INPUTS, "inputs", [a for a in inputs if a.name != "~" and not a.fields]),
        (_OUTPUTS, "outputs", () if constructor else signature.outputs),
        (_NAME_VALUE, "name-value arguments", [f for a in inputs for f in a.fields]),
    )
    # A section and its rule have the same name.
    for section, what, arguments in groups:
        missing = ", ".join(a.name for a in arguments if not a.help_text)
        if not missing or found.settings._has_section(
            section, function.help_text, names
        ):
            continue
        heading = found.settings._heading(section)
        if heading is None:
            message = (
                f"has no arguments-block comment for these {what}: {missing} "
                f"({_LABELS_SETTING} accepts no {section} section)"
            )
        else:
            message = (
                f'has no {section} section in its help (such as "{heading}"), and '
                f"these {what} have no arguments-block comment: {missing}"
            )
        subject.report(found, section, message)


def _method(
    found: _Collector, subject: _Subject, method: Method, *, constructor: bool
) -> None:
    # A static method is counted with the other methods.
    found.count(model.METHOD.name)
    _describe(found, subject, _METHOD_DESCRIPTION, method.help_text)
    if not constructor:
        _example(found, subject, _METHOD_EXAMPLE, method.help_text)
    static = method.object_type == model.STATIC_METHOD
    _arguments(
        found,
        subject,
        method,
        takes_object=not (static or constructor),
        constructor=constructor,
    )


def _type_name(member: Object) -> str:
    """Return the name of a member's object type; every member has one."""
    assert member.object_type is not None
    return member.object_type.name


def _members(
    found: _Collector,
    target: Target,
    cls: ClassObject,
    ignored: Callable[[str], bool],
) -> None:
    """Check the public members of a class: properties, events, methods."""
    constructor = Path(str(target.reference.file)).stem
    classes: tuple[tuple[type[Object], str], ...] = (
        (Property, _PROPERTY_DESCRIPTION),
        (Event, _EVENT_DESCRIPTION),
        (Method, _METHOD_DESCRIPTION),
    )
    for object_class, rule in classes:
        for member in cls.members:
            if not isinstance(member, object_class) or not model.access(member).public:
                continue
            # A method of the class folder is checked through its own file.
            if isinstance(member, Method) and (
                member.file is not None or member.attributes.get("Abstract") is True
            ):
                continue
            reference = target.reference.with_member(
                member.key, target.member_separator
            )
            if ignored(str(reference)):
                found.skip(IGNORED)
                continue
            name = target.matlab_name
            if name is not None:
                name = member_name(name, member.key, target.member_separator)
            object_type = _type_name(member)
            subject = _Subject(reference, name, object_type, target.path, member.line)
            if isinstance(member, Method):
                _method(found, subject, member, constructor=member.key == constructor)
                continue
            found.count(object_type)
            if not member.help_text:
                subject.report(
                    found,
                    rule,
                    "has no description: no comment above, after or below it",
                )


def check_file(
    target: Target,
    object: Object,
    warnings: Sequence[ProjectWarning],
    settings: Settings,
    ignored: Callable[[str], bool],
    owner: ClassObject | None = None,
    *,
    unreadable: bool,
) -> Outcome:
    """Check a parsed file.

    Parameters
    ----------
    target : Target
        A file for which `before_parse` returned `None`.
    object : Object
        Its object.
    warnings : sequence of ProjectWarning
        The warnings of its parse.
    settings : Settings
        The rules in effect.
    ignored : callable
        Tells whether an ignore pattern matches the text of a path reference.
    owner : ClassObject, optional
        For a method file of a class folder, the object of the class file. A
        file that no method of it has is checked as the function it is.
    unreadable : bool
        Whether the file could not be read when it was parsed.

    Returns
    -------
    Outcome
        The findings and counts of the file.
    """
    if unreadable:
        return _not_checked(target, UNREADABLE)
    if any(w.subtype == "parse_error" and w.path == target.path for w in warnings):
        return _not_checked(target, NOT_PARSED)
    found = _Collector(settings)
    if owner is not None:
        for method in owner.members:
            if isinstance(method, Method) and method.file == target.reference:
                _method_file(found, target, owner, method)
                return found.outcome()
    object_type = target.object_type or model.FUNCTION
    subject = _Subject(
        target.reference,
        target.matlab_name,
        object_type.name,
        target.path,
        object.line,
    )
    if isinstance(object, ClassObject):
        if object.attributes.get("Hidden") is True:
            return _left_out(HIDDEN)
    elif isinstance(object, ScriptObject):
        subject = replace(subject, line=1)
    found.count(subject.object_type)
    _describe(found, subject, _DESCRIPTION, object.help_text)
    if isinstance(object, FunctionObject | ClassObject | ScriptObject):
        _example(found, subject, _EXAMPLE, object.help_text)
    if isinstance(object, FunctionObject):
        _arguments(found, subject, object)
    elif isinstance(object, ClassObject):
        _members(found, target, object, ignored)
    return found.outcome()


def _method_file(
    found: _Collector, target: Target, owner: ClassObject, method: Method
) -> None:
    """Check the method of a class folder that the file of ``target`` defines."""
    if owner.attributes.get("Hidden") is True or not model.access(method).public:
        return
    subject = _Subject(
        target.reference,
        target.matlab_name,
        _type_name(method),
        target.path,
        method.line,
    )
    _method(found, subject, method, constructor=False)


def check_sidecar(
    sidecar: Sidecar, settings: Settings, ignored: Callable[[str], bool]
) -> Outcome:
    """Check a sidecar doc.

    Parameters
    ----------
    sidecar : Sidecar
        The sidecar doc.
    settings : Settings
        The rules in effect.
    ignored : callable
        Tells whether an ignore pattern matches the text of a path reference.

    Returns
    -------
    Outcome
        Its findings and count.
    """
    if not sidecar.selected:
        return _left_out(NOT_SELECTED)
    if ignored(str(sidecar.reference)):
        return _left_out(IGNORED)
    object_type = model.SIDECAR.name
    found = _Collector(settings)
    found.count(object_type)
    if not any(p.root or p.in_toctree or p.orphan for p in sidecar.pages):
        pages = ", ".join(sorted({page.name for page in sidecar.pages}))
        _Subject(sidecar.reference, None, object_type, sidecar.path, None).report(
            found,
            _SIDECAR_DOCUMENTED,
            f"is rendered in {pages}, which no toctree includes"
            if pages
            else "is not rendered by a mat:autosidecar directive",
        )
    for missing in sorted(
        set(sidecar.missing),
        key=lambda m: (
            m.line is not None,
            m.line or 0,
            m.image,
            m.target,
            m.path.as_posix(),
        ),
    ):
        what = "shows a missing image" if missing.image else "links to a missing file"
        _Subject(
            sidecar.reference, None, object_type, missing.path, missing.line
        ).report(found, _SIDECAR_LINKS, f"{what}: {missing.target}")
    return found.outcome()


# --- The report --------------------------------------------------------------

REPORT_TXT = "api-check.txt"
"""The name of the text report."""

REPORT_JSON = "api-check.json"
"""The name of the JSON report."""


@dataclass(frozen=True)
class Report:
    """What one check found and counted.

    Attributes
    ----------
    findings : tuple of Finding
        Those of files, by the path reference of the file, then those of
        sidecar docs, by theirs.
    errors, warnings : int
        The number of findings of each severity.
    failed : bool
        Whether the check failed.
    unmatched : tuple of Unmatched
        The entries of the selection that selected nothing.
    severities : tuple of (str, str)
        The severity of each rule in effect.
    checked : tuple of (str, str, int)
        Each column of the checked objects: key, plural and count.
    not_checked : tuple of (str, str, int)
        Each reason: key, the words of the text report and count.
    selection : Selection or None
        The selection, when one is set.
    selected : int
        The number of files and sidecar docs selected.
    missing_folders : tuple of MissingFolder
        The folders of the search path and the off-path folders that do not
        exist.
    unchecked : tuple of Unchecked
        The files and folders that fail the check without a finding, by the
        text of their reference.
    """

    findings: tuple[Finding, ...]
    errors: int
    warnings: int
    failed: bool
    unmatched: tuple[Unmatched, ...]
    severities: tuple[tuple[str, str], ...]
    checked: tuple[tuple[str, str, int], ...]
    not_checked: tuple[tuple[str, str, int], ...]
    selection: Selection | None = None
    selected: int = 0
    missing_folders: tuple[MissingFolder, ...] = ()
    unchecked: tuple[Unchecked, ...] = ()

    def _by_rule(self) -> dict[str, dict[str, int]]:
        counts = {rule: {_ERROR: 0, _WARNING: 0} for rule in RULES}
        for finding in self.findings:
            counts[finding.rule][finding.severity] += 1
        return counts

    def text(self) -> str:
        """Return the content of the text report."""
        selection = self.selection
        ignore = selection is not None and selection.ignore_unmatched
        severity = "ignored" if ignore else _ERROR
        lines = [
            f"{missing.folder}: {_ERROR}: the folder does not exist [{missing.setting}]"
            for missing in self.missing_folders
        ]
        lines.extend(each.text() for each in self.unchecked)
        lines.extend(
            f"{u.entry}: {severity}: matches no indexed file or sidecar doc: "
            f"{u.why.value} [selection]"
            for u in self.unmatched
        )
        for finding in self.findings:
            where = finding.path.as_posix()
            if finding.line is not None:
                where = f"{where}:{finding.line}"
            lines.append(f"{where}: {finding.severity}: {finding.text()}")
        if lines:
            lines.append("")
        if selection is not None:
            if not selection.entries:
                lines.append("The selection is empty: no file was selected.")
            total = self.selected + sum(
                count for key, _, count in self.not_checked if key == NOT_SELECTED
            )
            lines.append(
                f"Selected: {self.selected} of {total} files by "
                f"{len(selection.entries)} entries, {len(self.unmatched)} matching "
                f"no file{' (ignored)' if ignore else ''}"
            )
        checked = ", ".join(f"{count} {plural}" for _, plural, count in self.checked)
        lines.append(f"Checked: {checked}")
        left = ", ".join(f"{count} {words}" for _, words, count in self.not_checked)
        lines.append(f"Not checked: {left}")
        lines.append(f"Findings: {self.errors} errors, {self.warnings} warnings")
        severities = dict(self.severities)
        lines.extend(
            f"  {rule} ({severities[rule]}): {counts[_ERROR]} errors, "
            f"{counts[_WARNING]} warnings"
            for rule, counts in self._by_rule().items()
        )
        return "".join(f"{line}\n" for line in lines)

    def json(self) -> str:
        """Return the content of the JSON report; it holds no path."""
        summary: dict[str, object] = {
            "rules": dict(self.severities),
            "checked": {key: count for key, _, count in self.checked},
            "not_checked": {key: count for key, _, count in self.not_checked},
            "findings": self._by_rule(),
            "errors": self.errors,
            "warnings": self.warnings,
        }
        if self.missing_folders:
            summary["missing_folders"] = [
                {"folder": str(missing.folder), "setting": missing.setting}
                for missing in self.missing_folders
            ]
        if self.selection is not None:
            summary["selection"] = {
                "entries": list(self.selection.entries),
                "selected": self.selected,
                "unmatched": [
                    {"entry": u.entry, "reason": u.why.value} for u in self.unmatched
                ],
                "ignore_unmatched": self.selection.ignore_unmatched,
            }
        findings = [
            {
                "reference": str(f.reference),
                "name": f.matlab_name,
                "object_type": f.object_type,
                "rule": f.rule,
                "severity": f.severity,
                "line": f.line,
                "message": f.message,
            }
            for f in self.findings
        ]
        return json.dumps({"summary": summary, "findings": findings}, indent=2) + "\n"


# The object types of the core that have a column, before those of the file
# types and before sidecar docs.
_COLUMNS = (
    (model.FUNCTION.name, model.FUNCTION.plural),
    (model.CLASS.name, model.CLASS.plural),
    (model.METHOD.name, model.METHOD.plural),
    (model.ATTRIBUTE.name, model.ATTRIBUTE.plural),
    (model.EVENT.name, model.EVENT.plural),
    (model.SCRIPT.name, model.SCRIPT.plural),
)

_CORE_TYPES = (
    model.FUNCTION,
    model.CLASS,
    model.SCRIPT,
    model.DATA,
    model.METHOD,
    model.STATIC_METHOD,
    model.ATTRIBUTE,
    model.EVENT,
    model.FOLDER,
    model.NAMESPACE,
    model.SIDECAR,
)


def _sort_key(outcome: Outcome) -> tuple[bool, str]:
    """Order files before sidecar docs, each by the text of its reference."""
    finding = outcome.findings[0]
    reference = finding.reference
    file = reference.parent if reference.member else reference
    return finding.object_type == model.SIDECAR.name, str(file)


def report(
    settings: Settings,
    object_types: Sequence[ObjectType],
    outcomes: Iterable[Outcome],
    selection: Selection | None = None,
    missing_folders: Sequence[MissingFolder] = (),
) -> Report:
    """Make the report of a check.

    Parameters
    ----------
    settings : Settings
        The rules in effect.
    object_types : sequence of ObjectType
        Those of the file types.
    outcomes : iterable of Outcome
        One for each file, each sidecar doc and each folder that could not be
        read, in any order.
    selection : Selection, optional
        The selection, when one is set.
    missing_folders : sequence of MissingFolder, optional
        The listed folders that do not exist; one fails the check.

    Returns
    -------
    Report
        The same for the same outcomes in any order.

    Raises
    ------
    ValueError
        When an outcome counts under no column, names an object type that is
        not given, or an object type without rules has the name of a reason.
    """
    outcomes = tuple(outcomes)
    columns = dict(_COLUMNS)
    for object_type in object_types:
        object_class = object_type.object_class
        if (
            object_type not in _CORE_TYPES
            and object_class is not None
            and issubclass(object_class, _RULED)
        ):
            columns[object_type.name] = object_type.plural
    columns[model.SIDECAR.name] = model.SIDECAR.plural

    checked = dict.fromkeys(columns, 0)
    reasons: dict[str, int] = dict.fromkeys(_REASONS[:-1], 0)
    if selection is not None:
        reasons[NOT_SELECTED] = 0
    without: dict[ObjectType, int] = {}
    for outcome in outcomes:
        _add(checked, outcome.checked)
        _add(reasons, outcome.not_checked)
        object_type = outcome.without_rules
        if object_type is None:
            continue
        if object_type not in object_types:
            raise ValueError(f"'{object_type.name}' is no object type of this check.")
        if object_type.name in _REASONS:
            raise ValueError(
                f"The object type '{object_type.name}' has the name of a reason."
            )
        without[object_type] = without.get(object_type, 0) + 1

    not_checked = [(key, key.replace("_", " "), n) for key, n in reasons.items()]
    # before "not selected", which is last
    position = len(_REASONS) - 1
    not_checked[position:position] = [
        (t.name, t.plural, without[t]) for t in object_types if t in without
    ]

    findings = tuple(
        finding
        for outcome in sorted((o for o in outcomes if o.findings), key=_sort_key)
        for finding in outcome.findings
    )
    errors = sum(finding.severity == _ERROR for finding in findings)
    unmatched = () if selection is None else selection.unmatched
    unchecked = tuple(
        sorted(
            (o.unchecked for o in outcomes if o.unchecked is not None),
            key=lambda each: str(each.reference),
        )
    )
    failed = bool(
        errors
        or missing_folders
        or (unmatched and selection is not None and not selection.ignore_unmatched)
        or reasons[UNREADABLE]
        or reasons[NOT_PARSED]
    )
    return Report(
        findings,
        errors,
        len(findings) - errors,
        failed,
        unmatched,
        settings.severities,
        tuple((key, columns[key], n) for key, n in checked.items()),
        tuple(not_checked),
        selection,
        sum(o.file and (NOT_SELECTED, 1) not in o.not_checked for o in outcomes),
        tuple(missing_folders),
        unchecked,
    )


def _add(totals: dict[str, int], counts: tuple[tuple[str, int], ...]) -> None:
    """Add the counts of an outcome; every key must be one of ``totals``."""
    for key, count in counts:
        if key not in totals:
            raise ValueError(f"'{key}' is no object type of this check.")
        totals[key] += count
