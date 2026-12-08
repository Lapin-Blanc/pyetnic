"""Tests de régression de l'API publique EPROM stable.

Couvre chaque fonction marquée stable dans ``docs/PUBLIC_API_SURFACE.md``.
Les tests passent par des mocks (sans réseau) et figent le comportement
observable *actuel*, pas le comportement souhaité. Si une refonte du Sprint 1
ou d'un suivant change le contrat (par exemple lever au lieu de rendre None),
mettre à jour le test correspondant dans le même commit.

Chaque fonction reçoit :
- un test de signature (noms, sortes et valeurs par défaut des paramètres)
- un test du cas nominal, sur le type rendu à partir d'un dict SOAP canonique
- un test de cas limite (réponse vide ou None)
- un test de la forme de la requête, qui vérifie le dict envoyé à ``call_service``,
  y compris la règle critique d'exclusion d'``implId`` pour Lire/Modifier/Supprimer.
"""

import inspect
from datetime import date

import pytest

import pyetnic.eprom
import pyetnic.nomenclatures
import pyetnic.services
from pyetnic.eprom import (
    Doc1PopulationLineSave,
    Doc1PopulationListSave,
    Doc2ActiviteEnseignementLineSave,
    Doc2ActiviteEnseignementListSave,
    Doc2InterventionExtLineSave,
    Doc2InterventionExtListSave,
    Doc3ActiviteDetailSave,
    Doc3ActiviteListeSave,
    Doc3EnseignantDetailSave,
    Doc3EnseignantListSave,
    Formation,
    FormationDocument1,
    FormationDocument2,
    FormationDocument3,
    FormationsListeResult,
    Organisation,
    OrganisationApercu,
    OrganisationId,
    StatutDocument,
    approuver_document_1,
    creer_organisation,
    lire_document_1,
    lire_document_2,
    lire_document_3,
    lire_organisation,
    lister_formations,
    lister_formations_organisables,
    modifier_document_1,
    modifier_document_2,
    modifier_document_3,
    modifier_organisation,
    supprimer_organisation,
)
from pyetnic.exceptions import EtnicBusinessError

from .fixtures.eprom_responses import (
    CANONICAL_DOCUMENT1_APPROUVE_RESPONSE,
    CANONICAL_DOCUMENT1_RESPONSE,
    CANONICAL_DOCUMENT2_RESPONSE,
    CANONICAL_DOCUMENT3_RESPONSE,
    CANONICAL_LISTER_FORMATIONS_ORGANISABLES_RESPONSE,
    CANONICAL_LISTER_FORMATIONS_RESPONSE,
    CANONICAL_ORGANISATION_RESPONSE,
    EMPTY_FORMATIONS_LISTE_RESPONSE,
    EMPTY_RESPONSE,
    SUCCESS_FALSE_RESPONSE,
)

# ---------------------------------------------------------------------------
# Aides
# ---------------------------------------------------------------------------

REQ_ID_FIELDS = {"anneeScolaire", "etabId", "numAdmFormation", "numOrganisation"}


def _org_id(num_org: int = 1, with_impl: bool = False) -> OrganisationId:
    return OrganisationId(
        anneeScolaire="2024-2025",
        etabId=1234,
        numAdmFormation=328,
        numOrganisation=num_org,
        implId=5678 if with_impl else None,
    )


# ===========================================================================
# FormationsListeService
# ===========================================================================


