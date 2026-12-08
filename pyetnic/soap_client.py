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
        """X509 signature for ETNIC SEPS services.

        Signs outgoing requests with the PFX certificate. Deliberately
        skips verification of incoming response signatures.
        """

        def verify(self, envelope):
            """Skip response signature verification.

            ETNIC's SEPS servers sign their responses with a certificate
            that is not in the standard CA chain and whose verification
            fails with zeep's default xmlsec-based verifier. Since we
            communicate over TLS (server identity already verified at the
            transport layer), skipping the WS-Security signature check on
            responses is an acceptable trade-off.

            If ETNIC changes their response signing in the future, this
            method should be revisited. For now it returns the envelope
            unmodified, which tells zeep to accept the response as-is.
            """
            return envelope

    _x509_available = True
except ImportError:
    _x509_available = False
    _EtnicBinarySignature = None

# Configuration du logging
logger = logging.getLogger(__name__)

# zeep swallows a value it cannot convert to its simple type: it logs
# "Error during xml -> python translation" with the exception and returns None.
# These are the two loggers that do it (zeep 4.3).
_ZEEP_CONVERSION_LOGGERS = ("zeep.xsd.types.simple", "zeep.xsd.elements.attribute")

# The conversion failures of the response being parsed, None outside a call.
_conversion_failures: ContextVar[Optional[List[Tuple[Optional[str], Optional[str]]]]] = ContextVar(
    "pyetnic_conversion_failures", default=None
)


