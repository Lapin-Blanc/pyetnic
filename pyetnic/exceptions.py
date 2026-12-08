"""Hiérarchie des exceptions de pyetnic.

Ce module définit les exceptions typées que lèvent les services EPROM quand le
serveur refuse un appel : toujours, depuis 1.0 (voir :mod:`pyetnic.error_mode`).

La hiérarchie est pensée pour que :

- ``except EtnicError`` attrape tout ce que pyetnic peut lever ;
- ``except EtnicBusinessError`` n'attrape que les refus du serveur
  (``success=False``) et laisse passer les erreurs de transport ;
- ``EtnicResponseError`` soit une réponse qui enfreint son propre contrat (une
  valeur que zeep ne sait pas convertir dans son type déclaré).

Les exceptions SEPS (``SepsEtnicError`` et ses sous-classes) vivent dans
``pyetnic.services.seps_errors`` et s'insèrent dans cette hiérarchie :
``SepsEtnicError`` dérive de ``EtnicBusinessError``, et les erreurs SEPS de
validation et de ressource introuvable dérivent aussi de ``EtnicValidationError``
et de ``EtnicNotFoundError``.
"""

from typing import Any, List, NoReturn, Optional, Tuple, Type


class EtnicError(Exception):
    """Classe de base de toutes les exceptions de pyetnic.

    À attraper pour traiter n'importe quelle erreur de pyetnic.
    """


class EtnicTransportError(EtnicError):
    """Erreur au niveau du réseau ou du protocole SOAP.

    Levée quand la requête SOAP elle-même échoue : connexion refusée, délai
    dépassé, enveloppe SOAP invalide, WSDL mal formé, etc. Elle n'est PAS levée
    quand le serveur traite la requête et rend ``success=False`` : ce cas est
    celui de :class:`EtnicBusinessError`.

    Attributes:
        message: Description lisible de l'erreur.
        soap_fault: L'exception zeep ou requests d'origine, s'il y en a une.
        request_id: L'identifiant de requête généré par pyetnic pour cet appel
            (utile pour signaler un problème au support d'ETNIC).
    """

    def __init__(
        self,
        message: str,
        soap_fault: Optional[Exception] = None,
        request_id: Optional[str] = None,
    ):
        self.message = message
        self.soap_fault = soap_fault
        self.request_id = request_id
        super().__init__(message)


class EtnicResponseError(EtnicError):
    """Une valeur de la réponse ne respecte pas son type dans le contrat.

    zeep ne sait pas la convertir (un décimal dans un ``xs:int``, une date qui
    n'en est pas une...) : il journalise l'échec et passerait ``None`` au modèle,
    comme si l'élément était absent, et une séquence lire-fusionner-écrire
    effacerait alors la valeur enregistrée. pyetnic lève une exception à la place
    (#52). Le serveur a bien répondu : ce n'est ni une erreur de transport ni un
    refus.

    La détection lit le journal d'erreurs de zeep : un logger de zeep désactivé ou
    réglé au-dessus de ``ERROR`` la coupe (pyetnic journalise alors un
    avertissement).

    Attributes:
        message: Description lisible de l'erreur.
        values: ``(élément, texte brut)`` de chaque valeur en échec, dans l'ordre
            où zeep les a rencontrées ; un attribut est nommé ``@name``.
        response: La réponse entière sous forme de dict, chaque valeur en échec
            à ``None``.
        request_id: L'identifiant de requête généré par pyetnic pour cet appel.
    """

    def __init__(
        self,
        message: str,
        values: Optional[List[Tuple[Optional[str], Optional[str]]]] = None,
        response: Optional[dict] = None,
        request_id: Optional[str] = None,
    ):
        self.message = message
        self.values = values or []
        self.response = response
        self.request_id = request_id
        super().__init__(message)


class EtnicBusinessError(EtnicError):
    """Refus par le serveur d'une requête valide.

    Levée quand ETNIC traite la requête mais rend ``success=False``. Exemples :
    une étape du workflow brûlée (Doc1 pas encore approuvé), des valeurs d'entrée
    invalides, une règle métier enfreinte, un document inaccessible.

    Attributes:
        code: Code d'erreur ETNIC (par exemple ``"20102"``, ``"00009"``). Peut
            valoir ``None`` si la réponse ne portait pas d'erreur structurée.
        description: Description lisible de l'erreur, fournie par ETNIC.
        request_id: L'identifiant de requête généré par pyetnic pour cet appel.
    """

    def __init__(
        self,
        message: str,
        code: Optional[str] = None,
        description: Optional[str] = None,
        request_id: Optional[str] = None,
    ):
        self.code = code
        self.description = description
        self.request_id = request_id
        super().__init__(message)


