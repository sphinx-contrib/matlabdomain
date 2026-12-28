"""``filetypes.m.parser``: the tables and invariants of its spec, ``parser.md``.

Each table reads MATLAB text with `parse` and compares what it returns: one
table of help positions, one of member help, one of declarations, one of
attribute values, one of broken files with what they read as, their ``syntax_error``
and ``error_line``, and one of warnings. The rows marked "MATLAB" follow what
``help`` shows in MATLAB R2026b; the issues of ``.scratch/characterization``
record each check.
"""

import pickle
import subprocess
import sys
from pathlib import Path
from typing import TypeVar

import pytest

from sphinxcontrib.matlab.filetypes.m.parser import Parsed, parse, reads_as
from sphinxcontrib.matlab.model import (
    ATTRIBUTE,
    CLASS,
    DATA,
    EVENT,
    FOLDER,
    FUNCTION,
    METHOD,
    SCRIPT,
    STATIC_METHOD,
    Argument,
    Attributes,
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
from sphinxcontrib.matlab.naming import ROOT

REFERENCE = ROOT.with_folder("+pkg").with_file("demo.m")
PATH = Path.cwd() / "+pkg" / "demo.m"
T = TypeVar("T", bound=Object)


def m(*lines: str) -> str:
    """Return the lines of a MATLAB text, each ended by LF."""
    return "".join(f"{line}\n" for line in lines)


def read(text: str, object_type: ObjectType = FUNCTION) -> Parsed:
    """Parse ``text`` as the file ``+pkg/demo.m``."""
    return parse(text, object_type, REFERENCE, PATH)


def member(parsed: Parsed, key: str, kind: type[T] = Object) -> T:
    """Return the member ``key`` of a parsed class, of the class ``kind``."""
    (found,) = [item for item in parsed.object.members if item.key == key]
    assert isinstance(found, kind)
    return found


def signature(parsed: Parsed) -> Signature:
    """Return the signature of a parsed function."""
    assert isinstance(parsed.object, FunctionObject)
    return parsed.object.signature


def a_class_object(parsed: Parsed) -> ClassObject:
    """Return the object of a parsed class."""
    assert isinstance(parsed.object, ClassObject)
    return parsed.object


def helps(obj: Object | Argument) -> tuple[str, int | None]:
    """Return the help text of an object and its line."""
    return obj.help_text, obj.help_line


# --- Help text of the file's object -----------------------------------------

FILE_HELP = [
    # (id, object type, text, help text, help line)
    (
        "lead-wins",
        FUNCTION,
        m("% Lead.", "function f", "% After.", "end"),
        "Lead.",
        1,
    ),
    (
        "lead-across-blank-lines",
        FUNCTION,
        m("% Lead.", "", "", "function f", "% After."),
        "Lead.",
        1,
    ),
    (
        "licence-header-is-the-lead-block",
        FUNCTION,
        m("% Copyright 2026 Someone.", "", "% The help.", "function f"),
        "Copyright 2026 Someone.",
        1,
    ),
    (
        "lead-without-text-wins-too",
        FUNCTION,
        m("%", "", "function f", "% After."),
        "",
        None,
    ),
    (
        "after-next-line",
        FUNCTION,
        m("function f(x)", "% After.", "x = 1;"),
        "After.",
        2,
    ),
    (
        "after-blank-lines",
        FUNCTION,
        m("function f", "", "", "% After.", "x = 1;"),
        "After.",
        4,
    ),
    (
        "after-arguments-block",
        FUNCTION,
        m("function f(x)", "arguments", "  x", "end", "", "% After.", "x = 1;"),
        "After.",
        6,
    ),
    (
        "on-the-end-of-arguments",
        FUNCTION,
        m("function f(x)", "arguments", "  x", "end % Not.", "% After."),
        "After.",
        5,
    ),
    (
        "declaration-line-is-not-help",
        FUNCTION,
        m("function f % Not.", "% After.", "% More."),
        "After.\nMore.",
        2,
    ),
    # MATLAB: nothing is left of the first block, so the next block counts.
    (
        "declaration-line-alone",
        FUNCTION,
        m("function f % Not.", "", "% Next block.", "x = 1;"),
        "Next block.",
        3,
    ),
    # MATLAB: a line is left, without text, so there is no help.
    (
        "declaration-line-and-empty-line",
        FUNCTION,
        m("function f % Not.", "%", "", "% Next block.", "x = 1;"),
        "",
        None,
    ),
    (
        "after-first-statement-is-not-help",
        FUNCTION,
        m("function f", "x = 1;", "% Not."),
        "",
        None,
    ),
    (
        "nested-function-help-is-not-the-parent's",
        FUNCTION,
        m("function f", "  function g", "  % Nested.", "  end", "end"),
        "",
        None,
    ),
    (
        "local-function-lead-is-not-help",
        FUNCTION,
        m("function f", "x = 1;", "end", "% Before g.", "function g", "% G."),
        "",
        None,
    ),
    (
        "section-and-separator-lines",
        FUNCTION,
        m("%% Inputs:", "%%%%%%", "%   indented", "\t%\ttab", "function f"),
        "Inputs:\n%%%%\n  indented\n\ttab",
        1,
    ),
    (
        "block-comment-lead",
        FUNCTION,
        m("%{", "Inside.", "%}", "function f"),
        "{",
        1,
    ),
    (
        "block-comment-after",
        FUNCTION,
        m("function f", "  %{", "  Inside.", "  %}", "x = 1;"),
        "{",
        2,
    ),
    (
        "white-space-only",
        FUNCTION,
        m("%   ", "%", "function f"),
        "",
        None,
    ),
    (
        "control-characters-are-kept",
        FUNCTION,
        m("% help\0 here.", "function f"),
        "help\0 here.",
        1,
    ),
    # Only ASCII white space is white space: a control character is text.
    ("control-character-only", FUNCTION, m("%\x1f", "function f"), "\x1f", 1),
    (
        "help-only-function",
        FUNCTION,
        m("% Only help.", "% More."),
        "Only help.\nMore.",
        1,
    ),
    ("help-only-class", CLASS, m("", "% Only help."), "Only help.", 2),
    ("empty", FUNCTION, "", "", None),
    (
        "class-lead-wins",
        CLASS,
        m("% Lead.", "", "classdef demo", "% After.", "end"),
        "Lead.",
        1,
    ),
    (
        "class-after",
        CLASS,
        m("classdef demo", "", "  % After.", "  properties", "  end", "end"),
        "After.",
        3,
    ),
    (
        "class-declaration-line-is-not-help",
        CLASS,
        m("classdef demo < handle % Not.", "  % After.", "end"),
        "After.",
        2,
    ),
    (
        "class-comment-after-members-is-not-help",
        CLASS,
        m("classdef demo", "  properties", "  end", "  % Not.", "end"),
        "",
        None,
    ),
    (
        "script-first-block",
        SCRIPT,
        m("% One.", "% Two.", "", "% Three.", "x = 1;"),
        "One.\nTwo.",
        1,
    ),
    ("script-blank-lines-first", SCRIPT, m("", "", "% Help.", "x = 1;"), "Help.", 3),
    # MATLAB (CHF-67): code before the first comment leaves a script without help.
    ("script-code-first", SCRIPT, m("x = 1;", "% Not.", "y = 2;"), "", None),
    (
        "script-comment-on-code-line",
        SCRIPT,
        m("x = 1; % Not.", "% Not either.", "y = 2;"),
        "",
        None,
    ),
    # MATLAB (CHF-23): a block comment gives a script `{` alone.
    ("script-block-comment", SCRIPT, m("%{", "Inside.", "%}"), "{", 1),
    (
        "script-block-comment-and-code",
        SCRIPT,
        m("%{", "Inside.", "%}", "x = 1;"),
        "{",
        1,
    ),
    (
        "script-block-comment-after-a-line",
        SCRIPT,
        m("% Line.", "%{", "Inside.", "%}"),
        "Line.",
        1,
    ),
    (
        "script-of-a-function-file",
        SCRIPT,
        m("function f", "% After."),
        "",
        None,
    ),
    (
        "function-of-a-script-file",
        FUNCTION,
        m("% Lead.", "x = 1;"),
        "Lead.",
        1,
    ),
    # MATLAB: help text goes by the lines between LFs, so a form feed does not
    # take a comment off the line of code (tests/matlab_runs/matlab-checks-14.md).
    *(
        (f"{name}-{place}", object_type, text, help_text, help_line)
        for name, end in (("form-feed", "\f"), ("vertical-tab", "\v"))
        for place, object_type, text, help_text, help_line in (
            (
                "on-the-declaration-line",
                FUNCTION,
                m(f"function f{end}% Note.", "% After.", "end"),
                "After.",
                2,
            ),
            (
                "on-the-declaration-line-alone",
                FUNCTION,
                m(f"function f{end}% Note.", "x = 1;", "end"),
                "",
                None,
            ),
            (
                "twice-on-the-declaration-line",
                FUNCTION,
                m(f"function f{end}% Note.{end}{end}% Two.", "% After.", "end"),
                "After.",
                2,
            ),
            (
                "before-a-block-comment",
                FUNCTION,
                m(f"function f{end}%{{", "Text.", "%}", "% After.", "end"),
                "",
                None,
            ),
            (
                "on-the-classdef-line",
                CLASS,
                m(f"classdef demo{end}% Note.", "% After.", "end"),
                "After.",
                2,
            ),
            # The text of a comment goes on to the LF
            # (tests/matlab_runs/matlab-checks-16.md).
            (
                "two-comments-on-a-line-of-the-lead-block",
                FUNCTION,
                m(f"% One.{end}{end}% Two.", "% Three.", "function f", "end"),
                f"One.{end}{end}% Two.\nThree.",
                1,
            ),
            (
                "the-function-on-the-line-of-the-lead-block",
                FUNCTION,
                m(f"% One.{end}function f", "end"),
                f"One.{end}function f",
                1,
            ),
            (
                "two-comments-on-a-line-of-the-block-after",
                FUNCTION,
                m("function f", f"% One.{end}{end}% Two.", "% Three.", "end"),
                f"One.{end}{end}% Two.\nThree.",
                2,
            ),
            (
                "code-on-the-last-line-of-the-block-after",
                FUNCTION,
                m("function f", "% One.", f"% Two.{end}x = 1;", "end"),
                f"One.\nTwo.{end}x = 1;",
                2,
            ),
            (
                "two-comments-on-a-line-of-a-class",
                CLASS,
                m("classdef demo", f"% One.{end}{end}% Two.", "% Three.", "end"),
                f"One.{end}{end}% Two.\nThree.",
                2,
            ),
            (
                "two-comments-on-a-line-of-a-script",
                SCRIPT,
                m(f"% One.{end}{end}% Two.", "% Three.", "x = 1;"),
                f"One.{end}{end}% Two.\nThree.",
                1,
            ),
            (
                "code-on-the-line-of-a-script",
                SCRIPT,
                f"% One.\n% Two.{end}x = 1;",
                f"One.\nTwo.{end}x = 1;",
                1,
            ),
        )
    ),
]


@pytest.mark.parametrize(
    ("object_type", "text", "help_text", "help_line"),
    [pytest.param(*row[1:], id=row[0]) for row in FILE_HELP],
)
def test_the_help_text_of_the_file(object_type, text, help_text, help_line):
    assert helps(read(text, object_type).object) == (help_text, help_line)


def test_a_method_takes_only_the_block_after():
    parsed = read(
        m(
            "classdef demo",
            "  methods",
            "    % Before.",
            "    function turn(obj)",
            "    % After.",
            "    end",
            "    function stay(obj) % Not.",
            "    end",
            "  end",
            "end",
        ),
        CLASS,
    )
    assert helps(member(parsed, "turn")) == ("After.", 5)
    assert helps(member(parsed, "stay")) == ("", None)


# --- Help text of members ---------------------------------------------------


def a_class(*lines: str) -> str:
    """Return a class whose body is ``lines``."""
    return m("classdef demo", *lines, "end")


MEMBER_HELP = [
    # (id, text of a class, key, help text, help line)
    (
        "block-above",
        a_class("properties", "  % Above.", "  % More.", "  A", "end"),
        "A",
        "Above.\nMore.",
        3,
    ),
    (
        "own-line",
        a_class("properties", "  A = 1 % Own.", "end"),
        "A",
        "Own.",
        3,
    ),
    (
        "own-line-after-semicolon",
        a_class("properties", "  A = 1; % Own.", "end"),
        "A",
        "Own.",
        3,
    ),
    (
        "block-above-wins",
        a_class("properties", "  % Above.", "  A = 1 % Own.", "end"),
        "A",
        "Above.",
        3,
    ),
    (
        "own-line-when-the-block-above-is-empty",
        a_class("properties", "  %", "  A = 1 % Own.", "end"),
        "A",
        "Own.",
        4,
    ),
    (
        "blank-line-between",
        a_class("properties", "  % Far.", "", "  A", "end"),
        "A",
        "",
        None,
    ),
    # MATLAB (CHF-28): one block between two members is the lower one's.
    (
        "between-two-upper",
        a_class("properties", "  Limit = 10", "  % Between.", "  Floor = 0", "end"),
        "Limit",
        "",
        None,
    ),
    (
        "between-two-lower",
        a_class("properties", "  Limit = 10", "  % Between.", "  Floor = 0", "end"),
        "Floor",
        "Between.",
        4,
    ),
    (
        "below-before-end",
        a_class("properties", "  A", "  % Below.", "end"),
        "A",
        "",
        None,
    ),
    (
        "first-line-on-the-member-above",
        a_class("properties", "  A = 1 % Of A.", "  % Of B.", "  B", "end"),
        "B",
        "Of B.",
        4,
    ),
    # MATLAB (CHF-68): a comment on the last line of a member over several
    # lines is no one's help.
    (
        "multiline-with-continuation",
        a_class("properties", "  Table = {'a', 1; ...", "    'b', 2} % No.", "end"),
        "Table",
        "",
        None,
    ),
    (
        "multiline-without-continuation",
        a_class("properties", "  Rows = [1 2", "    3 4] % No.", "end"),
        "Rows",
        "",
        None,
    ),
    # MATLAB (CHF-68): a comment on the first line of a member over several
    # lines is its help; the text after `...` is no comment.
    (
        "first-line-of-a-multiline-member",
        a_class("properties", "  Rows = [1 2 % First.", "    3 4]", "end"),
        "Rows",
        "First.",
        3,
    ),
    (
        "after-a-continuation-on-the-first-line",
        a_class("properties", "  Cols = [1 2 ... Cont.", "    3 4]", "end"),
        "Cols",
        "",
        None,
    ),
    # MATLAB (CHF-68): a comment on a line of two members is the first one's.
    (
        "two-members-on-one-line",
        a_class("properties", "  A = 1; B = 2 % Shared.", "end"),
        "A",
        "Shared.",
        3,
    ),
    (
        "second-member-on-one-line",
        a_class("properties", "  A = 1; B = 2 % Shared.", "end"),
        "B",
        "",
        None,
    ),
    (
        "two-events-on-one-line",
        a_class("events", "  E1, E2 % Both.", "end"),
        "E1",
        "Both.",
        3,
    ),
    (
        "second-event-on-one-line",
        a_class("events", "  E1, E2 % Both.", "end"),
        "E2",
        "",
        None,
    ),
    (
        "below-a-multiline-member",
        a_class(
            "properties", "  Rows = [1 2", "    3 4] % No.", "  % Of B.", "  B", "end"
        ),
        "B",
        "Of B.",
        5,
    ),
    (
        "block-above-a-multiline-member",
        a_class("properties", "  % Above.", "  Rows = [1 2", "    3 4]", "end"),
        "Rows",
        "Above.",
        3,
    ),
    # MATLAB: a comment on the line of a block's keyword is no one's help.
    (
        "on-the-block-line",
        a_class("properties % Not.", "  % Above.", "  A", "end"),
        "A",
        "Above.",
        3,
    ),
    (
        "on-the-block-line-alone",
        a_class("properties % Not.", "  A", "end"),
        "A",
        "",
        None,
    ),
    (
        "all-lines-of-a-block-comment",
        a_class("properties", "  %{", "  Inside.", "  %}", "  A", "end"),
        "A",
        "{\n  Inside.\n}",
        3,
    ),
    (
        "event",
        a_class("events", "  % Above.", "  Moved", "  Stopped % Own.", "end"),
        "Moved",
        "Above.",
        3,
    ),
    (
        "event-own-line",
        a_class("events", "  % Above.", "  Moved", "  Stopped % Own.", "end"),
        "Stopped",
        "Own.",
        5,
    ),
    (
        "enumeration-member",
        a_class(
            "enumeration", "  Red (1, 0, 0) % Own.", "  % Above.", "  Green", "end"
        ),
        "Green",
        "Above.",
        4,
    ),
    # The property below a %{ that follows code is one, and the text of the
    # comment is the file's (tests/matlab_runs/matlab-checks-11.md).
    (
        "below-an-inline-opener",
        a_class("properties", "  A = 1; %{", "  B % Own.", "end"),
        "B",
        "Own.",
        4,
    ),
    (
        "an-inline-opener",
        a_class("properties", "  A = 1; %{", "  B % Own.", "end"),
        "A",
        "{",
        3,
    ),
    (
        "abstract-signature",
        a_class("methods (Abstract)", "  r = area(obj) % Own.", "end"),
        "area",
        "Own.",
        3,
    ),
    # A form feed ends a line of code; the lines are those between LFs.
    (
        "form-feed-after-the-block-above",
        a_class("properties", "  % Above.\f", "  % More.\f", "  A", "end"),
        "A",
        "Above.\nMore.",
        3,
    ),
    (
        "form-feed-in-the-block-above",
        a_class("properties", "  % Above.\f% More.", "  A", "end"),
        "A",
        "Above.\f% More.",
        3,
    ),
    (
        "form-feed-in-a-block-comment",
        a_class("properties", "  %{\f", "  Above.", "\f", "  %}\f", "  A", "end"),
        "A",
        "{\f\n  Above.\n\f\n}",
        3,
    ),
    # The comment is on the line of B, so it is B's help and not A's
    # (tests/matlab_runs/matlab-checks-14.md).
    (
        "form-feed-before-the-comment",
        a_class("properties", "  B = 1;\f  % Of B.", "  A", "end"),
        "A",
        "",
        None,
    ),
    (
        "form-feed-before-the-members-own-comment",
        a_class("properties", "  B = 1;\f  % Of B.", "  A", "end"),
        "B",
        "Of B.",
        3,
    ),
    (
        "form-feed-after-the-keyword-of-the-block",
        a_class("properties\f% No one's.", "  A", "end"),
        "A",
        "",
        None,
    ),
    (
        "form-feeds-between-two-comments-of-a-line",
        a_class("properties", "  A = 1 % Own.\f\f% More.", "end"),
        "A",
        "Own.\f\f% More.",
        3,
    ),
    (
        "form-feed-after-a-block-comment",
        a_class("properties", "  %{", "  Text.", "  %}\f% Above.", "  A", "end"),
        "A",
        "Above.",
        5,
    ),
    # MATLAB: a member with anything before it on its line has no help, and the
    # first comment of the line is the first member's, also when it stands inside
    # a member (tests/matlab_runs/matlab-checks-15.md).
    (
        "block-above-two-members-the-first",
        a_class("properties", "  % Above.", "  B = 1; A = 1 % Own.", "end"),
        "B",
        "Above.",
        3,
    ),
    (
        "block-above-two-members-the-second",
        a_class("properties", "  % Above.", "  B = 1; A = 1 % Own.", "end"),
        "A",
        "",
        None,
    ),
    (
        "after-the-keyword-of-the-block",
        a_class("properties, A = 1 % Own.", "end"),
        "A",
        "",
        None,
    ),
    (
        "inside-the-second-member",
        a_class("properties", "  A = 1; B = [1 % Inside.", "  2];", "end"),
        "A",
        "Inside.",
        3,
    ),
    (
        "after-a-member-over-two-lines",
        a_class("properties", "  B = [1", "  2]; A = 1 % Own.", "end"),
        "A",
        "",
        None,
    ),
    *(
        (f"{name}-{place}", a_class(*lines, "end"), key, help_text, help_line)
        for name, end in (("form-feed", "\f"), ("vertical-tab", "\v"))
        for place, lines, key, help_text, help_line in (
            (
                "keyword-note-member",
                (f"properties{end}% Note.{end}A = 1 % Own.",),
                "A",
                "",
                None,
            ),
            (
                "note-member",
                ("properties", "  % Above.", f"  % Note.{end}A = 1 % Own."),
                "A",
                "",
                None,
            ),
            (
                "member-note-member",
                ("properties", f"  B = 1 % Note.{end}A = 1 % Own."),
                "A",
                "",
                None,
            ),
            (
                "member-note-member-the-first",
                ("properties", f"  B = 1 % Note.{end}A = 1 % Own."),
                "B",
                f"Note.{end}A = 1 % Own.",
                3,
            ),
            (
                "enumeration-keyword-note-member",
                (f"enumeration{end}% Note.{end}A % Own.",),
                "A",
                "",
                None,
            ),
            (
                "events-keyword-note-member",
                (f"events{end}% Note.{end}A % Own.",),
                "A",
                "",
                None,
            ),
            (
                "abstract-keyword-note-member",
                (f"methods (Abstract){end}% Note.{end}A(x) % Own.",),
                "A",
                "",
                None,
            ),
            (
                "inside-the-member-and-after-it",
                ("properties", f"  A = [1 % Inside.{end}2]; % Own."),
                "A",
                f"Inside.{end}2]; % Own.",
                3,
            ),
            # The text of a comment goes on to the LF
            # (tests/matlab_runs/matlab-checks-16.md).
            (
                "two-comments-end-the-block-above",
                ("properties", "  % One.", f"  % Two.{end}{end}% Three.", "  A"),
                "A",
                f"One.\nTwo.{end}{end}% Three.",
                3,
            ),
            (
                "two-comments-start-the-block-above",
                ("properties", f"  % One.{end}{end}% Two.", "  % Three.", "  A"),
                "A",
                f"One.{end}{end}% Two.\nThree.",
                3,
            ),
            (
                "three-comments-above",
                ("properties", f"  % One.{end}{end}% Two.{end}{end}% Three.", "  A"),
                "A",
                f"One.{end}{end}% Two.{end}{end}% Three.",
                3,
            ),
            (
                "blanks-between-two-comments-above",
                ("properties", "  % One.", f"  % Two.{end}  {end}  % Three.", "  A"),
                "A",
                f"One.\nTwo.{end}  {end}  % Three.",
                3,
            ),
            (
                "comment-and-member-above",
                ("properties", f"  % Above.{end}B = 1 % Of B.", "  A"),
                "A",
                f"Above.{end}B = 1 % Of B.",
                3,
            ),
            (
                "two-comments-one-apart-after-the-member",
                ("properties", f"  A = 1 % One.{end}% Two."),
                "A",
                f"One.{end}% Two.",
                3,
            ),
            (
                "two-comments-after-a-block-comment",
                (
                    "properties",
                    "  %{",
                    "  Text.",
                    f"  %}}{end}% One.{end}{end}% Two.",
                    "  A",
                ),
                "A",
                f"One.{end}{end}% Two.",
                5,
            ),
        )
    ),
]


@pytest.mark.parametrize(
    ("text", "key", "help_text", "help_line"),
    [pytest.param(*row[1:], id=row[0]) for row in MEMBER_HELP],
)
def test_the_help_text_of_a_member(text, key, help_text, help_line):
    assert helps(member(read(text, CLASS), key)) == (help_text, help_line)


def test_the_help_text_of_an_argument_follows_the_member_rule():
    parsed = read(
        m(
            "function f(a, b, c)",
            "arguments",
            "  % Above a.",
            "  a",
            "  b % Own b.",
            "  c = [1 ...",
            "    2] % No one's.",
            "end",
        )
    )
    assert [helps(argument) for argument in signature(parsed).inputs] == [
        ("Above a.", 3),
        ("Own b.", 5),
        ("", None),
    ]


# --- Declarations -----------------------------------------------------------

ONLY_ARGUMENTS = [
    # (id, declaration line, inputs, outputs, whether in brackets)
    ("no-parentheses", "function f", (), (), False),
    ("empty-parentheses", "function f()", (), (), False),
    ("one-output", "function y = f(x)", ("x",), ("y",), False),
    ("one-in-brackets", "function [y] = f(x)", ("x",), ("y",), True),
    (
        "outputs",
        "function [a, b] = f(x, ~, varargin)",
        ("x", "~", "varargin"),
        ("a", "b"),
        True,
    ),
    ("no-outputs", "function [] = f(x)", ("x",), (), True),
    ("varargout", "function varargout = f()", (), ("varargout",), False),
    (
        "continuation-lines",
        "function [a, ...\n    b] = f(x, ... comment\n    y)",
        ("x", "y"),
        ("a", "b"),
        True,
    ),
]


@pytest.mark.parametrize(
    ("line", "inputs", "outputs", "brackets"),
    [pytest.param(*row[1:], id=row[0]) for row in ONLY_ARGUMENTS],
)
def test_the_names_of_a_declaration_line(line, inputs, outputs, brackets):
    declared = signature(read(m(line, "end")))
    assert tuple(argument.name for argument in declared.inputs) == inputs
    assert tuple(argument.name for argument in declared.outputs) == outputs
    assert declared.brackets is brackets


INPUT = Attributes()
REPEATING = Attributes((("Input", True), ("Repeating", True)))
OUTPUT = Attributes((("Output", True),))


def test_arguments_blocks_fill_the_arguments():
    parsed = read(
        m(
            "function [out, ~] = f(x, ~, opts)",
            "% Help.",
            "arguments",
            "  x (1,:) double {mustBePositive, mustBeLessThan(x, 3)} = [1 2 ...",
            "     3]",
            "  ~",
            "  opts.Name char = 'a'",
            "  opts.Size (1,1) double = 2",
            "  opts.Name string",
            "end",
            "arguments (Input, Repeating)",
            "  extra pkg.Thing",
            "end",
            "arguments (Output)",
            "  out logical",
            "end",
            "x = 1;",
            "arguments",
            "  late",
            "end",
        )
    )
    assert parsed.object == FunctionObject(
        object_type=FUNCTION,
        help_text="Help.",
        help_line=2,
        line=1,
        signature=Signature(
            inputs=(
                Argument(
                    "x",
                    size=("1", ":"),
                    type="double",
                    validators=("mustBePositive", "mustBeLessThan(x, 3)"),
                    default="[1 2\n3]",
                ),
                Argument("~"),
                Argument(
                    "opts",
                    fields=(
                        Argument(
                            "opts.Size", size=("1", "1"), type="double", default="2"
                        ),
                        Argument("opts.Name", type="string"),
                    ),
                ),
                Argument("extra", type="pkg.Thing", attributes=REPEATING),
            ),
            outputs=(Argument("out", type="logical", attributes=OUTPUT), Argument("~")),
            brackets=True,
        ),
    )


def test_an_argument_line_after_its_fields_keeps_them():
    parsed = read(
        m("function f(opts)", "arguments", "  opts.A", "  opts struct", "end")
    )
    assert signature(parsed).inputs == (
        Argument("opts", type="struct", fields=(Argument("opts.A"),)),
    )


DEFAULTS = [
    # (id, the text after `=`, the default)
    ("number", "1", "1"),
    ("expression", "zeros(3, 1) + 2", "zeros(3, 1) + 2"),
    ("string", '"a b"', '"a b"'),
    # CHF-40: line breaks stay, `...` and the rest of its line go.
    ("continuation", "{'a', 1; ...  the rest\n        'b', 2}", "{'a', 1;\n'b', 2}"),
    ("without-continuation", "[1 2\n        3 4\n        5 6]", "[1 2\n3 4\n5 6]"),
    # On the first line the comment would be the property's help (CHF-68).
    ("comment-inside", "[1 2\n        3 4 % note\n        5 6]", "[1 2\n3 4\n5 6]"),
    ("value-on-the-next-line", "...\n        5", "5"),
    ("dots-in-a-string", "'a...b'", "'a...b'"),
]


@pytest.mark.parametrize(
    ("written", "default"), [pytest.param(*row[1:], id=row[0]) for row in DEFAULTS]
)
def test_a_default_is_its_source_text(written, default):
    parsed = read(a_class("properties", f"  A = {written}", "end"), CLASS)
    assert member(parsed, "A") == Property(
        object_type=ATTRIBUTE, key="A", line=3, default=default
    )


PROPERTIES = [
    # (id, the property line, its size, type and validators)
    ("name-only", "A", (), "", ()),
    ("size", "A (1,:)", ("1", ":"), "", ()),
    ("type", "A double", (), "double", ()),
    ("dotted-type", "A pkg.Thing", (), "pkg.Thing", ()),
    ("validators", "A {mustBeNumeric}", (), "", ("mustBeNumeric",)),
    ("all", "A (2,2) single {mustBeReal}", ("2", "2"), "single", ("mustBeReal",)),
    ("old-scalar", "A@double scalar", ("1", "1"), "double", ()),
    ("old-vector", "A@double vector", (":", "1"), "double", ()),
    ("old-matrix", "A@double matrix", (":", ":"), "double", ()),
    ("old-class-only", "A@char", (), "char", ()),
    # Broken lines: what parsed is read.
    ("garbage-inside", "A double @@ = 1", (), "", ()),
    ("size-word-without-at", "A double scalar", (), "double", ()),
]


@pytest.mark.parametrize(
    ("line", "size", "kind", "validators"),
    [pytest.param(*row[1:], id=row[0]) for row in PROPERTIES],
)
def test_a_property_declares_its_size_type_and_validators(line, size, kind, validators):
    found = member(
        read(a_class("properties", f"  {line}", "end"), CLASS), "A", Property
    )
    assert (found.size, found.type, found.validators) == (size, kind, validators)


def test_a_class_reads_its_declaration_and_members_in_file_order():
    parsed = read(
        m(
            "classdef (Sealed) demo < handle & pkg.Base",
            "  events (ListenAccess = protected)",
            "    Moved",
            "  end",
            "  properties (Constant)",
            "    Limit = 10",
            "  end",
            "  methods (Static)",
            "    function r = make(x)",
            "    end",
            "    function v = get.Limit(obj)",
            "    end",
            "    function set.Limit(obj, v)",
            "    end",
            "    function obj = pkg.Other(obj)",
            "    end",
            "    function d = double(obj)",
            "    end",
            "  end",
            "  methods",
            "    helper(obj)",
            "    other(obj)",
            "    helper(obj, x)",
            "  end",
            "  methods (Abstract)",
            "    [a, b] = area(obj, ~)",
            "  end",
            "  enumeration",
            "    Red (1, 0, foo(1))",
            "    Green",
            "  end",
            "end",
            "function local",
            "end",
        ),
        CLASS,
    )
    static = Attributes((("Static", True),))
    abstract = Attributes((("Abstract", True),))
    assert parsed == Parsed(
        ClassObject(
            object_type=CLASS,
            line=1,
            members=(
                Event(
                    object_type=EVENT,
                    key="Moved",
                    line=3,
                    attributes=Attributes((("ListenAccess", "protected"),)),
                ),
                Property(
                    object_type=ATTRIBUTE,
                    key="Limit",
                    line=6,
                    attributes=Attributes((("Constant", True),)),
                    default="10",
                ),
                Method(
                    object_type=STATIC_METHOD,
                    key="make",
                    line=9,
                    signature=Signature((Argument("x"),), (Argument("r"),)),
                    attributes=static,
                ),
                Method(
                    object_type=STATIC_METHOD,
                    key="double",
                    line=17,
                    signature=Signature((Argument("obj"),), (Argument("d"),)),
                    attributes=static,
                ),
                Method(
                    object_type=METHOD,
                    key="area",
                    line=26,
                    signature=Signature(
                        (Argument("obj"), Argument("~")),
                        (Argument("a"), Argument("b")),
                        brackets=True,
                    ),
                    attributes=abstract,
                ),
                EnumerationMember(
                    object_type=ATTRIBUTE,
                    key="Red",
                    line=29,
                    arguments=("1", "0", "foo(1)"),
                ),
                EnumerationMember(object_type=ATTRIBUTE, key="Green", line=30),
            ),
            attributes=Attributes((("Sealed", True),)),
            superclasses=("handle", "pkg.Base"),
            declarations=(
                MethodDeclaration("other"),
                MethodDeclaration("helper"),
                MethodDeclaration("area", abstract),
            ),
        ),
    )


def test_signatures_without_a_body_keep_dotted_names_as_declarations():
    parsed = read(a_class("methods (Abstract)", "  r = get.Value(obj)", "end"), CLASS)
    assert parsed.object.members == ()
    assert a_class_object(parsed).declarations == (
        MethodDeclaration("get.Value", Attributes((("Abstract", True),))),
    )


# --- Attribute values -------------------------------------------------------

ATTRIBUTES = [
    # (id, attributes as written, the items)
    ("logical-name", "Abstract", (("Abstract", True),)),
    ("other-name", "Test", (("Test", None),)),
    ("negated-name", "~Hidden", (("Hidden", False),)),
    ("true", "Sealed = true", (("Sealed", True),)),
    ("false", "Sealed = false", (("Sealed", False),)),
    ("one", "Sealed = 1", (("Sealed", True),)),
    ("zero", "Sealed = 0", (("Sealed", False),)),
    ("decimal", "Sealed = 0.5", (("Sealed", True),)),
    ("decimal-zero", "Sealed = 0.0e3", (("Sealed", False),)),
    ("not-true", "Hidden = ~true", (("Hidden", False),)),
    ("not-zero", "Hidden = ~0", (("Hidden", True),)),
    ("not-not-true", "Hidden = ~~true", (("Hidden", True),)),
    ("not-other", "Hidden = ~value", (("Hidden", "~value"),)),
    (
        "metaclasses",
        "AllowedSubclasses = {?A, ?pkg.B}",
        (("AllowedSubclasses", ("?A", "?pkg.B")),),
    ),
    ("strings", "Tags = {'a', 'b'}", (("Tags", ("'a'", "'b'")),)),
    ("empty-cell", "AllowedSubclasses = {}", (("AllowedSubclasses", ()),)),
    ("word", "Access = private", (("Access", "private"),)),
    ("quoted", "Access = 'private'", (("Access", "'private'"),)),
    ("metaclass", "Access = ?Friend", (("Access", "?Friend"),)),
    ("hexadecimal", "Sealed = 0x1", (("Sealed", "0x1"),)),
    ("order", "Sealed, Abstract = false", (("Sealed", True), ("Abstract", False))),
    ("twice", "Sealed, Hidden, Sealed = false", (("Hidden", True), ("Sealed", False))),
    ("garbage-left-out", "Sealed, 3, @", (("Sealed", True),)),
    ("unreadable-name-left-out", "Sealed, = 3", (("Sealed", True),)),
]


@pytest.mark.parametrize(
    ("written", "items"), [pytest.param(*row[1:], id=row[0]) for row in ATTRIBUTES]
)
def test_an_attribute_value(written, items):
    parsed = read(m(f"classdef ({written}) demo", "end"), CLASS)
    assert a_class_object(parsed).attributes == Attributes(items)


# --- Broken code ------------------------------------------------------------

BROKEN = [
    # (id, object type, text, found, syntax error, error line)
    ("clean", FUNCTION, m("function f", "end"), FUNCTION, False, None),
    ("empty", FUNCTION, "", None, False, None),
    ("comments-only", SCRIPT, m("% A.", "%{", "B.", "%}"), None, False, None),
    ("script", SCRIPT, m("x = 1;"), SCRIPT, False, None),
    (
        "unbalanced-parenthesis",
        FUNCTION,
        m("function y = f(x)", "  y = (x;", "end"),
        FUNCTION,
        True,
        2,
    ),
    (
        "broken-declaration-line",
        FUNCTION,
        m("function [a, = f(", "x = 1;", "end"),
        FUNCTION,
        True,
        1,
    ),
    ("function-assigned", FUNCTION, m("function = 1;"), None, True, 1),
    ("classdef-assigned", CLASS, m("% Help.", "classdef = 3;"), None, True, 2),
    (
        "garbage-in-methods",
        CLASS,
        a_class("methods", "  @@@ garbage ((", "  function m(obj)", "  end", "end"),
        CLASS,
        True,
        3,
    ),
    # The break starts on line 4; the error node inside it starts on line 5.
    (
        "break-over-two-lines",
        FUNCTION,
        m(
            "function demo(a, b)",
            "arguments",
            "a double",
            "@@@ (",
            "b char",
            "end",
            "end",
        ),
        FUNCTION,
        True,
        4,
    ),
    # MATLAB: MATLAB:m_unterminated_block_comment at line 3
    # (tests/matlab_runs/matlab-checks-4.md, section 5).
    (
        "block-comment-without-end",
        SCRIPT,
        m("%{", "Text."),
        None,
        True,
        3,
    ),
    # MATLAB: a %{ after code is a comment to the end of its line
    # (tests/matlab_runs/matlab-checks-11.md).
    (
        "inline-opener",
        SCRIPT,
        m("% Help.", "x = 1; %{", "x = 2;"),
        SCRIPT,
        False,
        None,
    ),
    ("inline-opener-and-blanks", SCRIPT, m("x = 1 %{ \t", "y"), SCRIPT, False, None),
    ("inline-opener-in-a-matrix", SCRIPT, m("x = [1 %{", "2];"), SCRIPT, False, None),
    (
        "inline-opener-after-a-keyword",
        SCRIPT,
        m("if true %{", "x = 2;", "end"),
        SCRIPT,
        False,
        None,
    ),
    ("inline-opener-hides-no-error", SCRIPT, m("x = 1; %{", "y = (;"), SCRIPT, True, 2),
    (
        "inline-opener-then-a-block",
        SCRIPT,
        m("x = 1; %{", "x = 2;", "%{", "Text.", "%}"),
        SCRIPT,
        False,
        None,
    ),
    (
        "inline-opener-then-an-open-block",
        SCRIPT,
        m("x = 1; %{", "  %{", "Text."),
        SCRIPT,
        True,
        4,
    ),
    (
        "inline-opener-in-a-block",
        SCRIPT,
        m("%{", "Text %{", "%}", "x = 1;"),
        SCRIPT,
        False,
        None,
    ),
    # MATLAB: in a block, a mark after a % is text, which the grammar takes for a
    # mark (tests/matlab_runs/matlab-checks-23.md, section 4).
    *(
        (
            f"{name}-in-a-block",
            SCRIPT,
            m("%{", line, ")", "%}", "y"),
            SCRIPT,
            False,
            None,
        )
        for name, line in (
            ("closer-after-a-percent", "% %}"),
            ("closer-after-percents", "%%}"),
            ("opener-after-a-percent", "% %{"),
            ("opener-after-percents", "%%{"),
        )
    ),
    # MATLAB: a form feed and a vertical tab end a line, and only spaces and tabs
    # may stand beside a mark (tests/matlab_runs/matlab-checks-12.md). The
    # grammar takes a no-break space for a blank on Windows, an em space on Linux.
    *(
        (f"{name}-{place}", SCRIPT, text, SCRIPT, line is not None, line)
        for name, blank, ends_line in (
            ("form-feed", "\f", True),
            ("vertical-tab", "\v", True),
            ("no-break-space", "\xa0", False),
            ("em-space", "\u2003", False),
        )
        for place, text, line in (
            ("after-an-inline-opener", m(f"x = 1; %{{{blank}", "x = 2;"), None),
            (
                "before-an-opener",
                m("x = 1;", f"{blank}%{{", ")", "%}"),
                None,
            ),
            (
                "after-an-opener",
                m("x = 1;", f"%{{{blank}", ")", "%}"),
                None if ends_line else 3,
            ),
            (
                "before-a-closer",
                m("x = 1;", "%{", ")", f"{blank}%}}"),
                None if ends_line else 5,
            ),
            (
                "after-a-closer",
                m("x = 1;", "%{", ")", f"%}}{blank}"),
                None if ends_line else 5,
            ),
        )
        # The grammar takes this blank for code on one system and not on another,
        # so the line of the error differs.
        if ends_line or place != "before-an-opener"
    ),
    # The line end counts for the code, not for the number of a line
    # (tests/matlab_runs/matlab-checks-13.md).
    *(
        (f"{name}-{place}", SCRIPT, text, SCRIPT, line is not None, line)
        for name, end in (("form-feed", "\f"), ("vertical-tab", "\v"))
        for place, text, line in (
            (
                "between-a-closer-and-code",
                m("x = 1;", "%{", ")", f"%}}{end}x = x + 1;"),
                None,
            ),
            (
                "between-a-closer-and-an-error",
                m("x = 1;", "%{", ")", f"%}}{end}x = (;"),
                4,
            ),
            ("for-every-line-end", f"x = 1;{end}%{{{end}){end}%}}{end}x = 2;", None),
            (
                "in-nested-blocks",
                m(f"%{{{end}%{{", f"){end}%}}", ")", f"%}}{end}x = 2;"),
                None,
            ),
            ("before-an-error", m(f"x = 1;{end}x = 2;", "x = (;"), 2),
            ("in-a-comment-before-an-error", m(f"% Text.{end}x = (;"), 1),
            ("in-a-matrix", m(f"x = [1{end}2];"), None),
            ("after-three-dots", m(f"x = 1 + ...{end}1;"), None),
            ("in-a-text", m(f"x = 'a{end}b';"), 1),
        )
    ),
    (
        "marks-in-a-text",
        SCRIPT,
        m("x = '%{';", 'y = "%}";', "z = ["),
        SCRIPT,
        True,
        3,
    ),
    (
        "dotted-abstract-signature",
        CLASS,
        a_class("methods (Abstract)", "  r = pkg.Conv(o)", "  y = other(o)", "end"),
        CLASS,
        False,
        None,
    ),
    # MATLAB runs each of these (tests/matlab_runs/matlab-checks-23.md, sections 1
    # to 3).
    *(
        (name, SCRIPT, text, SCRIPT, False, None)
        for name, text in (
            ("tab-after-a-command", m("if false", "  edit\tf.m", "end")),
            ("transposed-end", m("y = 1:2;", "x = y(end');")),
            ("statement-after-a-functions-end", m("function f", "end x = 2;")),
            ("ctrl-z", m("x = 2;", "\x1a")),
            ("ctrl-z-then-text", m("x = 2;", "\x1ax = (", "x = 3;")),
            ("ctrl-z-after-code", m("x = 2; \x1a x = (", "x = 3;")),
        )
    ),
    # The error node spans the file from the classdef to its end.
    (
        "classdef-without-end",
        CLASS,
        m("% Help.", "classdef demo", "  properties", "    A", "  end"),
        CLASS,
        True,
        None,
    ),
]
# What a declaration is that did not parse; the object type is the one read.
DECLARATIONS = [
    # (id, text, what it reads as)
    ("function-alone", m("function"), None),
    ("function-then-a-line", m("function", "f(x)"), None),
    ("function-indexed", m("function(1) = 3;"), None),
    ("classdef-indexed", m("classdef(1) = 3;"), None),
    ("function-with-outputs", m("function [a] =", "x = 1;"), FUNCTION),
    ("function-named-for", m("function for()", "x = 1;", "end"), FUNCTION),
    ("class-named-for", m("classdef for", "end"), CLASS),
    ("attributes", m("classdef (Sealed) demo", "properties", "A", "end"), CLASS),
    (
        "attributes-and-a-continuation",
        m("classdef (Sealed) ... Note.", "demo < handle", "methods", "end"),
        CLASS,
    ),
    ("after-separators", m(";", "classdef demo", "properties", "A", "end"), CLASS),
    # The root of the tree is the error node, with no named node but the comment.
    ("two-names-then-a-comment", m("", "classdef x y", "", "%}"), CLASS),
    # The error node starts at the separators above the declaration.
    ("broken-after-a-blank-line", '\nclassdef (,?"', None),
    ("garbage-first", m("@@@", "classdef demo", "end"), SCRIPT),
    # The root of the tree is the error node.
    ("some-functions-without-end", m("function a", "function b", "end", "x"), FUNCTION),
    # MATLAB: a script (tests/matlab_runs/matlab-checks-17.md, section 2).
    ("local-function-then-code", m("function f", "end", "f"), SCRIPT),
    (
        "local-functions-then-code",
        m("function f", "end", "function g", "end", "f"),
        SCRIPT,
    ),
    (
        "code-between-functions",
        m("function f", "end", "f", "function g", "end"),
        SCRIPT,
    ),
    # MATLAB: a function (the same section).
    ("function-then-a-comment", m("function f", "end", "% A."), FUNCTION),
    ("function-then-separators", m("function f", "end;", ";,"), FUNCTION),
    # MATLAB: neither parses, so the first line decides (the same section).
    ("one-end-too-many", m("function f", "end", "end"), FUNCTION),
    ("broken-code-after", m("function f", "end", "disp(f("), FUNCTION),
    ("class-then-code", m("classdef demo", "end", "x = 1;"), CLASS),
    ("class-then-a-function", m("classdef demo", "end", "function f", "end"), CLASS),
    ("two-functions-without-end", m("function f", "x", "function g", "y"), FUNCTION),
]


@pytest.mark.parametrize(
    ("text", "found"),
    [pytest.param(*row[1:], id=row[0]) for row in DECLARATIONS],
)
def test_what_a_declaration_reads_as(text, found):
    assert reads_as(text) is found


@pytest.mark.parametrize(
    ("object_type", "text", "found", "syntax_error", "error_line"),
    [pytest.param(*row[1:], id=row[0]) for row in BROKEN],
)
def test_what_the_code_reads_as_and_its_first_error(
    object_type, text, found, syntax_error, error_line
):
    parsed = read(text, object_type)
    assert reads_as(text) is found
    assert (parsed.syntax_error, parsed.error_line) == (syntax_error, error_line)


def test_a_classdef_without_its_end_keeps_its_help_and_members():
    parsed = read(
        m(
            "classdef demo < handle",
            "  % After.",
            "  properties",
            "    A = 1 % Of A.",
            "  end",
            "  methods",
            "    function obj = demo()",
            "      % Of demo.",
            "    end",
            "  end",
        ),
        CLASS,
    )
    assert parsed.object == ClassObject(
        object_type=CLASS,
        help_text="After.",
        help_line=2,
        line=1,
        members=(
            Property(
                object_type=ATTRIBUTE,
                key="A",
                help_text="Of A.",
                help_line=4,
                line=4,
                default="1",
            ),
            Method(
                object_type=METHOD,
                key="demo",
                help_text="Of demo.",
                help_line=8,
                line=7,
                signature=Signature(outputs=(Argument("obj"),)),
            ),
        ),
        superclasses=("handle",),
    )


def test_garbage_in_a_methods_block_keeps_the_other_members():
    parsed = read(
        m(
            "classdef demo",
            "  % Help.",
            "  properties",
            "    P",
            "  end",
            "  methods",
            "    @@@ garbage ((",
            "    function m(obj)",
            "      % Of m.",
            "    end",
            "  end",
            "end",
        ),
        CLASS,
    )
    assert helps(parsed.object) == ("Help.", 2)
    assert [item.key for item in parsed.object.members] == ["P", "m"]
    assert helps(member(parsed, "m")) == ("Of m.", 9)


BROKEN_OBJECTS = [
    # (id, object type, text, the object)
    (
        "function-assigned",
        FUNCTION,
        m("% Help.", "function = 1;"),
        FunctionObject(object_type=FUNCTION, help_text="Help.", help_line=1, line=2),
    ),
    (
        "classdef-assigned",
        CLASS,
        m("classdef = 3;"),
        ClassObject(object_type=CLASS, line=1),
    ),
    (
        "script-read-as-function",
        FUNCTION,
        m("% Help.", "x = 1;", "function g", "% G.", "end"),
        FunctionObject(object_type=FUNCTION, help_text="Help.", help_line=1),
    ),
    (
        "function-read-as-class",
        CLASS,
        m("% Help.", "function f(x)", "end"),
        ClassObject(object_type=CLASS, help_text="Help.", help_line=1),
    ),
    (
        "class-read-as-function",
        FUNCTION,
        m("classdef demo", "% After.", "end"),
        FunctionObject(object_type=FUNCTION),
    ),
    (
        "class-read-as-script",
        SCRIPT,
        m("% Help.", "classdef demo", "end"),
        ScriptObject(object_type=SCRIPT, help_text="Help.", help_line=1),
    ),
    # Recovery adds no name: what shares a line with an error is a fragment.
    (
        "no-argument-from-a-break",
        FUNCTION,
        m(
            "function demo(a, b)",
            "arguments",
            "a double",
            "@@@ (",
            "b char",
            "end",
            "end",
        ),
        FunctionObject(
            object_type=FUNCTION,
            line=1,
            signature=Signature((Argument("a", type="double"), Argument("b"))),
        ),
    ),
    (
        "no-member-from-a-dotted-signature",
        CLASS,
        a_class("methods", "  pkg.Conv(o)", "  r = pkg.Conv(o)", "end"),
        ClassObject(
            object_type=CLASS, line=1, declarations=(MethodDeclaration("pkg.Conv"),)
        ),
    ),
    (
        "no-member-from-a-dotted-abstract-signature",
        CLASS,
        a_class("methods (Abstract)", "  r = pkg.Conv(o)", "end"),
        ClassObject(
            object_type=CLASS,
            line=1,
            declarations=(
                MethodDeclaration("pkg.Conv", Attributes((("Abstract", True),))),
            ),
        ),
    ),
    (
        "unreadable-names-are-left-out",
        CLASS,
        a_class("properties", "  a.b = 1", "end", "enumeration", "  (1)", "end"),
        ClassObject(object_type=CLASS, line=1),
    ),
]


@pytest.mark.parametrize(
    ("object_type", "text", "expected"),
    [pytest.param(*row[1:], id=row[0]) for row in BROKEN_OBJECTS],
)
def test_the_object_of_code_that_does_not_read_as_its_type(object_type, text, expected):
    assert read(text, object_type).object == expected


# --- Warnings ---------------------------------------------------------------


def invalid(message: str, line: int | None) -> ProjectWarning:
    """Return a mat.invalid_matlab warning about the file."""
    return ProjectWarning("invalid_matlab", f"/+pkg/demo.m {message}", PATH, line)


WARNINGS = [
    # (id, object type, text, the warnings)
    (
        "dotted-function-name",
        FUNCTION,
        m("function pkg.f(x)", "end"),
        (
            invalid(
                "declares the dotted function name pkg.f; MATLAB allows dotted names "
                "only in a classdef file. It is documented under its file name.",
                1,
            ),
        ),
    ),
    (
        "dotted-function-name-on-a-later-line",
        FUNCTION,
        m("function y = ...", "    pkg.f(x)", "end"),
        (
            invalid(
                "declares the dotted function name pkg.f; MATLAB allows dotted names "
                "only in a classdef file. It is documented under its file name.",
                2,
            ),
        ),
    ),
    ("function-named-unlike-its-file", FUNCTION, m("function other", "end"), ()),
    ("dotted-name-read-as-script", SCRIPT, m("function pkg.f(x)", "end"), ()),
    (
        "class-named-unlike-its-file",
        CLASS,
        m("% Help.", "classdef Other", "end"),
        (
            invalid(
                "declares the class Other, but its file is demo.m; MATLAB requires a "
                "classdef file to be named after its class. It is documented under "
                "its file name.",
                2,
            ),
        ),
    ),
    (
        "letter-case-counts",
        CLASS,
        m("classdef Demo", "end"),
        (
            invalid(
                "declares the class Demo, but its file is demo.m; MATLAB requires a "
                "classdef file to be named after its class. It is documented under "
                "its file name.",
                1,
            ),
        ),
    ),
    (
        "class-without-end-named-unlike-its-file",
        CLASS,
        m("classdef Other", "  properties"),
        (
            invalid(
                "declares the class Other, but its file is demo.m; MATLAB requires a "
                "classdef file to be named after its class. It is documented under "
                "its file name.",
                1,
            ),
        ),
    ),
    ("class-named-like-its-file", CLASS, m("classdef demo", "end"), ()),
    (
        "key-declared-three-times",
        CLASS,
        a_class(
            "properties",
            "  Value",
            "end",
            "methods",
            "  function Value(obj)",
            "  end",
            "end",
            "events",
            "  Value",
            "end",
        ),
        (
            invalid(
                "declares 'Value' more than once (lines 3 and 10); the declaration "
                "at line 10 is documented.",
                3,
            ),
            invalid(
                "declares 'Value' more than once (lines 6 and 10); the declaration "
                "at line 10 is documented.",
                6,
            ),
        ),
    ),
]


@pytest.mark.parametrize(
    ("object_type", "text", "warnings"),
    [pytest.param(*row[1:], id=row[0]) for row in WARNINGS],
)
def test_the_warnings_of_the_code(object_type, text, warnings):
    assert read(text, object_type).warnings == warnings


def test_a_key_declared_twice_keeps_the_last_at_its_place():
    parsed = read(
        a_class("properties", "  A = 1", "  B", "end", "events", "  A % Last.", "end"),
        CLASS,
    )
    assert parsed.object.members == (
        Property(object_type=ATTRIBUTE, key="B", line=4),
        Event(object_type=EVENT, key="A", help_text="Last.", help_line=7, line=7),
    )


def test_a_method_that_gives_way_to_a_property_stays_declared():
    parsed = a_class_object(
        read(
            a_class(
                *("methods (Static)", "  function A()", "  end", "end"),
                *("properties", "  A", "end"),
            ),
            CLASS,
        )
    )
    assert parsed.members == (Property(object_type=ATTRIBUTE, key="A", line=7),)
    assert parsed.declarations == (
        MethodDeclaration("A", Attributes((("Static", True),))),
    )


# --- Invariants -------------------------------------------------------------


@pytest.mark.parametrize("object_type", [DATA, METHOD, ATTRIBUTE, FOLDER])
def test_another_object_type_is_refused(object_type):
    with pytest.raises(ValueError, match="not the object type") as raised:
        read("function f\n", object_type)
    assert str(raised.value) == (
        "The .m parser reads a function, a class or a script, not the object type "
        f"'{object_type.name}'."
    )


SAMPLE_CLASS = m(
    "% DEMO  A class.",
    "%   More help.",
    "classdef (Sealed, Hidden = false) demo < handle",
    "  properties (Access = private)",
    "    % Above.",
    "    Table = {'a', 1; ...",
    "      'b', 2}",
    "    Limit (1,1) double {mustBePositive} = 10 % Own.",
    "  end",
    "  methods",
    "    function obj = demo(x, opts)",
    "      % Constructor.",
    "      arguments",
    "        x (1,:) double = [1 2",
    "          3]",
    "        opts.Name char = 'a' % Name.",
    "      end",
    "      obj.Limit = x;",
    "    end",
    "  end",
    "  events",
    "    Moved % Moved.",
    "  end",
    "end",
)
SAMPLE_FUNCTION = m(
    "function [a, b] = demo(x, ~, varargin) % Not.",
    "%DEMO  A function.",
    "%{",
    "inside",
    "%}",
    "arguments",
    "  x {mustBeNumeric} % X.",
    "end",
    "a = x; % Not.",
    "b = (a;",
    "  function nested",
    "  end",
    "end",
)
SAMPLES = [SAMPLE_CLASS, SAMPLE_FUNCTION, m("x = 1; % Not.", "% Not.")]


def objects(parsed: Parsed) -> list[Object]:
    """Return the object and its members."""
    return [parsed.object, *parsed.object.members]


def check_invariants(text: str, object_type: ObjectType) -> None:
    """Check the invariants of the spec on one parse."""
    parsed = read(text, object_type)
    assert parsed.object.object_type is object_type
    assert isinstance(parsed.object, FunctionObject | ClassObject | ScriptObject)
    assert parsed.error_line is None or parsed.syntax_error
    assert pickle.loads(pickle.dumps(parsed)) == parsed
    keys = [item.key for item in parsed.object.members]
    assert len(keys) == len(set(keys))
    assert all("." not in key for key in keys)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for item in objects(parsed):
        if item.help_line is None:
            assert item.help_text == ""
            continue
        for index, help_line in enumerate(item.help_text.split("\n")):
            assert help_line in lines[item.help_line - 1 + index]
    for warning in parsed.warnings:
        assert warning.path == PATH
        assert warning.message.startswith(str(REFERENCE))


@pytest.mark.parametrize("object_type", [FUNCTION, CLASS, SCRIPT])
@pytest.mark.parametrize("sample", range(len(SAMPLES)))
def test_every_cut_text_parses_and_keeps_the_invariants(sample, object_type):
    text = SAMPLES[sample]
    for end in range(0, len(text) + 1, 3):
        check_invariants(text[:end], object_type)


@pytest.mark.parametrize("object_type", [FUNCTION, CLASS, SCRIPT])
@pytest.mark.parametrize("sample", range(len(SAMPLES)))
def test_other_line_ends_give_equal_results(sample, object_type):
    text = SAMPLES[sample]
    lf = read(text, object_type)
    assert read(text.replace("\n", "\r\n"), object_type) == lf
    assert read(text.replace("\n", "\r"), object_type) == lf


def test_the_sample_class_reads_as_written():
    parsed = read(SAMPLE_CLASS, CLASS)
    assert helps(parsed.object) == ("DEMO  A class.\n  More help.", 1)
    assert helps(member(parsed, "Table")) == ("Above.", 5)
    assert member(parsed, "Table", Property).default == "{'a', 1;\n'b', 2}"
    assert helps(member(parsed, "Limit")) == ("Own.", 8)
    assert helps(member(parsed, "Moved")) == ("Moved.", 22)
    (x, opts) = member(parsed, "demo", Method).signature.inputs
    assert (x.default, opts.fields[0].help_text) == ("[1 2\n3]", "Name.")


def test_the_sample_function_reads_as_written():
    parsed = read(SAMPLE_FUNCTION)
    assert helps(parsed.object) == ("DEMO  A function.", 2)
    assert signature(parsed).inputs[0].help_text == "X."
    assert (parsed.syntax_error, parsed.error_line) == (True, 10)


def test_strange_text_parses():
    for text in ("﻿% Help.\nx = 1;", "\ud800 = 1;", "\0\0\0", "%{\n%{\n", "..."):
        for object_type in (FUNCTION, CLASS, SCRIPT):
            check_invariants(text, object_type)
        assert reads_as(text) in (None, SCRIPT)


def test_code_nested_deeper_than_the_recursion_limit_parses():
    depth = sys.getrecursionlimit() * 3
    text = m("function f", "x = " + "(" * depth + "1" + ")" * (depth - 1) + ";", "end")
    parsed = read(text)
    assert (parsed.syntax_error, parsed.error_line) == (True, 2)
    assert reads_as(text) is FUNCTION


FIRST_CALL = """
import pickle, sys
from pathlib import Path
from sphinxcontrib.matlab.filetypes.m.parser import parse
from sphinxcontrib.matlab.model import CLASS
from sphinxcontrib.matlab.naming import ROOT
reference = ROOT.with_folder("+pkg").with_file("demo.m")
path = Path(sys.argv[2])
sys.stdout.buffer.write(pickle.dumps(parse(sys.argv[1], CLASS, reference, path)))
"""


def test_the_first_call_in_a_process_gives_the_same_result():
    first = subprocess.run(
        [sys.executable, "-c", FIRST_CALL, SAMPLE_CLASS, str(PATH)],
        capture_output=True,
        check=True,
    )
    assert pickle.loads(first.stdout) == read(SAMPLE_CLASS, CLASS)
