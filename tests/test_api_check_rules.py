import json
from dataclasses import dataclass, replace
from pathlib import Path

import pytest
from toy_file_type import GADGET

from sphinxcontrib.matlab import model
from sphinxcontrib.matlab.api_check import rules
from sphinxcontrib.matlab.model import (
    Argument,
    Attributes,
    ClassObject,
    EnumerationMember,
    Event,
    FileObject,
    FunctionObject,
    Method,
    ObjectType,
    ProjectWarning,
    Property,
    ScriptObject,
    Signature,
)
from sphinxcontrib.matlab.naming import ReferenceSyntax, parse_reference
from sphinxcontrib.matlab.walk import MissingFolder

SYNTAX = ReferenceSyntax(((".m", "."), (".rst", ".")))
ROOT = Path("/project")


def reference(text):
    parsed = parse_reference(text, SYNTAX)
    assert parsed is not None
    return parsed


@dataclass
class Config:
    matlab_api_check_rules: object
    matlab_api_check_section_labels: object


def config(severities=None, labels=None):
    return Config(
        {} if severities is None else severities, {} if labels is None else labels
    )


def never(text):
    return False


def target(text="/f.m", object_type: ObjectType | None = model.FUNCTION, **kwargs):
    kwargs.setdefault("matlab_name", Path(text).stem)
    kwargs.setdefault("member_separator", ".")
    return rules.Target(
        reference(text), ROOT / text.removeprefix("/"), object_type, **kwargs
    )


CLOSED = rules.unreadable_folder(reference("/closed/"), ROOT / "closed")
CLOSED_LINE = (
    "/project/closed: error: /closed/: cannot be read, so it is not checked "
    "[unreadable]\n"
)


def function(inputs=(), outputs=(), help_text="Do it.\nExample:", line=1):
    return FunctionObject(
        model.FUNCTION,
        help_text=help_text,
        line=line,
        signature=Signature(
            tuple(Argument(a) if isinstance(a, str) else a for a in inputs),
            tuple(Argument(a) if isinstance(a, str) else a for a in outputs),
        ),
    )


def check(obj, settings=None, **kwargs):
    of = target(object_type=obj.object_type, **kwargs)
    settings = settings or rules.settings(config())
    return rules.check_file(of, obj, (), settings, never, unreadable=False)


def found(outcome):
    return [(f.rule, f.message) for f in outcome.findings]


def missing(section, what, names, heading):
    return (
        section if section != "name-value" else "name-value",
        f'has no {section} section in its help (such as "{heading}"), and these '
        f"{what} have no arguments-block comment: {names}",
    )


INPUTS = missing("inputs", "inputs", "a", "Inputs:")
OUTPUTS = missing("outputs", "outputs", "r", "Outputs:")
NAME_VALUE = missing(
    "name-value", "name-value arguments", "opts.Mode", "Name-Value Arguments:"
)
OPTS = Argument("opts", fields=(Argument("opts.Mode"),))


@pytest.mark.parametrize(
    ("inputs", "outputs", "help_text", "expected"),
    [
        pytest.param((), (), "", [], id="no-arguments"),
        pytest.param(("a",), ("r",), "", [INPUTS, OUTPUTS], id="no-section"),
        pytest.param(("a",), ("r",), "Inputs:\nOutputs:", [], id="sections"),
        pytest.param(
            (Argument("a", "The a."),), (Argument("r", "R."),), "", [], id="comments"
        ),
        pytest.param(("~",), (), "", [], id="tilde"),
        pytest.param((OPTS,), (), "", [NAME_VALUE], id="name-value"),
        pytest.param((OPTS,), (), "Options:", [], id="name-value-section"),
        pytest.param(
            ("varargin",),
            ("varargout",),
            "",
            [
                missing("inputs", "inputs", "varargin", "Inputs:"),
                missing("outputs", "outputs", "varargout", "Outputs:"),
            ],
            id="variable",
        ),
        pytest.param(("a", "b"), (), "Do.\nParameters:", [], id="other-label"),
        pytest.param(
            ("input",),
            (),
            "Do.\ninput: the data",
            [missing("inputs", "inputs", "input", "Inputs:")],
            id="an-entry-is-no-section",
        ),
    ],
)
def test_the_three_argument_rules(inputs, outputs, help_text, expected):
    outcome = check(function(inputs, outputs, help_text))
    assert [f for f in found(outcome) if f[0] not in ("description", "example")] == (
        expected
    )