class EtnicDocumentNotAccessibleError(EtnicBusinessError):
    """Un document n'est pas encore accessible dans le workflow.

    Levée quand on accède à un document avant l'approbation des documents qu'il
    suppose : 20101 pour les Documents 1 et 1D avant l'approbation du « Doc A »
    (l'organisation elle-même), 20103 pour le Document 2 avant la validation de la
    population du Doc 1, 20102 pour le Document 3 avant l'approbation du Doc A et
    du Doc 2. Aussi 20112 (1546 dans le manuel), un droit d'inscription du
    Document 1D écrit avant l'approbation de sa population, et 30003 / 30006
    (statut du document, étape PO non active).

    C'est un état NORMAL du workflow, pas une erreur grave : le code appelant
    peut légitimement attraper cette exception pour lire « pas encore prêt ».
    """


class EtnicNotFoundError(EtnicBusinessError):
    """La ressource demandée n'existe pas.

    Levée quand ETNIC signale qu'aucun enregistrement ne répond à la requête. Le
    code d'erreur ETNIC 00009 y mène en général.
    """


class EtnicValidationError(EtnicBusinessError):
    """La requête a été refusée comme mal formée ou invalide.

    Levée quand ETNIC refuse la requête pour une raison de validation des
    entrées : champ obligatoire manquant, format invalide, valeur hors bornes,
    etc. Couvre l'essentiel du catalogue ETNIC (la plupart des codes
    ``20xxx``/``30xxx``, la plage ``4004``-``4012`` de cohérence de la
    population, etc.).
    """


class EtnicAlreadyApprovedError(EtnicBusinessError):
    """Le document est déjà approuvé : l'opération est refusée.

    1530 : approuvé par l'administration, plus rien ne peut s'écrire.
    1545 (Documents 1 et 1D) : approuvé par l'établissement, la population est
    figée et une seconde approbation est refusée. Le Document 2 emploie 1545 pour
    autre chose (voir ``_SERVICE_CODE_TO_CLASS``).
    """


class EtnicConcurrencyError(EtnicBusinessError):
    """L'enregistrement a été modifié par un autre utilisateur depuis sa lecture.

    Conflit de concurrence optimiste (code 00011), et approbation des Documents 1
    et 1D envoyée avec des valeurs qui diffèrent de celles enregistrées (code
    20104) : relire, puis réessayer.
    """


# ---------------------------------------------------------------------------
# Aides employées par les services EPROM pour signaler leurs erreurs
# ---------------------------------------------------------------------------


