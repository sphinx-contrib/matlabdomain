"""Write a project of 300 namespaces in two shapes, and a docs folder for each.

Run as ``python namespaces.py <sites folder>``. Each shape has 300 namespaces with
10 files each, 3,000 files in all: 7 functions and 3 classes, each with help text.

- ``flat``: ``+ns000`` to ``+ns299``, all at the top.
- ``nested``: ``+top00`` to ``+top09``, each with ``+sub00`` to ``+sub29``; the
  files are in the 300 namespaces below, none in the 10 above.

The docs folders are ``<shape>-one`` and ``<shape>-sep``, without and with
``matlab_apidoc_separate``, by namespace. The theme comes from the environment
variable ``EXTRA_CONF``, which ``conf.py`` runs, as for ``setup.py``.
"""

import shutil
import sys
from pathlib import Path

FUNCTIONS = 7
CLASSES = 3
EXTRA = "import os\nexec(os.environ.get('EXTRA_CONF', ''))\n"


def function_text(name):
    """Return a function file with help text."""
    return (
        f"function y = {name}(x, n)\n"
        f"% {name.upper()}  Scale x by n.\n"
        "%\n"
        f"%   y = {name}(x, n) returns x times n, as a second paragraph says.\n"
        "%\n"
        "% Inputs:\n"
        "%   x - a value\n"
        "%   n - a factor\n"
        "%\n"
        "% Outputs:\n"
        "%   y - the product\n"
        "y = x * n;\n"
        "end\n"
    )


def class_text(name):
    """Return a class file with two properties and two methods."""
    return (
        f"classdef {name} < handle\n"
        f"    % {name}  One of the classes of this namespace.\n"
        "    properties\n"
        "        % Width of the thing.\n"
        "        Width (1,1) double = 1\n"
        "        % Height of the thing.\n"
        "        Height (1,1) double = 2\n"
        "    end\n"
        "    methods\n"
        "        function a = area(obj)\n"
        "            % AREA  Return the area.\n"
        "            a = obj.Width * obj.Height;\n"
        "        end\n"
        "        function scale(obj, f)\n"
        "            % SCALE  Scale both sides by f.\n"
        "            obj.Width = obj.Width * f;\n"
        "            obj.Height = obj.Height * f;\n"
        "        end\n"
        "    end\n"
        "end\n"
    )


def fill(folder):
    """Write the files of one namespace into ``folder``."""
    folder.mkdir(parents=True)
    for i in range(FUNCTIONS):
        (folder / f"f{i}.m").write_text(function_text(f"f{i}"))
    for i in range(CLASSES):
        (folder / f"C{i}.m").write_text(class_text(f"C{i}"))


def write_project(root, shape):
    """Write the code of one shape below ``root``."""
    if shape == "flat":
        for n in range(300):
            fill(root / f"+ns{n:03}")
    else:
        for t in range(10):
            for s in range(30):
                fill(root / f"+top{t:02}" / f"+sub{s:02}")


def main():
    """Write both shapes and their docs folders."""
    out = Path(sys.argv[1]).resolve()
    for shape in ("flat", "nested"):
        code = out / f"code-{shape}"
        shutil.rmtree(code, ignore_errors=True)
        write_project(code, shape)
        for separate in (False, True):
            docs = out / f"{shape}-{'sep' if separate else 'one'}"
            shutil.rmtree(docs, ignore_errors=True)
            docs.mkdir(parents=True)
            conf = (
                'extensions = ["sphinx.ext.autodoc", "sphinxcontrib.matlab"]\n'
                f"matlab_src_code_project_root = {str(code)!r}\n"
                'matlab_src_search_path = ["/"]\n'
                'matlab_apidoc_output_dir = "api"\n'
                f"matlab_apidoc_separate = {separate}\n"
                'exclude_patterns = ["_build"]\n'
                f'project = "{shape}"\n'
            )
            (docs / "conf.py").write_text(conf + EXTRA)
            title = f"{shape}\n{'=' * len(shape)}\n"
            (docs / "index.rst").write_text(f"{title}\n.. toctree::\n\n   api/index\n")


main()