NO_DESCRIPTION = (
    "description",
    "has no description: its help is empty or starts with a blank line",
)
NO_EXAMPLE = ("example", 'has no example section in its help (such as "Example:")')


@pytest.mark.parametrize(
    ("help_text", "expected"),
    [
        pytest.param("", [NO_DESCRIPTION, NO_EXAMPLE], id="empty"),
        pytest.param("\nText.", [NO_DESCRIPTION, NO_EXAMPLE], id="blank-first-line"),
        pytest.param("Do.", [NO_EXAMPLE], id="described"),
        pytest.param("Do.\n\n.. rubric:: USAGE", [], id="rubric"),
        pytest.param("Do.\nExamples 2:\n  f", [], id="numbered"),
    ],
)
def test_description_and_example(help_text, expected):
    assert found(check(function(help_text=help_text))) == expected


@pytest.mark.parametrize(
    ("labels", "help_text", "heading", "passes"),
    [
        pytest.param({}, "Args:\nx", "Inputs:", False, id="built-in"),
        pytest.param({"inputs": ["Args"]}, "Args:", "Args:", True, id="replaced"),
        pytest.param(
            {"inputs": ["Args"]}, "Inputs:", "Args:", False, id="built-in-gone"
        ),
        pytest.param(
            {"inputs": ["Ein  Gabe", "<BUILT-IN>"]},
            "ein gabe:",
            "Inputs:",
            True,
            id="extended",
        ),
        pytest.param(
            {"inputs": ["<built-in>", "Args"]}, "Inputs:", "Inputs:", True, id="both"
        ),
        pytest.param({"inputs": ["In (x)"]}, "In (x):", "In (x):", True, id="plain"),
        pytest.param({"inputs": ["İnputs"]}, "İnputs:", "İnputs:", True, id="dotted-i"),
        pytest.param({"inputs": []}, "Inputs:", None, False, id="none"),
    ],
)
def test_the_configured_labels(labels, help_text, heading, passes):
    settings = rules.settings(config(labels=labels))
    assert dict(settings.headings)["inputs"] == heading
    outcome = check(function(("a",), help_text=f"Do.\n{help_text}"), settings)
    messages = [f.message for f in outcome.findings if f.rule == "inputs"]
    if passes:
        assert messages == []
    elif heading is None:
        assert messages == [
            "has no arguments-block comment for these inputs: a "
            "(matlab_api_check_section_labels accepts no inputs section)"
        ]
    else:
        assert messages == [missing("inputs", "inputs", "a", heading)[1]]


def test_an_example_section_without_labels():
    settings = rules.settings(config(labels={"example": []}))
    outcome = check(function(help_text="Do.\nExample:"), settings)
    assert [f.message for f in outcome.findings] == [
        'has no example section in its help (such as ".. rubric:: Example")'
    ]


def test_a_value_that_is_no_dict_is_left_to_the_table():
    assert rules.settings(config("x", "y")) == rules.settings(config())


def test_the_severities_merge_over_the_defaults():
    settings = rules.settings(config({"inputs": "ignore", "example": "error"}))
    assert [name for name, _ in settings.severities] == list(rules.RULES)
    assert settings.severity("inputs") == "ignore"
    assert settings.severity("example") == "error"
    assert settings.severity("outputs") == "error"
    outcome = check(function(("a",), help_text="Do."), settings)
    assert [(f.rule, f.severity) for f in outcome.findings] == [("example", "error")]
    assert outcome.checked == (("function", 1),)
    assert set(rules.DEFAULT_SEVERITIES) == set(rules.RULES)
    assert set(rules.DEFAULT_SEVERITIES.values()) <= set(rules.SEVERITIES)