# Codes d'erreur ETNIC isolés → classe d'exception. Les clés en chaîne gardent les
# zéros de tête qu'emploie ETNIC (par exemple "00009", "00011"). Source :
# specs/00_REGISTRE.md §4 « Codes d'erreur communs ». Les codes 00025 (sécurité) et
# 00999 (SQL interne) restent à dessein sur la classe de base : le client ne peut
# pas les corriger.
_CODE_TO_CLASS: dict[str, Type[EtnicBusinessError]] = {
    "00009": EtnicNotFoundError,
    # Workflow, document inaccessible : Doc A non approuvé (Documents 1 et 1D),
    # population du Doc 1 non validée (Document 2), Doc A et Doc 2 non approuvés
    # (Document 3)
    "20101": EtnicDocumentNotAccessibleError,
    "20103": EtnicDocumentNotAccessibleError,
    "20102": EtnicDocumentNotAccessibleError,
    "30003": EtnicDocumentNotAccessibleError,
    "30006": EtnicDocumentNotAccessibleError,
    # Pas encore approuvé : droits d'inscription du Doc 1D écrits avant l'approbation
    # de la population (20112 dans les échanges, testé sur TQ le 2026-11-24 ; 1546
    # dans le manuel)
    "20112": EtnicDocumentNotAccessibleError,
    "1546": EtnicDocumentNotAccessibleError,
    # Déjà approuvé (par l'établissement pour 1545, par l'administration pour 1530).
    # 1545 veut dire autre chose pour le Document 2 : voir _SERVICE_CODE_TO_CLASS.
    "1530": EtnicAlreadyApprovedError,
    "1545": EtnicAlreadyApprovedError,
    # Conflit de concurrence optimiste ; 20104 : les valeurs envoyées à une
    # approbation (Documents 1 et 1D) diffèrent de celles enregistrées, relire et
    # réessayer
    "00011": EtnicConcurrencyError,
    "20104": EtnicConcurrencyError,
    # Validation des entrées - Organisation (30xxx)
    "30001": EtnicValidationError,
    "30002": EtnicValidationError,
    "30004": EtnicValidationError,
    "30005": EtnicValidationError,
    "30007": EtnicValidationError,
    "30008": EtnicValidationError,
    "30009": EtnicValidationError,
    "30010": EtnicValidationError,  # BESAeSI avant 2026-2027 (Organisation v8)
    # Validation des entrées - Organisation (20xxx)
    "20005": EtnicValidationError,
    "20006": EtnicValidationError,
    "20007": EtnicValidationError,
    "20010": EtnicValidationError,
    "20011": EtnicValidationError,
    "20012": EtnicValidationError,
    "20013": EtnicValidationError,
    "20016": EtnicValidationError,
    "20019": EtnicValidationError,
    "20023": EtnicValidationError,
    "20024": EtnicValidationError,
    "20025": EtnicValidationError,
    "20026": EtnicValidationError,
    "20027": EtnicValidationError,
    "20028": EtnicValidationError,
    "20029": EtnicValidationError,
    "20030": EtnicValidationError,
    "20031": EtnicValidationError,
    "20034": EtnicValidationError,
    "20037": EtnicValidationError,
    "20038": EtnicValidationError,
    "20042": EtnicValidationError,  # switch BESAeSI (Organisation v8)
    # Document 2 : un type d'intervention sans le sous-type qu'il impose (J -> OA,
    # G -> AI ; manuel Périodes rév. 1.4)
    "20041": EtnicValidationError,
    # Validation des entrées - Document 3 : périodes au-delà des plafonds (1538,
    # 1574-1576), matricule, code de disponibilité ou statut inconnu (20108-20110)
    "1538": EtnicValidationError,
    "1574": EtnicValidationError,
    "1575": EtnicValidationError,
    "1576": EtnicValidationError,
    "20108": EtnicValidationError,
    "20109": EtnicValidationError,
    "20110": EtnicValidationError,
    # Validation des entrées - Documents 1 et 2
    "1113": EtnicValidationError,
    "1114": EtnicValidationError,
    "2106": EtnicValidationError,
    "2118": EtnicValidationError,
}

# (low, high, class) : plages bornes comprises, comparées à int(code) quand le code
# n'est pas dans _CODE_TO_CLASS. Un même numéro peut changer de sens d'un service à
# l'autre, mais tous les codes de ces plages mènent à la même classe : inutile de
# distinguer le service. Source : specs/00_REGISTRE.md §4.
_CODE_RANGES: list[Tuple[int, int, Type[EtnicBusinessError]]] = [
    (4004, 4012, EtnicValidationError),   # cohérence de la population (Doc 1)
    (1527, 1528, EtnicValidationError),   # regroupement invalide (Doc 2)
    (1598, 1604, EtnicValidationError),   # type/sous-type d'intervention extérieure (Doc 2)
    (20015, 20036, EtnicValidationError),  # erreurs d'intervention extérieure (Doc 2)
    (30016, 30017, EtnicValidationError),  # contraintes métier (Doc 2)
]


# Codes dont le sens, et donc la classe, dépend du service, indexés par le nom dans
# ``Config.SERVICES``. Ils l'emportent sur _CODE_TO_CLASS pour ce service seulement.
# Source : les tables d'erreurs des specs 03 à 06.
_SERVICE_CODE_TO_CLASS: dict[str, dict[str, Type[EtnicBusinessError]]] = {
    # Document 2 : « Vous ne pouvez pas créer une 5ième intervention extérieure ».
    "DOCUMENT2": {"1545": EtnicValidationError},
}


