"""One regression test for each upstream issue the 1.0 series closes.

Rebuilt from ``big-update``'s table of upstream issues as the issues' modules
arrive. Each test builds a small project with the extension, as a user would.
"""

import os
import re
import subprocess
import sys
import warnings
from importlib import metadata
from pathlib import Path

import pytest

import sphinxcontrib.matlab
from sphinxcontrib.matlab.apidoc.command import main as apidoc_main
from sphinxcontrib.matlab.file_type_list import file_types

PACKAGE = Path(sphinxcontrib.matlab.__file__).parent
CONF = (
    "extensions = ['sphinxcontrib.matlab']\n"
    "from project_folders import every_folder\n"
    "matlab_src_code_project_root = '.'\n"
    "matlab_src_search_path = every_folder('.')\n"
    "primary_domain = 'mat'\n"
)


def project(source: Path) -> Path:
    """Write a project of one ``.m`` file that loads the extension."""
    (source / "code").mkdir(parents=True)
    (source / "code" / "greet.m").write_text(
        "function greet\n% GREET Say hello.\nend\n", encoding="utf-8"
    )
    (source / "index.rst").write_text("Title\n=====\n", encoding="utf-8")
    (source / "conf.py").write_text(
        "extensions = ['sphinxcontrib.matlab']\n"
        "matlab_src_code_project_root = 'code'\n"
        "matlab_src_search_path = ['/']\n",
        encoding="utf-8",
    )
    return source


def build(make_app, source: Path, files: dict[str, str], rst: str, conf: str = ""):
    """Build a project of ``files`` and one page; return warnings, text and HTML.

    The text is the page's main part without its tags, with its spaces joined.
    """
    files = {**files, "conf.py": CONF + conf, "index.rst": "T\n=\n\n" + rst}
    for path, content in files.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    app = make_app("html", srcdir=source)
    app.build()
    page = (app.outdir / "index.html").read_text(encoding="utf-8")
    body = page[page.index('role="main"') :]
    text = " ".join(re.sub(r"<[^>]+>", " ", body).split())
    return app.warning.getvalue(), text, page


def links(page: str) -> list[str]:
    """Return the targets of the internal links of a role in the page's main part.

    The sidebar's table of contents links to a class too, which is no role.
    """
    body = page[page.index('role="main"') : page.index('class="sphinxsidebar"')]
    return re.findall(r'<a class="reference internal" href="([^"]*)"[^>]*><code', body)


def build_with_timeout(source: Path, files: dict[str, str], rst: str):
    """Build in a child process; a hang fails the test after 60 seconds."""
    files = {**files, "conf.py": CONF, "index.rst": "T\n=\n\n" + rst}
    for path, content in files.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "sphinx",
            "-b",
            "html",
            "-q",
            str(source),
            str(source / "_build"),
        ],
        # conf.py finds project_folders there.
        env={**os.environ, "PYTHONPATH": str(Path(__file__).parent)},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


def test_issue_44_attributes_of_methods_in_separate_files(make_app, tmp_path):
    # #44: a method in its own file takes the attributes of its signature in
    # the classdef file.
    files = {
        "@C/C.m": "classdef C\n% Class C\nmethods (Static)\n    sfun(x)\nend\nend\n",
        "@C/sfun.m": "function sfun(x)\n% SFUN help\nend\n",
    }
    rst = ".. mat:autoclass:: C\n   :members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "static sfun ( x )" in text
    assert "SFUN help" in text


def test_issue_53_events_are_documented(make_app, tmp_path):
    # #53: the events of a classdef were not documented. Now they have the
    # section "Event Summary" and mat:autoevent.
    files = {
        "C.m": "classdef C\n% Class C\nevents\n"
        "    % Fired when done\n    Done\nend\nend\n"
    }
    rst = (
        ".. mat:autoclass:: C\n   :members:\n\n"
        ".. mat:autoevent:: C.Done\n   :no-index:\n"
    )
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "Event Summary Done ¶ Fired when done" in text
    assert "C. Done Fired when done" in text


