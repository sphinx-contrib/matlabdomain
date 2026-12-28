"""The gauntlet's generated project: many classes that inherit many members.

Its 430 classes are 30 mixins and 400 classes in chains up to 6 deep. Each of the 400
has 1 to 4 of the mixins and ``matlab.mixin.Copyable`` among its superclasses, and each
mixin has ``handle``. The files are the same on every system.
"""

import random
import shutil

MIXINS = 30
CLASSES = 400
ROOTS = 15
DEPTH = 6
HELP = "A second paragraph of help text, as real code has."


def class_text(name, superclasses, methods, properties):
    """Return the class file of ``name`` with the methods and a number of properties."""
    lines = [f"classdef {name} < {' & '.join(superclasses)}"]
    lines += [f"  % {name} One of the classes.", "  properties"]
    for i in range(properties):
        lines.append(f"    % Property {i} of {name}, with a line of help.")
        lines.append(f"    {name}Prop{i} (1,1) double = {i}")
    lines += ["  end", "  methods"]
    for method in methods:
        lines.append(f"    function r = {method}(obj, a, b)")
        lines.append(f"      % {method} Does a thing for {name}.")
        lines += ["      %", f"      %   {HELP}", "      r = a + b;", "    end"]
    return "\n".join([*lines, "  end", "end", ""])


def files():
    """Return the path -> text of every file."""
    draw = random.Random(1)
    out = {}
    for i in range(MIXINS):
        name = f"Mixin{i}"
        above = [f"mix.Mixin{i - 1}"] if i % 3 == 2 else []
        methods = [f"{name}Do{n}" for n in range(8)]
        out[f"+mix/{name}.m"] = class_text(name, ["handle", *above], methods, 3)
    depths = []
    for i in range(CLASSES):
        name = f"Cls{i}"
        above, depth, methods = [], 1, [f"{name}Do{n}" for n in range(10)]
        if i < ROOTS:
            methods.append("update")
        else:
            parent = draw.choice([n for n in range(i) if depths[n] < DEPTH])
            above, depth = [f"p{parent % 20}.Cls{parent}"], depths[parent] + 1
        depths.append(depth)
        mixins = sorted(
            draw.sample([f"mix.Mixin{n}" for n in range(MIXINS)], draw.randint(1, 4))
        )
        superclasses = [*above, *mixins, "matlab.mixin.Copyable"]
        out[f"+p{i % 20}/{name}.m"] = class_text(name, superclasses, methods, 5)
    return out


def write(folder):
    """Write the project into ``folder``, unless it is there already."""
    texts = {folder / name: text.encode() for name, text in files().items()}
    if {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()} == texts:
        return
    shutil.rmtree(folder, ignore_errors=True)
    for path, text in texts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text)
