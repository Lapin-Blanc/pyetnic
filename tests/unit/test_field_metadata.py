"""La convention des métadonnées de champ (docs/ARCHITECTURE.md, « Métadonnées de champ »).

Chaque modèle de ``pyetnic.eprom`` et de ``pyetnic.seps`` (#63) porte, sur chaque champ, une
``description`` pour les outils qui les lisent (pydantic la recopie dans ses schémas JSON :
un serveur MCP l'affiche), et ``deprecated`` / ``personal_data`` / ``sensitive_data`` là où
ils s'appliquent. Les
modèles sont pris dans les espaces de noms publics : un modèle qu'on y ajoute échoue ici tant
qu'il n'est pas décrit.
"""

from __future__ import annotations

import dataclasses
import re

import pytest

import pyetnic.eprom as eprom
import pyetnic.seps as seps

KEYS = {"description", "deprecated", "personal_data", "sensitive_data"}


def _models(namespace) -> list:
    return [
        obj
        for obj in (getattr(namespace, name) for name in namespace.__all__)
        if isinstance(obj, type) and dataclasses.is_dataclass(obj)
    ]


EPROM_MODELS = _models(eprom)
SEPS_MODELS = _models(seps)
DESCRIBED = sorted(set(EPROM_MODELS) | set(SEPS_MODELS), key=lambda cls: cls.__name__)


def _flagged(flag: str) -> set[str]:
    return {
        f"{model.__name__}.{field.name}"
        for model in DESCRIBED
        for field in dataclasses.fields(model)
        if field.metadata.get(flag)
    }


def test_every_eprom_model_is_covered():
    assert len(EPROM_MODELS) == 41
    assert {"OrganisationId", "Organisation", "FormationDocument1", "FormationDocument1D",
            "FormationDocument2", "FormationDocument3"} <= {cls.__name__ for cls in EPROM_MODELS}


def test_every_seps_model_is_covered():
    assert len(SEPS_MODELS) == 30
    assert not set(SEPS_MODELS) & set(EPROM_MODELS)
    assert {"Etudiant", "EtudiantDetailsSave", "Inscription", "InscriptionInputDataSave",
            "InscriptionResult", "SepsNotification"} <= {cls.__name__ for cls in SEPS_MODELS}


@pytest.mark.parametrize("model", DESCRIBED, ids=lambda cls: cls.__name__)
def test_every_field_is_described_with_the_known_keys_only(model):
    for field in dataclasses.fields(model):
        name = f"{model.__name__}.{field.name}"
        assert set(field.metadata) <= KEYS, f"{name}: unknown keys {set(field.metadata) - KEYS}"
        description = field.metadata.get("description")
        assert isinstance(description, str) and description.strip(), f"{name} has no description"
        assert "\u2014" not in description, f"{name}: no em dash"
        for flag in ("deprecated", "personal_data", "sensitive_data"):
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
    } | SEPS_PERSONAL_DATA


# NISS, numéro CFWB, noms, sexe, naissance, décès, adresse, nationalité, utilisateurs de l'audit ;
# un champ qui contient un modèle imbriqué, seulement si chaque champ de ce modèle est marqué.
SEPS_PERSONAL_DATA = {
        "Etudiant.cfNum", "Etudiant.cfwbDetails", "Etudiant.rnDetails", "EtudiantDetails.adresse",
        "EtudiantDetails.autrePrenom", "EtudiantDetails.codeNationalite", "EtudiantDetails.deces",
        "EtudiantDetails.naissance", "EtudiantDetails.niss", "EtudiantDetails.nom",
        "EtudiantDetails.prenom", "EtudiantDetails.sexe", "EtudiantDetailsSave.adresse",
        "EtudiantDetailsSave.autrePrenom", "EtudiantDetailsSave.codeNationalite",
        "EtudiantDetailsSave.deces", "EtudiantDetailsSave.naissance", "EtudiantDetailsSave.niss",
        "EtudiantDetailsSave.nom", "EtudiantDetailsSave.prenom", "EtudiantDetailsSave.sexe",
        "Inscription.cfNum", "InscriptionInputDataSave.cfNum", "SepsAdresse.boite",
        "SepsAdresse.codePays", "SepsAdresse.codePostal", "SepsAdresse.extension",
        "SepsAdresse.localite", "SepsAdresse.localiteExtension", "SepsAdresse.numero",
        "SepsAdresse.rue", "SepsAdresseSave.boite", "SepsAdresseSave.codePays",
        "SepsAdresseSave.codePostal", "SepsAdresseSave.extension", "SepsAdresseSave.localite",
        "SepsAdresseSave.localiteExtension", "SepsAdresseSave.numero", "SepsAdresseSave.rue",
        "SepsAudit.utilisateurCreation", "SepsAudit.utilisateurModification", "SepsDeces.date",
        "SepsLocalite.code", "SepsLocalite.description", "SepsNaissance.codePays",
        "SepsNaissance.date", "SepsNaissance.localite", "SepsNaissanceSave.codePays",
        "SepsNaissanceSave.date", "SepsNaissanceSave.localite", "SepsNotification.cfNum",
}


