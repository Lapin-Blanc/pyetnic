"""Audit : confronte la population déclarée au Doc 1 d'EPROM aux inscriptions réelles de SEPS.

Pour un établissement et une année scolaire donnés, compare, organisation par
organisation, l'effectif déclaré au Document 1 d'EPROM (la population, qui
détermine le financement) au nombre d'inscriptions réelles enregistrées dans
SEPS. Seules les incohérences sont signalées.

Agrégats seulement : cet outil manipule et affiche **uniquement des compteurs**,
jamais de donnée nominative d'étudiant (ni NISS, ni nom, ni adresse...).

Stratégie :
- un seul appel SEPS en masse récupère toutes les inscriptions, groupées par
  (numAdm, numOrg) ; les inscriptions dont le statut est exclu (annulé, ``AN``)
  sont écartées ;
- le Doc 1 est lu organisation par organisation, mais seulement pour celles dont
  le document population/périodes est approuvé (sinon le Doc 1 n'est pas
  accessible).

Types d'incohérence :
- ``MISMATCH``           - org. approuvée, deux côtés > 0 mais différents ;
- ``DECLARED_NO_SEPS``   - org. approuvée qui déclare une population, SEPS n'en a aucune ;
- ``SEPS_NO_DECLARED``   - org. approuvée qui déclare 0, SEPS a des inscriptions ;
- ``NOT_APPROVED``       - org. pas encore approuvée (Doc 1 illisible) mais SEPS a
                           des inscriptions : le statut réel de l'org. est affiché ;
- ``ORPHAN_SEPS``        - inscriptions SEPS pour une org. absente d'EPROM.

Utilisation :
    python examples/audit_coherence_doc1_seps.py --annee 2025-2026 [--etab 1234]

Demande un ``.env`` configuré pour la production (identifiants EPROM + PFX X509 de SEPS).
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass

import pyetnic.eprom as eprom
import pyetnic.seps as seps
from pyetnic.config import Config

MISMATCH = "MISMATCH"
DECLARED_NO_SEPS = "DECLARED_NO_SEPS"
SEPS_NO_DECLARED = "SEPS_NO_DECLARED"
NOT_APPROVED = "NOT_APPROVED"
ORPHAN_SEPS = "ORPHAN_SEPS"

# Statuts d'inscription SEPS écartés par défaut : ``AN`` = annulé.
DEFAULT_EXCLUDED_STATUSES: tuple[str, ...] = ("AN",)


@dataclass
class Discrepancy:
    """Une organisation où les effectifs du Doc 1 et de SEPS ne concordent pas."""

    num_adm: int
    num_org: int
    code: str
    label: str
    doc1: int
    seps: int
    kind: str
    org_status: str

    @property
    def delta(self) -> int:
        return self.seps - self.doc1


@dataclass
class AuditResult:
    """Résultat d'un audit, compteurs de transparence compris."""

    discrepancies: list[Discrepancy]
    organisations_scanned: int
    seps_total: int
    seps_excluded: int
    excluded_statuses: tuple[str, ...]


def _doc1_headcount(org_id: object) -> int | None:
    """Effectif total déclaré (H+F, additionnés sur toutes les lignes d'année d'études).

    Renvoie ``None`` quand le document ne peut pas être lu malgré un statut
    approuvé (l'organisation est alors ignorée plutôt que signalée avec un faux 0).
    """
    try:
        doc1 = eprom.lire_document_1(org_id)
    except eprom.EtnicError:
        return None
    if not doc1 or not doc1.populationListe or not doc1.populationListe.population:
        return 0
    return sum(
        (line.nbEleveTotHom or 0) + (line.nbEleveTotFem or 0)
        for line in doc1.populationListe.population
    )