def test_issue_54_enumerations_are_documented(make_app, tmp_path):
    # #54: the enumeration members of a classdef were not documented. Now they
    # have the section "Enumeration Values", with their help.
    files = {
        "C.m": "classdef C\n% Class C\nenumeration\n    % the red one\n    Red\n"
        "    Blue % the blue one\nend\nend\n"
    }
    rst = ".. mat:autoclass:: C\n   :members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "Enumeration Values Blue ¶ the blue one" in text
    assert "Red ¶ the red one" in text


def test_issue_147_reading_and_writing_in_parallel_is_safe(make_app, tmp_path):
    # #147: parallel_read_safe was False, so Sphinx read every page serially.
    # CH-INCR-06 compares a -j 2 build with a serial one, also after an edit.
    files = {"a.m": "function a\n% A First.\nend\n", "b.m": "function b\nend\n"}
    pages = {"one.rst": "One\n===\n\n.. mat:autofunction:: a\n"}
    rst = ".. toctree::\n\n   one\n\n:mat:func:`a`\n"
    source = tmp_path
    every = {**files, **pages, "conf.py": CONF, "index.rst": "T\n=\n\n" + rst}
    for path, content in every.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(content, encoding="utf-8")
    app = make_app("html", srcdir=source, parallel=2)
    app.build()
    assert app.extensions["sphinxcontrib.matlab"].parallel_read_safe is True
    assert app.extensions["sphinxcontrib.matlab"].parallel_write_safe is True
    assert app.warning.getvalue() == ""
    page = (app.outdir / "index.html").read_text(encoding="utf-8")
    assert links(page) == ["one.html#mat-/a.m"]


@pytest.mark.parametrize(
    ("group", "pages"),
    [
        pytest.param(
            "namespace",
            ["global.rst", "index.rst", "pk.in.rst", "pk.rst"],
            id="namespace",
        ),
        pytest.param(
            "folder",
            [
                "+pk/+in/index.rst",
                "+pk/index.rst",
                "index.rst",
                "root.rst",
                "sub/deeper/index.rst",
                "sub/index.rst",
            ],
            id="folder",
        ),
    ],
)
def test_issue_149_apidoc_documents_a_folder_recursively(
    make_app, tmp_path, group, pages
):
    # #149: `scmd apidoc` writes a page for every folder and namespace below the
    # project root, and the build of those pages documents every file.
    files = {
        "p/a.m": "function a\n% A help\nend\n",
        "p/+pk/b.m": "function b\n% B help\nend\n",
        "p/+pk/C.m": "classdef C\n% C help\nend\n",
        "p/+pk/+in/e.m": "function e\n% E help\nend\n",
        "p/sub/d.m": "function d\n% D help\nend\n",
        "p/sub/deeper/f.m": "function f\n% F help\nend\n",
    }
    conf = (
        CONF.replace("'.'", "'p'")
        + f"matlab_apidoc_output_dir = 'api'\nmatlab_apidoc_group = '{group}'\n"
        + "nitpicky = True\n"
    )
    index = "T\n=\n\n.. toctree::\n\n   api/index\n"
    for path, content in {**files, "conf.py": conf, "index.rst": index}.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(content, encoding="utf-8")
    assert apidoc_main(["-c", str(tmp_path), "-q"], file_types()) == 0
    api = tmp_path / "api"
    assert sorted(p.relative_to(api).as_posix() for p in api.rglob("*.rst")) == pages
    app = make_app("html", srcdir=tmp_path)
    app.build()
    assert app.warning.getvalue() == ""
    built = " ".join(
        page.read_text(encoding="utf-8")
        for page in (app.outdir / "api").rglob("*.html")
    )
    for reference in (
        "a.m",
        "+pk/b.m",
        "+pk/C.m",
        "+pk/+in/e.m",
        "sub/d.m",
        "sub/deeper/f.m",
    ):
        assert f'id="mat-/{reference}"' in built


