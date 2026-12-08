"""Les tests d'intégration tournent sur TQ, l'environnement de test d'ETNIC, quoi que dise ``.env``.

Plusieurs d'entre eux écrivent : ils créent, modifient et suppriment des
organisations, et réécrivent des documents avant de les restaurer. ``.env`` pointe
d'ordinaire vers la production, où un test ne doit jamais écrire : chaque test
d'intégration est donc fixé sur TQ ici, et les points d'accès sont vérifiés avant
que le test tourne.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from pyetnic.config import Config

TQ_HOST = "ws-tq.etnic.be"


@pytest.fixture(autouse=True)
def _tq_only() -> Iterator[None]:
    """Par test et non par session : un autre module peut réinitialiser la configuration entre-temps."""
    Config.ENV = "dev"
    for key, service in Config.SERVICES.items():
        assert TQ_HOST in service.endpoint, f"{key} would not reach TQ: {service.endpoint}"
    yield