@pytest.mark.parametrize(
    ("severities", "labels", "messages"),
    [
        pytest.param({}, {}, [], id="good"),
        pytest.param("x", "y", [], id="no-dict"),
        pytest.param(
            {"nope": "error", "inputs": "x"},
            {},
            [
                (
                    "rules",
                    "matlab_api_check_rules: unknown rule 'nope'; the rules are "
                    f"{', '.join(rules.RULES)}.",
                )
            ],
            id="rule",
        ),
        pytest.param(
            {"inputs": ["x"]},
            {"input": []},
            [
                (
                    "rules",
                    "matlab_api_check_rules: the severity of 'inputs' must be error, "
                    "warning, ignore, not ['x'].",
                ),
                (
                    "section_labels",
                    "matlab_api_check_section_labels: unknown section 'input'; the "
                    "sections are inputs, outputs, name-value, example.",
                ),
            ],
            id="severity-and-section",
        ),
        pytest.param(
            {},
            {"inputs": "Args"},
            [
                (
                    "section_labels",
                    "matlab_api_check_section_labels['inputs'] must be a list of "
                    "labels.",
                )
            ],
            id="str",
        ),
        pytest.param(
            {},
            {"inputs": ["a:"]},
            [
                (
                    "section_labels",
                    "matlab_api_check_section_labels['inputs']: 'a:' is not a label "
                    "(text without ':').",
                )
            ],
            id="colon",
        ),
        pytest.param(
            {},
            {"inputs": ("ok", " ")},
            [
                (
                    "section_labels",
                    "matlab_api_check_section_labels['inputs']: ' ' is not a label "
                    "(text without ':').",
                )
            ],
            id="blank",
        ),
    ],
)
def test_config_messages(severities, labels, messages):
    values = config(severities, labels)
    assert [(m.setting, m.message) for m in rules.config_messages(values)] == [
        (f"matlab_api_check_{setting}", message) for setting, message in messages
    ]
    if messages:
        with pytest.raises(ValueError) as error:
            rules.settings(values)
        assert str(error.value) == messages[0][1]


@pytest.mark.parametrize(
    ("changes", "ignored", "expected"),
    [
        pytest.param({"selected": False}, True, "not_selected", id="not-selected"),
        # The ignore patterns are asked before every other reason.
        pytest.param({}, True, "ignored", id="ignored"),
        pytest.param({"unreadable": True}, True, "ignored", id="unreadable-ignored"),
        pytest.param({"object_type": None}, True, "ignored", id="no-class-ignored"),
        pytest.param({"listed": False}, True, "ignored", id="hidden-ignored"),
        pytest.param({"unreadable": True}, False, "unreadable", id="unreadable"),
        pytest.param(
            {"unreadable": True, "listed": False}, False, "unreadable", id="both"
        ),
        pytest.param({"listed": False}, False, "hidden", id="hidden"),
        pytest.param({"callable": False}, False, "hidden", id="not-callable"),
        pytest.param({"object_type": None}, False, "not_parsed", id="no-class"),
        pytest.param(
            {"object_type": None, "listed": False, "callable": False},
            False,
            "not_parsed",
            id="unlisted",
        ),
    ],
)
def test_before_parse_leaves_out(changes, ignored, expected):
    outcome = rules.before_parse(target(**changes), lambda _: ignored)
    assert outcome is not None
    assert outcome.not_checked == ((expected, 1),)
    # What fails the check is named in the report; what is left out on purpose
    # is not.
    unchecked = outcome.unchecked
    assert (unchecked and unchecked.reason) == (
        expected if expected in ("unreadable", "not_parsed") else None
    )
    assert replace(outcome, unchecked=None) == rules.Outcome(
        not_checked=((expected, 1),)
    )


