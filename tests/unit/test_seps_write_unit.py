"""Tests unitaires des services d'écriture SEPS, API en construction.

Ce sont des contrôles de base. L'API d'écriture SEPS est classée « en construction »
selon ``docs/PUBLIC_API_SURFACE.md`` et peut changer librement : la couverture est donc
volontairement légère par rapport à la suite de régression EPROM.

Objet : vérifier que les champs facultatifs à None sont retirés de la charge utile
SOAP (correctif D2, par ``to_soap_dict``).
"""

import inspect

import pytest

from pyetnic import seps
from pyetnic.config import Config
from pyetnic.services.enregistrer_etudiant import EnregistrerEtudiantService
from pyetnic.services.inscriptions import InscriptionsService
from pyetnic.services.models import (
    EtudiantDetailsSave,
    InscriptionInputDataSave,
    InscriptionInputSave,
    SepsNaissanceSave,
    SepsSpecificiteSave,
    SepsUESave,
)
from pyetnic.services.seps import SepsAuthError, SepsEtnicError


@pytest.fixture(autouse=True)
def isolate():
    Config._reset()
    Config.ENV = "dev"
    Config.USERNAME = "test"
    Config.PASSWORD = "test"
    yield
    Config._reset()


class TestEnregistrerEtudiantPayload:
    def test_enregistrer_etudiant_payload_excludes_none(self, monkeypatch):
        """Les champs à None sont retirés d'etudiantDetails."""
        service = EnregistrerEtudiantService()

        captured: dict = {}

        def fake_call(method_name, **kwargs):
            captured["method"] = method_name
            captured["kwargs"] = kwargs
            return {
                "body": {
                    "success": True,
                    "response": {"etudiant": {"cfNum": "123-01"}},
                },
            }

        monkeypatch.setattr(service.client_manager, "call_service", fake_call)

        details = EtudiantDetailsSave(
            niss="12345678901",
            nom="DUPONT",
            prenom="Jean",
        )
        service.enregistrer_etudiant(
            mode_enregistrement="DETAILS",
            etudiant_details=details,
        )

        assert captured["method"] == "enregistrerEtudiant"
        payload = captured["kwargs"]["etudiantDetails"]
        assert payload["niss"] == "12345678901"
        assert payload["nom"] == "DUPONT"
        assert payload["prenom"] == "Jean"
        for absent in ("sexe", "naissance", "deces", "adresse", "codeNationalite"):
            assert absent not in payload, f"expected {absent!r} to be stripped"

    def test_modifier_etudiant_payload_excludes_none(self, monkeypatch):
        service = EnregistrerEtudiantService()

        captured: dict = {}

        def fake_call(method_name, **kwargs):
            captured["method"] = method_name
            captured["kwargs"] = kwargs
            return {
                "body": {
                    "success": True,
                    "response": {"etudiantDetails": {"cfNum": "123-01"}},
                },
            }

        monkeypatch.setattr(service.client_manager, "call_service", fake_call)

        details = EtudiantDetailsSave(
            nom="DUPONT",
            naissance=SepsNaissanceSave(date="1990", codePays="150"),
        )
        service.modifier_etudiant(cf_num="123-01", etudiant_details=details)

        assert captured["method"] == "modifierEtudiant"
        payload = captured["kwargs"]["etudiantDetails"]
        assert payload["nom"] == "DUPONT"
        assert payload["naissance"] == {"date": "1990", "codePays": "150"}
        for absent in ("niss", "prenom", "sexe", "adresse", "deces"):
            assert absent not in payload


class TestEnregistrerEtudiantErrors:
    """Une réponse success=False lève une erreur typée, jamais un None silencieux."""

    def test_enregistrer_raises_on_business_error(self, monkeypatch):
        service = EnregistrerEtudiantService()

        def fake_call(method_name, **kwargs):
            return {
                "body": {
                    "success": False,
                    "messages": {
                        "error": [
                            {"code": "30201", "description": "Étudiant déjà existant"},
                        ],
                    },
                },
            }

        monkeypatch.setattr(service.client_manager, "call_service", fake_call)

        with pytest.raises(SepsEtnicError) as exc_info:
            service.enregistrer_etudiant(
                mode_enregistrement="NISS",
                etudiant_details=EtudiantDetailsSave(niss="12345678901"),
            )
        assert exc_info.value.code == "30201"

    def test_modifier_raises_on_auth_error(self, monkeypatch):
        service = EnregistrerEtudiantService()

        def fake_call(method_name, **kwargs):
            return {
                "body": {
                    "success": False,
                    "messages": {
                        "error": [
                            {"code": "30550", "description": "Certificat invalide"},
                        ],
                    },
                },
            }

        monkeypatch.setattr(service.client_manager, "call_service", fake_call)

        with pytest.raises(SepsAuthError) as exc_info:
            service.modifier_etudiant(
                cf_num="123-01",
                etudiant_details=EtudiantDetailsSave(nom="DUPONT"),
            )
        assert exc_info.value.code == "30550"


