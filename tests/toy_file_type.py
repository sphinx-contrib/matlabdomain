"""The project part of the made-up file type of the test suite.

"The proof" in the module-map notes (.scratch/big-update-try-2/): a file type
unlike ``.m``, built from outside the package through the public interface of
`filetype` and `model` alone. It has two extensions, an object class of its own
with members, the member separator ``/`` and a setting. The tests of `filetype`
use it first; the walk, the index and ``setup_with`` use it later.

A gadget file starts with the line ``gadget``. The lines after it, up to the
first line that starts with ``-``, are its help text. Each line that starts
with ``-`` is a part, whose key is the rest of the line: ``Group/Gain`` is one
key.
"""

from dataclasses import dataclass
from itertools import takewhile
from typing import ClassVar

from sphinxcontrib.matlab.filetype import (
    Classified,
    FileName,
    FileType,
    ParsedFile,
    ProjectFile,
    ReadSettings,
    Setting,
)
from sphinxcontrib.matlab.model import FUNCTION, Object, ObjectType, ProjectWarning
from sphinxcontrib.matlab.naming import MatlabVersion, is_identifier


@dataclass(frozen=True)
class Gadget(Object):
    """What a gadget file defines: a gadget of a colour, with its parts."""

    colour: str = ""


@dataclass(frozen=True)
class Part(Object):
    """One part of a gadget."""


GADGET = ObjectType(
    "gadget",
    Gadget,
    "gadget",
    "gadget",
    "Gadgets",
    "gadget",
    "gadgets",
    "%s (gadget in %s)",
    has_members=True,
)
PART = ObjectType(
    "part", Part, "part", "part", "", "part", "parts", "%s (%s part)", member=True
)
COLOUR = Setting("matlab_toy_colour", "red", (str,))


def _is_part(line: str) -> bool:
    return line.startswith("-")


class Toy(FileType):
    """Gadget files, ``.toy`` and ``.toyz``."""

    extensions = (".toy", ".toyz")
    object_types = (GADGET, PART, FUNCTION)
    member_separator = "/"
    settings = (COLOUR,)

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        """Return `GADGET`, or no object type for a file without ``gadget``."""
        text = file.path.read_text(encoding=settings.fallback_encoding or "utf-8")
        if text.startswith("gadget\n"):
            return Classified(GADGET)
        warning = ProjectWarning("toy", f"{file.reference} is no gadget", file.path, 1)
        return Classified(warnings=(warning,))

    def name(
        self, file: ProjectFile, classified: Classified, version: MatlabVersion
    ) -> FileName:
        """Return the stem as the MATLAB name, when it is an identifier."""
        stem = file.reference.stem
        if stem is not None and is_identifier(stem, version):
            return FileName(stem)
        return FileName(None, callable=False, not_callable_reason="no identifier")

    def parse(
        self, file: ProjectFile, classified: Classified, settings: ReadSettings
    ) -> ParsedFile:
        """Return the gadget with its parts, in the colour of the setting."""
        lines = file.path.read_text(
            encoding=settings.fallback_encoding or "utf-8"
        ).splitlines()
        help_lines = list(takewhile(lambda line: not _is_part(line), lines[1:]))
        parts = tuple(
            Part(object_type=PART, key=line[1:].strip(), line=number)
            for number, line in enumerate(lines, 1)
            if _is_part(line)
        )
        gadget = Gadget(
            object_type=GADGET,
            help_text="\n".join(help_lines),
            help_line=2 if help_lines else None,
            line=1,
            members=parts,
            colour=str(settings.value(COLOUR.name)),
        )
        return ParsedFile(gadget)


class CountingToy(Toy):
    """`Toy`, noting each file it classifies: a test sees what is kept."""

    classified: ClassVar[list[str]] = []

    def classify(self, file: ProjectFile, settings: ReadSettings) -> Classified:
        """Note the file, then classify it as `Toy` does."""
        self.classified.append(str(file.reference))
        return super().classify(file, settings)