def test_issue_180_and_pr_346_inherited_members(make_app, tmp_path):
    # #180 and PR #346: :inherited-members: of mat:autoclass. With
    # matlab_inherited_members, the members a class inherits from the classes
    # of the project are listed, each with the class it comes from.
    files = {
        "Base.m": "classdef Base < handle\n% Base help\nmethods\n"
        "    function hello(obj)\n    % HELLO help\n    end\nend\nend\n",
        "Sub.m": "classdef Sub < Base\n% Sub help\nend\n",
    }
    rst = ".. mat:autoclass:: Sub\n   :members:\n   :inherited-members:\n"
    conf = "matlab_inherited_members = True\n"
    warnings, text, page = build(make_app, tmp_path / "docs", files, rst, conf)
    assert warnings == ""
    assert "Method Summary hello ( ) ¶ Inherited from Base . HELLO help" in text
    assert 'id="mat-/Sub.m.hello"' in page


def test_issue_184_member_links_need_no_class_name(make_app, tmp_path):
    # #184: a member's name alone links from the help text of its class.
    files = {
        "MyClass.m": "classdef MyClass\n"
        "% See :mat:meth:`my_method` and :mat:attr:`Prop`.\n"
        "properties\n    % Prop help, see :mat:meth:`my_method`\n    Prop\nend\n"
        "methods\n    function my_method(obj)\n    % uses :mat:attr:`Prop` and "
        ":mat:meth:`other`\n    end\n"
        "    function other(obj)\n    % other\n    end\nend\nend\n"
    }
    rst = ".. mat:autoclass:: MyClass\n   :members:\n"
    warnings, _, page = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert links(page).count("#mat-/MyClass.m.my_method") == 2
    assert links(page).count("#mat-/MyClass.m.Prop") == 2
    assert "#mat-/MyClass.m.other" in links(page)


def test_issue_222_abstract_methods_are_documented(make_app, tmp_path):
    # #222: a method without a body is documented and flagged abstract.
    files = {
        "C.m": "classdef C < handle\n% Doc\nmethods (Abstract)\n    % Doc above\n"
        "    val = abs1(arg)\n    [v1, v2] = abs2(arg1, arg2)\nend\nend\n"
    }
    rst = ".. mat:autoclass:: C\n   :members:\n   :undoc-members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "abstract val = abs1 ( arg ) ¶ Doc above" in text
    assert "abstract [v1, v2] = abs2 ( arg1 , arg2 )" in text


def test_issue_243_function_named_like_its_folder_links(make_app, tmp_path):
    # #243: :func:`foo` did not link when the function is named like its
    # folder. Both the short name and the path reference find the function.
    files = {"foo/foo.m": "function foo\n% FOO help\nend\n"}
    rst = (
        ".. mat:autofunction:: /foo/foo.m\n\n"
        "See :mat:func:`foo` and :mat:func:`/foo/foo.m`.\n"
    )
    warnings, text, page = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "FOO help" in text
    assert links(page) == ["#mat-/foo/foo.m", "#mat-/foo/foo.m"]


def test_issue_246_reference_beside_a_section_of_the_same_name(make_app, tmp_path):
    # #246: a role did not link beside a section titled like the object. The
    # link goes to the object, not to the section.
    files = {
        "myfunction.m": "function myfunction\n% help\nend\n",
        "myclass.m": "classdef myclass\n% cls help\nend\n",
    }
    rst = (
        "myfunction\n----------\n\n.. mat:autofunction:: myfunction\n\n"
        "myclass\n-------\n\n.. mat:autoclass:: myclass\n\n"
        "Refs: :mat:func:`myfunction` and :mat:class:`myclass`.\n"
    )
    warnings, _, page = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert links(page) == ["#mat-/myfunction.m", "#mat-/myclass.m"]


def test_issue_247_class_folder_below_the_current_folder(make_app, tmp_path):
    # #247: mat:autoclass of a class folder after a current folder was a fatal
    # error (with matlab_short_links, a setting that is gone).
    files = {
        "target/@ClassFolder/ClassFolder.m": "classdef ClassFolder\n% CF help\n"
        "methods\n function obj = ClassFolder()\n end\n m1(obj)\nend\nend\n",
        "target/@ClassFolder/m1.m": "function m1(obj)\n% M1 help\nend\n",
    }
    rst = (
        ".. mat:currentfolder:: /target/\n\n"
        ".. mat:autoclass:: ClassFolder\n   :members:\n"
    )
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "class ClassFolder ¶ CF help" in text
    assert "m1 ( ) ¶ M1 help" in text


