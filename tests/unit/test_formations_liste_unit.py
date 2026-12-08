# test_formations_liste_unit.py - tests unitaires de FormationsListeService, sur réponses simulées uniquement.

import pytest

from pyetnic.services.formations_liste import FormationsListeService
from pyetnic.exceptions import EtnicTransportError


def test_lister_formations_does_not_swallow_unexpected_exceptions(monkeypatch):
    """Une exception inattendue se propage telle quelle, sans être enveloppée (phase 1.5)."""
    svc = FormationsListeService()

    def mock_call_service(*args, **kwargs):
        raise RuntimeError("unexpected bug")

    monkeypatch.setattr(svc.client_manager, "call_service", mock_call_service)

    with pytest.raises(RuntimeError, match="unexpected bug"):
        svc.lister_formations()


def test_lister_formations_organisables_does_not_swallow_unexpected_exceptions(monkeypatch):
    svc = FormationsListeService()

    def mock_call_service(*args, **kwargs):
        raise RuntimeError("unexpected bug")

    monkeypatch.setattr(svc.client_manager, "call_service", mock_call_service)

    with pytest.raises(RuntimeError, match="unexpected bug"):
        svc.lister_formations_organisables()


def test_lister_formations_mock_response(monkeypatch):
    svc = FormationsListeService()
    mock_response = {
        "body": {
            "success": True,
            "response": {
                "formation": [
                    {"numAdmFormation": 1, "libelleFormation": "Test Formation", "codeFormation": "TEST001"}
                ]
            },
        }
    }

    def mock_call_service(*args, **kwargs):
        return mock_response

    monkeypatch.setattr(svc.client_manager, "call_service", mock_call_service)

    result = svc.lister_formations()
    assert result.success is True
    assert len(result.formations) == 1
    assert result.formations[0].numAdmFormation == 1
    assert result.formations[0].libelleFormation == "Test Formation"
    assert result.formations[0].codeFormation == "TEST001"


def test_lister_formations_raises_by_default_on_transport_error(monkeypatch):
    """Un échec de transport se propage en EtnicTransportError."""
    svc = FormationsListeService()

    def mock_call_service(*args, **kwargs):
        raise EtnicTransportError("Test transport error")

    monkeypatch.setattr(svc.client_manager, "call_service", mock_call_service)
    with pytest.raises(EtnicTransportError, match="Test transport error"):
        svc.lister_formations()


def test_lister_formations_raises_typed_by_default_on_refusal(monkeypatch):
    from pyetnic.exceptions import EtnicNotFoundError

    svc = FormationsListeService()
    response = {"body": {"success": False, "messages": {"error": [{"code": "00009", "description": "Aucun"}]}}}
    monkeypatch.setattr(svc.client_manager, "call_service", lambda *a, **kw: response)
    with pytest.raises(EtnicNotFoundError):
        svc.lister_formations()


@pytest.mark.parametrize("method", ["lister_formations", "lister_formations_organisables"])
def test_success_without_response_is_an_empty_list(monkeypatch, method):
    """Le contrat rend ``response`` facultatif : un succès qui n'en a pas ne liste rien."""
    svc = FormationsListeService()
    monkeypatch.setattr(svc.client_manager, "call_service",
                        lambda *a, **kw: {"body": {"success": True, "response": None}})
    result = getattr(svc, method)()
    assert result.success is True
    assert result.formations == []


def _liste_with(*organisations: dict) -> dict:
    org = {"dateDebutOrganisation": "2025-09-01", "dateFinOrganisation": "2026-06-30"}
    return {
        "body": {
            "success": True,
            "response": {
                "formation": [{
                    "numAdmFormation": 312, "libelleFormation": "Formation", "codeFormation": "X",
                    "organisation": [{**org, **o} for o in organisations],
                }]
            },
        }
    }


@pytest.mark.parametrize(
    "impl_id, returned, expected",
    [
        (5678, None, 5678),   # filtré sur l'implantation : la réponse l'omet (#51)
        (None, 5678, 5678),   # sans filtre : la réponse l'indique sur chaque organisation
        (None, None, None),
    ],
)
def test_lister_formations_fills_impl_id(monkeypatch, impl_id, returned, expected):
    from pyetnic.config import Config

    svc = FormationsListeService()
    sent = {}

    def fake_call(method, **kwargs):
        sent.update(kwargs)
        return _liste_with({"numOrganisation": 1, "implId": returned})

    monkeypatch.setattr(svc.client_manager, "call_service", fake_call)
    Config.IMPL_ID = None  # pas d'implantation par défaut venue du .env d'un développeur
    try:
        result = svc.lister_formations(annee_scolaire="2025-2026", etab_id=1234, impl_id=impl_id)
    finally:
        Config._reset()
    assert sent["implId"] == impl_id
    assert result.formations[0].organisations[0].id.implId == expected