@pytest.mark.parametrize(
    "object_type", [GADGET, model.FOLDER], ids=["no-rules", "no-object-class"]
)
def test_before_parse_an_object_class_without_rules(object_type):
    outcome = rules.before_parse(target(object_type=object_type), never)
    assert outcome == rules.Outcome(without_rules=object_type)


def test_before_parse_leaves_a_file_to_check():
    assert rules.before_parse(target(), never) is None


def test_a_parse_error_of_the_file_only():
    obj = function()
    settings = rules.settings(config())
    own = ProjectWarning("parse_error", "m", ROOT / "f.m")
    for unreadable, reason in ((False, "not_parsed"), (True, "unreadable")):
        assert rules.check_file(
            target(), obj, (own,), settings, never, unreadable=unreadable
        ) == rules.Outcome(
            not_checked=((reason, 1),),
            unchecked=rules.Unchecked(reference("/f.m"), ROOT / "f.m", reason),
        )
    other = ProjectWarning("parse_error", "m", ROOT / "g.m")
    outcome = rules.check_file(
        target(), obj, (other,), settings, never, unreadable=False
    )
    assert outcome.checked == (("function", 1),)


def test_scripts_and_plain_files():
    script = check(ScriptObject(model.SCRIPT))
    assert [(f.rule, f.line, f.object_type) for f in script.findings] == [
        ("description", 1, "script"),
        ("example", 1, "script"),
    ]
    app = ObjectType("application", FileObject, "app", "app", "", "app", "apps", "")
    plain = check(FileObject(app))
    assert [(f.rule, f.line, f.object_type) for f in plain.findings] == [
        ("description", None, "application")
    ]


def method(key, attributes=(), object_type=model.METHOD, inputs=("obj", "x"), **kw):
    kw.setdefault("line", 3)
    return Method(
        object_type,
        key,
        attributes=Attributes(tuple(attributes)),
        signature=Signature(tuple(Argument(a) for a in inputs), (Argument("out", ""),)),
        **kw,
    )


def member(cls, key, object_type=model.ATTRIBUTE, attributes=(), **kwargs):
    return cls(object_type, key, attributes=Attributes(tuple(attributes)), **kwargs)


def klass(*members, attributes=()):
    return ClassObject(
        model.CLASS,
        help_text="C.\nExample:",
        line=1,
        members=members,
        attributes=Attributes(tuple(attributes)),
    )


def check_class(obj, ignored=never, **kwargs):
    of = target("/C.m", model.CLASS, **kwargs)
    return rules.check_file(
        of, obj, (), rules.settings(config()), ignored, unreadable=False
    )


@pytest.mark.parametrize(
    ("attributes", "counted"),
    [
        pytest.param((), True, id="none"),
        pytest.param((("Access", "public"),), True, id="public"),
        pytest.param((("Access", "private"),), False, id="private"),
        pytest.param((("GetAccess", "protected"),), False, id="get-access"),
        pytest.param((("Access", ("?A",)),), False, id="list"),
        pytest.param((("Hidden", True),), False, id="hidden"),
    ],
)
def test_which_members_are_checked(attributes, counted):
    outcome = check_class(
        klass(
            member(Property, "p", attributes=attributes),
            member(Event, "e", model.EVENT, attributes),
            method("m", attributes),
        )
    )
    expected = {"class": 1}
    if counted:
        expected |= {"attribute": 1, "event": 1, "method": 1}
    assert dict(outcome.checked) == expected