def test_issue_264_setup_returns_the_version(make_app, tmp_path):
    # #264: setup() returns the version of the package.
    app = make_app("html", srcdir=project(tmp_path / "docs"))
    extension = app.extensions["sphinxcontrib.matlab"]
    assert extension.version == metadata.version("sphinxcontrib-matlabdomain")


def test_issue_269_help_above_the_function_line(make_app, tmp_path):
    # #269: a header comment above `function` (EEGLAB style) was not the help
    # text.
    files = {
        "f.m": "%% f\n% F header help line one\n% second line\n"
        "function out = f(x)\nout = x;\nend\n"
    }
    rst = ".. mat:autofunction:: f\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "out = f ( x ) ¶ f F header help line one second line" in text


def test_issue_271_excluded_files_are_left_out(make_app, tmp_path):
    # #271: files the project excludes were documented. Now
    # matlab_src_exclude_patterns keeps them out of the index.
    files = {
        "a.m": "function a\n% A help\nend\n",
        "tests/t.m": "function t\n% T help\nend\n",
    }
    rst = ".. mat:autofunction:: a\n\n.. mat:autofunction:: /tests/t.m\n"
    conf = "matlab_src_exclude_patterns = ['tests/**']\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst, conf)
    assert "A help" in text
    assert "T help" not in text
    assert "matlab_src_exclude_patterns leaves out of the project" in warnings
    assert warnings.count("WARNING") == 1


def test_issue_272_missing_folder_is_a_warning(make_app, tmp_path):
    # #272: a folder that does not exist stopped the build with an exception.
    files = {"a.m": "function a\n% A\nend\n"}
    rst = (
        ".. mat:autofolder:: /mech/nothere/\n   :members:\n\n"
        ".. mat:autofunction:: nothere\n"
    )
    warnings, _, _ = build(make_app, tmp_path, files, rst)
    assert warnings.count("[mat.not_found]") == 2
    assert "'/mech/nothere/' finds nothing: the project has no folder" in warnings


def test_issue_273_all_help_lines_are_rendered(make_app, tmp_path):
    # #273: only the first help line of a class or function was rendered.
    # Every help line is rendered, fields included.
    files = {
        "MatlabClass.m": "classdef MatlabClass\n% First line summary.\n%\n"
        "% Longer description :math:`x^2` here.\n%\n% :param a: the a\n"
        "% :returns: r\n%\n%   Second paragraph.\nend\n",
        "g.m": "function g(a)\n% G first line.\n%\n% G more lines.\n% and more.\nend\n",
    }
    rst = ".. mat:autoclass:: MatlabClass\n\n.. mat:autofunction:: g\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    for part in (
        "First line summary.",
        "Longer description",
        "Parameters : a \u2013 the a",
        "Returns : r",
        "Second paragraph.",
        "G more lines. and more.",
    ):
        assert part in text


def test_issue_274_and_pr_248_static_method_in_a_namespace_class(make_app, tmp_path):
    # #274 and PR #248: :members: of a class with a static method raised
    # AttributeError. The static method is documented.
    files = {
        "+nla/+net/Test.m": "classdef Test\n% C\nmethods(Static)\n"
        " function inputs = requiredInputs()\n % Defines inputs\n %\n"
        " % :return: stuff\n"
        " inputs = {nla.inputField.Number('prob_max', 'x', 0, 0.05, 1),...\n"
        " nla.inputField.NetworkAtlasFuncConn(), nla.inputField.Behavior()};\n"
        " end\nend\nend\n"
    }
    rst = ".. mat:autoclass:: nla.net.Test\n   :members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "static inputs = requiredInputs ( ) ¶ Defines inputs" in text


def test_issue_275_method_with_a_nested_function(make_app, tmp_path):
    # #275: a nested function in a method made the parse fail.
    files = {
        "C.m": "classdef C\nmethods\n"
        "    function rv = method_with_nested_function(self, arg1)\n"
        "        % help nested\n        function rv = nested_function(arg1)\n"
        "            rv = arg1;\n        end\n        if iscell(arg1)\n"
        "            rv = cellfun(@nested_function, arg1, 'uniform', false);\n"
        "        else\n            rv = nested_function(arg1);\n        end\n"
        "    end\nend\nend\n"
    }
    rst = ".. mat:autoclass:: C\n   :members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "method_with_nested_function ( arg1 ) ¶ help nested" in text


