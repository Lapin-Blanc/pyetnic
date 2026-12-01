"""Centralized configuration for ETNIC services.

Config attributes are resolved lazily (on access, not at import time).
This allows integrators (e.g. Django) to set credentials programmatically
before the first SOAP call, without manipulating os.environ before import.

Usage:
    from pyetnic.config import Config

    # Override credentials programmatically
    Config.ENV = "prod"
    Config.USERNAME = "my_user"
    Config.PASSWORD = "my_pass"

    # Or rely on .env / os.environ (loaded lazily on first access)
"""

from __future__ import annotations

import logging
import os
import warnings
from contextvars import ContextVar
from typing import Any, Callable, NamedTuple, Optional

logger = logging.getLogger(__name__)

# Thread-safe and asyncio-safe storage for the raise-on-error flag.
# Each thread / asyncio task sees its own value; the default is True since 0.3.0
# (see pyetnic.error_mode).
_raise_on_error: ContextVar[bool] = ContextVar("pyetnic_raise_on_error", default=True)


def _load_dotenv_compat() -> None:
    """Load .env without crashing on legacy Windows encodings."""
    from dotenv import load_dotenv

    try:
        load_dotenv(encoding="utf-8")
        return
    except UnicodeDecodeError:
        logger.warning("Could not decode .env as UTF-8. Retrying with cp1252.")

    try:
        load_dotenv(encoding="cp1252")
    except UnicodeDecodeError:
        logger.warning("Could not decode .env as cp1252. Skipping .env loading.")


class ServiceConfig(NamedTuple):
    endpoint: str
    wsdl_path: str
    binding_name: str
    auth_type: str = "username_token"  # "username_token" | "x509_pfx"


# ---------------------------------------------------------------------------
# Mapping: Config attribute name → (env var name, default value, caster)
# USERNAME and PASSWORD are dynamic (depend on ENV) and handled separately.
# The caster is applied only to values read from the environment; explicit
# overrides (``Config.X = value``) are stored as-is.
# ---------------------------------------------------------------------------
_SIMPLE_ENV_MAP: dict[str, tuple[str, Optional[str], Optional[Callable[[str], Any]]]] = {
    "ENV": ("ENV", "dev", None),
    "ANNEE_SCOLAIRE": ("DEFAULT_SCHOOLYEAR", "2023-2024", None),
    "ETAB_ID": ("DEFAULT_ETABID", None, int),
    "IMPL_ID": ("DEFAULT_IMPLID", None, int),
    "SEPS_PFX_PATH": ("SEPS_PFX_PATH", None, None),
    "SEPS_PFX_PASSWORD": ("SEPS_PFX_PASSWORD", None, None),
    # Connections each service's HTTP pool keeps; None means requests' default, 10. Raise it
    # above the number of threads calling one service at once (see soap_client._pool_maxsize).
    "POOL_MAXSIZE": ("PYETNIC_POOL_MAXSIZE", None, int),
}

_ALL_CONFIG_ATTRS = {*_SIMPLE_ENV_MAP, "USERNAME", "PASSWORD", "SERVICES", "RAISE_ON_ERROR"}


class _ConfigMeta(type):
    """Metaclass enabling lazy resolution of Config attributes.

    Attribute reads go through __getattr__ (since no class-level attrs exist).
    Writes via ``Config.FOO = val`` store into ``_overrides`` so the next read
    returns the override instead of hitting os.environ.
    """

    _overrides: dict[str, Any] = {}
    _dotenv_loaded: bool = False

    # -- dotenv handling ----------------------------------------------------

    def _ensure_dotenv(cls) -> None:
        """Load .env lazily on first attribute access."""
        if not _ConfigMeta._dotenv_loaded:
            _load_dotenv_compat()
            _ConfigMeta._dotenv_loaded = True

    # -- attribute protocol -------------------------------------------------

    def __getattr__(cls, name: str) -> Any:
        if name not in _ALL_CONFIG_ATTRS:
            raise AttributeError(f"type object 'Config' has no attribute {name!r}")

        # RAISE_ON_ERROR is backed by a ContextVar (thread/asyncio-safe),
        # not by _overrides.
        if name == "RAISE_ON_ERROR":
            return _raise_on_error.get()

        # 1. Explicit override wins
        if name in _ConfigMeta._overrides:
            return _ConfigMeta._overrides[name]

        # 2. Ensure .env is loaded
        cls._ensure_dotenv()

        # 3. Dynamic attrs
        if name == "USERNAME":
            return os.getenv(f"{cls.ENV.upper()}_USERNAME")
        if name == "PASSWORD":
            return os.getenv(f"{cls.ENV.upper()}_PASSWORD")
        if name == "SERVICES":
            return cls._build_services()

        # 4. Simple env lookup
        env_var, default, caster = _SIMPLE_ENV_MAP[name]
        value: Any = os.getenv(env_var, default)
        if value is not None and caster is not None:
            try:
                value = caster(value)
            except (ValueError, TypeError):
                # Bad env values (e.g. empty string for int) return None
                # rather than crash at import time. Config.validate() will
                # flag the missing value if needed.
                value = None
        return value

    def __setattr__(cls, name: str, value: Any) -> None:
        if name == "RAISE_ON_ERROR":
            if not value:
                from .error_mode import PERMISSIVE_DEPRECATION

                warnings.warn(PERMISSIVE_DEPRECATION, DeprecationWarning, stacklevel=2)
            _raise_on_error.set(bool(value))
            return
        if name in _ALL_CONFIG_ATTRS:
            _ConfigMeta._overrides[name] = value
        else:
            type.__setattr__(cls, name, value)


