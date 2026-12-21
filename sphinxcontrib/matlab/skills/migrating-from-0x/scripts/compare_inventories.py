"""Count the objects of a Sphinx build by kind, or compare two builds.

Usage:
  python compare_inventories.py INV
  python compare_inventories.py OLD_INV NEW_INV [--root ROOT] [--show N]

An INV is the ``objects.inv`` of an HTML build. With one, it prints the
number of objects of each kind. With two, it prints the counts side by side,
the objects only one side has (``--show`` of each kind and side) and the
objects whose kind changed. With ``--root`` the first is a 0.x build: its
dotted names are mapped to the path references of 1.0 through ROOT, the
MATLAB project root, as ``rewrite_pages.py`` maps them (a module of a ``+``
folder to a namespace, another module to a folder, an exception to a class,
``mat-modindex`` to ``mat-folderindex``); the names it cannot map are
listed. Without ``--root`` the two are compared as they are.

Standard library only; it imports nothing of sphinxcontrib-matlabdomain.
"""

import argparse
import importlib.util
import re
import sys
import zlib
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType

ITEM = re.compile(r"(.+?)\s+(\S+:\S+)\s+(-?\d+)\s+?(\S*)\s+(.*)")
HEADER = b"# Sphinx inventory version 2"
Inventory = dict[str, set[str]]


class NotAnInventoryError(ValueError):
    """The file is not an ``objects.inv`` of version 2."""


def load(path: Path) -> Inventory:
    """Return ``{kind: names}`` of the ``objects.inv`` at ``path``.

    Raises `OSError` when it cannot be read and `NotAnInventoryError` when it
    is no inventory that Sphinx writes.
    """
    data = path.read_bytes()
    lines = data.split(b"\n", 4)
    if len(lines) < 5 or lines[0].rstrip() != HEADER:  # noqa: PLR2004 - four header lines
        raise NotAnInventoryError(f"{path.as_posix()} is no Sphinx inventory")
    try:
        body = zlib.decompress(lines[4]).decode("utf-8")
    except (zlib.error, UnicodeDecodeError) as error:
        raise NotAnInventoryError(f"{path.as_posix()} is damaged ({error})") from None
    found: Inventory = {}
    for line in body.splitlines():
        match = ITEM.fullmatch(line.rstrip())
        if match is not None:
            found.setdefault(match[2], set()).add(match[1])
    return found


def _rewrite_pages() -> ModuleType:
    """Load ``rewrite_pages.py`` of this folder, whose rules map 0.x names."""
    path = Path(__file__).resolve().with_name("rewrite_pages.py")
    spec = importlib.util.spec_from_file_location("rewrite_pages", path)
    if spec is None or spec.loader is None:  # pragma: no cover - a file loads
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _module(rules: ModuleType, root: Path, name: str) -> tuple[str | None, str | None]:
    """Return the kind and the name in 1.0 of the 0.x module ``name``.

    A module of a ``+`` folder is a namespace (``+pkg/+sub``), another one a
    folder (``target/``). A class folder has no object of its own: the kind
    is ``None``.
    """
    reference = rules.walk_folder(root, name)
    if reference is None:
        return "mat:folder", None
    parts = rules.folder_parts(reference)
    if parts and parts[-1].startswith("@"):
        return None, None
    namespace = rules.namespace_of(reference)
    if namespace is not None:
        return "mat:namespace", "+" + "/+".join(namespace.split("."))
    return "mat:folder", reference


