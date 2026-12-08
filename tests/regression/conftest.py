"""Fixtures partagées des tests de régression. Par mocks, sans réseau."""

from unittest.mock import MagicMock, patch

import pytest

from pyetnic.config import Config


@pytest.fixture
def mock_soap_call():
    """Remplace SoapClientManager.call_service le temps d'un test.

    Fournit un MagicMock. Le test règle son return_value (ou son side_effect)
    sur le dict que la couche SOAP doit produire, appelle la fonction publique
    de pyetnic, puis vérifie la dataclass rendue.

    Le patch vise la méthode de la classe : tous les singletons de service créés
    à l'import la reprennent d'office.
    """
    with patch(
        "pyetnic.soap_client.SoapClientManager.call_service",
        new_callable=MagicMock,
    ) as mock:
        yield mock


@pytest.fixture(autouse=True)
def block_dotenv():
    """Isole toute la suite de régression du .env du développeur.

    ``Config._reset()`` efface le drapeau « dotenv chargé » : l'accès suivant à
    un attribut relance ``load_dotenv()`` et remplit de nouveau ``os.environ``
    depuis le ``.env`` du disque, ce qui défait sans bruit tout
    ``monkeypatch.delenv(...)`` fait par un test. Un test comme
    ``test_etab_id_returns_none_when_unset`` passe alors en CI (pas de .env)
    mais échoue sur un poste de développeur qui en a un. Le chargeur est donc
    remplacé par une fonction qui ne fait rien, pour un comportement identique
    partout. Les tests d'intégration, sous tests/integration/, sont hors de
    portée de ce conftest : ils lisent toujours le vrai .env.
    """
    with patch("pyetnic.config._load_dotenv_compat", lambda: None):
        yield


@pytest.fixture(autouse=True)
def isolate_config():
    """Chaque test de régression part d'une Config propre.

    Efface les surcharges faites par programme et l'état du dotenv, puis pose
    une configuration minimale valide pour que les services s'instancient sans
    toucher au .env.
    """
    Config._reset()
    Config.ENV = "dev"
    Config.ANNEE_SCOLAIRE = "2024-2025"
    Config.ETAB_ID = "1234"
    Config.IMPL_ID = "5678"
    yield
    Config._reset()