def map_etnic_error_code_to_class(
    code: Optional[str], service: Optional[str] = None
) -> Type[EtnicBusinessError]:
    """Associe un code d'erreur ETNIC connu à sa classe d'exception spécialisée.

    Certains codes changent de sens d'un service à l'autre (``1545`` veut dire
    « déjà approuvé » pour les Documents 1 et 1D, « cinquième intervention
    extérieure » pour le Document 2) : passer en ``service`` le nom dans
    ``Config.SERVICES`` du service qui a répondu donne la classe qui correspond à
    son sens.

    Rend :class:`EtnicBusinessError` pour un code inconnu ou que le client ne peut
    pas corriger.
    """
    if code is None:
        return EtnicBusinessError
    if service is not None and code in _SERVICE_CODE_TO_CLASS.get(service, {}):
        return _SERVICE_CODE_TO_CLASS[service][code]
    if code in _CODE_TO_CLASS:
        return _CODE_TO_CLASS[code]
    try:
        n = int(code)
    except (TypeError, ValueError):
        return EtnicBusinessError
    for low, high, cls in _CODE_RANGES:
        if low <= n <= high:
            return cls
    return EtnicBusinessError


def extract_error_info(result: Any) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Extrait (code, description, request_id) d'un dict de réponse SOAP.

    Tolère une forme incomplète ou partielle : un champ introuvable est rendu à
    ``None``.
    """
    code: Optional[str] = None
    description: Optional[str] = None
    request_id: Optional[str] = None

    if not isinstance(result, dict):
        return code, description, request_id

    header = result.get("header")
    if isinstance(header, dict):
        rid = header.get("requestId")
        if rid is not None:
            request_id = str(rid)

    body = result.get("body")
    if not isinstance(body, dict):
        return code, description, request_id

    # Les services Common_v2 (Organisation v8) portent aussi requestId en attribut
    # XML de la racine de la réponse, qui devient une clé de premier niveau de
    # ``body`` après la sérialisation par zeep. Organisation v8 le renvoie aussi
    # dans l'en-tête SOAP, avec la même valeur (TQ, 2026-11-24) : l'en-tête
    # l'emporte, l'attribut sert de repli.
    if request_id is None:
        rid = body.get("requestId")
        if rid is not None:
            request_id = str(rid)

    messages = body.get("messages") or {}
    if not isinstance(messages, dict):
        return code, description, request_id

    errors = messages.get("error")
    if not errors:
        return code, description, request_id

    err = errors[0] if isinstance(errors, list) else errors
    if isinstance(err, dict):
        if err.get("code") is not None:
            code = str(err.get("code"))
        description = err.get("description")

    return code, description, request_id


def signal_business_error(
    result: Any = None,
    *,
    message: Optional[str] = None,
    code: Optional[str] = None,
    description: Optional[str] = None,
    request_id: Optional[str] = None,
    error_class: Optional[Type[EtnicBusinessError]] = None,
    service: Optional[str] = None,
) -> NoReturn:
    """Lève une erreur métier typée.

    Les méthodes de service l'appellent quand elles détectent un échec côté
    serveur (``success=False``, ``response`` vide, etc.). Elle lève la sous-classe
    de :class:`EtnicBusinessError` choisie par :func:`map_etnic_error_code_to_class`
    (sauf si ``error_class`` est donnée explicitement) ; le mode permissif, où elle
    rendait ``None``, a disparu depuis 1.0.

    Args:
        result: Le dict brut de la réponse SOAP. S'il est fourni, les champs
            d'erreur (code, description, request_id) absents des arguments nommés
            en sont extraits par :func:`extract_error_info`.
        message: Message d'erreur lisible. Construit à partir du code et de la
            description s'il est omis.
        code: Code d'erreur ETNIC, s'il est déjà connu.
        description: Description de l'erreur ETNIC, si elle est déjà connue.
        request_id: Identifiant de requête, pour la traçabilité.
        error_class: Classe d'exception précise à lever. Par défaut, la classe
            que rend :func:`map_etnic_error_code_to_class`.
        service: Nom dans ``Config.SERVICES`` du service qui a répondu, pour les
            codes dont le sens dépend du service.
    """
    if result is not None and (code is None or description is None or request_id is None):
        ex_code, ex_desc, ex_rid = extract_error_info(result)
        code = code if code is not None else ex_code
        description = description if description is not None else ex_desc
        request_id = request_id if request_id is not None else ex_rid

    cls = error_class or map_etnic_error_code_to_class(code, service)
    if message is None:
        if code is not None:
            # Montrer le vrai code ETNIC et sa description plutôt qu'un texte
            # générique : l'appelant peut agir d'après str(exc).
            message = f"Erreur ETNIC {code} : {description}"
        else:
            message = "Erreur métier ETNIC (réponse vide ou success=False)"

    raise cls(message, code=code, description=description, request_id=request_id)