def test_the_members_of_a_class():
    outcome = check_class(
        klass(
            method("C", inputs=("x",), line=9),
            method("s", object_type=model.STATIC_METHOD, inputs=("y",)),
            method("a", (("Abstract", True),)),
            method("other", file=reference("/@C/other.m")),
            EnumerationMember(model.ATTRIBUTE, "Red"),
            member(Event, "e", model.EVENT, line=7),
            member(Property, "skip"),
            member(Property, "p", line=5),
            member(Property, "documented", help_text="D."),
        ),
        ignored=lambda text: text == "/C.m.skip",
    )
    assert [
        (str(f.reference), f.matlab_name, f.object_type, f.rule, f.line)
        for f in outcome.findings
    ] == [
        ("/C.m.p", "C.p", "attribute", "property-description", 5),
        ("/C.m.e", "C.e", "event", "event-description", 7),
        ("/C.m.C", "C.C", "method", "method-description", 9),
        # A constructor has no outputs to check, and every input counts.
        ("/C.m.C", "C.C", "method", "inputs", 9),
        # A static method has its own object type, and counts as a method.
        ("/C.m.s", "C.s", "staticmethod", "method-description", 3),
        ("/C.m.s", "C.s", "staticmethod", "method-example", 3),
        ("/C.m.s", "C.s", "staticmethod", "inputs", 3),
        ("/C.m.s", "C.s", "staticmethod", "outputs", 3),
    ]
    assert dict(outcome.checked) == {
        "class": 1,
        "attribute": 2,
        "event": 1,
        "method": 2,
    }
    assert outcome.not_checked == (("ignored", 1),)


def test_an_instance_method_leaves_out_the_object_and_a_class_has_no_name():
    outcome = check_class(klass(method("m")), matlab_name=None)
    inputs = [f for f in outcome.findings if f.rule == "inputs"]
    assert [f.matlab_name for f in inputs] == [None]
    assert inputs[0].message.endswith("comment: x")
    assert inputs[0].text().startswith("/C.m.m: has no inputs")


def test_a_hidden_class_counts_once():
    outcome = check_class(klass(method("m"), attributes=(("Hidden", True),)))
    assert outcome == rules.Outcome(not_checked=(("hidden", 1),))


@pytest.mark.parametrize(
    ("attributes", "class_attributes", "checked"),
    [
        pytest.param((), (), (("method", 1),), id="public"),
        pytest.param((("Access", "private"),), (), (), id="private"),
        pytest.param((), (("Hidden", True),), (), id="hidden-class"),
    ],
)
def test_a_method_file(attributes, class_attributes, checked):
    of = target("/@C/m.m", matlab_name="C")
    owner = klass(
        member(Property, "p"),
        method("m", attributes, file=of.reference, line=2),
        attributes=class_attributes,
    )
    settings = rules.settings(config())
    outcome = rules.check_file(
        of, function(), (), settings, never, owner, unreadable=False
    )
    assert outcome.checked == checked
    assert {(str(f.reference), f.matlab_name, f.path, f.line) for f in
            outcome.findings} == (
        {("/@C/m.m", "C", ROOT / "@C/m.m", 2)} if checked else set()
    )  # fmt: skip


def test_a_method_file_that_no_member_has_is_a_function():
    # ``@Box/open.m`` beside a method ``open`` in ``Box.m``'s own block.
    of = target("/@Box/open.m", matlab_name=None)
    settings = rules.settings(config())
    owner = klass(method("open"))
    outcome = rules.check_file(
        of, function(help_text=""), (), settings, never, owner, unreadable=False
    )
    assert outcome.checked == (("function", 1),)
    assert [f.rule for f in outcome.findings] == ["description", "example"]


def sidecar(*pages, missing=(), **kwargs):
    return rules.Sidecar(
        reference("/guide.rst"), ROOT / "guide.rst", pages, tuple(missing), **kwargs
    )


