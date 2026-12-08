"""Tests de régression de la hiérarchie des exceptions EPROM.

Ces tests vérifient la hiérarchie des types et les signatures de construction.
Ils ne vérifient PAS qu'un service lève réellement ces exceptions : c'est l'objet
de la phase 1.3.
"""

import pytest

from pyetnic import (
    EtnicAlreadyApprovedError,
    EtnicBusinessError,
    EtnicConcurrencyError,
    EtnicDocumentNotAccessibleError,
    EtnicError,
    EtnicNotFoundError,
    EtnicTransportError,
    EtnicValidationError,
)


# ---------------------------------------------------------------------------
# Hiérarchie
# ---------------------------------------------------------------------------


def test_etnic_error_is_base():
    assert issubclass(EtnicError, Exception)


def test_transport_error_inherits_from_etnic_error():
    assert issubclass(EtnicTransportError, EtnicError)


def test_business_error_inherits_from_etnic_error():
    assert issubclass(EtnicBusinessError, EtnicError)


def test_document_not_accessible_inherits_from_business_error():
    assert issubclass(EtnicDocumentNotAccessibleError, EtnicBusinessError)


def test_not_found_inherits_from_business_error():
    assert issubclass(EtnicNotFoundError, EtnicBusinessError)


def test_validation_inherits_from_business_error():
    assert issubclass(EtnicValidationError, EtnicBusinessError)


def test_already_approved_inherits_from_business_error():
    assert issubclass(EtnicAlreadyApprovedError, EtnicBusinessError)


def test_concurrency_inherits_from_business_error():
    assert issubclass(EtnicConcurrencyError, EtnicBusinessError)


# ---------------------------------------------------------------------------
# Signatures de construction
# ---------------------------------------------------------------------------


def test_transport_error_construction():
    err = EtnicTransportError("network down", soap_fault=ValueError("inner"), request_id="abc-123")
    assert err.message == "network down"
    assert isinstance(err.soap_fault, ValueError)
    assert err.request_id == "abc-123"
    assert str(err) == "network down"


def test_transport_error_minimal_construction():
    err = EtnicTransportError("oops")
    assert err.message == "oops"
    assert err.soap_fault is None
    assert err.request_id is None


def test_business_error_construction():
    err = EtnicBusinessError(
        "Doc 3 not accessible",
        code="20102",
        description="Documents 1 and 2 must be approved",
        request_id="abc-123",
    )
    assert err.code == "20102"
    assert err.description == "Documents 1 and 2 must be approved"
    assert err.request_id == "abc-123"


def test_business_error_minimal_construction():
    err = EtnicBusinessError("vague error")
    assert err.code is None
    assert err.description is None


def test_specialized_business_errors_inherit_constructor():
    """Les sous-classes d'EtnicBusinessError acceptent les mêmes arguments nommés."""
    err = EtnicDocumentNotAccessibleError(
        "Doc 3 not accessible",
        code="20102",
        description='Les "Doc A" et "Doc 2" doivent être approuvés pour pouvoir accéder au "Doc 3"',
    )
    assert err.code == "20102"

    nf = EtnicNotFoundError("not found", code="00009")
    assert nf.code == "00009"

    val = EtnicValidationError("bad input", code="X")
    assert val.code == "X"


# ---------------------------------------------------------------------------
# extract_error_info : résolution du requestId (bogue latent #4)
# ---------------------------------------------------------------------------

def test_extract_error_info_reads_header_request_id():
    """Les services v1/v3 portent le requestId dans un en-tête SOAP."""
    from pyetnic.exceptions import extract_error_info

    result = {
        "header": {"requestId": "header-rid"},
        "body": {
            "success": False,
            "messages": {"error": [{"code": "00009", "description": "rien"}]},
        },
    }
    code, _, request_id = extract_error_info(result)
    assert code == "00009"
    assert request_id == "header-rid"


def test_extract_error_info_falls_back_to_body_request_id():
    """Common_v2 (Organisation v7) porte le requestId en attribut du corps, pas dans
    un en-tête SOAP : extract_error_info doit quand même le faire remonter."""
    from pyetnic.exceptions import extract_error_info

    result = {
        "body": {
            "requestId": "body-rid",
            "success": False,
            "messages": {"error": [{"code": "30004", "description": "type IE incorrect"}]},
        },
    }
    code, _, request_id = extract_error_info(result)
    assert code == "30004"
    assert request_id == "body-rid"


def test_extract_error_info_header_request_id_takes_precedence():
    """Quand les deux sont présents, la valeur de l'en-tête l'emporte (sans régression)."""
    from pyetnic.exceptions import extract_error_info

    result = {
        "header": {"requestId": "header-rid"},
        "body": {
            "requestId": "body-rid",
            "success": False,
            "messages": {"error": [{"code": "1", "description": "x"}]},
        },
    }
    _, _, request_id = extract_error_info(result)
    assert request_id == "header-rid"


@pytest.mark.parametrize("module", ["pyetnic", "pyetnic.eprom", "pyetnic.soap_client"])
def test_soap_error_is_gone(module):
    """SoapError, alias déprécié d'EtnicTransportError, est retiré en 1.0."""
    import importlib

    assert not hasattr(importlib.import_module(module), "SoapError")
