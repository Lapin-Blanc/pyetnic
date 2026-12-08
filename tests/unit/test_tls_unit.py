"""Un SSLContext pour toutes les connexions HTTPS, une taille de pool que l'appelant peut relever (#64).

requests laisse urllib3 construire un SSLContext à chaque nouvelle connexion et y charger le
bundle de certifi (environ 0,3 s de CPU avec OpenSSL 3.0). ``_SharedTLSContextAdapter`` remet
plutôt un seul contexte à urllib3. L'adaptateur est vérifié hors ligne, puis face à un serveur
HTTPS local dont le certificat est signé par une CA de test, générée ici.
"""

from __future__ import annotations

import datetime
import ipaddress
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Iterator, Tuple

import pytest
import requests

from pyetnic import soap_client
from pyetnic.config import Config
from pyetnic.soap_client import SoapClientManager, _SharedTLSContextAdapter

URL = "https://ws-tq.etnic.be/eprom/formation/document3/v1"


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr("pyetnic.config._load_dotenv_compat", lambda: None)
    monkeypatch.delenv("PYETNIC_POOL_MAXSIZE", raising=False)
    Config._reset()
    SoapClientManager.reset_cache()
    Config.ENV = "dev"
    Config.USERNAME = "test"
    Config.PASSWORD = "test"
    yield
    Config._reset()
    SoapClientManager.reset_cache()


def _pool(adapter: _SharedTLSContextAdapter, verify, cert=None):
    """Le pool urllib3 que requests choisit pour ``URL``, après le ``cert_verify`` de requests."""
    request = requests.Request("POST", URL).prepare()
    pool = adapter.get_connection_with_tls_context(request, verify, cert=cert)
    adapter.cert_verify(pool, URL, verify, cert)
    return pool


# ---------------------------------------------------------------------------
# L'adaptateur, hors ligne
# ---------------------------------------------------------------------------


def test_with_requests_default_bundle_the_pool_gets_the_shared_context_and_no_bundle():
    context = ssl.create_default_context()
    pool = _pool(_SharedTLSContextAdapter(context, pool_maxsize=4), verify=True)
    assert pool.conn_kw["ssl_context"] is context
    assert (pool.cert_reqs, pool.ca_certs, pool.ca_cert_dir) == ("CERT_REQUIRED", None, None)
    assert pool.pool.maxsize == 4
    connection = pool._new_conn()  # construite, pas connectée
    assert connection.ssl_context is context
    assert connection.ca_certs is None


def test_another_bundle_takes_requests_own_path(tmp_path):
    bundle = tmp_path / "bundle.pem"
    bundle.write_text("")
    pool = _pool(_SharedTLSContextAdapter(ssl.create_default_context()), verify=str(bundle))
    assert pool.conn_kw.get("ssl_context") is None
    assert pool.ca_certs == str(bundle)


def test_no_verification_takes_requests_own_path():
    pool = _pool(_SharedTLSContextAdapter(ssl.create_default_context()), verify=False)
    assert pool.conn_kw.get("ssl_context") is None
    assert pool.cert_reqs == "CERT_NONE"


def test_a_client_certificate_takes_requests_own_path():
    adapter = _SharedTLSContextAdapter(ssl.create_default_context())
    request = requests.Request("POST", URL).prepare()
    pool = adapter.get_connection_with_tls_context(request, True, cert=("client.pem", "client.key"))
    assert pool.conn_kw.get("ssl_context") is None
    assert pool.cert_file == "client.pem"


# ---------------------------------------------------------------------------
# Comment SoapClientManager s'en sert
# ---------------------------------------------------------------------------


def _https_adapter(service_name: str) -> _SharedTLSContextAdapter:
    service = SoapClientManager(service_name)._initialize_client()
    adapter = service._client.transport.session.get_adapter(URL)
    assert isinstance(adapter, _SharedTLSContextAdapter)
    return adapter


def test_every_client_shares_one_context_built_like_urllib3s():
    first, second = _https_adapter("DOCUMENT2"), _https_adapter("DOCUMENT3")
    context = first._ssl_context
    assert second._ssl_context is context
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True
    assert context.cert_store_stats()["x509_ca"] > 0  # le bundle de requests, chargé une fois
    # Le pool de chaque client garde le nombre de connexions par défaut de requests.
    assert first._pool_maxsize == second._pool_maxsize == 10
    # reset_cache() jette les clients, pas le contexte : il ne contient que le bundle.
    SoapClientManager.reset_cache()
    assert _https_adapter("DOCUMENT2")._ssl_context is context


def test_a_new_pool_maxsize_builds_a_new_client():
    before = SoapClientManager("DOCUMENT3")._initialize_client()
    Config.POOL_MAXSIZE = 16
    after = SoapClientManager("DOCUMENT3")._initialize_client()
    assert after is not before
    assert _https_adapter("DOCUMENT3")._pool_maxsize == 16


