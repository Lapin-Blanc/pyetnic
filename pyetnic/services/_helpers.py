"""Aides privées des implémentations de services EPROM/SEPS.

Ce sont des utilitaires internes, HORS de l'API publique.
Ne pas les importer depuis l'extérieur de pyetnic.services.

Contenu :
- to_soap_dict : sérialisation qui retire les None des charges utiles SOAP (D2)
- merge_given : fusionne les changements donnés dans une fiche lue (#47)
- organisation_request_id : construit le dict OrganisationReqIdCT (D5)
- response_organisation_id : l'OrganisationResIdCT que rend une réponse (#51)
- _as_list : normalise les collections de zeep, dict seul ou liste (Q8)
"""

from __future__ import annotations

from dataclasses import asdict, fields, is_dataclass, replace
from typing import Any, TypeVar

from .models import OrganisationId


def _strip_none_recursive(d: dict) -> dict:
    """Retire récursivement les clés de valeur None d'un dict imbriqué.

    Traite aussi les listes de dicts (courantes dans les charges utiles SOAP :
    listes de population, listes d'activités, etc.).

    Rend un nouveau dict : l'entrée n'est pas modifiée.
    """
    result = {}
    for key, value in d.items():
        if value is None:
            continue
        if isinstance(value, dict):
            stripped = _strip_none_recursive(value)
            if stripped:
                result[key] = stripped
        elif isinstance(value, list):
            result[key] = [
                _strip_none_recursive(item) if isinstance(item, dict) else item
                for item in value
                if item is not None
            ]
        else:
            result[key] = value
    return result


def to_soap_dict(obj: Any, *, exclude_none: bool = True) -> dict:
    """Convertit une instance de dataclass en dict adapté aux appels SOAP de zeep.

    Remplace l'usage direct de ``dataclasses.asdict()`` dans les méthodes de
    service. La différence : avec ``exclude_none=True`` (par défaut), les champs à
    ``None`` sont retirés récursivement du résultat. zeep n'injecte ainsi pas
    d'élément XML vide pour un champ facultatif absent, ce qui pourrait faire
    refuser la requête par ETNIC ou lui faire lire une « balise vide » comme
    « effacer cette valeur ».

    Args:
        obj: L'instance de dataclass à sérialiser.
        exclude_none: Si True (par défaut), retire récursivement les clés de
            valeur None. False donne le même comportement que
            ``dataclasses.asdict()``.

    Returns:
        Un dict simple, à passer en ``**kwargs`` aux appels de service zeep.

    Examples:
        # Avant (défaut D2 : les champs None partent en XML vide) :
        request_data['populationListe'] = asdict(population_liste)

        # Après :
        request_data['populationListe'] = to_soap_dict(population_liste)
    """
    if not is_dataclass(obj) or isinstance(obj, type):
        raise TypeError(
            f"to_soap_dict attend une instance de dataclass, reçu {type(obj).__name__}"
        )

    d = asdict(obj)
    if exclude_none:
        return _strip_none_recursive(d)
    return d


_D = TypeVar("_D")


def merge_given(base: _D, changes: Any) -> _D:
    """``base`` avec chaque champ de ``changes`` qui n'est pas ``None``.

    La séquence lire-fusionner-écrire des modificateurs SEPS : un champ laissé à
    ``None`` dans ``changes`` garde la valeur lue. Un objet imbriqué fourni
    remplace en entier celui qui a été lu.
    """
    given = {f.name: getattr(changes, f.name) for f in fields(changes) if getattr(changes, f.name) is not None}
    return replace(base, **given)