@pytest.mark.parametrize(
    ("pages", "message"),
    [
        pytest.param((), "is not rendered by a mat:autosidecar directive", id="none"),
        pytest.param(
            (rules.SidecarPage("b"), rules.SidecarPage("a")),
            "is rendered in a, b, which no toctree includes",
            id="not-included",
        ),
        pytest.param((rules.SidecarPage("a", root=True),), None, id="root"),
        pytest.param((rules.SidecarPage("a", in_toctree=True),), None, id="toctree"),
        pytest.param((rules.SidecarPage("a", orphan=True),), None, id="orphan"),
    ],
)
def test_sidecar_documented(pages, message):
    settings = rules.settings(config())
    outcome = rules.check_sidecar(sidecar(*pages), settings, never)
    assert outcome.checked == (("sidecar", 1),)
    assert [(f.message, f.line) for f in outcome.findings] == (
        [] if message is None else [(message, None)]
    )


def test_sidecar_links_each_once_in_order():
    part = ROOT / "part.txt"
    missing_targets = [
        rules.MissingTarget(True, "a.png", part, 5),
        rules.MissingTarget(False, "z.rst", part, 5),
        rules.MissingTarget(False, "b.rst", ROOT / "guide.rst", 2),
        rules.MissingTarget(False, "b.rst", ROOT / "guide.rst", 2),
        rules.MissingTarget(False, "n.rst", ROOT / "guide.rst"),
    ]
    outcome = rules.check_sidecar(
        sidecar(rules.SidecarPage("a", root=True), missing=missing_targets),
        rules.settings(config()),
        never,
    )
    assert [(f.path.name, f.line, f.message) for f in outcome.findings] == [
        ("guide.rst", None, "links to a missing file: n.rst"),
        ("guide.rst", 2, "links to a missing file: b.rst"),
        ("part.txt", 5, "links to a missing file: z.rst"),
        ("part.txt", 5, "shows a missing image: a.png"),
    ]
    assert outcome.findings[2].warning() == ProjectWarning(
        "api_check",
        "/guide.rst: links to a missing file: z.rst [sidecar-links]",
        part,
        5,
    )


@pytest.mark.parametrize(
    ("selected", "ignored", "expected"),
    [(False, True, "not_selected"), (True, True, "ignored")],
)
def test_a_sidecar_left_out(selected, ignored, expected):
    outcome = rules.check_sidecar(
        sidecar(selected=selected), rules.settings(config()), lambda _: ignored
    )
    assert outcome == rules.Outcome(not_checked=((expected, 1),))


APP = ObjectType("application", FileObject, "app", "app", "", "app", "apps", "")
TYPES = (model.FUNCTION, model.CLASS, model.SCRIPT, GADGET, APP)


def make_report(outcomes, selection=None, severities=None, missing_folders=()):
    settings = rules.settings(config(severities))
    return rules.report(settings, TYPES, outcomes, selection, missing_folders)


