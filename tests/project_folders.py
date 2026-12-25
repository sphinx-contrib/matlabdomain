"""The search path of a test project that documents every folder it has."""

import os
from pathlib import Path
from typing import Any

from sphinxcontrib.matlab.naming import ROOT, PathReference
from sphinxcontrib.matlab.walk import ProjectSettings


def every_folder(root) -> list[str]:
    """Return each folder below ``root`` that MATLAB takes on its search path.

    They are path references in the order of ``genpath``: a folder, then its
    subfolders by code point. ``genpath`` leaves out the folders that have no
    code and the plain folders inside a namespace, class or private folder;
    this has both, so it lists the whole project.
    """
    root = Path(root)
    folders: list[tuple[str, ...]] = []
    for top, names, _ in os.walk(root, followlinks=False):
        parts = Path(top).relative_to(root).parts
        names[:] = [n for n in names if not n.startswith(".") and n != "_build"]
        last = parts[-1] if parts else ""
        if not last.startswith(("+", "@")) and last not in ("private", "resources"):
            folders.append(parts)
    return ["/" + "".join(f"{name}/" for name in parts) for parts in sorted(folders)]


def folder(text: str) -> PathReference:
    """Return the reference of a folder: ``/tools/``."""
    reference = ROOT
    for name in filter(None, text.split("/")):
        reference = reference.with_folder(name)
    return reference


def whole_project(root: Path | None, **settings: Any) -> ProjectSettings:
    """Return settings whose search path is `every_folder` of ``root``.

    Or the one among the settings.
    """
    if "search_path" in settings:
        return ProjectSettings(root, **settings)
    # Two names that differ by Unicode form are one reference.
    folders = [] if root is None else map(folder, every_folder(root))
    path = tuple(dict.fromkeys(folders))
    return ProjectSettings(root, search_path=path, **settings)