class Config(metaclass=_ConfigMeta):
    """Centralized application configuration.

    All attributes are resolved lazily on access.  You can override any
    attribute with a simple assignment (``Config.USERNAME = "foo"``).
    """

    @classmethod
    def load_from_dotenv(cls) -> None:
        """Explicitly load .env file.  Idempotent — safe to call multiple times."""
        cls._ensure_dotenv()

    @classmethod
    def validate(cls) -> bool:
        """Validate required environment variables."""
        missing = []

        if not cls.USERNAME:
            missing.append(f"{cls.ENV.upper()}_USERNAME")
        if not cls.PASSWORD:
            missing.append(f"{cls.ENV.upper()}_PASSWORD")

        if missing:
            logger.warning("Missing environment variables: %s", ", ".join(missing))
            return False

        return True

    @classmethod
    def get_verify_ssl(cls) -> bool:
        """Return whether TLS certificates are verified: always, since 0.3.0.

        Every service, EPROM and SEPS, is now called on the ETNIC gateway
        (``ws.etnic.be`` / ``ws-tq.etnic.be``), whose certificates chain to a
        public CA in both environments. The older EPROM hosts
        (``services-web(.tq).etnic.be:11443``) required verification to be
        turned off on TQ.
        """
        return True

    @classmethod
    def _build_services(cls) -> dict[str, ServiceConfig]:
        """Build the SERVICES dict based on the current ENV value.

        The endpoints are those the SOA catalogue announces, on the ETNIC
        gateway (``ws.etnic.be`` in production, ``ws-tq.etnic.be`` on TQ);
        ``tools/refresh_contracts.py`` reports any difference.
        """
        env = cls.ENV
        return {
            "LISTE_FORMATIONS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formations/liste/v2",
                wsdl_path="EPROM_Formations_Liste_2.0/EpromFormationsListeService_external_v2.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formations/liste/v2}EPROMFormationsListeExternalV2Binding",
            ),
            "ORGANISATION": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/organisation/v8",
                wsdl_path="EPROM_Formation_Organisation_8.0/EpromFormationOrganisationService_v8.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/organisation/v8}EPROMFormationOrganisationV8Binding",
            ),
            "DOCUMENT1": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document1/v1",
                wsdl_path="EPROM_Formation_Population_1.0/EpromFormationDocument1Service_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document1/v1}EPROMFormationDocument1ExternalV1Binding",
            ),
            "DOCUMENT1D": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document1D/v1",
                wsdl_path="EPROM_Formation_Droits_Inscription_1.0/EpromFormationDocument1DService_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document1D/v1}EPROMFormationDocument1DExternalV1Binding",
            ),
            "DOCUMENT2": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document2/v1",
                wsdl_path="EPROM_Formation_Periodes_1.0/EpromFormationDocument2Service_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document2/v1}EPROMFormationDocument2ExternalV1Binding",
            ),
            "DOCUMENT3": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document3/v1",
                wsdl_path="EPROM_Document_3_1.0/EpromFormationDocument3Service_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document3/v1}EPROMFormationDocument3ExternalV1Binding",
            ),
            "SEPS_RECHERCHE_ETUDIANTS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/rechercheEtudiants/v1",
                wsdl_path="SEPS_Recherche_Etudiants_2.1/SEPSRechercheEtudiantsService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/rechercheEtudiants/v1}SEPSRechercheEtudiantsV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_ENREGISTRER_ETUDIANT": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/enregistrerEtudiant/v1",
                wsdl_path="SEPS_Enregistrer_Etudiant_2.1/SEPSEnregistrerEtudiantService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/enregistrerEtudiant/v1}SEPSEnregistrerEtudiantV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_ENREGISTRER_INSCRIPTION": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/enregistrerInscription/v1",
                wsdl_path="SEPS_Enregistrer_Inscription_2.1/SEPSEnregistrerInscriptionService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/enregistrerInscription/v1}SEPSEnregistrerInscriptionV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_RECHERCHE_INSCRIPTIONS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/rechercheInscriptions/v1",
                wsdl_path="SEPS_Recherche_Inscriptions_2.1/SEPSRechercheInscriptionsService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/rechercheInscriptions/v1}SEPSRechercheInscriptionsV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_NOTIFICATIONS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/notifications/v1",
                wsdl_path="SEPS_Notifications_1.0.8/SEPSNotificationsService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/notifications/v1}SEPSNotificationsV1ExternalBinding",
                auth_type="x509_pfx",
            ),
        }

    @classmethod
    def _reset(cls) -> None:
        """Reset all overrides and dotenv state.  For testing only."""
        _ConfigMeta._overrides.clear()
        _ConfigMeta._dotenv_loaded = False
        _raise_on_error.set(True)
