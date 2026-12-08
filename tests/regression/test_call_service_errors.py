"""Tests de régression de la gestion des erreurs de SoapClientManager.call_service."""

from unittest.mock import MagicMock, patch

import pytest
from zeep.exceptions import Fault

from pyetnic.exceptions import EtnicTransportError
from pyetnic.soap_client import SoapClientManager


def test_attribute_error_is_not_swallowed_as_transport_error():
    """Une AttributeError doit se propager, pas être enveloppée dans une EtnicTransportError.

    Avant la phase 1.4, call_service attrapait AttributeError et l'enveloppait
    dans SoapError (retiré en 1.0), ce qui masquait de vrais bogues comme une faute
    de frappe dans un nom de méthode. Désormais, AttributeError se propage telle
    quelle et le développeur voit l'erreur réelle.
    """
    mgr = SoapClientManager("ORGANISATION")

    fake_service = MagicMock()
    fake_method = MagicMock(side_effect=AttributeError("simulated attribute error"))
    fake_service.SomeMethod = fake_method

    with patch.object(mgr, "_initialize_client", return_value=fake_service):
        with pytest.raises(AttributeError, match="simulated attribute error"):
            mgr.call_service("SomeMethod")


def test_fault_is_still_wrapped_as_transport_error():
    """Une Fault de zeep est toujours attrapée et enveloppée (référence de régression)."""
    mgr = SoapClientManager("ORGANISATION")

    fake_service = MagicMock()
    fake_method = MagicMock(side_effect=Fault("simulated SOAP fault"))
    fake_service.SomeMethod = fake_method

    with patch.object(mgr, "_initialize_client", return_value=fake_service):
        with pytest.raises(EtnicTransportError):
            mgr.call_service("SomeMethod")
