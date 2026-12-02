"""Unit tests for pyetnic.services._helpers."""

from dataclasses import dataclass, field
from typing import List, Optional

import pytest

from pyetnic.services._helpers import (
    _as_list,
    _flatten_messages,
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
        """A dataclass where every field is None produces an empty dict."""
        @dataclass
        class _AllOptional:
            a: Optional[int] = None
            b: Optional[str] = None

        result = to_soap_dict(_AllOptional())
        assert result == {}

    def test_preserves_zero_and_empty_string(self):
        """Zero, empty string, and False are NOT None — they must be preserved."""
        @dataclass
        class _FalsyValues:
            count: int = 0
            name: str = ""
            flag: bool = False

        result = to_soap_dict(_FalsyValues())
        assert result == {'count': 0, 'name': '', 'flag': False}

    def test_with_real_doc1_save_model(self):
        """Smoke test with an actual pyetnic model."""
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
        """The critical business rule: implId must NOT be in the output."""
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
        """Guard against accidental additions to the output."""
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
        """A list with one element must NOT be unwrapped."""
        items = [{'name': 'A'}]
        assert _as_list(items) == [{'name': 'A'}]

    def test_str_treated_as_scalar_not_char_split(self):
        """A bare str (single simple-typed element) must be wrapped, not split.

        zeep returns a bare ``str`` when a repeated simple-typed element occurs
        once (e.g. a single ``autrePrenom``). ``list('Karim')`` would explode
        into individual characters — the bug this guard prevents.
        """
        assert _as_list('Karim') == ['Karim']

    def test_bytes_treated_as_scalar(self):
        assert _as_list(b'x') == [b'x']

    def test_str_list_returned_as_is(self):
        assert _as_list(['Marc', 'Karim']) == ['Marc', 'Karim']


# ---------------------------------------------------------------------------
# _flatten_messages
# ---------------------------------------------------------------------------

class TestFlattenMessages:

    def test_none_returns_empty_list(self):
        assert _flatten_messages(None) == []

    def test_non_dict_returns_empty_list(self):
        assert _flatten_messages("oops") == []

    def test_flattens_error_list(self):
        block = {"error": [{"code": "00009", "description": "Aucun enregistrement"}]}
        assert _flatten_messages(block) == ["00009: Aucun enregistrement"]

    def test_single_dict_per_category_is_normalized(self):
        """zeep may return a single dict (not a list) for one message."""
        block = {"warning": {"code": "12345", "description": "Attention"}}
        assert _flatten_messages(block) == ["12345: Attention"]

    def test_orders_error_warning_info(self):
        block = {
            "info": [{"code": "200", "description": "ok"}],
            "error": [{"code": "1", "description": "err"}],
            "warning": [{"code": "2", "description": "warn"}],
        }
        assert _flatten_messages(block) == ["1: err", "2: warn", "200: ok"]

    def test_returns_only_strings(self):
        block = {"error": [{"code": "1", "description": "x"}]}
        assert all(isinstance(m, str) for m in _flatten_messages(block))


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