def audit(
    annee_scolaire: str,
    etab_id: int,
    excluded_statuses: tuple[str, ...] = DEFAULT_EXCLUDED_STATUSES,
) -> AuditResult:
    """Renvoie les organisations où les effectifs du Doc 1 et de SEPS diffèrent."""
    year_int = int(annee_scolaire.split("-")[0])
    excluded = set(excluded_statuses)

    # 1) Toutes les inscriptions SEPS en un seul appel, groupées par (numAdm, numOrg),
    #    sans les statuts exclus (par exemple annulé).
    seps_by_org: Counter[tuple[int, int]] = Counter()
    seps_total = 0
    seps_excluded = 0
    for ins in seps.rechercher_inscriptions(annee_scolaire=year_int, etab_id=etab_id):
        seps_total += 1
        if ins.statut in excluded:
            seps_excluded += 1
            continue
        if ins.ue:
            seps_by_org[(ins.ue.noAdministratif, ins.ue.noOrganisation)] += 1

    # 2) Organisations EPROM de l'année.
    res = eprom.lister_formations(annee_scolaire=annee_scolaire)
    discrepancies: list[Discrepancy] = []
    accounted: set[tuple[int, int]] = set()
    scanned = 0

    for formation in res.formations:
        for org in formation.organisations:
            scanned += 1
            key = (formation.numAdmFormation, org.id.numOrganisation)
            seps_n = seps_by_org.get(key, 0)
            status = org.statutDocumentPopulationPeriodes
            status_label = status.statut if status else "-"
            approved = bool(status and status.statut == "Approuvé")

            if not approved:
                # Doc 1 inaccessible : signaler seulement si SEPS a déjà des inscriptions
                # (inscriptions réelles antérieures à l'approbation dans EPROM).
                if seps_n:
                    accounted.add(key)
                    discrepancies.append(
                        Discrepancy(key[0], key[1], formation.codeFormation,
                                    formation.libelleFormation, 0, seps_n, NOT_APPROVED, status_label)
                    )
                continue

            accounted.add(key)
            doc1_n = _doc1_headcount(org.id)
            if doc1_n is None or doc1_n == seps_n:
                continue
            if seps_n == 0:
                kind = DECLARED_NO_SEPS
            elif doc1_n == 0:
                kind = SEPS_NO_DECLARED
            else:
                kind = MISMATCH
            discrepancies.append(
                Discrepancy(key[0], key[1], formation.codeFormation,
                            formation.libelleFormation, doc1_n, seps_n, kind, status_label)
            )

    # 3) Inscriptions SEPS qui visent une organisation absente du catalogue EPROM.
    for key, seps_n in seps_by_org.items():
        if key not in accounted:
            discrepancies.append(
                Discrepancy(key[0], key[1], "?",
                            "(organisation absente du catalogue EPROM)", 0, seps_n, ORPHAN_SEPS, "-")
            )

    return AuditResult(discrepancies, scanned, seps_total, seps_excluded, tuple(excluded_statuses))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Confronte la population du Doc 1 d'EPROM aux inscriptions SEPS (incohérences seulement)."
    )
    parser.add_argument("--annee", default="2025-2026", help="année scolaire, par exemple 2025-2026")
    parser.add_argument("--etab", type=int, default=None,
                        help="identifiant de l'établissement (par défaut : DEFAULT_ETABID du .env)")
    parser.add_argument(
        "--exclure-statuts", nargs="*", metavar="STATUT",
        default=list(DEFAULT_EXCLUDED_STATUSES),
        help="statuts d'inscription SEPS à ignorer (par défaut : AN = annulé). "
             "Sans valeur, tous les statuts sont comptés.",
    )
    args = parser.parse_args()

    etab = args.etab or int(Config.ETAB_ID)
    result = audit(args.annee, etab, tuple(args.exclure_statuts))
    header = f"[{args.annee} / etab {etab}]"
    excl_codes = ",".join(result.excluded_statuses) or "-"
    seps_line = (f"  SEPS : {result.seps_total} inscriptions, "
                 f"{result.seps_excluded} exclue(s) [{excl_codes}].")

    if not result.discrepancies:
        print(f"{header} Aucune incohérence Doc 1 <-> SEPS sur "
              f"{result.organisations_scanned} organisations. OK")
        print(seps_line)
        return

    by_kind = Counter(d.kind for d in result.discrepancies)
    print(f"{header} {len(result.discrepancies)} incohérence(s) / "
          f"{result.organisations_scanned} org. : {dict(by_kind)}")
    print(seps_line + "\n")
    print(f"  {'UE/org':<12}{'Doc1':>5}{'SEPS':>5}{'delta':>7}  "
          f"{'type':<17}{'statut org':<15}libellé")
    for d in sorted(result.discrepancies, key=lambda x: (x.kind, -abs(x.delta))):
        ue_org = f"{d.num_adm}/{d.num_org}"
        print(f"  {ue_org:<12}{d.doc1:>5}{d.seps:>5}{d.delta:>+7}  "
              f"{d.kind:<17}{d.org_status:<15}{d.label[:32]}")


if __name__ == "__main__":
    main()
