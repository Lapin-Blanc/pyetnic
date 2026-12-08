"""
Module de base pour les clients SOAP.

Ce module fournit les classes et fonctions nécessaires pour créer et gérer
les connexions aux services SOAP d'ETNIC.
"""

import hashlib
import hmac
import os
import secrets
import ssl
import threading
import uuid
import logging
import urllib3
from contextvars import ContextVar
from enum import Enum
from importlib.resources import files, as_file
from typing import Any, List, Optional, Tuple

from lxml import etree

from zeep import Client, Settings
from zeep.helpers import serialize_object
from zeep.wsse.username import UsernameToken
from zeep.transports import Transport
from zeep.exceptions import Fault, TransportError
from zeep.exceptions import ValidationError as ZeepValidationError
from requests import PreparedRequest, Session
from requests import adapters as requests_adapters
from requests.adapters import DEFAULT_POOLSIZE, HTTPAdapter
from requests.exceptions import RequestException
from requests.utils import extract_zipped_paths
from urllib3.util.ssl_ import create_urllib3_context

from .config import Config
from .exceptions import EtnicResponseError, EtnicTransportError, EtnicValidationError

# Support optionnel de la signature X509 (nécessite xmlsec + cryptography)
try:
    from zeep.wsse.signature import MemorySignature as _MemorySignature

    class _EtnicBinarySignature(_MemorySignature):
        """Signature X509 des services SEPS d'ETNIC.

        Signe les requêtes sortantes avec le certificat PFX. Ne vérifie pas, à
        dessein, la signature des réponses reçues.
        """

        def verify(self, envelope):
            """Saute la vérification de la signature des réponses.

            Les serveurs SEPS d'ETNIC signent leurs réponses avec un certificat
            absent de la chaîne de CA standard, dont la vérification échoue avec
            le vérificateur par défaut de zeep, basé sur xmlsec. Comme l'échange
            passe par TLS (l'identité du serveur est déjà vérifiée par la couche
            de transport), sauter le contrôle de la signature WS-Security des
            réponses est un compromis acceptable.

            Si ETNIC change un jour la signature de ses réponses, cette méthode
            sera à revoir. Pour l'instant, elle rend l'enveloppe telle quelle, ce
            qui fait accepter la réponse par zeep sans modification.
            """
            return envelope

    _x509_available = True
except ImportError:
    _x509_available = False
    _EtnicBinarySignature = None

# Configuration du logging
logger = logging.getLogger(__name__)

# zeep avale une valeur qu'il ne sait pas convertir dans son type simple : il
# journalise « Error during xml -> python translation » avec l'exception et rend
# None. Ce sont les deux loggers qui le font (zeep 4.3).
_ZEEP_CONVERSION_LOGGERS = ("zeep.xsd.types.simple", "zeep.xsd.elements.attribute")

# Les échecs de conversion de la réponse en cours d'analyse, None hors d'un appel.
_conversion_failures: ContextVar[Optional[List[Tuple[Optional[str], Optional[str]]]]] = ContextVar(
    "pyetnic_conversion_failures", default=None
)


def _failed_value(record: logging.LogRecord) -> Tuple[Optional[str], Optional[str]]:
    """``(élément, texte brut)`` de la valeur visée par un enregistrement de conversion de zeep.

    Le message de zeep ne nomme ni l'un ni l'autre : ils se lisent dans le cadre de
    pile qui a intercepté l'erreur (``parse_xmlelement(xmlelement)`` pour un
    élément, ``Attribute.parse(value)`` pour un attribut). Une partie inconnue
    reste ``None``.
    """
    tb = record.exc_info[2] if record.exc_info else None
    if tb is None:
        return None, None
    frame_locals = tb.tb_frame.f_locals
    element = frame_locals.get("xmlelement")
    if isinstance(element, etree._Element):
        return etree.QName(element).localname, element.text
    name = getattr(frame_locals.get("self"), "name", None)
    value = frame_locals.get("value")
    return (f"@{name}" if name else None), (value if isinstance(value, str) else None)


