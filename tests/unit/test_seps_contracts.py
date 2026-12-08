"""Les contrats SEPS embarqués se chargent hors ligne et portent les champs de la production.

Les contrats viennent des services en ligne (``tools/refresh_contracts.py``), pas du
catalogue SOA, dont les archives « 2.1 » sont en retard sur la production.
"""

from __future__ import annotations

import pytest
from zeep import Client

from pyetnic.soap_client import get_wsdl_path

INSCRIPTION_NS = "http://enseignement.cfwb.be/types/seps/inscription/v1"
ETUDIANT_NS = "http://enseignement.cfwb.be/types/seps/etudiant/v1"

WSDLS = {
    "enregistrer_etudiant": "SEPS_Enregistrer_Etudiant_2.1/SEPSEnregistrerEtudiantService_external_v1.wsdl",
    "recherche_etudiants": "SEPS_Recherche_Etudiants_2.1/SEPSRechercheEtudiantsService_external_v1.wsdl",
    "enregistrer_inscription": "SEPS_Enregistrer_Inscription_2.1/SEPSEnregistrerInscriptionService_external_v1.wsdl",
    "recherche_inscriptions": "SEPS_Recherche_Inscriptions_2.1/SEPSRechercheInscriptionsService_external_v1.wsdl",
    "notifications": "SEPS_Notifications_1.0.8/SEPSNotificationsService_external_v1.wsdl",
}


def _client(name: str) -> Client:
    return Client(get_wsdl_path("pyetnic.resources", WSDLS[name]))


def _elements(client: Client, namespace: str, type_name: str) -> list[str]:
    return [name for name, _ in client.get_type(f"{{{namespace}}}{type_name}").elements]


@pytest.mark.parametrize("name", sorted(WSDLS))
def test_contract_loads_offline(name):
    """Chaque import se résout en un fichier local : aucun réseau n'est nécessaire."""
    assert _client(name).wsdl.services


@pytest.mark.parametrize("name", ["enregistrer_etudiant", "recherche_etudiants"])
def test_etudiant_reports_bis_creation(name):
    assert "bisCreated" in _elements(_client(name), ETUDIANT_NS, "EtudiantType")


@pytest.mark.parametrize("name", ["enregistrer_inscription", "recherche_inscriptions"])
def test_inscription_carries_audit_and_new_fields(name):
    client = _client(name)
    assert _elements(client, INSCRIPTION_NS, "InscriptionType")[-1] == "audit"
    assert "montant" in _elements(client, INSCRIPTION_NS, "DroitInscriptionType")
    assert "fse" in _elements(client, INSCRIPTION_NS, "InscriptionInputType")
    sanction = _elements(client, INSCRIPTION_NS, "SanctionType")
    assert {"pourcentageAttribue", "codeSectionFlag", "codeSection", "point"} <= set(sanction)


def test_enregistrer_inscription_has_regulier3_between_1_and_5():
    """L'enregistrerInscription de production est au niveau du manuel 2.4 (l'ordre de la séquence compte)."""
    specificite = _elements(_client("enregistrer_inscription"), INSCRIPTION_NS, "SpecificiteDataType")
    assert specificite[:3] == ["regulier1", "regulier3", "regulier5"]
    assert "ajournement1Session" in _elements(_client("enregistrer_inscription"), INSCRIPTION_NS, "SanctionType")


def test_recherche_inscriptions_lags_without_regulier3():
    """Le rechercheInscriptions de production sert un inscription_v1 plus ancien (constaté le 2026-11-24).

    Quand un rafraîchissement fait échouer ce test, ETNIC a rattrapé son retard : supprimer le test.
    """
    specificite = _elements(_client("recherche_inscriptions"), INSCRIPTION_NS, "SpecificiteDataType")
    assert "regulier3" not in specificite
