"""Tests unitaires de ``pyetnic.services._helpers``."""

from dataclasses import dataclass, field
from typing import List, Optional

import pytest

from pyetnic.services._helpers import (
    _as_list,
    organisation_request_id,
    response_organisation_id,
    to_soap_dict,
)
from pyetnic.services.models import OrganisationId


# ---------------------------------------------------------------------------
# to_soap_dict
# ---------------------------------------------------------------------------

@dataclass
class _SimpleModel:
    required_field: int
    optional_field: Optional[str] = None


@dataclass
class _NestedModel:
    name: str
    inner: Optional[_SimpleModel] = None


@dataclass
class _ListModel:
    items: List[_SimpleModel] = field(default_factory=list)


class TestToSoapDict:

    def test_strips_none_fields(self):
        obj = _SimpleModel(required_field=42, optional_field=None)
        result = to_soap_dict(obj)
        assert result == {'required_field': 42}
        assert 'optional_field' not in result

    def test_keeps_non_none_fields(self):
        obj = _SimpleModel(required_field=42, optional_field="hello")
        result = to_soap_dict(obj)
        assert result == {'required_field': 42, 'optional_field': 'hello'}

    def test_strips_none_recursively(self):
        obj = _NestedModel(
            name="outer",
            inner=_SimpleModel(required_field=1, optional_field=None),
        )
        result = to_soap_dict(obj)
        assert result == {'name': 'outer', 'inner': {'required_field': 1}}

    def test_strips_none_in_nested_none(self):
        obj = _NestedModel(name="outer", inner=None)
        result = to_soap_dict(obj)
        assert result == {'name': 'outer'}
        assert 'inner' not in result

    def test_strips_none_in_lists(self):
        obj = _ListModel(items=[
            _SimpleModel(required_field=1, optional_field=None),
            _SimpleModel(required_field=2, optional_field="yes"),
        ])
        result = to_soap_dict(obj)
        assert result == {
            'items': [
                {'required_field': 1},
                {'required_field': 2, 'optional_field': 'yes'},
            ],
        }

    def test_exclude_none_false_preserves_nones(self):
        obj = _SimpleModel(required_field=42, optional_field=None)
        result = to_soap_dict(obj, exclude_none=False)
        assert result == {'required_field': 42, 'optional_field': None}

    def test_rejects_non_dataclass(self):
        with pytest.raises(TypeError, match="to_soap_dict attend une instance de dataclass"):
            to_soap_dict({"not": "a dataclass"})

    def test_rejects_class_instead_of_instance(self):
        with pytest.raises(TypeError, match="to_soap_dict attend une instance de dataclass"):
            to_soap_dict(_SimpleModel)

    def test_empty_dataclass_all_none(self):
        """Une dataclass dont chaque champ vaut None donne un dict vide."""
        @dataclass
        class _AllOptional:
            a: Optional[int] = None
            b: Optional[str] = None

        result = to_soap_dict(_AllOptional())
        assert result == {}

    def test_preserves_zero_and_empty_string(self):
        """Zéro, la chaîne vide et False ne sont PAS None : ils doivent être conservés."""
        @dataclass
        class _FalsyValues:
            count: int = 0
            name: str = ""
            flag: bool = False

        result = to_soap_dict(_FalsyValues())
        assert result == {'count': 0, 'name': '', 'flag': False}

    def test_with_real_doc1_save_model(self):
        """Test de fumée avec un vrai modèle pyetnic."""
        from pyetnic.services.models import (
            Doc1PopulationLineSave,
            Doc1PopulationListSave,
        )

        line = Doc1PopulationLineSave(coAnnEtude=1, nbEleveA=12)
        liste = Doc1PopulationListSave(population=[line])
        result = to_soap_dict(liste)

        assert result == {
            'population': [
                {'coAnnEtude': 1, 'nbEleveA': 12},
            ],
        }
        assert 'nbEleveEhr' not in result['population'][0]