class TestInscriptionsPayload:
    def test_enregistrer_inscription_payload_excludes_none(self, monkeypatch):
        service = InscriptionsService()

        captured: dict = {}

        def fake_call(method_name, **kwargs):
            captured["method"] = method_name
            captured["kwargs"] = kwargs
            return {
                "body": {
                    "success": True,
                    "response": {"inscription": {"cfNum": "123-01"}},
                },
            }

        monkeypatch.setattr(service._enregistrer, "call_service", fake_call)

        data = InscriptionInputDataSave(
            cfNum="123-01",
            idEtab=1234,
            idImplantation=5678,
            codePostalLieuCours="1000",
            inscription=InscriptionInputSave(
                dateInscription="2024-09-01",
                statut="DE",
                ue=SepsUESave(noAdministratif=328, noOrganisation=1),
            ),
        )
        service.enregistrer_inscription(inscription_input_data=data)

        assert captured["method"] == "enregistrerInscription"
        payload = captured["kwargs"]["inscriptionInputData"]
        assert payload["cfNum"] == "123-01"
        assert payload["idEtab"] == 1234

        inscription = payload["inscription"]
        assert inscription["dateInscription"] == "2024-09-01"
        assert inscription["statut"] == "DE"
        assert inscription["ue"] == {"noAdministratif": 328, "noOrganisation": 1}
        for absent in ("anneeScolaire", "specificite"):
            assert absent not in inscription, f"expected {absent!r} to be stripped"

    def test_specificite_regulier_fields_serialized(self, monkeypatch):
        """regulier1/regulier5 appartiennent au contrat d'entrée (SpecificiteDataType) :
        sérialisés quand ils sont renseignés, retirés quand ils valent None."""
        service = InscriptionsService()
        captured: dict = {}

        def fake_call(method_name, **kwargs):
            captured["kwargs"] = kwargs
            return {"body": {"success": True, "response": {"inscription": {"cfNum": "123-01"}}}}

        monkeypatch.setattr(service._enregistrer, "call_service", fake_call)

        data = InscriptionInputDataSave(
            cfNum="123-01",
            idEtab=1234,
            idImplantation=5678,
            codePostalLieuCours="1000",
            inscription=InscriptionInputSave(
                dateInscription="2024-09-01",
                statut="DE",
                ue=SepsUESave(noAdministratif=328, noOrganisation=1),
                specificite=SepsSpecificiteSave(regulier1="O", regulier5="N"),
            ),
        )
        service.enregistrer_inscription(inscription_input_data=data)

        specificite = captured["kwargs"]["inscriptionInputData"]["inscription"]["specificite"]
        assert specificite == {"regulier1": "O", "regulier5": "N"}

    def test_modifier_inscription_payload_excludes_none(self, monkeypatch):
        service = InscriptionsService()

        captured: dict = {}

        def fake_call(method_name, **kwargs):
            captured["method"] = method_name
            captured["kwargs"] = kwargs
            return {
                "body": {
                    "success": True,
                    "response": {"inscription": {"cfNum": "123-01"}},
                },
            }

        monkeypatch.setattr(service._enregistrer, "call_service", fake_call)

        data = InscriptionInputDataSave(
            cfNum="123-01",
            idEtab=1234,
            idImplantation=5678,
            codePostalLieuCours="1000",
            inscription=InscriptionInputSave(
                dateInscription="2024-09-01",
                statut="AN",
            ),
        )
        service.modifier_inscription(inscription_input_data=data)

        assert captured["method"] == "modifierInscription"
        payload = captured["kwargs"]["inscriptionInputData"]
        inscription = payload["inscription"]
        assert inscription["statut"] == "AN"
        assert "ue" not in inscription
        assert "specificite" not in inscription


class TestPayloadRequired:
    """La fiche ou l'inscription est obligatoire : ``None`` lève avant tout envoi."""

    @pytest.mark.parametrize(
        ("service_class", "client", "call"),
        [
            (EnregistrerEtudiantService, "client_manager", lambda s: s.enregistrer_etudiant("NISS", None)),
            (EnregistrerEtudiantService, "client_manager", lambda s: s.modifier_etudiant("123-01", None)),
            (InscriptionsService, "_enregistrer", lambda s: s.enregistrer_inscription(None)),
            (InscriptionsService, "_enregistrer", lambda s: s.modifier_inscription(None)),
        ],
        ids=["enregistrer_etudiant", "modifier_etudiant", "enregistrer_inscription", "modifier_inscription"],
    )
    def test_none_raises_before_any_call(self, monkeypatch, service_class, client, call):
        service = service_class()
        calls = []
        monkeypatch.setattr(getattr(service, client), "call_service", lambda *a, **k: calls.append(a))

        with pytest.raises(TypeError, match="exige"):
            call(service)
        assert calls == []

    @pytest.mark.parametrize(
        "function",
        ["enregistrer_etudiant", "modifier_etudiant", "enregistrer_inscription", "modifier_inscription"],
    )
    def test_public_signature_has_no_default(self, function):
        parameters = inspect.signature(getattr(seps, function)).parameters
        payload = "inscription_input_data" if "inscription" in function else "etudiant_details"
        assert parameters[payload].default is inspect.Parameter.empty
