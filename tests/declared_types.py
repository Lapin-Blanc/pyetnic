"""Check a parsed read model against the types its dataclasses declare.

pyetnic does not check types at run time: zeep reads an empty element as ``None``
whatever its type, and that ``None`` lands in a field declared ``str`` without a
sound. A consumer that validates (pyetnic-mcp, through pydantic) then refuses the
answer; this helper lets the tests find it first (Document 2, 2026-11-29).
"""

from __future__ import annotations

import dataclasses
import datetime
import typing


def type_mismatches(obj: object) -> list[tuple[str, str]]:
    """``("Model.field", what was found)`` for every value its declared type does not admit.

    Nested dataclasses and lists of them are walked. ``None`` is admitted only by an
    ``Optional`` field; a ``float`` field admits an ``int``; ``bool`` is never taken for
    an ``int``. Only names and types are returned, never a value: a read model may hold
    personal data.
    """
    found: list[tuple[str, str]] = []
    hints = typing.get_type_hints(type(obj))
    for field in dataclasses.fields(obj):
        value, hint = getattr(obj, field.name), hints[field.name]
        args = typing.get_args(hint)
        optional = type(None) in args
        base = next(a for a in args if a is not type(None)) if optional else hint
        name = f"{type(obj).__name__}.{field.name}"
        if value is None:
            if not optional:
                found.append((name, "None"))
        elif typing.get_origin(base) is list:
            for item in value:
                if dataclasses.is_dataclass(item):
                    found += type_mismatches(item)
        elif dataclasses.is_dataclass(base):
            found += type_mismatches(value)
        elif not _admits(base, value):
            found.append((name, type(value).__name__))
    return found


def _admits(declared: object, value: object) -> bool:
    if declared is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if declared is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if declared is datetime.date:
        return isinstance(value, datetime.date) and not isinstance(value, datetime.datetime)
    return not isinstance(declared, type) or isinstance(value, declared)