def test_sensitive_data_marks_health_and_social_data_that_identify_nobody():
    """Données FSE, statut de fin de formation et motifs d'exemption (1.1.0) : jamais personnelles."""
    fse = {"dureeInoccupation", "situationMenage", "enfantACharge", "difficulteHandicap",
           "difficulteAutre"}
    assert _flagged("sensitive_data") == (
        {f"SepsSpecificite.{name}" for name in fse}
        | {f"SepsSpecificiteSave.{name}" for name in fse}
        | {"SepsSanction.statutFinFormation", "SepsExempteDroitInscription.motifExemption",
           "SepsExempteDroitInscriptionSpec.motifExemptionSpec"}
    )
    assert not _flagged("sensitive_data") & _flagged("personal_data")


def test_a_container_is_flagged_only_when_its_whole_model_is():
    checked = 0
    for model in SEPS_MODELS:
        for field in dataclasses.fields(model):
            nested = [cls for cls in SEPS_MODELS if re.search(rf"\b{cls.__name__}\b", str(field.type))]
            if not nested:
                continue
            assert len(nested) == 1, f"{model.__name__}.{field.name}"
            name = f"{model.__name__}.{field.name}"
            for flag in ("personal_data", "sensitive_data"):
                whole = all(f.metadata.get(flag) for f in dataclasses.fields(nested[0]))
                assert bool(field.metadata.get(flag)) == whole, f"{name}: {flag}"
            checked += 1
    assert checked >= 20


def test_an_inherited_field_redeclared_for_its_description_keeps_its_place():
    """Organisation redéclare trois statuts d'OrganisationApercu : même ordre, autre description."""
    assert [f.name for f in dataclasses.fields(eprom.Organisation)][:7] == [
        f.name for f in dataclasses.fields(eprom.OrganisationApercu)
    ]
    apercu = {f.name: f.metadata["description"] for f in dataclasses.fields(eprom.OrganisationApercu)}
    full = {f.name: f.metadata["description"] for f in dataclasses.fields(eprom.Organisation)}
    assert full["statutDocumentOrganisation"] == apercu["statutDocumentOrganisation"]
    assert full["statutDocumentAttributions"] != apercu["statutDocumentAttributions"]
    assert full["statutDocumentAttributions"].startswith("Toujours None sur une Organisation")


def test_metadata_does_not_change_construction_or_equality():
    """Les métadonnées restent hors du contrat de la dataclass : construction positionnelle et ``eq`` inchangées."""
    line = eprom.Doc1DDroitInscriptionLine("1", 3, 0.0, 0.0, False, False)
    assert line == eprom.Doc1DDroitInscriptionLine("1", 3, 0.0, 0.0, False, False)
    assert (line.tsMaj, line.teUserMaj) == (None, None)
    required = [f.name for f in dataclasses.fields(eprom.Doc1DDroitInscriptionLine)
                if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING]
    assert required == ["coAnnEtude", "nbEleves5ieme", "mtDroitsInscription",
                        "mtDroitsInscriptionOccupationnel", "swAppPopD1D", "swAppD1D"]
