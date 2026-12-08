"""Tests de régression de D1 : le cache des clients SOAP s'invalide quand Config change.

Ces tests passent par la vraie lecture des WSDL (sans réseau : les fichiers WSDL
sont embarqués sous ``pyetnic.resources``) pour prouver qu'un changement de
``Config.ENV`` ou de ``Config.USERNAME`` produit un autre client en cache.
"""

import hashlib

import pytest

import pyetnic
from pyetnic.config import Config
from pyetnic.soap_client import SoapClientManager


@pytest.fixture
def reset_soap_cache():
    """Chaque test commence et finit avec un cache de clients SOAP vide."""
    SoapClientManager.reset_cache()
    yield
    SoapClientManager.reset_cache()


def test_cache_returns_same_client_when_config_unchanged(reset_soap_cache):
    """Deux appels à _initialize_client avec la même Config rendent le même objet."""
    Config.ENV = "dev"
    Config.USERNAME = "user_a"
    Config.PASSWORD = "pass_a"

    mgr = SoapClientManager("ORGANISATION")
    client1 = mgr._initialize_client()
    client2 = mgr._initialize_client()

    assert client1 is client2


def test_cache_invalidates_on_env_change(reset_soap_cache):
    """Changer Config.ENV produit un nouvel objet client."""
    Config.ENV = "dev"
    Config.USERNAME = "user_a"
    Config.PASSWORD = "pass_a"

    mgr = SoapClientManager("ORGANISATION")
    client_dev = mgr._initialize_client()

    Config.ENV = "prod"
    client_prod = mgr._initialize_client()

    assert client_dev is not client_prod


def test_cache_invalidates_on_username_change(reset_soap_cache):
    """Changer Config.USERNAME produit un nouvel objet client."""
    Config.ENV = "dev"
    Config.USERNAME = "user_a"
    Config.PASSWORD = "pass_a"

    mgr = SoapClientManager("ORGANISATION")
    client_a = mgr._initialize_client()

    Config.USERNAME = "user_b"
    client_b = mgr._initialize_client()

    assert client_a is not client_b


def test_cache_invalidation_uses_correct_endpoint(reset_soap_cache):
    """Après un changement d'environnement, le nouveau client vise le point d'accès de cet environnement."""
    Config.ENV = "dev"
    Config.USERNAME = "user"
    Config.PASSWORD = "pass"

    mgr = SoapClientManager("ORGANISATION")
    client_dev = mgr._initialize_client()
    dev_address = client_dev._binding_options["address"]
    assert "-tq" in dev_address

    Config.ENV = "prod"
    client_prod = mgr._initialize_client()
    prod_address = client_prod._binding_options["address"]
    assert "-tq" not in prod_address


def test_reset_cache_clears_entries(reset_soap_cache):
    """reset_cache() retire tous les clients en cache, quelle que soit leur clé."""
    Config.ENV = "dev"
    Config.USERNAME = "user_a"
    Config.PASSWORD = "pass_a"

    mgr = SoapClientManager("ORGANISATION")
    mgr._initialize_client()
    assert SoapClientManager._client_cache

    SoapClientManager.reset_cache()
    assert SoapClientManager._client_cache == {}


def test_cache_invalidates_on_password_change(reset_soap_cache):
    """Un mot de passe changé donne un nouveau client, sans reset_cache() (#53)."""
    Config.ENV = "dev"
    Config.USERNAME = "user_a"
    Config.PASSWORD = "pass_a"

    mgr = SoapClientManager("ORGANISATION")
    client_a = mgr._initialize_client()

    Config.PASSWORD = "pass_b"
    client_b = mgr._initialize_client()

    assert client_a is not client_b
    assert client_b._client.wsse.password == "pass_b"


@pytest.mark.parametrize(
    "attribute, before, after",
    [
        ("PASSWORD", "pass_a", "pass_b"),
        ("SEPS_PFX_PASSWORD", "pfx_a", "pfx_b"),
        ("SEPS_PFX_PATH", "a.pfx", "b.pfx"),
    ],
)
def test_cache_key_follows_the_credentials(reset_soap_cache, attribute, before, after):
    """Chaque secret et le chemin du certificat SEPS entrent dans la clé du cache."""
    Config.ENV = "dev"
    Config.USERNAME = "user"
    setattr(Config, attribute, before)
    mgr = SoapClientManager("ORGANISATION")
    key_before = mgr._cache_key()

    setattr(Config, attribute, after)

    assert mgr._cache_key() != key_before
    setattr(Config, attribute, before)
    assert mgr._cache_key() == key_before


def test_cache_key_holds_no_secret(reset_soap_cache):
    """Ni les mots de passe ni leur SHA-256 nu ne figurent dans la clé du cache."""
    Config.ENV = "dev"
    Config.USERNAME = "user"
    Config.PASSWORD = "mot-de-passe-eprom"
    Config.SEPS_PFX_PASSWORD = "mot-de-passe-pfx"

    key = SoapClientManager("ORGANISATION")._cache_key()

    rendered = repr(key)
    for secret in ("mot-de-passe-eprom", "mot-de-passe-pfx"):
        assert secret not in rendered
        assert hashlib.sha256(secret.encode()).digest() not in key
        assert hashlib.sha256(secret.encode()).hexdigest() not in rendered


def test_reset_clients_is_public(reset_soap_cache):
    """pyetnic.reset_clients() vide le cache, comme SoapClientManager.reset_cache()."""
    Config.ENV = "dev"
    Config.USERNAME = "user_a"
    Config.PASSWORD = "pass_a"
    SoapClientManager("ORGANISATION")._initialize_client()
    assert SoapClientManager._client_cache

    pyetnic.reset_clients()

    assert SoapClientManager._client_cache == {}
    assert "reset_clients" in pyetnic.__all__