def test_the_text_and_json_of_a_report():
    settings = rules.settings(config())
    outcomes = [
        rules.check_sidecar(sidecar(), settings, never),
        check(function(help_text="Do.", line=2), text="/b.m"),
        check(ScriptObject(model.SCRIPT), text="/a.m"),
        rules.Outcome(without_rules=GADGET),
        CLOSED,
    ]
    report = make_report(outcomes)
    assert report == make_report(reversed(outcomes))
    assert (report.errors, report.warnings, report.failed) == (2, 2, True)
    assert report.text() == (
        CLOSED_LINE
        + "/project/a.m:1: error: /a.m (a): has no description: its help is empty or "
        "starts with a blank line [description]\n"
        "/project/a.m:1: warning: /a.m (a): has no example section in its help (such "
        'as "Example:") [example]\n'
        "/project/b.m:2: warning: /b.m (b): has no example section in its help (such "
        'as "Example:") [example]\n'
        "/project/guide.rst: error: /guide.rst: is not rendered by a mat:autosidecar "
        "directive [sidecar-documented]\n"
        "\n"
        "Checked: 1 functions, 0 classes, 0 methods, 0 properties, 0 events, "
        "1 scripts, 0 apps, 1 sidecars\n"
        "Not checked: 0 ignored, 0 hidden, 1 unreadable, 0 not parsed, 1 gadgets\n"
        "Findings: 2 errors, 2 warnings\n"
        "  description (error): 1 errors, 0 warnings\n"
        "  method-description (error): 0 errors, 0 warnings\n"
        "  property-description (warning): 0 errors, 0 warnings\n"
        "  event-description (warning): 0 errors, 0 warnings\n"
        "  inputs (error): 0 errors, 0 warnings\n"
        "  outputs (error): 0 errors, 0 warnings\n"
        "  name-value (error): 0 errors, 0 warnings\n"
        "  example (warning): 0 errors, 2 warnings\n"
        "  method-example (warning): 0 errors, 0 warnings\n"
        "  sidecar-documented (error): 1 errors, 0 warnings\n"
        "  sidecar-links (error): 0 errors, 0 warnings\n"
    )
    text = report.json()
    assert text.endswith("}\n")
    assert "/project" not in text
    data = json.loads(text)
    assert list(data) == ["summary", "findings"]
    summary = data["summary"]
    assert list(summary) == [
        "rules",
        "checked",
        "not_checked",
        "findings",
        "errors",
        "warnings",
    ]
    assert list(summary["rules"]) == list(rules.RULES)
    assert list(summary["findings"]) == list(rules.RULES)
    assert list(summary["checked"]) == [
        "function",
        "class",
        "method",
        "attribute",
        "event",
        "script",
        "application",
        "sidecar",
    ]
    assert summary["not_checked"] == {
        "ignored": 0,
        "hidden": 0,
        "unreadable": 1,
        "not_parsed": 0,
        "gadget": 1,
    }
    assert data["findings"][-1] == {
        "reference": "/guide.rst",
        "name": None,
        "object_type": "sidecar",
        "rule": "sidecar-documented",
        "severity": "error",
        "line": None,
        "message": "is not rendered by a mat:autosidecar directive",
    }


def test_the_findings_of_a_class_are_ordered_by_its_file():
    outcomes = [
        check(function(help_text=""), text="/C.mm.m"),
        check_class(klass(member(Property, "p"))),
    ]
    assert [str(f.reference) for f in make_report(outcomes).findings] == [
        "/C.m.p",
        "/C.mm.m",
        "/C.mm.m",
    ]


@pytest.mark.parametrize(
    ("entries", "ignore", "head"),
    [
        pytest.param(
            (),
            False,
            # The line of the unreadable folder comes before this one.
            "\nThe selection is empty: no file was selected.\n"
            "Selected: 0 of 1 files by 0 entries, 0 matching no file\n",
            id="empty",
        ),
        pytest.param(
            ("x.m",),
            False,
            "x.m: error: matches no indexed file or sidecar doc: no such file below "
            "the project root [selection]\n"
            "\n"
            "Selected: 0 of 1 files by 1 entries, 1 matching no file\n",
            id="unmatched",
        ),
        pytest.param(
            ("x.m",),
            True,
            "x.m: ignored: matches no indexed file or sidecar doc: no such file below "
            "the project root [selection]\n"
            "\n"
            "Selected: 0 of 1 files by 1 entries, 1 matching no file (ignored)\n",
            id="ignored",
        ),
    ],
)
def test_a_selection(entries, ignore, head):
    unmatched = tuple(rules.Unmatched(e, rules.Why.MISSING) for e in entries)
    selection = rules.Selection(entries, unmatched, ignore)
    left = rules.Outcome(not_checked=(("not_selected", 1),))
    report = make_report([left, CLOSED], selection)
    assert report.text().startswith(CLOSED_LINE + head)
    assert "0 not parsed, 1 not selected\n" in report.text()
    assert json.loads(report.json())["summary"]["selection"] == {
        "entries": list(entries),
        "selected": 0,
        "unmatched": [
            {"entry": e, "reason": "no such file below the project root"}
            for e in entries
        ],
        "ignore_unmatched": ignore,
    }