def _failed_value(record: logging.LogRecord) -> Tuple[Optional[str], Optional[str]]:
    """``(element, raw text)`` of the value a zeep conversion record is about.

    zeep's message names neither: they are read from the frame that caught the
    error (``parse_xmlelement(xmlelement)`` for an element,
    ``Attribute.parse(value)`` for an attribute). Unknown parts stay ``None``.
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
    """Collects zeep's conversion failures while pyetnic parses a response.

    Never drops a record: zeep's log stays as it was.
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
    """Whether zeep will log, hence report, a conversion failure."""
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
    """``value`` with every Enum member replaced by its value, at any depth.

    zeep writes a simple value with ``str()``, and ``str()`` of a ``(str, Enum)``
    member is ``"Sexe.FEMININ"``, not ``"F"``: without this, a nomenclature
    member given in place of its code would go on the wire under its name.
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
    """The zeep WS-Security plugin that signs SEPS requests with the configured PFX.

    Key and certificate are extracted in memory (nothing written to disk). The
    signature is the message's (WS-Security), not a TLS client certificate: the
    session of a SEPS client has no ``cert``, and its connections verify the
    server like any other. The plugin lives in the client, cached by
    ``SoapClientManager``.
    """
    if not _x509_available:
        raise SoapError(
            "Le support X509 nécessite xmlsec et cryptography. "
            "Installer avec : pip install xmlsec cryptography"
        )

    from cryptography.hazmat.primitives.serialization import (
        pkcs12, Encoding, PrivateFormat, NoEncryption,
    )

    pfx_path = Config.SEPS_PFX_PATH
    if not pfx_path:
        raise SoapError("SEPS_PFX_PATH non configuré dans .env")

    pfx_path = os.path.abspath(pfx_path)
    if not os.path.exists(pfx_path):
        raise SoapError(f"Certificat PFX introuvable : {pfx_path}")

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
    """An SSLContext like the one urllib3 builds for each connection requests verifies.

    urllib3's defaults, the certificate and the host name required, and requests'
    default CA bundle (certifi's) loaded: what urllib3 does for every new connection
    when requests verifies with that bundle, done once.
    """
    bundle = extract_zipped_paths(requests_adapters.DEFAULT_CA_BUNDLE_PATH)
    context = create_urllib3_context(cert_reqs=ssl.CERT_REQUIRED)
    if os.path.isdir(bundle):
        context.load_verify_locations(capath=bundle)
    else:
        context.load_verify_locations(cafile=bundle)
    return context


class _SharedTLSContextAdapter(HTTPAdapter):
    """An HTTPS adapter whose connections share one SSLContext, its CA bundle loaded once.

    requests (2.32 to 2.34 at least) leaves it to urllib3 to build an SSLContext for
    every new connection and to load requests' CA bundle into it: about 0.3 s of CPU
    per connection with OpenSSL 3.0. When requests verifies with that default bundle
    (``verify`` true, no client certificate), this adapter hands urllib3 the shared
    context through the hook requests documents for it
    (``build_connection_pool_key_attributes``), and keeps the bundle off the pool,
    since urllib3 would load it again into the shared context for each connection.
    Any other TLS setting (a bundle from ``REQUESTS_CA_BUNDLE``, ``verify=False``, a
    client certificate) takes requests' own path, unchanged.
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
            # What requests sets, minus the bundle: the shared context holds it.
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
    """``Config.POOL_MAXSIZE``, requests' default (10) when unset or unreadable."""
    size = Config.POOL_MAXSIZE
    if size is None:
        return DEFAULT_POOLSIZE
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError(f"Config.POOL_MAXSIZE doit être un entier positif, reçu {size!r}")
    return size


class SoapError(EtnicTransportError):
    """Deprecated alias for :class:`pyetnic.exceptions.EtnicTransportError`.

    Kept for backwards compatibility with code that does
    ``except SoapError``. New code should catch ``EtnicTransportError``
    (or the broader ``EtnicError``) directly.

    Will be removed in version 1.0.0.
    """

class SoapClientManager:
    """Builds, caches and calls the zeep client of one ETNIC service.

    One zeep client per cache key (:meth:`_cache_key`: service, environment,
    credentials, pool size), shared by every instance and every thread: :meth:`call_service` may run in several
    threads at once, each call keeping its own request id, answer and
    conversion failures (see "Concurrent calls" in ``docs/ARCHITECTURE.md``).
    Concurrent first calls of a service build its client once. Each client has
    its own HTTP session and connection pool (``Config.POOL_MAXSIZE``
    connections kept); the HTTPS connections of every client share one
    SSLContext.
    """

    # NOTE: cache may accumulate entries if the environment or the credentials
    # change frequently in long-running processes (one client per value). Acceptable
    # for typical usage; reset_cache() (pyetnic.reset_clients()) drops them all.
    _client_cache: dict = {}

    # Held while a client is built and while reset_cache() clears: concurrent
    # first calls of a service build one client, and a build in progress does
    # not outlive a reset_cache() called after it began. One lock for every
    # service: a build is CPU-bound (WSDL parsing), so under the GIL building
    # two services side by side would not be faster.
    _cache_lock = threading.Lock()

    # The SSLContext of every HTTPS connection verified with requests' default
    # bundle, built with the first client (under _cache_lock) and kept for the
    # life of the process: it holds the CA bundle and depends on no Config
    # attribute, so reset_cache() leaves it.
    _tls_context: Optional[ssl.SSLContext] = None

    # Process-wide flag: urllib3 warning filters are global, so per-thread
    # isolation (ContextVar) would be wrong here. Reset via reset_cache().
    _ssl_warnings_suppressed: bool = False
    _conversion_warning_logged: bool = False

    def __init__(self, service_name):
        """
        Initialise un gestionnaire de client SOAP pour un service spécifique.

        Args:
            service_name (str): Nom du service (LISTE_FORMATIONS, ORGANISATION, DOCUMENT1, DOCUMENT2)
        """
        self.service_name = service_name

    @property
    def service_config(self):
        """Resolve service config lazily from Config.SERVICES."""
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
        """Clear the SOAP client cache and reset the one-time warning flags.

        Public as ``pyetnic.reset_clients()``. Useful for tests, a SEPS certificate
        renewed at the same path, or when integration code needs to force
        re-initialization of all clients (a changed password needs no reset: it is
        part of the cache key): their HTTP sessions and
        connection pools go with them. Waits for a client being built in
        another thread, then drops it with the others; a call already holding a
        client finishes with it. The shared TLS context stays.
        """
        with SoapClientManager._cache_lock:
            cls._client_cache.clear()
            cls._ssl_warnings_suppressed = False
            cls._conversion_warning_logged = False

    def _initialize_client(self):
        """The cached zeep service proxy for the current key, built on first use.

        Check, lock, check again: the lock is only taken on a cache miss, so a
        call on a service whose client exists never waits.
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
        """Build the zeep service proxy of this service (under ``_cache_lock``)."""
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
        # Non-strict parsing: ETNIC production responses may carry elements absent
        # from the embedded WSDL/XSD (the services evolve between refreshes of
        # `pyetnic/resources`), which zeep's default strict mode rejects. Tolerate
        # unknown elements instead: they land in `_raw_elements`.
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
            SoapError: Si l'appel au service échoue (transport, SOAP Fault).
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
                "SOAP call succeeded: service=%s method=%s request_id=%s",
                self.service_name, method_name, request_id,
            )
            response = serialize_object(result, dict)

        except ZeepValidationError as e:
            # The request does not match the embedded contract (a required element
            # missing, a [1..*] list empty...): zeep refuses it before sending.
            logger.error(
                "SOAP request rejected by the contract: service=%s method=%s error=%s",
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
                "SOAP call failed: service=%s method=%s request_id=%s error=%s",
                self.service_name, method_name, request_id, str(e),
            )
            raise SoapError(error_msg, soap_fault=e, request_id=request_id)

        if failures:
            shown = ", ".join(f"{name or '?'}={text!r}" for name, text in failures)
            logger.error(
                "SOAP response breaks its contract: service=%s method=%s request_id=%s values=%s",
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
                "zeep's conversion errors are silenced (a zeep logger is disabled or above ERROR): "
                "a response value that breaks its type will reach the models as None"
            )
            SoapClientManager._conversion_warning_logged = True
        return response

    def get_service(self):
        """Retourne le service SOAP configuré."""
        return self._initialize_client()