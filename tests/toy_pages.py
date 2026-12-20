"""The page part of the made-up file type of the test suite (`toy_file_type`).

It is written as a file type's page module would be, against the public
interface of `documenters` alone: a documenter of the gadget, which writes its
parts with `select_members` and `run_inside`, and a documenter of a part. A
gadget's description has a colour as its annotation, a line before its help
and the flag ``painted`` when its colour is not the setting's default.
"""

from typing import Any, ClassVar

from toy_file_type import COLOUR, Gadget, Part

from sphinxcontrib.matlab.documenters import (
    MEMBER_OPTIONS,
    Callback,
    MatDocumenter,
    Pages,
    Subject,
    run_inside,
    select_members,
)
from sphinxcontrib.matlab.domain import ObjectDirective


class GadgetDirective(ObjectDirective):
    """``mat:gadget``, with the flag ``painted``."""

    flags = ("painted",)


class PartDocumenter(MatDocumenter):
    """A part of a gadget: ``mat:autopart``."""

    object_class = Part
    member_order = 10


class GadgetDocumenter(MatDocumenter):
    """A gadget file: ``mat:autogadget``, with its parts."""

    object_class = Gadget
    described_by = GadgetDirective
    option_spec = MEMBER_OPTIONS  # pyright: ignore[reportAssignmentType] - a mapping, read only

    missing: ClassVar[list[str]] = []
    """The names ``:members:`` gave that no part has, for the tests."""

    def _gadget(self) -> Gadget:
        assert self.subject is not None
        gadget = self.subject.object
        assert isinstance(gadget, Gadget)
        return gadget

    def flags(self) -> tuple[str, ...]:
        """Return ``painted`` for a colour other than the default."""
        return ("painted",) if self._gadget().colour != COLOUR.default else ()

    def annotation(self) -> str | None:
        """Return the colour."""
        return self._gadget().colour or None

    def lead(self) -> tuple[str, ...]:
        """Return one line before the help text."""
        return ("*A gadget.*", "")

    def document_members(self, all_members: bool = False) -> None:
        """Write the selected parts with `PartDocumenter`."""
        subject = self.subject
        assert subject is not None
        candidates = [
            Subject(
                subject.reference.with_member(part.key, "/"),
                part,
                subject.record,
                owner=subject.reference,
            )
            for part in self._gadget().members
        ]
        selected = select_members(self, candidates)
        GadgetDocumenter.missing.extend(selected.missing)
        for member in selected.members:
            run_inside(
                self,
                PartDocumenter,
                member,
                {"no-index": self.options.get("no-index")}
                if self.options.get("no-index")
                else None,
            )


SEEN: list[str] = []
"""The docnames of the pages the callback of the page part saw."""


def _seen(app: Any, docname: str, source: list[str]) -> None:
    SEEN.append(docname)


PAGES = Pages((GadgetDocumenter, PartDocumenter), (Callback("source-read", _seen),))