GONE = MissingFolder("matlab_src_search_path", reference("/old name/"))


def test_a_listed_folder_that_does_not_exist():
    report = make_report([], missing_folders=[GONE])
    assert report.text().splitlines()[0] == (
        "/old name/: error: the folder does not exist [matlab_src_search_path]"
    )
    assert json.loads(report.json())["summary"]["missing_folders"] == [
        {"folder": "/old name/", "setting": "matlab_src_search_path"}
    ]


@pytest.mark.parametrize(
    ("severities", "unmatched", "ignore", "failed"),
    [
        pytest.param({}, False, False, True, id="error"),
        pytest.param({"description": "warning"}, False, False, False, id="warning"),
        pytest.param({"description": "ignore"}, True, False, True, id="unmatched"),
        pytest.param({"description": "ignore"}, True, True, False, id="ignored"),
        pytest.param({"description": "ignore"}, False, False, True, id="unreadable"),
        pytest.param(
            {"description": "ignore"}, False, False, True, id="unreadable-file"
        ),
        pytest.param({"description": "ignore"}, False, False, True, id="not-parsed"),
        pytest.param({"description": "ignore"}, False, False, False, id="left-out"),
        pytest.param({"description": "ignore"}, False, False, True, id="missing"),
    ],
)
def test_the_exit_rule(request, severities, unmatched, ignore, failed):
    settings = rules.settings(config(severities))
    outcome = check(function(help_text="\nExample:"), settings)
    selection = None
    if unmatched:
        entry = rules.Unmatched("x", rules.Why.NO_MATCH)
        selection = rules.Selection(("x",), (entry,), ignore)
    outcomes = [outcome]
    # Each of these is the only cause of its row.
    outcomes.extend(
        {
            "unreadable": [CLOSED],
            "unreadable-file": [rules.before_parse(target(unreadable=True), never)],
            "not-parsed": [rules.before_parse(target(object_type=None), never)],
            # What an ignore pattern, a hidden file or no rules leave out passes.
            "left-out": [
                rules.before_parse(target(object_type=None), lambda _: True),
                rules.before_parse(target(unreadable=True), lambda _: True),
                rules.before_parse(target(listed=False), never),
                rules.Outcome(without_rules=GADGET),
            ],
        }.get(request.node.callspec.id, [])
    )
    gone = [GONE] if request.node.callspec.id == "missing" else []
    assert make_report(outcomes, selection, severities, gone).failed is failed


@pytest.mark.parametrize(
    ("outcome", "types", "message"),
    [
        pytest.param(
            rules.Outcome(checked=(("gadget", 1),)),
            TYPES,
            "'gadget' is no object type of this check.",
            id="column",
        ),
        pytest.param(
            rules.Outcome(not_checked=(("not_selected", 1),)),
            TYPES,
            "'not_selected' is no object type of this check.",
            id="not-selected-without-selection",
        ),
        pytest.param(
            rules.Outcome(without_rules=GADGET),
            (),
            "'gadget' is no object type of this check.",
            id="type",
        ),
        pytest.param(
            rules.Outcome(without_rules=replace(GADGET, name="hidden")),
            (replace(GADGET, name="hidden"),),
            "The object type 'hidden' has the name of a reason.",
            id="reason",
        ),
    ],
)
def test_a_fault_of_the_caller(outcome, types, message):
    with pytest.raises(ValueError) as error:
        rules.report(rules.settings(config()), types, [outcome])
    assert str(error.value) == message


def test_the_texts_of_the_selection():
    assert rules.Unmatched("a b", rules.Why.FOLDER).message() == (
        "selection entry 'a b' matches no indexed file or sidecar doc: "
        "it is a folder; end it with '/' to select the files below it"
    )
