"""Tests de régression : les exceptions inattendues se propagent.

Avant la phase 1.5, ``FormationsListeService`` avait des clauses
``except Exception`` qui avalaient les bogues du parseur (KeyError,
TypeError...) et les changeaient en ``FormationsListeResult(success=False, ...)``,
ce qui masquait de vrais bogues. Désormais ces exceptions se propagent avec
leur trace complète.
"""

import pytest

from pyetnic.eprom import lister_formations, lister_formations_organisables


def test_lister_formations_propagates_keyerror_from_parser(mock_soap_call):
    """Une réponse malformée (sans 'success') doit lever KeyError, pas être
    enveloppée dans FormationsListeResult(success=False).
    """
    mock_soap_call.return_value = {"body": {}}
    with pytest.raises(KeyError):
        lister_formations(annee_scolaire="2024-2025")


def test_lister_formations_organisables_propagates_keyerror(mock_soap_call):
    mock_soap_call.return_value = {"body": {}}
    with pytest.raises(KeyError):
        lister_formations_organisables(annee_scolaire="2024-2025")