class _ConversionFailureFilter(logging.Filter):
    """Recueille les échecs de conversion de zeep pendant que pyetnic analyse une réponse.

    Ne retire jamais un enregistrement : le journal de zeep reste tel quel.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        failures = _conversion_failures.get()
        if failures is not None and record.exc_info:
            failures.append(_failed_value(record))
        return True


_CONVERSION_FILTER = _ConversionFailureFilter()
for _logger_name in _ZEEP_CONVERSION_LOGGERS:
    logging.getLogger(_logger_name).addFilter(_CONVERSION_FILTER)
del _logger_name


def _conversion_detection_enabled() -> bool:
    """Indique si zeep journalisera, donc signalera, un échec de conversion."""
    return all(logging.getLogger(name).isEnabledFor(logging.ERROR) for name in _ZEEP_CONVERSION_LOGGERS)


def get_wsdl_path(package, resource):
    """Obtient le chemin absolu d'un fichier WSDL depuis les ressources du package.

    resource peut contenir des sous-dossiers (ex. 'ServiceFolder/service.wsdl').
    """
    ref = files(package)
    for part in resource.replace('\\', '/').split('/'):
        ref = ref / part
    with as_file(ref) as wsdl_path:
        return str(wsdl_path)

def _wire_value(value: Any) -> Any:
    """``value`` où chaque membre d'Enum est remplacé par sa valeur, à toute profondeur.

    zeep écrit une valeur simple avec ``str()``, et ``str()`` d'un membre
    ``(str, Enum)`` donne ``"Sexe.FEMININ"``, pas ``"F"`` : sans cette conversion,
    un membre de nomenclature donné à la place de son code partirait dans la
    requête sous son nom.
    """
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {k: _wire_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_wire_value(v) for v in value]
    return value


def generate_request_id():
    """Génère un identifiant unique pour les requêtes SOAP."""
    return str(uuid.uuid4())


def _build_x509_wsse():
    """Le plugin WS-Security de zeep qui signe les requêtes SEPS avec le PFX configuré.

    La clé et le certificat s'extraient en mémoire (rien n'est écrit sur disque).
    La signature est celle du message (WS-Security), pas un certificat client TLS :
    la session d'un client SEPS n'a pas de ``cert``, et ses connexions vérifient le
    serveur comme les autres. Le plugin vit dans le client, mis en cache par
    ``SoapClientManager``.
    """
    if not _x509_available:
        raise EtnicTransportError(
            "Le support X509 nécessite xmlsec et cryptography. "
            "Installer avec : pip install xmlsec cryptography"
        )

    from cryptography.hazmat.primitives.serialization import (
        pkcs12, Encoding, PrivateFormat, NoEncryption,
    )

    pfx_path = Config.SEPS_PFX_PATH
    if not pfx_path:
        raise EtnicTransportError("SEPS_PFX_PATH non configuré dans .env")

    pfx_path = os.path.abspath(pfx_path)
    if not os.path.exists(pfx_path):
        raise EtnicTransportError(f"Certificat PFX introuvable : {pfx_path}")

    pfx_password = Config.SEPS_PFX_PASSWORD
    password_bytes = pfx_password.encode() if pfx_password else None

    with open(pfx_path, "rb") as f:
        pfx_data = f.read()

    private_key, certificate, _ = pkcs12.load_key_and_certificates(pfx_data, password_bytes)
    cert_pem = certificate.public_bytes(Encoding.PEM)
    key_pem = private_key.private_bytes(Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption())

    logger.debug("Certificat X509 chargé depuis %s", pfx_path)
    return _EtnicBinarySignature(key_pem, cert_pem)


def _new_tls_context() -> ssl.SSLContext:
    """Un SSLContext pareil à celui qu'urllib3 construit pour chaque connexion vérifiée par requests.

    Les réglages par défaut d'urllib3 (certificat et nom d'hôte exigés), avec le jeu
    de CA par défaut de requests (celui de certifi) chargé : ce qu'urllib3 fait à
    chaque nouvelle connexion quand requests vérifie avec ce jeu, fait une seule fois.
    """
    bundle = extract_zipped_paths(requests_adapters.DEFAULT_CA_BUNDLE_PATH)
    context = create_urllib3_context(cert_reqs=ssl.CERT_REQUIRED)
    if os.path.isdir(bundle):
        context.load_verify_locations(capath=bundle)
    else:
        context.load_verify_locations(cafile=bundle)
    return context


class _SharedTLSContextAdapter(HTTPAdapter):
    """Un adaptateur HTTPS dont les connexions partagent un seul SSLContext, son jeu de CA chargé une fois.

    requests (de 2.32 à 2.34 au moins) laisse urllib3 construire un SSLContext pour
    chaque nouvelle connexion et y charger le jeu de CA de requests : environ 0,3 s
    de CPU par connexion avec OpenSSL 3.0. Quand requests vérifie avec ce jeu par
    défaut (``verify`` vrai, pas de certificat client), cet adaptateur passe le
    contexte partagé à urllib3 par le point d'extension que requests documente à cet
    effet (``build_connection_pool_key_attributes``), et tient le jeu de CA hors du
    pool, puisqu'urllib3 le rechargerait dans le contexte partagé à chaque
    connexion. Tout autre réglage TLS (un jeu de CA tiré de ``REQUESTS_CA_BUNDLE``,
    ``verify=False``, un certificat client) suit le chemin propre à requests, inchangé.
    """

    def __init__(self, ssl_context: ssl.SSLContext, pool_maxsize: int = DEFAULT_POOLSIZE) -> None:
        self._ssl_context = ssl_context
        super().__init__(pool_maxsize=pool_maxsize)

    def _uses_shared_context(self, verify: Any, cert: Any) -> bool:
        return verify is True and cert is None

    def build_connection_pool_key_attributes(
        self, request: PreparedRequest, verify: Any, cert: Any = None
    ) -> Tuple[dict, dict]:
        host_params, pool_kwargs = super().build_connection_pool_key_attributes(request, verify, cert)
        if self._uses_shared_context(verify, cert) and host_params.get("scheme") == "https":
            pool_kwargs["ssl_context"] = self._ssl_context
        return host_params, pool_kwargs

    def cert_verify(self, conn: Any, url: str, verify: Any, cert: Any) -> None:
        if self._uses_shared_context(verify, cert) and (
            getattr(conn, "conn_kw", {}).get("ssl_context") is self._ssl_context
        ):
            # Ce que requests règle, sans le jeu de CA : le contexte partagé le porte.
            conn.cert_reqs = "CERT_REQUIRED"
            conn.ca_certs = None
            conn.ca_cert_dir = None
            return
        super().cert_verify(conn, url, verify, cert)


# Clé de l'empreinte des secrets dans la clé du cache, tirée au hasard pour chaque
# processus : une empreinte qui fuirait (journal, vidage mémoire) ne se compare à
# aucun dictionnaire de mots de passe hors de ce processus.
_FINGERPRINT_KEY = secrets.token_bytes(32)


def _secrets_fingerprint() -> bytes:
    """Empreinte HMAC-SHA256 des secrets avec lesquels les clients se construisent.

    Le mot de passe EPROM (``Config.PASSWORD``) et celui du certificat SEPS
    (``Config.SEPS_PFX_PASSWORD``) : un secret changé change la clé du cache, et le
    client suivant se construit avec la nouvelle valeur. Le secret lui-même ne figure
    pas dans la structure du cache.
    """
    material = repr((Config.PASSWORD, Config.SEPS_PFX_PASSWORD)).encode()
    return hmac.new(_FINGERPRINT_KEY, material, hashlib.sha256).digest()


def _pool_maxsize() -> int:
    """``Config.POOL_MAXSIZE``, ou la valeur par défaut de requests (10) s'il est absent ou illisible."""
    size = Config.POOL_MAXSIZE
    if size is None:
        return DEFAULT_POOLSIZE
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError(f"Config.POOL_MAXSIZE doit être un entier positif, reçu {size!r}")
    return size


