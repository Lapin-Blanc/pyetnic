"""The field metadata convention (docs/ARCHITECTURE.md, "Field metadata").

Every model of ``pyetnic.eprom`` carries, on every field, a ``description`` for the
tools that read them (pydantic copies it into its JSON schemas, so an MCP server shows
it), and ``deprecated`` / ``personal_data`` where they apply. The models are taken from
the public namespace: a model added there fails here until it is described.
"""

from __future__ import annotations

import dataclasses

import pytest

import pyetnic.eprom as eprom

KEYS = {"description", "deprecated", "personal_data"}

DESCRIBED = sorted(
    (
        obj
        for obj in (getattr(eprom, name) for name in eprom.__all__)
        if isinstance(obj, type) and dataclasses.is_dataclass(obj)
    ),
    key=lambda cls: cls.__name__,
)


def _flagged(flag: str) -> set[str]:
    return {
        f"{model.__name__}.{field.name}"
        for model in DESCRIBED
        for field in dataclasses.fields(model)
        if field.metadata.get(flag)
    }


def test_every_eprom_model_is_covered():
    assert len(DESCRIBED) == 41
    assert {"OrganisationId", "Organisation", "FormationDocument1", "FormationDocument1D",
            "FormationDocument2", "FormationDocument3"} <= {cls.__name__ for cls in DESCRIBED}


@pytest.mark.parametrize("model", DESCRIBED, ids=lambda cls: cls.__name__)
def test_every_field_is_described_with_the_known_keys_only(model):
    for field in dataclasses.fields(model):
        name = f"{model.__name__}.{field.name}"
        assert set(field.metadata) <= KEYS, f"{name}: unknown keys {set(field.metadata) - KEYS}"
        description = field.metadata.get("description")
        assert isinstance(description, str) and description.strip(), f"{name} has no description"
        assert "\u2014" not in description, f"{name}: no em dash"
        for flag in ("deprecated", "personal_data"):
            assert field.metadata.get(flag, True) is True, f"{name}: {flag} is True when present"


def test_deprecated_marks_the_fields_the_manuals_say_are_no_longer_used():
    assert _flagged("deprecated") == {
        "Organisation.eLearning", "Organisation.partiellementDistance",
        "Doc1PopulationLine.nbEleveFse", "Doc1PopulationLine.nbElevePi",
        "Doc1PopulationLine.nbEleveTotFse", "Doc1PopulationLine.nbEleveTotPi",
        "Doc1DDroitInscriptionLine.mtDroitsInscriptionOccupationnel",
    }


def test_personal_data_marks_every_field_that_identifies_a_person():
    assert _flagged("personal_data") == {
        "Doc1PopulationLine.teUserMaj", "Doc1DDroitInscriptionLine.teUserMaj",
        "FormationDocument2.teUserMaj", "Doc3EnseignantDetail.teUserMaj",
        "Doc3EnseignantDetail.noMatEns", "Doc3EnseignantDetail.teNomEns",
        "Doc3EnseignantDetail.tePrenomEns", "Doc3EnseignantDetail.teAbrEns",
        "Doc3EnseignantDetail.teEnseignant", "Doc3EnseignantDetailSave.noMatEns",
    }


def test_an_inherited_field_redeclared_for_its_description_keeps_its_place():
    """Organisation redeclares three statuses of OrganisationApercu: same order, other description."""
    assert [f.name for f in dataclasses.fields(eprom.Organisation)][:7] == [
        f.name for f in dataclasses.fields(eprom.OrganisationApercu)
    ]
    apercu = {f.name: f.metadata["description"] for f in dataclasses.fields(eprom.OrganisationApercu)}
    full = {f.name: f.metadata["description"] for f in dataclasses.fields(eprom.Organisation)}
    assert full["statutDocumentOrganisation"] == apercu["statutDocumentOrganisation"]
    assert full["statutDocumentAttributions"] != apercu["statutDocumentAttributions"]
    assert full["statutDocumentAttributions"].startswith("Toujours None sur une Organisation")


def test_metadata_does_not_change_construction_or_equality():
    """Metadata is not part of the dataclass contract: positional construction and eq are unchanged."""
    line = eprom.Doc1DDroitInscriptionLine("1", 3, 0.0, 0.0, False, False)
    assert line == eprom.Doc1DDroitInscriptionLine("1", 3, 0.0, 0.0, False, False)
    assert (line.tsMaj, line.teUserMaj) == (None, None)
    required = [f.name for f in dataclasses.fields(eprom.Doc1DDroitInscriptionLine)
                if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING]
    assert required == ["coAnnEtude", "nbEleves5ieme", "mtDroitsInscription",
                        "mtDroitsInscriptionOccupationnel", "swAppPopD1D", "swAppD1D"]