def test_issue_276_block_comment_and_local_function_do_not_hang(tmp_path):
    # #276: a block comment before a method and a local function hung the
    # build. The build ends and the method is documented.
    files = {
        "ClassWithBlockComments.m": "classdef ClassWithBlockComments\nmethods\n%{\n"
        + "=" * 40
        + "\nA multiline comment\n"
        + "=" * 40
        + "\n%}\n    function method_name(self)\n"
        "        % A method with a block comment above it\n"
        "    end\nend\nend\n\nfunction rv = local_function(arg1, arg2)\nend\n"
    }
    rst = ".. mat:autoclass:: ClassWithBlockComments\n   :members:\n"
    result = build_with_timeout(tmp_path / "docs", files, rst)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    page = (tmp_path / "docs" / "_build" / "index.html").read_text(encoding="utf-8")
    assert "A method with a block comment above it" in page


def test_issue_280_unknown_class_attribute_does_not_warn(make_app, tmp_path):
    # #280: an unknown class attribute (TestParameterDefinition) warned.
    files = {
        "C.m": "classdef (TestParameterDefinition) C\n% C help\n"
        "properties (TestParameter)\n  p = {1,2}\nend\n"
        "methods\n function f(o)\n % f help\n end\nend\nend\n"
    }
    rst = ".. mat:autoclass:: C\n   :members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "f ( o ) ¶ f help" in text


def test_issue_281_attributes_with_texts_and_cells_do_not_hang(tmp_path):
    # #281: ParameterCombination="sequential" and TestTags={...} hung the
    # build. Attributes with text and cell values parse.
    files = {
        "T1.m": "classdef T1 < matlab.unittest.TestCase\n% T1 help\n"
        'methods (Test, ParameterCombination="sequential")\n'
        "    function testA(testCase, p)\n    % testA help\n    end\nend\nend\n",
        "T2.m": "classdef (TestTags={'SomeTag'}) T2 < matlab.unittest.TestCase\n"
        "% T2 help\nmethods (Test, TestTags={'SomeTag'})\n"
        "    function testB(testCase)\n    % testB help\n    end\nend\nend\n",
    }
    rst = ".. mat:autoclass:: T1\n   :members:\n\n.. mat:autoclass:: T2\n   :members:\n"
    result = build_with_timeout(tmp_path / "docs", files, rst)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    page = (tmp_path / "docs" / "_build" / "index.html").read_text(encoding="utf-8")
    assert "testA help" in page
    assert "testB help" in page


def test_issue_282_only_the_pages_of_a_changed_file_are_read_again(make_app, tmp_path):
    # #282: the project index and the page records are kept with Sphinx's
    # environment, so a build after an edit reads only the pages that used
    # the file; CH-INCR-01 to 05 show the rest.
    files = {
        "a.m": "function a\n% A First.\nend\n",
        "b.m": "function b\n% B Second.\nend\n",
        "one.rst": "One\n===\n\n.. mat:autofunction:: a\n",
        "two.rst": "Two\n===\n\n.. mat:autofunction:: b\n",
    }
    build(make_app, tmp_path, files, ".. toctree::\n\n   one\n   two\n")
    (tmp_path / "a.m").write_text(
        "function a\n% A First, with more help.\nend\n", encoding="utf-8"
    )
    app = make_app("html", srcdir=tmp_path)
    read: list[str] = []
    app.connect("source-read", lambda _app, name, _source: read.append(name))
    app.build()
    assert read == ["one"]
    page = (app.outdir / "one.html").read_text(encoding="utf-8")
    assert "with more help" in page


