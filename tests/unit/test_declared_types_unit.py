"""Le contrôle de types dont dépendent les tests de lecture (tests/declared_types.py) trouve ce qu'il faut."""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import List, Optional

from ..declared_types import type_mismatches


@dataclass
class _Line:
    code: str
    count: int
    amount: float
    flag: bool
    note: Optional[str] = None


@dataclass
class _Document:
    day: datetime.date
    lines: List[_Line] = field(default_factory=list)
    detail: Optional[_Line] = None


def test_a_conforming_document_has_no_mismatch():
    line = _Line("1", 3, 2, True)  # un int est un float valable
    assert type_mismatches(_Document(datetime.date(2026, 11, 29), [line], line)) == []


def test_none_in_a_required_field_is_found_in_nested_lines():
    document = _Document(datetime.date(2026, 11, 29), [_Line("1", 3, 2.0, True), _Line(None, 3, 2.0, True)])
    assert type_mismatches(document) == [("_Line.code", "None")]


def test_wrong_simple_types_are_named_never_shown():
    document = _Document(
        datetime.datetime(2026, 11, 29, 12, 0),  # un datetime n'est pas la date déclarée
        detail=_Line(1, True, "2", 1),  # int pour str, bool pour int, str pour float, int pour bool
    )
    assert type_mismatches(document) == [
        ("_Document.day", "datetime"),
        ("_Line.code", "int"),
        ("_Line.count", "bool"),
        ("_Line.amount", "str"),
        ("_Line.flag", "int"),
    ]
