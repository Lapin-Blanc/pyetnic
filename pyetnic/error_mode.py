"""Mode d'erreur des services : un refus du serveur lève toujours une exception.

Depuis 1.0, les services EPROM lèvent une exception typée (``EtnicBusinessError`` et
ses sous-classes) à chaque refus du serveur, comme les services SEPS l'ont toujours
fait. Le mode permissif (``None`` au lieu d'une exception), déprécié en 0.3.0, est
retiré, avec ``permissive_errors()`` et ``Config.RAISE_ON_ERROR``.

:func:`strict_errors` reste pour le code qui l'emploie : il n'a plus d'effet.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator


@contextmanager
def strict_errors() -> Iterator[None]:
    """Bloc dans lequel un refus lève une exception : sans effet depuis 1.0.

    Les services lèvent toujours. Le gestionnaire de contexte reste pour le code
    écrit sous 0.3, qui s'en servait pour imposer ce mode.

    Example::

        from pyetnic import strict_errors
        from pyetnic.eprom import lire_organisation

        with strict_errors():
            org = lire_organisation(org_id)  # lève, comme hors du bloc
    """
    yield