def test_pool_maxsize_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("PYETNIC_POOL_MAXSIZE", "24")
    assert Config.POOL_MAXSIZE == 24
    assert _https_adapter("DOCUMENT3")._pool_maxsize == 24


@pytest.mark.parametrize("size", [0, -1, "16", 2.5, True])
def test_a_pool_maxsize_that_is_not_a_positive_integer_is_refused(size):
    Config.POOL_MAXSIZE = size
    with pytest.raises(ValueError, match="POOL_MAXSIZE"):
        SoapClientManager("DOCUMENT3")._initialize_client()


def test_the_session_keeps_requests_verification_settings():
    """Pas de certificat client et vérification active : les conditions du partage du contexte."""
    service = SoapClientManager("DOCUMENT3")._initialize_client()
    session = service._client.transport.session
    assert session.verify is True
    assert session.cert is None
    assert soap_client.Config.get_verify_ssl() is True


# ---------------------------------------------------------------------------
# Face à un serveur HTTPS local
# ---------------------------------------------------------------------------


class _CountingContext(ssl.SSLContext):
    """Un SSLContext qui compte les bundles de CA qu'on y charge."""

    loads = 0

    def load_verify_locations(self, *args, **kwargs):
        self.loads += 1
        return super().load_verify_locations(*args, **kwargs)


def _test_pki(directory: Path) -> Tuple[Path, Path, Path]:
    """(certificat de la CA, certificat du serveur, clé du serveur) pour 127.0.0.1, écrits en PEM."""
    x509 = pytest.importorskip("cryptography.x509")
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    now = datetime.datetime.now(datetime.timezone.utc)
    ca_key, server_key = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "pyetnic test CA")])

    def builder(subject, public_key):
        return (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(ca_name)
            .public_key(public_key)
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5))
            .not_valid_after(now + datetime.timedelta(days=1))
        )

    ca_cert = (
        builder(ca_name, ca_key.public_key())
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    server_cert = (
        builder(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")]), server_key.public_key())
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    paths = directory / "ca.pem", directory / "server.pem", directory / "server.key"
    paths[0].write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    paths[1].write_bytes(server_cert.public_bytes(serialization.Encoding.PEM))
    paths[2].write_bytes(
        server_key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    return paths


class _Ok(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format, *args) -> None:
        pass


@pytest.fixture
def https_server(tmp_path) -> Iterator[Tuple[str, Path]]:
    """``(url, certificat de la CA)`` d'un serveur HTTPS sur 127.0.0.1."""
    ca, certificate, key = _test_pki(tmp_path)
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.load_cert_chain(certificate, key)
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Ok)
    server.daemon_threads = True
    server.socket = server_context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    yield f"https://127.0.0.1:{server.server_address[1]}/", ca
    server.shutdown()
    server.server_close()


def _get(url: str, context: ssl.SSLContext) -> str:
    with requests.Session() as session:
        session.mount("https://", _SharedTLSContextAdapter(context))
        return session.get(url, timeout=10).text


def test_connections_share_the_context_and_never_load_the_bundle_again(https_server, monkeypatch):
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.delenv("CURL_CA_BUNDLE", raising=False)
    url, ca = https_server
    context = _CountingContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(ca))

    # Trois sessions (trois clients), puis quatre connexions simultanées dans une quatrième.
    assert [_get(url, context) for _ in range(3)] == ["ok"] * 3
    with requests.Session() as session:
        session.mount("https://", _SharedTLSContextAdapter(context))
        answers: list = []
        threads = [threading.Thread(target=lambda: answers.append(session.get(url, timeout=10).text)) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
    assert answers == ["ok"] * 4
    # Seule la CA de test permet de faire confiance au serveur : le contexte partagé a mené
    # chaque négociation TLS, et aucune connexion n'y a chargé le bundle de certifi.
    assert context.loads == 1


def test_the_shared_context_still_verifies_the_server(https_server, monkeypatch):
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.delenv("CURL_CA_BUNDLE", raising=False)
    url, _ = https_server
    trusts_nothing = _CountingContext(ssl.PROTOCOL_TLS_CLIENT)
    with pytest.raises(requests.exceptions.SSLError):
        _get(url, trusts_nothing)


def test_a_bundle_from_requests_ca_bundle_takes_requests_own_path(https_server, monkeypatch):
    url, ca = https_server
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(ca))
    unused = _CountingContext(ssl.PROTOCOL_TLS_CLIENT)  # ne fait confiance à rien : échouerait s'il servait
    assert _get(url, unused) == "ok"
    assert unused.loads == 0