class SoapClientManager:
    """Construit, met en cache et appelle le client zeep d'un service ETNIC.

    Un client zeep par clé de cache (:meth:`_cache_key` : service, environnement,
    identifiants, taille du pool), partagé par toutes les instances et tous les
    threads : :meth:`call_service` peut tourner dans plusieurs threads à la fois,
    chaque appel gardant son identifiant de requête, sa réponse et ses échecs de
    conversion (voir « Appels concurrents » dans ``docs/ARCHITECTURE.md``). Des
    premiers appels concurrents d'un service ne construisent son client qu'une fois.
    Chaque client a sa propre session HTTP et son pool de connexions
    (``Config.POOL_MAXSIZE`` connexions gardées) ; les connexions HTTPS de tous les
    clients partagent un seul SSLContext.
    """

    # NOTE : le cache peut accumuler des entrées si l'environnement ou les identifiants
    # changent souvent dans un processus de longue durée (un client par valeur).
    # Acceptable pour un usage courant ; reset_cache() (pyetnic.reset_clients()) les
    # retire toutes.
    _client_cache: dict = {}

    # Tenu pendant la construction d'un client et pendant le vidage par reset_cache() :
    # des premiers appels concurrents d'un service construisent un seul client, et une
    # construction en cours ne survit pas à un reset_cache() appelé après son début.
    # Un seul verrou pour tous les services : une construction est limitée par le CPU
    # (analyse du WSDL), et sous le GIL, construire deux services côte à côte ne
    # serait pas plus rapide.
    _cache_lock = threading.Lock()

    # Le SSLContext de toute connexion HTTPS vérifiée avec le jeu de CA par défaut de
    # requests, construit avec le premier client (sous _cache_lock) et gardé pour toute
    # la durée du processus : il porte le jeu de CA et ne dépend d'aucun attribut de
    # Config, reset_cache() le laisse donc en place.
    _tls_context: Optional[ssl.SSLContext] = None

    # Drapeau commun à tout le processus : les filtres d'avertissement d'urllib3 sont
    # globaux, une isolation par thread (ContextVar) serait donc fausse ici. Remis à
    # zéro par reset_cache().
    _ssl_warnings_suppressed: bool = False
    _conversion_warning_logged: bool = False

    def __init__(self, service_name):
        """
        Initialise un gestionnaire de client SOAP pour un service spécifique.

        Args:
            service_name (str): Nom du service dans ``Config.SERVICES`` (LISTE_FORMATIONS, ORGANISATION, DOCUMENT1...)
        """
        self.service_name = service_name

    @property
    def service_config(self):
        """Résout à la demande la configuration du service depuis Config.SERVICES."""
        config = Config.SERVICES.get(self.service_name)
        if not config:
            raise ValueError(f"Configuration manquante pour le service: {self.service_name}")
        return config

    def _cache_key(self) -> tuple:
        """La clé du client de ce service dans le cache, tirée de l'état de ``Config``.

        Elle suit l'environnement, l'identifiant EPROM, le chemin du certificat SEPS, la
        taille du pool et une empreinte des deux mots de passe (:func:`_secrets_fingerprint`) :
        un de ces réglages changé en cours de route donne un nouveau client au prochain
        appel, sans appel à :meth:`reset_cache`. Les mots de passe eux-mêmes n'y figurent
        pas. Un certificat renouvelé au même chemin n'en change pas la clé :
        ``pyetnic.reset_clients()`` le prend en compte.
        """
        return (
            self.service_name,
            Config.ENV,
            Config.USERNAME,
            Config.SEPS_PFX_PATH,
            _secrets_fingerprint(),
            Config.POOL_MAXSIZE,
        )

    @classmethod
    def reset_cache(cls) -> None:
        """Vide le cache des clients SOAP et rétablit les drapeaux d'avertissement unique.

        Public sous le nom ``pyetnic.reset_clients()``. Utile pour les tests, pour un
        certificat SEPS renouvelé au même chemin, ou quand le code d'intégration doit
        forcer la réinitialisation de tous les clients (un mot de passe changé n'exige
        pas de remise à zéro : il fait partie de la clé du cache) : leurs sessions HTTP
        et leurs pools de connexions partent avec eux. Attend la fin d'un client en
        construction dans un autre thread, puis le retire avec les autres ; un appel
        qui tient déjà un client finit avec lui. Le contexte TLS partagé reste.
        """
        with SoapClientManager._cache_lock:
            cls._client_cache.clear()
            cls._ssl_warnings_suppressed = False
            cls._conversion_warning_logged = False

    def _initialize_client(self):
        """Le proxy de service zeep en cache pour la clé courante, construit au premier usage.

        Vérifier, verrouiller, vérifier encore : le verrou n'est pris que si le cache
        n'a pas le client, et un appel à un service dont le client existe n'attend
        jamais.
        """
        key = self._cache_key()
        service = self._client_cache.get(key)
        if service is not None:
            return service
        with SoapClientManager._cache_lock:
            service = self._client_cache.get(key)
            if service is None:
                service = self._build_client()
                self._client_cache[key] = service
        return service

    def _build_client(self):
        """Construit le proxy de service zeep de ce service (sous ``_cache_lock``)."""
        if not SoapClientManager._ssl_warnings_suppressed and not Config.get_verify_ssl():
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            logger.warning("Vérification SSL désactivée (mode développement). Ne pas utiliser en production.")
            SoapClientManager._ssl_warnings_suppressed = True

        pool_maxsize = _pool_maxsize()
        logger.debug("Création d'un nouveau client SOAP pour %s", self.service_name)
        if SoapClientManager._tls_context is None:
            SoapClientManager._tls_context = _new_tls_context()
        session = Session()
        session.mount("https://", _SharedTLSContextAdapter(SoapClientManager._tls_context, pool_maxsize))
        auth_type = self.service_config.auth_type

        if auth_type == "x509_pfx":
            session.verify = True  # ws.etnic.be est signé par GlobalSign (CA système)
            wsse = _build_x509_wsse()
        else:
            session.verify = Config.get_verify_ssl()
            wsse = UsernameToken(Config.USERNAME, Config.PASSWORD)

        transport = Transport(session=session)

        wsdl_path = get_wsdl_path('pyetnic.resources', self.service_config.wsdl_path)
        # Analyse non stricte : les réponses de production d'ETNIC peuvent porter des
        # éléments absents du WSDL/XSD embarqué (les services évoluent entre deux
        # rafraîchissements de `pyetnic/resources`), que le mode strict par défaut de
        # zeep refuse. Ces éléments inconnus sont tolérés : ils aboutissent dans
        # `_raw_elements`.
        settings = Settings(strict=False)
        client = Client(wsdl_path, wsse=wsse, transport=transport, settings=settings)
        return client.create_service(self.service_config.binding_name, self.service_config.endpoint)

    def call_service(self, method_name, **kwargs):
        """
        Appelle une méthode du service SOAP avec gestion des erreurs.
        
        Args:
            method_name (str): Nom de la méthode à appeler
            **kwargs: Arguments à passer à la méthode
            
        Returns:
            dict: Réponse du service, sérialisée en dictionnaire
            
        Raises:
            EtnicTransportError: Si l'appel au service échoue (transport, SOAP Fault).
            EtnicValidationError: Si la requête ne respecte pas le contrat
                embarqué (zeep la refuse avant tout envoi).
            EtnicResponseError: Si une valeur de la réponse ne respecte pas son
                type (zeep l'aurait rendue ``None``).
        """
        service = self._initialize_client()
        try:
            request_id = generate_request_id()
            method = getattr(service, method_name)
            wire_kwargs = {name: _wire_value(value) for name, value in kwargs.items()}
            failures: List[Tuple[Optional[str], Optional[str]]] = []
            token = _conversion_failures.set(failures)
            try:
                result = method(_soapheaders={"requestId": request_id}, **wire_kwargs)
            finally:
                _conversion_failures.reset(token)

            logger.debug(
                "Appel SOAP réussi : service=%s method=%s request_id=%s",
                self.service_name, method_name, request_id,
            )
            response = serialize_object(result, dict)

        except ZeepValidationError as e:
            # La requête ne respecte pas le contrat embarqué (un élément obligatoire
            # manquant, une liste [1..*] vide...) : zeep la refuse avant l'envoi.
            logger.error(
                "Requête SOAP refusée par le contrat : service=%s method=%s error=%s",
                self.service_name, method_name, str(e),
            )
            raise EtnicValidationError(
                f"{method_name} sur {self.service_name} ne respecte pas le contrat : {e}",
                description=str(e),
                request_id=request_id,
            ) from e
        except (Fault, TransportError, RequestException) as e:
            error_msg = f"Erreur lors de l'appel à {method_name} sur {self.service_name}: {str(e)}"
            logger.error(
                "Échec de l'appel SOAP : service=%s method=%s request_id=%s error=%s",
                self.service_name, method_name, request_id, str(e),
            )
            raise EtnicTransportError(error_msg, soap_fault=e, request_id=request_id)

        if failures:
            shown = ", ".join(f"{name or '?'}={text!r}" for name, text in failures)
            logger.error(
                "La réponse SOAP enfreint son contrat : service=%s method=%s request_id=%s values=%s",
                self.service_name, method_name, request_id, shown,
            )
            raise EtnicResponseError(
                f"{method_name} sur {self.service_name} : la réponse porte des valeurs qui ne "
                f"respectent pas leur type dans le contrat : {shown}",
                values=failures,
                response=response,
                request_id=request_id,
            )
        if not SoapClientManager._conversion_warning_logged and not _conversion_detection_enabled():
            logger.warning(
                "Les erreurs de conversion de zeep sont réduites au silence (un logger de zeep "
                "est désactivé ou au-dessus de ERROR) : une valeur de la réponse qui ne respecte "
                "pas son type arrivera None dans les modèles"
            )
            SoapClientManager._conversion_warning_logged = True
        return response

    def get_service(self):
        """Retourne le service SOAP configuré."""
        return self._initialize_client()