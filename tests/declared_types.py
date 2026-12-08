"""Confronte un modèle de lecture aux types que déclarent ses dataclasses.

pyetnic ne vérifie pas les types à l'exécution : zeep lit un élément vide ``None``
quel que soit son type, et ce ``None`` aboutit sans bruit dans un champ déclaré
``str``. Un consommateur qui valide (pyetnic-mcp, par pydantic) refuse alors la
réponse ; cette aide permet aux tests de le repérer avant lui (Document 2, 2026-11-29).
"""

from __future__ import annotations

import dataclasses
import datetime
import typing


def type_mismatches(obj: object) -> list[tuple[str, str]]:
    """``("Modèle.champ", ce qui a été trouvé)`` pour chaque valeur que son type déclaré n'admet pas.

    Les dataclasses imbriquées et leurs listes sont parcourues. ``None`` n'est admis que
    par un champ ``Optional`` ; un champ ``float`` admet un ``int`` ; un ``bool`` n'est
    jamais pris pour un ``int``. Seuls des noms et des types sont rendus, jamais une
    valeur : un modèle de lecture peut contenir des données personnelles.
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