def organisation_request_id(org_id: OrganisationId) -> dict:
    """Construit le dict d'identifiant de requête des opérations Lire/Modifier/Supprimer.

    Ces opérations du WSDL emploient le type de contrat ``OrganisationReqIdCT``,
    qui contient exactement 4 champs. Point essentiel : ``implId`` n'en fait PAS
    partie. Il existe dans le type de réponse mais ne doit PAS être envoyé dans
    une requête (sauf pour CreerOrganisation, qui emploie un autre type de
    contrat, avec implId).

    Cette fonction remplace la méthode statique ``_organisation_id_dict``, qui
    était copiée-collée dans 4 modules de service (D5).

    Args:
        org_id: Une instance d'OrganisationId. Le champ ``implId``, s'il est
            présent, est exclu à dessein du résultat.

    Returns:
        Un dict avec exactement {anneeScolaire, etabId, numAdmFormation,
        numOrganisation}, à passer dans l'argument nommé ``id=`` des appels SOAP.
    """
    return {
        'anneeScolaire': org_id.anneeScolaire,
        'etabId': org_id.etabId,
        'numAdmFormation': org_id.numAdmFormation,
        'numOrganisation': org_id.numOrganisation,
    }


def response_organisation_id(id_data: Any, fallback: OrganisationId) -> OrganisationId:
    """L'identifiant que rend une réponse (``OrganisationResIdCT``), sinon ``fallback``.

    Les réponses des services Organisation et documents portent l'identifiant
    complet, ``implId`` compris (observé sur TQ et en production le 2026-11-25,
    pour toutes les lectures des services Organisation et Document 1, 1D, 2 et 3),
    alors qu'une requête n'envoie jamais ``implId`` (``organisation_request_id``).
    Une partie absente de la réponse, ou un ``id`` manquant, se prend dans
    ``fallback``, l'identifiant de l'appelant.
    """
    if not isinstance(id_data, dict):
        return fallback

    def pick(name: str) -> Any:
        value = id_data.get(name)
        return getattr(fallback, name) if value is None else value

    return OrganisationId(
        anneeScolaire=pick("anneeScolaire"),
        etabId=pick("etabId"),
        numAdmFormation=pick("numAdmFormation"),
        numOrganisation=pick("numOrganisation"),
        implId=pick("implId"),
    )


def _as_list(value: Any) -> list:
    """Ramène une collection rendue par zeep à une liste, toujours.

    zeep désérialise un élément XML non borné (``maxOccurs="unbounded"``) en liste
    quand il y a plusieurs résultats, mais en dict seul quand il y en a exactement
    un. Parcourir un tel résultat avec ``for item in value`` parcourt alors les
    *clés* du dict au lieu de son unique élément. Cette aide ramène les deux cas
    (et le cas vide) à une liste (Q8).

    Args:
        value: La valeur brute de la sortie sérialisée de zeep. Peut être :
            - None → rend []
            - un dict (élément complexe unique) → rend [dict]
            - un str/bytes (élément unique de type simple) → rend [str]
            - une liste → rendue telle quelle

    Returns:
        Une liste, toujours.

    Note:
        ``str``/``bytes`` sont traités comme un élément scalaire unique, jamais
        comme un itérable à parcourir. zeep rend un ``str`` nu (pas une liste à un
        élément) quand un élément répété *de type simple* n'apparaît qu'une fois,
        par exemple un seul ``autrePrenom``. Sans cette garde, ``list("Karim")``
        éclaterait en ``['K', 'a', 'r', 'i', 'm']``.

    Examples:
        # Plusieurs résultats → déjà une liste, rendue telle quelle
        _as_list([{'name': 'A'}, {'name': 'B'}])  # → [{'name': 'A'}, {'name': 'B'}]

        # Un seul résultat complexe → zeep a rendu un dict, mis dans une liste
        _as_list({'name': 'A'})  # → [{'name': 'A'}]

        # Un seul résultat de type simple → zeep a rendu un str nu, mis dans une
        # liste (pas découpé)
        _as_list('Karim')  # → ['Karim']

        # Aucun résultat → liste vide
        _as_list(None)  # → []
    """
    if value is None:
        return []
    if isinstance(value, (dict, str, bytes)):
        return [value]
    return list(value)