def test_issue_299_private_method_in_a_separate_file_is_left_out(make_app, tmp_path):
    # #299: a private method in its own file was documented by :members:. It
    # is left out unless :private-members: is given.
    files = {
        "+package1/+package2/@MyClass/MyClass.m": "classdef MyClass\n    methods\n"
        "        function obj = MyClass()\n        % The constructor\n        end\n"
        "    end\n    methods (Access = private)\n        helper1(obj)\n    end\nend\n",
        "+package1/+package2/@MyClass/helper1.m": "function helper1(obj)\n"
        "% Private helper function\nend\n",
    }
    rst = ".. mat:autoclass:: package1.package2.MyClass\n   :members:\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "The constructor" in text
    assert "helper1" not in text
    rst += "   :private-members:\n"
    _, text, _ = build(make_app, tmp_path / "again", files, rst)
    assert "helper1 ( ) ¶ Private helper function" in text


def test_issue_335_and_pr_347_namespaced_validators(make_app, tmp_path):
    # #335 and PR #347: a namespaced validator ({a.b.v}) of a property or an
    # argument stopped the build. It parses.
    files = {
        "C.m": "classdef C\n% C help\nproperties\n    % P help\n"
        "    Prop1 {myNamespace.myValidatorFunction(Prop1)}\n    % Q help\n"
        "    Prop2 {a.b.v}\nend\nend\n",
        "f.m": "function out = f(x)\n% f help\n    arguments\n"
        "        x {a.b.v}\n    end\n    out = x;\nend\n",
    }
    rst = ".. mat:autoclass:: C\n   :members:\n\n.. mat:autofunction:: f\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "Prop1 {myNamespace.myValidatorFunction(Prop1)} ¶ P help" in text
    assert "Prop2 {a.b.v} ¶ Q help" in text
    assert "f ( x ) ¶ f help" in text


def test_issue_336_block_comment_after_an_argument(make_app, tmp_path):
    # #336: `%{ ... }` after an entry of an arguments block, on the same line,
    # was a parsing error.
    files = {
        "g.m": "function g(value1, value2)\n% g help\n  arguments\n    value1\n"
        '    value2 {mustBeA(value2, ["double", "single"])} %{mustBeText(value2)}\n'
        "  end\nend\n"
    }
    rst = ".. mat:autofunction:: g\n"
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "g ( value1 , value2 ) ¶ g help" in text


def test_issue_337_folder_starting_with_an_underscore(make_app, tmp_path):
    # #337: files below a folder that starts with `_` caused failures. The
    # file is indexed under its name and its path reference, and documented.
    files = {"src/scooby/doo/_where/are/you.m": "function you\n% you help\nend\n"}
    rst = (
        ".. mat:autofunction:: you\n\n"
        "See :mat:func:`/src/scooby/doo/_where/are/you.m`.\n"
    )
    warnings, text, page = build(make_app, tmp_path / "docs", files, rst)
    assert warnings == ""
    assert "you help" in text
    assert 'id="mat-/src/scooby/doo/_where/are/you.m"' in page
    assert links(page) == ["#mat-/src/scooby/doo/_where/are/you.m"]


def test_issue_339_no_deprecation_warning_of_sphinx(make_app, tmp_path):
    # #339: the package used self.env.app, which Sphinx 11 removes. A build
    # gives no deprecation warning from the package's own code.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        app = make_app("html", srcdir=project(tmp_path / "docs"))
        app.build()
    assert [
        str(warning.message)
        for warning in caught
        if issubclass(warning.category, DeprecationWarning | PendingDeprecationWarning)
        and Path(warning.filename).is_relative_to(PACKAGE)
    ] == []


def test_pr_298_show_inheritance_from_the_defaults(make_app, tmp_path):
    # PR #298, its show-inheritance half: autodoc_default_options with
    # members and show-inheritance, which a function documenter does not
    # have, crashed. A function ignores them, and a class shows its bases.
    files = {
        "f.m": "function f(a)\n% f help\nend\n",
        "B.m": "classdef B\n% B help\nend\n",
        "D.m": "classdef D < B\n% D help\nend\n",
    }
    rst = ".. mat:autofunction:: f\n\n.. mat:autoclass:: D\n"
    conf = 'autodoc_default_options = {"members": True, "show-inheritance": True}\n'
    warnings, text, _ = build(make_app, tmp_path / "docs", files, rst, conf)
    assert warnings == ""
    assert "f ( a ) ¶ f help" in text
    assert "class D ¶ Bases: B D help" in text