def map_old_names(old: Inventory, root: Path) -> list[str]:
    """Map the 0.x names of ``old`` to path references through ``root``.

    ``old`` is changed in place. Returns the names that are not found below
    ``root``, as ``kind name``.
    """
    rules = _rewrite_pages()
    missing: list[str] = []
    mapped: Inventory = {}
    for kind, names in old.items():
        if not kind.startswith("mat:"):
            mapped.setdefault(kind, set()).update(names)
            continue
        for name in names:
            if kind == "mat:module":
                new_kind, reference = _module(rules, root, name)
                if new_kind is None:
                    continue
            else:
                new_kind = "mat:class" if kind == "mat:exception" else kind
                reference = rules.resolve(root, [], name)
            if reference is None:
                missing.append(f"{kind} {name}")
            mapped.setdefault(new_kind, set()).add(reference or name)
    labels = mapped.get("std:label", set())
    if "mat-modindex" in labels:
        labels.discard("mat-modindex")
        labels.add("mat-folderindex")
    old.clear()
    old.update(mapped)
    return sorted(missing)


def _say(text: str) -> None:
    """Print a line; escape what the encoding of stdout cannot hold."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(encoding, "backslashreplace").decode(encoding))


def _listed(names: set[str], show: int) -> str:
    """Return up to ``show`` of ``names``, sorted, one an indented line."""
    shown = sorted(names)[:show]
    more = (
        f"  (and {len(names) - len(shown)} more)\n" if len(names) > len(shown) else ""
    )
    return "".join(f"  {name}\n" for name in shown) + more


def compare(old: Inventory, new: Inventory, show: int) -> None:
    """Print the counts of ``old`` and ``new`` by kind, and their differences.

    The differences are the objects only one side has, and those whose kind
    changed.
    """
    _say(f"{'kind':20} {'old':>6} {'new':>6} {'old only':>9} {'new only':>9}")
    details = []
    for kind in sorted(set(old) | set(new)):
        before, after = old.get(kind, set()), new.get(kind, set())
        only_old, only_new = before - after, after - before
        _say(
            f"{kind:20} {len(before):6} {len(after):6} "
            f"{len(only_old):9} {len(only_new):9}"
        )
        for side, names in (("old only", only_old), ("new only", only_new)):
            if names:
                details.append(f"\n{kind}, {side}:\n{_listed(names, show)}")
    kind_old = {name: kind for kind, names in old.items() for name in names}
    kind_new = {name: kind for kind, names in new.items() for name in names}
    moved = Counter(
        f"{kind_old[name]} -> {kind_new[name]}"
        for name in kind_old.keys() & kind_new.keys()
        if kind_old[name] != kind_new[name]
    )
    for change, count in sorted(moved.items()):
        _say(f"\nkind changed, {change}: {count}")
    for detail in details:
        _say(detail.rstrip("\n"))


def main(argv: Sequence[str] | None = None) -> int:
    """Print the counts of one inventory, or compare two (see the module)."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.color = False  # type: ignore[attr-defined]  # read from Python 3.14 on
    parser.add_argument("inventories", nargs="+", type=Path, metavar="INV")
    parser.add_argument(
        "--root", type=Path, help="the MATLAB project root, to map the 0.x names"
    )
    parser.add_argument(
        "--show", type=int, default=10, help="objects listed per kind and side"
    )
    args = parser.parse_args(argv)
    if len(args.inventories) > 2:  # noqa: PLR2004 - an old and a new one
        parser.error("give one inventory, or two to compare")
    if args.root is not None and not args.root.is_dir():
        parser.error(f"--root {args.root.as_posix()} is no folder")
    try:
        loaded = [load(path) for path in args.inventories]
    except OSError as error:
        parser.error(
            f"cannot read {Path(error.filename or '').as_posix()} "
            f"({error.strerror or error})"
        )
    except NotAnInventoryError as error:
        parser.error(str(error))
    if len(loaded) == 1:
        for kind, names in sorted(loaded[0].items()):
            _say(f"{kind:20} {len(names):6}")
        return 0
    old, new = loaded
    missing = map_old_names(old, args.root.resolve()) if args.root else []
    compare(old, new, args.show)
    if missing:
        _say(f"\n0.x names not found below the root ({len(missing)}):")
        _say(_listed(set(missing), args.show).rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
