"""The field metadata convention (docs/ARCHITECTURE.md, "Field metadata").

The described models carry, on every field, a ``description`` for the tools that
read them (pydantic copies it into its JSON schemas, so an MCP server shows it),
and ``deprecated`` / ``personal_data`` where they apply. The Document 1D models
come first; a family joins ``DESCRIBED`` once all its models are described.
"""

from __future__ import annotations

import dataclasses

import pytest

import pyetnic.eprom as eprom

KEYS = {"description", "deprecated", "personal_data"}

# Every model of each described family, taken from the public namespace, so that a
# model added to the family fails here until it is described.
DESCRIBED = sorted(
    (
        getattr(eprom, name)
        for name in eprom.__all__
        if name.startswith("Doc1D") or name == "FormationDocument1D"
    ),
    key=lambda cls: cls.__name__,
)


def test_the_document_1d_family_is_complete():
    assert [cls.__name__ for cls in DESCRIBED] == [
        "Doc1DDroitInscriptionLine", "Doc1DDroitInscriptionLineAppr", "Doc1DDroitInscriptionLineSave",
        "Doc1DDroitInscriptionList", "Doc1DDroitInscriptionListAppr", "Doc1DDroitInscriptionListSave",
        "FormationDocument1D",
    ]


@pytest.mark.parametrize("model", DESCRIBED, ids=lambda cls: cls.__name__)
def test_every_field_is_described_with_the_known_keys_only(model):
    for field in dataclasses.fields(model):
        name = f"{model.__name__}.{field.name}"
        assert set(field.metadata) <= KEYS, f"{name}: unknown keys {set(field.metadata) - KEYS}"
        description = field.metadata.get("description")
        assert isinstance(description, str) and description.strip(), f"{name} has no description"
        assert "—" not in description, f"{name}: no em dash"
        for flag in ("deprecated", "personal_data"):
            assert field.metadata.get(flag, True) is True, f"{name}: {flag} is True when present"


def test_the_flags_mark_the_fields_they_apply_to():
    line = {f.name: f.metadata for f in dataclasses.fields(eprom.Doc1DDroitInscriptionLine)}
    assert [name for name, meta in line.items() if meta.get("deprecated")] == ["mtDroitsInscriptionOccupationnel"]
    assert [name for name, meta in line.items() if meta.get("personal_data")] == ["teUserMaj"]


def test_metadata_does_not_change_construction_or_equality():
    """Metadata is not part of the dataclass contract: positional construction and eq are unchanged."""
    line = eprom.Doc1DDroitInscriptionLine("1", 3, 0.0, 0.0, False, False)
    assert line == eprom.Doc1DDroitInscriptionLine("1", 3, 0.0, 0.0, False, False)
    assert (line.tsMaj, line.teUserMaj) == (None, None)
    required = [f.name for f in dataclasses.fields(eprom.Doc1DDroitInscriptionLine)
                if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING]
    assert required == ["coAnnEtude", "nbEleves5ieme", "mtDroitsInscription",
                        "mtDroitsInscriptionOccupationnel", "swAppPopD1D", "swAppD1D"]
