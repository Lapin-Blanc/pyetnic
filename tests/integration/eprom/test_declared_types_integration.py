"""Every EPROM read of TQ, checked against the types the models declare (read only).

zeep reads an empty element as ``None`` whatever its type, and pyetnic checks no
type at run time: a model that declares ``str`` for an element ETNIC sends empty
is wrong without a sound until a consumer validates (Document 2, found by
pyetnic-mcp on 2026-11-29). This test reads every organisation of the current
and the previous school year, and every document the workflow already opens,
then checks every value. About 35 s for a year of 84 organisations.
"""

from __future__ import annotations

import datetime

import pytest

from pyetnic.config import Config
from pyetnic.eprom import (
    EtnicDocumentNotAccessibleError,
    lire_document_1,
    lire_document_1d,
    lire_document_2,
    lire_document_3,
    lire_organisation,
    lister_formations,
    strict_errors,
)

from ...declared_types import type_mismatches

READS = (lire_organisation, lire_document_1, lire_document_1d, lire_document_2, lire_document_3)


def _school_year(today: datetime.date, years_back: int) -> str:
    """A school year starts in September."""
    start = (today.year if today.month >= 9 else today.year - 1) - years_back
    return f"{start}-{start + 1}"


YEARS = [_school_year(datetime.date.today(), 1), _school_year(datetime.date.today(), 0)]


@pytest.mark.parametrize("annee_scolaire", YEARS)
def test_every_read_matches_its_declared_types(annee_scolaire: str) -> None:
    if not Config.ETAB_ID:
        pytest.skip("Config DEFAULT_ETABID non définie dans .env")

    found: dict[str, list[str]] = {}
    with strict_errors():
        formations = lister_formations(annee_scolaire=annee_scolaire, etab_id=Config.ETAB_ID)
        organisations = [o for f in formations.formations for o in f.organisations]
        if not organisations:
            pytest.skip(f"Aucune organisation en {annee_scolaire} sur TQ")
        for name, kind in type_mismatches(formations):
            found.setdefault(f"{name}: {kind}", []).append("lister_formations")
        for apercu in organisations:
            for read in READS:
                try:
                    document = read(apercu.id)
                except EtnicDocumentNotAccessibleError:
                    continue  # a document the workflow does not open yet
                for name, kind in type_mismatches(document):
                    found.setdefault(f"{name}: {kind}", []).append(
                        f"{read.__name__} {apercu.id.numAdmFormation}/{apercu.id.numOrganisation}"
                    )

    # Field names and organisation numbers only: the values may be personal data.
    assert not found, "\n".join(
        f"{problem} ({len(where)}x, e.g. {', '.join(where[:3])})" for problem, where in sorted(found.items())
    )