# ---------------------------------------------------------------------------
# organisation_request_id
# ---------------------------------------------------------------------------

class TestOrganisationRequestId:

    def test_produces_4_field_dict(self):
        org_id = OrganisationId(
            anneeScolaire="2024-2025",
            etabId=1234,
            numAdmFormation=455,
            numOrganisation=1,
        )
        result = organisation_request_id(org_id)
        assert result == {
            'anneeScolaire': '2024-2025',
            'etabId': 1234,
            'numAdmFormation': 455,
            'numOrganisation': 1,
        }

    def test_excludes_implid(self):
        """La règle métier critique : implId ne doit PAS figurer dans le résultat."""
        org_id = OrganisationId(
            anneeScolaire="2024-2025",
            etabId=1234,
            numAdmFormation=455,
            numOrganisation=1,
            implId=5678,
        )
        result = organisation_request_id(org_id)
        assert 'implId' not in result

    def test_result_has_exactly_4_keys(self):
        """Garde-fou contre un ajout accidentel au résultat."""
        org_id = OrganisationId(
            anneeScolaire="2024-2025",
            etabId=1234,
            numAdmFormation=455,
            numOrganisation=1,
            implId=5678,
        )
        result = organisation_request_id(org_id)
        assert len(result) == 4


# ---------------------------------------------------------------------------
# _as_list
# ---------------------------------------------------------------------------

class TestAsList:

    def test_none_returns_empty_list(self):
        assert _as_list(None) == []

    def test_dict_returns_single_element_list(self):
        d = {'name': 'A', 'value': 1}
        result = _as_list(d)
        assert result == [d]
        assert isinstance(result, list)

    def test_list_returned_as_is(self):
        items = [{'name': 'A'}, {'name': 'B'}]
        assert _as_list(items) == items

    def test_empty_list_returned_as_is(self):
        assert _as_list([]) == []

    def test_single_element_list_stays_list(self):
        """Une liste d'un seul élément ne doit PAS être dépliée."""
        items = [{'name': 'A'}]
        assert _as_list(items) == [{'name': 'A'}]

    def test_str_treated_as_scalar_not_char_split(self):
        """Un str nu (un seul élément de type simple) est mis en liste, pas découpé.

        zeep renvoie un ``str`` nu quand un élément répétable de type simple n'apparaît
        qu'une fois (par exemple un seul ``autrePrenom``). ``list('Karim')`` le
        découperait en caractères isolés : c'est le bogue que ce garde-fou empêche.
        """
        assert _as_list('Karim') == ['Karim']

    def test_bytes_treated_as_scalar(self):
        assert _as_list(b'x') == [b'x']

    def test_str_list_returned_as_is(self):
        assert _as_list(['Marc', 'Karim']) == ['Marc', 'Karim']


# ---------------------------------------------------------------------------
# response_organisation_id (#51)
# ---------------------------------------------------------------------------


class TestResponseOrganisationId:
    CALLER = OrganisationId(anneeScolaire="2025-2026", etabId=1234, numAdmFormation=312, numOrganisation=1)

    def test_the_answer_fills_impl_id(self):
        answer = {"anneeScolaire": "2025-2026", "etabId": 1234, "implId": 5678,
                  "numAdmFormation": 312, "numOrganisation": 1}
        assert response_organisation_id(answer, self.CALLER) == OrganisationId(
            anneeScolaire="2025-2026", etabId=1234, numAdmFormation=312, numOrganisation=1, implId=5678,
        )

    def test_no_id_in_the_answer_keeps_the_caller_s(self):
        assert response_organisation_id(None, self.CALLER) is self.CALLER

    def test_a_part_the_answer_lacks_comes_from_the_caller(self):
        caller = OrganisationId("2025-2026", 1234, 312, 1, implId=5678)
        answer = {"anneeScolaire": "2025-2026", "etabId": 1234, "numAdmFormation": 312,
                  "numOrganisation": 1, "implId": None}
        assert response_organisation_id(answer, caller).implId == 5678
