"""Tests de régression des types des attributs de Config (Q4).

Ces tests figent le contrat : les attributs numériques issus de l'environnement
(``ETAB_ID``, ``IMPL_ID``) sont convertis en ``int`` avant d'être rendus, les
attributs texte (``ENV``, ``ANNEE_SCOLAIRE``...) ne le sont pas. Une surcharge
explicite (``Config.X = value``) est rendue telle quelle.
"""

from __future__ import annotations

import pytest

from pyetnic.config import Config


@pytest.fixture(autouse=True)
def clean_config(monkeypatch):
    monkeypatch.delenv("DEFAULT_ETABID", raising=False)
    monkeypatch.delenv("DEFAULT_IMPLID", raising=False)
    Config._reset()
    yield
    Config._reset()


def test_etab_id_returns_int_from_env(monkeypatch):
    """Config.ETAB_ID doit rendre un int quand il vient d'une variable d'environnement."""
    monkeypatch.setenv("DEFAULT_ETABID", "1234")
    Config._reset()
    result = Config.ETAB_ID
    assert result == 1234
    assert isinstance(result, int)


def test_impl_id_returns_int_from_env(monkeypatch):
    """Config.IMPL_ID doit rendre un int quand il vient d'une variable d'environnement."""
    monkeypatch.setenv("DEFAULT_IMPLID", "5678")
    Config._reset()
    result = Config.IMPL_ID
    assert result == 5678
    assert isinstance(result, int)


def test_etab_id_returns_none_when_unset():
    """Config.ETAB_ID doit rendre None quand la variable d'environnement est absente."""
    result = Config.ETAB_ID
    assert result is None


def test_etab_id_returns_none_for_empty_string(monkeypatch):
    """Une valeur d'environnement vide doit rendre None, pas lever ValueError."""
    monkeypatch.setenv("DEFAULT_ETABID", "")
    Config._reset()
    result = Config.ETAB_ID
    assert result is None


def test_etab_id_returns_none_for_non_numeric(monkeypatch):
    """Une valeur d'environnement non numérique doit rendre None, pas planter à l'import."""
    monkeypatch.setenv("DEFAULT_ETABID", "not-a-number")
    Config._reset()
    result = Config.ETAB_ID
    assert result is None


def test_etab_id_override_preserves_type():
    """Une surcharge explicite est rendue telle quelle (pas de conversion automatique)."""
    Config.ETAB_ID = 9999
    assert Config.ETAB_ID == 9999
    assert isinstance(Config.ETAB_ID, int)

    Config.ETAB_ID = "9999"
    assert Config.ETAB_ID == "9999"
    assert isinstance(Config.ETAB_ID, str)


def test_env_returns_str():
    """Config.ENV doit toujours rendre une chaîne (pas de conversion)."""
    result = Config.ENV
    assert isinstance(result, str)


def test_annee_scolaire_returns_str():
    """Config.ANNEE_SCOLAIRE doit toujours rendre une chaîne (pas de conversion)."""
    result = Config.ANNEE_SCOLAIRE
    assert isinstance(result, str)


@pytest.mark.parametrize("env, host", [("prod", "ws.etnic.be"), ("dev", "ws-tq.etnic.be")])
def test_every_service_is_on_the_etnic_gateway(env, host):
    """Chaque point d'accès est celui qu'annonce le catalogue SOA, sur la passerelle."""
    Config.ENV = env
    for key, service in Config.SERVICES.items():
        assert service.endpoint.startswith(f"https://{host}/"), (key, service.endpoint)


@pytest.mark.parametrize("env", ["prod", "dev"])
def test_tls_is_verified_in_every_environment(env):
    Config.ENV = env
    assert Config.get_verify_ssl() is True
