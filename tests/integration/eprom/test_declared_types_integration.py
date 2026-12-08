"""Chaque lecture EPROM sur TQ, confrontée aux types que déclarent les modèles (lecture seule).

zeep lit un élément vide ``None`` quel que soit son type, et pyetnic ne vérifie
aucun type à l'exécution : un modèle qui déclare ``str`` pour un élément qu'ETNIC
envoie vide est faux sans bruit, jusqu'à ce qu'un consommateur valide (Document 2,
repéré par pyetnic-mcp le 2026-11-29). Ce test lit chaque organisation de l'année
scolaire en cours et de la précédente, et chaque document que le workflow ouvre
déjà, puis vérifie chaque valeur. Environ 35 s pour une année de 84 organisations.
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
    """Une année scolaire commence en septembre."""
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
                    continue  # un document que le workflow n'ouvre pas encore
                for name, kind in type_mismatches(document):
                    found.setdefault(f"{name}: {kind}", []).append(
                        f"{read.__name__} {apercu.id.numAdmFormation}/{apercu.id.numOrganisation}"
                    )

    # Noms de champ et numéros d'organisation seulement : les valeurs peuvent être des données personnelles.
    assert not found, "\n".join(
        f"{problem} ({len(where)}x, e.g. {', '.join(where[:3])})" for problem, where in sorted(found.items())
    )