class TestListerFormations:
    def test_signature(self):
        sig = inspect.signature(lister_formations)
        params = sig.parameters
        assert set(params) == {"annee_scolaire", "etab_id", "impl_id"}
        for p in params.values():
            assert p.default is None

    def test_happy_path_returns_formations_liste_result(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_LISTER_FORMATIONS_RESPONSE
        result = lister_formations(annee_scolaire="2024-2025", etab_id=1234, impl_id=5678)

        assert isinstance(result, FormationsListeResult)
        assert result.success is True
        assert bool(result) is True
        assert len(result) == 2
        assert all(isinstance(f, Formation) for f in result)

        first = result.formations[0]
        assert first.numAdmFormation == 328
        assert first.libelleFormation == "Formation Test 1"
        assert first.codeFormation == "F328"
        assert len(first.organisations) == 1
        org = first.organisations[0]
        assert isinstance(org, OrganisationApercu)
        assert org.id.numOrganisation == 1
        assert org.dateDebutOrganisation == date(2024, 9, 2)
        assert isinstance(org.statutDocumentOrganisation, StatutDocument)

    def test_empty_response(self, mock_soap_call):
        mock_soap_call.return_value = EMPTY_FORMATIONS_LISTE_RESPONSE
        result = lister_formations()
        assert result.success is True
        assert len(result) == 0

    def test_error_response_raises(self, mock_soap_call):
        mock_soap_call.return_value = SUCCESS_FALSE_RESPONSE
        with pytest.raises(EtnicBusinessError):
            lister_formations()

    def test_request_shape(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_LISTER_FORMATIONS_RESPONSE
        lister_formations(annee_scolaire="2024-2025", etab_id=1234, impl_id=5678)

        assert mock_soap_call.call_count == 1
        call = mock_soap_call.call_args
        assert call.args[0] == "ListerFormations"
        assert call.kwargs == {
            "anneeScolaire": "2024-2025",
            "etabId": 1234,
            "implId": 5678,
        }


class TestListerFormationsOrganisables:
    def test_signature(self):
        sig = inspect.signature(lister_formations_organisables)
        params = sig.parameters
        assert set(params) == {"annee_scolaire", "etab_id", "impl_id"}

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_LISTER_FORMATIONS_ORGANISABLES_RESPONSE
        result = lister_formations_organisables(annee_scolaire="2024-2025", etab_id=1234, impl_id=5678)

        assert isinstance(result, FormationsListeResult)
        assert result.success is True
        assert len(result) == 2
        assert all(f.organisations == [] for f in result)

    def test_empty_response(self, mock_soap_call):
        mock_soap_call.return_value = EMPTY_FORMATIONS_LISTE_RESPONSE
        result = lister_formations_organisables()
        assert result.success is True
        assert len(result) == 0

    def test_request_shape(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_LISTER_FORMATIONS_ORGANISABLES_RESPONSE
        lister_formations_organisables(annee_scolaire="2024-2025", etab_id=1234, impl_id=5678)

        call = mock_soap_call.call_args
        assert call.args[0] == "ListerFormationsOrganisables"
        assert call.kwargs == {
            "anneeScolaire": "2024-2025",
            "etabId": 1234,
            "implId": 5678,
        }


# ===========================================================================
# OrganisationService
# ===========================================================================


class TestLireOrganisation:
    def test_signature(self):
        sig = inspect.signature(lire_organisation)
        assert list(sig.parameters) == ["organisation_id"]

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_ORGANISATION_RESPONSE
        org = lire_organisation(_org_id())

        assert isinstance(org, Organisation)
        assert org.dateDebutOrganisation == date(2024, 9, 2)
        assert org.dateFinOrganisation == date(2025, 6, 27)
        assert org.nombreSemaineFormation == 36
        assert isinstance(org.statutDocumentOrganisation, StatutDocument)
        assert org.valorisationAcquis is True

    def test_empty_response_raises(self, mock_soap_call):
        mock_soap_call.return_value = EMPTY_RESPONSE
        with pytest.raises(EtnicBusinessError):
            lire_organisation(_org_id())

    def test_request_excludes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_ORGANISATION_RESPONSE
        lire_organisation(_org_id(with_impl=True))

        call = mock_soap_call.call_args
        assert call.args[0] == "LireOrganisation"
        assert "implId" not in call.kwargs["id"]
        assert set(call.kwargs["id"]) == REQ_ID_FIELDS


class TestCreerOrganisation:
    def test_signature(self):
        sig = inspect.signature(creer_organisation)
        params = sig.parameters
        # arguments positionnels obligatoires
        for name in ("annee_scolaire", "etab_id", "impl_id", "num_adm_formation", "date_debut", "date_fin"):
            assert name in params
            assert params[name].default is inspect.Parameter.empty
        # les paramètres facultatifs valent None par défaut
        for name in ("organisationPeriodesSupplOuEPT", "valorisationAcquis", "reorientation7TP"):
            assert name in params
            assert params[name].default is None

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_ORGANISATION_RESPONSE
        org = creer_organisation(
            annee_scolaire="2024-2025",
            etab_id=1234,
            impl_id=5678,
            num_adm_formation=328,
            date_debut=date(2024, 9, 2),
            date_fin=date(2025, 6, 27),
        )
        assert isinstance(org, Organisation)
        assert org.id.numOrganisation == 1
        assert org.id.implId == 5678

    def test_request_includes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_ORGANISATION_RESPONSE
        creer_organisation(
            annee_scolaire="2024-2025",
            etab_id=1234,
            impl_id=5678,
            num_adm_formation=328,
            date_debut=date(2024, 9, 2),
            date_fin=date(2025, 6, 27),
            valorisationAcquis=True,
            reorientation7TP=False,
        )
        call = mock_soap_call.call_args
        assert call.args[0] == "CreerOrganisation"
        # CreerOrganisation EST la seule opération qui inclut implId
        assert call.kwargs["id"]["implId"] == 5678
        assert "numOrganisation" not in call.kwargs["id"]
        assert call.kwargs["dateDebutOrganisation"] == date(2024, 9, 2)
        assert call.kwargs["valorisationAcquis"] is True
        assert call.kwargs["reorientation7TP"] is False


class TestModifierOrganisation:
    def test_signature(self):
        sig = inspect.signature(modifier_organisation)
        assert list(sig.parameters) == ["organisation"]

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_ORGANISATION_RESPONSE
        org = Organisation(
            id=_org_id(with_impl=True),
            dateDebutOrganisation=date(2024, 9, 2),
            dateFinOrganisation=date(2025, 6, 27),
            valorisationAcquis=True,
        )
        result = modifier_organisation(org)
        assert isinstance(result, Organisation)
        assert result.id == _org_id(with_impl=True)

    def test_request_excludes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_ORGANISATION_RESPONSE
        org = Organisation(
            id=_org_id(with_impl=True),
            dateDebutOrganisation=date(2024, 9, 2),
            dateFinOrganisation=date(2025, 6, 27),
        )
        modifier_organisation(org)
        call = mock_soap_call.call_args
        assert call.args[0] == "ModifierOrganisation"
        assert "implId" not in call.kwargs["id"]
        assert set(call.kwargs["id"]) == REQ_ID_FIELDS


class TestSupprimerOrganisation:
    def test_signature(self):
        sig = inspect.signature(supprimer_organisation)
        assert list(sig.parameters) == ["organisation_id"]

    def test_success_returns_true(self, mock_soap_call):
        mock_soap_call.return_value = {"body": {"success": True}}
        assert supprimer_organisation(_org_id()) is True

    def test_failure_raises(self, mock_soap_call):
        mock_soap_call.return_value = {"body": {"success": False}}
        with pytest.raises(EtnicBusinessError):
            supprimer_organisation(_org_id())

    def test_request_excludes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = {"body": {"success": True}}
        supprimer_organisation(_org_id(with_impl=True))
        call = mock_soap_call.call_args
        assert call.args[0] == "SupprimerOrganisation"
        assert "implId" not in call.kwargs["id"]


# ===========================================================================
# Document1Service
# ===========================================================================


class TestLireDocument1:
    def test_signature(self):
        assert list(inspect.signature(lire_document_1).parameters) == ["organisation_id"]

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT1_RESPONSE
        doc = lire_document_1(_org_id())
        assert isinstance(doc, FormationDocument1)
        assert doc.populationListe is not None
        assert len(doc.populationListe.population) == 1
        line = doc.populationListe.population[0]
        assert line.coAnnEtude == 1
        assert line.nbEleveA == 10
        assert line.swAppD1 is False

    def test_empty_response_raises(self, mock_soap_call):
        mock_soap_call.return_value = EMPTY_RESPONSE
        with pytest.raises(EtnicBusinessError):
            lire_document_1(_org_id())

    def test_request_excludes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT1_RESPONSE
        lire_document_1(_org_id(with_impl=True))
        call = mock_soap_call.call_args
        assert call.args[0] == "LireDocument1"
        assert "implId" not in call.kwargs["id"]


class TestModifierDocument1:
    def test_signature(self):
        sig = inspect.signature(modifier_document_1)
        assert list(sig.parameters) == ["organisation_id", "population_liste"]
        assert sig.parameters["population_liste"].default is None

    def test_happy_path_with_population(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT1_RESPONSE
        liste = Doc1PopulationListSave(
            population=[Doc1PopulationLineSave(coAnnEtude=1, nbEleveA=10)]
        )
        doc = modifier_document_1(_org_id(), population_liste=liste)
        assert isinstance(doc, FormationDocument1)

        call = mock_soap_call.call_args
        assert call.args[0] == "ModifierDocument1"
        assert "implId" not in call.kwargs["id"]
        assert "populationListe" in call.kwargs

    def test_happy_path_without_population(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT1_RESPONSE
        modifier_document_1(_org_id())
        call = mock_soap_call.call_args
        assert "populationListe" not in call.kwargs


class TestApprouverDocument1:
    def test_signature(self):
        sig = inspect.signature(approuver_document_1)
        assert list(sig.parameters) == ["organisation_id", "population_liste"]
        # Obligatoire depuis 0.3.0 (#34) : sans elle, le serveur refuse l'approbation (20104).
        assert sig.parameters["population_liste"].default is inspect.Parameter.empty

    def test_without_population_is_refused_before_any_call(self, mock_soap_call):
        with pytest.raises(TypeError, match="20104"):
            approuver_document_1(_org_id(), None)
        mock_soap_call.assert_not_called()

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT1_APPROUVE_RESPONSE
        doc = approuver_document_1(_org_id(), Doc1PopulationListSave([Doc1PopulationLineSave(coAnnEtude=1)]))
        assert isinstance(doc, FormationDocument1)
        assert doc.populationListe.population[0].swAppD1 is True

        call = mock_soap_call.call_args
        assert call.args[0] == "ApprouverDocument1"
        assert "implId" not in call.kwargs["id"]

    def test_with_population_liste(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT1_APPROUVE_RESPONSE
        liste = Doc1PopulationListSave(
            population=[Doc1PopulationLineSave(coAnnEtude=1, nbEleveA=12)]
        )
        approuver_document_1(_org_id(), population_liste=liste)
        call = mock_soap_call.call_args
        assert "populationListe" in call.kwargs


# ===========================================================================
# Document2Service
# ===========================================================================


class TestLireDocument2:
    def test_signature(self):
        assert list(inspect.signature(lire_document_2).parameters) == ["organisation_id"]

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT2_RESPONSE
        doc = lire_document_2(_org_id())
        assert isinstance(doc, FormationDocument2)
        assert doc.swAppD2 is True

        ae = doc.activiteEnseignementDetail
        assert ae is not None
        assert ae.nbTotPeriodePrevueAn1 == 28.0
        assert len(ae.activiteEnseignementListe.activiteEnseignement) == 1
        line = ae.activiteEnseignementListe.activiteEnseignement[0]
        assert line.coNumBranche == 10
        assert line.nbEleveC1 == 15

        ie = doc.interventionExterieureListe
        assert ie is not None
        assert len(ie.interventionExterieure) == 1
        assert ie.interventionExterieure[0].coNumIex == 1
        assert ie.interventionExterieure[0].periodeListe is not None
        assert len(ie.interventionExterieure[0].periodeListe.periode) == 1

    def test_empty_response_raises(self, mock_soap_call):
        mock_soap_call.return_value = EMPTY_RESPONSE
        with pytest.raises(EtnicBusinessError):
            lire_document_2(_org_id())

    def test_request_excludes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT2_RESPONSE
        lire_document_2(_org_id(with_impl=True))
        call = mock_soap_call.call_args
        assert call.args[0] == "LireDocument2"
        assert "implId" not in call.kwargs["id"]


class TestModifierDocument2:
    def test_signature(self):
        sig = inspect.signature(modifier_document_2)
        assert list(sig.parameters) == [
            "organisation_id",
            "activite_enseignement_liste",
            "intervention_exterieure_liste",
        ]
        assert sig.parameters["activite_enseignement_liste"].default is None
        assert sig.parameters["intervention_exterieure_liste"].default is None

    def test_with_activite_only(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT2_RESPONSE
        liste = Doc2ActiviteEnseignementListSave(
            activiteEnseignement=[Doc2ActiviteEnseignementLineSave(coNumBranche=10, nbEleveC1=20)]
        )
        modifier_document_2(_org_id(), activite_enseignement_liste=liste)
        call = mock_soap_call.call_args
        assert call.args[0] == "ModifierDocument2"
        assert "activiteEnseignementListe" in call.kwargs
        assert "interventionExterieureListe" not in call.kwargs
        assert "implId" not in call.kwargs["id"]

    def test_with_intervention_only(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT2_RESPONSE
        liste = Doc2InterventionExtListSave(
            interventionExterieure=[Doc2InterventionExtLineSave(coCatCol="X")]
        )
        modifier_document_2(_org_id(), intervention_exterieure_liste=liste)
        call = mock_soap_call.call_args
        assert "interventionExterieureListe" in call.kwargs
        assert "activiteEnseignementListe" not in call.kwargs

    def test_with_both(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT2_RESPONSE
        modifier_document_2(
            _org_id(),
            activite_enseignement_liste=Doc2ActiviteEnseignementListSave(),
            intervention_exterieure_liste=Doc2InterventionExtListSave(),
        )
        call = mock_soap_call.call_args
        assert "activiteEnseignementListe" in call.kwargs
        assert "interventionExterieureListe" in call.kwargs

    def test_with_neither(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT2_RESPONSE
        modifier_document_2(_org_id())
        call = mock_soap_call.call_args
        assert "activiteEnseignementListe" not in call.kwargs
        assert "interventionExterieureListe" not in call.kwargs


# ===========================================================================
# Document3Service
# ===========================================================================


class TestLireDocument3:
    def test_signature(self):
        assert list(inspect.signature(lire_document_3).parameters) == ["organisation_id"]

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT3_RESPONSE
        doc = lire_document_3(_org_id())
        assert isinstance(doc, FormationDocument3)
        assert doc.activiteListe is not None
        assert len(doc.activiteListe.activite) == 1

        act = doc.activiteListe.activite[0]
        assert act.coNumBranche == 10
        assert act.teNomBranche == "Mathématiques"
        assert act.enseignantListe is not None
        assert len(act.enseignantListe.enseignant) == 1

        ens = act.enseignantListe.enseignant[0]
        assert ens.noMatEns == "123456"
        assert ens.nbPeriodesAttribuees == 4.0

    def test_empty_response_raises(self, mock_soap_call):
        mock_soap_call.return_value = EMPTY_RESPONSE
        with pytest.raises(EtnicBusinessError):
            lire_document_3(_org_id())

    def test_request_excludes_impl_id(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT3_RESPONSE
        lire_document_3(_org_id(with_impl=True))
        call = mock_soap_call.call_args
        assert call.args[0] == "LireDocument3"
        assert "implId" not in call.kwargs["id"]


class TestModifierDocument3:
    def test_signature(self):
        sig = inspect.signature(modifier_document_3)
        assert list(sig.parameters) == ["organisation_id", "activite_liste"]
        # activite_liste n'a pas de valeur par défaut : le XSD l'exige
        assert sig.parameters["activite_liste"].default is inspect.Parameter.empty

    def test_happy_path(self, mock_soap_call):
        mock_soap_call.return_value = CANONICAL_DOCUMENT3_RESPONSE
        liste = Doc3ActiviteListeSave(
            activite=[
                Doc3ActiviteDetailSave(
                    coNumBranche=10,
                    noAnneeEtude="1",
                    enseignantListe=Doc3EnseignantListSave(
                        enseignant=[
                            Doc3EnseignantDetailSave(
                                coNumAttribution=1,
                                noMatEns="123456",
                                coDispo="D",
                                teStatut="DEF",
                                nbPeriodesAttribuees=4.0,
                            )
                        ]
                    ),
                )
            ]
        )
        doc = modifier_document_3(_org_id(), liste)
        assert isinstance(doc, FormationDocument3)

        call = mock_soap_call.call_args
        assert call.args[0] == "ModifierDocument3"
        assert "implId" not in call.kwargs["id"]
        assert "activiteListe" in call.kwargs


# ===========================================================================
# Dataclasses stables : test d'import rapide
# ===========================================================================


def test_stable_dataclasses_importable_from_eprom():
    """Chaque dataclass stable doit être accessible par ``pyetnic.eprom.X``."""
    stable_names = [
        "StatutDocument",
        "OrganisationId",
        "OrganisationApercu",
        "Organisation",
        "Formation",
        "FormationsListeResult",
        "Doc1PopulationLine",
        "Doc1PopulationList",
        "Doc1PopulationLineSave",
        "Doc1PopulationListSave",
        "FormationDocument1",
        "Doc2ActiviteEnseignementLine",
        "Doc2ActiviteEnseignementList",
        "Doc2ActiviteEnseignementDetail",
        "Doc2PeriodeExtLine",
        "Doc2PeriodeExtList",
        "Doc2InterventionExtLine",
        "Doc2InterventionExtList",
        "Doc2ActiviteEnseignementLineSave",
        "Doc2ActiviteEnseignementListSave",
        "Doc2PeriodeExtLineSave",
        "Doc2PeriodeExtListSave",
        "Doc2InterventionExtLineSave",
        "Doc2InterventionExtListSave",
        "FormationDocument2",
        "Doc3EnseignantDetail",
        "Doc3EnseignantList",
        "Doc3ActiviteDetail",
        "Doc3ActiviteListe",
        "Doc3EnseignantDetailSave",
        "Doc3EnseignantListSave",
        "Doc3ActiviteDetailSave",
        "Doc3ActiviteListeSave",
        "FormationDocument3",
    ]
    for name in stable_names:
        assert hasattr(pyetnic.eprom, name), f"Missing stable export: pyetnic.eprom.{name}"


def test_types_intervention_exterieure_constant_is_gone():
    """TYPES_INTERVENTION_EXTERIEURE est retiré en 1.0 : l'énumération TypeInterventionExterieure le remplace."""
    for module in (pyetnic.eprom, pyetnic.services, pyetnic.nomenclatures):
        assert not hasattr(module, "TYPES_INTERVENTION_EXTERIEURE")
    assert [m.value for m in pyetnic.eprom.TypeInterventionExterieure]